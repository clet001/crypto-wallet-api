"""Security and MySQL-only database configuration tests."""

from crypto_api import settings


def test_debug_mode_is_disabled_by_default():
    assert settings.DEBUG is False


def test_api_documentation_requires_admin_authentication():
    assert settings.SAFE_GUARD_DOCS_URL is True


def test_global_request_quotas_are_configured():
    assert settings.THROTTLE_RATES == {
        "ip": "120/minute",
        "anonymous": "60/minute",
        "authenticated": "300/minute",
    }


def test_database_is_configured_for_mysql_only():
    assert settings.DATABASE_TYPE == "mysql"
    assert settings.DATABASE_URL.startswith("mysql")
    assert settings.ACTIVATE_ASYNC is True
    assert settings.DATABASE_CONN_MAX_AGE > 0
