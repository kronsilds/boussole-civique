// Lecture locale uniquement. Les CSV d'entrée utilisés ici ont tous leurs champs entre guillemets.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(path.resolve(__dirname,f),'utf8').replace(/^\uFEFF/,'');
const root='../../../../../../';
function csv(f){
 const rows=[];let row=[],s='',quoted=false;
 for(const ch of read(f).trimEnd()+'\n'){
  if(ch==='"'){quoted=!quoted;continue}
  if(!quoted&&ch===';'){row.push(s);s='';continue}
  if(!quoted&&ch==='\n'){rows.push([...row,s]);row=[];s='';continue}
  if(ch!=='\r')s+=ch;
 }
 assert(!quoted);
 const head=rows.shift();
 return rows.map(r=>{assert.equal(r.length,head.length);return Object.fromEntries(head.map((k,i)=>[k,r[i]]))});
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
const arbit=csv('../arbitrages/arbitrages.csv'),notes=csv('../arbitrages/notation/propositions.csv');
const base=new Map(Object.values(JSON.parse(read(root+'donnees/base_2027.json')).mesures).map(m=>[m.uid,m]));
const conditions=new Set(['G036','G067','G096','G198','G213','G250']);
const member=new Map(),versions=[],reg=[];
const num=x=>x==='—'?null:Number(x);
const weight=arr=>arr.reduce((s,p)=>s+api.weightOf(p),0);
for(const g of groups){
 const a=arbit.find(r=>r.id===g.g),n=notes.find(r=>r.groupe===g.g);
 assert.equal(!!g.attente,!!a);assert.equal(a?.lot==='R',!!n);
 g.lot=a?.lot??'P';g.items=g.membres.split(' ').map(id=>by.get(id));
 g.t=a?.parent??by.get(g.ref).t;
 if(a&&a.sujet_propose!=='-')assert.equal(grid.find(s=>s.cle===a.sujet_propose).parent,data.themes.find(t=>t.id===g.t).label);
 assert.equal(+g.max,Math.max(...g.items.map(api.weightOf)));
 assert(Math.abs(weight(g.items)-g.avant)<1e-8);
 let flags=[];
 for(const p of g.items){
  assert(!member.has(p.id)&&p.c===g.c);member.set(p.id,g);
  const m=base.get(p.id),prop=m.proposition;
  const change=prop.description!==p.desc||prop.title!==p.title;
  const status=m.statut!=='active'?m.statut:change?(g.g==='G250'?'complément vérifié':'texte modifié'):'';
  if(status&&status!=='complément vérifié')flags.push(status);
  versions.push({g:g.g,id:p.id,statut:m.statut,controle:status,a_annoter:+m.a_annoter,export:p.desc,base:prop.description});
 }
 g.code=n?.lecture;
 const empty=['hors','neutre'].includes(g.code);
 const reason=['N','V','F'].includes(g.lot)?'sans note initiale':empty?'absence proposée':g.code==='attente'?'ouvert':
  flags.length?'version':conditions.has(g.g)?'condition':'retenu';
 g.reason=reason;
 if(n&&!empty&&g.code!=='attente'){
  g.x=num(n.eco_propose);g.y=num(n.societe_propose);
  assert([g.x,g.y].every(z=>z===null||Number.isFinite(z)));
 }
 reg.push({g:g.g,c:g.c,decision:g.decision,lot:g.lot,ancien_prudent:+!g.attente,sort:reason,controle:flags.join(' '),
  membres:g.membres,reference:g.ref,sujet:a?.sujet_propose,theme_test:g.t,eco_Q2:g.x,societe_Q2:g.y,
  poids_avant:+g.avant,poids_consolide:reason==='retenu'?+g.max:+g.avant});
}
assert.equal(member.size,218);assert.equal(groups.length,108);
const scenarios={},cands=[],bulles=[],summary=[];
const visible=new Set(pilot.rows.map(r=>by.get(r.id).c));
const diff=(a,b)=>a==null||b==null?null:b-a;
const save=(file,rows)=>{
 const lines=[Object.keys(rows[0]),...rows.map(r=>Object.values(r))];
 fs.writeFileSync(path.join(__dirname,file+'.csv'),'\uFEFF'+lines.map(r=>r.map(v=>'"'+String(typeof v==='number'?+v.toFixed(7):v??'').replaceAll('"','""')+'"').join(';')).join('\r\n')+'\r\n');
};
function sim(nom,active,stage=3,clear=false){
 const selected=groups.filter(active),chosen=new Set(selected);
 const units=ps.flatMap(p=>{
  const g=member.get(p.id);
  if(clear&&g?.reason==='absence proposée'&&!reg.find(r=>r.g===g.g).controle)
   return [{...p,v:{...p.v,eco:null,soc:null,ouverture:null}}];
  if(!chosen.has(g))return [p];
  if(stage===3&&g.ref!==p.id)return [];
  const u={...p,t:g.t};
  if(stage>=2&&g.lot==='R'){
   u.v={...p.v,eco:g.x,soc:g.g==='G036'?g.y:null,ouverture:g.g==='G036'?null:g.y};
   assert.equal(api.x(u),g.x);assert.equal(api.y(u),g.y);
  }
  if(stage===3)u.plafond=+g.max;
  return [u];
 });
 const stars=api.buildStars(units),b=new Map(stars.map(s=>[s.key,s])),c=new Map(api.centres(stars).map(z=>[z.c,z]));
 const start=scenarios.pilote??{b,c};
 scenarios[nom]={b,c};
 for(const {id,name} of data.candidates){
  const before=ps.filter(p=>p.c===id),after=units.filter(p=>p.c===id),gs=selected.filter(g=>g.c===id);
  if(stage===3){
   assert.equal(before.length-after.length,gs.reduce((s,g)=>s+g.items.length-1,0));
   assert(Math.abs(weight(before)-weight(after)-gs.reduce((s,g)=>s+(g.avant-g.max),0))<1e-7);
  }
  const a=start.c.get(id),z=c.get(id),old=scenarios.prudent?.c.get(id);
  let peak=0,zone='',alerts=0,changed=0;
  for(const key of new Set([...start.b.keys(),...b.keys()])){
   if(!key.startsWith(id+'|'))continue;
   const v=start.b.get(key),w=b.get(key);
   if(v&&w&&v.n===w.n&&v.props.every((p,i)=>p===w.props[i]))continue;
   changed++;
   const r={scenario:nom,c:id,theme:key.split('|')[1],avant:v?.n??0,apres:w?.n??0};
   for(const [k,l] of [['sx','eco'],['sy','societe']]){
    const x=v?.[k],y=w?.[k],d=diff(x?.c,y?.c);
    if(Math.abs(d)>peak){peak=Math.abs(d);zone=r.theme+' '+l}
    const alert=x&&!y?'perdu':!x&&y?'apparu':Math.abs(d)>=10?'≥10':'';
    if(alert)alerts++;
    Object.assign(r,{[l+'_avant']:x?.c,[l+'_apres']:y?.c,[l+'_delta']:d,[l+'_n_avant']:x?.n??0,[l+'_n_apres']:y?.n??0,
     [l+'_alerte']:alert,[l+'_poids_avant']:x?api.themeWeight(v,x.n):0,[l+'_poids_apres']:y?api.themeWeight(w,y.n):0});
   }
   bulles.push(r);
  }
  cands.push({scenario:nom,c:id,name,visible:+visible.has(id),groupes:groups.filter(g=>g.c===id).length,testes:gs.length,
   textes:before.length,unites:after.length,poids:weight(after),eco_avant:a?.x,eco_apres:z?.x,delta_eco:diff(a?.x,z?.x),
   societe_avant:a?.y,societe_apres:z?.y,delta_societe:diff(a?.y,z?.y),depuis_prudent_eco:diff(old?.x,z?.x),
   depuis_prudent_societe:diff(old?.y,z?.y),bulles:changed,alertes:alerts,max_bulle:peak,zone});
 }
 for(const scope of ['tous','visibles']){
  const rows=cands.filter(r=>r.scenario===nom&&(scope==='tous'||r.visible));
  const sum=k=>rows.reduce((s,r)=>s+r[k],0);
  summary.push({scenario:nom,scope,groupes:sum('testes'),unites:sum('unites'),poids:sum('poids'),candidats:rows.filter(r=>r.bulles).length,bulles:sum('bulles'),alertes:sum('alertes'),
   max_centre:Math.max(...rows.flatMap(r=>[Math.abs(r.delta_eco),Math.abs(r.delta_societe)])),max_bulle:Math.max(...rows.map(r=>r.max_bulle))});
 }
}
const main=g=>g.reason==='retenu',extended=g=>main(g)||g.reason==='condition';
sim('pilote',()=>false);sim('prudent',g=>!g.attente);
sim('sujets',main,1);sim('notes',main,2);sim('consolidé',main);
sim('conditions',extended);sim('absences',main,3,true);
sim('cumul',extended,3,true);
sim('sans_attente',g=>main(g)&&g.items.every(p=>!base.get(p.id).a_annoter));
const byScenario=(c,s)=>cands.find(r=>r.c===c&&r.scenario===s);
const steps=data.candidates.map(({id:c,name})=>{
 const r={c,name};
 for(const axis of ['eco','societe']){
  let prev=null;
  for(const s of ['pilote','sujets','notes','consolidé']){
   const value=byScenario(c,s)[axis+'_apres'];
   r[axis+'_'+s]=value;
   if(s!=='pilote')r[axis+'_effet_'+s]=diff(prev,value);
   prev=value;
  }
 }
 return r;
});
save('etapes',steps);
const f=x=>x==null?'—':Math.abs(x)<.005?'0':(x>0?'+':'')+x.toFixed(2).replace('.',',');
const pair=(r,p='delta_')=>f(r[p+'eco'])+' / '+f(r[p+'societe']);
const table=cands.filter(r=>r.scenario==='consolidé').map(r=>
 '| '+[r.name,r.testes+' / '+r.groupes,r.textes+' → '+r.unites,pair(r),pair(r,'depuis_prudent_'),pair(byScenario(r.c,'cumul'))].join(' | ')+' |');
fs.writeFileSync(path.join(__dirname,'comparatif.md'),[
 '# Impact par candidature','',
 'Les écarts sont exprimés en points Économie / Société au centre du candidat, arrondis au centième. Un tiret indique un centre indisponible. Les unités et les groupes retenus correspondent au scénario consolidé. La dernière colonne teste en plus les six hypothèses conditionnelles et les douze absences de note compatibles avec le contrôle des versions.','',
 '| Candidature | Retenus / groupes | Textes → unités | Consolidé − pilote | Consolidé − prudent | Cumul − pilote |',
 '|---|---:|---:|---:|---:|---:|',...table,'',
 'Ruffin et Tondelier sont inclus dans le corpus complet et exclus du périmètre visible. Batho ne dispose pas de texte. Kazib reste sans centre à deux axes. Voir la [méthode](README.md) et les [coordonnées complètes](candidats.csv).',''
].join('\n'));
for(const r of csv('../candidats.csv').filter(r=>r.scenario==='prudent')){
 const z=cands.find(x=>x.scenario==='prudent'&&x.c===r.c);
 assert.equal(z.unites,+r.unites);
 for(const k of ['eco_avant','eco_apres','societe_avant','societe_apres'])
  assert(r[k]===''?z[k]==null:Math.abs(z[k]-r[k])<1e-6);
}
for(const [k,v] of Object.entries(pilot.cartes.apres.bulles)){
 const s=scenarios.pilote.b.get(k);
 assert.deepEqual([s.n,s.sx?.c??null,s.sy?.c??null,s.sx?.n??null,s.sy?.n??null],v);
}
save('candidats',cands);save('bulles',bulles);save('groupes',reg);save('versions',versions);save('synthese',summary);
console.table(summary);
