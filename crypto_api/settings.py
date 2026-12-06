"""Project settings for lenApp."""

import os
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
from dotenv import load_dotenv

load_dotenv(BASE_DIR.parent / ".env")
PROJECT_NAME = "crypto_api"
PROJECT_NAMESPACE = "crypto_wallet_api_crypto_api"
API_TITLE = "lenApp"
API_VERSION = "0.1.0"
DEBUG = True  # Development traceback logging; set False before production.
DOCS_URL = "/docs/"
REDOC_URL = "/redoc/"  # Set to None to disable ReDoc.
OPENAPI_URL = "/openapi.json"
SAFE_GUARD_DOCS_URL = False  # Set True to require an admin login for docs and OpenAPI.
DOCS_SESSION_LIFETIME_SECONDS = 3600
DOCS_COOKIE_SECURE = None  # None follows the ASGI HTTPS scheme; set True behind a TLS proxy.
DOCS_LOGIN_MAX_ATTEMPTS = 5  # Failed docs sign-ins allowed per client IP in the time window.
DOCS_LOGIN_WINDOW_SECONDS = 300
ADMIN_ENABLED = False  # Set True to enable the private model admin at ADMIN_URL.
ADMIN_URL = "/admin/"
ADMIN_SESSION_LIFETIME_SECONDS = 3600
ADMIN_COOKIE_SECURE = None
ADMIN_MONITORING_ENABLED = False  # Requires ADMIN_ENABLED = True; install lenapi[monitoring].
# Limit incoming request bodies to 10 MiB; set to None to disable.
MAX_REQUEST_BODY_SIZE = 10 * 1024 * 1024
# Maximum time allowed to receive an incoming body; set to None to disable.
REQUEST_BODY_TIMEOUT_SECONDS = 30
# Shared storage for IP flags, sessions, opaque tokens, and HMAC replay checks.
# Choose "database" (requires migration), "redis", or "memory" (development only).
# Database mode uses the selected SQL database or MongoDB backend.
SECURITY_STORAGE = "database"
REDIS_URL = "redis://127.0.0.1:6379/0"
CACHE_BACKEND = "memory"  # "memory", "database", or "redis".
# Optional fixed-window request quotas. Scopes: "ip", "anonymous", "authenticated".
THROTTLE_RATES = {}  # Example: {"anonymous": "60/minute", "authenticated": "300/minute"}
# run uses these values; blank HOST falls back to 127.0.0.1.
HOST = ""
PORT = 8009
WEBSOCKET_ALLOWED_ORIGINS = []
DATABASE_TYPE = "sqlite"  # "sqlite", "mysql", "postgresql", or "mongodb".
DATABASE_URL = f"sqlite:///{BASE_DIR / 'lenapi.db'}"
# SQL connections close when a request/session returns them to the pool by default.
# Set a positive age to reuse them; expired connections are recycled on checkout.
DATABASE_CONN_MAX_AGE = 0  # seconds; 0 closes a connection when it returns to the pool.
DATABASE_POOL_SIZE = 5  # Maximum retained/check-out pool slots per sync or async engine.
DATABASE_MAX_OVERFLOW = 0  # Extra simultaneous connections beyond DATABASE_POOL_SIZE.
DATABASE_POOL_TIMEOUT = 30  # Seconds to wait for a pool slot before raising an error.
# Optional when DATABASE_URL already contains a MongoDB database path.
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "")
ACTIVATE_ASYNC = True  # Async access uses the same database and URL as sync access.
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/"
# Files here are never exposed by the public media route.
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"
# Choose one primary method: "jwt", "api_key", "basic_login", "opaque_bearer", or "session".
# Session can also be added to selected routes; add HMAC/OIDC with Depends(...).
AUTHENTICATION = "jwt"
ALLOW_MULTIPLE_SESSIONS = True  # Set False to replace older JWT/session logins per user.
BASIC_AUTH_FIELD = "username"  # Basic login field on User: username, email, phone, etc.
API_KEY = os.environ["API_KEY"]
# Optional Google OpenID Connect settings. Leave blank to disable Google login.
# Developers may set values here or load them from their preferred env manager.
GOOGLE_CLIENT_ID = ""
GOOGLE_CLIENT_SECRET = ""
GOOGLE_REDIRECT_URI = ""
GOOGLE_COOKIE_SECURE = urlparse(GOOGLE_REDIRECT_URI).scheme == "https"
GITHUB_CLIENT_ID = ""
GITHUB_CLIENT_SECRET = ""
GITHUB_REDIRECT_URI = ""
GITHUB_COOKIE_SECURE = urlparse(GITHUB_REDIRECT_URI).scheme == "https"
LINKEDIN_CLIENT_ID = ""
LINKEDIN_CLIENT_SECRET = ""
LINKEDIN_REDIRECT_URI = ""
LINKEDIN_COOKIE_SECURE = urlparse(LINKEDIN_REDIRECT_URI).scheme == "https"
# Exact browser origins allowed to start social login; configure your frontend origin.
SOCIAL_AUTH_ALLOWED_ORIGINS = []
# Optional server-to-server endpoint for application-owned social login/session handling.
# Use HTTPS when enabling it.
SOCIAL_AUTH_SUCCESS_CALLBACK = ""
# Keep this generated key private. Rotate it to invalidate existing tokens.
SECRET_KEY = os.environ["SECRET_KEY"]
TOKEN = {
    "SECRET_KEY": SECRET_KEY,
    "LIFETIME_SECONDS": 3600,
    "REFRESH_LIFETIME_SECONDS": 2592000,
    "ISSUER": API_TITLE,
}


