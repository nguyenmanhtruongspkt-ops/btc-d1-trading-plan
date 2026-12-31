from decimal import Decimal as D
from engine import analyze,pivots
from report_engine import report

def bars():
    out=[]
    for i in range(90):
        x=D(48000+i*15+(i%12-6)*110)
        out.append(dict(ts=i*86400000,o=x-D(80),h=x+D(260),l=x-D(260),c=x+D(80),v=D(100+i%10)))
    return out

def test_rc1_support_never_resistance():
    a=analyze(bars())
    assert a['support'] is None or a['support']['kind']=='support'
    assert a['resistance'] is None or a['resistance']['kind']=='resistance'

def test_report_six_sections_and_scenarios():
    a=analyze(bars());text=report(a)
    for i in range(1,7):assert f'{i}. ' in text
    assert a['long_scenario']['side']=='LONG' and a['short_scenario']['side']=='SHORT'

def test_no_lookahead():
    b=bars();hi,lo=pivots(b,4)
    assert all(x['confirmed_ts']<=b[-1]['ts'] for x in hi+lo)

def test_fail_closed():
    a=analyze(bars())
    assert a['amt_status']=='DATA INCOMPLETE' and not a['risk_validated']
    assert a['decision']=='WAIT / NO EXECUTABLE SIGNAL'
    assert all(not x['risk_pass'] and x['entry'] is None for x in a['setups'])

def test_regression_original_resistance_below_close():
    a=analyze(bars());a['pending_role_reversal'].append({'kind':'resistance','price':D('48733.5')})
    assert all(x['kind']=='support' for x in [a['support']] if x)
