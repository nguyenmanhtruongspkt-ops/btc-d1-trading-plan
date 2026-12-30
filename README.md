# BTC D1 Trading Plan V1.0

Read-only OKX D1 report, manual GitHub Actions run, optional Telegram delivery. No trading orders. Vietnamese 6-section report.

## Setup
1. Create a **private** GitHub repository, upload all files preserving `.github/workflows/report.yml`.
2. Telegram: open `@BotFather`, `/newbot`, keep token secret. Open your bot and send `/start`.
3. Find your chat ID locally with `https://api.telegram.org/bot<TOKEN>/getUpdates` (do not share URL/token). Look for `message.chat.id`.
4. GitHub repository > Settings > Secrets and variables > Actions > New repository secret: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
5. GitHub > Actions > BTC D1 Trading Plan > Run workflow. First run with `dry_run=true`. Download `btc-d1-report` artifact and inspect `report.txt`. Then run with `dry_run=false` to send to Telegram.
6. Run after **07:05 Asia/Ho_Chi_Minh**, once the UTC D1 candle is complete and OKX has published it. This is a **manual** workflow; no scheduled execution.

## Guardrails
- OKX public endpoints only; do not add trading API keys.
- The script requires 31 consecutive completed 1Dutc candles and rejects stale/gapped data.
- A Price Action candidate is NOT an executable trade; missing fees/positions/margin or volume-at-price means no validated order size and no AMT signal.
- The Telegram report can be sent multiple times if manually rerun. No persistent deduplication yet.
- The report uses a one-day directional bias, not a full structural trend classifier. SMC is a sweep watchlist, not confirmed MSS. AMT remains NO SIGNAL until true volume-at-price is implemented.
- If OKX is blocked from GitHub-hosted runners, workflow fails without sending. Check the Actions log.

## Local tests
`pip install -r requirements.txt && pytest -q`

## References
- OKX API v5 documentation: https://www.okx.com/docs-v5/en/
- GitHub Actions: https://docs.github.com/en/actions
- Telegram Bot API: https://core.telegram.org/bots/api

Rules are implementation hypotheses to backtest. No profit claims.
