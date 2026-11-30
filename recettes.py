"""Compile les fiches recettes/*.txt en data/recettes.json et vérifie chaque recette.

Format d'une fiche (voir recettes/LISEZMOI.md) :

=== identifiant
nom: Nom de la recette
origine: Pays
repas: dejeuner, diner, souper
niveau: facile | moyen | complexe
temps: préparation + cuisson + attente   (en minutes)
portions: 4
equip: four, robot              (facultatif)
tags: restes, congel, avance    (facultatif)
desc: Une phrase.
- id_ingredient quantite | {1} tasse~ de texte affiché
- ?id_ingredient quantite | texte  (le ? = facultatif : garniture)
1. Étape avec [id_ingredient] ou [id_ingredient:½] pour insérer la quantité.
note: Conseil facultatif.

{n} : nombre ajusté aux portions. ~ : « s » au pluriel (2 et plus), ~x : « x ».
La quantité (après l'identifiant) est en unité de prix : g, ml ou unité.
"""
import json, os, re, sys, glob

D = os.path.dirname(os.path.abspath(__file__))
ING = {x[0]: x for x in json.load(open(os.path.join(D, 'data', 'ing.json'), encoding='utf-8'))}
REPAS = {'dejeuner', 'diner', 'souper'}
NIV = {'facile', 'moyen', 'complexe'}
EQUIP = {'four', 'micro', 'mijoteuse', 'friteuse', 'auto', 'bbq', 'robot'}
TAGS = {'restes', 'congel', 'avance'}
FR = {'½': .5, '⅓': 1 / 3, '⅔': 2 / 3, '¼': .25, '¾': .75}
TOK = re.compile(r'\[([a-z0-9_]+)(?::([^\]]+))?\]')


def num(s):
    m = re.fullmatch(r'(\d+)?([½⅓⅔¼¾])?', s)
    if m and (m.group(1) or m.group(2)):
        return int(m.group(1) or 0) + (FR[m.group(2)] if m.group(2) else 0)
    return float(s.replace(',', '.'))


def parse(path):
    out, cur, errs = [], None, []
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n').strip()
        where = f'{os.path.basename(path)}:{n}'
        if not line or line.startswith('#'):
            continue
        if line.startswith('==='):
            cur = {'id': line[3:].strip(), 'ing': [], 'etapes': [], '_w': where}
            out.append(cur)
            continue
        if cur is None:
            errs.append(f'{where} : ligne hors recette'); continue
        if line.startswith('- '):
            m = re.fullmatch(r'-\s+(\??)([a-z0-9_]+)\s+([\d.,]+)\s*\|\s*(.+)', line)
            if not m:
                errs.append(f'{where} : ingrédient mal formé : {line}'); continue
            cur['ing'].append([m.group(2), float(m.group(3).replace(',', '.')), m.group(4).strip(), 1 if m.group(1) else 0])
            continue
        m = re.fullmatch(r'(\d+)\.\s+(.+)', line)
        if m:
            cur['etapes'].append(m.group(2)); continue
        m = re.fullmatch(r'([a-z]+):\s*(.*)', line)
        if not m:
            errs.append(f'{where} : ligne inconnue : {line}'); continue
        k, v = m.group(1), m.group(2).strip()
        if k in ('nom', 'origine', 'desc', 'note', 'niveau'):
            cur[k] = v
        elif k == 'repas':
            cur['repas'] = [x.strip() for x in v.split(',') if x.strip()]
        elif k == 'temps':
            t = [int(x) for x in re.split(r'\s*\+\s*', v)]
            cur['prep'], cur['cuisson'] = t[0], t[1] if len(t) > 1 else 0
            if len(t) > 2 and t[2]:
                cur['attente'] = t[2]
        elif k == 'portions':
            cur['portions'] = int(v)
        elif k in ('equip', 'tags'):
            cur[k] = [x.strip() for x in v.split(',') if x.strip()]
        else:
            errs.append(f'{where} : champ inconnu « {k} »')
    return out, errs


def check(r):
    e, w = [], r['_w']
    for k in ('nom', 'origine', 'repas', 'niveau', 'prep', 'portions', 'desc'):
        if k not in r:
            e.append(f'{w} {r["id"]} : champ « {k} » manquant')
    if not set(r.get('repas', [])) <= REPAS or not r.get('repas'):
        e.append(f'{w} {r["id"]} : repas invalide {r.get("repas")}')
    if r.get('niveau') not in NIV:
        e.append(f'{w} {r["id"]} : niveau invalide')
    if not set(r.get('equip', [])) <= EQUIP:
        e.append(f'{w} {r["id"]} : équipement inconnu {r.get("equip")}')
    if not set(r.get('tags', [])) <= TAGS:
        e.append(f'{w} {r["id"]} : étiquette inconnue {r.get("tags")}')
    if len(r['etapes']) < 2:
        e.append(f'{w} {r["id"]} : moins de 2 étapes')
    ids = [i[0] for i in r['ing']]
    if len(set(ids)) != len(ids):
        e.append(f'{w} {r["id"]} : ingrédient en double')
    for i in r['ing']:
        if i[0] not in ING:
            e.append(f'{w} {r["id"]} : ingrédient inconnu « {i[0]} »')
        for x in re.findall(r'\{([^}]*)\}', i[2]):
            try:
                num(x)
            except ValueError:
                e.append(f'{w} {r["id"]} : nombre illisible {{{x}}}')
    used = set()
    for s in r['etapes']:
        for t, f in TOK.findall(s):
            if t not in ids:
                e.append(f'{w} {r["id"]} : [{t}] absent des ingrédients')
            used.add(t)
            if f:
                try:
                    num(f)
                except ValueError:
                    e.append(f'{w} {r["id"]} : fraction illisible [{t}:{f}]')
    for i in r['ing']:
        if i[0] not in used:
            e.append(f'{w} {r["id"]} : [{i[0]}] jamais utilisé dans les étapes')
    return e


def main():
    allr, errs = [], []
    for p in sorted(glob.glob(os.path.join(D, 'recettes', '*.txt'))):
        r, e = parse(p)
        allr += r; errs += e
    seen = set()
    for r in allr:
        if r['id'] in seen:
            errs.append(f'{r["_w"]} : identifiant en double {r["id"]}')
        seen.add(r['id'])
        errs += check(r)
    if errs:
        print('\n'.join(errs)); sys.exit(1)
    keys = ['id', 'nom', 'origine', 'repas', 'niveau', 'prep', 'cuisson', 'attente', 'portions', 'equip', 'tags', 'desc', 'ing', 'etapes', 'note']
    out = [{k: r[k] for k in keys if k in r and r[k] not in (None, [], '')} for r in allr]
    open(os.path.join(D, 'data', 'recettes.json'), 'w', encoding='utf-8').write(
        '[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n]\n')
    print(f'{len(out)} recettes compilées')


if __name__ == '__main__':
    main()
