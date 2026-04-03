from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    is_trader = models.BooleanField(default=False)


class TradingAccount(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="trading_accounts",
    )
    account_id = models.CharField(max_length=64, unique=True, db_index=True)
    balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    equity = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    starting_day_balance = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0"),
    )
    daily_loss_limit_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("5"),
    )
    total_loss_limit_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("10"),
    )
    is_active = models.BooleanField(default=True)
    halted_at = models.DateTimeField(null=True, blank=True)
    halt_reason = models.CharField(max_length=32, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.account_id} ({'ACTIVE' if self.is_active else 'INACTIVE'})"


class TradeHistory(models.Model):
    trading_account = models.ForeignKey(
        TradingAccount,
        on_delete=models.CASCADE,
        related_name="trades",
    )
    symbol = models.CharField(max_length=32)
    entry_price = models.DecimalField(max_digits=18, decimal_places=6)
    exit_price = models.DecimalField(max_digits=18, decimal_places=6)
    profit = models.DecimalField(max_digits=18, decimal_places=2)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name_plural = "Trade histories"

    def __str__(self):
        return f"{self.symbol} @ {self.timestamp:%Y-%m-%d %H:%M}"


class DemoLead(models.Model):
    """Inbound B2B demo requests from the marketing landing page."""

    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    company = models.CharField(max_length=200)
    phone = models.CharField(max_length=40, blank=True)
    team_size = models.CharField(max_length=32, blank=True)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.company} — {self.email}"
