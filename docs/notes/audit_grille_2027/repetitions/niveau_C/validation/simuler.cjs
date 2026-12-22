// Simulation locale du niveau C ajouté au scénario consolidé. Lit les sources, n'écrit que les CSV de ce dossier.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(path.resolve(__dirname,f),'utf8').replace(/^\uFEFF/,'');
const root='../../../../../../',AB='../../validation/consolidation/',GR='../../../simulation_pilote/';
function csv(f){
 const t=read(f),rows=[];let row=[],s='',q=false;
 for(let i=0;i<t.length;i++){
  const ch=t[i];
  if(q){if(ch==='"'){if(t[i+1]==='"'){s+='"';i++}else q=false}else s+=ch;continue}
  if(ch==='"')q=true;
  else if(ch===';'){row.push(s);s=''}
  else if(ch==='\n'){rows.push([...row,s]);row=[];s=''}
  else if(ch!=='\r')s+=ch;
 }
 if(s||row.length)rows.push([...row,s]);
 const head=rows.shift();
 return rows.map(r=>{assert.equal(r.length,head.length,f);return Object.fromEntries(head.map((k,i)=>[k,r[i]]))});
}
const raw=read(root+'donnees/donnees_interface_2027.json');
assert.equal(require('node:crypto').createHash('sha256').update(raw).digest('hex'),'4db8218fa115063dc3f17a071d1a17417de52fb4a6b216b3fdc4fb5de3d35372');
const data=JSON.parse(raw);
const pilot=JSON.parse(read(GR+'comparatif.html').split('grid,cartes,noms,themes}=')[1].split(';\nconst $=')[0]);
const dest=new Map(pilot.rows.map(r=>[r.id,r.apres]));
const ctx=vm.createContext({document:{addEventListener(){}},location:{search:''},URLSearchParams,matchMedia:()=>({matches:false}),data});
for(const f of ['etat','donnees','rendu'])vm.runInContext(read(root+'web/constellation/'+f+'.js'),ctx);
const api=vm.runInContext(`D=data; CANDS=new Map(D.candidates.map(c=>[c.id,c])); buildAxes(D.schema);
if(state.x!=='eco'||state.y!=='culturel'||state.stat!=='robust'||!state.weighted)throw Error('Réglages différents');
const oldWeight=weightOf; weightOf=p=>p.plafond??oldWeight(p);
({buildStars,centres,weightOf,x:AXES[state.x].get,y:AXES[state.y].get})`,ctx);
const PS=data.proposals.map(p=>({...p,t:dest.get(p.id)??p.t})),by=new Map(PS.map(p=>[p.id,p]));
const ps=PS,themes=new Set(data.themes.map(t=>t.id));
const visible=new Set(pilot.rows.map(r=>by.get(r.id).c));
const base=new Map(Object.values(JSON.parse(read(root+'donnees/base_2027.json')).mesures).map(m=>[m.uid,m]));
const num=x=>x===''||x==='='||x==null?undefined:Number(x);
const make=o=>{
 o.items=o.ids.map(id=>{assert(by.has(id),id);return by.get(id)});
 assert(o.items.every(p=>p.c===o.items[0].c)&&o.ids.includes(o.ref)&&(themes.has(o.t)||o.sort==='sans note initiale'),o.g+' '+o.t);
 o.c=o.items[0].c;o.avant=o.items.reduce((s,p)=>s+api.weightOf(p),0);o.max=Math.max(...o.items.map(api.weightOf));
 return o;
};
// Groupes A et B tels que consolidés. Une lecture Q2 pose les deux axes, sinon la référence garde ses notes.
const ab=csv(AB+'groupes.csv').map(r=>make({ab:true,g:r.g,ids:r.membres.split(' '),ref:r.reference,t:r.theme_test,sort:r.sort,
 notes:r.lot==='R'&&r.sort==='retenu',x:num(r.eco_Q2),y:num(r.societe_Q2)}));
const lines=read('arbitrages.txt').split(/\r?\n/).filter(l=>l&&!l.startsWith('#')).map(l=>l.split('|'));
const reg=new Map(csv('../groupes.csv').map(r=>[r.groupe,r])),pairs=new Map(csv('../paires_relues.csv').map(r=>[r.paire,r]));
const C=[],opt=[];
for(const l of lines){
 if(l[0].endsWith('+')){
  const r=pairs.get(l[0].slice(0,-1));assert.notEqual(r.avis,'reprise');
  opt.push(make({g:l[0],ids:[r.a,r.b],ref:l[1],t:l[2]==='='?by.get(l[1]).t:l[2],sort:'rouverte',motif:l[3]}));continue;
 }
 const [g,sort,t,x,y,motif]=l,r=reg.get(g);assert(r,g);
 C.push(make({g,ids:r.membres.split(' '),ref:r.reference,t:t==='='?by.get(r.reference).t:t,sort,x:num(x),y:num(y),
  notes:x!=='='||y!=='=',motif,nature:r.nature,propose:r.parent_propose}));
}
assert.equal(C.length,44);assert.equal(new Set(C.map(g=>g.g)).size,44);
// Convention des niveaux A et B : un thème concordant est conservé, un thème divergent est tranché.
for(const g of [...C,...opt]){
 const ts=new Set(g.items.map(p=>p.t));
 if(['retenu','condition','rouverte'].includes(g.sort)&&ts.size===1&&g.g!=='C117')assert(ts.has(g.t),g.g);
}
const units=(list,effaces=new Set(),ps=PS)=>{
 const m=new Map();
 for(const g of list)for(const id of g.ids){assert(!m.has(id),id+' en double');m.set(id,g)}
 return ps.flatMap(p=>{
  if(effaces.has(p.id))return [{...p,v:{...p.v,eco:null,soc:null,ouverture:null}}];
  const g=m.get(p.id);if(!g)return [p];
  if(g.ref!==p.id)return [];
  const u={...p,t:g.t,plafond:g.max};
  if(g.notes){
   // Avis A et B : les deux axes sont remplacés. Avis C : seulement l'axe tranché.
   u.v=g.ab?{...p.v,eco:null,soc:null,ouverture:null}:{...p.v};
   if(g.x!==undefined)u.v.eco=g.x;
   if(g.y!==undefined){const k=p.v.soc!=null?'soc':'ouverture';u.v.soc=null;u.v.ouverture=null;u.v[g.g==='G036'?'soc':k]=g.y}
   if(g.x!==undefined)assert.equal(api.x(u),g.x);
   if(g.y!==undefined)assert.equal(api.y(u),g.y);
  }
  return [u];
 });
};
const run=us=>{const s=api.buildStars(us);return {us,b:new Map(s.map(x=>[x.key,x])),c:new Map(api.centres(s).map(z=>[z.c,z]))}};
const A=ab.filter(g=>g.sort==='retenu');
const plus=(sorts,o={})=>{
 const add=[...C.filter(g=>sorts.includes(g.sort)),...(o.opt?opt:[])].filter(o.garde??(()=>true)).map(g=>o.autre?.[g.g]?{...g,...o.autre[g.g]}:g);
 const remplace=new Set(add.map(g=>g.g));
 return [...A.filter(g=>!remplace.has(g.g)&&!(o.sans??[]).includes(g.g)),...add];
};
const ids=gs=>new Set(gs.flatMap(g=>g.ids));
const directs=new Set(C.filter(g=>g.sort==='retenu'&&!g.notes).map(g=>g.g));
const parent=Object.fromEntries(['C001','G087','C071','C123'].map(g=>[g,{t:data.themes.find(t=>t.label===reg.get(g).parent_propose).id}]));
const famille=x=>[...plus(['retenu'],{sans:['G030']}),make({g:'G030',ids:['m-philippe-0122','m-philippe-0321','m-philippe-0534','m-philippe-0535'],ref:'m-philippe-0122',t:'fiscalite',sort:'test',notes:true,x})];
const S={
 pilote:[],consolide_AB:A,
 C_direct:plus(['retenu'],{garde:g=>directs.has(g.g)}),
 C_recommande:plus(['retenu']),
 // Scénario validé le 22 décembre 2026 : G030 suspendu, six réserves rouvertes, C151 et les cinq conditions hors calcul.
 C_valide:plus(['retenu'],{sans:['G030'],opt:true,garde:g=>g.g!=='C151+'}),
 C_conditions:plus(['retenu','condition']),
 C_rouvertes:plus(['retenu'],{opt:true}),
 C_sans_G030:plus(['retenu'],{sans:['G030']}),
 C_parents_proposes:plus(['retenu'],{autre:parent}),
 C_absences:plus(['retenu']),
 C_sans_attente:plus(['retenu'],{garde:g=>g.ids.every(id=>!base.get(id).a_annoter)}),
 C_C083_a_17:plus(['retenu'],{autre:{C083:{x:17}}}),
 C117_immigration:plus(['retenu'],{autre:{}}).concat(C.filter(g=>g.g==='C117').map(g=>({...g,t:'immigration'}))),
 C117_services:plus(['retenu']).concat(C.filter(g=>g.g==='C117').map(g=>({...g,t:'services_publics'}))),
 C117_economie:plus(['retenu']).concat(C.filter(g=>g.g==='C117')),
  // Même exonération des jeunes parents dans quatre fiches, dont deux seulement forment G030.
 G030_famille_a_moins15:famille(-15),G030_famille_a_34:famille(34),
 maximum:plus(['retenu','condition'],{opt:true}),
};
for(const g of C.filter(g=>g.sort==='retenu'||g.sort==='condition'))S['seul_'+g.g]=[...A.filter(a=>a.g!==g.g),g];
for(const g of opt)S['seul_'+g.g]=[...A,g];
const effaces={C_absences:ids(C.filter(g=>g.sort==='absence'))};
const R=Object.fromEntries(Object.entries(S).map(([k,l])=>[k,{...run(units(l,effaces[k])),l}]));
const diff=(a,b)=>a==null||b==null?null:b-a;
const cands=[],bulles=[],synth=[];
function compare(nom,ref){
 const s=R[nom],z0=R[ref],rows=[];
 for(const {id,name} of data.candidates){
  const a=z0.c.get(id),z=s.c.get(id);let n=0,alertes=0,max=0,zone='';
  for(const key of new Set([...z0.b.keys(),...s.b.keys()])){
   if(!key.startsWith(id+'|'))continue;
   const v=z0.b.get(key),w=s.b.get(key),sig=q=>q?q.props.map(p=>[p.id,api.weightOf(p),api.x(p),api.y(p)].join()).join('|'):'';
   if(sig(v)===sig(w))continue;
   n++;const r={scenario:nom,reference:ref,c:id,theme:key.split('|')[1],fiches_avant:v?.n??0,fiches_apres:w?.n??0};
   for(const [k,l] of [['sx','eco'],['sy','societe']]){
    const x=v?.[k],y=w?.[k],d=diff(x?.c,y?.c),al=x&&!y?'perdu':!x&&y?'apparu':Math.abs(d)>=10?'≥10':'';
    if(al)alertes++;if(Math.abs(d)>max){max=Math.abs(d);zone=r.theme+' '+l}
    Object.assign(r,{[l+'_avant']:x?.c,[l+'_apres']:y?.c,[l+'_delta']:d,[l+'_n_avant']:x?.n??0,[l+'_n_apres']:y?.n??0,[l+'_alerte']:al});
   }
   bulles.push(r);
  }
  rows.push({scenario:nom,reference:ref,c:id,name,visible:+visible.has(id),unites:s.us.filter(p=>p.c===id).length,eco_avant:a?.x,eco_apres:z?.x,delta_eco:diff(a?.x,z?.x),
   societe_avant:a?.y,societe_apres:z?.y,delta_societe:diff(a?.y,z?.y),bulles:n,alertes,max_bulle:max,zone});
 }
 cands.push(...rows);
 for(const scope of ['tous','visibles']){
  const q=rows.filter(r=>scope==='tous'||r.visible),sum=k=>q.reduce((t,r)=>t+r[k],0),in_=p=>scope==='tous'||visible.has(p.c);
  synth.push({scenario:nom,reference:ref,scope,groupes:s.l.filter(g=>in_(g)).length,unites:sum('unites'),poids:s.us.filter(in_).reduce((t,p)=>t+api.weightOf(p),0),
   candidats_touches:q.filter(r=>r.bulles).length,bulles:sum('bulles'),alertes:sum('alertes'),max_centre:Math.max(...q.flatMap(r=>[Math.abs(r.delta_eco),Math.abs(r.delta_societe)])),max_bulle:Math.max(...q.map(r=>r.max_bulle))});
 }
}
compare('consolide_AB','pilote');
for(const k of Object.keys(S))if(!['pilote','consolide_AB'].includes(k)){compare(k,'consolide_AB');if(/^(C_|G030|maximum)/.test(k))compare(k,'pilote')}
// Le consolidé validé doit être retrouvé exactement.
for(const o of csv(AB+'candidats.csv').filter(r=>r.scenario==='consolidé')){
 const n=cands.find(r=>r.scenario==='consolide_AB'&&r.c===o.c);
 assert.equal(n.unites,+o.unites);assert.equal(n.bulles,+o.bulles);assert.equal(n.alertes,+o.alertes);
 for(const k of ['eco_avant','eco_apres','societe_avant','societe_apres'])assert(o[k]===''?n[k]==null:Math.abs(n[k]-o[k])<1e-6,o.c+k);
}
// Unités et masses attendues pour chaque scénario.
const masse=u=>u.reduce((t,p)=>t+api.weightOf(p),0),m0=masse(ps);
for(const [k,s] of Object.entries(R))assert(Math.abs(m0-masse(s.us)-s.l.reduce((t,g)=>t+g.avant-g.max,0))<1e-6,k);
for(const [k,s] of Object.entries(R))assert.equal(s.us.length,ps.length-s.l.reduce((t,g)=>t+g.ids.length-1,0),k);
const save=(f,rows)=>fs.writeFileSync(path.join(__dirname,f+'.csv'),'\uFEFF'+[Object.keys(rows[0]),...rows.map(r=>Object.values(r))].map(r=>r.map(v=>'"'+String(typeof v==='number'?+v.toFixed(7):v??'').replaceAll('"','""')+'"').join(';')).join('\r\n')+'\r\n');
save('candidats',cands);save('bulles',bulles);save('synthese',synth);
save('groupes',[...C,...opt].map(g=>({groupe:g.g,nature:g.nature??'réserve rouverte',c:g.c,sort:g.sort,membres:g.ids.join(' '),reference:g.ref,titre:by.get(g.ref).title,
 theme_calcul:g.t,parent_propose:g.propose,eco_membres:g.items.map(p=>api.x(p)??'—').join(' / '),societe_membres:g.items.map(p=>api.y(p)??'—').join(' / '),
 eco_calcul:['retenu','condition','rouverte'].includes(g.sort)?g.x??api.x(by.get(g.ref)):'',societe_calcul:['retenu','condition','rouverte'].includes(g.sort)?g.y??api.y(by.get(g.ref)):'',
 poids_avant:g.avant,poids_plafonne:g.max,a_annoter:g.ids.filter(id=>base.get(id).a_annoter).length,motif:g.motif})));
console.table(synth.filter(r=>r.scope==='tous'&&r.reference==='pilote').map(({scope,reference,...r})=>r));
const f=x=>x==null?'—':x.toFixed(2);
console.table(cands.filter(r=>r.c==='philippe'&&r.reference==='pilote').map(r=>({s:r.scenario,avant:f(r.eco_avant),apres:f(r.eco_apres),alertes:r.alertes,max:f(r.max_bulle),zone:r.zone})));
console.table(bulles.filter(r=>r.scenario==='C_valide'&&r.reference==='consolide_AB').map(r=>({c:r.c,theme:r.theme,avant:f(r.eco_avant),apres:f(r.eco_apres),n:r.eco_n_avant+' → '+r.eco_n_apres,eco:f(r.eco_delta),societe:f(r.societe_delta)})));
for(const s of ['consolide_AB','C_recommande','C_valide','C_conditions'])console.log(s,'bulles touchées depuis le pilote avec moins de cinq notes sur un axe :',
 bulles.filter(r=>r.scenario===s&&r.reference==='pilote'&&[r.eco_n_apres,r.societe_n_apres].some(n=>n>0&&n<5)).length);

// Cadre de la migration : effet de la grille du pilote et effet du plafonnement, séparés puis réunis.
const orig=new Map(data.proposals.map(p=>[p.id,p])),valide=S.C_valide;
const psPub=data.proposals.map(p=>({...p}));
const M={publie:run(units([],undefined,psPub)),plafond_seul:run(units(valide.map(g=>({...g,t:orig.get(g.ref).t})),undefined,psPub)),grille_seule:R.pilote,grille_et_plafond:R.C_valide};
const mig=[];
for(const [nom,a,z] of [['grille seule','publie','grille_seule'],['plafonnement seul','publie','plafond_seul'],['plafonnement après la grille','grille_seule','grille_et_plafond'],['grille et plafonnement','publie','grille_et_plafond']]){
 for(const {id} of data.candidates){
  const u=M[a].c.get(id),v=M[z].c.get(id);let alertes=0,solides=0,perdues=0,creees=0;
  for(const k of new Set([...M[a].b.keys(),...M[z].b.keys()])){
   if(!k.startsWith(id+'|'))continue;
   const s=M[a].b.get(k),t=M[z].b.get(k);if(!t)perdues++;if(!s)creees++;
   const ax=['sx','sy'].filter(q=>s?.[q]&&t?.[q]&&Math.abs(t[q].c-s[q].c)>=10);
   if(ax.length)alertes++;if(ax.some(q=>s[q].n>=5&&t[q].n>=5))solides++;
  }
  mig.push({effet:nom,c:id,visible:+visible.has(id),eco_avant:u?.x,eco_apres:v?.x,delta_eco:diff(u?.x,v?.x),societe_avant:u?.y,societe_apres:v?.y,delta_societe:diff(u?.y,v?.y),bulles_perdues:perdues,bulles_creees:creees,bulles_10_points:alertes,dont_5_notes:solides});
 }
}
save('migration',mig);
console.table([...new Set(mig.map(r=>r.effet))].map(e=>{const q=mig.filter(r=>r.effet===e&&r.visible),s=k=>q.reduce((t,r)=>t+r[k],0);
 return {effet:e,perdues:s('bulles_perdues'),creees:s('bulles_creees'),b10:s('bulles_10_points'),dont5:s('dont_5_notes'),max:f(Math.max(...q.flatMap(r=>[Math.abs(r.delta_eco),Math.abs(r.delta_societe)])))}}));
// Une même décision devrait avoir un seul thème et un seul sujet principal : les écarts servent à relire la grille.
const nomSujet=k=>k?data.sous_themes[k]?.label??data.sous_themes[k]?.nom??k:'(sans sujet)';
const sujets=valide.map(g=>{const q=g.ids.map(id=>orig.get(id)),st=[...new Set(q.map(p=>p.st??''))],t=[...new Set(q.map(p=>p.t))],tp=[...new Set(g.items.map(p=>p.t))];
 return {groupe:g.g,c:g.c,membres:g.ids.join(' '),titre:by.get(g.ref).title,themes_publies:t.join(' / '),themes_pilote:tp.join(' / '),theme_calcul:g.t,sujets_actuels:q.map(p=>nomSujet(p.st)).join(' / '),
  ecart_theme:+(t.length>1),ecart_sujet:+(st.filter(Boolean).length>1),sujet_manquant:+(st.includes('')&&st.length>1),dans_pilote:g.ids.filter(id=>dest.has(id)).length}});
save('sujets_des_groupes',sujets);
const n=k=>sujets.filter(r=>r[k]).length;
console.log('groupes validés',sujets.length,'thèmes publiés différents',n('ecart_theme'),'sujets différents',n('ecart_sujet'),'sujet manquant',n('sujet_manquant'),'hors pilote',sujets.filter(r=>!r.dans_pilote).length);
console.log(sujets.filter(r=>r.ecart_sujet||r.sujet_manquant).map(r=>[r.groupe,r.c,r.sujets_actuels,'=>',r.theme_calcul].join(' ')).join('\n'));
