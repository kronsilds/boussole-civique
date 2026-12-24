// Étude autonome, sans dépendance réseau, écrit seulement les tableaux voisins.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict'), hash=s=>require('node:crypto').createHash('sha256').update(s).digest('hex');
const read=f=>fs.readFileSync(path.resolve(__dirname,'../../../../..',f),'utf8');
const source=read('donnees/donnees_interface_2027.json');
assert.equal(hash(source),'4db8218fa115063dc3f17a071d1a17417de52fb4a6b216b3fdc4fb5de3d35372','Export changé, revalider la lecture');
const data=JSON.parse(source), pairs=require('./lecture.json');
const pilot=JSON.parse(read(__dirname+'/../../simulation_pilote/comparatif.html').split('grid,cartes,noms,themes}=')[1].split(';\nconst $=')[0]);
const dest=new Map(pilot.rows.map(r=>[r.id,r.apres]));
const ctx=vm.createContext({document:{addEventListener(){}},location:{search:''},URLSearchParams,matchMedia:()=>({matches:false}),data});
for(const f of ['etat','donnees','rendu'])vm.runInContext(read('web/constellation/'+f+'.js'),ctx);
const api=vm.runInContext(`D=data; CANDS=new Map(D.candidates.map(c=>[c.id,c])); buildAxes(D.schema);
if(state.x!=='eco'||state.y!=='culturel'||state.stat!=='robust'||!state.weighted)throw Error('Réglages différents');
const oldWeight=weightOf; weightOf=p=>p.plafond??oldWeight(p);
({buildStars,centres,themeWeight,weightOf,x:AXES[state.x].get,y:AXES[state.y].get})`,ctx);
const ps=data.proposals.map(p=>({...p,t:dest.get(p.id)??p.t})), by=new Map(ps.map(p=>[p.id,p]));
const visible=new Set(pilot.rows.map(r=>by.get(r.id).c));
assert.equal(visible.size,20);assert.equal(dest.size,300);
assert.equal(pairs.length,308);assert.equal(new Set(pairs.flatMap(r=>[r.a,r.b])).size,575);
const groups=[],member=new Map(),details=[],reviews=[];
for(const [i,r] of pairs.entries()){
 assert.equal(i+1,r.n);assert.equal(r.priorite,i<28?'A':'B');
 assert.equal(by.get(r.a).c,by.get(r.b).c);
 if(!r.reference)continue;
 assert([r.a,r.b].includes(r.reference));
 // Deux triplets vérifiés séparément, sans propagation automatique.
 if([186,210,234].includes(r.n))continue;
 const lines=(r.n===79?[79,186]:r.n===198?[198,210,234]:[r.n]).map(n=>pairs[n-1]);
 const ids=[...new Set(lines.flatMap(q=>[q.a,q.b]))], rows=ids.map(id=>by.get(id));
 const g='G'+String(r.n).padStart(3,'0'),ref=by.get(r.reference);
 const motifs=[]; let axes=0;
 if(rows.some(p=>p.t!==ref.t))motifs.push('thème');
 for(const [name,get] of [['Économie',api.x],['Société',api.y]]){
  const v=rows.map(p=>get(p));
  if(v.every(x=>x==null))continue;
  axes++;
  if(v.some(x=>x==null))motifs.push(name+' incomplet');
  else if(Math.max(...v)-Math.min(...v)>=10)motifs.push(name+' écart ≥10');
 }
 if(!axes)motifs.push('aucune note');
 const w=rows.map(p=>api.weightOf(p)),max=Math.max(...w);
 const group={g,c:ref.c,paires:lines.map(q=>q.n).join(' '),decision:r.motif,ref:ref.id,
  membres:ids.join(' '),n:ids.length,axes,avant:w.reduce((a,b)=>a+b,0),max,attente:motifs.join(' + ')};
 groups.push(group);
 for(const p of rows){
  assert(!member.has(p.id));assert.equal(p.c,ref.c);member.set(p.id,group);
  details.push({g,id:p.id,reference:p===ref?1:0,theme:p.t,poids:api.weightOf(p),eco:api.x(p),societe:api.y(p),
   titre:p.title,description:p.desc,citation:p.quote,url:p.url,page:p.page,date:p.date});
 }
}
for(const r of pairs){
 const a=by.get(r.a),b=by.get(r.b),g=member.get(a.id);
 assert.equal(!!g&&g===member.get(b.id),r.avis==='reprise');
 reviews.push({...r,c:a.c,groupe:r.reference?g.g:'',titre_a:a.title,titre_b:b.title,description_a:a.desc,description_b:b.desc,
 citation_a:a.quote,citation_b:b.quote,url_a:a.url,url_b:b.url});
}
function calc(active){
 const units=ps.flatMap(p=>{
  const g=member.get(p.id);
  if(!g||!active(g))return [p];
  return p.id===g.ref?[{...p,plafond:g.max}]:[];
 });
 const stars=api.buildStars(units);
 return {units,stars:new Map(stars.map(s=>[s.key,s])),centres:new Map(api.centres(stars).map(c=>[c.c,c]))};
}
const base=calc(()=>false),candidates=[],bubbles=[];
for(const [k,v] of Object.entries(pilot.cartes.apres.bulles)){
 const s=base.stars.get(k);
 assert.deepEqual([s.n,s.sx?.c??null,s.sy?.c??null,s.sx?.n??null,s.sy?.n??null],v);
}
const sum=arr=>arr.reduce((s,p)=>s+api.weightOf(p),0);
const diff=(a,b)=>a==null||b==null?null:b-a;
for(const [scenario,active] of [['strict',g=>!g.attente&&g.axes===2],['prudent',g=>!g.attente],['exploratoire',()=>true]]){
 const after=calc(active);
 for(const {id:c,name} of data.candidates){
  const before=ps.filter(p=>p.c===c),units=after.units.filter(p=>p.c===c);
  const gs=groups.filter(g=>g.c===c),used=gs.filter(active);
  assert.equal(before.length-units.length,used.reduce((s,g)=>s+g.n-1,0));
  assert(Math.abs(sum(before)-sum(units)-used.reduce((s,g)=>s+g.avant-g.max,0))<1e-8);
  const a=base.centres.get(c),b=after.centres.get(c);
  let peak=0,zone='',changed=0;
  for(const [k,s] of base.stars){
   if(s.c!==c)continue;
   const t=after.stars.get(k);
   if(t?.n===s.n&&s.props.every(p=>!member.has(p.id)||!active(member.get(p.id))))continue;
   const row={scenario,c,theme:s.t,textes:s.n,unites:t?.n??0};
   for(const [axis,key] of [['eco','sx'],['societe','sy']]){
    const x=s[key],y=t?.[key],delta=diff(x?.c,y?.c);
    if(Math.abs(delta)>peak){peak=Math.abs(delta);zone=s.t+' '+axis}
    Object.assign(row,{[axis+'_n_avant']:x?.n??0,[axis+'_n_apres']:y?.n??0,[axis+'_avant']:x?.c,[axis+'_apres']:y?.c,
     [axis+'_delta']:delta,[axis+'_moy_avant']:x?.mean,[axis+'_moy_apres']:y?.mean,
     [axis+'_poids_avant']:x?api.themeWeight(s,x.n):0,[axis+'_poids_apres']:y?api.themeWeight(t,y.n):0,
     [axis+'_alerte']:[x&&!y?'perdu':!x&&y?'apparu':'',Math.abs(delta)>=10?'≥10':'',y&&y.n<5?'<5':''].filter(Boolean).join(' ')});
   }
   bubbles.push(row);changed++;
  }
  candidates.push({scenario,c,name,visible:+visible.has(c),paires:reviews.filter(r=>r.c===c).length,groupes:gs.length,retenus:used.length,
   textes:before.length,unites:units.length,poids_avant:sum(before),poids_apres:sum(units),bulles_touchees:changed,
   eco_avant:a?.x,eco_apres:b?.x,delta_eco:diff(a?.x,b?.x),societe_avant:a?.y,societe_apres:b?.y,delta_societe:diff(a?.y,b?.y),
   max_bulle:peak,zone});
 }
}
function csv(name,l){
 const s=[Object.keys(l[0]),...l.map(r=>Object.values(r))].map(r=>r.map(x=>'"'+String(typeof x==='number'?+x.toFixed(6):x??'').replaceAll('"','""')+'"').join(';')).join('\r\n');
 fs.writeFileSync(__dirname+'/'+name+'.csv','\uFEFF'+s+'\r\n');
}
csv('paires_relues',reviews);csv('groupes',groups);csv('membres',details);csv('candidats',candidates);csv('bulles',bubbles);
console.log(groups.length,details.length,candidates.length,bubbles.length);
