"""Ajoute à la base les précisions validées : une version « precisee » par fiche de référence (textes_precises.txt).

    python -B docs/notes/audit_grille_2027/cible/appliquer_precisions.py --base BASE.json [--ecrire]

Sans --ecrire : montre les textes, n'écrit rien. Aucun appel. Les anciennes versions et les sources restent dans la base ; les
notes sont inchangées jusqu'à la relecture. Le document qui apporte la précision est celui des fiches de `precision.fiches`,
rattachées à la référence. Relancer ne fait rien : une fiche déjà précisée est passée."""
import argparse, csv, sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
sys.path.insert(0, str(RACINE))
import base_2027 as B

ap = argparse.ArgumentParser()
ap.add_argument('--base', type=Path, required=True)
ap.add_argument('--ecrire', action='store_true')
args = ap.parse_args()
base = B.lire_json(args.base)
mesures = {m['uid']: m for m in base['mesures']}
validees = {r['reference']: r for r in csv.DictReader((ICI.parent / 'repetitions/registre/precisions_a_appliquer.csv').read_text(encoding='utf-8-sig')
                                                      .splitlines(keepends=True), delimiter=';')}
date, faites = B.maintenant(), 0
for ligne in (ICI / 'textes_precises.txt').read_text(encoding='utf-8').splitlines():
    if not ligne or ligne.startswith('#'):
        continue
    uid, avant, apres = ligne.split('|')
    m, r = mesures[uid], validees[uid]
    v = m['versions'][-1]
    if v.get('precision'):
        continue
    texte = v['description']
    assert texte == r['description'], ('texte changé depuis la validation', uid)
    assert not any(f['motif'] in B.BLOQUANTS for f in m.get('file') or []), ('version en attente de validation', uid)
    if '’' in texte and "'" not in texte:
        avant, apres = avant.replace("'", '’'), apres.replace("'", '’')
    if avant == '+':
        nouveau = texte.rstrip('.') + ('' if apres[0] == ',' else '.') + apres
    else:
        assert texte.count(avant) == 1, (uid, avant)
        nouveau = texte.replace(avant, apres)
    m['versions'].append({'n': len(m['versions']) + 1, 'date': date, 'title': v['title'], 'description': nouveau,
                          'empreinte': B.empreinte(v['title'], nouveau), 'sources': list(v['sources']), 'nature': 'precisee',
                          'complete': v['empreinte'], 'precision': {'fiches': r['fiches_sources'].split(), 'validee_le': '2026-12-22'}})
    m['proposition'] = {**m['proposition'], 'description': nouveau}
    m['a_annoter'] = True
    faites += 1
    if not args.ecrire:
        print(f'{uid} : {nouveau}')
print(faites, 'fiches précisées' + ('' if args.ecrire else ' (essai, rien d’écrit)'))
if args.ecrire and faites:
    B.ecrire_json(args.base, base)
