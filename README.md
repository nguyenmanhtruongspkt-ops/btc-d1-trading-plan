# BTC D1 Trading Plan V2.1

Read-only, manual GitHub Actions workflow, paper research. No orders, no OKX account API key.

## Upgrade from V2.0
Replace `main.py`, `requirements.txt`, `tests/test_main.py`, `.github/workflows/report.yml` in your existing repository. Preserve GitHub secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Commit on default branch. Run **Actions > BTC D1 Trading Plan V2.1 > Run workflow** after 07:05 Vietnam time. First `dry_run=true`, download artifact `btc-d1-v21-report`, review `report.txt` and `report.json`; then `dry_run=false` to send Telegram.

## Features
- Closed 1Dutc candles, 40-day continuous history, verified OKX linear USDT contract metadata.
- PA + Volume: 20D breakout, candle shape and 1.5x volume confirmation. Pullback/rejection are watchlist, not validated execution rules.
- SMC: confirmed 2+2 swing pivots, simplified BOS, 10D liquidity sweep and next-day confirmation, three-candle FVG detection (not proof of unmitigated zone).
- AMT: **optional** true trade-by-price CSV `data/trades.csv`, with `data/trades.csv.manifest.json`. If missing/incomplete, explicit `DATA INCOMPLETE`. CSV columns `ts_ms,price,size_btc`; timestamp UTC milliseconds, size base BTC. Manifest schema: `{"instrument":"BTC-USDT-SWAP","complete":true,"start_ms":0,"end_ms":0,"size_unit":"BTC"}` with real covered timestamps. Only set `complete=true` after independent validation of the entire 20-day tick dataset. A manifest is an operator assertion, not independently proven by the script. Never use sample or fabricated volume data for a live profile. Fixed 10-USDT bin width is a research assumption; value area is an approximate contiguous 70% profile.
- Paper risk function estimates fee, slippage and adverse funding, rounds quantity down. It is not invoked for real trades because verified entry/SL/TP, margin, exposure, and liquidation buffer are unavailable.
- Six-section Vietnamese report and Telegram chunks. Manual reruns can send duplicate reports.

## Remaining work before live use
1. Acquire and validate complete 20-day OKX trade-by-price archive (or reliable official historical trades); do not equate last trades endpoint with complete archive.
2. Validate PA pullback/rejection, SMC displacement/OB/FVG mitigation, AMT value acceptance with walk-forward out-of-sample backtest.
3. Add robust deduplication, full account exposure/risk limits, verified fees/funding and liquidation-buffer checks.
4. Keep dry-run and paper trading until empirical results and operational tests are reviewed.

## Tests
`python -m pip install -r requirements.txt && python -m pytest -q`

## References
- https://www.okx.com/docs-v5/en/
- https://docs.github.com/en/actions
- https://core.telegram.org/bots/api
