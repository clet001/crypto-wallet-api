"""ASGI HTTP contract tests for sector routers and domain-to-HTTP error mapping."""

import asyncio
import uuid

import httpx
from lenapi import Application, HTTPException, Request

from crypto_api.apps.transactions.router import create_transaction_router
from crypto_api.apps.transactions.services import TransactionService
from crypto_api.apps.wallets.router import create_wallet_router
from crypto_api.apps.wallets.services import WalletService
from crypto_api.tests.fakes import (
    FakeTransactionRepository,
    FakeUnitOfWork,
    FakeWalletRepository,
)


def _header_auth(request: Request):
    user_id = request.headers.get("x-test-user-id")
    if not user_id:
        raise HTTPException(401, "Authentication required")
    return {"sub": user_id}


def _build_contract_app(*, fail_tx_create: bool = False):
    app = Application(database=False)
    wallet_repo = FakeWalletRepository()
    tx_repo = FakeTransactionRepository(fail_on_create=fail_tx_create)
    uow = FakeUnitOfWork(wallet_repo, tx_repo)

    wallet_service = WalletService(wallet_repository=wallet_repo)
    transaction_service = TransactionService(
        unit_of_work=uow,
        wallet_repository=wallet_repo,
        transaction_repository=tx_repo,
    )
    app.include_router(create_wallet_router(_header_auth, wallet_service))
    app.include_router(create_transaction_router(_header_auth, transaction_service))
    return app


def test_wallet_and_transaction_routers_enforce_contracts_over_http():
    async def exercise():
        app = _build_contract_app()
        transport = httpx.ASGITransport(app=app)
        owner_headers = {"x-test-user-id": "1"}
        other_headers = {"x-test-user-id": "2"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            unauth = await client.post("/api/v1/wallets")
            assert unauth.status_code == 401

            source = (await client.post("/api/v1/wallets", headers=owner_headers)).json()
            dest = (await client.post("/api/v1/wallets", headers=owner_headers)).json()
            foreign = (await client.post("/api/v1/wallets", headers=other_headers)).json()

            assert source["currency"] == "BTC"
            assert source["balance"] == "0.00000000"

            wallet_list = await client.get("/api/v1/wallets", headers=owner_headers)
            assert wallet_list.status_code == 200
            assert len(wallet_list.json()) == 2

            hidden = await client.get(
                f"/api/v1/wallets/{source['wallet_id']}",
                headers=other_headers,
            )
            assert hidden.status_code == 404

            deposit = await client.post(
                f"/api/v1/wallets/{source['wallet_id']}/deposit",
                headers=owner_headers,
                json={"amount": "2.00000000"},
            )
            assert deposit.status_code == 200
            assert deposit.json()["balance"] == "2.00000000"

            invalid_deposit = await client.post(
                f"/api/v1/wallets/{source['wallet_id']}/deposit",
                headers=owner_headers,
                json={"amount": "0"},
            )
            assert invalid_deposit.status_code == 422

            transfer = await client.post(
                "/api/v1/transfers",
                headers=owner_headers,
                json={
                    "source_wallet_id": source["wallet_id"],
                    "destination_wallet_id": dest["wallet_id"],
                    "amount": "0.75000000",
                },
            )
            assert transfer.status_code == 200
            assert transfer.json()["source_balance"] == "1.25000000"
            assert transfer.json()["destination_balance"] == "0.75000000"

            insufficient = await client.post(
                "/api/v1/transfers",
                headers=owner_headers,
                json={
                    "source_wallet_id": source["wallet_id"],
                    "destination_wallet_id": dest["wallet_id"],
                    "amount": "9.00000000",
                },
            )
            assert insufficient.status_code == 400

            cross_owner = await client.post(
                "/api/v1/transfers",
                headers=owner_headers,
                json={
                    "source_wallet_id": source["wallet_id"],
                    "destination_wallet_id": foreign["wallet_id"],
                    "amount": "0.10000000",
                },
            )
            assert cross_owner.status_code == 404

            missing = await client.get(
                f"/api/v1/wallets/{uuid.uuid4()}/transactions",
                headers=owner_headers,
            )
            assert missing.status_code == 404

            history = await client.get(
                f"/api/v1/wallets/{source['wallet_id']}/transactions",
                headers=owner_headers,
            )
            assert history.status_code == 200
            assert [item["transaction_type"] for item in history.json()] == [
                "transfer",
                "deposit",
            ]

    asyncio.run(exercise())


def test_persistence_conflict_maps_to_http_409_and_preserves_balance():
    async def exercise():
        app = _build_contract_app(fail_tx_create=True)
        transport = httpx.ASGITransport(app=app)
        headers = {"x-test-user-id": "1"}

        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            wallet = (await client.post("/api/v1/wallets", headers=headers)).json()
            failed_deposit = await client.post(
                f"/api/v1/wallets/{wallet['wallet_id']}/deposit",
                headers=headers,
                json={"amount": "1.00000000"},
            )
            assert failed_deposit.status_code == 409

            balance = await client.get(
                f"/api/v1/wallets/{wallet['wallet_id']}/balance",
                headers=headers,
            )
            assert balance.status_code == 200
            assert balance.json()["balance"] == "0.00000000"

    asyncio.run(exercise())
