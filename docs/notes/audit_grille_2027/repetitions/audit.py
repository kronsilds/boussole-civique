"""Audit local de paires, sans service externe. Python 3.11+ et NumPy."""
import csv, json, hashlib, re, unicodedata
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np

out = Path(__file__).resolve().parent
data = out.parents[3] / 'donnees'
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def norm(s):
    return ' '.join(re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKD',s or '').lower().encode('ascii','ignore').decode()))
def save(name, lines):
    with (out / name).open('w', encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=list(lines[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(lines)

export=read(data/'donnees_interface_2027.json')
meta=read(data/'recherche_sens_2027.json')
mat=np.load(data/'recherche_sens_2027.npy',allow_pickle=False)
assert hashlib.sha256(mat.tobytes()).hexdigest()[:24]==meta['empreinte']
ps=export['proposals']
assert meta['uids']==[p['id'] for p in ps] and len(set(meta['uids']))==len(ps)==len(mat)==14840
with (out.parent/'pilote.csv').open(encoding='utf-8-sig') as f:
    visible={r['Candidat'] for r in csv.DictReader(f,delimiter=';')}
assert len(visible)==20
groups=defaultdict(list)
for i,p in enumerate(ps):
    groups[p['c']].append(i)
    for k in ('title','quote','desc'):
        p['n'+k]=norm(p.get(k))

terms=[set((p['ntitle']+' '+p['ndesc']).split()) for p in ps]
freq=Counter(w for words in terms for w in words)
rare=[{w for w in words if freq[w]<=60 and (len(w)>=5 or w.isdigit())} for words in terms]
pairs,stats,kaz=[],[],[]
for c,idx in groups.items():
    X=mat[idx].astype(np.float32)
    X/=np.linalg.norm(X,axis=1,keepdims=True)
    scores=X@X.T
    candidates=set(zip(*np.where(np.triu(scores,1)>=.85)))
    for i,j in zip(*np.where(np.triu(scores,1)>=.69)):
        if ps[idx[i]]['url'] and ps[idx[i]]['url']==ps[idx[j]]['url'] and rare[idx[i]] & rare[idx[j]]:
            candidates.add((i,j))
    for k in ('ntitle','nquote','ndesc'):
        seen=defaultdict(list)
        for i,j in enumerate(idx):
            s=ps[j][k]
            if s:
                candidates.update((a,i) for a in seen[s])
                seen[s].append(i)
    if c=='kazib':
        for i,j in zip(*np.triu_indices(len(idx),1)):
            kaz.append(dict(a=ps[idx[i]]['id'],b=ps[idx[j]]['id'],cos=round(float(scores[i,j]),5)))
    marks=[]
    for i,j in sorted(candidates):
        a,b=ps[idx[i]],ps[idx[j]]
        same=lambda k: int(bool(a[k]) and a[k]==b[k])
        score=float(scores[i,j])
        titre,citation,desc=map(same,('ntitle','nquote','ndesc'))
        level='A' if desc or (titre and citation) or score>=.95 else 'B' if score>=.90 or titre or citation else 'C' if score>=.85 else 'D'
        marks.append(dict(candidat=c,visible=int(c in visible),priorite=level,cos=round(score,6),
            titre_egal=titre,citation_egale=citation,description_egale=desc,meme_url=same('url'),
            themes_distincts=1-same('t'),termes=' '.join(sorted(rare[idx[i]] & rare[idx[j]])),a=a['id'],b=b['id'],titre_a=a['title'],titre_b=b['title'],
            description_a=a['desc'],description_b=b['desc'],citation_a=a['quote'],citation_b=b['quote'],
            url_a=a['url'],url_b=b['url']))
    pairs.extend(marks)
    top=[r for r in marks if r['priorite'] in 'AB']
    stats.append(dict(candidat=c,visible=int(c in visible),textes=len(idx),paires=len(idx)*(len(idx)-1)//2,
        **{l:sum(r['priorite']==l for r in marks) for l in 'ABCD'},
        textes_AB=len({r[k] for r in top for k in ('a','b')}),autre_theme_AB=sum(r['themes_distincts'] for r in top),
        meme_url_AB=sum(r['meme_url'] for r in top)))
save('paires.csv',sorted(pairs,key=lambda r:(r['priorite'],-r['cos'])))
save('candidats.csv',stats)
save('kazib_similarites.csv',sorted(kaz,key=lambda r:-r['cos']))
for label,sub in [('tous',stats),('visibles',[r for r in stats if r['visible']])]:
    print(label,{k:sum(r[k] for r in sub) for k in list(stats[0])[2:]})
for k in ('titre_egal','citation_egale','description_egale'):
    print(k,sum(r[k] for r in pairs))
print('cosinus',[(t,sum(r['cos']>=t for r in pairs)) for t in (.85,.9,.95,.99)])

