# BTC D1 V3.0 Alpha Advanced RC1

Research-only OKX BTC-USDT-SWAP D1 (UTC candle closes 07:00 Vietnam time). No live orders.

## RC1 corrections
- Support and resistance now preserve original confirmed pivot type. A resistance below current price is *not* automatically a support.
- Role reversal candidates are reported as unconfirmed, not traded. A full breakout/retest state machine remains future work.
- Both LONG and SHORT conditional scenarios are shown, including neutral WAIT.
- PA rejection signals require the correct original pivot type.
- AMT remains DATA INCOMPLETE without a verified True Volume Profile archive; risk validation remains disabled.

## GitHub upgrade
1. Backup existing branch; upload all ZIP contents into repo root (including hidden `.github/workflows/report.yml`).
2. Replace old `main.py`, `engine.py`, `data_engine.py`, `report_engine.py`, `requirements.txt` and workflow. Old tests are not run by this workflow.
3. Keep existing `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` secrets; never commit tokens.
4. Actions > BTC D1 V3 Alpha Advanced RC1 > Run workflow, after 07:05 Vietnam time; start with `dry_run=true`.
5. Download artifact `btc-d1-v3-alpha-advanced-rc1-results` containing `analysis.json` and `report.txt`.
6. `dry_run=false` sends Telegram, never places orders.

## Limitations
- Local tests use synthetic candles only; no live OKX or Telegram test completed.
- Volume is OKX candle `volCcy` field (index 6); verify its semantics with the actual instrument.
- Quantitative PA/SMC thresholds are research hypotheses, not proven trading signals.
- Role reversal is deliberately *not* auto-confirmed. No cost-adjusted RR, position sizing, backtesting, deduplication or live PASS.
