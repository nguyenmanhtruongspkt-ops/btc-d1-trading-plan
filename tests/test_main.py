from datetime import datetime, timezone
from decimal import Decimal
from main import swings, strategy, report, hypothetical_size

def sample():
    ts = int(datetime(2026,10,1,tzinfo=timezone.utc).timestamp()*1000)
    rows=[]
    for i in range(45):
        c=Decimal(100+i%5)
        rows.append(dict(ts=ts+i*86400000,o=c,h=c+2,l=c-2,c=c,v=Decimal(10)))
    return rows

def test_six_sections_and_no_fabricated_profile():
    s=report(sample(), {'ctVal':'0.01','tickSz':'0.1','lotSz':'0.01','minSz':'0.01'})
    for i in range(1,7): assert f'{i}.' in s
    assert 'NOT AVAILABLE' in s and 'NO EXECUTABLE SIGNAL' in s

def test_no_lookahead_swing():
    rows=sample()
    a,b=swings(rows),swings(rows[:-1])
    assert all(i < len(rows)-2 for i,_ in a[0]+a[1])

def test_risk_invalid_direction_and_minimum():
    meta={'ctVal':'0.01','lotSz':'1','minSz':'1'}
    assert hypothetical_size(meta,'LONG',100,101,120) is None
    assert hypothetical_size(meta,'LONG',100,90,120)['valid'] is False
