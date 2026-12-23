from django.contrib import admin
from .models import Restaurant, Dish, Order, OrderItem

class Items(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ("name", "price", "qty")
    def has_add_permission(self, *a): return False
    def has_view_permission(self, *a): return True

@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ("name", "cuisine", "owner", "is_open")
    search_fields = ("name",)

@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ("name", "restaurant", "price", "is_veg", "available")
    list_editable = ("price", "available")
    list_filter = ("restaurant", "is_veg")
    search_fields = ("name",)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "restaurant", "total", "status", "created")
    list_filter = ("status", "restaurant")
    readonly_fields = ("status","total","subtotal","delivery_fee","tax","discount","payment_status","payment_method","delivered_at")
    inlines = [Items]
