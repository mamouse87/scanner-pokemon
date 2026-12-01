# Copia locale di TCGdex (set SV e Mega Evoluzione, carte in italiano) per provare il gestionale senza internet.
import json, urllib.request, time, re, os, tarfile, io
from concurrent.futures import ThreadPoolExecutor
def get(u):
    for t in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'prova-gestionale'}), timeout=60).read()
        except Exception:
            time.sleep(2)
    return None
files = {}
for lang in ['it', 'en']:
    b = get(f'https://api.tcgdex.net/v2/{lang}/sets'); files[f'{lang}/sets'] = b
ids = [s['id'] for s in json.loads(files['it/sets']) if (re.match(r'^(sv\d|me)', s['id']) or s['id'] in ('30th','30th-c','swsh12.5','swsh12.5gg','swsh10','swsh10.5','svp'))]
cards = []
for lang in ['it', 'en']:
    for i in ids:
        b = get(f'https://api.tcgdex.net/v2/{lang}/sets/{i}'); files[f'{lang}/sets/{i}'] = b
        if lang == 'it' and b: cards += [c['id'] for c in json.loads(b).get('cards', [])]
def card(cid): return (f'it/cards/{cid}', get(f'https://api.tcgdex.net/v2/it/cards/{cid}'))
with ThreadPoolExecutor(16) as ex:
    for k, b in ex.map(card, cards): files[k] = b
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode='w:gz') as tf:
    for k, b in files.items():
        if not b: continue
        ti = tarfile.TarInfo(k + '.json'); ti.size = len(b); tf.addfile(ti, io.BytesIO(b))
open('tcgdex-mirror.tgz', 'wb').write(buf.getvalue())
json.dump({'quando': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'file': len(files), 'mancanti': [k for k, b in files.items() if not b][:50], 'mb': round(len(buf.getvalue()) / 1e6, 1)}, open('risultato.json', 'w'), indent=1)
