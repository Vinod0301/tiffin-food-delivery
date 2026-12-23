"""Populate a fresh portfolio database; never reset existing passwords."""
import os

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from food.models import Restaurant


def password_for(name, username):
    password = os.getenv(name, "")
    if not password or len(password) < 12 or password == "TiffinDemo!2026":
        raise CommandError(f"Set {name} to a private password of at least 12 characters.")
    try:
        validate_password(password, User(username=username))
    except ValidationError as exc:
        raise CommandError(f"{name} does not meet password requirements: {'; '.join(exc.messages)}") from exc
    return password


class Command(BaseCommand):
    help = "Idempotently seed sample data and private initial Render admin/owner accounts."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.RENDER_DEPLOY or settings.DEBUG:
            raise CommandError("Only intended for TIFFIN_RENDER=1 with DEBUG=0.")
        # On a new database, validate both secrets BEFORE seeding. On later
        # deploys, untouched accounts retain their credentials.
        admin = User.objects.filter(username="admin").first()
        if admin and not (admin.is_superuser and admin.is_staff):
            raise CommandError("The username admin is occupied by a non-admin account.")
        owner = User.objects.filter(username="owner1").first()
        fresh = admin is None and not Restaurant.objects.exists()
        if fresh and owner is not None:
            raise CommandError("The username owner1 is occupied before sample seeding.")
        admin_password = password_for("BOOTSTRAP_ADMIN_PASSWORD", "admin") if admin is None else None
        owner_password = password_for("BOOTSTRAP_OWNER_PASSWORD", "owner1") if fresh else None
        if admin_password and owner_password and admin_password == owner_password:
            raise CommandError("Use different admin and owner passwords.")
        if fresh:
            call_command("seed")
            owner = User.objects.get(username="owner1", restaurant__isnull=False)
            owner.set_password(owner_password)
            owner.save(update_fields=["password"])
        if admin is None:
            User.objects.create_superuser("admin", password=admin_password)
        self.stdout.write(self.style.SUCCESS("Portfolio database initialized; existing accounts unchanged."))
