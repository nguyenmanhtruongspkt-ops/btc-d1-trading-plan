# BTC D1 Trading Plan V2.3 | True Volume-at-Price Engine

## What is implemented
- Aggregates **real trade records** by price into a 20-day BTC-USDT-SWAP volume profile; computes POC and a contiguous ~70% value area.
- Requires a provenance manifest with SHA256, declared full 20-day UTC coverage, exchange, instrument, and contract unit.
- Checks all 20 UTC days are represented, unique trade IDs, chronological timestamps, price tick, contract units and per-day base volume vs OKX D1 candles (max 0.5% deviation).
- **Fail closed:** absent/incomplete archive -> `DATA INCOMPLETE`; never substitutes the V2.2 typical-price proxy.
- Manual GitHub Actions, report artifact, Telegram optional, no trading orders.

## Important: source of tick trades
**This release does not automatically download 20 days of complete OKX trade history.** The OKX recent trades endpoint is not evidence of a complete 20-day archive. You must obtain a complete official or independently audited trade archive for BTC-USDT-SWAP, verify its schema, then convert to `data/trades.csv` and prepare `data/trades.manifest.json` with genuine SHA256 and coverage. Do not mark `complete=true` without evidence. For very large archives, do not commit them to GitHub: use a secured external artifact store and a separately audited downloader. This V2.3 is the validated computation component, not a fully automatic production ingestion pipeline.

CSV columns: `ts_ms,trade_id,price,size_contracts` sorted by timestamp, timestamps in UTC milliseconds, size in OKX contracts, no duplicates.

Manifest example (replace every placeholder with verified actual values):
```json
{"exchange":"OKX","instrument":"BTC-USDT-SWAP","record_type":"exchange_trades","complete":false,"size_unit":"contracts","source_url":"SOURCE_ARCHIVE_URL","start_ms":0,"end_ms":0,"sha256":"SHA256_OF_CSV"}
```
The report requires 20 **previous** UTC days, excluding the signal day. The manifest is a provenance assertion and volume checks are additional validation, not mathematical proof that every trade is present.

## Upgrade from V2.2
Create a backup branch. Replace `main.py`, `requirements.txt`, `.github/workflows/report.yml`; add `true_profile.py`, `tests/test_profile.py`. Remove obsolete tests importing functions removed from `main.py` (such as `tests/test_data.py` if it imports old modules), or preserve them on the backup branch. Keep Telegram secrets in GitHub Actions secrets. Run `dry_run=true` first after 07:05 VN. Download `btc-d1-v23-results` (`report.txt`, `data_quality.json`). Then `dry_run=false` sends the report only.

## Limitations
- AMT profile is unavailable until a genuine complete archive is supplied. If supplied and validated, profile is still dependent on archive provenance and bin-width choice (default 10 USDT).
- PA and SMC remain basic watchlists, not complete validated trading systems. No Entry/SL/TP or live position size is generated. Backtest and risk validation remain separate milestones.
- Test data are synthetic fixtures used ONLY for code tests, never for a market signal.
- Do not commit private credentials or bot tokens.

Official references: https://www.okx.com/docs-v5/en/ and https://core.telegram.org/bots/api
