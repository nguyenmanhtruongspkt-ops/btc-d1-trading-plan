"""BTC D1 V2.1: read-only research workflow. No live orders."""
import csv, json, os, time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_DOWN
from pathlib import Path
import requests

D = lambda x: Decimal(str(x))
DAY = 86400000
INST = 'BTC-USDT-SWAP'
BASE = os.getenv('OKX_BASE_URL', 'https://www.okx.com').rstrip('/')
S = requests.Session()
S.headers['User-Agent'] = 'btc-d1-plan-v2.1'


def api(path, params):
    for n in range(3):
        try:
            r = S.get(BASE + path, params=params, timeout=20)
            r.raise_for_status()
            j = r.json()
            if j.get('code') != '0': raise ValueError('OKX error ' + str(j.get('code')))
            return j['data']
        except (requests.RequestException, ValueError):
            if n == 2: raise
            time.sleep(2 ** n)


def fetch(now_ms):
    raw = api('/api/v5/market/history-candles', {'instId':INST,'bar':'1Dutc','limit':'100'})
    candles = []
    for x in raw:
        if len(x) < 9 or x[8] != '1': continue
        ts = int(x[0])
        if ts % DAY or ts + DAY > now_ms: continue
        o,h,l,c = map(D,x[1:5]); v=D(x[6])
        if not (l <= o <= h and l <= c <= h and h>l and v>0): raise ValueError('Invalid OHLCV')
        candles.append(dict(ts=ts,o=o,h=h,l=l,c=c,v=v))
    candles.sort(key=lambda x:x['ts'])
    if len(candles)<40 or any(b['ts']-a['ts']!=DAY for a,b in zip(candles,candles[1:])):
        raise ValueError('Missing/gapped 40 D1 candles')
    # Require latest completed UTC day, not just a stale candle.
    expected = (now_ms//DAY-1)*DAY
    if candles[-1]['ts'] != expected: raise ValueError('Latest closed 1Dutc candle not available')
    return candles


def metadata():
    data=api('/api/v5/public/instruments', {'instType':'SWAP','instId':INST})
    if len(data)!=1: raise ValueError('Missing instrument')
    m=data[0]
    if (m.get('state'),m.get('ctType'),m.get('settleCcy'),m.get('ctValCcy')) != ('live','linear','USDT','BTC'):
        raise ValueError('Instrument not live linear BTC USDT')
    for k in ('ctVal','tickSz','lotSz','minSz'):
        if D(m[k])<=0: raise ValueError('Invalid '+k)
    return m


def pivots(rows, w=2):
    hi=[]; lo=[]
    for i in range(w,len(rows)-w):
        sub=rows[i-w:i+w+1]
        if sum(r['h']==rows[i]['h'] for r in sub)==1 and rows[i]['h']==max(r['h'] for r in sub): hi.append((i,rows[i]['h']))
        if sum(r['l']==rows[i]['l'] for r in sub)==1 and rows[i]['l']==min(r['l'] for r in sub): lo.append((i,rows[i]['l']))
    return hi,lo


def profile_csv(path, start, end, tick):
    """Optional COMPLETE trade-by-price CSV, no synthetic profile. CSV ts_ms,price,size_btc.
    Strict per-day completeness must be certified externally by a manifest.
    """
    manifest=Path(str(path)+'.manifest.json')
    if not Path(path).exists() or not manifest.exists(): return None, 'Thiếu CSV giao dịch hoặc manifest xác nhận đầy đủ'
    meta=json.loads(manifest.read_text(encoding='utf-8'))
    if not (meta.get('instrument')==INST and meta.get('complete') is True and int(meta.get('start_ms',-1))<=start and int(meta.get('end_ms',0))>=end and meta.get('size_unit')=='BTC'):
        return None,'Manifest chưa xác nhận đủ 20 phiên và đơn vị BTC'
    bins=defaultdict(lambda:D(0)); days=set(); n=0
    with open(path,newline='',encoding='utf-8') as f:
        for row in csv.DictReader(f):
            ts=int(row['ts_ms'])
            if start<=ts<end:
                price=D(row['price']); size=D(row['size_btc'])
                if price<=0 or size<=0: raise ValueError('Invalid trade')
                bucket=(price/tick).to_integral_value(rounding=ROUND_DOWN)*tick
                bins[bucket]+=size; days.add(ts//DAY); n+=1
    if days != set(range(start//DAY,end//DAY)) or n<20 or not bins: return None,'Thiếu phiên giao dịch trong CSV'
    # Expand from POC by larger adjacent volume to encompass 70% of traded volume.
    prices=sorted(bins); idx=max(range(len(prices)),key=lambda i:(bins[prices[i]],-i))
    left=right=idx; total=sum(bins.values(),D(0)); covered=bins[prices[idx]]
    while covered<total*D('.7') and (left>0 or right<len(prices)-1):
        lv=bins[prices[left-1]] if left>0 else D(-1)
        rv=bins[prices[right+1]] if right<len(prices)-1 else D(-1)
        if rv>lv: right+=1; covered+=bins[prices[right]]
        else: left-=1; covered+=bins[prices[left]]
    return dict(poc=prices[idx],vah=prices[right],val=prices[left],trades=n,coverage=covered/total),None


def analyze(rows, prof=None):
    cur=rows[-1]; old=rows[-21:-1]; span=cur['h']-cur['l']
    avg=sum((r['v'] for r in old),D(0))/20; vr=cur['v']/avg
    hi20=max(r['h'] for r in old); lo20=min(r['l'] for r in old)
    highs,lows=pivots(rows)
    sh=highs[-1][1] if highs else None; sl=lows[-1][1] if lows else None
    structure='MIXED/UNKNOWN'
    if len(highs)>=2 and len(lows)>=2:
        if highs[-1][1]>highs[-2][1] and lows[-1][1]>lows[-2][1]: structure='HH/HL'
        if highs[-1][1]<highs[-2][1] and lows[-1][1]<lows[-2][1]: structure='LH/LL'
    bos='BULLISH' if sh is not None and cur['c']>sh else 'BEARISH' if sl is not None and cur['c']<sl else 'NONE'
    breakout_up=cur['c']>hi20 and cur['c']>cur['o'] and vr>=D('1.5') and abs(cur['c']-cur['o'])/span>=D('.6') and (cur['h']-cur['c'])/span<=D('.25')
    breakout_dn=cur['c']<lo20 and cur['c']<cur['o'] and vr>=D('1.5') and abs(cur['c']-cur['o'])/span>=D('.6') and (cur['c']-cur['l'])/span<=D('.25')
    # Pullback/rejection: candidate only, requires additional volume-price interpretation.
    pa='LONG breakout watch' if breakout_up else 'SHORT breakdown watch' if breakout_dn else 'NO SIGNAL'
    prior10=rows[-11:-1]; h10=max(r['h'] for r in prior10); l10=min(r['l'] for r in prior10)
    sweep_hi=cur['h']>h10 and cur['c']<h10
    sweep_lo=cur['l']<l10 and cur['c']>l10
    prev=rows[-2]; prev10=rows[-12:-2]
    smc_long=prev['l']<min(r['l'] for r in prev10) and prev['c']>min(r['l'] for r in prev10) and cur['c']>prev['h']
    smc_short=prev['h']>max(r['h'] for r in prev10) and prev['c']<max(r['h'] for r in prev10) and cur['c']<prev['l']
    smc='LONG sweep confirmed watch' if smc_long else 'SHORT sweep confirmed watch' if smc_short else 'WATCH sweep high' if sweep_hi else 'WATCH sweep low' if sweep_lo else 'NO SIGNAL'
    fvg='NONE'
    if cur['l']>rows[-3]['h']: fvg=f'Bullish FVG {rows[-3]["h"]}–{cur["l"]} (unmitigated not verified)'
    elif cur['h']<rows[-3]['l']: fvg=f'Bearish FVG {cur["h"]}–{rows[-3]["l"]} (unmitigated not verified)'
    amt='DATA INCOMPLETE'
    if prof:
        if cur['h']>prof['vah'] and prof['val']<=cur['c']<prof['vah']: amt='SHORT failed auction WATCH'
        elif cur['l']<prof['val'] and prof['val']<cur['c']<=prof['vah']: amt='LONG failed auction WATCH'
        else: amt='NO SIGNAL'
    return locals()


def risk(meta, side, entry, stop, target, budget=D('1.75'), fee=D('.0005'), slip=D('.0005'), funding=D('.0003'), cap=None):
    entry,stop,target=map(D,(entry,stop,target))
    if side=='LONG' and not stop<entry<target or side=='SHORT' and not target<entry<stop or side not in ('LONG','SHORT'): return None
    tick=D(meta['tickSz']); lot=D(meta['lotSz']); unit=D(meta['ctVal']); minimum=D(meta['minSz'])
    if any(p%tick for p in (entry,stop,target)): return None
    loss=abs(entry-stop)*unit+(entry+stop)*unit*(fee+slip)+entry*unit*funding
    gain=abs(target-entry)*unit-(entry+target)*unit*(fee+slip)-entry*unit*funding
    qty=((budget/loss)/lot).to_integral_value(rounding=ROUND_DOWN)*lot
    if cap is not None: qty=min(qty,(D(cap)/lot).to_integral_value(rounding=ROUND_DOWN)*lot)
    return dict(qty=qty,net_rr=gain/loss,estimated_loss=loss*qty,pass_check=qty>=minimum and gain/loss>=2)


def fmt(v): return f'{v:,.2f}' if v is not None else 'N/A'


def build(rows,meta,prof=None,profile_note=''):
    a=analyze(rows,prof); c=rows[-1]
    date=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
    p=(f'POC {fmt(prof["poc"])} | VAH {fmt(prof["vah"])} | VAL {fmt(prof["val"])}; '
       f'volume coverage {prof["coverage"]:.1%}' if prof else 'POC/VAH/VAL chưa xác minh: '+profile_note)
    return f'''BTC D1 TRADING PLAN V2.1 | PAPER ONLY
OKX {INST} | Nến {date} UTC đóng 07:00 VN ngày kế tiếp

1. NHẬN ĐỊNH THỊ TRƯỜNG
O {fmt(c['o'])} H {fmt(c['h'])} L {fmt(c['l'])} C {fmt(c['c'])} USDT
Volume BTC {fmt(c['v'])} | Volume/SMA20 {a['vr']:.2f}x
Market structure: {a['structure']} | BOS: {a['bos']}

2. CÁC VÙNG GIÁ QUAN TRỌNG
20D high {fmt(a['hi20'])} | 20D low {fmt(a['lo20'])}
Confirmed swing high {fmt(a['sh'])} | swing low {fmt(a['sl'])}
10D liquidity high {fmt(a['h10'])} | low {fmt(a['l10'])}
{p}

3. BA KẾ HOẠCH
A. PRICE ACTION + VOLUME: {a['pa']}
Breakout LONG nếu close > {fmt(a['hi20'])}; breakdown SHORT nếu close < {fmt(a['lo20'])}.
Cần volume >=1.5x SMA20, thân >=60% range, close gần cực trị 25%.
Pullback/rejection: quan sát cấu trúc swing; chưa có quy tắc vào lệnh đủ kiểm chứng.
Entry: mở D1 tiếp theo khi còn phù hợp; SL ngoài nến tín hiệu; TP mục tiêu 2R/3R.

B. SMART MONEY CONCEPTS: {a['smc']}
Liquidity sweep 10D, đóng trở lại vùng; nến D1 tiếp theo đóng qua cực trị đối diện.
BOS {a['bos']}; FVG 3 nến: {a['fvg']}.
Displacement và Order Block: chưa xác nhận đầy đủ; không tự tạo tín hiệu PASS.
Entry sau xác nhận; SL ngoài sweep; TP >=2R nếu vùng mục tiêu cho phép.

C. AUCTION MARKET THEORY: {a['amt']}
{p}
Failed auction: D1 vượt VAH/VAL nhưng đóng lại bên trong value.
Entry D1 kế tiếp; SL ngoài auction extreme; TP POC/đối diện value nếu RR hợp lệ.
Nếu không có CSV giao dịch đủ 20 phiên, AMT = DATA INCOMPLETE.

4. QUYẾT ĐỊNH
PA+Volume: {a['pa']}
SMC: {a['smc']}
AMT: {a['amt']}
FINAL: WATCH / NO EXECUTABLE SIGNAL. Chưa có tín hiệu PASS qua Risk Engine.

5. QUẢN TRỊ VỐN (GIẢ ĐỊNH PAPER)
350 USDT | risk 0.5% = 1.75 USDT | min RR net 2.0
Contract {meta['ctVal']} BTC | tick {meta['tickSz']} | lot {meta['lotSz']} | min {meta['minSz']}
Risk Engine kiểm tra phí, slippage, funding mô phỏng, làm tròn xuống.
Chưa công bố size: thiếu entry/SL/TP, exposure, margin và liquidation buffer.

6. KẾT LUẬN
Ưu tiên: quan sát các candidate trên D1, không đuổi giá.
Thay thế: đảo chiều nếu BOS/sweep ngược được xác nhận.
Vô hiệu: đóng D1 phá ngược vùng kích hoạt.
QUYẾT ĐỊNH: WAIT. Không đặt lệnh, không có lệnh SL/TP thực.
Nguồn: OKX public 1Dutc và public/instruments; CSV volume profile chỉ khi có manifest hoàn chỉnh. Rule V2.1.
'''


def telegram(text):
    token=os.getenv('TELEGRAM_BOT_TOKEN'); chat=os.getenv('TELEGRAM_CHAT_ID')
    if not token or not chat: raise ValueError('Missing Telegram secrets')
    chunks=[]; chunk=''
    for line in text.splitlines(keepends=True):
        if len(chunk)+len(line)>3500:
            if chunk: chunks.append(chunk)
            chunk=''
        if len(line)>3500: raise ValueError('Long Telegram line')
        chunk+=line
    if chunk: chunks.append(chunk)
    for part in chunks:
        r=S.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':part},timeout=20)
        r.raise_for_status()
        if not r.json().get('ok'): raise ValueError('Telegram rejected report')


def main():
    rows=fetch(int(time.time()*1000)); meta=metadata()
    # Only 20 PREVIOUS complete days, never use the signal day to build profile.
    end=rows[-1]['ts']; start=end-20*DAY
    prof,note=profile_csv('data/trades.csv',start,end,D('10'))
    text=build(rows,meta,prof,note)
    Path('report.txt').write_text(text,encoding='utf-8')
    Path('report.json').write_text(json.dumps({'version':'2.1','instrument':INST,'candle_ts':rows[-1]['ts'],'pa':analyze(rows,prof)['pa'],'smc':analyze(rows,prof)['smc'],'amt':analyze(rows,prof)['amt'],'status':'WATCH','profile_complete':prof is not None},ensure_ascii=False,indent=2),encoding='utf-8')
    if os.getenv('DRY_RUN','true').lower()=='false': telegram(text)
    print('Report created. Telegram sent only if dry_run=false.')

if __name__=='__main__': main()
