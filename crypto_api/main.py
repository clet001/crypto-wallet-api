"""Composition root for the Crypto Wallet API."""

from lenapi_bootstrap import create_app

# LenAPI must configure the project namespace before importing models or routers.
app = create_app(__file__, __package__)

from crypto_api.apps.auth.router import create_auth_router
from crypto_api.apps.auth.services import AuthService
from crypto_api.apps.transactions.repositories import SQLAlchemyTransactionRepository
from crypto_api.apps.transactions.router import create_transaction_router
from crypto_api.apps.transactions.services import TransactionService
from crypto_api.apps.wallets.repositories import SQLAlchemyWalletRepository
from crypto_api.apps.wallets.router import create_wallet_router
from crypto_api.apps.wallets.services import WalletService
from crypto_api.core.database import LenAPIUnitOfWork


def _wire_sectors(application) -> None:
    """Instantiate infrastructure adapters, services, and mount sector routers."""
    unit_of_work = LenAPIUnitOfWork(application.async_database)
    wallet_repository = SQLAlchemyWalletRepository()
    transaction_repository = SQLAlchemyTransactionRepository()

    auth_service = AuthService()
    wallet_service = WalletService(wallet_repository=wallet_repository)
    transaction_service = TransactionService(
        unit_of_work=unit_of_work,
        wallet_repository=wallet_repository,
        transaction_repository=transaction_repository,
    )

    jwt_auth = application.authenticator
    application.include_router(jwt_auth.router())
    application.include_router(create_auth_router(auth_service))
    application.include_router(create_wallet_router(jwt_auth, wallet_service))
    application.include_router(
        create_transaction_router(jwt_auth, transaction_service)
    )


_wire_sectors(app)


@app.get("/", tag_name="Health")
def home():
    """Return service health status."""
    return {"message": "Crypto Wallet API is running"}
