"""OKX public-only data engine. Strict UTC daily and 15m historical coverage."""
import os,time,json
from decimal import Decimal
from datetime import datetime,timezone
import requests

DAY=86400000; Q=900000; INST='BTC-USDT-SWAP'
D=Decimal
class DataError(Exception): pass
class OKX:
 def __init__(self):
  self.s=requests.Session(); self.base=os.getenv('OKX_BASE_URL','https://www.okx.com').rstrip('/')
 def get(self,path,params):
  for i in range(3):
   try:
    r=self.s.get(self.base+path,params=params,timeout=25);r.raise_for_status();j=r.json()
    if j.get('code')!='0': raise DataError('OKX code '+str(j.get('code')))
    return j['data']
   except (requests.RequestException,ValueError) as e:
    if i==2: raise DataError(str(e)) from e
    time.sleep(i+1)
 def instrument(self):
  a=self.get('/api/v5/public/instruments',{'instType':'SWAP','instId':INST})
  if len(a)!=1: raise DataError('Missing instrument')
  m=a[0]
  if (m.get('state'),m.get('ctType'),m.get('settleCcy'),m.get('ctValCcy'))!=('live','linear','USDT','BTC'): raise DataError('Wrong instrument')
  for k in ('ctVal','tickSz','lotSz','minSz'):
   if D(m[k])<=0: raise DataError('Invalid '+k)
  return m
 def funding(self):
  try:
   x=self.get('/api/v5/public/funding-rate',{'instId':INST})[0]
   return {'rate':x.get('fundingRate'),'next_ts':x.get('nextFundingTime'),'source':'OKX funding-rate snapshot'}
  except (DataError,IndexError,KeyError): return {'status':'UNAVAILABLE'}
 def open_interest(self):
  try:
   x=self.get('/api/v5/public/open-interest',{'instType':'SWAP','instId':INST})[0]
   return {'oi':x.get('oi'),'oiCcy':x.get('oiCcy'),'ts':x.get('ts'),'source':'OKX open-interest snapshot'}
  except (DataError,IndexError,KeyError): return {'status':'UNAVAILABLE'}
 def history(self,bar,interval,start,end,now_ms,max_calls=350):
  """Fetch [start,end) using OKX `after` pagination, exclude unconfirmed candles."""
  found={}; cursor=end; calls=0
  while calls<max_calls:
   raw=self.get('/api/v5/market/history-candles',{'instId':INST,'bar':bar,'after':str(cursor),'limit':'100'})
   calls+=1
   if not raw: break
   oldest=min(int(r[0]) for r in raw)
   for r in raw:
    if len(r)<9 or str(r[8])!='1': continue
    ts=int(r[0])
    if ts<start or ts>=end or ts+interval>now_ms: continue
    o,h,l,c=map(D,r[1:5]); v=D(r[6])
    if not (l<=o<=h and l<=c<=h and h>=l and v>0): raise DataError('Invalid OHLCV '+str(ts))
    found[ts]={'ts':ts,'o':o,'h':h,'l':l,'c':c,'v':v}
   if oldest<=start: break
   if oldest>=cursor: raise DataError('Pagination stalled')
   cursor=oldest
   time.sleep(.11)
  expected=list(range(start,end,interval))
  missing=[ts for ts in expected if ts not in found]
  if missing: raise DataError(f'{bar}: missing {len(missing)} candles; first {missing[0]}; requests {calls}')
  return [found[ts] for ts in expected],calls

def volume_check(daily, intraday, tolerance=Decimal('.02')):
 """Cross-check 15m volCcy against closed D1 volCcy for same UTC dates."""
 totals={}
 for x in intraday: totals[x['ts']//DAY]=totals.get(x['ts']//DAY,D(0))+x['v']
 errors=[]
 for d in daily:
  k=d['ts']//DAY
  if k in totals:
   deviation=abs(totals[k]-d['v'])/d['v']
   if deviation>tolerance: errors.append({'day':k,'relative_error':str(deviation)})
 return errors

def proxy_profile(intraday,tick=Decimal('10')):
 """RESEARCH PROXY ONLY: allocates entire 15m volume to its typical price; NOT trade-at-price."""
 bins={}
 for c in intraday:
  typical=(c['h']+c['l']+c['c'])/D(3)
  px=(typical/tick).to_integral_value(rounding='ROUND_FLOOR')*tick
  bins[px]=bins.get(px,D(0))+c['v']
 prices=sorted(bins); idx=max(range(len(prices)),key=lambda i:bins[prices[i]])
 left=right=idx; total=sum(bins.values(),D(0)); accum=bins[prices[idx]]
 while accum/total<D('.70') and (left>0 or right<len(prices)-1):
  lv=bins[prices[left-1]] if left else D(-1)
  rv=bins[prices[right+1]] if right<len(prices)-1 else D(-1)
  if rv>lv: right+=1;accum+=bins[prices[right]]
  else: left-=1;accum+=bins[prices[left]]
 return {'proxy_poc':str(prices[idx]),'proxy_vah':str(prices[right]),'proxy_val':str(prices[left]),'coverage':str(accum/total),'method':'15m typical-price allocation; NOT true volume-at-price','validated_for_amt':False}

def collect(now_ms=None):
 now_ms=now_ms or int(time.time()*1000)
 # At 07:00 VN / 00:00 UTC, last completed D1 starts previous UTC day.
 end=(now_ms//DAY)*DAY
 if now_ms-end<5*60000: raise DataError('Run after 07:05 Vietnam time')
 api=OKX(); meta=api.instrument()
 daily,nd=api.history('1Dutc',DAY,end-60*DAY,end,now_ms,10)
 intraday,ni=api.history('15m',Q,end-20*DAY,end,now_ms,40)
 mismatch=volume_check(daily[-20:],intraday)
 if mismatch: raise DataError('D1 vs 15m volume mismatch: '+json.dumps(mismatch[:3]))
 proxy=proxy_profile(intraday)
 def serialize(obj):
  if isinstance(obj,Decimal): return str(obj)
  raise TypeError(type(obj).__name__)
 result={'instrument':INST,'last_closed_candle_start':daily[-1]['ts'],'last_closed_candle_end':end,
 'candle_timezone':'UTC; close 07:00 Asia/Ho_Chi_Minh','daily_ohlcv':daily,
 'metadata':meta,'funding_snapshot':api.funding(),'open_interest_snapshot':api.open_interest(),
 'data_quality':{'daily_count':len(daily),'intraday_15m_count':len(intraday),'volume_crosscheck':'PASS','history_requests':nd+ni,'complete_20d_15m':True},
 'research_proxy':proxy,'true_volume_profile':{'status':'UNAVAILABLE','reason':'15m OHLCV does not contain trades at price; no true POC/VAH/VAL'}}
 return json.loads(json.dumps(result,default=serialize))
