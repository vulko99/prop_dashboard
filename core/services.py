import json
import logging
import os
from typing import Any

from django.conf import settings
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from .models import TradeHistory, TradingAccount

logger = logging.getLogger(__name__)


def _serialize_trades(trades: list[TradeHistory]) -> str:
    rows = []
    for t in trades:
        rows.append(
            {
                "symbol": t.symbol,
                "entry_price": str(t.entry_price),
                "exit_price": str(t.exit_price),
                "profit": str(t.profit),
                "timestamp": t.timestamp.isoformat(),
            }
        )
    return json.dumps(rows, indent=2)


def analyze_trader_psychology(account: TradingAccount) -> dict[str, Any]:
    """
    Send the 10 most recent trades to GPT-4o via LangChain.
    Returns JSON with keys exactly:
      - "Risk Score (1-100)"
      - "Behavioral Warning"
    """
    trades = list(
        TradeHistory.objects.filter(trading_account=account).order_by("-timestamp")[:10]
    )
    if not trades:
        return {
            "Risk Score (1-100)": 50,
            "Behavioral Warning": "Insufficient trade history for behavioral inference.",
        }

    api_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        logger.warning("OPENAI_API_KEY not set; returning placeholder psychology analysis")
        return {
            "Risk Score (1-100)": 50,
            "Behavioral Warning": "OpenAI API key not configured (set OPENAI_API_KEY).",
        }

    llm = ChatOpenAI(
        model="gpt-4o",
        api_key=api_key,
        temperature=0.2,
    )
    system = SystemMessage(
        content=(
            "You are a senior prop-firm risk psychologist. "
            "Given recent trades (JSON), assess impulsivity, revenge trading, "
            "over-leverage patterns, and discipline. Respond with ONLY valid JSON "
            'with keys "Risk Score (1-100)" (integer) and "Behavioral Warning" (short string).'
        )
    )
    human = HumanMessage(
        content=(
            "Analyze these trades and output JSON only, no markdown:\n"
            f"{_serialize_trades(trades)}"
        )
    )
    resp = llm.invoke([system, human])
    text = (resp.content or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].lstrip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        logger.exception("Failed to parse OpenAI JSON: %s", text[:500])
        return {
            "Risk Score (1-100)": 50,
            "Behavioral Warning": "Model output was not valid JSON; check logs.",
        }

    score = data.get("Risk Score (1-100)", data.get("risk_score", 50))
    warning = data.get("Behavioral Warning", data.get("behavioral_warning", "No warning."))
    try:
        score_int = int(score)
    except (TypeError, ValueError):
        score_int = 50
    score_int = max(1, min(100, score_int))
    return {
        "Risk Score (1-100)": score_int,
        "Behavioral Warning": str(warning),
    }
