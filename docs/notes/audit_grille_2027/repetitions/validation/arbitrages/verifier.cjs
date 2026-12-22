// Lecture locale uniquement. Les CSV d'entrée utilisés ici ont tous leurs champs entre guillemets.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(path.resolve(__dirname,f),'utf8').replace(/^\uFEFF/,'');
const root='../../../../../../';
function csv(f){
 const [head,...rows]=read(f).trim().split(/\r?\n/).map(line=>line.slice(1,-1).split('";"').map(v=>v.replaceAll('""','"')));
 return rows.map(row=>{assert.equal(row.length,head.length);return Object.fromEntries(head.map((k,i)=>[k,row[i]]))});
}
const raw=read(root+'donnees/donnees_interface_2027.json');
assert.equal(require('node:crypto').createHash('sha256').update(raw).digest('hex'),'4db8218fa115063dc3f17a071d1a17417de52fb4a6b216b3fdc4fb5de3d35372');
const data=JSON.parse(raw),groups=csv('../groupes.csv'),grid=csv('../../../simulation_pilote/grille.csv');
const pilot=JSON.parse(read('../../../simulation_pilote/comparatif.html').split('grid,cartes,noms,themes}=')[1].split(';\nconst $=')[0]);
const dest=new Map(pilot.rows.map(r=>[r.id,r.apres]));
const ctx=vm.createContext({document:{addEventListener(){}},location:{search:''},URLSearchParams,matchMedia:()=>({matches:false}),data});
for(const f of ['etat','donnees','rendu'])vm.runInContext(read(root+'web/constellation/'+f+'.js'),ctx);
const api=vm.runInContext(`D=data; CANDS=new Map(D.candidates.map(c=>[c.id,c])); buildAxes(D.schema);
if(state.x!=='eco'||state.y!=='culturel'||state.stat!=='robust'||!state.weighted)throw Error('Réglages différents');
const oldWeight=weightOf; weightOf=p=>p.plafond??oldWeight(p);
({buildStars,centres,themeWeight,weightOf,x:AXES[state.x].get,y:AXES[state.y].get})`,ctx);
const ps=data.proposals.map(p=>({...p,t:dest.get(p.id)??p.t})),by=new Map(ps.map(p=>[p.id,p]));
const suspended=groups.filter(g=>g.attente),accepted=groups.filter(g=>!g.attente);
const cases=read('avis.txt').trim().split(/\r?\n/).map(line=>{
 const [n,lot,key,avis]=line.split('|'),g=suspended.find(x=>+x.g.slice(1)===+n);
 const s=grid.find(x=>x.cle===key),t=key==='-'?null:data.themes.find(t=>t.label===s.parent).id;
 const items=g.membres.split(' ').map(id=>by.get(id));
 assert.equal(['N','V','F'].includes(lot),g.axes==='0');
 assert.equal(lot==='T',g.attente==='thème');
 assert.equal(Math.max(...items.map(api.weightOf)),+g.max);
 return {...g,lot,key,t,avis,items};
});
assert.equal(new Set(cases.map(g=>g.g)).size,72);assert.equal(cases.length,72);assert.equal(accepted.length,36);
function calc(extra){
 const index=new Map();
 for(const g of [...accepted,...extra])for(const id of g.membres.split(' ')){assert(!index.has(id));index.set(id,g)}
 const units=ps.flatMap(p=>{
  const g=index.get(p.id);
  if(!g)return [p];
  if(g.themeOnly)return [{...p,t:g.t}];
  if(g.ref!==p.id)return [];
  const ref=g.variant?by.get(g.variant):p;
  return [{...ref,t:g.t??p.t,plafond:+g.max}];
 });
 const stars=api.buildStars(units);
 return {n:units.length,b:new Map(stars.map(s=>[s.key,s])),c:new Map(api.centres(stars).map(c=>[c.c,c]))};
}
const base=calc([]);assert.equal(base.n,14803);
for(const r of csv('../candidats.csv').filter(r=>r.scenario==='prudent')){
 const c=base.c.get(r.c);
 if(c){assert(Math.abs(c.x-r.eco_apres)<1e-6);assert(Math.abs(c.y-r.societe_apres)<1e-6)}
 else assert(!r.eco_apres&&!r.societe_apres);
}
const effects=[],register=[],details=[];
const delta=(a,b)=>a==null||b==null?null:b-a;
function compare(name,extra){
 const after=calc(extra);
 for(const key of new Set([...base.b.keys(),...after.b.keys()])){
  const [c,t]=key.split('|'),s=base.b.get(key),z=after.b.get(key);
  if(!extra.some(g=>g.c===c&&(g.t===t||g.items.some(p=>p.t===t))))continue;
  const row={test:name,c,t,unites_avant:s?.n??0,unites_apres:z?.n??0};
  for(const [k,a] of [['sx','eco'],['sy','societe']]){
   const x=s?.[k],y=z?.[k];
   Object.assign(row,{[a+'_avant']:x?.c,[a+'_apres']:y?.c,[a+'_delta']:delta(x?.c,y?.c),
    [a+'_n_avant']:x?.n??0,[a+'_n_apres']:y?.n??0,[a+'_poids_avant']:x?api.themeWeight(s,x.n):0,[a+'_poids_apres']:y?api.themeWeight(z,y.n):0});
  }
  effects.push({...row,centre_eco:delta(base.c.get(c)?.x,after.c.get(c)?.x),centre_societe:delta(base.c.get(c)?.y,after.c.get(c)?.y)});
 }
 if(name.startsWith('lot'))console.log(name,extra.length,after.n);
}
for(const g of cases){
 const {g:id,lot,c,decision,membres,ref,attente,key,t,avis,items}=g;
 const other=['sov','ecolo'].filter(k=>{
  const v=items.map(p=>p.v[k]);return v.some(x=>x!=null)&&(v.some(x=>x==null)||Math.max(...v)-Math.min(...v)>=10);
 });
 const fmt=get=>items.map(p=>get(p)??'—').join(' / ');
 register.push({id,lot,c,decision,membres,ref,attente,themes:fmt(p=>p.t),sujet_propose:key,parent:t??'repli',
  eco:fmt(api.x),societe:fmt(api.y),autres_alertes:other.join(' '),avis});
 for(const p of items)details.push({id,fiche:p.id,reference:+(p.id===ref),publie:data.proposals.find(x=>x.id===p.id).t,pilote:p.t,sujet_export:p.st,
  eco:api.x(p),societe:api.y(p),libertes:p.v.soc,ouverture:p.v.ouverture,souverainete:p.v.sov,ecologie:p.v.ecolo,
  explication_eco:p.expl?.eco,explication_libertes:p.expl?.soc,explication_ouverture:p.expl?.ouverture,
  poids:api.weightOf(p),description:p.desc,citation:p.quote,source:p.url});
 if(!t&&new Set(items.map(p=>p.t)).size>1)continue;
 compare(id,[g]);
 if(t&&items.some(p=>p.t!==t))compare(id+' thème seul',[{...g,themeOnly:true}]);
 if(lot==='R')for(const p of items.filter(p=>p.id!==ref))compare(id+' '+p.id,[{...g,variant:p.id}]);
}
compare('lot limité',cases.filter(g=>g.lot==='T'&&!['G008','G030'].includes(g.g)));
compare('lot T',cases.filter(g=>g.lot==='T'));
compare('lot T+N',cases.filter(g=>'TN'.includes(g.lot)));
function save(f,l){
 const s=[Object.keys(l[0]),...l.map(r=>Object.values(r))].map(r=>r.map(x=>'"'+String(typeof x==='number'?+x.toFixed(6):x??'').replaceAll('"','""')+'"').join(';')).join('\r\n');
 fs.writeFileSync(path.join(__dirname,f+'.csv'),'\uFEFF'+s+'\r\n');
}
save('arbitrages',register);save('pieces',details);save('tests',effects);
