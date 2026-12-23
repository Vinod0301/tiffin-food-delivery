from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from .models import Restaurant, Dish, Order, OrderItem, OrderEvent, Cart, Review
from .commerce import catalogue, quote, allowed, can_cancel
from django.db.models import Avg
from .permissions import role
User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    def get_role(self, user): return role(user)
    class Meta:
        model = User
        fields = ("id","username","role","is_active")

class CredentialsSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)
    class Meta:
        model = User
        fields = ("username","password")
    def validate(self, attrs):
        try: validate_password(attrs["password"], User(username=attrs["username"]))
        except DjangoValidationError as exc: raise serializers.ValidationError({"password":exc.messages})
        return attrs
    def create(self, data): return User.objects.create_user(**data)

class RestaurantSerializer(serializers.ModelSerializer):
    accepting_orders = serializers.BooleanField(read_only=True)
    rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    def get_rating(self,obj): return obj.reviews.aggregate(avg=Avg("rating"))["avg"]
    def get_review_count(self,obj): return obj.reviews.count()
    def validate(self,data):
        start=data.get("opens_at",getattr(self.instance,"opens_at",None))
        end=data.get("closes_at",getattr(self.instance,"closes_at",None))
        if (start is None)!=(end is None):raise serializers.ValidationError("Set both opening and closing times, or clear both.")
        return data
    class Meta:
        model = Restaurant
        fields = ("id","name","cuisine","address","delivery_time","is_open","is_approved","opens_at","closes_at","accepting_orders","rating","review_count")
        extra_kwargs = {"delivery_time":{"min_value":1},"is_approved":{"read_only":True}}

class RestaurantCreateSerializer(RestaurantSerializer):
    username = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    class Meta(RestaurantSerializer.Meta):
        fields = RestaurantSerializer.Meta.fields + ("username","password")
    def validate(self, attrs):
        credentials = CredentialsSerializer(data={k:attrs[k] for k in ("username","password")})
        credentials.is_valid(raise_exception=True)
        return attrs
    @transaction.atomic
    def create(self, data):
        owner = User.objects.create_user(username=data.pop("username"),password=data.pop("password"))
        return Restaurant.objects.create(owner=owner, is_approved=False, **data)

class DishSerializer(serializers.ModelSerializer):
    restaurant = serializers.PrimaryKeyRelatedField(read_only=True)
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True)
    delivery_time = serializers.IntegerField(source="restaurant.delivery_time", read_only=True)
    class Meta:
        model = Dish
        fields = ("id","restaurant","restaurant_name","delivery_time","name","price","category","image","description","rating","available","is_veg")
        read_only_fields = ("rating",)

class DishFilters(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, max_length=100)
    veg = serializers.ChoiceField(choices=["veg","nonveg","unknown"],required=False)
    min_price = serializers.IntegerField(min_value=0,required=False)
    max_price = serializers.IntegerField(min_value=0,required=False)
    min_rating = serializers.FloatField(min_value=0,max_value=5,required=False)
    def validate(self, data):
        if data.get("min_price",0) > data.get("max_price",float("inf")):
            raise serializers.ValidationError("Minimum price exceeds maximum price.")
        return data

class LineInput(serializers.Serializer):
    id = serializers.IntegerField(min_value=1)
    qty = serializers.IntegerField(min_value=1,max_value=50)

class DeliveryAddressSerializer(serializers.Serializer):
    recipient_name = serializers.CharField(max_length=100)
    house_number = serializers.CharField(max_length=60)
    street_address = serializers.CharField(max_length=200)
    landmark = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=80)
    state = serializers.CharField(max_length=80)
    pincode = serializers.RegexField(r"^[1-9][0-9]{5}$", error_messages={"invalid":"Enter a valid 6-digit Indian PIN code."})
    mobile = serializers.RegexField(r"^[6-9][0-9]{9}$", error_messages={"invalid":"Enter a valid 10-digit Indian mobile number."})

class QuoteSerializer(serializers.Serializer):
    restaurant = serializers.IntegerField(min_value=1)
    items = LineInput(many=True,allow_empty=False,max_length=100)
    coupon_code = serializers.CharField(max_length=40,required=False,allow_blank=True,default="")

class OrderCreateSerializer(QuoteSerializer):
    delivery_address = DeliveryAddressSerializer()
    payment_method = serializers.ChoiceField(choices=["COD","ONLINE"],default="COD")
    checkout_key = serializers.UUIDField(required=False)
    @transaction.atomic
    def create(self, data):
        from django.conf import settings
        user=self.context["request"].user
        User.objects.select_for_update().get(pk=user.pk)
        key=data.get("checkout_key")
        if key:
            old=Order.objects.filter(checkout_key=key).first()
            if old:
                if old.user_id!=user.id:raise serializers.ValidationError("Invalid checkout key.")
                return old
        method=data["payment_method"]
        if method=="ONLINE" and not (settings.RAZORPAY_KEY_ID.startswith("rzp_test_") and settings.RAZORPAY_KEY_SECRET):
            raise serializers.ValidationError("Razorpay test credentials are not configured. Choose COD.")
        restaurant,qty,dishes=catalogue(data["restaurant"],data["items"],lock=True)
        bill=quote(dishes,qty,data["coupon_code"],lock=True)
        if method=="ONLINE" and bill["total"]<1:raise serializers.ValidationError("Online payment requires a positive total.")
        delivery=data["delivery_address"]
        address=", ".join(filter(None,[delivery["house_number"],delivery["street_address"],delivery["landmark"],delivery["city"],delivery["state"],delivery["pincode"]]))
        status="Pending payment" if method=="ONLINE" else "Placed"
        order=Order.objects.create(user=user,restaurant=restaurant,address=address,**delivery,**bill,payment_method=method,status=status,checkout_key=key)
        OrderItem.objects.bulk_create([OrderItem(order=order,dish=dishes[id],name=dishes[id].name,price=dishes[id].price,qty=q) for id,q in qty.items()])
        OrderEvent.objects.create(order=order,status=status)
        cart=Cart.objects.filter(user=user).first()
        if cart:
            cart.items.all().delete();cart.restaurant=None;cart.save(update_fields=["restaurant"])
        return order

class OrderSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.username")
    restaurant = serializers.CharField(source="restaurant.name")
    items = serializers.SerializerMethodField()
    delivery_address = serializers.SerializerMethodField()
    restaurant_id = serializers.IntegerField(read_only=True)
    timeline = serializers.SerializerMethodField()
    next_statuses = serializers.SerializerMethodField()
    reviewed = serializers.SerializerMethodField()
    can_cancel = serializers.SerializerMethodField()
    def get_can_cancel(self,order):return can_cancel(order)
    def get_timeline(self,order):
        events=[{"status":x.status,"created_at":x.created_at} for x in order.events.all()]
        return events or [{"status":order.status,"created_at":order.created}]
    def get_next_statuses(self,order):return allowed(order)
    def get_reviewed(self,order):return hasattr(order,"review")
    def get_delivery_address(self, order):
        return {name:getattr(order,name) for name in DeliveryAddressSerializer().fields} if order.house_number else None
    def get_items(self, order): return ", ".join(f"{i.qty} × {i.name}" for i in order.items.all())
    class Meta:
        model = Order
        fields = ("id","user","restaurant","address","total","status","created","delivered_at","items","delivery_address","restaurant_id","subtotal","delivery_fee","tax","discount","coupon_code","payment_method","payment_status","timeline","next_statuses","reviewed","can_cancel")

class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.STATUSES)
