# BTC D1 V3.0 Alpha Advanced (rebuilt package)

Research prototype for OKX BTC-USDT-SWAP, UTC D1 close 07:00 Vietnam. No order execution.

## Install
1. Backup your existing GitHub branch.
2. Copy ZIP contents into repository root, including `.github/workflows/report.yml`; replace old `main.py` and `requirements.txt`.
3. Keep existing GitHub Secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`; never commit their values.
4. GitHub Actions > BTC D1 V3 Alpha Advanced > Run workflow, after 07:05 Vietnam time, first with `dry_run=true`.
5. Download artifact `btc-d1-v3-alpha-advanced-results`, inspect `report.txt` and `analysis.json`.
6. `dry_run=false` sends Telegram, never sends OKX orders.

## Scope
External/internal confirmed D1 pivots, dynamic support/resistance in ATR, PA + Volume, SMC proxies, evidence-driven primary/alternative/no-trade scenarios. AMT fails closed (`DATA INCOMPLETE`) without verified trade archive. No Risk Engine PASS, live orders, backtesting or account data.

Volume is from OKX `volCcy` field (index 6) and should be checked against actual instrument semantics. Technical rules are research hypotheses, not proven trading edges. Synthetic data is used **only for tests**.

`python -m pip install -r requirements.txt && python -m pytest -q tests/test_engine.py`
