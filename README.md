# BTC D1 Trading Plan V3.0 Alpha

## Scope
Manual GitHub Actions workflow, public OKX BTC-USDT-SWAP 1Dutc data, D1-only signal decisions after 07:05 Vietnam time, rule-based Quantitative Strategy Engine and Market Context & Scenario Engine, six-part Vietnamese report, optional Telegram. Paper only, no orders.

## Install / upgrade
1. Create backup branch of V2.3. Replace `.github/workflows/report.yml`, `main.py`, `requirements.txt`. Add `engine.py`, `tests/test_engine.py`. **Delete old incompatible tests** (`tests/test_profile.py`, `tests/test_data.py`, `tests/test_main.py`) from active default branch, retaining them on backup branch.
2. Preserve existing GitHub Actions secrets `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. Do not put credentials in code.
3. Actions > BTC D1 Trading Plan V3 Alpha > Run workflow, `dry_run=true` after 07:05 VN. Download `btc-d1-v3-alpha-results`: `report.txt`, `analysis.json`.
4. If validated, run `dry_run=false` to send Telegram only. No order endpoints.

## Current Alpha capabilities
- 20D breakout/breakdown with relative volume and candle-shape confirmation.
- 20D false breakout watch, 10D liquidity sweep watch, 3-candle FVG watch.
- Confirmed 2-left/2-right pivots, simple HH/HL vs LH/LL and BOS, deterministic regime/context scenarios.
- AMT remains `DATA INCOMPLETE` unless an independently validated true trade-by-price profile is supplied to `engine.analyze` in a future integration. This workflow does **not** load trade archives and will not generate true POC/VAH/VAL.
- Candidate is not PASS. No position size, net RR, account exposure or liquidation buffer validation. No backtest or profitability claim.
- Manual reruns can duplicate Telegram messages; deduplication is a later milestone.

## Tests
`python -m pip install -r requirements.txt && python -m pytest -q`

## Methodology
Rules are research hypotheses, not quotations from books. Suggested foundations: Anna Coulling, *A Complete Guide to Volume Price Analysis*; Mark Andrew Lim, *The Handbook of Technical Analysis*; Jack Schwager, *Market Wizards*; John Carter, *Mastering the Trade*. No verified chapter/page attribution is claimed.

## Official API
https://www.okx.com/docs-v5/en/
