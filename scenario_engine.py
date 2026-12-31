"""Context-led conditional plans; no invented executable orders."""

def scenarios(a):
    s=a['support'];r=a['resistance'];t=a['external'];rv=a['rvol'];loc=a['location'];setups=a['setups']
    def plan(side,kind,trigger,invalidation,evidence,status='WATCH'):
        return dict(side=side,setup=kind,trigger=trigger,invalidation=invalidation,evidence=evidence,status=status)
    long=[];short=[]
    if r:long.append(plan('LONG','BREAKOUT CONTINUATION',f'D1 closes above {r["price"]} with volume and structure confirmation',f'D1 closes back below {r["price"]}',f'Resistance {r["price"]}; RVOL {rv:.2f}x; external {t}'))
    if s:short.append(plan('SHORT','BREAKDOWN CONTINUATION',f'D1 closes below {s["price"]} with volume and structure confirmation',f'D1 closes back above {s["price"]}',f'Support {s["price"]}; RVOL {rv:.2f}x; external {t}'))
    if s:long.append(plan('LONG','SUPPORT REJECTION',f'D1 tests original support {s["price"]} and closes back above with bullish rejection',f'D1 closes below {s["price"]}',f'Original support; location {loc}'))
    if r:short.append(plan('SHORT','RESISTANCE REJECTION',f'D1 tests original resistance {r["price"]} and closes back below with bearish rejection',f'D1 closes above {r["price"]}',f'Original resistance; location {loc}'))
    if t=='HH/HL' and s:long.append(plan('LONG','PULLBACK CONTINUATION',f'Pullback to original support {s["price"]} followed by D1 bullish recovery',f'D1 closes below {s["price"]}',f'External {t}'))
    if t=='LH/LL' and r:short.append(plan('SHORT','PULLBACK CONTINUATION',f'Pullback to original resistance {r["price"]} followed by D1 bearish rejection',f'D1 closes above {r["price"]}',f'External {t}'))
    for x in setups:
        if x['setup'] in ('FAILED BREAKOUT','FAILED BREAKDOWN'):
            target=short if x['side']=='SHORT' else long
            target.insert(0,plan(x['side'],x['setup'],x['evidence'],x['invalidation'],'Confirmed candle condition under PA rule',x['status']))
    confirmed=[x for x in setups if x['status']=='CANDIDATE']
    sides={x['side'] for x in confirmed}
    reason='Cấu trúc và setup chưa xác nhận đồng thuận; chưa có Risk Engine.'
    priority='NEUTRAL WAIT';primary={'side':'WAIT','reason':reason,'status':'WAIT'}
    if len(sides)==1:
        side=next(iter(sides));priority=side+' TECHNICAL CANDIDATE'
        primary={'side':side,'reason':'Setup kỹ thuật đã đạt điều kiện định lượng, nhưng rủi ro chưa được kiểm tra.','status':'CANDIDATE / NOT EXECUTABLE'}
    elif t=='HH/HL' and loc!='NEAR RESISTANCE' and any(x['side']=='LONG' for x in setups):
        priority='LONG WATCH';primary={'side':'LONG','reason':'External HH/HL và có setup LONG đang theo dõi; chưa xác nhận.','status':'WATCH'}
    elif t=='LH/LL' and loc!='NEAR SUPPORT' and any(x['side']=='SHORT' for x in setups):
        priority='SHORT WATCH';primary={'side':'SHORT','reason':'External LH/LL và có setup SHORT đang theo dõi; chưa xác nhận.','status':'WATCH'}
    return dict(priority=priority,primary=primary,long=long,short=short,no_trade='WAIT nếu không có setup hợp lệ, bằng chứng mâu thuẫn hoặc dữ liệu/rủi ro chưa được xác minh.',decision='WAIT / NO EXECUTABLE SIGNAL')
