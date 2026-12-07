"""HTTP presentation layer for wallet endpoints."""

from uuid import UUID

from lenapi import Depends, JSONResponse, Router

from crypto_api.apps.wallets.schemas import WalletBalanceResponse, WalletResponse
from crypto_api.apps.wallets.services import WalletService
from crypto_api.core.http import execute_async_use_case


def create_wallet_router(jwt_auth, wallet_service: WalletService) -> Router:
    """Build the router exposing authenticated wallet management endpoints."""
    router = Router(prefix="/api/v1", tag_name="Wallets", auth=jwt_auth)

    @router.post("/wallets")
    async def create_wallet(identity=Depends(jwt_auth)):
        wallet = await execute_async_use_case(
            wallet_service.create_wallet(owner_id=int(identity["sub"]))
        )
        return JSONResponse(
            WalletResponse.from_model(wallet).model_dump(),
            status_code=201,
        )

    @router.get("/wallets")
    async def list_wallets(identity=Depends(jwt_auth)):
        wallets = await execute_async_use_case(
            wallet_service.list_wallets(owner_id=int(identity["sub"]))
        )
        return [WalletResponse.from_model(wallet).model_dump() for wallet in wallets]

    @router.get("/wallets/{wallet_id}")
    async def get_wallet(wallet_id: UUID, identity=Depends(jwt_auth)):
        wallet = await execute_async_use_case(
            wallet_service.get_wallet(
                owner_id=int(identity["sub"]),
                wallet_id=wallet_id,
            )
        )
        return WalletResponse.from_model(wallet).model_dump()

    @router.get("/wallets/{wallet_id}/balance")
    async def get_wallet_balance(wallet_id: UUID, identity=Depends(jwt_auth)):
        wallet = await execute_async_use_case(
            wallet_service.get_wallet(
                owner_id=int(identity["sub"]),
                wallet_id=wallet_id,
            )
        )
        return WalletBalanceResponse.from_model(wallet).model_dump()

    return router
