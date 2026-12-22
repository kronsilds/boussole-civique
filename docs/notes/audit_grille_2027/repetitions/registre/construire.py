"""Registre unique des doublons, niveaux A à D et lecture complémentaire (E). Identité de la décision seulement : aucune note n'est lue ni écrite.
Lit les relectures de chaque niveau et l'export, n'écrit que les CSV de ce dossier et ../niveau_D/paires_relues.csv."""
import collections, csv, hashlib, itertools, json
from pathlib import Path

ICI = Path(__file__).resolve().parent
REP = ICI.parent
DONNEES = REP.parents[3] / 'donnees'
EMPREINTE = '4db8218fa115063dc3f17a071d1a17417de52fb4a6b216b3fdc4fb5de3d35372'
REFERENCES = {'C151': 'm-le-pen-0059'}  # choisies par l'utilisateur, contre la relecture d'origine
NOMS = {'R': 'reprise', 'I': 'inclusion', 'P': 'cadre et application', 'C': 'chevauchement', 'A': 'ambigu', 'V': 'versions à départager', 'D': 'distincte'}


def lire(p):
    texte = p.read_text(encoding='utf-8-sig')
    sep = ';'
    return list(csv.DictReader(texte.splitlines(keepends=True), delimiter=sep))


def ecrire(p, lignes):
    with p.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=';')
        w.writeheader()
        w.writerows(lignes)


brut = (DONNEES / 'donnees_interface_2027.json').read_bytes()
assert hashlib.sha256(brut).hexdigest() == EMPREINTE, "l'export a changé : relire avant de reconstruire"
export = json.loads(brut)
fiche = {p['id']: p for p in export['proposals']}
sujets = export['sous_themes']
sujets = sujets if isinstance(sujets, dict) else {s['id']: s for s in sujets}
visibles = {r['candidat'] for r in lire(REP / 'paires.csv') if r['visible'] == '1'}

# --- Niveau D : décisions contre paires
paires_d = [r for r in lire(REP / 'paires.csv') if r['priorite'] == 'D']
assert len(paires_d) == 668
avis = {}
for ligne in (REP / 'niveau_D/decisions.txt').read_text(encoding='utf-8').splitlines():
    if ligne and not ligne.startswith('#'):
        n, code, cible, motif = ligne.split('|')
        assert int(n) not in avis and code in 'RIPCA' and 1 <= int(n) <= 668, ligne
        avis[int(n)] = (code, cible, motif)
relues, liens = [], []
for n, r in enumerate(paires_d, 1):
    code, cible, motif = avis.get(n, ('D', '', ''))
    cible = f"m-{r['candidat']}-{cible}" if cible else ''
    if code == 'I':
        assert cible in (r['a'], r['b']), (n, cible)
    assert code != 'R' or cible in fiche, (n, cible)
    relues.append(dict(paire=f'D{n}', avis=NOMS[code], fiche_reference=cible if code == 'R' else '', fiche_incluse=cible if code == 'I' else '', motif=motif,
                       **{k: r[k] for k in ('candidat', 'visible', 'cos', 'a', 'b', 'titre_a', 'titre_b', 'description_a', 'description_b', 'citation_a', 'citation_b', 'url_a', 'url_b')}))
    liens.append((f'D{n}', code, r['a'], r['b'], cible, motif))
ecrire(REP / 'niveau_D/paires_relues.csv', relues)

# --- Lecture complémentaire (E : les 716 paires ; S : liens relevés en lisant). Un avis antérieur prime sur un S qui le contredit.
anterieur = {}
for f, cle in ((REP / 'validation/paires_relues.csv', 'n'), (REP / 'niveau_C/paires_relues.csv', 'paire')):
    for r in lire(f):
        anterieur[frozenset((r['a'], r['b']))] = (r[cle], r['avis'], r['motif'])
verifies = {}
for ligne in (REP / 'complement/verifications.txt').read_text(encoding='utf-8').splitlines():
    if ligne and ligne[0] != '#':
        num, avis_v, _, ref, motif = ligne.split('|')
        assert avis_v == 'R' and ref in fiche, ligne
        verifies[num] = (ref, motif)
validees = {}  # avis_49.txt : fiche de référence validée par l'utilisateur pour chaque reprise
for ligne in (REP / 'complement/avis_49.txt').read_text(encoding='utf-8').splitlines():
    if ligne and ligne[0] != '#' and ligne.split('|')[1] == 'R':
        validees[ligne.split('|')[0]] = ligne.split('|')[3]
remplacees = {}  # six_cas.txt : version récente validée par l'utilisateur comme fiche de référence
for ligne in (ICI / 'six_cas.txt').read_text(encoding='utf-8').splitlines():
    if ligne and ligne[0] != '#':
        avant, apres = ligne.split('|')[:2]
        assert avant in fiche and apres in fiche and avant not in remplacees, ligne
        remplacees[avant] = apres
par_numero = {v[0]: v for v in anterieur.values()}
suspendus = dict(l.split('|') for l in (REP / 'complement/suspendus.txt').read_text(encoding='utf-8').splitlines() if l and l[0] != '#')
paires_e, desaccords, avis_e = lire(REP / 'complement/paires.csv'), [], {}
assert len(paires_e) == 716
for ligne in (REP / 'complement/decisions.txt').read_text(encoding='utf-8').splitlines():
    if ligne and not ligne.startswith('#'):
        n, code, a, b, cible, motif = ligne.split('|')
        assert n not in avis_e and code in 'RVIPCA' and a in fiche and b in fiche, ligne
        assert code != 'I' or cible in (a, b), ligne
        assert code != 'R' or cible in fiche, ligne
        if n[0] == 'E':
            assert (paires_e[int(n[1:]) - 1]['a'], paires_e[int(n[1:]) - 1]['b']) == (a, b), ligne
        avis_e[n] = code
        ancien = anterieur.get(frozenset((a, b)))
        if n in suspendus:
            assert code == 'R', ligne
            ancien = par_numero[suspendus[n]]
        if ancien and ancien[0] in verifies and code in 'RV':  # désaccord tranché dans les sources
            liens.append((n, 'R', a, b, cible, motif))
            continue
        if n in suspendus or (ancien and code in 'RV' and ancien[1] != 'reprise'):
            desaccords.append(dict(lien=n, relecture=NOMS[code], avis_retenu=ancien[1], source=ancien[0], motif_anterieur=ancien[2], a=a, b=b, titre_a=fiche[a]['title'], titre_b=fiche[b]['title']))
            continue
        liens.append((n, code, a, b, cible, motif))
(ICI / 'desaccords.csv').unlink(missing_ok=True)
if desaccords:
    ecrire(ICI / 'desaccords.csv', desaccords)

# --- Réunion des groupes : tous ceux des niveaux A à C ont été jugés « reprise »
sources = []
for g in lire(REP / 'validation/consolidation/groupes.csv'):
    sources.append((g['g'], g['membres'].split(), g['reference'], g['decision']))
for g in lire(REP / 'niveau_C/validation/groupes.csv'):
    if g['sort'] == 'deja':
        continue
    nom = g['groupe'].rstrip('+')
    sources.append((nom, g['membres'].split(), REFERENCES.get(nom, g['reference']), g['titre']))
for n, code, a, b, ref, motif in liens:
    if code == 'R':
        sources.append((n, sorted({a, b, ref}), ref, motif))
for paire, (num, _, _) in anterieur.items():
    if num in verifies:
        a, b = sorted(paire)
        sources.append((num, sorted({a, b, verifies[num][0]}), verifies[num][0], verifies[num][1]))
chef = {}


def racine(x):
    chef.setdefault(x, x)
    while chef[x] != x:
        x = chef[x]
    return x


for _, membres, ref, _ in sources:
    assert all(m in fiche for m in membres) and ref in membres
    assert len({fiche[m]['c'] for m in membres}) == 1
    for m in membres[1:]:
        chef[racine(m)] = racine(membres[0])
comp = collections.defaultdict(list)
for m in chef:
    comp[racine(m)].append(m)
de = collections.defaultdict(list)
for s in sources:
    de[racine(s[1][0])].append(s)
niveau = lambda s: 'E' if s[0] in 'ES' else 'D' if s.startswith('D') else 'C' if s.startswith('C') else 'AB'
groupe, registre = {}, []
rang = {k: i for i, k in enumerate(sorted(comp, key=lambda k: min(comp[k])), 1)}
for k, i in rang.items():
    ms = sorted(comp[k]); src = de[k]
    src_tri = sorted(src, key=lambda s: ['AB', 'C', 'D', 'E'].index(niveau(s[0])))
    # Une extension C remplace la référence du groupe B qu'elle étend, sinon le niveau le plus ancien prime.
    noms = [s[0] for s in src_tri]
    premier = next((s for s in reversed(src_tri) if s[0] == noms[0]), src_tri[0])
    ref = premier[2] if niveau(premier[0]) not in 'DE' else collections.Counter(s[2] for s in src).most_common(1)[0][0]
    choisies = {verifies[s[0]][0] for s in src if s[0] in verifies} | {validees[s[0]] for s in src if s[0] in validees}
    assert len(choisies) <= 1, choisies
    ref = choisies.pop() if choisies else ref
    ref = remplacees.get(ref, ref)
    assert ref in ms, (ref, ms)
    st = [fiche[m].get('st') or '' for m in ms]; connus = sorted({s for s in st if s})
    cat = lambda m: sujets[fiche[m]['st']]['t'] if fiche[m].get('st') else fiche[m]['t']
    for m in ms:
        groupe[m] = f'R{i:03d}'
    registre.append(dict(groupe=f'R{i:03d}', candidat=fiche[ms[0]]['c'], visible=int(fiche[ms[0]]['c'] in visibles), niveaux=' '.join(sorted({niveau(s[0]) for s in src})),
                         origines=' '.join(dict.fromkeys(noms)), n=len(ms), membres=' '.join(ms), reference=ref, decision=premier[3],
                         sujets_actuels=' / '.join(connus), membres_sans_sujet=st.count(''), categories=' / '.join(sorted({cat(m) for m in ms})),
                         sujet_a_trancher=int(len(connus) != 1 or '' in st), references_proposees=' '.join(sorted({s[2] for s in src})),
                         empreinte=hashlib.sha256('\n'.join(m + '|' + fiche[m]['title'] + '|' + fiche[m]['desc'] + '|' + fiche[m]['quote'] for m in ms).encode()).hexdigest()[:16]))

# --- Relations sans fusion, et contradictions à relire
assert set(remplacees.values()) <= {r['reference'] for r in registre}, 'six_cas.txt : référence non retenue'
relations = [dict(paire=n, relation=NOMS[c], candidat=fiche[a]['c'], incluse=cible, contenant=(b if cible == a else a) if c == 'I' else '', a=a, b=b,
                  groupe_a=groupe.get(a, ''), groupe_b=groupe.get(b, ''), motif=m) for n, c, a, b, cible, m in liens if c in 'IPCAV']
ecrire(ICI / 'relations.csv', relations)

# --- Inclusions, règle adoptée le 22 décembre : la fiche incluse, avec tout son groupe, est rattachée à la fiche large et ne pèse plus seule
unite = lambda m: groupe.get(m, m)
membres_de = {r['groupe']: r['membres'].split() for r in registre}
parents, preuves = collections.defaultdict(set), collections.defaultdict(list)
for r in relations:
    if r['relation'] == 'inclusion':
        assert unite(r['incluse']) != unite(r['contenant']), r
        parents[unite(r['incluse'])].add(r['contenant'])
        preuves[unite(r['incluse'])].append(r['paire'])


def porteuses(u, chemin=()):
    assert u not in chemin, ('inclusions en boucle', chemin)
    if u not in parents:
        return {u}
    return set().union(*(porteuses(unite(c), chemin + (u,)) for c in parents[u]))


rattachements = []
for u in sorted(parents, key=lambda u: min(membres_de.get(u, [u]))):
    ms, fin = membres_de.get(u, [u]), sorted(porteuses(u))
    cat_u, cat_f = {cat(m) for m in ms}, {cat(m) for f in fin for m in membres_de.get(f, [f])}
    rattachements.append(dict(incluse=ms[0] if len(ms) == 1 else u, membres=' '.join(ms), candidat=fiche[ms[0]]['c'], visible=int(fiche[ms[0]]['c'] in visibles),
                              fiches_larges=' '.join(sorted(parents[u])), porteuses=' '.join(fin), paires=' '.join(preuves[u]), poids_propre=0,
                              categories_incluse=' / '.join(sorted(cat_u)), categories_porteuse=' / '.join(sorted(cat_f)), categorie_differente=int(not cat_u & cat_f)))
ecrire(ICI / 'rattachements.csv', rattachements)
for r in registre:
    r['rattache_a'] = ' '.join(sorted(porteuses(r['groupe']))) if r['groupe'] in parents else ''
ecrire(ICI / 'groupes.csv', registre)
conflits = []
for n, c, a, b, _, m in liens:
    if c != 'R' and groupe.get(a) and groupe.get(a) == groupe.get(b):
        conflits.append(dict(groupe=groupe[a], source=n, avis=NOMS[c], a=a, b=b, motif=m))
rouvertes = {'136', 'C068', 'C075', 'C095', 'C104', 'C128', 'C131', 'C151'}  # rouvertes sur décision de l'utilisateur
for f, cle in ((REP / 'validation/paires_relues.csv', 'n'), (REP / 'niveau_C/paires_relues.csv', 'paire')):
    for r in lire(f):
        if r['avis'] != 'reprise' and r[cle] not in rouvertes and r[cle] not in verifies and groupe.get(r['a']) and groupe.get(r['a']) == groupe.get(r['b']):
            conflits.append(dict(groupe=groupe[r['a']], source=r[cle], avis=r['avis'], a=r['a'], b=r['b'], motif=r['motif']))
(ICI / 'contradictions.csv').unlink(missing_ok=True)
if conflits:
    ecrire(ICI / 'contradictions.csv', conflits)

ab = {r['groupe']: r for r in registre}
print('Avis D', collections.Counter(r['avis'] for r in relues))
e = collections.Counter(c for n, c in avis_e.items() if n[0] == 'E')
print('Avis E', {NOMS[k]: v for k, v in e.items()}, 'distinctes', 716 - sum(e.values()), '| liens S', sum(n[0] == 'S' for n in avis_e), 'désaccords', len(desaccords))
print('Groupes', len(registre), 'fiches', sum(r['n'] for r in registre), 'en trop', sum(r['n'] - 1 for r in registre), 'tailles', sorted(collections.Counter(r['n'] for r in registre).items()))
v = [r for r in registre if r['visible']]
print('Visibles', len(v), 'fiches', sum(r['n'] for r in v), 'en trop', sum(r['n'] - 1 for r in v))
print('Niveaux', collections.Counter(r['niveaux'] for r in registre))
print('Sujet à trancher', sum(r['sujet_a_trancher'] for r in registre), 'dont plusieurs sujets', sum(' / ' in r['sujets_actuels'] for r in registre), 'un sujet et un vide', sum(bool(r['sujets_actuels']) and ' / ' not in r['sujets_actuels'] and r['membres_sans_sujet'] > 0 for r in registre), 'aucun sujet', sum(not r['sujets_actuels'] for r in registre))
print('Catégories différentes', sum(' / ' in r['categories'] for r in registre))
inc = [r for r in relations if r['relation'] == 'inclusion']
print('Inclusions', len(inc), 'fiches incluses', len({r['incluse'] for r in inc}), 'hors groupe', len({r['incluse'] for r in inc if r['incluse'] not in groupe}))
rf = sum(len(r['membres'].split()) for r in rattachements)
print('Rattachements', len(rattachements), 'fiches', rf, 'dont groupes', sum(' ' in r['membres'] for r in rattachements), 'plusieurs porteuses', sum(' ' in r['porteuses'] for r in rattachements), 'autre catégorie', sum(r['categorie_differente'] for r in rattachements))
en_trop = sum(r['n'] - 1 for r in registre)
print('Export', len(fiche), 'fiches, propositions qui pèsent', len(fiche) - en_trop - len(rattachements))
nv = sum(p['c'] in visibles for p in fiche.values())
print('Visibles', nv, 'fiches, propositions qui pèsent', nv - sum(r['n'] - 1 for r in registre if r['visible']) - sum(r['visible'] for r in rattachements))
print('Contradictions', len(conflits))
for c in conflits:
    print('  ', *c.values(), '|', fiche[c['a']]['title'], '//', fiche[c['b']]['title'])
print('Groupes réunissant plusieurs origines ou de plus de deux fiches')
for r in registre:
    if r['n'] > 2 or len(r['origines'].split()) > 1:
        print('  ', r['groupe'], r['candidat'], r['origines'], '|', r['membres'].replace(f"m-{r['candidat']}-", ''), '| ref', r['references_proposees'].replace(f"m-{r['candidat']}-", ''), '->', r['reference'][-4:])
