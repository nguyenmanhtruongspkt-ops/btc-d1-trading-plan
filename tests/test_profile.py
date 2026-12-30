import csv,hashlib,json
from decimal import Decimal as D
from pathlib import Path
import pytest
from true_profile import build_profile,ProfileError,DAY

def fixture(tmp_path, bad=False):
    p=tmp_path/'trades.csv'
    with p.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['ts_ms','trade_id','price','size_contracts'])
        for day in range(20):
            w.writerow([day*DAY+1000,str(day),'100', '100'])
    m={'exchange':'OKX','instrument':'BTC-USDT-SWAP','record_type':'exchange_trades',
       'complete':True,'size_unit':'contracts','source_url':'https://example.org/fixture-not-market-data',
       'start_ms':0,'end_ms':20*DAY,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if bad:m['sha256']='bad'
    q=tmp_path/'trades.manifest.json';q.write_text(json.dumps(m))
    daily=[{'ts':i*DAY,'v':D('1')} for i in range(20)]
    return p,q,daily

def test_profile_from_actual_trade_rows_fixture(tmp_path):
    p,q,daily=fixture(tmp_path)
    r=build_profile(p,q,0,20*DAY,'0.01','0.1',daily)
    assert r['poc']=='100' and r['val']=='100' and r['vah']=='110'
    assert r['status']=='VERIFIED_AGAINST_D1'

def test_hash_mismatch_fails(tmp_path):
    p,q,daily=fixture(tmp_path,True)
    with pytest.raises(ProfileError,match='SHA256'):
        build_profile(p,q,0,20*DAY,'0.01','0.1',daily)

def test_volume_mismatch_fails(tmp_path):
    p,q,daily=fixture(tmp_path)
    daily[0]['v']=D('2')
    with pytest.raises(ProfileError,match='volume differs'):
        build_profile(p,q,0,20*DAY,'0.01','0.1',daily)

def test_missing_data_fails(tmp_path):
    with pytest.raises(ProfileError,match='DATA INCOMPLETE'):
        build_profile(tmp_path/'missing.csv',tmp_path/'missing.json',0,20*DAY,'0.01','0.1',[])
