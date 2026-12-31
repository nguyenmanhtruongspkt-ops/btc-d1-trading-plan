from decimal import Decimal as D
DAY=86400000

def pivots(bars,w):
    highs=[];lows=[]
    for i in range(w,len(bars)-w):
        b=bars[i]; window=bars[i-w:i+w+1]
        if b['h']==max(x['h'] for x in window) and sum(x['h']==b['h'] for x in window)==1:highs.append({'price':b['h'],'ts':b['ts'],'confirmed_ts':bars[i+w]['ts'],'kind':'resistance'})
        if b['l']==min(x['l'] for x in window) and sum(x['l']==b['l'] for x in window)==1:lows.append({'price':b['l'],'ts':b['ts'],'confirmed_ts':bars[i+w]['ts'],'kind':'support'})
    return highs,lows

def trend(h,l):
    if len(h)<2 or len(l)<2:return 'UNCONFIRMED'
    if h[-1]['price']>h[-2]['price'] and l[-1]['price']>l[-2]['price']:return 'HH/HL'
    if h[-1]['price']<h[-2]['price'] and l[-1]['price']<l[-2]['price']:return 'LH/LL'
    return 'MIXED'

def analyze(bars):
    if len(bars)<60 or any(y['ts']-x['ts']!=DAY for x,y in zip(bars,bars[1:])):raise ValueError('Need 60 consecutive closed UTC D1 candles')
    c=bars[-1];p=bars[-2];prev=bars[-21:-1]
    tr=[max(bars[i]['h']-bars[i]['l'],abs(bars[i]['h']-bars[i-1]['c']),abs(bars[i]['l']-bars[i-1]['c'])) for i in range(len(bars)-14,len(bars))]
    atr=sum(tr,D(0))/14
    if atr<=0:raise ValueError('Invalid ATR')
    eh,el=pivots(bars,4);ih,il=pivots(bars,2)
    ext=trend(eh,el);internal=trend(ih,il)
    def bos(h,l):
        if h and p['c']<=h[-1]['price']<c['c']:return 'BULLISH BOS'
        if l and p['c']>=l[-1]['price']>c['c']:return 'BEARISH BOS'
        return 'NONE'
    # RC1 P0: do not silently relabel a resistance below market as support.
    levels=[]
    for scope,h,l in [('external',eh,el),('internal',ih,il)]:
        for kind,points in [('resistance',h),('support',l)]:
            for x in points[-6:]:levels.append({'kind':kind,'scope':scope,'price':x['price'],'source':'confirmed D1 pivot','ts':x['ts'],'role':'ORIGINAL'})
    levels.extend([{'kind':'resistance','scope':'20D','price':max(x['h'] for x in prev),'source':'prior 20D','role':'ORIGINAL'}, {'kind':'support','scope':'20D','price':min(x['l'] for x in prev),'source':'prior 20D','role':'ORIGINAL'}])
    for x in levels:x['distance_atr']=abs(c['c']-x['price'])/atr
    support=min((x for x in levels if x['kind']=='support' and x['price']<c['c']),key=lambda x:x['distance_atr'],default=None)
    resistance=min((x for x in levels if x['kind']=='resistance' and x['price']>c['c']),key=lambda x:x['distance_atr'],default=None)
    # A broken resistance is not automatically a confirmed role reversal.
    pending=[x for x in levels if (x['kind']=='resistance' and x['price']<c['c']) or (x['kind']=='support' and x['price']>c['c'])]
    loc='MID-RANGE / UNCERTAIN'
    if support and support['distance_atr']<=D('.75') and (not resistance or support['distance_atr']<=resistance['distance_atr']):loc='NEAR SUPPORT'
    elif resistance and resistance['distance_atr']<=D('.75'):loc='NEAR RESISTANCE'
    vol_avg=sum((x['v'] for x in prev),D(0))/20
    if vol_avg<=0:raise ValueError('Invalid volume')
    rvol=c['v']/vol_avg;spread=c['h']-c['l']
    if spread<=0:raise ValueError('Invalid candle spread')
    body=abs(c['c']-c['o'])/spread
    setups=[]
    def add(strategy,name,side,status,evidence,invalidation):setups.append({'strategy':strategy,'setup':name,'side':side,'status':status,'evidence':evidence,'invalidation':invalidation,'entry':None,'sl':None,'tp':None,'risk_pass':False})
    hi20=max(x['h'] for x in prev);lo20=min(x['l'] for x in prev)
    if c['c']>hi20 and c['c']>c['o'] and rvol>=D('1.5') and body>=D('.6'):add('PA','BREAKOUT','LONG','CANDIDATE',f'Close above {hi20}, RVOL {rvol:.2f}',f'Close below {hi20}')
    if c['c']<lo20 and c['c']<c['o'] and rvol>=D('1.5') and body>=D('.6'):add('PA','BREAKDOWN','SHORT','CANDIDATE',f'Close below {lo20}, RVOL {rvol:.2f}',f'Close above {lo20}')
    if c['h']>hi20 and c['c']<hi20:add('PA','FALSE BREAKOUT','SHORT','WATCH',f'High above {hi20}, close back below',f'Close above {c["h"]}')
    if c['l']<lo20 and c['c']>lo20:add('PA','FALSE BREAKDOWN','LONG','WATCH',f'Low below {lo20}, close back above',f'Close below {c["l"]}')
    if support and c['l']<=support['price']<c['c'] and c['c']>c['o']:add('PA','SUPPORT REJECTION','LONG','WATCH',f'Original support pivot {support["price"]}',f'Close below {support["price"]}')
    if resistance and c['h']>=resistance['price']>c['c'] and c['c']<c['o']:add('PA','RESISTANCE REJECTION','SHORT','WATCH',f'Original resistance pivot {resistance["price"]}',f'Close above {resistance["price"]}')
    if ext=='HH/HL' and c['l']<p['l'] and c['c']>p['c']:add('PA','PULLBACK RECOVERY','LONG','WATCH','External HH/HL and recovery',f'Close below {p["l"]}')
    if ext=='LH/LL' and c['h']>p['h'] and c['c']<p['c']:add('PA','PULLBACK REJECTION','SHORT','WATCH','External LH/LL and rejection',f'Close above {p["h"]}')
    prior10=bars[-11:-1]
    if c['h']>max(x['h'] for x in prior10) and c['c']<max(x['h'] for x in prior10):add('SMC','SWEEP HIGH','SHORT','WATCH','10D sweep proxy','Close above sweep high')
    if c['l']<min(x['l'] for x in prior10) and c['c']>min(x['l'] for x in prior10):add('SMC','SWEEP LOW','LONG','WATCH','10D sweep proxy','Close below sweep low')
    for scope,h,l in [('external',eh,el),('internal',ih,il)]:
        event=bos(h,l)
        if event!='NONE':add('SMC',scope.upper()+' BOS / POSSIBLE MSS','LONG' if event=='BULLISH BOS' else 'SHORT','WATCH',event+'; MSS not independently confirmed','Opposite BOS')
    if c['l']>bars[-3]['h']:add('SMC','BULLISH FVG','LONG','WATCH','Three-candle gap','Close below gap')
    if c['h']<bars[-3]['l']:add('SMC','BEARISH FVG','SHORT','WATCH','Three-candle gap','Close above gap')
    if body>=D('.7') and rvol>=D('1.5'):add('SMC','DISPLACEMENT PROXY','LONG' if c['c']>c['o'] else 'SHORT','WATCH',f'Body {body:.0%}, RVOL {rvol:.2f}','Opposite close')
    regime='TREND UP CANDIDATE' if ext==internal=='HH/HL' else 'TREND DOWN CANDIDATE' if ext==internal=='LH/LL' else 'TRANSITION / RANGE CANDIDATE'
    nlong=sum(x['side']=='LONG' for x in setups);nshort=sum(x['side']=='SHORT' for x in setups)
    priority='LONG WATCH' if ext=='HH/HL' and nlong>nshort and loc!='NEAR RESISTANCE' else 'SHORT WATCH' if ext=='LH/LL' and nshort>nlong and loc!='NEAR SUPPORT' else 'NEUTRAL WAIT'
    def scenario(side):
        target=resistance if side=='LONG' else support;opposite=support if side=='LONG' else resistance
        return {'side':side,'trigger':f'D1 close beyond {target["price"]} with confirmation' if target else 'Await confirmed D1 BOS and retest','invalidation':f'D1 close beyond opposite level {opposite["price"]}' if opposite else 'Opposite confirmed BOS','status':'WATCH ONLY'}
    long=scenario('LONG');short=scenario('SHORT')
    primary=long if priority=='LONG WATCH' else short if priority=='SHORT WATCH' else {'side':'WAIT','trigger':'Conflicting/insufficient evidence','invalidation':'N/A','status':'WAIT'}
    alternative=short if priority=='LONG WATCH' else long if priority=='SHORT WATCH' else {'LONG':long,'SHORT':short}
    return {'version':'3.0-alpha-advanced-rc1','instrument':'BTC-USDT-SWAP','candle':c,'external':ext,'internal':internal,'external_bos':bos(eh,el),'internal_bos':bos(ih,il),'atr14':atr,'rvol':rvol,'regime':regime,'support':support,'resistance':resistance,'pending_role_reversal':pending,'location':loc,'setups':setups,'amt_status':'DATA INCOMPLETE','priority':priority,'primary':primary,'alternative':alternative,'long_scenario':long,'short_scenario':short,'no_trade':'No confirmed risk-validated setup: WAIT','decision':'WAIT / NO EXECUTABLE SIGNAL','risk_validated':False}
