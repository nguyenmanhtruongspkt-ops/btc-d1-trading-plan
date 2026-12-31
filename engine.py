"""Research-only D1 analysis; hypotheses require backtesting."""
from decimal import Decimal as D
DAY=86400000

def pivots(bars,w):
 hi=[];lo=[]
 for i in range(w,len(bars)-w):
  window=bars[i-w:i+w+1];b=bars[i]
  if b['h']==max(x['h'] for x in window) and sum(x['h']==b['h'] for x in window)==1:hi.append({'price':b['h'],'ts':b['ts'],'confirmed_ts':bars[i+w]['ts']})
  if b['l']==min(x['l'] for x in window) and sum(x['l']==b['l'] for x in window)==1:lo.append({'price':b['l'],'ts':b['ts'],'confirmed_ts':bars[i+w]['ts']})
 return hi,lo

def label(hi,lo):
 if len(hi)<2 or len(lo)<2:return 'UNCONFIRMED'
 if hi[-1]['price']>hi[-2]['price'] and lo[-1]['price']>lo[-2]['price']:return 'HH/HL'
 if hi[-1]['price']<hi[-2]['price'] and lo[-1]['price']<lo[-2]['price']:return 'LH/LL'
 return 'MIXED'

def analyze(bars):
 if len(bars)<60 or any(b['ts']-a['ts']!=DAY for a,b in zip(bars,bars[1:])):raise ValueError('Need 60 consecutive closed D1 candles')
 c=bars[-1];p=bars[-2];prev=bars[-21:-1]
 tr=[max(b['h']-b['l'],abs(b['h']-bars[i-1]['c']),abs(b['l']-bars[i-1]['c'])) for i,b in enumerate(bars) if i>=len(bars)-14]
 atr=sum(tr,D(0))/14
 if atr<=0:raise ValueError('ATR invalid')
 ext_h,ext_l=pivots(bars,4);int_h,int_l=pivots(bars,2)
 ext=label(ext_h,ext_l);internal=label(int_h,int_l)
 def bos(h,l):
  if h and p['c']<=h[-1]['price']<c['c']:return 'BULLISH BOS'
  if l and p['c']>=l[-1]['price']>c['c']:return 'BEARISH BOS'
  return 'NONE'
 candidates=[]
 for scope,highs,lows in [('external',ext_h,ext_l),('internal',int_h,int_l)]:
  for kind,points in [('resistance',highs),('support',lows)]:
   for x in points[-6:]:candidates.append(dict(kind=kind,scope=scope,price=x['price'],source='confirmed D1 pivot',ts=x['ts']))
 candidates.extend([dict(kind='resistance',scope='20D',price=max(x['h'] for x in prev),source='prior 20D'),dict(kind='support',scope='20D',price=min(x['l'] for x in prev),source='prior 20D')])
 for x in candidates:x['distance_atr']=abs(x['price']-c['c'])/atr
 sup=min((x for x in candidates if x['price']<c['c']),key=lambda x:x['distance_atr'],default=None)
 res=min((x for x in candidates if x['price']>c['c']),key=lambda x:x['distance_atr'],default=None)
 location='MID-RANGE / UNCERTAIN'
 if sup and sup['distance_atr']<=D('.75') and (not res or sup['distance_atr']<=res['distance_atr']):location='NEAR SUPPORT'
 elif res and res['distance_atr']<=D('.75'):location='NEAR RESISTANCE'
 avg=sum((x['v'] for x in prev),D(0))/20
 if avg<=0:raise ValueError('Invalid volume')
 rvol=c['v']/avg;spread=c['h']-c['l']
 if spread<=0:raise ValueError('Invalid spread')
 body=abs(c['c']-c['o'])/spread
 high20=max(x['h'] for x in prev);low20=min(x['l'] for x in prev)
 setups=[]
 def add(strategy,name,side,status,evidence,invalidation):setups.append(dict(strategy=strategy,setup=name,side=side,status=status,evidence=evidence,invalidation=invalidation,entry=None,sl=None,tp=None,risk_pass=False))
 if c['c']>high20 and c['c']>c['o'] and rvol>=D('1.5') and body>=D('.6'):add('PA','BREAKOUT','LONG','CANDIDATE',f'D1 close > {high20}, RVOL {rvol:.2f}',f'D1 close < {high20}')
 if c['c']<low20 and c['c']<c['o'] and rvol>=D('1.5') and body>=D('.6'):add('PA','BREAKDOWN','SHORT','CANDIDATE',f'D1 close < {low20}, RVOL {rvol:.2f}',f'D1 close > {low20}')
 if c['h']>high20 and c['c']<high20:add('PA','FALSE BREAKOUT','SHORT','WATCH',f'Wick > {high20}; close back inside',f'Close > {c["h"]}')
 if c['l']<low20 and c['c']>low20:add('PA','FALSE BREAKDOWN','LONG','WATCH',f'Wick < {low20}; close back inside',f'Close < {c["l"]}')
 if sup and c['l']<=sup['price'] and c['c']>sup['price'] and c['c']>c['o']:add('PA','SUPPORT REJECTION','LONG','WATCH',f'Rejection at {sup["price"]}',f'Close < {sup["price"]}')
 if res and c['h']>=res['price'] and c['c']<res['price'] and c['c']<c['o']:add('PA','RESISTANCE REJECTION','SHORT','WATCH',f'Rejection at {res["price"]}',f'Close > {res["price"]}')
 if ext=='HH/HL' and c['l']<p['l'] and c['c']>p['c']:add('PA','TREND PULLBACK','LONG','WATCH','Higher external swing trend; daily recovery',f'Close < {p["l"]}')
 if ext=='LH/LL' and c['h']>p['h'] and c['c']<p['c']:add('PA','TREND PULLBACK','SHORT','WATCH','Lower external swing trend; daily rejection',f'Close > {p["h"]}')
 prior10=bars[-11:-1]
 if c['h']>max(x['h'] for x in prior10) and c['c']<max(x['h'] for x in prior10):add('SMC','LIQUIDITY SWEEP HIGH','SHORT','WATCH','10D high sweep; heuristic, not proof of institutional activity',f'Close > {c["h"]}')
 if c['l']<min(x['l'] for x in prior10) and c['c']>min(x['l'] for x in prior10):add('SMC','LIQUIDITY SWEEP LOW','LONG','WATCH','10D low sweep; heuristic',f'Close < {c["l"]}')
 for scope,h,l in [('external',ext_h,ext_l),('internal',int_h,int_l)]:
  event=bos(h,l)
  if event!='NONE':add('SMC',scope.upper()+' BOS / POSSIBLE MSS','LONG' if event=='BULLISH BOS' else 'SHORT','WATCH',event+'; MSS requires prior-trend confirmation','Opposite BOS')
 if c['l']>bars[-3]['h']:add('SMC','BULLISH 3-CANDLE FVG','LONG','WATCH',f'Gap {bars[-3]["h"]} to {c["l"]}',f'Close < {bars[-3]["h"]}')
 if c['h']<bars[-3]['l']:add('SMC','BEARISH 3-CANDLE FVG','SHORT','WATCH',f'Gap {c["h"]} to {bars[-3]["l"]}',f'Close > {bars[-3]["l"]}')
 if body>=D('.7') and rvol>=D('1.5'):add('SMC','DISPLACEMENT PROXY','LONG' if c['c']>c['o'] else 'SHORT','WATCH',f'Body {body:.0%}; RVOL {rvol:.2f}x','Opposite close')
 regime='TREND UP CANDIDATE' if ext==internal=='HH/HL' else 'TREND DOWN CANDIDATE' if ext==internal=='LH/LL' else 'TRANSITION / RANGE CANDIDATE'
 longs=sum(x['side']=='LONG' for x in setups);shorts=sum(x['side']=='SHORT' for x in setups)
 priority='LONG WATCH' if ext=='HH/HL' and longs>shorts and location!='NEAR RESISTANCE' else 'SHORT WATCH' if ext=='LH/LL' and shorts>longs and location!='NEAR SUPPORT' else 'NEUTRAL WAIT'
 def condition(side):
  target=res if side=='LONG' else sup;opposite=sup if side=='LONG' else res
  return {'side':side,'trigger':f'D1 confirmed close beyond {target["price"]}' if target else 'Wait for confirmed BOS/retest','invalidation':f'D1 close beyond opposite level {opposite["price"]}' if opposite else 'Opposite confirmed BOS'}
 primary=condition('LONG') if priority=='LONG WATCH' else condition('SHORT') if priority=='SHORT WATCH' else {'side':'WAIT','trigger':'Await confirmed setup at nearest level','invalidation':'N/A'}
 alternative=condition('SHORT' if priority=='LONG WATCH' else 'LONG')
 return {'instrument':'BTC-USDT-SWAP','version':'3.0-alpha-advanced-rebuilt','candle':c,'external':ext,'internal':internal,'external_bos':bos(ext_h,ext_l),'internal_bos':bos(int_h,int_l),'atr14':atr,'rvol':rvol,'regime':regime,'support':sup,'resistance':res,'location':location,'setups':setups,'amt_status':'DATA INCOMPLETE','priority':priority,'primary':primary,'alternative':alternative,'no_trade':'No verified setup or complete risk validation: WAIT','decision':'WAIT / NO EXECUTABLE SIGNAL','risk_validated':False}
