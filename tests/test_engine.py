from decimal import Decimal as D
from engine import analyze,pivots
from report_engine import report

def bars():
 out=[]
 for i in range(90):
  x=D(48000+i*15+(i%12-6)*110)
  out.append(dict(ts=i*86400000,o=x-D(80),h=x+D(260),l=x-D(260),c=x+D(80),v=D(100+i%10)))
 return out

def test_six_sections():
 a=analyze(bars());text=report(a)
 for i in range(1,7):assert f'{i}. ' in text
 assert a['decision']=='WAIT / NO EXECUTABLE SIGNAL'
 assert a['amt_status']=='DATA INCOMPLETE'

def test_no_lookahead():
 b=bars();hi,lo=pivots(b,4)
 assert all(p['confirmed_ts']<=b[-1]['ts'] for p in hi+lo)

def test_levels():
 a=analyze(bars())
 for k in ('support','resistance'):
  if a[k]:assert a[k]['distance_atr']>=0

def test_no_risk_pass():
 a=analyze(bars())
 assert not a['risk_validated']
 assert all(x['entry'] is None and x['sl'] is None and x['tp'] is None and not x['risk_pass'] for x in a['setups'])
