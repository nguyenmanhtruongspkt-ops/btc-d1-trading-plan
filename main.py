"""Read-only BTC D1 plan V2.0. No order endpoints or account access."""
import json
import os
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_DOWN
from pathlib import Path
import requests

BASE = os.getenv('OKX_BASE_URL', 'https://www.okx.com').rstrip('/')
INST = 'BTC-USDT-SWAP'
DAY = 86_400_000
VN = timezone(timedelta(hours=7))
SESSION = requests.Session()
SESSION.headers['User-Agent'] = 'btc-d1-report-v2/2.0'
D = lambda x: Decimal(str(x))


def api(path, params):
    for attempt in range(3):
        try:
            r = SESSION.get(BASE + path, params=params, timeout=20)
            r.raise_for_status()
            payload = r.json()
            if payload.get('code') != '0':
                raise ValueError('OKX returned error code ' + str(payload.get('code')))
            return payload['data']
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def load_candles(now_ms):
    raw = api('/api/v5/market/history-candles', {'instId': INST, 'bar': '1Dutc', 'limit': '100'})
    out = []
    for r in raw:
        if len(r) < 9 or str(r[8]) != '1':
            continue
        ts = int(r[0])
        if ts % DAY or ts + DAY > now_ms:
            continue
        o, h, l, c = map(D, r[1:5])
        v = D(r[6])
        if not (l <= o <= h and l <= c <= h and h > l and v > 0):
            raise ValueError('Invalid OHLCV candle')
        out.append(dict(ts=ts, o=o, h=h, l=l, c=c, v=v))
    out.sort(key=lambda x: x['ts'])
    if len(out) < 40 or any(b['ts'] - a['ts'] != DAY for a, b in zip(out, out[1:])):
        raise ValueError('Need at least 40 consecutive closed UTC D1 candles')
    if now_ms - (out[-1]['ts'] + DAY) > 36 * 3600_000:
        raise ValueError('Latest closed D1 candle is stale')
    return out


def instrument():
    r = api('/api/v5/public/instruments', {'instType': 'SWAP', 'instId': INST})
    if len(r) != 1:
        raise ValueError('Instrument not found')
    x = r[0]
    if x.get('state') != 'live' or x.get('ctType') != 'linear' or x.get('settleCcy') != 'USDT' or x.get('ctValCcy') != 'BTC':
        raise ValueError('Not live BTC-linear USDT settled contract')
    for k in ('ctVal', 'tickSz', 'lotSz', 'minSz'):
        if D(x[k]) <= 0:
            raise ValueError('Invalid contract metadata: ' + k)
    return x


def swings(rows, width=2):
    # Confirmed pivot only after width later candles. No look-ahead at signal time.
    highs, lows = [], []
    for i in range(width, len(rows) - width):
        segment = rows[i-width:i+width+1]
        if rows[i]['h'] == max(x['h'] for x in segment) and sum(x['h'] == rows[i]['h'] for x in segment) == 1:
            highs.append((i, rows[i]['h']))
        if rows[i]['l'] == min(x['l'] for x in segment) and sum(x['l'] == rows[i]['l'] for x in segment) == 1:
            lows.append((i, rows[i]['l']))
    return highs, lows


def strategy(rows):
    current, prior = rows[-1], rows[-21:-1]
    hi20, lo20 = max(x['h'] for x in prior), min(x['l'] for x in prior)
    hi10, lo10 = max(x['h'] for x in rows[-11:-1]), min(x['l'] for x in rows[-11:-1])
    volavg = sum((x['v'] for x in prior), D(0)) / D(20)
    vr = current['v'] / volavg
    span = current['h'] - current['l']
    body = abs(current['c'] - current['o']) / span
    bullish = (current['c'] > hi20 and current['c'] > current['o'] and vr >= D('1.5') and body >= D('.6') and (current['h']-current['c'])/span <= D('.25'))
    bearish = (current['c'] < lo20 and current['c'] < current['o'] and vr >= D('1.5') and body >= D('.6') and (current['c']-current['l'])/span <= D('.25'))
    ph, pl = swings(rows)
    # Last confirmed pivots are those whose right-side candles are already closed.
    last_h = ph[-1][1] if ph else None
    last_l = pl[-1][1] if pl else None
    trend = 'CHƯA RÕ'
    if len(ph) >= 2 and len(pl) >= 2:
        trend = ('HH/HL' if ph[-1][1] > ph[-2][1] and pl[-1][1] > pl[-2][1]
                 else 'LH/LL' if ph[-1][1] < ph[-2][1] and pl[-1][1] < pl[-2][1]
                 else 'MIXED')
    bos = 'BULLISH BOS' if last_h is not None and current['c'] > last_h else 'BEARISH BOS' if last_l is not None and current['c'] < last_l else 'KHÔNG CÓ BOS'
    sweep_high = current['h'] > hi10 and current['c'] < hi10
    sweep_low = current['l'] < lo10 and current['c'] > lo10
    # Confirmation of prior day's sweep only if that day swept earlier 10-day extreme.
    prev = rows[-2]
    old10 = rows[-12:-2]
    confirm_short = prev['h'] > max(x['h'] for x in old10) and prev['c'] < max(x['h'] for x in old10) and current['c'] < prev['l']
    confirm_long = prev['l'] < min(x['l'] for x in old10) and prev['c'] > min(x['l'] for x in old10) and current['c'] > prev['h']
    return locals()


def hypothetical_size(meta, side, entry, stop, tp, capital=D('350'), risk_pct=D('.005'), fee=D('.0005'), slip=D('.0005'), funding=D('.0003')):
    """Conservative simulation; costs per contract, not live account sizing."""
    entry, stop, tp = map(D, (entry, stop, tp))
    if side not in ('LONG', 'SHORT') or (side == 'LONG' and not stop < entry < tp) or (side == 'SHORT' and not tp < entry < stop):
        return None
    units, lot, minimum = D(meta['ctVal']), D(meta['lotSz']), D(meta['minSz'])
    gross_loss = abs(entry-stop)*units
    gross_profit = abs(tp-entry)*units
    fees = (entry+stop)*units*fee
    slippage = (entry+stop)*units*slip
    adverse_funding = entry*units*funding
    loss = gross_loss + fees + slippage + adverse_funding
    reward = gross_profit - (entry+tp)*units*fee - (entry+tp)*units*slip - adverse_funding
    count = ((capital*risk_pct/loss)/lot).to_integral_value(rounding=ROUND_DOWN)*lot
    rr = reward/loss if loss else D(0)
    return {'contracts': count, 'loss': loss*count, 'rr': rr, 'valid': count >= minimum and rr >= D(2), 'cost_assumptions': 'fee 0.05%/side, slippage 0.05%/side, funding 0.03% adverse'}


def fmt(x):
    return f'{x:,.2f}' if x is not None else 'N/A'


def report(rows, meta):
    a = strategy(rows)
    c = rows[-1]
    date = datetime.fromtimestamp(c['ts']/1000, timezone.utc).strftime('%d/%m/%Y')
    pa = 'LONG CANDIDATE' if a['bullish'] else 'SHORT CANDIDATE' if a['bearish'] else 'NO SIGNAL'
    smc = 'LONG CONFIRMATION CANDIDATE' if a['confirm_long'] else 'SHORT CONFIRMATION CANDIDATE' if a['confirm_short'] else 'WATCH SWEEP HIGH' if a['sweep_high'] else 'WATCH SWEEP LOW' if a['sweep_low'] else 'NO SIGNAL'
    # V2 intentionally does not infer volume profile from OHLCV: it requires true trade-by-price history.
    lines = [
        'BTC D1 TRADING PLAN V2.0 | PAPER ONLY',
        f'OKX {INST} | UTC 1Dutc bắt đầu {date}, đóng 07:00 VN ngày kế tiếp',
        '', '1. NHẬN ĐỊNH THỊ TRƯỜNG',
        f'O {fmt(c["o"])} | H {fmt(c["h"])} | L {fmt(c["l"])} | C {fmt(c["c"])} USDT',
        f'Volume BTC {fmt(c["v"])} | Volume/SMA20 {a["vr"]:.2f}x',
        f'Market structure: {a["trend"]} | {a["bos"]}',
        f'Đóng cửa so với phiên trước: {fmt(c["c"]-rows[-2]["c"])} USDT',
        '', '2. CÁC VÙNG GIÁ QUAN TRỌNG',
        f'20D resistance {fmt(a["hi20"])} | support {fmt(a["lo20"])}',
        f'Confirmed swing high {fmt(a["last_h"])} | swing low {fmt(a["last_l"])}',
        f'10D buy-side liquidity {fmt(a["hi10"])} | sell-side liquidity {fmt(a["lo10"])}',
        'POC/VAH/VAL: NOT AVAILABLE (cần dữ liệu volume-at-price thực tế)',
        '', '3. BA KẾ HOẠCH',
        'A. PRICE ACTION + VOLUME', f'Trạng thái: {pa}',
        f'LONG: D1 đóng trên {fmt(a["hi20"])}; SHORT: D1 đóng dưới {fmt(a["lo20"])}.',
        'Xác nhận: volume >=1.5x SMA20, thân >=60% range, close ở 25% cực trị thuận hướng.',
        'Entry: open D1 kế tiếp nếu còn phù hợp; SL ngoài nến breakout; TP1 2R, TP2 3R.',
        'Invalidation: đóng D1 quay vào vùng breakout; không đuổi giá.',
        '', 'B. SMART MONEY CONCEPTS', f'Trạng thái: {smc}',
        f'Sweep vùng 10D: High {fmt(a["hi10"])} / Low {fmt(a["lo10"])}.',
        'Xác nhận đảo chiều: D1 kế tiếp đóng vượt cực trị đối diện của nến sweep.',
        f'BOS: {a["bos"]}; cấu trúc: {a["trend"]}.',
        'Entry: open sau xác nhận; SL ngoài sweep; TP >=2R khi có cấu trúc mục tiêu.',
        'FVG/Order Block: chưa xác minh trong V2; không tự gán vùng.',
        '', 'C. AUCTION MARKET THEORY',
        'Trạng thái: NO SIGNAL / DATA INCOMPLETE',
        'Yêu cầu volume-at-price 20 phiên để tính POC/VAH/VAL (70% volume).',
        'SHORT: D1 vượt VAH rồi đóng lại trong value; TP POC/VAL; SL ngoài auction extreme.',
        'LONG: D1 thủng VAL rồi đóng lại trong value; TP POC/VAH; SL ngoài auction extreme.',
        '', '4. QUYẾT ĐỊNH',
        f'PA + Volume: {pa}', f'SMC: {smc}', 'AMT: NO SIGNAL (DATA INCOMPLETE)',
        'Kết luận: WATCH / NO EXECUTABLE SIGNAL (chưa đủ kiểm tra RR, phí và tài khoản).',
        '', '5. QUẢN TRỊ VỐN (GIẢ ĐỊNH PAPER)',
        'Vốn 350 USDT; risk 0.5% = 1.75 USDT; min RR ròng 2.',
        f'ctVal {meta["ctVal"]} BTC | tick {meta["tickSz"]} | lot {meta["lotSz"]} | min {meta["minSz"]}',
        'Mô-đun tính size có sẵn nhưng chưa chạy vì chưa có Entry/SL/TP đã chuẩn hóa.',
        'Giả định phí, trượt giá, funding phải xác nhận trước khi kích hoạt; chưa biết margin/vị thế đang mở.',
        '', '6. KẾT LUẬN',
        f'Ưu tiên theo dõi: {pa} / {smc}.',
        'Kịch bản thay thế: đợi BOS ngược hoặc sweep được xác nhận ở D1 tiếp theo.',
        'Vô hiệu: đóng D1 phá ngược vùng xác nhận.',
        'QUYẾT ĐỊNH: WAIT. Không đặt lệnh. SL/TP không được tạo.',
        'Nguồn: OKX public 1Dutc history-candles + public/instruments. Rule V2.0.',
    ]
    return '\n'.join(lines) + '\n'


def send(text):
    token, chat = os.getenv('TELEGRAM_BOT_TOKEN'), os.getenv('TELEGRAM_CHAT_ID')
    if not token or not chat:
        raise ValueError('Missing Telegram secrets')
    # Chunk on lines; no Telegram formatting mode to avoid escaping problems.
    chunks, current = [], ''
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > 3500:
            if current: chunks.append(current)
            current = ''
        if len(line) > 3500: raise ValueError('Oversized line')
        current += line
    if current: chunks.append(current)
    for part in chunks:
        r = SESSION.post(f'https://api.telegram.org/bot{token}/sendMessage', json={'chat_id': chat, 'text': part}, timeout=20)
        r.raise_for_status()
        if not r.json().get('ok'): raise ValueError('Telegram rejected message')


def main():
    rows = load_candles(int(time.time()*1000))
    meta = instrument()
    text = report(rows, meta)
    Path('report.txt').write_text(text, encoding='utf-8')
    Path('report.json').write_text(json.dumps({'version':'2.0','instrument':INST,'candle_ts':rows[-1]['ts'],'status':'WATCH','data_source':'OKX public 1Dutc'}, indent=2), encoding='utf-8')
    if os.getenv('DRY_RUN', 'true').lower() == 'false':
        send(text)
        print('Telegram delivered')
    else:
        print('DRY RUN: artifacts only')

if __name__ == '__main__':
    main()
