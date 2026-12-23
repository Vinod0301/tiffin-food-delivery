from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Restaurant

def role(user):
    if not user.is_authenticated:
        return "guest"
    if user.is_superuser:
        return "admin"
    return "owner" if Restaurant.objects.filter(owner=user).exists() else "user"

class AdminOnly(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_superuser)

class RestaurantManager(BasePermission):
    def has_object_permission(self, request, view, obj):
        restaurant = obj if isinstance(obj, Restaurant) else obj.restaurant
        return bool(request.user.is_authenticated and (request.user.is_superuser or restaurant.owner_id == request.user.id))
