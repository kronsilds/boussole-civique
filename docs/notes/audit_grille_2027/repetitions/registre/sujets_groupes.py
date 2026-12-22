"""Contrôle sujets_proposes.txt contre le registre et la grille, et frontieres.txt, écrit sujets_groupes.csv, sujets_inclusions.csv et sujets_registre.csv (un sujet principal par groupe). Rien n'est appliqué au classement."""
import collections, csv, json
from pathlib import Path

ICI = Path(__file__).resolve().parent
DONNEES = ICI.parents[4] / 'donnees'
lire = lambda f: list(csv.DictReader((ICI / f).read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'))


def ecrire(nom, lignes):
    with (ICI / nom).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=';')
        w.writeheader()
        w.writerows(lignes)


fiches = {p['id']: p for p in json.loads((DONNEES / 'donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
grille = {s['id']: s for s in json.loads((DONNEES / 'sous_themes_2027.json').read_text(encoding='utf-8'))['sous_themes']}
NOUVEAUX = {'+impot-revenu': 'fiscalite', '+emploi-seniors': 'emploi', '+gratuite-ecole': 'education', '+sport-loisirs': 'famille'}
categorie = lambda s: NOUVEAUX.get(s) or (grille[s]['theme'] if s in grille else '')
groupes = lire('groupes.csv')
a_trancher = {g['reference']: g for g in groupes if g['sujet_a_trancher'] == '1'}
props = {}
for l in (ICI / 'sujets_proposes.txt').read_text(encoding='utf-8').splitlines():
    if l and l[0] != '#':
        ref, sujet, cert, sec, motif = l.split('|')
        assert ref in a_trancher and ref not in props, ref
        assert sujet == '-' or sujet in grille or sujet in NOUVEAUX, l
        assert not sec or sec in grille and sec != sujet, l
        props[ref] = (sujet, cert, sec, motif)
assert set(props) == set(a_trancher), set(a_trancher) - set(props)
sortie = []
for ref, g in a_trancher.items():
    sujet, cert, sec, motif = props[ref]
    sortie.append(dict(reference=ref, candidat=g['candidat'], visible=g['visible'], titre=fiches[ref]['title'], membres=g['membres'], sujets_actuels=g['sujets_actuels'], sujet_propose=sujet,
                       categorie=categorie(sujet), secondaire=sec, certitude=cert, motif=motif, rattache_a=g['rattache_a']))
ecrire('sujets_groupes.csv', sortie)
print(len(props), 'groupes', collections.Counter(p[1] for p in props.values()), 'nouveau sujet', sum(p[0][0] == '+' for p in props.values()), 'aucun', sum(p[0] == '-' for p in props.values()))
print('sujet déjà porté par un membre', sum(p[0] in a_trancher[r]['sujets_actuels'].split(' / ') for r, p in props.items()))

sujet_de = {u: p.get('st') or '' for u, p in fiches.items()}
frontieres = {}
for l in (ICI / 'frontieres.txt').read_text(encoding='utf-8').splitlines():
    if l and l[0] != '#':
        u, avant, apres = l.split('|')
        assert sujet_de[u] == avant and apres in grille and u not in frontieres, l
        frontieres[u] = sujet_de[u] = apres
registre = []
unite = {}
for g in groupes:
    connus = [s for s in g['sujets_actuels'].split(' / ') if s]
    s = props[g['reference']][0] if g['reference'] in props else frontieres.get(g['reference'], connus[0])
    registre.append(dict(reference=g['reference'], candidat=g['candidat'], membres=g['membres'], sujet_principal='' if s == '-' else s, categorie=categorie(s), secondaire=props[g['reference']][2] if g['reference'] in props else '',
                         origine='validé' if g['reference'] in props else 'frontière' if g['reference'] in frontieres else 'classement existant'))
    for m in g['membres'].split():
        unite[m], sujet_de[m] = g['reference'], '' if s == '-' else s
ecrire('sujets_registre.csv', registre)
print('registre', len(registre), collections.Counter(r['origine'] for r in registre), 'sans sujet', sum(not r['sujet_principal'] for r in registre), 'frontières', len(frontieres))
inclus, lignes = set(), []
for r in lire('rattachements.csv'):
    ms = r['membres'].split()
    inclus.add(unite.get(ms[0], ms[0]))
    porte = r['porteuses'].split()
    p = porte[0] if porte[0] in fiches else next(g['reference'] for g in groupes if g['groupe'] == porte[0])
    a, b = sujet_de[ms[0]], sujet_de[p]
    if len(porte) == 1 and categorie(a) != categorie(b):
        lignes.append(dict(incluse=ms[0], titre=fiches[ms[0]]['title'], sujet_incluse=a, categorie_incluse=categorie(a), porteuse=p, titre_porteuse=fiches[p]['title'], sujet_porteuse=b, categorie_porteuse=categorie(b),
                           proposition='secondaire de la porteuse' if a and b else 'principal de la porteuse' if a else 'rien à reporter'))
ecrire('sujets_inclusions.csv', lignes)
print('inclusions entre catégories', len(lignes), collections.Counter(l['proposition'] for l in lignes))
pesent = {unite.get(u, u) for u in fiches} - inclus
vides = [u for u in pesent if not sujet_de[u]]
visibles = {g['candidat'] for g in groupes if g['visible'] == '1'}
print('propositions qui pèsent', len(pesent), 'sans sujet', len(vides), 'dont candidats visibles', sum(fiches[u]['c'] in visibles for u in vides))
