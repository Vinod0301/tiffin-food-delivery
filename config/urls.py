from django.urls import path
from django.contrib import admin
from django.http import JsonResponse
from django.views.generic import RedirectView
from rest_framework_simplejwt.views import TokenRefreshView
from food import views as v, portfolio as p
urlpatterns=[
    path("api/profile",p.profile),path("api/profile/password",p.password),
    path("api/addresses",p.addresses),path("api/addresses/<int:pk>",p.addresses),
    path("api/cart",p.cart),path("api/checkout/quote",p.checkout_quote),
    path("api/orders/<int:pk>/invoice",p.invoice),
    path("api/orders/<int:pk>/cancel",p.cancel),path("api/orders/<int:pk>/reorder",p.reorder),
    path("api/orders/<int:pk>/pay",p.pay),path("api/orders/<int:pk>/verify-payment",p.verify_payment),
    path("api/orders/<int:pk>/review",p.review_order),path("api/restaurants/<int:rid>/reviews",p.reviews),
    path("api/coupons",p.coupons),path("api/coupons/<int:pk>",p.coupons),
    path("api/restaurants/<int:rid>/approval",p.approval),path("api/users/<int:pk>/account",p.account),
    path("api/admin/analytics",p.analytics),path("api/admin/sales.csv",p.sales_report),
    path("admin/",admin.site.urls),path("owner/",RedirectView.as_view(url="/?panel=owner", permanent=False)),
    path("api/health",lambda r:JsonResponse({"status":"ok"})),
    path("api/auth/login",v.login),path("api/auth/register",v.register),
    path("api/auth/refresh",TokenRefreshView.as_view()),path("api/auth/logout",v.logout),path("api/auth/me",v.me),
    path("api/restaurants",v.restaurants),path("api/restaurants/<int:pk>",v.restaurant_detail),
    path("api/restaurants/<int:rid>/revenue",v.restaurant_revenue),path("api/restaurants/<int:rid>/dishes",v.dishes),path("api/dishes",v.search),path("api/dishes/<int:pk>",v.dish_detail),
    path("api/orders",v.orders),path("api/orders/<int:pk>",v.order_detail),path("api/users",v.users),path("api/users/<int:pk>",v.users)]

# Local Docker still serves the React UI through Nginx. On Render the
# compiled UI is part of the same container as Django.
from django.conf import settings
from django.http import FileResponse

if settings.RENDER_DEPLOY:
    def frontend(request):
        return FileResponse(open(settings.BASE_DIR / "frontend" / "dist" / "index.html", "rb"),
                            content_type="text/html; charset=utf-8")
    urlpatterns += [path("", frontend)]
