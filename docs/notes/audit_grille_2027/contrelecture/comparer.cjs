// Depuis la racine, node docs/notes/audit_grille_2027/contrelecture/comparer.cjs
// Compare les deux avis figés. N'écrit aucun classement.
const fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(__dirname+'/'+f,'utf8').replace(/^\uFEFF/,'').trimEnd();
const lines=f=>read(f).split(/\r?\n/);
const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/'+f)).digest('hex');
const write=(f,s)=>fs.writeFileSync(__dirname+'/'+f,s);
const src=['../pilote.csv','../relecture/lectures.csv','aveugle/grille.txt','aveugle/textes.txt','cle.json','aveugle/avis.txt'];
const csv=(f,rows)=>write(f,'\uFEFF'+[Object.keys(rows[0]),...rows.map(r=>Object.values(r))]
  .map(r=>r.map(s=>'"'+String(s).replaceAll('"','""')+'"').join(';')).join('\r\n')+'\r\n');
function table(f){
  const [cols,...rows]=lines(f).map(s=>s.slice(1,-1).split('";"').map(v=>v.replaceAll('""','"')));
  return rows.map(r=>{assert.equal(r.length,cols.length);return Object.fromEntries(cols.map((c,i)=>[c,r[i]]))});
}
const a=table(src[1]), pilot=table(src[0]),key=JSON.parse(read(src[4]));
const subjects=['Sans principal proposé'],themes=['—'];
for(const line of lines(src[2])){
  const [k,t,s]=line.split(' | ');
  assert.equal(+k,subjects.length);themes.push(t);subjects.push(s);
}
assert.equal(new Set(subjects).size,196);
const id=s=>{const i=subjects.indexOf(s);assert(i>=0,s);return i};
const asIds=s=>s?s.split(' · ').map(id):[];
const b=new Map(),seq=lines(src[3]);
for(const line of lines(src[5])){
  const parts=line.split('|').map(s=>s.trim());
  assert.equal(parts.length,4,line);
  const [i,p,q,why]=parts;
  const links=q?q.split(',').map(Number):[];
  assert(p&&why&&subjects[+p]&&links.every(x=>x>0&&subjects[x])&&links.length<=2,line);
  assert(new Set([+p,...links]).size===1+links.length&&(+p||!links.length),line);
  assert(seq[i-1].startsWith(i+' | ')&&!b.has(+i),line);
  b.set(+i,{p:+p,l:links,why});
}
for(const v of [a.length,pilot.length,key.length,seq.length,b.size,new Set(key.map(k=>k[1])).size])assert.equal(v,300);
const same=(m,n)=>m.length===n.length&&m.every(s=>n.includes(s));
const rows=key.map(([n,uid],j)=>{
 const r=a[n-1],s=b.get(j+1),x=id(r.hypothese),y=s.p,l=asIds(r.liens),h=s.l;
 assert.equal(r.id,uid);assert.equal(+r.n,n);assert.equal(pilot[n-1].ID,uid);
 assert.equal(themes[x],r.parent);
 const t1=x?themes[x]:r.origine,t2=y?themes[y]:r.origine;
 const type=x===y?(same(l,h)?'Accord complet':'Liens seuls'):!x?'Abstention 1':!y?'Abstention 2':
 l.includes(y)&&h.includes(x)?'Inversion':l.includes(y)||h.includes(x)?'Priorité différente':'Autres principaux';
 return {...r,n,aveugle:j+1,x,y,l,h,type,t1,t2,sujet2:subjects[y],liens2:h.map(k=>subjects[k]).join(' · '),motif2:s.why};
}).sort((u,v)=>u.n-v.n);
const count=(f,z=rows)=>z.filter(f).length;
const stats=(strate,z)=>({strate,effectif:z.length,accord_principal:count(r=>r.x===r.y,z),
 double_abstention:count(r=>!r.x&&!r.y,z),abstention_unique:count(r=>!!r.x!==!!r.y,z),
 themes_differents:count(r=>r.t1!==r.t2,z),liens_seuls:count(r=>r.type==='Liens seuls',z),
 accord_complet:count(r=>r.type==='Accord complet',z)});
const bilan=[stats('Ensemble',rows),...Object.entries(Object.groupBy(rows,r=>r.strate)).map(([k,z])=>stats(k,z))];
const sum=f=>rows.reduce((n,r)=>n+f(r),0);
const mesures={lecture1:sum(r=>r.l.length),lecture2:sum(r=>r.h.length),communs:sum(r=>r.l.filter(s=>r.h.includes(s)).length),
 ab1:count(r=>!r.x),ab2:count(r=>!r.y),rp:count(r=>r.rp&&r.x!==r.y),avec2:count(r=>r.h.length),
 sport1:count(r=>r.x===93),sport2:count(r=>r.y===93),sportCommun:count(r=>r.x===93&&r.y===93),
 candidatsSport:new Set(rows.filter(r=>r.x===93&&r.y===93).map(r=>r.nom)).size};
const vue=rows.map(r=>({n:r.n,id:r.id,lecteur_aveugle_numero:r.aveugle,candidat:r.nom,titre:r.titre,
 comparaison:r.type,theme_different:r.t1===r.t2?'non':'oui',principal_1:r.hypothese,principal_2:r.sujet2,theme_1:r.t1,theme_2:r.t2,
 secondaires_1:r.liens,secondaires_2:r.liens2,motif_1:r.motif,motif_2:r.motif2,citation:r.texte,description:r.description,
 version:r.version,reponse_existante:r.rp,strate:r.strate,source:r.url}));
csv('comparaison.csv',vue);csv('par_strate.csv',bilan);
write('empreintes.sha256',src.map(f=>hash(f)+'  '+f+'\n').join(''));
console.table(bilan);console.log(mesures);
for(const [k,z] of Object.entries(Object.groupBy(rows,r=>r.type)))console.log(k,z.length);
for(const r of rows.filter(r=>r.x!==r.y))console.log(r.n,r.x+'>'+r.y,r.t1===r.t2?'=':'*',r.titre,r.motif2);
const notes=fs.existsSync(__dirname+'/avis_editorial.json')?JSON.parse(read('avis_editorial.json')):{};
assert.deepEqual(rows.filter(r=>r.type!=='Accord complet').map(r=>r.n),Object.keys(notes).map(Number));
csv('a_arbitrer.csv',vue.filter(r=>notes[r.n]).map(r=>({...r,avis_propose:notes[r.n]})));
const html=read('modele.html').replace('/*DONNEES*/',()=>JSON.stringify({rows,bilan,mesures,notes}).replaceAll('<','\\u003c'));
write('desaccords.html',html);

