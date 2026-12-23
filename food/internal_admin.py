"""Developer-only Django administration. Business panels use the React API."""
from django import forms
from django.contrib.admin import AdminSite
from django.contrib.admin.forms import AdminAuthenticationForm

class SuperuserLoginForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_superuser:
            raise forms.ValidationError(
                self.error_messages["invalid_login"],
                code="invalid_login",
                params={"username": self.username_field.verbose_name},
            )

class TiffinInternalAdmin(AdminSite):
    site_header = "Tiffin internal administration"
    site_title = "Tiffin developer admin"
    index_title = "Developer and superuser administration"
    login_form = SuperuserLoginForm

    def has_permission(self, request):
        # Django's base rule checks active + staff; require a superuser too.
        return super().has_permission(request) and request.user.is_superuser
