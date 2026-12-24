"""Contrôle local des textes avant lecture C. Ne modifie que les CSV de ce dossier."""
import csv, json, hashlib, re
from collections import Counter
from pathlib import Path
out=Path(__file__).resolve().parent
data=out.parents[4]/'donnees'
def table(f):
    with f.open(encoding='utf-8-sig',newline='') as h:
        return list(csv.DictReader(h,delimiter=';'))
def save(name,lines):
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(lines[0]),delimiter=';')
        w.writeheader()
        w.writerows(lines)
def load(name):
    with (data/name).open(encoding='utf-8-sig') as h:
        return json.load(h)
def norm(s):
    return ' '.join((s or '').replace('’',"'").split())
source=out.parent/'paires.csv'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='8b0cfd8adad43a4afac2476929c5c708f9436e04324b65223871bee70c87da29'
pairs=[(i,r) for i,r in enumerate(table(source),1) if r['priorite']=='C']
assert len(pairs)==166
exp={p['id']:p for p in load('donnees_interface_2027.json')['proposals']}
db=load('base_2027.json')['mesures']
base={m['uid']:m for m in (db.values() if isinstance(db,dict) else db)}
groups=table(out.parent/'validation/consolidation/groupes.csv')
prev={uid:g['g'] for g in groups for uid in g['membres'].split()}
pilot=table(out.parents[1]/'simulation_pilote/propositions.csv')
pil={r['id']:r['theme_simule'] for r in pilot}
checks={}
for i,r in pairs:
    for side in 'ab':
        uid=r[side]
        p=exp[uid]
        assert p['c']==r['candidat']
        for k,col in [('desc','description'),('title','titre'),('quote','citation'),('url','url')]:
            assert (p.get(k) or '')==r[col+'_'+side]
        m=base[uid]
        a=m['proposition']
        changed=[k for k,j in [('title','title'),('description','desc')] if norm(a[k])!=norm(p[j])]
        evidence=a.get('source_evidence') or []
        quotes=[e.get('quote') for e in evidence]
        if norm(p.get('quote')) not in map(norm,quotes):changed.append('citation')
        if (p.get('url') or '').split('#')[0]!=(a.get('source_url') or '').split('#')[0]:changed.append('url')
        status=m['statut'] if m['statut']!='active' else 'écart' if changed else 'conforme'
        v=p['v']
        checks[uid]=dict(id=uid,controle=status,ecarts=' '.join(changed),statut=m['statut'],version=max(z['n'] for z in m['versions']),
             a_annoter=int(m['a_annoter']),groupe_AB=prev.get(uid,''),theme_export=p['t'],sujet_export=p.get('st'),pilote=pil.get(uid,''),
             eco=v['eco'],libertes=v['soc'],ouverture=v['ouverture'],sov=v['sov'],ecolo=v['ecolo'],
             titre_export=p['title'],titre_base=a['title'],texte_export=p['desc'],texte_base=a['description'],
             citation_export=p.get('quote'),citation_base=quotes[0] if quotes else '',url_export=p.get('url'),url_base=a.get('source_url'))
save('versions',list(checks.values()))
print(len(checks),Counter(x['controle'] for x in checks.values()),Counter(x['ecarts'] for x in checks.values()),sum(x['a_annoter'] for x in checks.values()))
print(pairs[0][0],pairs[-1][0])

# Regroupements examinés un à un. Une chaîne d'alertes ne suffit jamais.
clusters={1:[1,124,130,139],29:[29,125],14:[14,35],34:[34,47],38:[38,137]}
extensions={14:'G043',31:'G198',34:'G087',38:'G152',102:'G101',116:'G203',122:'G079'}
history={g['g']:g for g in groups}
labels={'a':'reprise','b':'reprise','D':'distinctes','P':'partiel','V':'variante'}
verdicts={}
for j,line in enumerate((out/'avis.txt').read_text(encoding='utf8').splitlines(),1):
    tag,c,why=line.split(' ',2)
    assert tag==f'C{j:03}' and c in labels
    verdicts[j]=(c,why)
assert len(verdicts)==166
leaders={k:i for i,ns in clusters.items() for k in ns}
links={}
reviews=[]
for j,(i,r) in enumerate(pairs,1):
    code,why=verdicts[j]
    a,b=[checks[r[k]] for k in 'ab']
    control=' / '.join(x['controle'] for x in (a,b))
    key=leaders.get(j,j)
    group=''
    if code in 'ab':
        links.setdefault(key,[]).append(j)
        group=extensions.get(key,f'C{key:03}')
    reviews.append(dict(paire=f'C{j:03}',ligne_initiale=i,avis=labels[code],motif=why,groupe=group,
        controle=control,lien_a=a['groupe_AB'],lien_b=b['groupe_AB'],**r))
assert all(links[k]==ns for k,ns in clusters.items())
save('paires_relues',reviews)
registry=[]
seen=set()
for k,ns in links.items():
    first=pairs[k-1][1]
    ids=list(dict.fromkeys(pairs[i-1][1][s] for i in ns for s in 'ab'))
    old=extensions.get(k)
    past=history[old]['membres'].split() if old else []
    assert {prev[x] for x in ids if x in prev}==({old} if old else set())
    members=past+[x for x in ids if x not in past]
    assert not seen.intersection(members)
    seen.update(members)
    ref=history[old]['reference'] if old else first[verdicts[k][0]]
    ps=[exp[x] for x in members]
    assert all(p['c']==first['candidat'] for p in ps)
    typ='interne' if members==past else 'extension' if past else 'nouveau'
    alerts=[]
    def test(name,vals):
        nums=[v for v in vals if v is not None]
        if nums and len(nums)<len(vals):return name+' incomplet'
        if nums and max(nums)-min(nums)>=10:return name+' écart ≥10'
        return ''
    def show(vals):
        return ' / '.join('—' if v is None else str(v) for v in vals)
    eco=[p['v']['eco'] for p in ps]
    soc=[]
    for p in ps:
        vals=[p['v'][s] for s in ('soc','ouverture') if p['v'][s]!=None]
        assert len(vals)<=1
        soc.append(vals[0] if vals else None)
    if not any(v is not None for v in eco+soc):alerts.append('deux axes absents')
    alerts.extend(filter(None,[test('Économie',eco),test('Société',soc)]))
    if len(set(p['t'] for p in ps))>1:alerts.append('thème')
    if len(set(p.get('st') for p in ps))>1:alerts.append('sujet')
    if k==28:alerts.append('description à vérifier')
    if k==31:alerts.append('citation composite')
    extra=[test(ax,[p['v'][ax] for p in ps]) for ax in ('ecolo','sov')]
    if old and history[old]['sort']!='retenu':alerts.append('suspension AB')
    for uid in members:
        m=base[uid]
        if m['statut']!='active' or norm(m['proposition']['description'])!=norm(exp[uid]['desc']):
            alerts.append('version')
        if uid in checks and checks[uid]['ecarts']:
            assert uid in ('m-melenchon-0294','m-ruffin-0780','m-ruffin-0152'),uid
    registry.append(dict(groupe=old or f'C{k:03}',nature=typ,candidat=first['candidat'],paires=' '.join(f'C{j:03}' for j in ns),
        membres=' '.join(members),nouveaux=len(members)-len(past),reference=ref,decision=exp[ref]['title'],
        eco=show(eco),societe=show(soc),themes=show([p['t'] for p in ps]),sujets=show([p.get('st') for p in ps]),
        revue=' + '.join(alerts),autres_axes=' + '.join(filter(None,extra)),a_annoter=sum(bool(base[uid]['a_annoter']) for uid in members)))
choices={k:(subject,why) for k,subject,why in (line.split('|',2) for line in (out/'decisions.txt').read_text(encoding='utf8').splitlines())}
grid={r['cle']:r['parent'] for r in table(out.parents[1]/'simulation_pilote/grille.csv')}
assert set(choices)=={r['groupe'] for r in registry}
for r in registry:
    key,why=choices[r['groupe']]
    alert=r['revue']
    status=('déjà inclus' if r['nature']=='interne' else 'sans note' if 'absents' in alert else
            'revoir les notes' if 'incomplet' in alert or 'écart' in alert else 'harmoniser' if alert else 'compatible')
    r.update(traitement=status,principal_propose=key,parent_propose=grid[key] if key!='-' else 'repli',arbitrage=why)
save('groupes',registry)
print(Counter(r['traitement'] for r in registry))
print(Counter(x['avis'] for x in reviews),Counter(x['nature'] for x in registry))
for x in registry:print(x['groupe'],x['nature'],x['candidat'],x['eco'],x['societe'],x['revue'],x['autres_axes'],x['a_annoter'])

