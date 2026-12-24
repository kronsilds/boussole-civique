"""Écrit, dans un dossier à part, les trois fichiers que la production lira : grille, classement et rôles.

    python -B docs/notes/audit_grille_2027/cible/preparer_production.py --base donnees/base_2027.json --sortie DOSSIER

Aucun appel. Refuse d'écrire dans donnees/ : la mise en place demande un accord. Les empreintes sont celles de la base
donnée : ajouter les 38 précisions à cette base avant de lancer ce script."""
import argparse, copy, csv, json, sys
from collections import Counter
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
sys.path.insert(0, str(RACINE))
import base_2027 as B
import roles_2027 as RO
import sous_themes_2027 as S

ap = argparse.ArgumentParser()
ap.add_argument('--base', type=Path, default=RACINE / 'donnees/base_2027.json')
ap.add_argument('--sortie', type=Path, required=True)
args = ap.parse_args()
assert args.sortie.resolve() != (RACINE / 'donnees').resolve(), 'écriture dans donnees/ refusée'
args.sortie.mkdir(parents=True, exist_ok=True)

lire = lambda p: list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))
cible = {r['id']: r for r in lire(ICI / 'classement.csv')}
mesures = {m['uid']: m for m in B.lire_json(args.base)['mesures']}
assert set(cible) <= set(mesures), 'fiche inconnue de la base'
empreinte = {u: S.empreinte_texte(mesures[u]) for u in cible}

liste = copy.deepcopy(S.charger_liste(RACINE))
anciens = {s['id']: s for s in liste['sous_themes']}
liste['sous_themes'] = [{**anciens.get(g['id'], {}), 'id': g['id'], 'theme': g['categorie'], **({} if g['etat'] == 'existant' else {'label': g['libelle'], 'titre': g['libelle']})}
                        for g in json.loads((ICI / 'grille.json').read_text(encoding='utf-8'))]
liste['corrections'] = {u: s for u, s in (liste.get('corrections') or {}).items() if u in cible and cible[u]['sujet'] == s}  # le classement validé l'emporte
roles = {}
for u, r in cible.items():
    if r['role'] != 'compte':
        vers = r['rattachee_a'].split()
        roles[u] = dict(role=r['role'].replace(' ', '_'), vers=vers, textes={x: empreinte[x] for x in (u, *vers)})
for nom, contenu in (('sous_themes_2027.json', liste), ('classement_sous_themes_2027.json', {u: [r['sujet'] or None, empreinte[u]] for u, r in cible.items()}),
                     (RO.FICHIER, dict(format=1, decision='Relectures validées par l’utilisateur le 2026-12-22 (docs/notes/audit_grille_2027).', roles=roles))):
    (args.sortie / nom).write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding='utf-8')
RO.charger(args.sortie)
print(len(liste['sous_themes']), 'sujets,', len(cible), 'fiches,', dict(Counter(r['role'] for r in roles.values())))
