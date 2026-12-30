"""Strict volume-at-price from actual OKX BTC-USDT-SWAP trade records.
Input CSV: ts_ms,trade_id,price,size_contracts. Never infer trades from candles.
"""
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal, ROUND_FLOOR
from pathlib import Path

DAY = 86400000
D = Decimal

class ProfileError(Exception):
    pass


def build_profile(csv_path, manifest_path, start, end, contract_value, tick, daily, bin_width=D('10')):
    """Fail closed on missing provenance, incomplete days or daily volume mismatch.

    The manifest is an operator/provider assertion of complete exchange trades, not
    independent proof of completeness. Cross-check against OKX daily base volume.
    """
    path = Path(csv_path)
    manifest = Path(manifest_path)
    if not path.is_file() or not manifest.is_file():
        raise ProfileError('DATA INCOMPLETE: missing trade CSV or manifest')
    m = json.loads(manifest.read_text(encoding='utf-8'))
    required = (m.get('exchange') == 'OKX' and m.get('instrument') == 'BTC-USDT-SWAP'
                and m.get('record_type') == 'exchange_trades' and m.get('complete') is True
                and m.get('size_unit') == 'contracts' and m.get('source_url')
                and int(m.get('start_ms', -1)) <= start and int(m.get('end_ms', -1)) >= end)
    if not required:
        raise ProfileError('DATA INCOMPLETE: invalid provenance/coverage manifest')
    digest = hashlib.sha256()
    with path.open('rb') as raw_file:
        for block in iter(lambda: raw_file.read(1024*1024), b''):
            digest.update(block)
    sha = digest.hexdigest()
    if sha != m.get('sha256'):
        raise ProfileError('DATA INCOMPLETE: SHA256 mismatch')
    if end-start != 20*DAY or start % DAY or end % DAY:
        raise ProfileError('Invalid UTC 20-day window')
    unit = D(str(contract_value)); tick = D(str(tick)); width = D(str(bin_width))
    if unit <= 0 or tick <= 0 or width <= 0 or width % tick:
        raise ProfileError('Invalid contract units or bin width')
    volume = defaultdict(lambda: D(0)); byday = defaultdict(lambda: D(0))
    seen = set(); count = 0; last_ts = -1
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not {'ts_ms','trade_id','price','size_contracts'} <= set(reader.fieldnames or []):
            raise ProfileError('Missing trade CSV columns')
        for row in reader:
            ts = int(row['ts_ms']); ident = row['trade_id'].strip()
            if not start <= ts < end or not ident:
                raise ProfileError('Trade outside window or missing ID')
            if ts < last_ts:
                raise ProfileError('Trades not chronological')
            last_ts = ts
            if ident in seen:
                raise ProfileError('Duplicate trade ID')
            seen.add(ident)
            price, contracts = D(row['price']), D(row['size_contracts'])
            if price <= 0 or contracts <= 0 or price % tick:
                raise ProfileError('Invalid price/size/tick')
            base = contracts * unit
            bucket = (price / width).to_integral_value(rounding=ROUND_FLOOR)*width
            volume[bucket] += base
            byday[ts//DAY] += base
            count += 1
    if count == 0 or set(byday) != set(range(start//DAY, end//DAY)):
        raise ProfileError('DATA INCOMPLETE: missing trade days')
    expected = {int(x['ts'])//DAY: D(str(x['v'])) for x in daily if start <= int(x['ts']) < end}
    if set(expected) != set(byday):
        raise ProfileError('DATA INCOMPLETE: daily reference coverage')
    deviations = {day: abs(byday[day]-expected[day])/expected[day] for day in expected}
    if any(v > D('.005') for v in deviations.values()):
        raise ProfileError('DATA INCOMPLETE: daily traded base volume differs from OKX D1 >0.5%')
    # Fill zero-volume price bins so value-area expansion remains price-contiguous.
    low, high = min(volume), max(volume)
    n = int((high-low)/width)+1
    if n > 100000:
        raise ProfileError('Too many profile bins')
    bins = [low+i*width for i in range(n)]
    poc_i = max(range(n), key=lambda i: (volume[bins[i]], -i))
    left = right = poc_i
    total = sum(volume.values(), D(0)); covered = volume[bins[poc_i]]
    while covered/total < D('.70') and (left > 0 or right < n-1):
        lv = volume[bins[left-1]] if left > 0 else D(-1)
        rv = volume[bins[right+1]] if right < n-1 else D(-1)
        if rv > lv:
            right += 1; covered += volume[bins[right]]
        else:
            left -= 1; covered += volume[bins[left]]
    return {'status':'VERIFIED_AGAINST_D1', 'poc':str(bins[poc_i]),
            'vah':str(bins[right]+width), 'val':str(bins[left]),
            'coverage':str(covered/total), 'trades':count, 'sha256':sha,
            'source_url':m['source_url'], 'window_start':start, 'window_end':end,
            'max_daily_volume_error':str(max(deviations.values())),
            'bin_width':str(width), 'caveat':'Completeness additionally relies on archive provenance and provider assertion'}
