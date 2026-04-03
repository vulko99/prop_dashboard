import json
from decimal import Decimal

from asgiref.sync import sync_to_async
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.urls import reverse

from . import mock_ctrader_client
from .dashboard_charts import build_dashboard_charts
from .forms import BookDemoForm
from .models import TradeHistory, TradingAccount
from .services import analyze_trader_psychology

_HALT_LABELS = {
    "daily_loss": "Daily loss limit exceeded (intraday floor breached).",
    "total_loss": "Maximum drawdown exceeded (total loss limit vs funded balance).",
}


@login_required
async def dashboard(request: HttpRequest) -> HttpResponse:
    user_id = await sync_to_async(lambda: request.user.pk)()
    account = (
        await TradingAccount.objects.filter(user_id=user_id)
        .select_related("user")
        .afirst()
    )
    psych = None
    psych_text = None
    if request.GET.get("psych") == "1":
        if account:
            psych = await sync_to_async(analyze_trader_psychology)(account)
            psych_text = json.dumps(psych, indent=2, ensure_ascii=False)
            psych_score = psych.get("Risk Score (1-100)")
            psych_warning = psych.get("Behavioral Warning")

    current_equity = None
    daily_limit_pct = Decimal("5")
    starting = None
    loss_pct_of_day = Decimal("0")
    usage_ratio = Decimal("0")
    is_active = True
    account_id = None
    equity_is_live = False
    halt_message = ""
    halted_at = None
    chart_data: dict = {}
    intraday_return_pct = None
    funded_drawdown_pct = None
    buffer_to_daily_floor = None
    recent_trades: list = []
    psych_score = None
    psych_warning = None

    if account:
        daily_limit_pct = account.daily_loss_limit_percent
        starting = account.starting_day_balance
        is_active = account.is_active
        account_id = account.account_id
        halted_at = account.halted_at
        halt_message = _HALT_LABELS.get(account.halt_reason, "") if not is_active else ""

        if is_active:
            current_equity = mock_ctrader_client.get_current_equity(
                account.account_id,
                account.equity,
            )
            equity_is_live = True
        else:
            current_equity = account.equity
            equity_is_live = False

        if starting and starting > 0:
            loss_pct_of_day = (starting - current_equity) / starting * Decimal("100")
            if loss_pct_of_day < 0:
                loss_pct_of_day = Decimal("0")
            if daily_limit_pct > 0:
                usage_ratio = loss_pct_of_day / daily_limit_pct * Decimal("100")
        usage_ratio = max(Decimal("0"), min(Decimal("150"), usage_ratio))

        if starting and starting > 0 and current_equity is not None:
            intraday_return_pct = float(
                (current_equity - starting) / starting * Decimal("100")
            )
        funded = account.balance
        if funded and funded > 0 and current_equity is not None:
            funded_drawdown_pct = float(
                (funded - current_equity) / funded * Decimal("100")
            )
            if funded_drawdown_pct < 0:
                funded_drawdown_pct = 0.0

        if starting and starting > 0 and current_equity is not None:
            dl = daily_limit_pct / Decimal("100")
            floor = starting * (Decimal("1") - dl)
            buffer_to_daily_floor = float(current_equity - floor)

        chart_data = await sync_to_async(build_dashboard_charts)(
            account,
            current_equity if current_equity is not None else Decimal("0"),
            float(usage_ratio),
        )

        recent_trades = await sync_to_async(
            lambda: list(
                TradeHistory.objects.filter(trading_account=account).order_by("-timestamp")[:16]
            )
        )()

    if account and not is_active:
        bar_width = 100.0
        bar_tone = "crit"
    else:
        bar_width = float(min(100, max(0, float(usage_ratio))))
        if usage_ratio <= Decimal("50"):
            bar_tone = "safe"
        elif usage_ratio <= Decimal("85"):
            bar_tone = "warn"
        else:
            bar_tone = "crit"

    context = {
        "account": account,
        "current_equity": current_equity,
        "starting_day_balance": starting,
        "daily_loss_limit_percent": daily_limit_pct,
        "loss_pct_of_day": loss_pct_of_day,
        "usage_ratio": usage_ratio,
        "bar_width": bar_width,
        "bar_tone": bar_tone,
        "psych_analysis_text": psych_text,
        "account_id": account_id,
        "is_active": is_active,
        "equity_is_live": equity_is_live,
        "halt_message": halt_message,
        "halted_at": halted_at,
        "chart_data": chart_data,
        "intraday_return_pct": intraday_return_pct,
        "funded_drawdown_pct": funded_drawdown_pct,
        "buffer_to_daily_floor": buffer_to_daily_floor,
        "recent_trades": recent_trades,
        "psych_score": psych_score,
        "psych_warning": psych_warning,
    }
    return await sync_to_async(render)(request, "core/dashboard.html", context)


@login_required
async def trader_psychology_json(request: HttpRequest) -> JsonResponse:
    user_id = await sync_to_async(lambda: request.user.pk)()
    account = await TradingAccount.objects.filter(user_id=user_id).afirst()
    if not account:
        return JsonResponse({"error": "No trading account linked to this user."}, status=404)
    data = await sync_to_async(analyze_trader_psychology)(account)
    return JsonResponse(data)


def landing(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = BookDemoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Thanks — we received your request. Our team will reach out shortly.",
            )
            return HttpResponseRedirect(reverse("landing") + "#demo")
    else:
        form = BookDemoForm()
    return render(request, "core/landing.html", {"form": form})
