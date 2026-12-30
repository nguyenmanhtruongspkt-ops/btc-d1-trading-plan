"""GitHub manual report runner; no order endpoint and no account access."""
import os,time,json
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timezone
import requests
from engine import analyze
D=Decimal;DAY=86400000;INST='BTC-USDT-SWAP';BASE='https://www.okx.com';S=requests.Session()
def api(path,params):
    for attempt in range(3):
        try:
            r=S.get(BASE+path,params=params,timeout=20);r.raise_for_status();j=r.json()
            if j.get('code')!='0':raise ValueError('OKX code '+str(j.get('code')))
            return j['data']
        except (requests.RequestException,ValueError):
            if attempt==2:raise
            time.sleep(attempt+1)
def fetch(now):
    rows=[]
    for x in api('/api/v5/market/history-candles',{'instId':INST,'bar':'1Dutc','limit':'100'}):
        if len(x)<9 or str(x[8])!='1':continue
        ts=int(x[0]);o,h,l,c=map(D,x[1:5]);v=D(x[6])
        if ts+DAY>now:continue
        if not (ts%DAY==0 and l<=o<=h and l<=c<=h and h>l and v>0):raise ValueError('Invalid D1 OHLCV')
        rows.append(dict(ts=ts,o=o,h=h,l=l,c=c,v=v))
    rows.sort(key=lambda x:x['ts'])
    if len(rows)<41 or any(b['ts']-a['ts']!=DAY for a,b in zip(rows,rows[1:])):raise ValueError('Gapped D1 data')
    if rows[-1]['ts']!=(now//DAY-1)*DAY:raise ValueError('Latest UTC D1 not confirmed')
    m=api('/api/v5/public/instruments',{'instType':'SWAP','instId':INST})
    if len(m)!=1 or (m[0].get('state'),m[0].get('ctType'),m[0].get('settleCcy'),m[0].get('ctValCcy'))!=('live','linear','USDT','BTC'):raise ValueError('Invalid instrument')
    return rows,m[0]
def format_report(a,meta):
    c=a['candle'];stamp=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
    def setups(name):
        items=a['setups'][name]
        if not items:return 'NO SIGNAL theo quy tắc hiện tại.'
        return '\n'.join(f'{s[2]} {s[0]} {s[1]} | {s[3]} | Invalidation: {s[4]}' for s in items)
    return f'''BTC D1 TRADING PLAN V3.0 ALPHA | PAPER ONLY
OKX BTC-USDT-SWAP | Nến {stamp} UTC, đóng 07:00 VN ngày kế tiếp

1. NHẬN ĐỊNH THỊ TRƯỜNG
O {c['o']} H {c['h']} L {c['l']} C {c['c']} USDT
Volume BTC {c['v']} | Relative Volume {a['relative_volume']:.2f}x
Regime: {a['regime']} | Structure: {a['trend']} | BOS: {a['bos']}

2. VÙNG GIÁ QUAN TRỌNG
20D Resistance {a['high20']} | Support {a['low20']}
10D Liquidity High {a['high10']} | Low {a['low10']}
AMT profile: {a['profile_status']}. Không sử dụng proxy 15m làm true profile.

3. BA KẾ HOẠCH
A. PRICE ACTION + VOLUME
{setups('PA + Volume')}
B. SMART MONEY CONCEPTS
{setups('SMC')}
C. AUCTION MARKET THEORY
{setups('AMT') if a['profile_status'].startswith('AVAILABLE') else 'DATA INCOMPLETE: thiếu archive giao dịch đầy đủ 20 phiên.'}

4. QUYẾT ĐỊNH VÀ KỊCH BẢN
'''+ '\n'.join('• '+x for x in a['scenario'])+f'''
FINAL: {a['decision']}

5. QUẢN TRỊ VỐN (PAPER)
Vốn mô phỏng 350 USDT; risk 0.5%=1.75 USDT; min RR net 2.
ctVal {meta['ctVal']} BTC; tick {meta['tickSz']}; lot {meta['lotSz']}; min {meta['minSz']}.
Chưa PASS: Entry/SL/TP, fee tier, funding tương lai, exposure, margin và liquidation buffer chưa xác minh.

6. KẾT LUẬN
Ưu tiên: theo dõi kịch bản có xác nhận D1, không đuổi giá.
Thay thế: chuyển hướng nếu D1 phá vùng đối diện với volume hợp lệ.
Vô hiệu: đóng D1 ngược trigger hoặc dữ liệu không đủ.
QUYẾT ĐỊNH: WAIT. Không đặt lệnh.
Nguồn: OKX public history-candles 1Dutc và public/instruments. Rule V3.0 Alpha.
'''
def send(text):
    token=os.environ['TELEGRAM_BOT_TOKEN'];chat=os.environ['TELEGRAM_CHAT_ID'];parts=[];cur=''
    for line in text.splitlines(keepends=True):
        if len(line)>3500:raise ValueError('Line too long')
        if len(cur)+len(line)>3500:parts.append(cur);cur=''
        cur+=line
    if cur:parts.append(cur)
    for part in parts:
        r=S.post('https://api.telegram.org/bot'+token+'/sendMessage',json={'chat_id':chat,'text':part},timeout=20)
        r.raise_for_status()
        if not r.json().get('ok'):raise ValueError('Telegram error')
def main():
    rows,meta=fetch(int(time.time()*1000));a=analyze(rows)
    text=format_report(a,meta)
    Path('report.txt').write_text(text,encoding='utf-8')
    result={'version':'3.0-alpha','instrument':INST,'candle_ts':rows[-1]['ts'],'regime':a['regime'],'trend':a['trend'],'profile_status':a['profile_status'],'decision':a['decision'],'setups':{k:[{'side':s[0],'setup':s[1],'status':s[2],'evidence':s[3],'invalidation':str(s[4])} for s in v] for k,v in a['setups'].items()},'scenario':a['scenario']}
    Path('analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    if os.getenv('DRY_RUN','true').lower()=='false':send(text)
if __name__=='__main__':main()
