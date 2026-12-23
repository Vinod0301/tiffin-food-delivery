"""Offline regression tests for deployment settings and safe first-run seed."""
from pathlib import Path
import runpy

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from food.models import Dish, Restaurant

SETTINGS_FILE = Path(__file__).resolve().parents[1] / "config" / "settings.py"


@pytest.fixture
def render_env(monkeypatch):
    values = {
        "TIFFIN_RENDER": "1", "DEBUG": "0", "SECRET_KEY": "x" * 64,
        "RENDER_EXTERNAL_HOSTNAME": "test-host.onrender.com",
        "MYSQL_DB": "test", "MYSQL_HOST": "db.example.invalid", "MYSQL_PORT": "4000",
        "MYSQL_USER": "prefix.root", "MYSQL_PASSWORD": "not-a-real-credential",
        "BOOTSTRAP_ADMIN_PASSWORD": "SampleAdmin!7320Cloud",
        "BOOTSTRAP_OWNER_PASSWORD": "SampleOwner!8439Cloud",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return values


def test_cloud_settings_use_verified_tls_and_exact_origin(render_env):
    config = runpy.run_path(str(SETTINGS_FILE))
    db = config["DATABASES"]["default"]
    assert db["ENGINE"] == "django_tidb"
    assert db["PORT"] == "4000"
    assert db["OPTIONS"]["ssl_mode"] == "VERIFY_IDENTITY"
    assert db["OPTIONS"]["ssl"]["ca"]
    assert "test-host.onrender.com" in config["ALLOWED_HOSTS"]
    assert "https://test-host.onrender.com" in config["CSRF_TRUSTED_ORIGINS"]
    assert config["SECURE_SSL_REDIRECT"] and config["SESSION_COOKIE_SECURE"]
    assert config["WHITENOISE_ROOT"].name == "dist"


def test_render_never_falls_back_to_sqlite(render_env, monkeypatch):
    monkeypatch.delenv("MYSQL_DB")
    with pytest.raises(RuntimeError, match="Missing TiDB"):
        runpy.run_path(str(SETTINGS_FILE))


def test_render_rejects_debug(render_env, monkeypatch):
    monkeypatch.setenv("DEBUG", "1")
    with pytest.raises(RuntimeError, match="DEBUG=0"):
        runpy.run_path(str(SETTINGS_FILE))


@pytest.mark.django_db
def test_bootstrap_private_credentials_and_idempotence(render_env, monkeypatch, settings):
    settings.RENDER_DEPLOY = True
    settings.DEBUG = False
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    monkeypatch.setenv("DEMO_PASSWORD", "NEVER-USE-THIS")
    call_command("bootstrap_render")
    assert Restaurant.objects.count() == 15
    assert Dish.objects.count() == 600
    admin = User.objects.get(username="admin")
    assert admin.is_superuser and admin.is_staff
    assert admin.check_password(render_env["BOOTSTRAP_ADMIN_PASSWORD"])
    owner = User.objects.get(username="owner1")
    assert not owner.is_staff and not owner.is_superuser
    assert owner.check_password(render_env["BOOTSTRAP_OWNER_PASSWORD"])
    assert not User.objects.get(username="owner2").has_usable_password()
    # Subsequent restarts do not reset accounts or recreate deleted menus.
    owner.set_password("Different!AfterDeploy123")
    owner.save()
    Dish.objects.first().delete()
    monkeypatch.delenv("BOOTSTRAP_ADMIN_PASSWORD")
    monkeypatch.delenv("BOOTSTRAP_OWNER_PASSWORD")
    call_command("bootstrap_render")
    assert Dish.objects.count() == 599
    assert User.objects.get(pk=owner.pk).check_password("Different!AfterDeploy123")
    Restaurant.objects.all().delete()
    call_command("bootstrap_render")
    assert Restaurant.objects.count() == 0


@pytest.mark.django_db
def test_bootstrap_rejects_known_demo_password(render_env, monkeypatch, settings):
    settings.RENDER_DEPLOY = True
    settings.DEBUG = False
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "TiffinDemo!2026")
    with pytest.raises(CommandError):
        call_command("bootstrap_render")
    assert not Restaurant.objects.exists()
    assert not User.objects.exists()
