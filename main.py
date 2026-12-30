"""V2.2 report, manual workflow, no order execution."""
import os,json,requests
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timezone
from data_engine import collect,DataError

def build(data):
 rows=data['daily_ohlcv']; c=rows[-1]; previous=rows[-21:-1]
 d=lambda x:Decimal(x)
 h20=max(d(x['h']) for x in previous);l20=min(d(x['l']) for x in previous)
 avg=sum((d(x['v']) for x in previous),Decimal(0))/20
 vr=d(c['v'])/avg; span=d(c['h'])-d(c['l']); body=abs(d(c['c'])-d(c['o']))/span if span else Decimal(0)
 long=d(c['c'])>h20 and d(c['c'])>d(c['o']) and vr>=Decimal('1.5') and body>=Decimal('.6') and (d(c['h'])-d(c['c']))/span<=Decimal('.25')
 short=d(c['c'])<l20 and d(c['c'])<d(c['o']) and vr>=Decimal('1.5') and body>=Decimal('.6') and (d(c['c'])-d(c['l']))/span<=Decimal('.25')
 pa='LONG CANDIDATE' if long else 'SHORT CANDIDATE' if short else 'NO SIGNAL'
 hi10=max(d(x['h']) for x in rows[-11:-1]);lo10=min(d(x['l']) for x in rows[-11:-1])
 smc='WATCH SWEEP HIGH' if d(c['h'])>hi10 and d(c['c'])<hi10 else 'WATCH SWEEP LOW' if d(c['l'])<lo10 and d(c['c'])>lo10 else 'NO SIGNAL'
 stamp=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
 p=data['research_proxy'];q=data['data_quality'];f=data['funding_snapshot'];oi=data['open_interest_snapshot']
 return f'''BTC D1 TRADING PLAN V2.2 | PAPER ONLY
BTC-USDT-SWAP | Nến {stamp} UTC đóng 07:00 Việt Nam ngày kế tiếp

1. NHẬN ĐỊNH THỊ TRƯỜNG
O {c['o']} | H {c['h']} | L {c['l']} | C {c['c']} USDT
Volume {c['v']} BTC | Volume/SMA20 {vr:.2f}x
Funding snapshot: {f.get('rate','N/A')} | OI snapshot: {oi.get('oi','N/A')} (không dùng làm trigger)
Data quality: {q['daily_count']} D1 + {q['intraday_15m_count']} nến 15m; volume cross-check {q['volume_crosscheck']}

2. CÁC VÙNG GIÁ QUAN TRỌNG
High 20D {h20} | Low 20D {l20}
High 10D {hi10} | Low 10D {lo10}
Proxy POC {p['proxy_poc']} | Proxy VAH {p['proxy_vah']} | Proxy VAL {p['proxy_val']}
CẢNH BÁO: Đây là proxy phân bổ volume 15m vào typical price, KHÔNG phải Market/Volume Profile thực.

3. BA KẾ HOẠCH
A. PRICE ACTION + VOLUME: {pa}
LONG khi close > {h20}; SHORT khi close < {l20}; volume >=1.5x SMA20, thân >=60%, close gần cực trị.
Entry: sau D1 xác nhận; SL ngoài nến; TP tham chiếu 2R/3R. Chưa tính size.
B. SMART MONEY CONCEPTS: {smc}
Theo dõi sweep 10D và chờ nến xác nhận đảo chiều D1. MSS/OB/FVG chưa xác minh đủ.
C. AUCTION MARKET THEORY: DATA INCOMPLETE
Proxy 15m chỉ để nghiên cứu, KHÔNG dùng kích hoạt failed auction.
Cần lịch sử giao dịch theo giá đầy đủ để tính POC/VAH/VAL thực.

4. QUYẾT ĐỊNH
PA: {pa} | SMC: {smc} | AMT: DATA INCOMPLETE
FINAL: WATCH / NO EXECUTABLE SIGNAL.

5. QUẢN TRỊ VỐN (PAPER)
Vốn giả định 350 USDT | risk 0.5%=1.75 USDT | RR ròng >=2.
Chưa có Entry/SL/TP, phí tài khoản, funding tương lai, margin và exposure đủ để xác minh position size.

6. KẾT LUẬN
Ưu tiên: chờ nến D1 xác nhận; không đặt lệnh.
Kịch bản thay thế: đợi breakout/sweep ngược hướng.
Vô hiệu: đóng nến phá ngược vùng xác nhận.
Quyết định: WAIT. Không đặt lệnh tự động.
Nguồn: OKX public 1Dutc, 15m, instruments, funding, OI. Rule V2.2.
'''

def send(text):
 token=os.environ['TELEGRAM_BOT_TOKEN']; chat=os.environ['TELEGRAM_CHAT_ID']; chunks=[];cur=''
 for line in text.splitlines(keepends=True):
  if len(cur)+len(line)>3500:
   if cur:chunks.append(cur)
   cur=''
  cur+=line
 if cur:chunks.append(cur)
 for part in chunks:
  r=requests.post('https://api.telegram.org/bot'+token+'/sendMessage',json={'chat_id':chat,'text':part},timeout=25)
  r.raise_for_status()
  if not r.json().get('ok'):raise RuntimeError('Telegram error')

def main():
 try:
  data=collect(); text=build(data)
  Path('data_quality.json').write_text(json.dumps({k:data[k] for k in ('instrument','last_closed_candle_start','data_quality','research_proxy','true_volume_profile')},indent=2,ensure_ascii=False),encoding='utf-8')
  Path('report.txt').write_text(text,encoding='utf-8')
  if os.getenv('DRY_RUN','true').lower()=='false':send(text)
 except DataError as e:
  # No Telegram signal on invalid data; preserve a diagnostic artifact.
  Path('data_quality.json').write_text(json.dumps({'status':'DATA_ERROR','reason':str(e)},ensure_ascii=False,indent=2),encoding='utf-8')
  raise
if __name__=='__main__':main()
