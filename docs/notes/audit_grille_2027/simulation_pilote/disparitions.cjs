// Depuis la racine, node docs/notes/audit_grille_2027/simulation_pilote/disparitions.cjs
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const read=f=>fs.readFileSync(f,'utf8');
for(const l of read(__dirname+'/reference.sha256').trim().split(/\r?\n/)){
 const [hash,f]=l.split('  ');assert.equal(crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex'),hash,f);
}
const html=read(__dirname+'/comparatif.html');
const {rows,cartes,themes,noms}=JSON.parse(html.split('grid,cartes,noms,themes}=')[1].split(';\nconst $=')[0]);
const data=JSON.parse(read('donnees/donnees_interface_2027.json'));
const ctx=vm.createContext({document:{addEventListener(){}},location:{search:''},URLSearchParams,matchMedia:()=>({matches:false}),data});
for(const f of ['etat','donnees','rendu'])vm.runInContext(read('web/constellation/'+f+'.js'),ctx);
const ps=vm.runInContext(`D=data; CANDS=new Map(D.candidates.map(c=>[c.id,c]));
for(const c of CANDS.values())if(estRetire(c.id))state.hiddenCands.add(c.id);
buildAxes(D.schema);visibleProps()`,ctx);
const sample=new Map(rows.map(r=>[r.id,r]));
const lost=Object.keys(cartes.origine.bulles).filter(k=>!cartes.apres.bulles[k]);
const cases=rows.filter(r=>lost.includes(r.c+'|'+r.origine));
const ids=new Set(cases.map(r=>r.id));
const parents=new Map(data.sous_themes.map(s=>[s.id,s.t]));
assert.equal(lost.length,8);assert.equal(ids.size,17);assert.equal(ps.length,10796);
for(const k of lost){
 const depart=ps.filter(p=>p.c+'|'+p.t===k);
 assert(depart.every(p=>ids.has(p.id)));
 assert.equal(depart.length,cartes.origine.bulles[k][0]);
 assert(!ps.some(p=>!sample.has(p.id)&&p.c+'|'+parents.get(p.st)===k));
}
function calcul(mode){
 ctx.liste=ps.map(p=>{
 const r=sample.get(p.id);
 const changer=r&&(mode==='pilote'||(mode==='seuls'&&ids.has(p.id))||(mode==='diplomatie'&&![41,42].includes(r.n)));
 return changer?{...p,t:r.apres}:p;
 });
 return JSON.parse(vm.runInContext(`JSON.stringify(Object.fromEntries(buildStars(liste).map(s=>[s.key,[s.n,s.sx?.c,s.sy?.c,s.sx?.n,s.sy?.n]])))`,ctx));
}
const seul=calcul('seuls'),apres=calcul('pilote'),dip=calcul('diplomatie');
assert.deepEqual(apres,cartes.apres.bulles);
assert.equal(dip['markovic|international'][0],2);
const l=cases.map(r=>{
 const old=r.c+'|'+r.origine,k=r.c+'|'+r.apres;
 assert(!seul[old]&&apres[k]);assert(!data.proposals.find(p=>p.id===r.id).rp);
 const base='/candidats/'+r.c+'/';
 return {n:r.n,id:r.id,candidat:r.nom,ancienne_bulle:themes[r.origine],titre:r.titre,citation:r.citation,
 ancien_sujet:r.sujet,bascule_mecanique:themes[r.meca],nouvelle_bulle:themes[r.apres],principal:r.principal,
 lien:r.liens.map(v=>v.label).join(' / '),raison:r.motif,source:r.source,url_source:r.url,
 ancienne_ancre:base+r.origine+'#'+r.id,ancre_simulee:base+r.apres+'#'+r.id,
 ancienne_vue:'?etoile='+r.c+':'+r.origine,vue_par_id:'?proposition='+r.id,
 accueil_avant:cartes.origine.bulles[k][0],accueil_17:seul[k][0],accueil_300:apres[k][0],reponse:r.rep};
});
fs.writeFileSync(__dirname+'/disparitions.csv','\uFEFF'+[Object.keys(l[0]),...l.map(r=>Object.values(r))].map(r=>r.map(s=>'"'+String(s).replaceAll('"','""')+'"').join(';')).join('\r\n')+'\r\n');
for(const k of new Set(cases.map(r=>r.c+'|'+r.apres)))console.log(k,cartes.origine.bulles[k],seul[k],apres[k]);
console.log('Diplomatie en principal pour 41 et 42',dip['markovic|international']);

