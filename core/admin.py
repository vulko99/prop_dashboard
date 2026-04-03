from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import DemoLead, TradeHistory, TradingAccount, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Trading", {"fields": ("is_trader",)}),
    )
    list_display = ("username", "email", "is_trader", "is_staff", "is_active")
    list_filter = ("is_trader", "is_staff", "is_active")


@admin.register(TradingAccount)
class TradingAccountAdmin(admin.ModelAdmin):
    list_display = (
        "account_id",
        "user",
        "balance",
        "equity",
        "starting_day_balance",
        "daily_loss_limit_percent",
        "total_loss_limit_percent",
        "is_active",
        "halt_reason",
        "halted_at",
        "updated_at",
    )
    list_filter = ("is_active", "halt_reason")
    search_fields = ("account_id", "user__username")
    readonly_fields = ("updated_at",)


@admin.register(DemoLead)
class DemoLeadAdmin(admin.ModelAdmin):
    list_display = ("company", "full_name", "email", "team_size", "created_at")
    list_filter = ("created_at",)
    search_fields = ("company", "email", "full_name")
    readonly_fields = ("created_at",)


@admin.register(TradeHistory)
class TradeHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "trading_account",
        "symbol",
        "entry_price",
        "exit_price",
        "profit",
        "timestamp",
    )
    list_filter = ("trading_account", "symbol")
    search_fields = ("symbol",)
