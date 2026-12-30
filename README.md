# BTC D1 Trading Plan V2.0 (read-only)

## Upgrade from V1
Replace `main.py`, `requirements.txt`, `.github/workflows/report.yml`, and `tests/test_main.py` in your existing repository. Keep the existing repository secrets (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`). No OKX trading API key is needed. Commit to default branch.

## Run
GitHub > Actions > **BTC D1 Trading Plan V2** > Run workflow. After 07:05 Vietnam time (UTC+7), first run `dry_run=true`, download `btc-d1-v2-report` artifact, check report.txt. Then run `dry_run=false` to deliver Telegram. Manual only; no schedule and no orders.

## V2 changes
- 40+ consecutive completed UTC D1 candles and data-staleness checks.
- Confirmed 2-left/2-right pivot swings, HH/HL vs LH/LL, basic BOS.
- PA + Volume with 20-day breakout and volume confirmation.
- SMC 10-day sweep watch and next-day confirmation; no unverified order blocks/FVG.
- Instrument metadata checks, separate conservative hypothetical risk-sizing function (not activated without verified entry/stop/target/account assumptions).
- `report.txt` and `report.json` artifacts, six-part Vietnamese report, Telegram chunking.

## Explicit limitations
**This is a research / paper-alert report, NOT an executable trading signal.**
- AMT is not complete. Daily OHLCV cannot yield a defensible 20-day volume-at-price profile; do not infer POC/VAH/VAL. Trade-level historical data and profile engine are a separate V2.1 milestone.
- RR and contract quantity are not published until entry/SL/TP, account exposure, fees, funding, slippage, margin, and liquidation buffer can be validated. Never round up to minimum lot.
- `HH/HL` and BOS are simplified price-structure heuristics, not independently validated profitable strategies.
- Manual reruns may duplicate Telegram reports; persistent deduplication is not implemented.
- OKX API accessibility from GitHub-hosted runners must be tested live. No live OKX or Telegram calls were made while packaging.
- `dry_run=false` sends messages, **never places orders**.

## Verification
`python -m pip install -r requirements.txt && python -m pytest -q`

## Official references
- https://www.okx.com/docs-v5/en/
- https://docs.github.com/en/actions
- https://core.telegram.org/bots/api
