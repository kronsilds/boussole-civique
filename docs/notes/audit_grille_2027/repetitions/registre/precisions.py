"""Réunit les précisions validées (chiffres_88.txt) dans precisions_a_appliquer.csv, avec les textes et la source. Aucune fiche n'est modifiée."""
import csv, json
from pathlib import Path

ICI = Path(__file__).resolve().parent
fiches = {p['id']: p for p in json.loads((ICI.parents[4] / 'donnees/donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
base = json.loads((ICI.parents[4] / 'donnees/base_2027.json').read_text(encoding='utf-8'))['mesures']
base = base if isinstance(base, dict) else {m['uid']: m for m in base}
membres = {g['reference']: g['membres'].split() for g in csv.DictReader((ICI / 'groupes.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';')}
lignes = []
for l in (ICI / 'chiffres_88.txt').read_text(encoding='utf-8').splitlines():
    if l and l[0] != '#':
        ref = l.split('|')[1]
        assert ref in membres, ('fiche de référence inconnue', ref)
        if l.startswith('complete|'):
            _, ref, sources, ajout = l.split('|')
            for s in sources.split():
                assert s in membres[ref] and s != ref, l
            docs = {(d['source_title'], d['source_url']): 1 for s in sources.split() for d in base[s]['versions'][-1]['sources']}
            lignes.append(dict(reference=ref, candidat=fiches[ref]['c'], titre=fiches[ref]['title'], description=fiches[ref]['desc'], precision=ajout, fiches_sources=sources,
                               citations=' // '.join(fiches[s]['quote'] for s in sources.split()), documents=' // '.join(' '.join(d) for d in docs)))
with (ICI / 'precisions_a_appliquer.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=';')
    w.writeheader()
    w.writerows(lignes)
print(len(lignes), 'précisions,', len({l['reference'] for l in lignes}), 'fiches de référence')
