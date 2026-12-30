"""BTC D1 Trading Plan v1.0: deterministic, read-only, no order placement."""
import os
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import requests

BASE = 'https://www.okx.com'
INST = 'BTC-USDT-SWAP'
VN = timezone(timedelta(hours=7))
S = requests.Session()
S.headers.update({'User-Agent': 'btc-d1-paper-report/1.0'})


def get(path, params):
    for attempt in range(3):
        try:
            r = S.get(BASE + path, params=params, timeout=15)
            r.raise_for_status()
            j = r.json()
            if j.get('code') != '0':
                raise ValueError('OKX API code: ' + str(j.get('code')))
            return j['data']
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def candles(now_ms):
    rows = get('/api/v5/market/history-candles', {'instId': INST, 'bar': '1Dutc', 'limit': '100'})
    parsed = []
    for x in rows:
        if len(x) < 9 or x[8] != '1':
            continue
        ts = int(x[0])
        # UTC daily candle starts at 00:00 UTC and closes at next 00:00 UTC.
        if ts + 86400000 > now_ms:
            continue
        o, h, l, c = [Decimal(v) for v in x[1:5]]
        vol = Decimal(x[6])  # volCcy: base currency volume for linear swaps
        if not (l <= min(o, c) <= max(o, c) <= h and vol > 0):
            raise ValueError('Invalid candle')
        parsed.append({'ts': ts, 'o': o, 'h': h, 'l': l, 'c': c, 'v': vol})
    parsed.sort(key=lambda x: x['ts'])
    if len(parsed) < 31:
        raise ValueError('Insufficient closed D1 history (need >=31)')
    if any(b['ts'] - a['ts'] != 86400000 for a, b in zip(parsed, parsed[1:])):
        raise ValueError('Gapped daily candles')
    if now_ms - (parsed[-1]['ts'] + 86400000) > 36 * 3600000:
        raise ValueError('Stale latest closed candle')
    return parsed


def instrument():
    data = get('/api/v5/public/instruments', {'instType': 'SWAP', 'instId': INST})
    if len(data) != 1:
        raise ValueError('Instrument missing')
    x = data[0]
    if x.get('state') != 'live' or x.get('settleCcy') != 'USDT' or x.get('ctType') != 'linear':
        raise ValueError('Not live linear USDT swap')
    for k in ('ctVal', 'tickSz', 'lotSz', 'minSz'):
        if Decimal(x[k]) <= 0:
            raise ValueError('Invalid instrument ' + k)
    return x


def f(x):
    return f'{x:,.2f}'


def analyze(rows, meta):
    cur = rows[-1]
    prev = rows[-21:-1]
    prior10 = rows[-11:-1]
    high20 = max(x['h'] for x in prev)
    low20 = min(x['l'] for x in prev)
    high10 = max(x['h'] for x in prior10)
    low10 = min(x['l'] for x in prior10)
    avgvol = sum((x['v'] for x in prev), Decimal('0')) / 20
    spread = cur['h'] - cur['l']
    body = abs(cur['c'] - cur['o']) / spread if spread else Decimal('0')
    ratio = cur['v'] / avgvol
    bullish = cur['c'] > high20 and cur['c'] > cur['o'] and ratio >= Decimal('1.5') and body >= Decimal('0.6') and (cur['h']-cur['c']) / spread <= Decimal('.25') if spread else False
    bearish = cur['c'] < low20 and cur['c'] < cur['o'] and ratio >= Decimal('1.5') and body >= Decimal('0.6') and (cur['c']-cur['l']) / spread <= Decimal('.25') if spread else False
    sweep_hi = cur['h'] > high10 and cur['c'] < high10
    sweep_lo = cur['l'] < low10 and cur['c'] > low10
    bias = 'BEARISH' if cur['c'] < rows[-2]['c'] else 'BULLISH' if cur['c'] > rows[-2]['c'] else 'NEUTRAL'
    date = datetime.fromtimestamp(cur['ts']/1000, timezone.utc).strftime('%d/%m/%Y')
    # No intraday volume-at-price data: do not invent POC/VAH/VAL.
    pa = 'LONG candidate (not risk-validated)' if bullish else 'SHORT candidate (not risk-validated)' if bearish else 'NO SIGNAL'
    smc = 'Sweep đỉnh 10D: chờ nến D1 tiếp theo đóng dưới Low sweep' if sweep_hi else 'Sweep đáy 10D: chờ nến D1 tiếp theo đóng trên High sweep' if sweep_lo else 'NO SIGNAL'
    report = f'''BTC D1 TRADING PLAN V1.0 | OKX | PAPER ONLY
Dữ liệu: {INST}, 1Dutc, nến bắt đầu {date} UTC, đóng 07:00 VN ngày tiếp theo.

1. NHẬN ĐỊNH THỊ TRƯỜNG
O {f(cur['o'])} | H {f(cur['h'])} | L {f(cur['l'])} | C {f(cur['c'])} USDT
Volume (BTC) {f(cur['v'])} | Volume / SMA20: {ratio:.2f}x
Bias 1 phiên: {bias} (không phải xác nhận xu hướng dài hạn)
So với đóng cửa trước: {f(cur['c'] - rows[-2]['c'])} USDT

2. VÙNG GIÁ QUAN TRỌNG (từ 20 nến D1 trước phiên tín hiệu)
Resistance 20D: {f(high20)} | Support 20D: {f(low20)}
Liquidity high 10D: {f(high10)} | Liquidity low 10D: {f(low10)}
POC/VAH/VAL: KHÔNG XÁC MINH (thiếu volume-at-price)

3. BA KẾ HOẠCH
A. PRICE ACTION + VOLUME
Trạng thái: {pa}
Trigger LONG: đóng > {f(high20)}, volume >=1.5x SMA20, thân >=60%, close gần đỉnh.
Trigger SHORT: đóng < {f(low20)}, volume >=1.5x SMA20, thân >=60%, close gần đáy.
Entry: mở D1 tiếp theo sau xác nhận. SL: ngoài nến breakout. TP1: 2R; TP2: 3R.
Không đặt lệnh khi chưa kiểm tra chi phí và RR thực tế.

B. SMART MONEY CONCEPTS
Trạng thái: {smc}
Chờ sweep đỉnh/đáy 10D, đóng trở lại trong biên và D1 kế tiếp phá Low/High nến sweep.
Entry: D1 sau xác nhận; SL: ngoài cực trị sweep; TP: >=2R nếu có vùng mục tiêu hợp lệ.
Order block/FVG: chưa xác minh; không suy diễn từ dữ liệu một nến.

C. AUCTION MARKET THEORY
Trạng thái: NO SIGNAL (không có volume-at-price).
Chỉ SHORT nếu vượt VAH rồi đóng dưới VAH; SL trên cực trị, TP POC/VAL.
Chỉ LONG nếu thủng VAL rồi đóng trên VAL; SL dưới cực trị, TP POC/VAH.

4. QUYẾT ĐỊNH
PA+Volume: {pa}
SMC: {smc}
AMT: NO SIGNAL
Tổng thể: WAIT / NO EXECUTABLE SIGNAL.

5. QUẢN TRỊ VỐN (giả định mô phỏng, chưa được phê duyệt)
Vốn 350 USDT | Risk 0.5% = 1.75 USDT/lệnh | RR ròng >= 2.
Contract value {meta['ctVal']} {meta.get('ctValCcy','')} | tick {meta['tickSz']} | lot {meta['lotSz']} | min {meta['minSz']}.
Chưa tính size: thiếu entry/SL hợp lệ, fee tier, slippage, funding, margin và vị thế đang mở.

6. KẾT LUẬN
Ưu tiên: theo tín hiệu D1 đã đóng, không đuổi giá.
Thay thế: đảo chiều bias nếu breakout hoặc sweep ngược được xác nhận.
Vô hiệu: khi cấu trúc D1 phá ngược mức trigger.
QUYẾT ĐỊNH: WAIT. Không có lệnh tự động. Kiểm tra lại lúc 07:00 VN ngày tiếp theo.
Nguồn: OKX public history-candles 1Dutc và public/instruments. Rule version 1.0.
'''
    return report


def send_telegram(text):
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    chat = os.environ.get('TELEGRAM_CHAT_ID')
    if not token or not chat:
        raise ValueError('Missing Telegram secrets')
    # Telegram sendMessage max text length: split at line boundaries.
    parts, current = [], ''
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > 3500:
            if current:
                parts.append(current)
            current = ''
        if len(line) > 3500:
            raise ValueError('Line too long')
        current += line
    if current:
        parts.append(current)
    for part in parts:
        r = S.post('https://api.telegram.org/bot' + token + '/sendMessage',
                   json={'chat_id': chat, 'text': part}, timeout=20)
        r.raise_for_status()
        if not r.json().get('ok'):
            raise ValueError('Telegram send failed')


def main():
    now = int(time.time()*1000)
    meta = instrument()
    rows = candles(now)
    text = analyze(rows, meta)
    with open('report.txt', 'w', encoding='utf-8') as out:
        out.write(text)
    if os.environ.get('DRY_RUN', 'true').lower() == 'false':
        send_telegram(text)
        print('Telegram report sent')
    else:
        print('DRY RUN: report.txt created; Telegram not sent')


if __name__ == '__main__':
    main()
