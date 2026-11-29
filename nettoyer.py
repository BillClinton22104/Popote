"""Popote — nettoyage d'un relevé de prix.
Entrée : data/ing.json (règles) + data/<magasin>.json (relevé brut du collecteur)
Sortie : data/releve.json (format lu par l'app)
Règles : ré-applique les filtres à jour, écarte les produits vendus au poids sans poids connu,
corrige les prix unitaires incohérents à partir du format écrit dans le nom du produit."""
import json, re, unicodedata, sys, os

D = os.path.join(os.path.dirname(__file__), 'data')
ING = json.load(open(os.path.join(D, 'ing.json'), encoding='utf-8'))
MAG = [
    ('maxi', 'Maxi', 'Sherbrooke Grandes-Fourches', '150, rue des Grandes-Fourches'),
    ('superc', 'Super C', 'Sherbrooke Portland', 'boul. Portland'),
    ('walmart', 'Walmart', 'Sherbrooke', 'Supercentre'),
]

def N(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return s.replace('œ', 'oe').replace('Œ', 'oe').lower().replace('’', "'").replace(' ', ' ')

QTY = re.compile(r'(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|lb|lbs|livres?|oz)\b')
CNT = re.compile(r'(?:\b(\d+)\s*(?:oeufs|un\.?|ea|unites?)\b|paq\.? de (\d+)|paquet de (\d+))')
TOGRAM = {'kg': ('g', 1000), 'g': ('g', 1), 'ml': ('ml', 1), 'l': ('ml', 1000), 'lb': ('g', 453.6),
          'lbs': ('g', 453.6), 'livre': ('g', 453.6), 'livres': ('g', 453.6), 'oz': ('g', 28.35)}

def qty_of(text):
    """Quantité (base, valeur) écrite dans un texte : '4 l' -> ('ml', 4000), '30 ea' -> ('u', 30)."""
    t = N(text)
    m = list(QTY.finditer(t))
    if m:
        v, u = m[-1].group(1), m[-1].group(2)
        b, f = TOGRAM[u]
        return b, float(v.replace(',', '.')) * f
    c = CNT.search(t)
    if c:
        return 'u', float(next(g for g in c.groups() if g))
    return None

def fmt_qty(b, q):
    if b == 'u':
        return f"{round(q)} un."
    if q >= 1000:
        v = f"{q/1000:.2f}".rstrip('0').rstrip('.').replace('.', ',')
        return f"{v} {'kg' if b == 'g' else 'L'}"
    return f"{round(q)} {b}"

def clean(c, I):
    t, s, p, r, u, b = c[0], c[1], c[2], c[3], c[4], c[5]
    e = c[6] if len(c) > 6 else None
    txt = N(t + ' ' + s)
    if not re.search(I[4], txt) or (I[5] and re.search(I[5], txt)):
        return None
    w = False
    # un « prix régulier » plus bas que le prix, ou beaucoup plus haut (prix au kilo affiché par erreur), est écarté
    if r and (r <= p or r > 2.5 * p or re.search(r'≈|barquette|moyenne|paquet|individuellement', N(s))):
        r = None; e = None
    if re.fullmatch(r'\d+', s or ''):          # Maxi : produit au poids sans poids connu
        return {'t': t.strip(), 's': 'vendu au poids', 'p': p, 'r': r, 'u': None, 'b': None, 'e': e, 'w': True}
    q = qty_of(s) if s and not s.startswith('≈') else None
    q = q or qty_of(t)
    if u and b and q and q[0] == b and q[1] > 0:
        implied = p / u * (1 if b == 'u' else 100)
        if implied / q[1] > 3 or implied / q[1] < 1/3:   # prix unitaire incohérent
            u = round(p / q[1] * (1 if b == 'u' else 100), 4)
            s = fmt_qty(*q)
    elif not u and q:
        b = q[0]; u = round(p / q[1] * (1 if b == 'u' else 100), 4); s = s or fmt_qty(*q)
    elif not u and re.search(r'vendue? (individuellement|en botte)|emballage individuel|\b1 ea\b', txt):
        b = 'u'; u = p; s = "à l'unité"
    elif not u and I[6] == 'u':
        b = 'u'; u = p; s = s or "à l'unité"
    if s and s.startswith('≈') and u and b:
        implied = p / u * (1 if b == 'u' else 100)
        if implied > 25000 and b != 'u':     # format impossible : on ne garde pas le prix unitaire
            u = None; b = None; s = ''
    s = re.sub(r'\bea\b', 'un.', s or '')
    return {'t': re.sub(r'\s+', ' ', t).strip(), 's': re.sub(r'(\d)\.(\d)', r'\1,\2', s or ''),
            'p': p, 'r': r, 'u': u, 'b': b, 'e': e, 'w': w}

def best(cands, base):
    pool = [c for c in cands if c['u'] and c['b'] == base] or [c for c in cands if c['u']] or cands
    return sorted(pool, key=lambda c: (c['u'] if c['u'] else 9e9, c['p']))

# Date du relevé et date des prix de chaque épicerie (une épicerie bloquée garde la date de ses derniers prix)
from datetime import datetime
from zoneinfo import ZoneInfo
AUJ = datetime.now(ZoneInfo('America/Toronto')).date().isoformat()
META = json.load(open(os.path.join(D, 'meta.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'meta.json')) else {}
try:
    PREC = {m['id']: m.get('maj') for m in json.load(open(os.path.join(D, 'releve.json'), encoding='utf-8'))['magasins']}
except Exception:
    PREC = {}
def maj(mid):
    x = (META.get('magasins') or {}).get(mid) or {}
    if x.get('releves'):
        return META.get('date') or AUJ
    return PREC.get(mid) or '2026-11-29'
out = {'date': META.get('date') or AUJ, 'ville': 'Sherbrooke',
       'magasins': [{'id': m[0], 'nom': m[1], 'succ': m[2], 'maj': maj(m[0])} for m in MAG],
       'ing': [[I[0], I[1], I[2], I[6]] for I in ING], 'prix': {}}
stats = {}
for mid, *_ in MAG:
    f = os.path.join(D, mid + '.json')
    raw = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    st = stats.setdefault(mid, {'trouve': 0, 'vide': 0, 'non_releve': 0})
    for I in ING:
        v = raw.get(I[0])
        cell = out['prix'].setdefault(I[0], {})
        if v is None or isinstance(v, str):
            cell[mid] = None; st['non_releve'] += 1; continue
        cs = [x for x in (clean(c, I) for c in v[1]) if x]
        cs = best(cs, I[3 + 3] if False else I[6])
        if not cs:
            cell[mid] = []; st['vide'] += 1; continue
        cell[mid] = [[c['t'][:70], c['s'], c['p'], c['r'], c['u'], c['b'], c['e'], 1 if c['w'] else 0] for c in cs[:2]]
        st['trouve'] += 1
json.dump(out, open(os.path.join(D, 'releve.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(stats, ensure_ascii=False))
