"""Persistence entity for user-owned cryptocurrency wallets."""

from sqlalchemy import CheckConstraint, func

from lenapi import model
from lenapi.models import User


class Wallet(model.Model):
    """A simulated cryptocurrency wallet owned by a user."""

    __table_args__ = (
        CheckConstraint("balance >= 0", name="ck_wallet_balance_non_negative"),
    )

    id = model.AutoField(primary_key=True)
    wallet_id = model.UUIDField(unique=True, nullable=False)

    owner_id = model.ForeignKeyField(
        User,
        nullable=False,
        on_delete="PROTECT",
    )

    currency = model.StringField(max_length=10, default="BTC", nullable=False)

    balance = model.DecimalField(
        max_digits=20,
        decimal_places=8,
        default=0,
        nullable=False,
    )

    created_at = model.DateTimeField(
        server_default=func.now(),
        nullable=False,
    )
