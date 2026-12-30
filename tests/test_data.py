from decimal import Decimal as D
import pytest
from data_engine import proxy_profile,volume_check,DataError,OKX,DAY,Q

def test_proxy_not_true_profile():
 rows=[{'ts':i*Q,'h':D(110),'l':D(90),'c':D(100),'v':D(2)} for i in range(20)]
 p=proxy_profile(rows)
 assert p['validated_for_amt'] is False
 assert p['proxy_poc']=='100'

def test_volume_mismatch():
 daily=[{'ts':0,'v':D(100)}];intraday=[{'ts':0,'v':D(1)}]
 assert volume_check(daily,intraday)

def test_pagination_gap_fails(monkeypatch):
 client=OKX()
 def fake(path,params):
  return [[str(0),'100','110','90','100','0','10','0','1']]
 monkeypatch.setattr(client,'get',fake)
 with pytest.raises(DataError,match='missing'):
  client.history('1Dutc',DAY,0,3*DAY,4*DAY,max_calls=3)
