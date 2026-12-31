import argparse,json,os
from decimal import Decimal
from pathlib import Path
import requests
from data_engine import fetch
from engine import analyze
from scenario_engine import scenarios
from report_engine import report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--dry-run',choices=['true','false'],default='true');args=parser.parse_args()
    out=Path('output');out.mkdir(exist_ok=True)
    try:
        a=analyze(fetch());a['scenario']=scenarios(a);text=report(a)
        (out/'analysis.json').write_text(json.dumps(a,default=lambda x:str(x) if isinstance(x,Decimal) else None,ensure_ascii=False,indent=2),encoding='utf-8')
        (out/'report.txt').write_text(text,encoding='utf-8');print(text)
        if args.dry_run=='false':
            token=os.getenv('TELEGRAM_BOT_TOKEN');chat=os.getenv('TELEGRAM_CHAT_ID')
            if not token or not chat:raise RuntimeError('Missing Telegram secrets')
            for i in range(0,len(text),3500):
                r=requests.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':text[i:i+3500]},timeout=25);r.raise_for_status()
                if not r.json().get('ok'):raise RuntimeError('Telegram rejected message')
    except Exception as e:
        (out/'error.txt').write_text('DATA INCOMPLETE / WORKFLOW FAILED: '+str(e),encoding='utf-8');raise
if __name__=='__main__':main()
