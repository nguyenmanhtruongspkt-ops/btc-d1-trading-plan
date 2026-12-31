from decimal import Decimal as D
import pytest
from engine import analyze,pivots
from scenario_engine import scenarios
from report_engine import report

def bars(mode='range'):
    rows=[]
    for i in range(90):
        x=D(48000+i*(35 if mode=='up' else -35 if mode=='down' else 0)+(i%12-6)*110)
        rows.append(dict(ts=i*86400000,o=x-D(80),h=x+D(260),l=x-D(260),c=x+D(80),v=D(100+i%10)))
    return rows

def test_support_resistance_preserve_type():
    a=analyze(bars());assert a['support'] is None or a['support']['kind']=='support'
    assert a['resistance'] is None or a['resistance']['kind']=='resistance'
    assert all(x['role']=='ORIGINAL' for x in a['pending_role_reversal'])

def test_scenarios_and_six_sections():
    for mode in ('up','down','range'):
        a=analyze(bars(mode));a['scenario']=scenarios(a);text=report(a)
        assert all(f'{i}. ' in text for i in range(1,7))
        assert 'Kịch bản LONG' in text and 'Kịch bản SHORT' in text
        assert "{'side':" not in text
        assert 'TỔNG QUAN' in text

def test_pivot_confirmation_no_future():
    b=bars();assert all(x['confirmed_ts']<=b[-1]['ts'] for x in pivots(b,4))

def test_incomplete_data_rejected():
    with pytest.raises(ValueError):analyze(bars()[:30])

def test_fail_closed():
    a=analyze(bars());a['scenario']=scenarios(a)
    assert a['amt_status']=='DATA INCOMPLETE' and not a['risk_validated']
    assert a['scenario']['decision']=='WAIT / NO EXECUTABLE SIGNAL'
    assert all(x['entry'] is None and x['sl'] is None and x['tp'] is None and not x['risk_pass'] for x in a['setups'])

def test_failed_breakout_scenario():
    b=bars();high=max(x['h'] for x in b[-21:-1]);b[-1].update(h=high+D(100),c=high-D(100),o=high+D(10))
    a=analyze(b);sc=scenarios(a)
    assert any(x['setup']=='FAILED BREAKOUT' for x in sc['short'])

def test_regression_resistance_not_support():
    b=bars();a=analyze(b)
    assert all(x['kind']=='support' for x in [a['support']] if x)
    assert not any(x['setup']=='SUPPORT REJECTION' and 'resistance' in x['evidence'].lower() for x in a['setups'])
