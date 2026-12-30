"""V3 Alpha: deterministic D1 strategy + market-context engine, paper only."""
from decimal import Decimal
D=Decimal

def pivots(rows,w=2):
    hi=[];lo=[]
    for i in range(w,len(rows)-w):
        block=rows[i-w:i+w+1]
        if sum(x['h']==rows[i]['h'] for x in block)==1 and rows[i]['h']==max(x['h'] for x in block):hi.append((i,rows[i]['h']))
        if sum(x['l']==rows[i]['l'] for x in block)==1 and rows[i]['l']==min(x['l'] for x in block):lo.append((i,rows[i]['l']))
    return hi,lo

def analyze(rows,profile=None):
    if len(rows)<41:raise ValueError('Need 41+ closed candles')
    c=rows[-1];p=rows[-2];prev=rows[-21:-1];rng=c['h']-c['l']
    if rng<=0:raise ValueError('Zero range')
    high20=max(x['h'] for x in prev);low20=min(x['l'] for x in prev)
    high10=max(x['h'] for x in rows[-11:-1]);low10=min(x['l'] for x in rows[-11:-1])
    avg=sum((x['v'] for x in prev),D(0))/20;rel=c['v']/avg
    body=abs(c['c']-c['o'])/rng
    hi,lo=pivots(rows)
    trend='MIXED/UNCONFIRMED'
    if len(hi)>=2 and len(lo)>=2:
        if hi[-1][1]>hi[-2][1] and lo[-1][1]>lo[-2][1]:trend='HH/HL'
        elif hi[-1][1]<hi[-2][1] and lo[-1][1]<lo[-2][1]:trend='LH/LL'
    bos='NONE'
    if hi and c['c']>hi[-1][1]:bos='BULLISH'
    elif lo and c['c']<lo[-1][1]:bos='BEARISH'
    pa=[]
    if c['c']>high20 and c['c']>c['o'] and rel>=D('1.5') and body>=D('.6') and (c['h']-c['c'])/rng<=D('.25'):
        pa.append(('LONG','BREAKOUT','CANDIDATE','D1 close > previous 20D high; volume and candle confirm',c['l']))
    if c['c']<low20 and c['c']<c['o'] and rel>=D('1.5') and body>=D('.6') and (c['c']-c['l'])/rng<=D('.25'):
        pa.append(('SHORT','BREAKDOWN','CANDIDATE','D1 close < previous 20D low; volume and candle confirm',c['h']))
    # Rejections are watch-only: cannot equate one wick to confirmed reversal.
    if c['l']<low20 and c['c']>low20:pa.append(('LONG','FALSE BREAKDOWN','WATCH','Sweep of previous 20D low and close back above',c['l']))
    if c['h']>high20 and c['c']<high20:pa.append(('SHORT','FALSE BREAKOUT','WATCH','Sweep of previous 20D high and close back below',c['h']))
    smc=[]
    if c['h']>high10 and c['c']<high10:smc.append(('SHORT','BUY-SIDE SWEEP','WATCH','10D high swept and reclaimed below; need D1 structure confirmation',c['h']))
    if c['l']<low10 and c['c']>low10:smc.append(('LONG','SELL-SIDE SWEEP','WATCH','10D low swept and reclaimed above; need D1 structure confirmation',c['l']))
    if c['l']>rows[-3]['h']:smc.append(('LONG','3-CANDLE FVG','WATCH','Bullish price gap; mitigation and displacement not validated',rows[-3]['h']))
    if c['h']<rows[-3]['l']:smc.append(('SHORT','3-CANDLE FVG','WATCH','Bearish price gap; mitigation and displacement not validated',rows[-3]['l']))
    amt=[];profile_status='DATA INCOMPLETE'
    if profile and profile.get('status')=='VERIFIED_AGAINST_D1':
        vah, val, poc=map(D,(profile['vah'],profile['val'],profile['poc']))
        if not val<=poc<=vah:raise ValueError('Invalid value area')
        profile_status='AVAILABLE (archive assertion + D1 volume check)'
        if c['h']>vah and val<=c['c']<vah:amt.append(('SHORT','FAILED AUCTION ABOVE VALUE','WATCH','D1 traded above VAH and closed inside value',c['h']))
        if c['l']<val and val<c['c']<=vah:amt.append(('LONG','FAILED AUCTION BELOW VALUE','WATCH','D1 traded below VAL and closed inside value',c['l']))
    # Explicit regime: not an assertion of true AMT balance.
    overlap=sum(max(D(0),min(x['h'],p['h'])-max(x['l'],p['l'])) for x in rows[-6:-1])/sum(x['h']-x['l'] for x in rows[-6:-1])
    regime='TRENDING CANDIDATE' if trend in ('HH/HL','LH/LL') and rel>=D('1.2') else 'RANGING CANDIDATE' if overlap>=D('.5') else 'TRANSITION/UNCLEAR'
    setups={'PA + Volume':pa,'SMC':smc,'AMT':amt}
    scenario=[]
    if trend=='LH/LL':scenario.append('Bias cấu trúc giảm: ưu tiên quan sát SHORT khi D1 hồi và bị từ chối; chưa có lệnh nếu thiếu trigger.')
    elif trend=='HH/HL':scenario.append('Bias cấu trúc tăng: ưu tiên quan sát LONG tại pullback hoặc breakout có xác nhận.')
    else:scenario.append('Cấu trúc hỗn hợp: không ưu tiên một hướng khi thiếu xác nhận.')
    if c['c']<p['c'] and rel<D(1):scenario.append('Nến giảm với volume dưới SMA20: chưa đủ chứng cứ breakdown có lực bán mạnh.')
    if c['c']>p['c'] and rel<D(1):scenario.append('Nến tăng với volume dưới SMA20: chưa đủ chứng cứ breakout có lực mua mạnh.')
    scenario.append(f'Kịch bản LONG: D1 đóng trên {high20} và volume >=1.5x SMA20, sau đó kiểm tra rủi ro.')
    scenario.append(f'Kịch bản SHORT: D1 đóng dưới {low20} và volume >=1.5x SMA20, sau đó kiểm tra rủi ro.')
    scenario.append(f'Kịch bản trung lập: tiếp tục nằm trong {low20}–{high20} và không có xác nhận, WAIT.')
    return dict(candle=c,trend=trend,bos=bos,regime=regime,relative_volume=rel,high20=high20,low20=low20,high10=high10,low10=low10,profile_status=profile_status,profile=profile,setups=setups,scenario=scenario,decision='WAIT / NO EXECUTABLE SIGNAL')
