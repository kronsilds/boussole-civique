"""Confronte le registre aux règles de l'utilisateur du 22 décembre 2026 : la source la plus récente l'emporte, la précision enregistrée est gardée,
et dans une même source on garde la formulation la plus précise. Aucun appel, aucune décision modifiée. Écrit dates_documents.csv et regles_groupes.csv.
Date retenue, dans l'ordre : titre du document, adresse, métadonnées de la page, rien. `source_date` n'est pas lue : elle reprend souvent la date du programme principal."""
import collections, csv, json, re
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[4]
MOIS = {m: i for i, noms in enumerate(('janvier janv', 'février févr', 'mars', 'avril avr', 'mai', 'juin', 'juillet juil', 'août', 'septembre sept', 'octobre oct', 'novembre nov', 'décembre déc'), 1) for m in noms.split()}
RE_MOIS = re.compile(r'(?:\b(\d{1,2})(?:er)?\s+)?\b(' + '|'.join(sorted(MOIS, key=len, reverse=True)) + r')\.?\s+(20[12]\d)', re.I)
META = re.compile(r'(?:article:modified_time|article:published_time|og:updated_time|dateModified|datePublished)["\']?\s*(?:content=|:)\s*["\'](20[12]\d-\d\d-\d\d)', re.I)


def du_titre(titre):
    m = RE_MOIS.search(titre)
    if m:
        return f"{m[3]}-{MOIS[m[2].lower()]:02d}" + (f"-{int(m[1]):02d}" if m[1] else '')
    for motif, date in ((r'européennes (?:de )?2024', '2024-06'), (r'législatives (?:de )?2024|Front populaire \(2024', '2024-06'), (r'(?:page|programme|projet)[^()]{0,30} (?:de |pour )?(202[2-6])\b', None)):
        m = re.search(motif, titre, re.I)
        if m:
            return date or m[1]
    return ''


def date_document(s, documents):
    d = du_titre(s['source_title'])
    if d:
        return d, 'titre'
    m = re.search(r'/(20[12]\d)/(0[1-9]|1[0-2])/', s['source_url'])
    if m:
        return f'{m[1]}-{m[2]}', 'adresse'
    for f in documents.get(s['content_hash'], []):
        dates = META.findall(f.read_text(encoding='utf-8', errors='ignore'))
        if dates:
            return max(dates), 'métadonnées'
    return '', ''


def ecrire(nom, lignes):
    with (ICI / nom).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=';')
        w.writeheader()
        w.writerows(lignes)


base = json.loads((RACINE / 'donnees/base_2027.json').read_text(encoding='utf-8'))['mesures']
base = base if isinstance(base, dict) else {m['uid']: m for m in base}
fiches = {p['id']: p for p in json.loads((RACINE / 'donnees/donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
documents = collections.defaultdict(list)
for f in (RACINE / 'corpus_programmes/documents').rglob('*'):
    if f.is_file() and b'<' in f.open('rb').read(200) and f.open('rb').read(4) != b'%PDF':
        documents[f.stem].append(f)
docs, par_fiche = {}, collections.defaultdict(list)
for u, p in fiches.items():
    for s in base[u]['versions'][-1]['sources']:
        url = s['source_url'].split('#')[0]
        if (p['c'], url) not in docs:
            d, origine = date_document(s, documents)
            docs[p['c'], url] = dict(candidat=p['c'], titre=s['source_title'], url=url, date=d, origine=origine, source_date=s.get('source_date') or '', fiches=0)
        docs[p['c'], url]['fiches'] += 1
        par_fiche[u].append(docs[p['c'], url])
ecrire('dates_documents.csv', sorted(docs.values(), key=lambda d: (d['candidat'], d['date'], d['titre'])))
print('Documents', len(docs), collections.Counter(d['origine'] or 'sans date' for d in docs.values()))
print('source_date contredite', sum(bool(d['source_date'] and d['date'] and not d['source_date'].startswith(d['date'][:7]) and not d['date'].startswith(d['source_date'][:7])) for d in docs.values()))

lignes = []
for g in csv.DictReader((ICI / 'groupes.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';'):
    ms, ref = g['membres'].split(), g['reference']
    tous = {d['url'] for m in ms for d in par_fiche[m]}
    dates = {m: max((d['date'] for d in par_fiche[m]), default='') for m in ms}
    commun = set.intersection(*({d['url'] for d in par_fiche[m]} for m in ms))
    recente = max(dates.values())
    if commun:
        cas = 'même source'
    elif not all(dates.values()):
        cas = 'date manquante'
    elif recente.startswith(dates[ref]) or dates[ref].startswith(recente):
        cas = 'référence la plus récente'
    else:
        cas = 'référence plus ancienne'
    texte = lambda m: ' '.join(str(fiches[m].get(k) or '') for k in ('title', 'desc', 'quote'))
    nombres = lambda m: {n.replace(' ', '').replace('\u202f', '').replace('\xa0', '') for n in re.findall(r'\d+(?:[ \u202f\xa0]\d{3})*(?:,\d+)?', texte(m))}
    ailleurs = {m: sorted(nombres(m) - nombres(ref)) for m in ms if m != ref and nombres(m) - nombres(ref)}
    lignes.append(dict(chiffres_absents_de_la_reference=' '.join(f"{m}:{','.join(v)}" for m, v in ailleurs.items()), membres=g['membres'], candidat=g['candidat'], visible=g['visible'], reference=ref, cas=cas, documents=len(tous), date_reference=dates[ref], date_plus_recente=recente,
                       plus_recentes=' '.join(m for m in ms if dates[m] == recente) if recente else '', titre_reference=fiches[ref]['title'], decision=g['decision'],
                       longueur_reference=len(fiches[ref]['desc']), longueur_max=max(len(fiches[m]['desc']) for m in ms)))
ecrire('regles_groupes.csv', lignes)
print('Groupes', collections.Counter(l['cas'] for l in lignes), '| visibles', collections.Counter(l['cas'] for l in lignes if l['visible'] == '1'))
print('Date manquante', collections.Counter(l['candidat'] for l in lignes if l['cas'] == 'date manquante').most_common())
print('Chiffre absent de la fiche de référence', collections.Counter(l['cas'] for l in lignes if l['chiffres_absents_de_la_reference']))
