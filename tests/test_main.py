from decimal import Decimal
from datetime import datetime, timezone
from main import analyze

def test_report_has_six_sections():
    start = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp()*1000)
    rows = [{'ts':start+i*86400000,'o':Decimal('100'),'h':Decimal('110'),'l':Decimal('90'),'c':Decimal('101'),'v':Decimal('10')} for i in range(32)]
    meta={'ctVal':'0.01','ctValCcy':'BTC','tickSz':'0.1','lotSz':'0.01','minSz':'0.01'}
    s=analyze(rows,meta)
    for n in range(1,7):
        assert f'{n}.' in s
    assert 'KHÔNG XÁC MINH' in s
    assert 'WAIT' in s
