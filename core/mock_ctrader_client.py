"""
Placeholder cTrader Open API client.

Override equity per account for integration tests and the kill-switch drill:

    from core.mock_ctrader_client import set_mock_equity
    set_mock_equity("DEMO-001", Decimal("94000"))

Swap ``get_current_equity`` with the real SDK call when connecting live data.
"""

from decimal import Decimal
import logging
from typing import Union

logger = logging.getLogger(__name__)

Number = Union[Decimal, float, int]

# In-memory overrides keyed by ``TradingAccount.account_id``.
_MOCK_EQUITY_OVERRIDES: dict[str, Decimal] = {}


def set_mock_equity(account_id: str, equity: Number) -> None:
    """Force simulated broker equity for ``account_id`` (used in admin / shell tests)."""
    _MOCK_EQUITY_OVERRIDES[str(account_id)] = Decimal(str(equity))


def clear_mock_equity(account_id: str) -> None:
    _MOCK_EQUITY_OVERRIDES.pop(str(account_id), None)


def get_current_equity(account_id: str, fallback_equity: Number) -> Decimal:
    """
    Simulated REST poll: returns the latest equity for the linked cTrader account.

    When no override exists, returns ``fallback_equity`` (typically the last
    Django-stored ``TradingAccount.equity``).
    """
    aid = str(account_id)
    if aid in _MOCK_EQUITY_OVERRIDES:
        return _MOCK_EQUITY_OVERRIDES[aid]
    return Decimal(str(fallback_equity))


def close_all_positions(account_id: str) -> None:
    """
    Kill-switch: flatten all open positions at the broker.

    Replace with the cTrader Open API position-close routine in production.
    """
    logger.warning("[MOCK cTrader] close_all_positions account_id=%s", account_id)
