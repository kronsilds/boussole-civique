// Calcul isolé en mémoire. Aucun export de production n'est écrit.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../../..'),read=p=>fs.readFileSync(path.resolve(root,p),'utf8');
const data=JSON.parse(read('donnees/donnees_interface_2027.json'));
const pilot=JSON.parse(read(__dirname+'/../simulation_pilote/comparatif.html').split('grid,cartes,noms,themes}=')[1].split(';\nconst $=')[0]);
const dest=new Map(pilot.rows.map(r=>[r.id,r.apres]));
const ctx=vm.createContext({document:{addEventListener(){}},location:{search:''},URLSearchParams,matchMedia:()=>({matches:false}),data});
for(const f of ['etat','donnees','rendu'])vm.runInContext(read('web/constellation/'+f+'.js'),ctx);
const raw=vm.runInContext(`D=data; CANDS=new Map(D.candidates.map(c=>[c.id,c])); buildAxes(D.schema);
if(state.x!=='eco'||state.y!=='culturel'||state.stat!=='robust'||!state.weighted)throw Error('Réglages différents');
visibleProps().filter(p=>p.c==='kazib').map(p=>({...p,w:weightOf(p)*50,x:AXES[state.x].get(p),y:AXES[state.y].get(p)}))`,ctx);
const ps=Array.from(raw,p=>({...p,t:dest.get(p.id)??p.t,i:+p.id.slice(-4)}));
assert.equal(ps.length,23);assert(ps.every(p=>p.y==null));
const stats=vm.runInContext('stats',ctx);
const total=[17,18,19],heures=[1,6,22];
const plans=[
 ['Référence pilote',[]],
 ['Total seul',[total]],
 ['Deux décisions',[total,heures]],
 ['Partage proportionnel',[total,heures],true],
 ['Hypothèse large',[total,[1,2,3,6,9,22],[20,21]]]
];
const result=[],details=[];
for(const [nom,clusters,partage] of plans){
 const included=clusters.flat();
 assert.equal(new Set(included).size,included.length);
 const groupes=[...clusters,...ps.filter(p=>!included.includes(p.i)).map(p=>[p.i])];
 const units=groupes.map(g=>{
   const members=g.map(i=>ps.find(p=>p.i===i)),rep=members[0];
   assert(members.every(p=>p.t===rep.t));
   const w=Math.max(...members.map(p=>p.w)),sum=members.reduce((n,p)=>n+p.w,0);
   const vals=[];
   for(const p of members){
     const effectif=partage?p.w*w/sum:p===rep?w:0;
     if(p.x!=null&&effectif)vals.push([p.x,effectif/50]);
     details.push({scenario:nom,id:p.id,titre:p.title,theme:p.t,representant:rep.id,poids_initial:p.w,poids_simule:effectif,eco:p.x,citation:p.quote});
   }
   assert(members.length===1||members.every(p=>p.x!=null));
   return {g,t:rep.t,w,vals};
 });
 for(const t of ['economie','emploi','institutions']){
   const u=units.filter(a=>a.t===t),v=u.flatMap(a=>a.vals),w=u.reduce((n,a)=>n+a.w,0);
   const sx=v.length?stats(v):null,n=u.filter(a=>a.vals.length).length;
   if(!clusters.length){
     const ref=pilot.cartes.apres.bulles['kazib|'+t];
     assert.equal(ref[0],u.length);assert.equal(ref[1],sx?.c??null);assert.equal(ref[3]??0,n);
   }
   const share=v.reduce((n,a)=>n+a[1]*50,0);
   const cible=t==='economie'?total:heures;
   const masse=details.filter(p=>p.scenario===nom&&cible.includes(+p.id.slice(-4))).reduce((s,p)=>s+p.poids_simule,0);
   result.push({scenario:nom,theme:t,textes:ps.filter(p=>p.t===t).length,unites:u.length,notes:n,poids_note:share,
   part_trio_pct:share?100*masse/share:null,eco_robuste:sx?.c,moyenne_simple_ponderee:sx?.mean,
   poids_theme:n?w/50/u.length*Math.sqrt(n):0});
 }
}
function csv(name,l){
 const s=[Object.keys(l[0]),...l.map(r=>Object.values(r))].map(r=>r.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(';')).join('\r\n');
 fs.writeFileSync(__dirname+'/'+name+'.csv','\uFEFF'+s+'\r\n')
}
csv('simulation',result);csv('kazib_detail',details);
const tests=[];
for(const omit of [[],[16],[23],[16,23]]){
 for(const w of [146,110,109,108,65]){
  const v=ps.filter(p=>p.t==='economie'&&![18,19,...omit].includes(p.i)).map(p=>[p.x,(p.i===17?w:p.w)/50]);
  const z=stats(v);
  tests.push({omis:omit.join(' + ')||'aucun',poids_Total:w,eco_robuste:z.c,moyenne_ponderee:z.mean});
 }
}
csv('sensibilite',tests);
assert(Math.abs(tests[0].eco_robuste-result[0].eco_robuste)<1e-10);
assert(Math.abs(tests[4].eco_robuste-result[3].eco_robuste)<1e-10);
for(const r of result)console.log(Object.values(r).map(x=>typeof x==='number'?x.toFixed(2):x).join(' '));

