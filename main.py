"""BTC D1 V2.3: D1-only decisions, trade-level volume profile, Telegram report."""
import json, os, time
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timezone
import requests
from true_profile import build_profile, ProfileError, DAY

INST='BTC-USDT-SWAP'
D=Decimal
S=requests.Session()
BASE='https://www.okx.com'

def get(path, params):
    for attempt in range(3):
        try:
            r=S.get(BASE+path,params=params,timeout=25);r.raise_for_status()
            j=r.json()
            if j.get('code')!='0':raise ValueError('OKX API code '+str(j.get('code')))
            return j['data']
        except (requests.RequestException, ValueError):
            if attempt==2:raise
            time.sleep(attempt+1)

def candles(now):
    rows=[]
    for x in get('/api/v5/market/history-candles',{'instId':INST,'bar':'1Dutc','limit':'100'}):
        if len(x)<9 or str(x[8])!='1':continue
        ts=int(x[0]); o,h,l,c=map(D,x[1:5]);v=D(x[6])
        if ts+DAY>now:continue
        if not (ts%DAY==0 and l<=o<=h and l<=c<=h and v>0):raise ValueError('Invalid D1')
        rows.append(dict(ts=ts,o=o,h=h,l=l,c=c,v=v))
    rows.sort(key=lambda x:x['ts'])
    if len(rows)<41 or any(b['ts']-a['ts']!=DAY for a,b in zip(rows,rows[1:])):
        raise ValueError('Incomplete D1 history')
    if rows[-1]['ts'] != (now//DAY-1)*DAY:
        raise ValueError('Latest closed D1 not yet available; retry after 07:05 VN')
    return rows

def instrument():
    x=get('/api/v5/public/instruments',{'instType':'SWAP','instId':INST})
    if len(x)!=1:raise ValueError('Missing instrument')
    m=x[0]
    if (m.get('state'),m.get('ctType'),m.get('settleCcy'),m.get('ctValCcy'))!=('live','linear','USDT','BTC'):
        raise ValueError('Wrong contract type')
    for k in ('ctVal','tickSz','lotSz','minSz'):
        if D(m[k])<=0:raise ValueError('Invalid contract '+k)
    return m

def report(rows, profile, reason):
    c=rows[-1]; old=rows[-21:-1]; h=max(x['h'] for x in old);l=min(x['l'] for x in old)
    vr=c['v']/(sum((x['v'] for x in old),D(0))/20)
    span=c['h']-c['l'];body=abs(c['c']-c['o'])/span if span else D(0)
    pa='LONG WATCH' if c['c']>h and c['c']>c['o'] and vr>=D('1.5') and body>=D('.6') else 'SHORT WATCH' if c['c']<l and c['c']<c['o'] and vr>=D('1.5') and body>=D('.6') else 'NO SIGNAL'
    hi10=max(x['h'] for x in rows[-11:-1]);lo10=min(x['l'] for x in rows[-11:-1])
    smc='SWEEP HIGH WATCH' if c['h']>hi10 and c['c']<hi10 else 'SWEEP LOW WATCH' if c['l']<lo10 and c['c']>lo10 else 'NO SIGNAL'
    amt='DATA INCOMPLETE'; details=reason
    if profile:
        poc,vah,val=map(D,(profile['poc'],profile['vah'],profile['val']))
        amt='SHORT FAILED AUCTION WATCH' if c['h']>vah and val<=c['c']<vah else 'LONG FAILED AUCTION WATCH' if c['l']<val and val<c['c']<=vah else 'NO SIGNAL'
        details=f'POC {poc}, VAH {vah}, VAL {val}; volume coverage {profile["coverage"]}; trades {profile["trades"]}; source {profile["source_url"]}'
    date=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
    text=f'''BTC D1 TRADING PLAN V2.3 | PAPER ONLY
BTC-USDT-SWAP | Nến {date} UTC đóng 07:00 Việt Nam ngày kế tiếp

1. NHẬN ĐỊNH THỊ TRƯỜNG
O {c['o']} H {c['h']} L {c['l']} C {c['c']} USDT
Volume {c['v']} BTC | Volume/SMA20 {vr:.2f}x

2. VÙNG GIÁ QUAN TRỌNG
20D high {h} | 20D low {l}
10D liquidity high {hi10} | low {lo10}
True volume-at-price: {details}

3. BA KẾ HOẠCH
A. PRICE ACTION + VOLUME: {pa}
Breakout 20D với volume >=1.5x và thân nến >=60%; chờ Entry/SL/TP xác nhận.
B. SMART MONEY CONCEPTS: {smc}
Theo dõi sweep 10D; MSS/OB/FVG chưa xác nhận hoàn chỉnh.
C. AUCTION MARKET THEORY: {amt}
Failed auction chỉ đánh giá khi dữ liệu giao dịch thực đã qua kiểm tra; chờ D1 xác nhận và RR hợp lệ.

4. QUYẾT ĐỊNH
PA {pa} | SMC {smc} | AMT {amt}
FINAL: WAIT / NO EXECUTABLE SIGNAL.

5. QUẢN TRỊ VỐN (PAPER)
Vốn giả định 350 USDT | risk 0.5%=1.75 USDT | min RR net 2.
Chưa tính size vì thiếu Entry/SL/TP, phí, exposure, margin và liquidation buffer.

6. KẾT LUẬN
Ưu tiên: chỉ xem các candidate trên D1; không đuổi giá.
Thay thế: chờ breakout/sweep ngược hướng.
Vô hiệu: đóng D1 ngược vùng kích hoạt.
QUYẾT ĐỊNH: WAIT. Không đặt lệnh tự động.
Nguồn: OKX D1 và giao dịch theo giá từ archive có kiểm tra. Rule V2.3.
'''
    return text, {'pa':pa,'smc':smc,'amt':amt}

def send(text):
    token=os.environ['TELEGRAM_BOT_TOKEN'];chat=os.environ['TELEGRAM_CHAT_ID']
    chunks=[];cur=''
    for line in text.splitlines(keepends=True):
        if len(cur)+len(line)>3500:
            if cur:chunks.append(cur)
            cur=''
        if len(line)>3500:raise ValueError('Telegram line too long')
        cur+=line
    if cur:chunks.append(cur)
    for part in chunks:
        r=S.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':part},timeout=25)
        r.raise_for_status()
        if not r.json().get('ok'):raise ValueError('Telegram send failed')

def main():
    now=int(time.time()*1000)
    rows=candles(now);meta=instrument()
    end=rows[-1]['ts'];start=end-20*DAY
    profile=None;reason='DATA INCOMPLETE: trade archive not available'
    try:
        profile=build_profile('data/trades.csv','data/trades.manifest.json',start,end,meta['ctVal'],meta['tickSz'],rows,D('10'))
        reason='VERIFIED_AGAINST_D1'
    except ProfileError as exc:
        reason=str(exc)
    text,signals=report(rows,profile,reason)
    Path('report.txt').write_text(text,encoding='utf-8')
    Path('data_quality.json').write_text(json.dumps({'version':'2.3','instrument':INST,'candle_ts':rows[-1]['ts'],'profile':profile or {'status':'DATA INCOMPLETE','reason':reason},'signals':signals},ensure_ascii=False,indent=2),encoding='utf-8')
    if os.getenv('DRY_RUN','true').lower()=='false':send(text)

if __name__=='__main__':main()
