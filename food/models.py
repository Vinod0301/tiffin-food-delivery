from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    cuisine = models.CharField(max_length=60)
    address = models.CharField(max_length=200, blank=True)
    delivery_time = models.PositiveIntegerField(default=30)
    is_open = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=True)
    opens_at = models.TimeField(null=True, blank=True)
    closes_at = models.TimeField(null=True, blank=True)

    @property
    def accepting_orders(self):
        if not self.is_open or not self.is_approved:
            return False
        if self.opens_at is None or self.closes_at is None or self.opens_at == self.closes_at:
            return True
        now = timezone.localtime().time()
        if self.opens_at < self.closes_at:
            return self.opens_at <= now < self.closes_at
        return now >= self.opens_at or now < self.closes_at

    owner = models.OneToOneField(User, null=True, blank=True, on_delete=models.SET_NULL)

class Dish(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="dishes")
    name = models.CharField(max_length=100)
    price = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    category = models.CharField(max_length=30, default="Main course", choices=[(c, c) for c in ("Starters", "Main course", "Desserts", "Drinks")])
    image = models.URLField(max_length=500, blank=True)
    description = models.CharField(max_length=300, blank=True)
    rating = models.FloatField(default=4.0, validators=[MinValueValidator(0), MaxValueValidator(5)])
    is_veg = models.BooleanField(null=True, blank=True, default=None)
    available = models.BooleanField(default=True)

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    # Formatted snapshot retained for pre-upgrade order history.
    address = models.CharField(max_length=600)
    recipient_name = models.CharField(max_length=100, blank=True, default="")
    house_number = models.CharField(max_length=60, blank=True, default="")
    street_address = models.CharField(max_length=200, blank=True, default="")
    landmark = models.CharField(max_length=100, blank=True, default="")
    city = models.CharField(max_length=80, blank=True, default="")
    state = models.CharField(max_length=80, blank=True, default="")
    pincode = models.CharField(max_length=6, blank=True, default="")
    mobile = models.CharField(max_length=10, blank=True, default="")
    subtotal = models.PositiveIntegerField(default=0)
    delivery_fee = models.PositiveIntegerField(default=0)
    tax = models.PositiveIntegerField(default=0)
    discount = models.PositiveIntegerField(default=0)
    coupon_code = models.CharField(max_length=40, blank=True, default="")
    total = models.PositiveIntegerField(default=0)
    payment_method = models.CharField(max_length=10, default="COD", choices=[("COD","Cash on delivery"),("ONLINE","Razorpay test")])
    payment_status = models.CharField(max_length=12, default="Pending", choices=[("Pending","Pending"),("Paid","Paid")])
    checkout_key = models.UUIDField(null=True, blank=True, unique=True)

    STATUSES = ["Pending payment", "Placed", "Confirmed", "Preparing", "Ready for pickup", "Out for delivery", "Delivered", "Cancelled"]
    status = models.CharField(max_length=20, default="Placed", choices=[(s,s) for s in STATUSES])
    created = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True, editable=False, db_index=True)

    def save(self, *args, **kwargs):
        # All normal writes (including Django admin) maintain delivery time.
        # Repeated saves of an already delivered order retain its timestamp.
        if self.status == "Delivered":
            if self.delivered_at is None:
                self.delivered_at = timezone.now()
        else:
            self.delivered_at = None
        if kwargs.get("update_fields") is not None and "status" in kwargs["update_fields"]:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"delivered_at"}
        super().save(*args, **kwargs)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=100)
    dish = models.ForeignKey(Dish, null=True, blank=True, on_delete=models.SET_NULL)
    price = models.PositiveIntegerField()
    qty = models.PositiveIntegerField()

class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="customer_profile")
    mobile = models.CharField(max_length=10, blank=True)

class SavedAddress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_addresses")
    label = models.CharField(max_length=10, choices=[(x,x) for x in ["Home","Work","Other"]], default="Home")
    is_default = models.BooleanField(default=False)
    recipient_name = models.CharField(max_length=100)
    house_number = models.CharField(max_length=60)
    street_address = models.CharField(max_length=200)
    landmark = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    pincode = models.CharField(max_length=6)
    mobile = models.CharField(max_length=10)

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    restaurant = models.ForeignKey(Restaurant, null=True, blank=True, on_delete=models.SET_NULL)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField(validators=[MinValueValidator(1),MaxValueValidator(50)])
    class Meta:
        constraints = [models.UniqueConstraint(fields=["cart","dish"],name="unique_cart_dish")]

class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True)
    percent = models.PositiveIntegerField(validators=[MinValueValidator(1),MaxValueValidator(100)])
    min_subtotal = models.PositiveIntegerField(default=0)
    max_discount = models.PositiveIntegerField(default=500)
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True,blank=True)

class OrderEvent(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["id"]

class Payment(models.Model):
    order = models.OneToOneField(Order,on_delete=models.CASCADE,related_name="payment")
    gateway_order_id = models.CharField(max_length=100, unique=True)
    gateway_payment_id = models.CharField(max_length=100,null=True,blank=True,unique=True)
    amount_paise = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

class Review(models.Model):
    order = models.OneToOneField(Order,on_delete=models.CASCADE,related_name="review")
    restaurant = models.ForeignKey(Restaurant,on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(5)])
    comment = models.CharField(max_length=500,blank=True)
    created = models.DateTimeField(auto_now_add=True)

