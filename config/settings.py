import os
from pathlib import Path
from datetime import timedelta
BASE_DIR = Path(__file__).resolve().parent.parent
RENDER_DEPLOY = os.getenv("TIFFIN_RENDER", "0") == "1"
DEBUG = os.getenv("DEBUG", "1") == "1"
if RENDER_DEPLOY and DEBUG:
    raise RuntimeError("Render deployment requires DEBUG=0")
SECRET_KEY = os.getenv("SECRET_KEY", "development-only-insecure-key-change-me-123456789")
if not DEBUG and (len(SECRET_KEY) < 50 or SECRET_KEY.startswith("development-only")):
    raise RuntimeError("Set a strong SECRET_KEY in production")
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = [x.strip() for x in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if x.strip()]
ALLOWED_HOSTS = [x.strip() for x in ALLOWED_HOSTS if x.strip()]
if RENDER_DEPLOY:
    render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
    if not render_host or "/" in render_host or ":" in render_host or "*" in render_host:
        raise RuntimeError("Set RENDER_EXTERNAL_HOSTNAME to the Render service hostname")
    ALLOWED_HOSTS.append(render_host)
    CSRF_TRUSTED_ORIGINS.append("https://" + render_host)
INSTALLED_APPS = ["config.admin_config.TiffinAdminConfig", "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles", "rest_framework", "rest_framework_simplejwt.token_blacklist", "food"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware", "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","DIRS":[BASE_DIR/"frontend"/"dist"],"APP_DIRS":True,"OPTIONS":{"context_processors":["django.template.context_processors.request","django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "Asia/Kolkata"
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
AUTH_PASSWORD_VALIDATORS = [{"NAME":"django.contrib.auth.password_validation.MinimumLengthValidator"},{"NAME":"django.contrib.auth.password_validation.CommonPasswordValidator"},{"NAME":"django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},{"NAME":"django.contrib.auth.password_validation.NumericPasswordValidator"}]
if RENDER_DEPLOY:
    required = ("MYSQL_DB", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_HOST", "MYSQL_PORT")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing TiDB environment variables: " + ", ".join(missing))
    DATABASES = {"default": {
        "ENGINE": "django_tidb",
        "NAME": os.environ["MYSQL_DB"],
        "USER": os.environ["MYSQL_USER"],
        "PASSWORD": os.environ["MYSQL_PASSWORD"],
        "HOST": os.environ["MYSQL_HOST"],
        "PORT": os.environ["MYSQL_PORT"],
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "charset": "utf8mb4",
            "ssl_mode": "VERIFY_IDENTITY",
            "ssl": {"ca": os.getenv("MYSQL_SSL_CA", "/etc/ssl/certs/ca-certificates.crt")},
            "connect_timeout": 15,
        },
    }}
    # Vite emits hashed /assets/... URLs. WhiteNoise serves these at the
    # same origin as the API; Django keeps its own /static/ admin files.
    WHITENOISE_ROOT = BASE_DIR / "frontend" / "dist"
    SECURE_HSTS_SECONDS = 3600
    SECURE_REDIRECT_EXEMPT = [r"^api/health$"]
elif os.getenv("MYSQL_DB"):
    DATABASES = {"default":{"ENGINE":"django.db.backends.mysql","NAME":os.environ["MYSQL_DB"],"USER":os.getenv("MYSQL_USER","tiffin"),"PASSWORD":os.getenv("MYSQL_PASSWORD",""),"HOST":os.getenv("MYSQL_HOST","127.0.0.1"),"PORT":os.getenv("MYSQL_PORT","3306"),"OPTIONS":{"charset":"utf8mb4","init_command":"SET sql_mode='STRICT_TRANS_TABLES'"}}}
else:
    DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR/"db.sqlite3"}}
REST_FRAMEWORK = {"DEFAULT_AUTHENTICATION_CLASSES":["rest_framework_simplejwt.authentication.JWTAuthentication"],"DEFAULT_PERMISSION_CLASSES":["rest_framework.permissions.IsAuthenticated"],"DEFAULT_THROTTLE_RATES":{"auth":"20/minute"}}
SIMPLE_JWT = {"ACCESS_TOKEN_LIFETIME":timedelta(minutes=15),"REFRESH_TOKEN_LIFETIME":timedelta(days=7),"ROTATE_REFRESH_TOKENS":True,"BLACKLIST_AFTER_ROTATION":True}
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO","https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = RENDER_DEPLOY or os.getenv("SECURE_SSL_REDIRECT","0") == "1"

# Demonstration pricing, not a representation of statutory or actual fees.
TIFFIN_DELIVERY_FEE = int(os.getenv("TIFFIN_DELIVERY_FEE","30"))
TIFFIN_TAX_PERCENT = int(os.getenv("TIFFIN_TAX_PERCENT","5"))
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID","")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET","")
