"""Texte complet, source et citation de quelques lignes : python voir.py 71 85"""
import csv, json, sys
from pathlib import Path
ICI = Path(__file__).resolve().parent
L = {r['n']: r for r in csv.DictReader((ICI / 'liste.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';')}
F = {p['id']: p for p in json.loads((ICI.parents[3] / 'donnees/donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
for n in sys.argv[1:]:
    p = F[L[n]['id']]
    print(n, p['id'], p['title'], '|', p['desc'], '|', str(p.get('q') or p.get('quote') or '')[:200], '|', str(p.get('cx') or '')[:250], '\n')
