from datetime import datetime,timezone
from decimal import Decimal as D
from main import analyze,build,risk,pivots,profile_csv

def rows():
    start=int(datetime(2026,10,1,tzinfo=timezone.utc).timestamp()*1000)
    return [dict(ts=start+i*86400000,o=D(100+i%7),h=D(103+i%7),l=D(97+i%7),c=D(101+i%7),v=D(10)) for i in range(45)]

def test_report_sections():
    r=build(rows(),dict(ctVal='0.01',tickSz='0.1',lotSz='0.01',minSz='0.01'),None,'no data')
    for i in range(1,7): assert f'{i}.' in r
    assert 'DATA INCOMPLETE' in r

def test_no_lookahead():
    r=rows(); hi,lo=pivots(r)
    assert all(i<len(r)-2 for i,_ in hi+lo)

def test_risk_invalid_and_no_roundup():
    m=dict(ctVal='0.01',tickSz='0.1',lotSz='1',minSz='1')
    assert risk(m,'LONG',100,110,120) is None
    assert not risk(m,'LONG',100,90,120)['pass_check']

def test_missing_profile():
    p,n=profile_csv('/missing/trades.csv',0,20*86400000,D('10'))
    assert p is None and n
