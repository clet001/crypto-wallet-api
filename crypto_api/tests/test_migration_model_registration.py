"""Project launcher keeps LenAPI's CLI model imports in one namespace."""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = PROJECT_ROOT / "crypto_api"


def test_cli_registers_project_models_once_under_the_project_namespace():
    script = """
from importlib import import_module
from crypto_api.lenora import _prepare_cli

_prepare_cli()

from lenapi.models import User
from lenapi import Model

cli_models = import_module("app.models")
app = import_module("crypto_api.main").app
project_models = import_module("crypto_api.app.models")
wallet_models = import_module("crypto_api.apps.wallets.models")
tx_models = import_module("crypto_api.apps.transactions.models")

assert cli_models is project_models
assert project_models.Wallet is wallet_models.Wallet
assert project_models.Transaction is tx_models.Transaction
assert User.__table__.name == "crypto_wallet_api_crypto_api_user"
assert "crypto_wallet_api_crypto_api_wallet" in Model.metadata.tables
assert "crypto_wallet_api_crypto_api_transaction" in Model.metadata.tables
Model.metadata.sorted_tables
"""
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value for value in (str(PROJECT_ROOT), env.get("PYTHONPATH", "")) if value
    )
    env.pop("LENAPI_PROJECT_NAME", None)
    env.pop("LENAPI_PROJECT_NAMESPACE", None)

    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=PROJECT_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_sector_models_compile_to_mysql_ddl():
    from crypto_api.apps.transactions.models import Transaction
    from crypto_api.apps.wallets.models import Wallet

    dialect = mysql.dialect()
    wallet_ddl = str(CreateTable(Wallet.__table__).compile(dialect=dialect))
    tx_ddl = str(CreateTable(Transaction.__table__).compile(dialect=dialect))

    assert "DECIMAL(20, 8)" in wallet_ddl or "NUMERIC(20, 8)" in wallet_ddl
    assert "ck_wallet_balance_non_negative" in wallet_ddl
    assert "ck_transaction_amount_positive" in tx_ddl
