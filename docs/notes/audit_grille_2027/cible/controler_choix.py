"""Contrôle choix_a_revoir.txt et écrit reclassements_proposes.csv (avis à valider ; classement.csv n'est pas modifié)."""
import collections, csv, json
from pathlib import Path
ICI = Path(__file__).resolve().parent
if (ICI / 'reclassements_valides.csv').exists():
    raise SystemExit('Reclassements déjà validés et repris par construire.py : rien à refaire.')
lire = lambda n: list(csv.DictReader((ICI / n).read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))
F = {p['id']: p for p in json.loads((ICI.parents[3] / 'donnees/donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
C = {r['id']: r for r in lire('classement.csv')}
numero = {r['n']: r['id'] for r in lire('a_revoir.csv')}
grille = {s['id']: s for s in json.loads((ICI / 'grille.json').read_text(encoding='utf-8'))}
choix = {}
for l in (ICI / 'choix_a_revoir.txt').read_text(encoding='utf-8').splitlines():
    if l and l[0] != '#':
        s, ns = l.split('|')
        assert grille[s]['etat'] == 'nouveau', s
        for n in ns.split():
            u = numero.get(n, n)
            assert u not in choix and C[u]['role'] == 'compte' and C[u]['sujet'] != s, (n, u)
            choix[u] = s
with (ICI / 'reclassements_proposes.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['id', 'sujet_actuel', 'categorie_actuelle', 'sujet_propose', 'categorie_proposee', 'groupe', 'titre', 'description'])
    for u, s in sorted(choix.items(), key=lambda x: (x[1], x[0])):
        w.writerow([u, C[u]['sujet'], C[u]['categorie'], s, grille[s]['categorie'], 'oui' if C[u]['origine'].startswith('groupe') else '', F[u]['title'], F[u]['desc']])
print(len(numero), 'lues ;', len(choix), 'reclassements proposés, dont', sum(C[u]['origine'].startswith('groupe') for u in choix), 'groupes ;',
      sum(C[u]['categorie'] != grille[s]['categorie'] for u, s in choix.items()), 'changent de catégorie')
eff = collections.Counter(r['sujet'] for r in C.values() if r['role'] == 'compte')
for s, n in collections.Counter(choix.values()).most_common():
    print(f"| {grille[s]['libelle']} | {eff[s]} | {n} | {eff[s] + n} |")
