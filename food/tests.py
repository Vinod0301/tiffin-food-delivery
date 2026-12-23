import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from rest_framework.test import APIClient
from .models import Restaurant,Dish,Order,OrderItem

pytestmark=pytest.mark.django_db

@pytest.fixture(autouse=True)
def clear_cache(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    cache.clear()
    yield
    cache.clear()

@pytest.fixture
def setup():
    customer=User.objects.create_user("customer",password="TestPass!2026")
    other=User.objects.create_user("other",password="TestPass!2026")
    owner=User.objects.create_user("owner",password="TestPass!2026")
    owner2=User.objects.create_user("owner2",password="TestPass!2026")
    admin=User.objects.create_superuser("admin",password="TestPass!2026")
    r=Restaurant.objects.create(name="Rasoi",cuisine="Indian",owner=owner)
    r2=Restaurant.objects.create(name="Wok",cuisine="Chinese",owner=owner2)
    d=Dish.objects.create(name="Paneer tikka",restaurant=r,price=125,is_veg=True,rating=4.5)
    d2=Dish.objects.create(name="Chicken tikka",restaurant=r2,price=200,is_veg=False,rating=4.8)
    return customer,other,owner,owner2,admin,r,r2,d,d2

def logged(user):
    c=APIClient()
    response=c.post("/api/auth/login",{"username":user.username,"password":"TestPass!2026"},format="json")
    assert response.status_code==200,response.data
    c.credentials(HTTP_AUTHORIZATION="Bearer "+response.data["access"])
    return c,response.data

def test_login_and_refresh(setup):
    c,data=logged(setup[0])
    assert c.get("/api/auth/me").data["role"]=="user"
    c.credentials()
    refreshed=c.post("/api/auth/refresh",{"refresh":data["refresh"]},format="json")
    assert refreshed.status_code==200
    assert c.post("/api/auth/refresh",{"refresh":data["refresh"]},format="json").status_code==401
    c.credentials(HTTP_AUTHORIZATION="Bearer "+refreshed.data["access"])
    assert c.get("/api/auth/me").status_code==200
    assert c.post("/api/auth/logout",{"refresh":refreshed.data["refresh"]},format="json").status_code==204
    assert c.post("/api/auth/refresh",{"refresh":refreshed.data["refresh"]},format="json").status_code==401

def test_wrong_password(setup):
    assert APIClient().post("/api/auth/login",{"username":"customer","password":"bad"},format="json").status_code==401

def test_registration_and_passwords():
    c=APIClient()
    assert c.post("/api/auth/register",{"username":"new_person","password":"12345678"},format="json").status_code==400
    response=c.post("/api/auth/register",{"username":"new_person","password":"Zebra!7291Tulip"},format="json")
    assert response.status_code==201,response.data
    assert response.data["role"]=="user"

def test_anonymous_permissions(setup):
    c=APIClient()
    assert c.get("/api/orders").status_code==401
    assert c.get("/api/restaurants").status_code==200

def test_customer_cannot_manage(setup):
    c,_=logged(setup[0])
    r,d=setup[5],setup[7]
    assert c.patch(f"/api/dishes/{d.pk}",{"price":1},format="json").status_code==403
    assert c.get("/api/users").status_code==403
    assert c.delete(f"/api/restaurants/{r.pk}").status_code==403
    assert c.post("/api/restaurants",{},format="json").status_code==403

def test_owner_scope_and_admin(setup):
    c,_=logged(setup[2]);d,d2=setup[7:]
    assert c.patch(f"/api/dishes/{d.pk}",{"price":140},format="json").status_code==200
    assert c.patch(f"/api/dishes/{d2.pk}",{"price":1},format="json").status_code==403
    assert c.post(f"/api/restaurants/{setup[6].pk}/dishes",{"name":"X","price":30},format="json").status_code==403
    admin,_=logged(setup[4])
    assert admin.get("/api/users").status_code==200
    assert admin.patch(f"/api/dishes/{d2.pk}",{"price":220},format="json").status_code==200

def order_payload(r,d,qty=2):
    return {"restaurant":r.pk,"delivery_address":{"recipient_name":"Test Customer","house_number":"12","street_address":"Market Road","landmark":"Near park","city":"Lucknow","state":"Uttar Pradesh","pincode":"226001","mobile":"9876543210"},"total":1,"items":[{"id":d.pk,"qty":qty,"price":1}]}

def test_order_total_is_server_calculated(setup):
    c,_=logged(setup[0]);r,d=setup[5],setup[7]
    response=c.post("/api/orders",order_payload(r,d),format="json")
    assert response.status_code==201,response.data
    assert response.data["total"]==293
    order=Order.objects.get();assert order.total==293
    assert order.items.get().price==125
    d.price=999;d.save()
    assert order.items.get().price==125

def test_order_visibility_and_status(setup):
    c,_=logged(setup[0]);r,d=setup[5],setup[7]
    o=c.post("/api/orders",order_payload(r,d),format="json").data
    other,_=logged(setup[1]); owner,_=logged(setup[2]);wrong,_=logged(setup[3]);admin,_=logged(setup[4])
    assert other.get("/api/orders").data==[]
    assert wrong.get("/api/orders").data==[]
    assert len(owner.get("/api/orders").data)==1
    assert len(admin.get("/api/orders").data)==1
    assert c.patch(f'/api/orders/{o["id"]}',{"status":"Delivered"},format="json").status_code==403
    assert wrong.patch(f'/api/orders/{o["id"]}',{"status":"Delivered"},format="json").status_code==403
    assert owner.patch(f'/api/orders/{o["id"]}',{"status":"Confirmed"},format="json").status_code==200

@pytest.mark.parametrize("bad_case",["other_restaurant","sold_out","negative","duplicate","closed"])
def test_invalid_orders_atomic(setup,bad_case):
    c,_=logged(setup[0]);r,d,d2=setup[5],setup[7],setup[8]
    payload=order_payload(r,d)
    if bad_case=="other_restaurant":payload["items"].append({"id":d2.pk,"qty":1})
    if bad_case=="sold_out":d.available=False;d.save()
    if bad_case=="negative":payload["items"][0]["qty"]=-1
    if bad_case=="duplicate":payload["items"]=[{"id":d.pk,"qty":40},{"id":d.pk,"qty":40}]
    if bad_case=="closed":r.is_open=False;r.save()
    assert c.post("/api/orders",payload,format="json").status_code==400
    assert Order.objects.count()==OrderItem.objects.count()==0

def test_global_search_filters(setup):
    c=APIClient()
    assert c.get("/api/dishes",{"q":"tikka"}).data["count"]==2
    assert c.get("/api/dishes",{"q":"tikka","veg":"veg","max_price":150,"min_rating":4}).data["count"]==1
    assert c.get("/api/dishes",{"veg":"nonveg","min_price":180}).data["results"][0]["name"]=="Chicken tikka"
    assert c.get("/api/dishes",{"min_price":500,"max_price":100}).status_code==400
    setup[8].available=False;setup[8].save()
    assert c.get("/api/dishes").data["count"]==1

def test_original_sample_data():
    call_command("seed")
    assert Restaurant.objects.count()==15
    assert Dish.objects.count()==600
    assert Dish.objects.filter(is_veg=True).exists()
    assert Dish.objects.filter(is_veg=False).exists()
    call_command("seed")
    assert Dish.objects.count()==600

def test_structured_address_saved_and_returned(setup):
    c,_=logged(setup[0]);owner,_=logged(setup[2]);r,d=setup[5],setup[7]
    payload=order_payload(r,d)
    response=c.post("/api/orders",payload,format="json")
    assert response.status_code==201,response.data
    assert response.data["delivery_address"]==payload["delivery_address"]
    order=Order.objects.get()
    assert order.mobile=="9876543210" and order.pincode=="226001"
    assert "Market Road" in order.address
    assert owner.get("/api/orders").data[0]["delivery_address"]["mobile"]=="9876543210"

@pytest.mark.parametrize("field,value",[
    ("mobile","12345"),("mobile","abcdefgxyz"),("pincode","123"),("pincode","012345"),
    ("house_number",""),("street_address",""),("recipient_name",""),("city",""),("state","")
])
def test_invalid_delivery_address(setup,field,value):
    c,_=logged(setup[0]);payload=order_payload(setup[5],setup[7])
    payload["delivery_address"][field]=value
    response=c.post("/api/orders",payload,format="json")
    assert response.status_code==400,response.data
    assert field in response.data["delivery_address"]
    assert Order.objects.count()==0

def test_revenue_scope_and_empty(setup):
    r=setup[5];url=f"/api/restaurants/{r.pk}/revenue"
    assert APIClient().get(url).status_code==401
    for user in (setup[0],setup[3]):
        c,_=logged(user);assert c.get(url).status_code==403
    for user in (setup[2],setup[4]):
        c,_=logged(user);response=c.get(url)
        assert response.status_code==200
        assert response.data["all_time"]=={"revenue":0,"orders":0}
        assert len(response.data["daily"])==7

def test_revenue_ist_and_delivered_only(setup):
    customer,_,owner,_,_,r,r2,_,_=setup
    tz=ZoneInfo("Asia/Kolkata");today=timezone.localdate(timezone=tz)
    midnight=datetime.combine(today,time.min,tzinfo=tz)
    def make(restaurant,status,total,stamp=None):
        o=Order.objects.create(user=customer,restaurant=restaurant,address="Legacy address",status=status,total=total)
        if stamp:Order.objects.filter(pk=o.pk).update(delivered_at=stamp)
        return o
    make(r,"Delivered",300,midnight+timedelta(minutes=1))
    make(r,"Delivered",100,midnight-timedelta(minutes=1))
    make(r,"Placed",700)
    make(r,"Cancelled",900)
    make(r2,"Delivered",500,midnight+timedelta(minutes=1))
    c,_=logged(owner);url=f"/api/restaurants/{r.pk}/revenue"
    data=c.get(url).data
    assert data["today"]["revenue"]==300
    assert data["all_time"]=={"revenue":400,"orders":2}
    assert data["daily"][-2]["revenue"]==100
    yesterday=(today-timedelta(days=1)).isoformat()
    assert c.get(url,{"date":yesterday}).data["selected"]["revenue"]==100
    assert c.get(url,{"date":"invalid"}).status_code==400
    assert c.get(url,{"date":(today+timedelta(days=1)).isoformat()}).status_code==400

def test_revenue_changes_when_status_changes(setup):
    customer,_,owner,*_=setup
    r,d=setup[5],setup[7];c,_=logged(customer);staff,_=logged(owner)
    order=c.post("/api/orders",order_payload(r,d),format="json").data
    url=f"/api/orders/{order['id']}";revenue=f"/api/restaurants/{r.pk}/revenue"
    assert staff.get(revenue).data["all_time"]["revenue"]==0
    assert staff.patch(url,{"status":"Delivered"},format="json").status_code==400
    for status in ["Confirmed","Preparing","Ready for pickup","Out for delivery","Delivered"]:
        assert staff.patch(url,{"status":status},format="json").status_code==200
    stamp=Order.objects.get().delivered_at
    assert stamp is not None
    staff.patch(url,{"status":"Delivered"},format="json")
    assert Order.objects.get().delivered_at==stamp
    assert staff.get(revenue).data["all_time"]["revenue"]==293
    assert staff.patch(url,{"status":"Cancelled"},format="json").status_code==400
    assert Order.objects.get().delivered_at==stamp
    assert staff.get(revenue).data["all_time"]["revenue"]==293

def test_owner_redirect():
    response=APIClient().get("/owner/")
    assert response.status_code==302 and response.url=="/?panel=owner"

def test_database_cart_and_checkout(setup):
    c,_=logged(setup[0]);other,_=logged(setup[1]);r,d=setup[5],setup[7]
    result=c.put("/api/cart",{"restaurant":r.pk,"items":[{"id":d.pk,"qty":2}]},format="json")
    assert result.status_code==200,result.data
    assert c.get("/api/cart").data["items"][0]["qty"]==2
    assert other.get("/api/cart").data["items"]==[]
    assert c.post("/api/orders",order_payload(r,d),format="json").status_code==201
    assert c.get("/api/cart").data["items"]==[]

def test_coupon_quote_admin_and_checkout(setup):
    admin,_=logged(setup[4]);c,_=logged(setup[0]);r,d=setup[5],setup[7]
    assert c.post("/api/coupons",{"code":"SAVE10","percent":10},format="json").status_code==403
    response=admin.post("/api/coupons",{"code":"save10","percent":10,"min_subtotal":100,"max_discount":50},format="json")
    assert response.status_code==201,response.data
    payload=order_payload(r,d);payload["coupon_code"]="SAVE10"
    bill=c.post("/api/checkout/quote",payload,format="json")
    assert bill.status_code==200 and bill.data["total"]==266,bill.data
    response=c.post("/api/orders",payload,format="json")
    assert response.status_code==201 and response.data["total"]==266
    assert c.post("/api/checkout/quote",{**payload,"coupon_code":"INVALID"},format="json").status_code==400

def test_saved_addresses_and_profile(setup):
    c,_=logged(setup[0]);other,_=logged(setup[1]);payload=order_payload(setup[5],setup[7])["delivery_address"]
    a=c.post("/api/addresses",{**payload,"label":"Home"},format="json")
    assert a.status_code==201 and a.data["is_default"],a.data
    b=c.post("/api/addresses",{**payload,"label":"Work","is_default":True},format="json")
    assert b.status_code==201
    assert sum(x["is_default"] for x in c.get("/api/addresses").data)==1
    assert other.patch("/api/addresses/"+str(a.data["id"]),{"label":"Other"},format="json").status_code==404
    assert c.patch("/api/profile",{"first_name":"Test","email":"test@example.com","mobile":"9876543210"},format="json").status_code==200

def test_cancel_reorder_invoice_and_review(setup):
    c,_=logged(setup[0]);staff,_=logged(setup[2]);other,_=logged(setup[1]);r,d=setup[5],setup[7]
    order=c.post("/api/orders",order_payload(r,d),format="json").data;url="/api/orders/"+str(order["id"])
    assert c.post(url+"/review",{"rating":5},format="json").status_code==400
    assert other.get(url+"/invoice").status_code==403
    pdf=c.get(url+"/invoice")
    assert pdf.status_code==200 and pdf.content.startswith(b"%PDF")
    assert c.post(url+"/reorder",{},format="json").data["items"][0]["qty"]==2
    assert c.post(url+"/cancel",{},format="json").status_code==200
    second=c.post("/api/orders",order_payload(r,d),format="json").data;url="/api/orders/"+str(second["id"])
    for status in ["Confirmed","Preparing","Ready for pickup","Out for delivery","Delivered"]:
        assert staff.patch(url,{"status":status},format="json").status_code==200
    assert c.post(url+"/review",{"rating":5,"comment":"Great"},format="json").status_code==201
    assert c.post(url+"/review",{"rating":4},format="json").status_code==400
    assert c.get(f"/api/restaurants/{r.pk}/reviews").data["rating"]==5
    assert c.post(url+"/cancel",{},format="json").status_code==400

def test_admin_analytics_and_approval(setup):
    admin,_=logged(setup[4]);c,_=logged(setup[0]);r=setup[5]
    assert c.get("/api/admin/analytics").status_code==403
    assert admin.get("/api/admin/analytics").data["restaurants"]==2
    assert admin.get("/api/admin/sales.csv").status_code==200
    assert admin.patch(f"/api/restaurants/{r.pk}/approval",{"is_approved":False},format="json").status_code==200
    assert r.pk not in [x["id"] for x in c.get("/api/restaurants").data]
    assert c.post("/api/orders",order_payload(r,setup[7]),format="json").status_code==400

def test_online_payment_signature_and_capture(setup,settings,monkeypatch):
    import hmac,hashlib
    from . import payments
    settings.RAZORPAY_KEY_ID="rzp_test_fake";settings.RAZORPAY_KEY_SECRET="test-secret"
    c,_=logged(setup[0]);owner,_=logged(setup[2]);r,d=setup[5],setup[7]
    payload=order_payload(r,d);payload["payment_method"]="ONLINE"
    o=c.post("/api/orders",payload,format="json").data
    assert o["status"]=="Pending payment"
    assert owner.get("/api/orders").data==[]
    url="/api/orders/"+str(o["id"]);amount=o["total"]*100
    def fake(path,data=None):
        if path=="orders":return {"id":"order_test","amount":amount,"currency":"INR"}
        return {"id":"pay_test","order_id":"order_test","amount":amount,"currency":"INR","status":"captured"}
    monkeypatch.setattr(payments,"gateway",fake)
    assert c.post(url+"/pay",{},format="json").data["order_id"]=="order_test"
    assert c.post(url+"/verify-payment",{"razorpay_payment_id":"pay_test","razorpay_signature":"bad"},format="json").status_code==400
    signature=hmac.new(b"test-secret",b"order_test|pay_test",hashlib.sha256).hexdigest()
    response=c.post(url+"/verify-payment",{"razorpay_payment_id":"pay_test","razorpay_signature":signature},format="json")
    assert response.status_code==200 and response.data["payment_status"]=="Paid" and response.data["status"]=="Placed",response.data
    assert len(owner.get("/api/orders").data)==1

def test_checkout_idempotency_and_online_disabled(setup,settings):
    import uuid
    c,_=logged(setup[0]);r,d=setup[5],setup[7]
    payload=order_payload(r,d);payload["checkout_key"]=str(uuid.uuid4())
    assert c.post("/api/orders",payload,format="json").status_code==201
    assert c.post("/api/orders",payload,format="json").status_code==201
    assert Order.objects.count()==1
    settings.RAZORPAY_KEY_ID="";settings.RAZORPAY_KEY_SECRET=""
    payload.pop("checkout_key");payload["payment_method"]="ONLINE"
    assert c.post("/api/orders",payload,format="json").status_code==400

def test_opening_hours_owner_and_customer(setup):
    r,d=setup[5],setup[7];owner,_=logged(setup[2]);c,_=logged(setup[0])
    assert owner.patch(f"/api/restaurants/{r.pk}",{"opens_at":"09:00","closes_at":"09:00"},format="json").status_code==200
    assert c.post("/api/orders",order_payload(r,d),format="json").status_code==201
    assert owner.patch(f"/api/restaurants/{r.pk}",{"opens_at":None,"closes_at":"09:00"},format="json").status_code==400
    assert owner.patch(f"/api/restaurants/{r.pk}",{"is_open":False},format="json").status_code==200
    assert c.post("/api/orders",order_payload(r,d),format="json").status_code==400

def test_internal_admin_superuser_only(setup):
    from django.test import Client
    from django.contrib.auth.models import User
    customer,_,owner,_,admin,*_=setup
    client=Client()
    assert client.get("/admin/").status_code==302
    for user in [customer,owner]:
        client.force_login(user)
        response=client.get("/admin/")
        assert response.status_code==302 and "/admin/login/" in response.url
        client.logout()
    staff=User.objects.create_user("staff_without_superuser",password="SafePassword!2026",is_staff=True)
    client.force_login(staff)
    assert client.get("/admin/").status_code==302
    assert client.get("/admin/auth/user/").status_code==302
    client.logout()
    response=client.post("/admin/login/?next=/admin/",{"username":staff.username,"password":"SafePassword!2026","next":"/admin/"})
    assert response.status_code==200
    assert "_auth_user_id" not in client.session
    response=client.post("/admin/login/?next=/admin/",{"username":admin.username,"password":"TestPass!2026","next":"/admin/"})
    assert response.status_code==302
    assert client.get("/admin/").status_code==200
    assert client.get("/admin/auth/user/").status_code==200
    assert client.get("/admin/food/restaurant/").status_code==200
    admin.is_active=False;admin.save(update_fields=["is_active"])
    assert client.get("/admin/").status_code==302

def test_removed_legacy_owner_admin(setup):
    from django.test import Client
    client=Client()
    for user in [setup[0],setup[2],setup[4]]:
        client.force_login(user)
        assert client.get("/owner-admin/").status_code==404
        assert client.get("/owner-admin/login/").status_code==404
        assert client.get("/owner-admin/food/dish/").status_code==404
        response=client.get("/owner/")
        assert response.status_code==302 and response.url=="/?panel=owner"
        client.logout()
