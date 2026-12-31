import time,requests
from decimal import Decimal as D
from engine import DAY

def fetch(now_ms=None,session=None):
    now_ms=int(time.time()*1000) if now_ms is None else now_ms
    if now_ms%DAY<300000:raise ValueError('Run after 07:05 Vietnam time')
    s=session or requests.Session()
    def get(path,params):
        r=s.get('https://www.okx.com'+path,params=params,timeout=25);r.raise_for_status();obj=r.json()
        if obj.get('code')!='0':raise RuntimeError('OKX API error '+str(obj.get('code')))
        return obj['data']
    raw=get('/api/v5/market/history-candles',{'instId':'BTC-USDT-SWAP','bar':'1Dutc','limit':'100'})
    rows=[]
    for r in raw:
        if len(r)<9 or str(r[8])!='1':continue
        ts=int(r[0]);o,h,l,c=map(D,r[1:5]);v=D(r[6])
        if ts+DAY>now_ms:continue
        if ts%DAY or not(l<=o<=h and l<=c<=h and h>l and v>0):raise ValueError('Invalid OHLCV')
        rows.append(dict(ts=ts,o=o,h=h,l=l,c=c,v=v))
    rows.sort(key=lambda x:x['ts'])
    if len(rows)<60 or any(b['ts']-a['ts']!=DAY for a,b in zip(rows,rows[1:])):raise ValueError('Need 60 consecutive closed D1 candles')
    if rows[-1]['ts']!=(now_ms//DAY-1)*DAY:raise ValueError('Latest closed UTC D1 missing')
    info=get('/api/v5/public/instruments',{'instType':'SWAP','instId':'BTC-USDT-SWAP'})
    if len(info)!=1 or (info[0].get('ctType'),info[0].get('settleCcy'))!=('linear','USDT'):raise ValueError('Contract mismatch')
    return rows
