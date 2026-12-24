"""Paires d'un même candidat, proches par le sens, absentes de ../paires.csv et de ../complement/paires.csv : ce qui n'a été soumis à aucune lecture.
Index local déjà calculé, aucun appel. Écrit hors_niveaux.csv s'il en reste. Un score proche n'est pas une répétition : ces paires restent à lire."""
import collections, csv, json
from pathlib import Path

import numpy as np

ICI = Path(__file__).resolve().parent
DONNEES = ICI.parents[4] / 'donnees'
SEUIL = 0.75
fiche = {p['id']: p for p in json.loads((DONNEES / 'donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
uids = json.loads((DONNEES / 'recherche_sens_2027.json').read_text(encoding='utf-8'))['uids']
vecteurs = np.load(DONNEES / 'recherche_sens_2027.npy')
assert len(uids) == len(vecteurs) and set(uids) == set(fiche)


def lire(p):
    return list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))


vues = {frozenset((r['a'], r['b'])) for f in ('paires.csv', 'complement/paires.csv') for r in lire(ICI.parent / f)}
groupe = {m: r['groupe'] for r in lire(ICI / 'groupes.csv') for m in r['membres'].split()}
par = collections.defaultdict(list)
for i, u in enumerate(uids):
    par[fiche[u]['c']].append(i)
lignes = []
for c, ix in par.items():
    m = vecteurs[ix].astype(np.float32)
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    k = m @ m.T
    for x, y in zip(*np.where(np.triu(k, 1) >= SEUIL)):
        a, b = sorted((uids[ix[x]], uids[ix[y]]))
        if frozenset((a, b)) in vues or (a in groupe and groupe[a] == groupe.get(b)):
            continue
        A, B = fiche[a], fiche[b]
        lignes.append(dict(cos=f'{k[x, y]:.6f}', candidat=c, meme_url=int(A['url'] == B['url']), a=a, b=b, groupe_a=groupe.get(a, ''), groupe_b=groupe.get(b, ''),
                           titre_a=A['title'], titre_b=B['title'], description_a=A['desc'], description_b=B['desc']))
lignes.sort(key=lambda r: (-float(r['cos']), r['a'], r['b']))
(ICI / 'hors_niveaux.csv').unlink(missing_ok=True)
if not lignes:
    raise SystemExit('Aucune paire non lue au-dessus du seuil')
with (ICI / 'hors_niveaux.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=';')
    w.writeheader()
    w.writerows(lignes)
print(len(lignes), collections.Counter(('0,80 et plus' if float(r['cos']) >= .8 else '0,75 à 0,80', 'même adresse' if r['meme_url'] else 'adresses différentes') for r in lignes))
