from datetime import datetime,timezone

def report(a):
 c=a['candle'];date=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
 def level(x):return f"{x['price']} ({x['distance_atr']:.2f} ATR; {x['source']})" if x else 'UNAVAILABLE'
 def items(strategy):
  xs=[x for x in a['setups'] if x['strategy']==strategy]
  return '\n'.join(f"{x['status']} {x['side']} {x['setup']}: {x['evidence']}; invalidation {x['invalidation']}" for x in xs) if xs else 'NO SIGNAL under programmed rules'
 return f"""BTC D1 V3 Alpha Advanced | Research only | {date} UTC | D1 close 07:00 VN
1. TONG QUAN
O {c['o']} H {c['h']} L {c['l']} C {c['c']} | RVOL {a['rvol']:.2f}x | ATR14 {a['atr14']:.2f} | {a['regime']}
2. MARKET STRUCTURE & LEVELS
External {a['external']} ({a['external_bos']}); internal {a['internal']} ({a['internal_bos']})
Support {level(a['support'])}; resistance {level(a['resistance'])}; location {a['location']}
3. QUANTITATIVE STRATEGIES
PA + Volume: {items('PA')}
SMC: {items('SMC')}
AMT: {a['amt_status']} (no verified True Volume Profile, no POC/VAH/VAL)
4. MARKET CONTEXT & SCENARIOS
Priority {a['priority']}
Primary {a['primary']}
Alternative {a['alternative']}
No Trade: {a['no_trade']}
5. RISK CONTROL
Paper capital 350 USDT; illustrative risk 0.5% = 1.75 USDT/trade; net RR target >=2, not validated.
No executable Entry/SL/TP, account sizing, funding, fees, slippage, liquidation checks or PASS.
6. CONCLUSION
{a['decision']}. No live orders. Hypotheses require out-of-sample backtesting.
"""
