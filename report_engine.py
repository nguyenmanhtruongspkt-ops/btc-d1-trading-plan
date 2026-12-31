from datetime import datetime,timezone

def report(a):
    c=a['candle'];date=datetime.fromtimestamp(c['ts']/1000,timezone.utc).strftime('%d/%m/%Y')
    def level(x):return f"{x['price']} ({x['kind']}, {x['distance_atr']:.2f} ATR, {x['source']})" if x else 'UNAVAILABLE'
    def setups(name):
        items=[x for x in a['setups'] if x['strategy']==name]
        return '\n'.join(f"{x['status']} {x['side']} {x['setup']}: {x['evidence']}; invalidation {x['invalidation']}" for x in items) if items else 'NO SIGNAL under programmed rules'
    return f'''BTC D1 V3.0 Alpha Advanced RC1 | {date} UTC | 07:00 VN | PAPER RESEARCH
1. TỔNG QUAN
O {c['o']} H {c['h']} L {c['l']} C {c['c']} | RVOL {a['rvol']:.2f}x | ATR14 {a['atr14']:.2f} | {a['regime']}
2. MARKET STRUCTURE & LEVELS
External {a['external']} ({a['external_bos']}); internal {a['internal']} ({a['internal_bos']})
Support {level(a['support'])}; Resistance {level(a['resistance'])}; Location {a['location']}
Unconfirmed role reversals: {len(a['pending_role_reversal'])}; these are excluded from support/resistance signals.
3. QUANTITATIVE STRATEGIES
PA + Volume: {setups('PA')}
SMC: {setups('SMC')}
AMT: {a['amt_status']} (no verified trade archive; no POC/VAH/VAL)
4. MARKET CONTEXT & SCENARIOS
Priority {a['priority']}; Primary {a['primary']}
LONG scenario: {a['long_scenario']}
SHORT scenario: {a['short_scenario']}
Alternative: {a['alternative']}
No Trade: {a['no_trade']}
5. RISK CONTROL
Illustrative capital 350 USDT; risk 0.5% = 1.75 USDT/trade; minimum net RR target 2 (not validated).
No executable Entry/SL/TP, cost-adjusted RR, position sizing or PASS.
6. CONCLUSION
{a['decision']}. No live orders. Backtesting still required.
'''
