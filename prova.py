# Prova (1/12/2026, 2): quanto sono affidabili i prezzi Cardmarket di TCGdex? Tutte le carte dei set SV e Mega Evoluzione.
import json, urllib.request, time, re, collections
from concurrent.futures import ThreadPoolExecutor
def get(u, tries=3):
    for t in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'prova-gestionale'}), timeout=60)
            return json.loads(r.read())
        except Exception as e:
            if t == tries - 1: return None
            time.sleep(2)
t0 = time.time()
sets = [s for s in (get('https://api.tcgdex.net/v2/it/sets') or []) if re.match(r'^(sv\d|me\d)', s['id'])]
pg = get('https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_6.json') or {}
PG = {x['idProduct']: x for x in pg.get('priceGuides', [])}
cards = []
for s in sets:
    S = get(f"https://api.tcgdex.net/v2/it/sets/{s['id']}") or {}
    for c in S.get('cards', []): cards.append((s['id'], S.get('name') or s.get('name'), c['id'], c.get('localId'), c.get('name')))
def card(x):
    d = get(f'https://api.tcgdex.net/v2/it/cards/{x[2]}') or {}
    cm = (d.get('pricing') or {}).get('cardmarket') or {}
    vd = d.get('variants_detailed') or []
    vids = [(v.get('thirdParty') or {}).get('cardmarket') for v in vd]
    base = next(((v.get('thirdParty') or {}).get('cardmarket') for v in vd if (v.get('thirdParty') or {}).get('cardmarket') and not v.get('foil') and not v.get('stamp') and str(v.get('type','')).lower() not in ('reverse',)), None)
    vprice = any(((v.get('pricing') or {}).get('cardmarket') or {}).get('idProduct') for v in vd)
    return {'set': x[0], 'sn': x[1], 'id': x[2], 'n': x[3], 'name': x[4], 'rar': d.get('rarity'), 'pid': cm.get('idProduct'), 'low': cm.get('low'), 'trend': cm.get('trend'),
            'base': base, 'vids': [v for v in vids if v], 'vprice': vprice}
with ThreadPoolExecutor(16) as ex: R = list(ex.map(card, cards))
per = collections.OrderedDict()
for s in sets:
    rs = [r for r in R if r['set'] == s['id']]
    if not rs: continue
    cnt = collections.Counter(r['pid'] for r in rs if r['pid'])
    shared = [r for r in rs if r['pid'] and cnt[r['pid']] > 1]
    noprice = [r for r in rs if not r['pid']]
    noids = [r for r in rs if not r['vids']]
    mism = [r for r in rs if r['pid'] and r['base'] and str(r['pid']) != str(r['base'])]
    # carte con prezzo condiviso: il prezzo è giusto solo per una delle due; quella "sbagliata" la stimo con la Price Guide del prodotto giusto (se TCGdex lo conosce)
    per[s['id']] = {'nome': rs[0]['sn'], 'carte': len(rs), 'senza_prezzo': len(noprice), 'senza_id_varianti': len(noids), 'prezzo_condiviso': len(shared),
                    'prezzo_di_altro_prodotto': len(mism), 'varianti_con_prezzo_proprio': sum(1 for r in rs if r['vprice']),
                    'esempi_condivisi': [f"{r['n']} {r['name']} ({r['rar']}) → {r['pid']} trend {r['trend']}" + (f" | prodotto giusto {r['base']} PG trend {PG.get(r['base'],{}).get('trend')}" if r['base'] and str(r['base']) != str(r['pid']) else '') for r in sorted(shared, key=lambda r: r['n'] or '')[:14]]}
out = {'quando': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'secondi': round(time.time() - t0), 'pg_createdAt': pg.get('createdAt'), 'set': per,
       'totale': {'carte': len(R), 'senza_prezzo': sum(1 for r in R if not r['pid']), 'prezzo_condiviso': sum(v['prezzo_condiviso'] for v in per.values()),
                  'prezzo_di_altro_prodotto': sum(v['prezzo_di_altro_prodotto'] for v in per.values()), 'senza_id_varianti': sum(1 for r in R if not r['vids'])}}
json.dump(out, open('risultato.json', 'w'), indent=1, ensure_ascii=False)
