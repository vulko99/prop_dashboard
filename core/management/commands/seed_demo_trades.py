from decimal import Decimal

from django.core.management.base import BaseCommand

from core.models import TradeHistory, TradingAccount


class Command(BaseCommand):
    help = "Append demo TradeHistory rows to a TradingAccount for chart/UI demos."

    def add_arguments(self, parser):
        parser.add_argument("account_id", type=str, help="TradingAccount.account_id")
        parser.add_argument("--count", type=int, default=12)

    def handle(self, *args, **options):
        aid = options["account_id"]
        n = max(1, options["count"])
        acc = TradingAccount.objects.filter(account_id=aid).first()
        if not acc:
            self.stderr.write(self.style.ERROR(f"No TradingAccount with account_id={aid!r}"))
            return

        specs = [
            ("EURUSD", "1.084500"),
            ("XAUUSD", "2650.750000"),
            ("BTCUSD", "98500.000000"),
        ]
        profits = [-220, 140, -75, 260, 95, -150, 310, -60, 180, -110, 420, -90, 55, -180, 200, -35]

        for i in range(n):
            sym, mid = specs[i % len(specs)]
            mid_d = Decimal(mid)
            pnl = Decimal(str(profits[i % len(profits)]))
            tick = abs(pnl) / Decimal("50000") if "EUR" in sym else abs(pnl) / Decimal("200")
            if pnl >= 0:
                entry, exit_ = mid_d, mid_d + tick
            else:
                entry, exit_ = mid_d + tick, mid_d
            TradeHistory.objects.create(
                trading_account=acc,
                symbol=sym,
                entry_price=entry.quantize(Decimal("0.000001")),
                exit_price=exit_.quantize(Decimal("0.000001")),
                profit=pnl,
            )

        self.stdout.write(self.style.SUCCESS(f"Inserted {n} demo trades for {aid}"))
