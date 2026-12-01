# Prova (1/12/2026): i prezzi Cardmarket di TCGdex si aggiornano? Confronto con la Price Guide di Cardmarket di oggi.
import json, urllib.request, time
ids = ['me06-001','me06-002','me06-003','me06-010','me06-034','me06-096','me06-097','sv08-029','sv08-031','sv08-161','me02.5-001','me02.5-011','me01-001','me01-050']
out = {'quando': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'tcgdex': [], 'pg': {}}
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'prova-gestionale'}), timeout=60)
    return r.status, dict(r.headers), r.read()
pids = set()
for lang in ['it', 'en']:
    for i in ids:
        try:
            st, h, b = get(f'https://api.tcgdex.net/v2/{lang}/cards/{i}')
            d = json.loads(b); cm = (d.get('pricing') or {}).get('cardmarket') or {}
            vv = [{'p': (v.get('thirdParty') or {}).get('cardmarket'), 'type': v.get('type'), 'upd': ((v.get('pricing') or {}).get('cardmarket') or {}).get('updated'),
                   'low': ((v.get('pricing') or {}).get('cardmarket') or {}).get('low'), 'trend': ((v.get('pricing') or {}).get('cardmarket') or {}).get('trend')} for v in (d.get('variants_detailed') or [])]
            out['tcgdex'].append({'lang': lang, 'id': i, 'status': st, 'cache': h.get('Cache-Control') or h.get('cache-control'), 'age': h.get('Age') or h.get('age'),
                'etag': h.get('ETag') or h.get('etag'), 'lastmod': h.get('Last-Modified') or h.get('last-modified'), 'cf': h.get('CF-Cache-Status') or h.get('cf-cache-status'),
                'idProduct': cm.get('idProduct'), 'updated': cm.get('updated'), 'low': cm.get('low'), 'trend': cm.get('trend'), 'avg1': cm.get('avg1'), 'avg7': cm.get('avg7'),
                'low_holo': cm.get('low-holo'), 'trend_holo': cm.get('trend-holo'), 'variants': vv})
            if cm.get('idProduct'): pids.add(int(cm['idProduct']))
            for v in vv:
                if v['p']: pids.add(int(v['p']))
        except Exception as e:
            out['tcgdex'].append({'lang': lang, 'id': i, 'errore': str(e)})
try:
    st, h, b = get('https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_6.json')
    pg = json.loads(b); out['pg']['createdAt'] = pg.get('createdAt'); out['pg']['n'] = len(pg.get('priceGuides', []))
    out['pg']['righe'] = {str(x['idProduct']): {k: x.get(k) for k in ['low', 'trend', 'avg1', 'avg7', 'low-holo', 'trend-holo']} for x in pg.get('priceGuides', []) if x.get('idProduct') in pids}
except Exception as e:
    out['pg']['errore'] = str(e)
json.dump(out, open('risultato.json', 'w'), indent=1, ensure_ascii=False)
