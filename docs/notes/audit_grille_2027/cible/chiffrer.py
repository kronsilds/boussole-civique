"""Chiffre le passage de la grille cible en production, sans appel et sans rien écrire dans donnees/.
Compare deux voies : tout reclasser par le modèle, ou reprendre classement.csv ; puis compte les réponses aux questions des sujets à relire."""
import copy, csv, json, sys
from collections import Counter
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
sys.path.insert(0, str(RACINE))
import base_2027 as B
import modeles_2027 as M
import reponses_sujets_2027 as R
import sous_themes_2027 as S
from commun_2027 import blind_names

D = RACINE / 'donnees'
M.charger_env(RACINE)
modele, effort = M.modele('notation'), M.modele('effort_notation')
base, export, liste = B.lire_json(D / 'base_2027.json'), B.lire_json(D / 'donnees_interface_2027.json'), S.charger_liste(RACINE)
cible = {r['id']: r for r in csv.DictReader((ICI / 'classement.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';')}
grille = json.loads((ICI / 'grille.json').read_text(encoding='utf-8'))
print('Modèle', modele, effort)

# 1. Liste de production avec la grille cible : l'identifiant et l'indice des sujets existants sont gardés
anciens = {s['id']: s for s in liste['sous_themes']}
nouvelle = copy.deepcopy(liste)
nouvelle['sous_themes'] = [{**anciens.get(g['id'], {}), 'id': g['id'], 'theme': g['categorie'], **({} if g['etat'] == 'existant' else {'label': g['libelle'], 'titre': g['libelle']})} for g in grille]
noms, mesures = blind_names(base['candidates']), S.mesures_publiees(base, export)
items = [S.item(m, noms) for m in mesures]
print('Tout reclasser par le modèle', len(items), S.estimation(modele, effort, nouvelle, S.lots(items)))

cache = B.lire_json(D / 'cache_sous_themes_2027.json', {})
print('Piège : avec la nouvelle grille, « --appliquer » n’écrirait que', len(S.classement(mesures, noms, modele, effort, nouvelle, cache)), 'fiches sur', len(mesures))

# 2. Reprise directe : uid -> [sujet, empreinte du texte]
repris = {m['uid']: [cible[m['uid']]['sujet'] or None, S.empreinte_texte(m)] for m in mesures}
lus = B.lire_json(D / 'classement_sous_themes_2027.json')
print('Reprise directe', len(repris), 'fiches ; à classer ensuite', len(S.a_completer(base, repris, export)), '; aujourd’hui', len(S.a_completer(base, lus, export)))
print('Sujet changé', sum(repris[u][0] != (lus.get(u) or [None])[0] for u in repris))
prec = list(csv.DictReader((ICI.parent / 'repetitions/registre/precisions_a_appliquer.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))
print('Textes précisés', len(prec))

# 3. Réponses aux questions des sujets
lu = R.lire_tout(D, export)
avant = R.a_lire(export, lu)
apres = copy.deepcopy(export)
apres['sous_themes'] = [{'id': s['id'], 't': s['theme'], 'label': s.get('titre') or s['label']} for s in nouvelle['sous_themes']]
for p in apres['proposals']:
    p['st'] = cible[p['id']]['sujet']
manque = R.a_lire(apres, lu)
la = R.avec_contexte(lu, apres)
print('Réponses à lire avant', len(avant), R.estimation(R.lots(export, avant, la.noms), R.avec_contexte(lu, export), modele, effort))
for nom, rows in (('toutes', manque), ('sans reprises ni incluses', [r for r in manque if cible[r['id']]['role'] == 'compte'])):
    print('Réponses à lire après,', nom, len(rows), R.estimation(R.lots(apres, rows, la.noms), la, modele, effort), Counter(r['st'] for r in rows).most_common(8))
print('Sujets à question dont le libellé change', [s['id'] for s in nouvelle['sous_themes'] if s['id'] in lu.questions and s.get('titre', s['label']) != (anciens[s['id']].get('titre') or anciens[s['id']]['label'])])
