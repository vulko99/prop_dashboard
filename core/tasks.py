from decimal import Decimal

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from . import mock_ctrader_client
from .models import TradingAccount


@shared_task
def check_account_violation() -> None:
    """
    Periodic risk sweep: enforce daily loss (vs starting_day_balance) and
    total loss / max drawdown (vs funded balance). On breach, flatten and halt.
    """
    for account in TradingAccount.objects.filter(is_active=True).iterator():
        current = mock_ctrader_client.get_current_equity(account.account_id, account.equity)
        daily_pct = account.daily_loss_limit_percent / Decimal("100")
        daily_floor = account.starting_day_balance * (Decimal("1") - daily_pct)
        total_pct = account.total_loss_limit_percent / Decimal("100")
        funded = account.balance
        total_floor = (
            funded * (Decimal("1") - total_pct) if funded and funded > 0 else None
        )

        reason = ""
        if current < daily_floor:
            reason = "daily_loss"
        elif total_floor is not None and current < total_floor:
            reason = "total_loss"

        if reason:
            mock_ctrader_client.close_all_positions(account.account_id)
            with transaction.atomic():
                TradingAccount.objects.filter(pk=account.pk).update(
                    equity=current,
                    is_active=False,
                    halted_at=timezone.now(),
                    halt_reason=reason,
                )
        else:
            TradingAccount.objects.filter(pk=account.pk).update(equity=current)
