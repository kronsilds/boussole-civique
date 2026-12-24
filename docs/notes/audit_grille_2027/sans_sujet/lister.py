"""Fige la liste des propositions qui pèsent et n'ont pas de sujet (liste.csv). L'ancien thème ne sert qu'à ordonner la lecture."""
import csv, json
from pathlib import Path
ICI = Path(__file__).resolve().parent
REG = ICI.parent / 'repetitions/registre'
lire = lambda f: list(csv.DictReader((REG / f).read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))
F = {p['id']: p for p in json.loads((ICI.parents[3] / 'donnees/donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
sujet = {u: p.get('st') or '' for u, p in F.items()}
unite = {}
for g in lire('sujets_registre.csv'):
    for m in g['membres'].split():
        unite[m], sujet[m] = g['reference'], g['sujet_principal']
inclus = {unite.get(r['membres'].split()[0], r['membres'].split()[0]) for r in lire('rattachements.csv')}
ordre = list(dict.fromkeys(json.loads((ICI.parents[3] / 'donnees/themes_2027.json').read_text(encoding='utf-8')) and [
    'economie', 'fiscalite', 'emploi', 'retraites', 'energie', 'ecologie', 'agriculture', 'logement', 'sante', 'education', 'securite', 'immigration', 'institutions', 'europe', 'international', 'numerique', 'culture', 'outre_mer', 'services_publics', 'famille']))
L = sorted((u for u in {unite.get(u, u) for u in F} - inclus if not sujet[u]), key=lambda u: (ordre.index(F[u]['t']), u))
with (ICI / 'liste.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['n', 'id', 'ancien_theme', 'titre', 'description'])
    w.writerows([n, u, F[u]['t'], F[u]['title'], F[u]['desc']] for n, u in enumerate(L, 1))
