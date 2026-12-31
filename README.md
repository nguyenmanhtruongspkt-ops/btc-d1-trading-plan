# BTC D1 Trading System V3.0 Alpha Stable

Research-only BTC-USDT-SWAP on OKX, UTC D1 candle closes at 07:00 Vietnam time. No live orders.

## Upgrade existing GitHub repository
1. Backup the existing RC1 branch.
2. Extract ZIP and copy all files into repo root, including `.github/workflows/report.yml`.
3. Replace older `main.py`, `engine.py`, `scenario_engine.py`, `report_engine.py`, `data_engine.py`, `requirements.txt`. Archive obsolete tests/workflows; this workflow only runs `tests/test_stable.py`.
4. Keep secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`; never commit their values.
5. Actions > BTC D1 V3 Alpha Stable > Run workflow after 07:05 Vietnam time with `dry_run=true`.
6. Download artifact `btc-d1-v3-alpha-stable-results`: `analysis.json`, `report.txt`.
7. After inspecting output, `dry_run=false` sends Telegram. No orders are placed.

## Scope and limitations
- Confirmed external (4+4) and internal (2+2) D1 pivots; source type preserved. Broken levels are NOT auto-confirmed role reversals.
- PA + Volume and SMC rule-based research hypotheses. Four scenario families: breakout, rejection, pullback, failed breakout; conditional WATCH vs technical CANDIDATE.
- AMT remains `DATA INCOMPLETE` until full trade archive is verified. No proxy POC/VAH/VAL.
- All final decisions WAIT because Risk Engine, fees, funding, slippage, position sizing and backtest are unfinished.
- OKX `volCcy` index 6 used for relative volume. Confirm actual semantics before interpreting it.
- Synthetic data is used only in unit tests. GitHub live OKX and Telegram integration are not verified locally.
- No Telegram deduplication; repeated `dry_run=false` runs can send repeated messages.

Run locally: `python -m pip install -r requirements.txt && python -m pytest -q tests/test_stable.py`
