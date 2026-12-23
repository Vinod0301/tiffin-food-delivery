from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from .models import Restaurant, Dish, Coupon, OrderEvent, Cart, CartItem
from decimal import Decimal, ROUND_HALF_UP

TRANSITIONS = {
    "Placed": ["Confirmed","Cancelled"],
    "Confirmed": ["Preparing","Cancelled"],
    "Preparing": ["Ready for pickup"],
    "Ready for pickup": ["Out for delivery"],
    "Out for delivery": ["Delivered"],
}
def allowed(order):
    options = TRANSITIONS.get(order.status, [])
    # No refund workflow; do not permit paid online cancellations.
    return [s for s in options if not (s=="Cancelled" and order.payment_method=="ONLINE")]

def can_cancel(order):
    return (order.payment_method=="COD" and order.status in ("Placed","Confirmed")) or (order.status=="Pending payment" and not hasattr(order,"payment"))

def transition(order,status,customer=False):
    if status==order.status: return order
    choices = ["Cancelled"] if customer and can_cancel(order) else ([] if customer else allowed(order))
    if status not in choices: raise ValidationError("This order status change is not allowed.")
    order.status=status
    if status=="Delivered" and order.payment_method=="COD":order.payment_status="Paid"
    order.save(update_fields=["status","payment_status"])
    OrderEvent.objects.create(order=order,status=status)
    return order

def quantities_for(items):
    quantities={}
    for line in items:quantities[line["id"]]=quantities.get(line["id"],0)+line["qty"]
    if any(q>50 for q in quantities.values()):raise ValidationError("Maximum 50 portions per dish.")
    return quantities

def catalogue(rid,items,lock=False,require_open=True):
    qs=Restaurant.objects.select_for_update() if lock else Restaurant.objects
    restaurant=qs.filter(pk=rid).first()
    if not restaurant or (require_open and not restaurant.accepting_orders):raise ValidationError("Restaurant is unavailable or closed.")
    qty=quantities_for(items)
    dishes=restaurant.dishes.select_for_update() if lock else restaurant.dishes
    dishes={d.pk:d for d in dishes.filter(pk__in=qty,available=True)}
    if set(dishes)!=set(qty):raise ValidationError("A dish is unavailable or belongs to another restaurant.")
    return restaurant,qty,dishes

def quote(dishes,qty,code="",lock=False):
    subtotal=sum(dishes[id].price*q for id,q in qty.items())
    discount=0
    code=code.strip().upper()
    if code:
        coupons=Coupon.objects.select_for_update() if lock else Coupon.objects
        c=coupons.filter(code=code,active=True).first()
        if not c or (c.expires_at and c.expires_at<=timezone.now()) or subtotal<c.min_subtotal:
            raise ValidationError({"coupon_code":"Invalid, expired or minimum order not met."})
        discount=min(subtotal,c.max_discount,subtotal*c.percent//100)
    fee=settings.TIFFIN_DELIVERY_FEE
    tax=int((Decimal(subtotal-discount)*Decimal(settings.TIFFIN_TAX_PERCENT)/100).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
    return dict(subtotal=subtotal,delivery_fee=fee,tax=tax,discount=discount,coupon_code=code,total=subtotal-discount+fee+tax)

def cart_data(cart):
    rows=[{"id":x.dish_id,"restaurant":x.dish.restaurant_id,"name":x.dish.name,"price":x.dish.price,"qty":x.qty,"available":x.dish.available} for x in cart.items.select_related("dish").order_by("id")]
    return {"r":cart.restaurant_id if rows else None,"items":rows}
