import time,requests
from decimal import Decimal as D
from engine import DAY
class DataError(RuntimeError):pass

def fetch(now_ms=None,session=None):
 now_ms=int(time.time()*1000) if now_ms is None else now_ms
 if now_ms%DAY<300000:raise DataError('Run after 07:05 Vietnam time')
 s=session or requests.Session();base='https://www.okx.com'
 def get(path,params):
  response=s.get(base+path,params=params,timeout=25);response.raise_for_status();obj=response.json()
  if obj.get('code')!='0':raise DataError('OKX error '+str(obj.get('code')))
  return obj['data']
 raw=get('/api/v5/market/history-candles',{'instId':'BTC-USDT-SWAP','bar':'1Dutc','limit':'100'})
 bars=[]
 for r in raw:
  if len(r)<9 or str(r[8])!='1':continue
  ts=int(r[0]);o,h,l,c=map(D,r[1:5]);v=D(r[6])
  if ts+DAY>now_ms:continue
  if ts%DAY or not(l<=o<=h and l<=c<=h and h>l and v>0):raise DataError('Invalid D1 candle')
  bars.append(dict(ts=ts,o=o,h=h,l=l,c=c,v=v))
 bars.sort(key=lambda x:x['ts'])
 if len(bars)<60 or any(b['ts']-a['ts']!=DAY for a,b in zip(bars,bars[1:])):raise DataError('Need 60 contiguous confirmed D1 candles')
 if bars[-1]['ts']!=(now_ms//DAY-1)*DAY:raise DataError('Latest closed UTC D1 missing')
 info=get('/api/v5/public/instruments',{'instType':'SWAP','instId':'BTC-USDT-SWAP'})
 if len(info)!=1 or (info[0].get('ctType'),info[0].get('settleCcy'))!=('linear','USDT'):raise DataError('Instrument mismatch')
 return bars
