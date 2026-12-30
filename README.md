# BTC D1 Trading Plan V2.2: Data Engine

## Install in existing repository
Replace `.github/workflows/report.yml`, `main.py`, `requirements.txt`; **add** `data_engine.py` and `tests/test_data.py`. Preserve existing Telegram GitHub secrets. The V2.2 workflow calls `main.py` from repo root. Keep existing V2.1 files as a backup in a branch, not duplicate workflow names.

GitHub > Actions > BTC D1 Trading Plan V2.2 > Run workflow, `dry_run=true` first, after 07:05 Vietnam time. Download `btc-d1-v22-results`: `report.txt` and `data_quality.json`. Then set `dry_run=false` to send to Telegram. No orders are placed.

## Data Engine
- Pulls 60 confirmed 1Dutc candles and 20 complete days of 15-minute UTC candles (1920 bars), with OKX history-candles cursor pagination, gap checks, timestamps and OHLCV validation.
- Compares 15-minute base-volume totals against 20 matching D1 volumes, max 2% deviation (research threshold). If incomplete, FAIL CLOSED: no report sent.
- Fetches instrument specifications; funding and open interest as optional snapshots, not trade signals.
- Creates **15-minute typical-price volume allocation proxy**, 10-USDT bins, approximate 70% contiguous area. **This is NOT actual trade-by-price Volume Profile.** Do not treat proxy POC/VAH/VAL as verified AMT levels; AMT remains DATA INCOMPLETE.
- Data comes from OKX public API only. No account API keys needed. Manual GitHub Actions only. No automatic schedule, no trade placement.

## Important constraints
- This is a **Data Engine milestone**, not a completed three-strategy engine. PA breakout and SMC sweep are simplified watchlists. No executable signal, validated position size or backtest is claimed.
- The historical 15m request may require ~20 API calls. API rate limits, geographic blocking and network errors can prevent success; inspect Actions log.
- True AMT requires complete exchange trade-level history or an audited volume-at-price feed. The OKX public recent trades endpoint is not a substitute for a complete 20-day archive.
- If your environment uses a different OKX API domain, set `OKX_BASE_URL` in the workflow job env only after verifying the official domain.
- Tests use synthetic fixtures **only** to test code, never as market data or signals.

## Official docs
https://www.okx.com/docs-v5/en/
https://docs.github.com/en/actions
https://core.telegram.org/bots/api
