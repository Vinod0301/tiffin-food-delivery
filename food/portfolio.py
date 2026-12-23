import csv, io, re
from datetime import datetime, timedelta, time
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Sum, Count, Q, Avg
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.response import Response
from .models import *
from .serializers import DeliveryAddressSerializer, QuoteSerializer, LineInput, OrderSerializer, StatusSerializer, RestaurantSerializer
from .permissions import role,AdminOnly
from .commerce import catalogue,quote,cart_data,transition
from . import payments
User=get_user_model()

def customer(request):
    if role(request.user)!="user":raise PermissionDenied("Customer accounts only.")

class ProfileSerializer(serializers.Serializer):
    first_name=serializers.CharField(max_length=150,allow_blank=True,required=False)
    last_name=serializers.CharField(max_length=150,allow_blank=True,required=False)
    email=serializers.EmailField(allow_blank=True,required=False)
    mobile=serializers.RegexField(r"^[6-9][0-9]{9}$",allow_blank=True,required=False)

@api_view(["GET","PATCH"])
def profile(request):
    customer(request)
    u=request.user
    p,_=CustomerProfile.objects.get_or_create(user=u)
    if request.method=="PATCH":
        s=ProfileSerializer(data=request.data);s.is_valid(raise_exception=True)
        data=s.validated_data
        for name in ("first_name","last_name","email"):
            if name in data:setattr(u,name,data[name])
        u.save(update_fields=["first_name","last_name","email"])
        if "mobile" in data:p.mobile=data["mobile"];p.save(update_fields=["mobile"])
    return Response({"username":u.username,"first_name":u.first_name,"last_name":u.last_name,"email":u.email,"mobile":p.mobile})

@api_view(["POST"])
def password(request):
    customer(request)
    class Password(serializers.Serializer):
        current_password=serializers.CharField(trim_whitespace=False)
        new_password=serializers.CharField(trim_whitespace=False,min_length=8)
    s=Password(data=request.data);s.is_valid(raise_exception=True)
    u=request.user
    if not u.check_password(s.validated_data["current_password"]):raise ValidationError("Current password is incorrect.")
    try:validate_password(s.validated_data["new_password"],u)
    except DjangoValidationError as e:raise ValidationError(e.messages)
    u.set_password(s.validated_data["new_password"]);u.save(update_fields=["password"])
    # Revoke outstanding refresh tokens (already-issued access tokens expire normally).
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken,BlacklistedToken
    for token in OutstandingToken.objects.filter(user=u):BlacklistedToken.objects.get_or_create(token=token)
    return Response({"detail":"Password changed. Sign in again."})

class AddressSerializer(DeliveryAddressSerializer):
    id=serializers.IntegerField(read_only=True)
    label=serializers.ChoiceField(choices=["Home","Work","Other"],default="Home")
    is_default=serializers.BooleanField(default=False)

@api_view(["GET","POST","PATCH","DELETE"])
@transaction.atomic
def addresses(request,pk=None):
    customer(request)
    User.objects.select_for_update().get(pk=request.user.pk)
    qs=SavedAddress.objects.filter(user=request.user)
    if request.method=="GET":return Response(AddressSerializer(qs.order_by("-is_default","id"),many=True).data)
    if pk is not None:
        obj=get_object_or_404(qs,pk=pk)
        if request.method=="DELETE":
            obj.delete()
            if not qs.filter(is_default=True).exists():
                first=qs.first()
                if first:qs.filter(pk=first.pk).update(is_default=True)
            return Response(status=204)
        if request.method!="PATCH":raise ValidationError("Use PATCH to edit.")
        s=AddressSerializer(data=request.data,partial=True)
    else:
        if request.method!="POST":raise ValidationError("Use POST to create.")
        obj=None;s=AddressSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    data=dict(s.validated_data)
    if data.get("is_default") or not qs.exists():
        qs.update(is_default=False);data["is_default"]=True
    if obj:
        for k,v in data.items():setattr(obj,k,v)
        obj.save()
    else:obj=qs.create(user=request.user,**data)
    if not qs.filter(is_default=True).exists():qs.filter(pk=obj.pk).update(is_default=True);obj.refresh_from_db()
    return Response(AddressSerializer(obj).data,status=200 if pk else 201)

class CartInput(serializers.Serializer):
    restaurant=serializers.IntegerField(min_value=1,allow_null=True)
    items=LineInput(many=True,allow_empty=True,max_length=100)

@api_view(["GET","PUT"])
@transaction.atomic
def cart(request):
    customer(request)
    User.objects.select_for_update().get(pk=request.user.pk)
    c,_=Cart.objects.get_or_create(user=request.user)
    if request.method=="PUT":
        s=CartInput(data=request.data);s.is_valid(raise_exception=True)
        data=s.validated_data
        if data["items"]:
            r,qty,dishes=catalogue(data["restaurant"],data["items"],lock=True,require_open=False)
        else:r=None;qty={};dishes={}
        c.items.all().delete();c.restaurant=r;c.save(update_fields=["restaurant"])
        CartItem.objects.bulk_create([CartItem(cart=c,dish=dishes[id],qty=q) for id,q in qty.items()])
    return Response(cart_data(c))

@api_view(["POST"])
def checkout_quote(request):
    customer(request)
    s=QuoteSerializer(data=request.data);s.is_valid(raise_exception=True)
    d=s.validated_data
    _,qty,dishes=catalogue(d["restaurant"],d["items"])
    return Response({**quote(dishes,qty,d["coupon_code"]),"online_available":payments.configured()})

@api_view(["POST"])
@transaction.atomic
def cancel(request,pk):
    customer(request)
    o=get_object_or_404(Order.objects.select_for_update(),pk=pk,user=request.user)
    transition(o,"Cancelled",customer=True)
    return Response(OrderSerializer(o).data)

@api_view(["POST"])
@transaction.atomic
def reorder(request,pk):
    customer(request)
    User.objects.select_for_update().get(pk=request.user.pk)
    o=get_object_or_404(Order.objects.prefetch_related("items"),pk=pk,user=request.user)
    lines=[]
    for line in o.items.all():
        dish=o.restaurant.dishes.filter(pk=line.dish_id,available=True).first() if line.dish_id else o.restaurant.dishes.filter(name=line.name,available=True).order_by("id").first()
        if not dish:raise ValidationError(f"{line.name} is no longer available.")
        lines.append({"id":dish.id,"qty":line.qty})
    r,qty,dishes=catalogue(o.restaurant_id,lines,lock=True)
    c,_=Cart.objects.get_or_create(user=request.user);c.items.all().delete();c.restaurant=r;c.save(update_fields=["restaurant"])
    CartItem.objects.bulk_create([CartItem(cart=c,dish=dishes[id],qty=q) for id,q in qty.items()])
    return Response(cart_data(c))

def mark_paid(order,payment,provider):
    pid=provider.get("id")
    if not isinstance(pid,str) or not re.fullmatch(r"pay_[A-Za-z0-9]+",pid):raise ValidationError("Invalid gateway payment ID.")
    if not payments.captured(provider,payment.gateway_order_id,payment.amount_paise):raise ValidationError("Payment has not been captured for the correct amount.")
    if Payment.objects.exclude(pk=payment.pk).filter(gateway_payment_id=pid).exists():raise ValidationError("Payment already used.")
    payment.gateway_payment_id=pid;payment.save(update_fields=["gateway_payment_id"])
    order.payment_status="Paid";order.status="Placed";order.save(update_fields=["payment_status","status"]);OrderEvent.objects.create(order=order,status="Placed")

@api_view(["POST"])
@transaction.atomic
def pay(request,pk):
    customer(request)
    o=get_object_or_404(Order.objects.select_for_update(),pk=pk,user=request.user)
    if o.payment_method!="ONLINE" or o.status!="Pending payment":raise ValidationError("Order is not awaiting online payment.")
    p=Payment.objects.filter(order=o).first()
    if not p:
        data=payments.gateway("orders",{"amount":o.total*100,"currency":"INR","receipt":f"tiffin-{o.pk}"})
        gid=data.get("id","")
        if not gid.startswith("order_") or data.get("amount")!=o.total*100 or data.get("currency")!="INR":raise ValidationError("Unexpected payment gateway response.")
        p=Payment.objects.create(order=o,gateway_order_id=gid,amount_paise=o.total*100)
    else:
        # Recovery if the browser was closed after a captured payment.
        for provider in payments.gateway(f"orders/{p.gateway_order_id}/payments").get("items",[]):
            if payments.captured(provider,p.gateway_order_id,p.amount_paise):
                mark_paid(o,p,provider);return Response({"paid":True})
    return Response({"key":settings.RAZORPAY_KEY_ID,"order_id":p.gateway_order_id,"amount":p.amount_paise,"currency":"INR","paid":False})

@api_view(["POST"])
@transaction.atomic
def verify_payment(request,pk):
    customer(request)
    o=get_object_or_404(Order.objects.select_for_update(),pk=pk,user=request.user)
    p=get_object_or_404(Payment,order=o)
    if o.payment_status=="Paid":return Response(OrderSerializer(o).data)
    if o.status!="Pending payment":raise ValidationError("Order not awaiting payment.")
    pid=request.data.get("razorpay_payment_id","")
    sig=request.data.get("razorpay_signature","")
    if not isinstance(pid,str) or not isinstance(sig,str) or not re.fullmatch(r"pay_[A-Za-z0-9]+",pid) or not payments.is_valid_signature(p.gateway_order_id,pid,sig):
        raise ValidationError("Invalid payment signature.")
    provider=payments.gateway("payments/"+pid)
    if provider.get("id")!=pid:raise ValidationError("Payment ID mismatch.")
    mark_paid(o,p,provider)
    return Response(OrderSerializer(o).data)

class ReviewInput(serializers.Serializer):
    rating=serializers.IntegerField(min_value=1,max_value=5)
    comment=serializers.CharField(max_length=500,allow_blank=True,default="")

@api_view(["POST"])
@transaction.atomic
def review_order(request,pk):
    customer(request)
    order=get_object_or_404(Order.objects.select_for_update(),pk=pk,user=request.user)
    if order.status!="Delivered" or hasattr(order,"review"):raise ValidationError("Only one review per delivered order is allowed.")
    s=ReviewInput(data=request.data);s.is_valid(raise_exception=True)
    Review.objects.create(order=order,restaurant=order.restaurant,user=request.user,**s.validated_data)
    return Response({"detail":"Review submitted."},status=201)

@api_view(["GET"])
@permission_classes([AllowAny])
def reviews(request,rid):
    r=get_object_or_404(Restaurant,pk=rid)
    if not r.is_approved and not (request.user.is_authenticated and (request.user.is_superuser or r.owner_id==request.user.id)):raise PermissionDenied()
    qs=r.reviews.select_related("user").order_by("-created")
    return Response({"rating":qs.aggregate(avg=Avg("rating"))["avg"],"count":qs.count(),"reviews":[{"id":x.id,"username":x.user.username,"rating":x.rating,"comment":x.comment,"created":x.created} for x in qs[:100]]})

class CouponSerializer(serializers.ModelSerializer):
    code=serializers.RegexField(r"^[A-Za-z0-9_-]{3,40}$")
    class Meta:
        model=Coupon
        fields="__all__"
    def validate_code(self,value):
        value=value.upper()
        qs=Coupon.objects.filter(code=value)
        if self.instance:qs=qs.exclude(pk=self.instance.pk)
        if qs.exists():raise serializers.ValidationError("Coupon code already exists.")
        return value

@api_view(["GET","POST","PATCH","DELETE"])
@permission_classes([AdminOnly])
def coupons(request,pk=None):
    if request.method=="GET":return Response(CouponSerializer(Coupon.objects.order_by("code"),many=True).data)
    if pk:
        obj=get_object_or_404(Coupon,pk=pk)
        if request.method=="DELETE":obj.delete();return Response(status=204)
        if request.method!="PATCH":raise ValidationError("Use PATCH.")
        s=CouponSerializer(obj,data=request.data,partial=True)
    else:
        if request.method!="POST":raise ValidationError("Use POST.")
        s=CouponSerializer(data=request.data)
    s.is_valid(raise_exception=True);s.save()
    return Response(s.data,status=200 if pk else 201)

@api_view(["PATCH"])
@permission_classes([AdminOnly])
def approval(request,rid):
    r=get_object_or_404(Restaurant,pk=rid)
    s=serializers.BooleanField()
    r.is_approved=s.run_validation(request.data.get("is_approved"));r.save(update_fields=["is_approved"])
    return Response(RestaurantSerializer(r).data)

@api_view(["PATCH"])
@permission_classes([AdminOnly])
def account(request,pk):
    u=get_object_or_404(User,pk=pk,is_superuser=False)
    u.is_active=serializers.BooleanField().run_validation(request.data.get("is_active"));u.save(update_fields=["is_active"])
    return Response({"id":u.id,"is_active":u.is_active})

def sales_rows():
    return list(Restaurant.objects.annotate(revenue=Sum("order__total",filter=Q(order__status="Delivered")),delivered_orders=Count("order",filter=Q(order__status="Delivered"))).order_by("-revenue","id").values("id","name","is_approved","is_open","revenue","delivered_orders"))

@api_view(["GET"])
@permission_classes([AdminOnly])
def analytics(request):
    active=Restaurant.objects.filter(is_approved=True,is_open=True).count()
    total=Restaurant.objects.count()
    rows=sales_rows()
    return Response({"customers":User.objects.filter(is_superuser=False,restaurant__isnull=True).count(),"restaurants":total,"active":active,"inactive":total-active,"pending_approval":Restaurant.objects.filter(is_approved=False).count(),"orders":Order.objects.count(),"revenue":sum(x["revenue"] or 0 for x in rows),"restaurant_sales":rows})

def csv_cell(value):
    # Protect exports opened in spreadsheet applications from formula injection.
    s=str(value)
    return "'"+s if s.startswith(("=","+","-","@","\t","\r")) else s

@api_view(["GET"])
@permission_classes([AdminOnly])
def sales_report(request):
    response=HttpResponse(content_type="text/csv")
    response["Content-Disposition"]='attachment; filename="tiffin-sales.csv"'
    writer=csv.writer(response);writer.writerow(["Restaurant","Approved","Open","Delivered orders","Gross delivered revenue INR"])
    for r in sales_rows():writer.writerow([csv_cell(r["name"]),r["is_approved"],r["is_open"],r["delivered_orders"],r["revenue"] or 0])
    return response

@api_view(["GET"])
def invoice(request,pk):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from xml.sax.saxutils import escape
    o=get_object_or_404(Order.objects.select_related("restaurant","user").prefetch_related("items"),pk=pk)
    if not (o.user_id==request.user.id or request.user.is_superuser or o.restaurant.owner_id==request.user.id):raise PermissionDenied()
    if o.status in ("Pending payment","Cancelled"):raise ValidationError("Invoice unavailable for this order.")
    buf=io.BytesIO();styles=getSampleStyleSheet()
    para=lambda text:Paragraph(escape(str(text)),styles["Normal"])
    story=[Paragraph("Tiffin | Order invoice",styles["Title"]),para(f"Order #{o.id} - {o.restaurant.name}"),para(f"Status: {o.status} · Payment: {o.payment_method} / {o.payment_status}"),para(f"Customer: {o.recipient_name or o.user.username}"),para(o.address),Spacer(1,12)]
    rows=[["Dish","Qty","Unit INR","Amount INR"]]+[[para(i.name),str(i.qty),str(i.price),str(i.price*i.qty)] for i in o.items.all()]
    table=Table(rows,colWidths=[225,50,75,85],repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#14533c")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("BOTTOMPADDING",(0,0),(-1,-1),8),("LINEBELOW",(0,0),(-1,-1),.4,colors.lightgrey)]))
    story += [table,Spacer(1,12)]+[para(f"{label}: INR {value}") for label,value in [("Subtotal",o.subtotal),("Delivery",o.delivery_fee),("Demo tax",o.tax),("Discount",o.discount),("Total",o.total)]]
    story.append(para("Portfolio demonstration receipt; not a statutory tax invoice."))
    SimpleDocTemplate(buf).build(story)
    response=HttpResponse(buf.getvalue(),content_type="application/pdf")
    response["Content-Disposition"]=f'attachment; filename="tiffin-order-{o.id}.pdf"'
    return response
