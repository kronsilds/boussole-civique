"""Contrôle choix_*.txt contre liste.csv et la grille ; écrit sujets_proposes.csv quand tout est lu. Rien n'est appliqué au classement."""
import collections, csv, json
from pathlib import Path
ICI = Path(__file__).resolve().parent
grille = {s['id']: s for s in json.loads((ICI.parents[3] / 'donnees/sous_themes_2027.json').read_text(encoding='utf-8'))['sous_themes']}
L = list(csv.DictReader((ICI / 'liste.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))
nouveaux = {}
for l in (ICI / 'sujets_nouveaux.txt').read_text(encoding='utf-8').splitlines() if (ICI / 'sujets_nouveaux.txt').exists() else []:
    if l and l[0] == '+':
        i, cat, lib, etat = l.split('|')
        nouveaux[i] = (cat, lib, etat)
choix = {}
for f in sorted(ICI.glob('choix_*.txt')):
    for l in f.read_text(encoding='utf-8').splitlines():
        if not l or l[0] == '#':
            continue
        s, ns = l.split(':')
        assert s in '-!' or s in grille or s[0] == '+' and (s in nouveaux or not nouveaux), l
        for n in ns.split():
            assert n not in choix, (n, choix[n], s)
            choix[n] = s
reste = [int(r['n']) for r in L if r['n'] not in choix]
assert set(choix) <= {r['n'] for r in L}
c = collections.Counter(choix.values())
print(len(choix), 'lues, reste', len(reste), reste[:40], '| sans mesure', c['-'], '| mesure sans sujet', c['!'])
print({s: n for s, n in c.most_common() if s[0] == '+'})
if not reste and nouveaux:
    themes = {s['theme'] for s in grille.values()}
    assert all(v[0] in themes and (v[2] in ('validé', 'proposé') or v[2].split()[1] in grille) for v in nouveaux.values())
    bilan, qui, change = collections.Counter(), collections.defaultdict(set), 0
    with (ICI / 'sujets_proposes.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['id', 'ancien_theme', 'sujet_propose', 'categorie', 'etat', 'titre', 'description'])
        for r in L:
            s = choix[r['n']]
            if s in nouveaux and nouveaux[s][2].startswith('élargir '):
                s, etat = nouveaux[s][2].split()[1], 'sujet élargi'
                cat = grille[s]['theme']
            elif s in nouveaux:
                cat, etat = nouveaux[s][0], 'sujet nouveau ' + nouveaux[s][2]
            else:
                cat, etat = (grille[s]['theme'], 'sujet existant') if s in grille else ('', 'sans mesure' if s == '-' else 'mesure sans sujet adapté')
            bilan[etat] += 1
            qui[choix[r['n']]].add(r['id'].rsplit('-', 1)[0])
            change += bool(cat) and cat != r['ancien_theme']
            w.writerow([r['id'], r['ancien_theme'], '' if s in '-!' else s, cat, etat, r['titre'], r['description']])
    print(bilan, 'catégorie différente de l’ancien thème', change)
    for s in sorted(nouveaux, key=lambda s: -c[s]):
        print(s, c[s], 'propositions,', len(qui[s]), 'candidats |', nouveaux[s][2])
