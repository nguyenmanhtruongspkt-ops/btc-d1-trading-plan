from datetime import datetime,timezone

def report(a):
    c=a['candle'];date=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
    def level(x):return f"{x['price']:,.2f} USDT ({x['kind']}, {x['distance_atr']:.2f} ATR; {x['source']})" if x else 'Chưa xác định'
    def setups(key):
        xs=[x for x in a['setups'] if x['strategy']==key]
        return '\n'.join(f"• {x['status']} {x['side']} {x['setup']}: {x['evidence']}. Vô hiệu: {x['invalidation']}." for x in xs) if xs else '• NO SIGNAL theo các quy tắc hiện tại.'
    def plans(xs):
        if not xs:return '• Chưa có vùng D1 hợp lệ để lập kịch bản.'
        return '\n'.join(f"• {x['setup']} [{x['status']}]\n  Kích hoạt: {x['trigger']}\n  Vô hiệu: {x['invalidation']}\n  Bằng chứng: {x['evidence']}" for x in xs)
    sc=a['scenario'];pr=sc['primary']
    return f'''BTC D1 V3.0 ALPHA STABLE | PAPER TRADING
Nến UTC {date} | Đóng lúc 07:00 giờ Việt Nam

1. TỔNG QUAN THỊ TRƯỜNG
O {c['o']:,.2f} | H {c['h']:,.2f} | L {c['l']:,.2f} | C {c['c']:,.2f} USDT
RVOL {a['rvol']:.2f}x | ATR14 {a['atr14']:,.2f} | {a['regime']}

2. MARKET STRUCTURE & DYNAMIC LEVELS
External: {a['external']} ({a['external_bos']}); Internal: {a['internal']} ({a['internal_bos']})
Hỗ trợ: {level(a['support'])}
Kháng cự: {level(a['resistance'])}
Vị trí giá: {a['location']}
Các pivot chưa xác nhận chuyển vai trò: {len(a['pending_role_reversal'])}. Không dùng làm vùng hỗ trợ/kháng cự mới.

3. PHÂN TÍCH ĐỊNH LƯỢNG
Price Action + Volume:
{setups('PA')}
Smart Money Concepts:
{setups('SMC')}
Auction Market Theory: {a['amt_status']}. Chưa có archive True Volume Profile được xác minh; không tính POC/VAH/VAL giả.

4. MARKET CONTEXT & KỊCH BẢN
Ưu tiên: {sc['priority']} [{pr['status']}]
Lý do: {pr['reason']}
Kịch bản LONG:
{plans(sc['long'])}
Kịch bản SHORT:
{plans(sc['short'])}
Đứng ngoài: {sc['no_trade']}

5. QUẢN TRỊ RỦI RO
Vốn mô phỏng 350 USDT; rủi ro giả định 0,5% = 1,75 USDT/lệnh; RR ròng mục tiêu tối thiểu 2:1 (chưa kiểm tra).
Chưa có Entry/SL/TP được duyệt, position sizing, phí, funding, slippage, margin và kiểm tra thanh lý. Không có PASS.

6. KẾT LUẬN
{sc['decision']}. Chỉ phục vụ nghiên cứu/paper trading; không đặt lệnh thực tế.
'''
