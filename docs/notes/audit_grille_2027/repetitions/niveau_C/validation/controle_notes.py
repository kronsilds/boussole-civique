"""Sur quel texte chaque note des groupes C a-t-elle été lue ? Lecture seule des données, une seule sortie : fiches.csv."""
import csv, json
from collections import Counter
from pathlib import Path

ici = Path(__file__).resolve().parent
data = ici.parents[5] / 'donnees'


def charge(nom):
    return json.loads((data / nom).read_text(encoding='utf-8-sig'))


def table(f):
    with f.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h, delimiter=';'))


def norm(s):
    return ' '.join((s or '').replace('’', "'").split())


# Relecture une à une des 58 fiches dont le texte a changé depuis la note. Les autres sont des reformulations.
ECARTS = {
    'm-tondelier-0649': ('note périmée', 'Le texte noté rétablissait aussi les cantines à un euro'),
    'm-philippe-0067': ('note périmée', 'Le texte noté omettait l’exonération patronale au-delà de 37 heures'),
    'm-attal-0507': ('note périmée', 'Le texte noté soutenait une loi-cadre existante au lieu d’en proposer une'),
    'm-lisnard-0051': ('périmètre changé', 'Extension des libertés locales ajoutée. Aucune note sur les deux axes'),
    'm-cazeneuve-0099': ('périmètre changé', 'Défense crédible retirée. L’ouverture reste à zéro dans les deux fiches'),
    'm-ruffin-0561': ('périmètre changé', '400 000 gestes retirés. Un point d’écart avec les autres fiches'),
    'm-villepin-0571': ('périmètre changé', 'Seul le centre d’études était noté. Aucune note sur les deux axes'),
    'm-cazeneuve-0011': ('périmètre changé', 'Dossiers limités à la protection de l’enfance. Aucune note sur les deux axes'),
}
base = {m['uid']: m for m in charge('base_2027.json')['mesures']}
exp = {p['id']: p for p in charge('donnees_interface_2027.json')['proposals']}
lignes = []
for g in table(ici.parent / 'groupes.csv'):
    for uid in g['membres'].split():
        m, p, a = base[uid], exp[uid], base[uid]['annotation']
        lu = m['versions'][a['version_mesure'] - 1]
        meme = norm(lu['title']) == norm(p['title']) and norm(lu['description']) == norm(p['desc'])
        assert meme != bool(m['a_annoter']), uid      # le marqueur équivaut ici à un texte modifié depuis la note
        assert m['statut'] == 'active' and norm(m['proposition']['description']) == norm(p['desc'])
        assert norm(m['proposition']['title']) == norm(p['title'])
        axes = m['calculs']['axes']
        constat, motif = ('texte noté = texte publié', '') if meme else ECARTS.get(uid, ('reformulation', ''))
        lignes.append(dict(groupe=g['groupe'], fiche=uid, a_annoter=int(m['a_annoter']), version_notee=a['version_mesure'],
                           derniere_version=len(m['versions']), date_note=a['date'][:10], constat=constat, motif=motif,
                           eco_export=p['v']['eco'], eco_base=axes['eco'],
                           ecart_export_base=' '.join(k for k in axes if axes[k] != p['v'].get(k)),
                           texte_note=lu['description'], texte_publie=p['desc']))
assert set(ECARTS) <= {x['fiche'] for x in lignes if x['a_annoter']}
assert len(lignes) == len({x['fiche'] for x in lignes}) == 99
with (ici / 'fiches.csv').open('w', encoding='utf-8-sig', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(lignes[0]), delimiter=';')
    w.writeheader()
    w.writerows(lignes)
print(Counter(x['constat'] for x in lignes), 'export != base :', [x['fiche'] for x in lignes if x['ecart_export_base']])
fam = {'m-philippe-0122', 'm-philippe-0321', 'm-philippe-0534', 'm-philippe-0535'}
for i, r in enumerate(table(ici.parents[1] / 'paires.csv'), 1):
    if {r['a'], r['b']} <= fam:
        print('paire', i, r['priorite'], r['a'], r['b'])
print('a_annoter dans toute la base :', sum(bool(m['a_annoter']) for m in base.values()), '/', len(base))
