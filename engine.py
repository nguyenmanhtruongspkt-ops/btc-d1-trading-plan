"""D1 research hypotheses. No trading authorization."""
from decimal import Decimal as D
DAY=86400000

def pivots(bars,width):
    out=[]
    for i in range(width,len(bars)-width):
        window=bars[i-width:i+width+1];b=bars[i]
        for kind,col,fn in [('resistance','h',max),('support','l',min)]:
            v=b[col]
            if v==fn(x[col] for x in window) and sum(x[col]==v for x in window)==1:
                out.append(dict(kind=kind,price=v,ts=b['ts'],confirmed_ts=bars[i+width]['ts']))
    return out

def classify(points):
    h=[x['price'] for x in points if x['kind']=='resistance'];l=[x['price'] for x in points if x['kind']=='support']
    if len(h)<2 or len(l)<2:return 'UNCONFIRMED'
    if h[-1]>h[-2] and l[-1]>l[-2]:return 'HH/HL'
    if h[-1]<h[-2] and l[-1]<l[-2]:return 'LH/LL'
    return 'MIXED'

def analyze(bars):
    if len(bars)<60 or any(b['ts']-a['ts']!=DAY for a,b in zip(bars,bars[1:])):raise ValueError('60 consecutive closed UTC D1 candles required')
    if any(not(b['l']<=b['o']<=b['h'] and b['l']<=b['c']<=b['h'] and b['h']>b['l'] and b['v']>0) for b in bars):raise ValueError('Invalid OHLCV')
    c=bars[-1];p=bars[-2];prev=bars[-21:-1]
    tr=[max(bars[i]['h']-bars[i]['l'],abs(bars[i]['h']-bars[i-1]['c']),abs(bars[i]['l']-bars[i-1]['c'])) for i in range(len(bars)-14,len(bars))]
    atr=sum(tr,D(0))/14
    if atr<=0:raise ValueError('ATR invalid')
    ext=pivots(bars,4);internal=pivots(bars,2)
    ext_trend=classify(ext);int_trend=classify(internal)
    def bos(points):
        hs=[x for x in points if x['kind']=='resistance'];ls=[x for x in points if x['kind']=='support']
        if hs and p['c']<=hs[-1]['price']<c['c']:return 'BULLISH BOS'
        if ls and p['c']>=ls[-1]['price']>c['c']:return 'BEARISH BOS'
        return 'NONE'
    candidates=[dict(x,scope=scope,source='confirmed pivot',role='ORIGINAL') for scope,points in [('external',ext),('internal',internal)] for x in points[-16:]]
    candidates.extend([dict(kind='support',price=min(x['l'] for x in prev),scope='20D',source='previous 20D',role='ORIGINAL'),dict(kind='resistance',price=max(x['h'] for x in prev),scope='20D',source='previous 20D',role='ORIGINAL')])
    for x in candidates:x['distance_atr']=abs(c['c']-x['price'])/atr
    # Preserve original pivot type. Broken levels are NOT confirmed role reversals.
    support=min((x for x in candidates if x['kind']=='support' and x['price']<c['c']),key=lambda x:x['distance_atr'],default=None)
    resistance=min((x for x in candidates if x['kind']=='resistance' and x['price']>c['c']),key=lambda x:x['distance_atr'],default=None)
    pending=[x for x in candidates if (x['kind']=='resistance' and x['price']<c['c']) or (x['kind']=='support' and x['price']>c['c'])]
    location='MID-RANGE / UNCERTAIN'
    if support and support['distance_atr']<=D('.75') and (not resistance or support['distance_atr']<=resistance['distance_atr']):location='NEAR SUPPORT'
    elif resistance and resistance['distance_atr']<=D('.75'):location='NEAR RESISTANCE'
    rvol=c['v']/(sum((x['v'] for x in prev),D(0))/20);body=abs(c['c']-c['o'])/(c['h']-c['l'])
    hi20=max(x['h'] for x in prev);lo20=min(x['l'] for x in prev)
    setups=[]
    def add(strategy,name,side,status,evidence,invalidation):
        setups.append(dict(strategy=strategy,setup=name,side=side,status=status,evidence=evidence,invalidation=invalidation,entry=None,sl=None,tp=None,risk_pass=False))
    if c['c']>hi20 and c['c']>c['o'] and rvol>=D('1.5') and body>=D('.6'):add('PA','BREAKOUT','LONG','CANDIDATE',f'D1 close > {hi20}; RVOL {rvol:.2f}',f'D1 close < {hi20}')
    if c['c']<lo20 and c['c']<c['o'] and rvol>=D('1.5') and body>=D('.6'):add('PA','BREAKDOWN','SHORT','CANDIDATE',f'D1 close < {lo20}; RVOL {rvol:.2f}',f'D1 close > {lo20}')
    if c['h']>hi20 and c['c']<hi20:add('PA','FAILED BREAKOUT','SHORT','WATCH',f'Wick above {hi20}; close back below',f'Close above {c["h"]}')
    if c['l']<lo20 and c['c']>lo20:add('PA','FAILED BREAKDOWN','LONG','WATCH',f'Wick below {lo20}; close back above',f'Close below {c["l"]}')
    if support and c['l']<=support['price']<c['c'] and c['c']>c['o']:add('PA','SUPPORT REJECTION','LONG','WATCH',f'Original support {support["price"]}',f'Close below {support["price"]}')
    if resistance and c['h']>=resistance['price']>c['c'] and c['c']<c['o']:add('PA','RESISTANCE REJECTION','SHORT','WATCH',f'Original resistance {resistance["price"]}',f'Close above {resistance["price"]}')
    if ext_trend=='HH/HL' and c['l']<p['l'] and c['c']>p['c']:add('PA','PULLBACK RECOVERY','LONG','WATCH','External HH/HL and recovery',f'Close below {p["l"]}')
    if ext_trend=='LH/LL' and c['h']>p['h'] and c['c']<p['c']:add('PA','PULLBACK REJECTION','SHORT','WATCH','External LH/LL and rejection',f'Close above {p["h"]}')
    prior10=bars[-11:-1]
    if c['h']>max(x['h'] for x in prior10) and c['c']<max(x['h'] for x in prior10):add('SMC','HIGH SWEEP','SHORT','WATCH','10D high sweep proxy','Close above sweep high')
    if c['l']<min(x['l'] for x in prior10) and c['c']>min(x['l'] for x in prior10):add('SMC','LOW SWEEP','LONG','WATCH','10D low sweep proxy','Close below sweep low')
    for scope,points in [('external',ext),('internal',internal)]:
        event=bos(points)
        if event!='NONE':add('SMC',scope.upper()+' BOS / POSSIBLE MSS','LONG' if event=='BULLISH BOS' else 'SHORT','WATCH',event+'; MSS unconfirmed','Opposite BOS')
    if c['l']>bars[-3]['h']:add('SMC','BULLISH FVG','LONG','WATCH','3-candle gap; mitigation unverified','Close below gap')
    if c['h']<bars[-3]['l']:add('SMC','BEARISH FVG','SHORT','WATCH','3-candle gap; mitigation unverified','Close above gap')
    if body>=D('.7') and rvol>=D('1.5'):add('SMC','DISPLACEMENT PROXY','LONG' if c['c']>c['o'] else 'SHORT','WATCH',f'Body {body:.0%}; RVOL {rvol:.2f}','Opposite close')
    regime='TREND UP CANDIDATE' if ext_trend==int_trend=='HH/HL' else 'TREND DOWN CANDIDATE' if ext_trend==int_trend=='LH/LL' else 'TRANSITION / RANGE CANDIDATE'
    return dict(version='3.0-alpha-stable',instrument='BTC-USDT-SWAP',candle=c,external=ext_trend,internal=int_trend,external_bos=bos(ext),internal_bos=bos(internal),atr14=atr,rvol=rvol,regime=regime,support=support,resistance=resistance,pending_role_reversal=pending,location=location,setups=setups,amt_status='DATA INCOMPLETE',risk_validated=False)
