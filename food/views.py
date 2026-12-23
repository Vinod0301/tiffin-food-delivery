from django.contrib.auth import authenticate, get_user_model
from django.db.models import Q, Sum, Count, F
from django.db import transaction
from django.utils import timezone
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, AuthenticationFailed, ValidationError
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from .models import Restaurant, Dish, Order
from .permissions import role, AdminOnly, RestaurantManager
from .serializers import *
from .commerce import transition
User = get_user_model()

class AuthThrottle(SimpleRateThrottle):
    scope = "auth"
    def get_cache_key(self, request, view):
        return self.cache_format % {"scope":self.scope,"ident":self.get_ident(request)}

def session(user):
    refresh = RefreshToken.for_user(user)
    return {"access":str(refresh.access_token),"refresh":str(refresh),**profile(user)}

def profile(user):
    return {"username":user.username,"role":role(user),"restaurant":Restaurant.objects.filter(owner=user).values_list("id",flat=True).first()}

def manager(request,obj):
    if not RestaurantManager().has_object_permission(request,None,obj):
        raise PermissionDenied("Not your restaurant.")

def admin_only(request):
    if not AdminOnly().has_permission(request,None): raise PermissionDenied()

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def login(request):
    user = authenticate(request,username=request.data.get("username",""),password=request.data.get("password",""))
    if not user: raise AuthenticationFailed("Wrong username or password.")
    return Response(session(user))

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def register(request):
    s = CredentialsSerializer(data=request.data); s.is_valid(raise_exception=True)
    return Response(session(s.save()),status=201)

@api_view(["GET"])
def me(request): return Response(profile(request.user))

@api_view(["POST"])
@permission_classes([AllowAny])
def logout(request):
    try: RefreshToken(request.data.get("refresh","")).blacklist()
    except TokenError: pass
    return Response(status=204)

@api_view(["GET","POST"])
@permission_classes([AllowAny])
def restaurants(request):
    if request.method == "POST":
        admin_only(request)
        s = RestaurantCreateSerializer(data=request.data); s.is_valid(raise_exception=True); s.save()
    qs = Restaurant.objects.order_by("id")
    if role(request.user) not in ("admin","owner"): qs=qs.filter(is_approved=True)
    return Response(RestaurantSerializer(qs,many=True).data)

@api_view(["PATCH","DELETE"])
def restaurant_detail(request,pk):
    r = get_object_or_404(Restaurant,pk=pk)
    if request.method == "DELETE":
        admin_only(request)
        r.is_approved=False;r.is_open=False;r.save(update_fields=["is_approved","is_open"])
    else:
        manager(request,r)
        s=RestaurantSerializer(r,data=request.data,partial=True); s.is_valid(raise_exception=True); s.save()
    return Response(RestaurantSerializer(Restaurant.objects.order_by("id"),many=True).data)

@api_view(["GET","POST"])
@permission_classes([AllowAny])
def dishes(request,rid):
    r=get_object_or_404(Restaurant,pk=rid)
    if request.method=="POST":
        manager(request,r)
        s=DishSerializer(data=request.data); s.is_valid(raise_exception=True); s.save(restaurant=r)
    can_manage=RestaurantManager().has_object_permission(request,None,r)
    if not r.is_approved and not can_manage: raise PermissionDenied("Restaurant unavailable.")
    qs=r.dishes.select_related("restaurant").order_by("id")
    if not can_manage: qs=qs.filter(available=True)
    return Response(DishSerializer(qs,many=True).data)

@api_view(["GET"])
@permission_classes([AllowAny])
def search(request):
    f=DishFilters(data=request.query_params); f.is_valid(raise_exception=True); v=f.validated_data
    now=timezone.localtime().time()
    hours=Q(restaurant__opens_at__isnull=True)|Q(restaurant__closes_at__isnull=True)|Q(restaurant__opens_at=F("restaurant__closes_at"))|Q(restaurant__opens_at__lt=F("restaurant__closes_at"),restaurant__opens_at__lte=now,restaurant__closes_at__gt=now)|(Q(restaurant__opens_at__gt=F("restaurant__closes_at"))&(Q(restaurant__opens_at__lte=now)|Q(restaurant__closes_at__gt=now)))
    qs=Dish.objects.filter(hours,available=True,restaurant__is_open=True,restaurant__is_approved=True).select_related("restaurant").order_by("-rating","id")
    if v.get("q"):
        q=v["q"]; qs=qs.filter(Q(name__icontains=q)|Q(description__icontains=q)|Q(restaurant__name__icontains=q)|Q(restaurant__cuisine__icontains=q))
    if "veg" in v: qs=qs.filter(is_veg={"veg":True,"nonveg":False,"unknown":None}[v["veg"]])
    for key,field in [("min_price","price__gte"),("max_price","price__lte"),("min_rating","rating__gte")]:
        if key in v: qs=qs.filter(**{field:v[key]})
    from rest_framework.pagination import PageNumberPagination
    paginator=PageNumberPagination(); paginator.page_size=24
    page=paginator.paginate_queryset(qs,request)
    return paginator.get_paginated_response(DishSerializer(page,many=True).data)

@api_view(["PATCH","DELETE"])
def dish_detail(request,pk):
    d=get_object_or_404(Dish,pk=pk); manager(request,d)
    if request.method=="DELETE": d.delete(); return Response(status=204)
    s=DishSerializer(d,data=request.data,partial=True); s.is_valid(raise_exception=True); s.save()
    return Response(s.data)

@api_view(["GET","POST"])
def orders(request):
    who=role(request.user)
    if request.method=="POST":
        if who!="user": raise PermissionDenied("Only customers can order.")
        s=OrderCreateSerializer(data=request.data,context={"request":request}); s.is_valid(raise_exception=True)
        return Response(OrderSerializer(s.save()).data,status=201)
    qs=Order.objects.select_related("user","restaurant").prefetch_related("items","events").order_by("-id")
    if who=="owner": qs=qs.filter(restaurant__owner=request.user).exclude(status="Pending payment")
    elif who=="user": qs=qs.filter(user=request.user)
    return Response(OrderSerializer(qs,many=True).data)

@api_view(["PATCH"])
@transaction.atomic
def order_detail(request,pk):
    o=get_object_or_404(Order.objects.select_for_update(),pk=pk); manager(request,o)
    s=StatusSerializer(data=request.data); s.is_valid(raise_exception=True)
    transition(o,s.validated_data["status"])
    return Response(OrderSerializer(o).data)

@api_view(["GET","DELETE"])
@permission_classes([AdminOnly])
def users(request,pk=None):
    if request.method=="DELETE":
        u=get_object_or_404(User,pk=pk)
        if u.is_superuser: raise PermissionDenied("Admins cannot be deleted here.")
        u.is_active=False;u.save(update_fields=["is_active"])
    return Response(UserSerializer(User.objects.order_by("id"),many=True).data)


@api_view(["GET"])
def restaurant_revenue(request, rid):
    restaurant = get_object_or_404(Restaurant, pk=rid)
    manager(request, restaurant)
    tz = ZoneInfo("Asia/Kolkata")
    today = timezone.localdate(timezone=tz)
    try:
        selected = date.fromisoformat(request.query_params.get("date", today.isoformat()))
        if selected > today or selected < date(1900, 1, 8):
            raise ValueError
    except ValueError:
        raise ValidationError({"date":"Choose a valid date no later than today."})
    orders = Order.objects.filter(restaurant=restaurant, status="Delivered", delivered_at__isnull=False)
    def stats(qs):
        result = qs.aggregate(revenue=Sum("total"), orders=Count("id"))
        return {"revenue":result["revenue"] or 0, "orders":result["orders"]}
    def day_stats(day):
        start = datetime.combine(day, time.min, tzinfo=tz)
        end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=tz)
        return {"date":day.isoformat(), **stats(orders.filter(delivered_at__gte=start, delivered_at__lt=end))}
    daily = [day_stats(selected - timedelta(days=i)) for i in range(6, -1, -1)]
    return Response({"restaurant":restaurant.name, "currency":"INR", "timezone":"Asia/Kolkata",
                     "today":day_stats(today), "selected":daily[-1],
                     "all_time":stats(orders), "weekly":stats(orders.filter(delivered_at__gte=datetime.combine(today-timedelta(days=today.weekday()),time.min,tzinfo=tz))), "monthly":stats(orders.filter(delivered_at__gte=datetime.combine(today.replace(day=1),time.min,tzinfo=tz))), "daily":daily})
