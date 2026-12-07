"""Persistence entity for recorded deposits and internal wallet transfers."""

from sqlalchemy import CheckConstraint, func

from lenapi import model

from crypto_api.apps.wallets.models import Wallet


class Transaction(model.Model):
    """A recorded deposit or transfer."""

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_transaction_amount_positive"),
    )

    id = model.AutoField(primary_key=True)
    transaction_id = model.UUIDField(unique=True, nullable=False)

    transaction_type = model.StringField(max_length=20, nullable=False)

    source_wallet_id = model.ForeignKeyField(
        Wallet,
        nullable=True,
        on_delete="PROTECT",
    )

    destination_wallet_id = model.ForeignKeyField(
        Wallet,
        nullable=False,
        on_delete="PROTECT",
    )

    amount = model.DecimalField(
        max_digits=20,
        decimal_places=8,
        nullable=False,
    )

    created_at = model.DateTimeField(
        server_default=func.now(),
        nullable=False,
    )
