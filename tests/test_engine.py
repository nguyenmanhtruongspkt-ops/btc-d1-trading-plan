from decimal import Decimal as D
from engine import analyze,pivots
from main import format_report

def rows():
    r=[]
    for i in range(50):
        v=D(100+i%7)
        r.append({'ts':i*86400000,'o':v,'h':v+3,'l':v-3,'c':v+1,'v':D(10)})
    return r

def test_six_sections_and_incomplete_amt():
    a=analyze(rows());s=format_report(a,{'ctVal':'0.01','tickSz':'0.1','lotSz':'0.01','minSz':'0.01'})
    assert all(f'{i}.' in s for i in range(1,7))
    assert 'DATA INCOMPLETE' in s and a['decision'].startswith('WAIT')

def test_no_future_pivots():
    r=rows();hi,lo=pivots(r)
    assert all(i<len(r)-2 for i,_ in hi+lo)

def test_volume_confirmed_breakout_candidate():
    r=rows();r[-1].update(o=D(105),h=D(125),l=D(104),c=D(124),v=D(30))
    a=analyze(r)
    assert any(x[1]=='BREAKOUT' and x[2]=='CANDIDATE' for x in a['setups']['PA + Volume'])
    assert a['decision'].startswith('WAIT')

def test_sweep_watch():
    r=rows();r[-1].update(o=D(105),h=D(130),l=D(100),c=D(108),v=D(10))
    a=analyze(r)
    assert any(x[1]=='BUY-SIDE SWEEP' for x in a['setups']['SMC'])
