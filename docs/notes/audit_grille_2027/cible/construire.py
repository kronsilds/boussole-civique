"""Réunit les décisions validées : grille cible (grille.json) et classement de toutes les propositions (classement.csv).
Rien n'est écrit dans donnees/ : la base, l'export et le classement en production ne changent pas."""
import collections, csv, json, re
from pathlib import Path

ICI = Path(__file__).resolve().parent
AUDIT = ICI.parent
DONNEES = ICI.parents[3] / 'donnees'
REG, SANS = AUDIT / 'repetitions/registre', AUDIT / 'sans_sujet'
lire = lambda p: list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))
F = {p['id']: p for p in json.loads((DONNEES / 'donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
base = json.loads((DONNEES / 'sous_themes_2027.json').read_text(encoding='utf-8'))['sous_themes']

grille = {s['id']: dict(id=s['id'], categorie=s['theme'], libelle=s.get('titre') or s['label'], etat='existant') for s in base}
for l in (SANS / 'sujets_nouveaux.txt').read_text(encoding='utf-8').splitlines():
    if l[:1] == '+':
        code, cat, lib, etat = l.split('|')
        if etat.startswith('élargir '):
            grille[etat.split()[1]].update(libelle=lib, etat='élargi')
        else:
            assert code[1:] not in grille, code
            grille[code[1:]] = dict(id=code[1:], categorie=cat, libelle=lib, etat='nouveau')

sujet = {u: (p.get('st') or '', 'classement existant' if p.get('st') else '') for u, p in F.items()}
for l in (REG / 'frontieres.txt').read_text(encoding='utf-8').splitlines():
    if l and l[0] != '#':
        u, avant, apres = l.split('|')
        assert sujet[u][0] == avant, l
        sujet[u] = (apres, 'frontière validée')
unite = {}
for g in lire(REG / 'sujets_registre.csv'):
    for m in g['membres'].split():
        unite[m] = g['reference']
        sujet[m] = (g['sujet_principal'].lstrip('+'), 'groupe : ' + g['origine'])
for r in lire(SANS / 'sujets_proposes.csv'):
    s, o = r['sujet_propose'].lstrip('+'), 'lecture des sans sujet'
    if r['etat'] == 'sans mesure':
        o = 'sans mesure'
    elif not s:
        o = 'mesure sans sujet adapté'
    for m in [u for u in F if unite.get(u, u) == r['id']]:
        sujet[m] = (s, o)
for r in lire(ICI / 'reclassements_valides.csv'):
    for m in [u for u in F if unite.get(u, u) == r['id']]:
        assert unite.get(m, m) != m or sujet[m][0] == r['sujet_actuel'], m
        sujet[m] = (r['sujet_propose'], 'reclassement validé')
for l in (ICI / 'cinq_sans_sujet.txt').read_text(encoding='utf-8').splitlines():
    if l[:1] == '+':
        code, avant, apres = l[1:].split('|')
        assert grille[code]['libelle'] == avant, l
        grille[code]['libelle'] = apres
    elif l and l[0] != '#':
        u, s, _, _ = l.split('|')
        assert not sujet[u][0] and unite.get(u, u) == u, l
        sujet[u] = (s, 'sujet élargi validé')
porteuse = {}
groupes = {g['groupe']: g['reference'] for g in lire(REG / 'groupes.csv')}
for r in lire(REG / 'rattachements.csv'):
    m = r['membres'].split()[0]
    porteuse[unite.get(m, m)] = ' '.join(groupes.get(p, p) for p in r['porteuses'].split())
assert all(not s or s in grille for s, _ in sujet.values()), {s for s, _ in sujet.values() if s and s not in grille}

(ICI / 'grille.json').write_text(json.dumps(sorted(grille.values(), key=lambda s: s['categorie']), ensure_ascii=False, indent=1), encoding='utf-8')
bilan = collections.Counter()
with (ICI / 'classement.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['id', 'sujet', 'categorie', 'origine', 'role', 'rattachee_a', 'ancien_sujet', 'ancien_theme', 'titre'])
    for u, p in F.items():
        s, o = sujet[u]
        ref = unite.get(u, u)
        role, vers = ('reprise', ref) if ref != u else ('incluse', porteuse[u]) if u in porteuse else ('sans mesure', '') if o == 'sans mesure' else ('compte', '')
        bilan[role] += 1
        bilan['compte, sans sujet'] += role == 'compte' and not s
        bilan['compte, catégorie différente de l’ancien thème'] += role == 'compte' and bool(s) and grille[s]['categorie'] != p['t']
        w.writerow([u, s, grille[s]['categorie'] if s else '', o, role, vers, p.get('st') or '', p['t'], p['title']])
print(len(grille), 'sujets', collections.Counter(s['etat'] for s in grille.values()))
for k, v in bilan.items():
    print(k, v)
