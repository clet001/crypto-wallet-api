"""HTTP presentation layer for deposit, transfer, and transaction history endpoints."""

from uuid import UUID

from lenapi import Depends, Router

from crypto_api.apps.transactions.schemas import (
    DepositRequest,
    DepositResponse,
    TransactionHistoryItem,
    TransferRequest,
    TransferResponse,
)
from crypto_api.apps.transactions.services import TransactionService
from crypto_api.core.http import execute_async_use_case


def create_transaction_router(
    jwt_auth,
    transaction_service: TransactionService,
) -> Router:
    """Build the router exposing authenticated deposit, transfer, and history endpoints."""
    router = Router(prefix="/api/v1", tag_name="Transactions", auth=jwt_auth)

    @router.post("/wallets/{wallet_id}/deposit")
    async def deposit(
        wallet_id: UUID,
        data: DepositRequest,
        identity=Depends(jwt_auth),
    ):
        wallet, record = await execute_async_use_case(
            transaction_service.deposit(
                owner_id=int(identity["sub"]),
                wallet_id=wallet_id,
                amount=data.amount,
            )
        )
        return DepositResponse.from_models(wallet, record).model_dump()

    @router.post("/transfers")
    async def transfer(data: TransferRequest, identity=Depends(jwt_auth)):
        source, destination, record = await execute_async_use_case(
            transaction_service.transfer(
                owner_id=int(identity["sub"]),
                source_wallet_id=data.source_wallet_id,
                destination_wallet_id=data.destination_wallet_id,
                amount=data.amount,
            )
        )
        return TransferResponse.from_models(source, destination, record).model_dump()

    @router.get("/wallets/{wallet_id}/transactions")
    async def wallet_transactions(wallet_id: UUID, identity=Depends(jwt_auth)):
        records = await execute_async_use_case(
            transaction_service.list_wallet_transactions(
                owner_id=int(identity["sub"]),
                wallet_id=wallet_id,
            )
        )
        return [
            TransactionHistoryItem.from_model(record).model_dump()
            for record in records
        ]

    return router
