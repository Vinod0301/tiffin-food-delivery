"""Use the restricted Tiffin site for Django's normal admin autodiscovery."""
from django.contrib.admin.apps import AdminConfig

class TiffinAdminConfig(AdminConfig):
    default_site = "food.internal_admin.TiffinInternalAdmin"
