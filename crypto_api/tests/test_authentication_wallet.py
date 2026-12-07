"""Live MySQL HTTP integration tests (enabled when TEST_MYSQL_URL is set)."""

import asyncio
import os
import uuid
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import func, select

from crypto_api import settings

TEST_MYSQL_URL = os.getenv("TEST_MYSQL_URL", "")
pytestmark = pytest.mark.skipif(
    not TEST_MYSQL_URL,
    reason="Set TEST_MYSQL_URL=mysql+pymysql://... to run live MySQL integration tests",
)


@pytest.fixture(scope="module")
def api_app():
    original_database_url = settings.DATABASE_URL
    settings.DATABASE_TYPE = "mysql"
    settings.DATABASE_URL = TEST_MYSQL_URL

    from crypto_api.main import app
    from lenapi import Model

    Model.metadata.create_all(app.database.engine)
    yield app
    settings.DATABASE_URL = original_database_url


async def register_account(client):
    username = f"test-{uuid.uuid4().hex}"
    registration = await client.post(
        "/auth/register",
        json={
            "username": username,
            "password": "correct-horse-123",
            "confirm_password": "correct-horse-123",
        },
    )
    assert registration.status_code == 201

    login = await client.post(
        "/auth/token",
        json={"username": username, "password": "correct-horse-123"},
    )
    assert login.status_code == 200
    return registration.json()["id"], {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }


async def create_wallet(client, headers):
    response = await client.post("/api/v1/wallets", headers=headers)
    assert response.status_code == 201
    return response.json()


def get_transaction_count(api_app):
    from crypto_api.apps.transactions.models import Transaction

    with api_app.database.engine.connect() as connection:
        return connection.scalar(select(func.count()).select_from(Transaction))


def test_registration_login_and_wallet_creation_over_http(api_app):
    async def exercise_api():
        transport = httpx.ASGITransport(app=api_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            unauthorized = await client.post(
                "/api/v1/wallets",
                json={"owner_id": 999999},
            )
            assert unauthorized.status_code == 401

            username = f"test-{uuid.uuid4().hex}"
            registration = await client.post(
                "/auth/register",
                json={
                    "username": username,
                    "password": "correct-horse-123",
                    "confirm_password": "correct-horse-123",
                },
            )
            assert registration.status_code == 201

            login = await client.post(
                "/auth/token",
                json={"username": username, "password": "correct-horse-123"},
            )
            assert login.status_code == 200
            assert login.json()["token_type"] == "bearer"
            assert login.json()["access_token"]

            refresh = await client.post(
                "/auth/refresh",
                json={"refresh_token": login.json()["refresh_token"]},
            )
            assert refresh.status_code == 200
            access_token = refresh.json()["access_token"]
            headers = {"Authorization": f"Bearer {access_token}"}

            created_wallets = []
            for _ in range(2):
                response = await client.post(
                    "/api/v1/wallets",
                    headers=headers,
                    json={"owner_id": 999999},
                )
                assert response.status_code == 201
                created_wallets.append(response.json())

            first_wallet = created_wallets[0]
            assert first_wallet["currency"] == "BTC"
            assert first_wallet["balance"] == "0.00000000"
            assert first_wallet["created_at"]
            assert uuid.UUID(first_wallet["wallet_id"])
            assert created_wallets[0]["wallet_id"] != created_wallets[1]["wallet_id"]

            from crypto_api.apps.wallets.models import Wallet

            with api_app.database.engine.connect() as connection:
                stored_wallet = connection.execute(
                    select(Wallet.owner_id, Wallet.balance, Wallet.currency).where(
                        Wallet.wallet_id == uuid.UUID(first_wallet["wallet_id"])
                    )
                ).one()

            assert stored_wallet.owner_id == registration.json()["id"]
            assert stored_wallet.balance == Decimal("0.00000000")
            assert stored_wallet.currency == "BTC"

    asyncio.run(exercise_api())


def test_wallet_reads_are_limited_to_the_authenticated_owner(api_app):
    async def exercise_api():
        transport = httpx.ASGITransport(app=api_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            _, owner_headers = await register_account(client)
            _, other_headers = await register_account(client)

            owner_wallets = []
            for _ in range(2):
                response = await client.post("/api/v1/wallets", headers=owner_headers)
                assert response.status_code == 201
                owner_wallets.append(response.json())

            other_wallet = await client.post("/api/v1/wallets", headers=other_headers)
            assert other_wallet.status_code == 201

            wallet_list = await client.get("/api/v1/wallets", headers=owner_headers)
            assert wallet_list.status_code == 200
            assert {item["wallet_id"] for item in wallet_list.json()} == {
                item["wallet_id"] for item in owner_wallets
            }

            wallet_id = owner_wallets[0]["wallet_id"]
            details = await client.get(
                f"/api/v1/wallets/{wallet_id}",
                headers=owner_headers,
            )
            assert details.status_code == 200
            assert details.json()["wallet_id"] == wallet_id

            balance = await client.get(
                f"/api/v1/wallets/{wallet_id}/balance",
                headers=owner_headers,
            )
            assert balance.status_code == 200
            assert balance.json()["balance"] == "0.00000000"
            assert balance.json()["currency"] == "BTC"

            for path in (
                f"/api/v1/wallets/{wallet_id}",
                f"/api/v1/wallets/{wallet_id}/balance",
            ):
                response = await client.get(path, headers=other_headers)
                assert response.status_code == 404

            missing_wallet = await client.get(
                f"/api/v1/wallets/{uuid.uuid4()}",
                headers=owner_headers,
            )
            assert missing_wallet.status_code == 404

            unauthorized = await client.get("/api/v1/wallets")
            assert unauthorized.status_code == 401

    asyncio.run(exercise_api())


def test_deposits_and_transfers_validate_and_preserve_balances(api_app):
    async def exercise_api():
        transport = httpx.ASGITransport(app=api_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            _, owner_headers = await register_account(client)
            _, other_headers = await register_account(client)
            source = await create_wallet(client, owner_headers)
            destination = await create_wallet(client, owner_headers)
            foreign_wallet = await create_wallet(client, other_headers)
            starting_transaction_count = get_transaction_count(api_app)

            deposit = await client.post(
                f"/api/v1/wallets/{source['wallet_id']}/deposit",
                headers=owner_headers,
                json={"amount": "2.00000000"},
            )
            assert deposit.status_code == 200
            assert deposit.json()["message"] == "Simulated deposit recorded"
            assert deposit.json()["amount"] == "2.00000000"
            assert deposit.json()["balance"] == "2.00000000"
            assert get_transaction_count(api_app) == starting_transaction_count + 1

            for amount in ("0", "-1", "0.000000001"):
                response = await client.post(
                    f"/api/v1/wallets/{source['wallet_id']}/deposit",
                    headers=owner_headers,
                    json={"amount": amount},
                )
                assert response.status_code == 422

            foreign_deposit = await client.post(
                f"/api/v1/wallets/{foreign_wallet['wallet_id']}/deposit",
                headers=owner_headers,
                json={"amount": "1"},
            )
            assert foreign_deposit.status_code == 404

            transfer = await client.post(
                "/api/v1/transfers",
                headers=owner_headers,
                json={
                    "source_wallet_id": source["wallet_id"],
                    "destination_wallet_id": destination["wallet_id"],
                    "amount": "1.25000000",
                },
            )
            assert transfer.status_code == 200
            assert transfer.json()["transaction_type"] == "transfer"
            assert transfer.json()["source_balance"] == "0.75000000"
            assert transfer.json()["destination_balance"] == "1.25000000"
            assert get_transaction_count(api_app) == starting_transaction_count + 2

            for body, status_code in (
                (
                    {
                        "source_wallet_id": source["wallet_id"],
                        "destination_wallet_id": destination["wallet_id"],
                        "amount": "0.80000000",
                    },
                    400,
                ),
                (
                    {
                        "source_wallet_id": source["wallet_id"],
                        "destination_wallet_id": source["wallet_id"],
                        "amount": "0.10000000",
                    },
                    400,
                ),
                (
                    {
                        "source_wallet_id": source["wallet_id"],
                        "destination_wallet_id": foreign_wallet["wallet_id"],
                        "amount": "0.10000000",
                    },
                    404,
                ),
                (
                    {
                        "source_wallet_id": source["wallet_id"],
                        "destination_wallet_id": destination["wallet_id"],
                        "amount": "0.000000001",
                    },
                    422,
                ),
            ):
                response = await client.post(
                    "/api/v1/transfers",
                    headers=owner_headers,
                    json=body,
                )
                assert response.status_code == status_code
                assert get_transaction_count(api_app) == starting_transaction_count + 2

            source_balance = await client.get(
                f"/api/v1/wallets/{source['wallet_id']}/balance",
                headers=owner_headers,
            )
            destination_balance = await client.get(
                f"/api/v1/wallets/{destination['wallet_id']}/balance",
                headers=owner_headers,
            )
            assert source_balance.json()["balance"] == "0.75000000"
            assert destination_balance.json()["balance"] == "1.25000000"

            source_history = await client.get(
                f"/api/v1/wallets/{source['wallet_id']}/transactions",
                headers=owner_headers,
            )
            assert source_history.status_code == 200
            assert len(source_history.json()) == 2
            assert {record["transaction_type"] for record in source_history.json()} == {
                "deposit",
                "transfer",
            }
            for record in source_history.json():
                assert uuid.UUID(record["transaction_id"])
                assert record["amount"]
                assert record["created_at"]

            destination_history = await client.get(
                f"/api/v1/wallets/{destination['wallet_id']}/transactions",
                headers=owner_headers,
            )
            assert destination_history.status_code == 200
            assert len(destination_history.json()) == 1
            assert destination_history.json()[0]["transaction_type"] == "transfer"

            private_history = await client.get(
                f"/api/v1/wallets/{source['wallet_id']}/transactions",
                headers=other_headers,
            )
            assert private_history.status_code == 404

    asyncio.run(exercise_api())


def test_deposit_rolls_back_if_transaction_record_cannot_be_saved(api_app):
    async def exercise_api():
        from crypto_api.apps.transactions.models import Transaction

        transport = httpx.ASGITransport(app=api_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            _, headers = await register_account(client)
            wallet = await create_wallet(client, headers)
            trigger_name = "test_reject_transaction_insert"
            existing_transactions = get_transaction_count(api_app)
            transaction_table = Transaction.__table__.name

            with api_app.database.engine.begin() as connection:
                connection.exec_driver_sql(
                    f"CREATE TRIGGER `{trigger_name}` BEFORE INSERT ON `{transaction_table}` "
                    "FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'forced test failure'"
                )

            try:
                response = await client.post(
                    f"/api/v1/wallets/{wallet['wallet_id']}/deposit",
                    headers=headers,
                    json={"amount": "1.00000000"},
                )
                assert response.status_code == 409
            finally:
                with api_app.database.engine.begin() as connection:
                    connection.exec_driver_sql(f"DROP TRIGGER IF EXISTS `{trigger_name}`")

            balance = await client.get(
                f"/api/v1/wallets/{wallet['wallet_id']}/balance",
                headers=headers,
            )
            assert balance.json()["balance"] == "0.00000000"
            assert get_transaction_count(api_app) == existing_transactions

    asyncio.run(exercise_api())


def test_swagger_ui_is_available_after_admin_login(api_app):
    async def exercise_api():
        transport = httpx.ASGITransport(app=api_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            protected_docs = await client.get("/docs/")
            assert protected_docs.status_code == 303

            login_page = await client.get("/")
            assert login_page.status_code == 200
            assert "Crypto Wallet API" in login_page.text

            username = f"docs-{uuid.uuid4().hex}"
            password = "correct-horse-123"
            api_app.docs_guard.create_admin(
                username,
                f"{username}@example.test",
                password,
            )

            login = await client.post(
                "/",
                data={
                    "csrf_token": client.cookies["lenapi_docs_csrf"],
                    "username": username,
                    "password": password,
                },
            )
            assert login.status_code == 303
            assert login.headers["location"] == "/docs/"

            docs = await client.get("/docs/")
            assert docs.status_code == 200
            assert "swagger-ui" in docs.text.lower()

            schema = await client.get("/openapi.json")
            assert schema.status_code == 200
            assert "/api/v1/transfers" in schema.json()["paths"]

    asyncio.run(exercise_api())
