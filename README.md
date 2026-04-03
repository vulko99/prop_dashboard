# Prop Firm Risk Management Platform (MVP)

Django 5.1 stack with Celery + Redis risk sweeps, a Tailwind dark dashboard, a mock cTrader equity feed, and optional GPT‑4o psychology analysis (LangChain).

## Prerequisites

- Python 3.11+
- Redis (local install or Docker)

## Setup

```bash
cd prop_firm
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Optional: copy environment defaults (PowerShell):

```powershell
$env:DJANGO_SECRET_KEY = "change-me-in-prod"
$env:OPENAI_API_KEY = "sk-..."   # optional; AI panel falls back if missing
```

Run migrations and create a superuser:

```bash
python manage.py migrate
python manage.py createsuperuser
```

## Run locally

Terminal 1 — Django:

```bash
python manage.py runserver
```

Terminal 2 — Redis (if needed):

```bash
docker run --rm -p 6379:6379 redis:7-alpine
```

**Linux/macOS** — one terminal can run worker **and** beat:

```bash
celery -A config worker --beat --loglevel=info
```

**Windows** — run **two** terminals (`worker` cannot embed `--beat`):

```powershell
.\.venv\Scripts\celery -A config worker --loglevel=info --pool=solo
.\.venv\Scripts\celery -A config beat --loglevel=info
```

On Windows, `--pool=solo` avoids multiprocessing issues.

Open:

- **B2B landing** (features, pricing, book a demo): <http://127.0.0.1:8000/landing/>
- Trader login: <http://127.0.0.1:8000/accounts/login/>
- Dashboard: <http://127.0.0.1:8000/> after sign-in (link a `TradingAccount` to that user in Admin)
- Admin (staff): <http://127.0.0.1:8000/admin/> — **Demo leads** from the landing form appear under **Demo leads**.

## Demo charts & ledger

Populate sample executions for investor-style demos:

```bash
python manage.py seed_demo_trades YOUR_ACCOUNT_ID --count 16
```

Refresh the dashboard; equity path, P&L bars, win/loss mix, and the ledger table reflect real rows (badges hide once history exists).

## Kill-switch drill

1. In Admin, create a `TradingAccount` with `starting_day_balance` and `equity` at **100000**, `daily_loss_limit_percent` **5**, linked to your user. Set `account_id` (e.g. `DEMO-001`).
2. In a Django shell, force broker equity below the floor (\$95,000 for a 5% limit):

```bash
python manage.py shell
```

```python
from decimal import Decimal
from core.mock_ctrader_client import set_mock_equity
set_mock_equity("DEMO-001", Decimal("94000"))
```

3. Watch the Celery logs: within **5 seconds** the task should call `close_all_positions`, set `is_active=False`, persist equity, and set `halt_reason` / `halted_at`. The dashboard shows a halt banner, frozen book equity, and a full red limit bar.

**Total loss rule:** the sweep also compares equity to **funded balance** (`balance`) vs `total_loss_limit_percent` (default 10%). Funded floor = `balance × (1 − total%/100)`.

**Re-enable after a drill:** in Admin, set `is_active=True`, fix `equity` / `starting_day_balance` / `balance` as needed, clear `halt_reason` and `halted_at`, save.

## PostgreSQL later

Point `DATABASES['default']` at PostgreSQL using `django.db.backends.postgresql`; models use standard fields compatible with both SQLite and PostgreSQL.

## Production cTrader

Replace `get_current_equity` / `close_all_positions` in `core/mock_ctrader_client.py` with the official cTrader Open API Python SDK while keeping the same function signatures used by `core/tasks.py`.
