"""Shared domain value types and formatting helpers."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field

SUPPORTED_CURRENCY = "BTC"
DECIMAL_SCALE_FORMAT = ".8f"

WalletAmount = Annotated[
    Decimal,
    Field(gt=0, max_digits=20, decimal_places=8),
]


def format_amount(value: Decimal) -> str:
    """Format a fixed-precision decimal amount as an 8-decimal-place string."""
    return format(value, DECIMAL_SCALE_FORMAT)
