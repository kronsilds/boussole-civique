// Node 24. Exécuter depuis n’importe quel répertoire. Aucun import de la chaîne de publication.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const assert=require('node:assert/strict'), crypto=require('node:crypto');
const root=path.resolve(__dirname,'../../../..'), inputs=new Map();
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function read(name) {
  const p=path.resolve(__dirname,name), buf=fs.readFileSync(p);
  inputs.set(p,sha(buf));
  return buf.toString('utf8').replace(/^\uFEFF/,'').trimEnd();
}
function verify(base,manifest,filter=()=>true){
 for(const l of read(manifest).split(/\r?\n/)){
   const [h,f]=l.split('  '); if(!filter(f))continue;
   const p=path.resolve(__dirname,base,f); assert.equal(sha(fs.readFileSync(p)),h,'Référence modifiée : '+f);
 }
}
verify('../../../..','../reference.sha256',s=>!s.endsWith('/donnees_interface_2027.json')&&/^(donnees\/|web\/constellation\/|docs\/notes\/etude)/.test(s));
verify('../contrelecture','../contrelecture/empreintes.sha256');
function table(f,h){
 const txt=read(f);
 if(h)assert.equal(inputs.get(path.resolve(__dirname,f)),h);
 const [cols,...rows]=txt.split(/\r?\n/).map(s=>s.slice(1,-1).split('";"').map(v=>v.replaceAll('""','"')));
 assert.equal(rows.length,300);
 return rows.map(r=>{assert.equal(r.length,cols.length);return Object.fromEntries(cols.map((c,i)=>[c,r[i]]))});
}
const d=JSON.parse(read(root+'/donnees/donnees_interface_2027.json'));
const old=Object.fromEntries(d.sous_themes.map(s=>[s.id,s])),themes=Object.fromEntries(d.themes.map(t=>[t.id,t.label]));
const pmap=new Map(d.proposals.map(p=>[p.id,p]));
const comparaison=table('../contrelecture/comparaison.csv','9a424e0a055132b4c56fbfa301feabee31193ffa56917cb4272f06c7b96a380f');
const first=table('../relecture/lectures.csv');
const avis=JSON.parse(read('../contrelecture/avis_editorial.json'));
assert.equal(inputs.get(path.resolve(__dirname,'../contrelecture/avis_editorial.json')),'9f0ccf2ac3ca42ce7e22640480e4854a7acda138062d725819cdacc06000d070');
const defs=JSON.parse(read('frontieres.json'));
const keys={35:'minima-sociaux',48:'enseignement-superieur',52:'politique-recherche',83:'sortie-traites',
  88:'engagement-civique',91:'pauvrete-minima',93:'sport-vie-sportive',94:'financement-securite-sociale',
  122:'traites-commerciaux',135:'sanctions-internationales',136:'service-militaire'};
const splits={'accords-commerciaux':[122,135],'recherche-universites':[52,48],'service-civique-national':[88,136]};
const grid=read('../contrelecture/aveugle/grille.txt').split(/\r?\n/).map(line=>{
 const [num,parent,label]=line.split(' | '),k=+num;
 const id=keys[k]||d.sous_themes.find(s=>s.label===label)?.id,t=d.themes.find(s=>s.label===parent)?.id;
 const from=Object.keys(splits).find(s=>splits[s].includes(k))|| (old[id]?id:null);
 assert(id&&t);if(old[id])assert.equal(old[id].t,t);
 const action=!from?'Création':from!==id?'Scission':old[id].label!==label?'Périmètre révisé':defs[id]?'Précision':'Conservation';
 return {k,id,label,t,from,action,rule:defs[id]||''};
});
assert.equal(new Set(grid.map(s=>s.id)).size,195);
assert.equal(new Set(grid.map(s=>s.t)).size,20);
assert.equal(new Set(grid.map(s=>s.from).filter(Boolean)).size,191);
for(const id in defs)assert(grid.some(s=>s.id===id));
const byKey=k=>{const s=grid[k-1];assert.equal(s?.k,k);return s};
const code=label=>{if(label==='Sans principal proposé')return 0;const g=grid.find(s=>s.label===label);assert(g,label);return g.k};
// Seuls les 42 écarts de principal nécessitent un choix de lecture.
// 30 et 185 incluent respectivement les équipements mutualisés et les scénarios explicitement commandés.
const choix={1:13,16:0,28:0,30:190,60:0,61:29,64:0,70:30,71:0,73:154,75:109,79:41,80:114,82:173,
92:47,94:48,99:47,104:90,105:88,134:95,159:83,161:118,162:0,169:118,175:0,178:0,179:0,182:0,185:22,
201:0,204:110,206:0,207:0,218:76,233:194,251:59,257:32,277:65,281:0,284:112,290:7,300:0};
const liens={};
for(const line of read('liens.txt').split(/\r?\n/)){
 const [,n,k,motif]=line.match(/^(\d+) (\d+) (.+)$/);
 assert(+n>=1&&+n<=300);
 (liens[n]??=[]).push({id:byKey(+k).id,label:byKey(+k).label,motif});
}
const rows=comparaison.map((r,i)=>{
 const n=+r.n,p=pmap.get(r.id),a=first[i],x=code(r.principal_1),y=code(r.principal_2);
 assert.equal(i+1,n);assert.equal(r.id,a.id);assert.equal(r.citation,p.quote);assert.equal(p.title,r.titre);
 assert.equal(p.desc,r.description);assert.equal(a.origine,themes[p.t]);assert.equal(a.actuel,old[p.st]?.label||'—');
 assert.equal(n in choix,x!==y);const k=choix[n]??x;assert(k===x||k===y);
 const s=k?byKey(k):null,l=liens[n]||[],sid=s?.id??null,avant=p.st||null;
 assert(l.length<=2&&(k||!l.length));assert.equal(new Set([sid,...l.map(v=>v.id)]).size,1+l.length);
 const motif=x!==y?avis[n]:a.motif;
 const etat=k?'Avec principal':[17,19,86,109,111,162,181,183,187,193,198,261,281,294,300].includes(n)?'Plusieurs décisions':
 a.groupe==='H'?'Périmètre à vérifier':[64,199].includes(n)?'Contexte insuffisant':'Sans sujet précis';
 const rep=p.rp?(avant!==sid?'Écarter l’ancienne réponse':old[sid].label!==s.label||[277,290].includes(n)?'Relecture requise':'Signature à contrôler'):
 old[sid]?.q?'Nouvelle lecture possible':'';
 return {n,id:p.id,c:p.c,nom:r.candidat,titre:p.title,citation:p.quote,description:p.desc,url:p.url,source:p.src,
   strate:r.strate,origine:p.t,meca:old[avant]?.t||p.t,apres:s?.t||p.t,avant,sid,
   sujet:old[avant]?.label||'Sans sujet',principal:s?.label||'Sans sujet',liens:l,etat,motif,
   arbitrage:avis[n]||'',rep,version:a.version};
});
const sample=new Map(rows.map(r=>[r.id,r]));
assert.equal(sample.size,300);assert.equal(new Set(rows.map(r=>r.c)).size,20);
const ctx=vm.createContext({document:{addEventListener(){}},location:{search:''},URLSearchParams,matchMedia:()=>({matches:false}),data:d});
for(const f of ['etat','donnees','rendu'])vm.runInContext(read(root+'/web/constellation/'+f+'.js'),ctx,{filename:f});
const ps=vm.runInContext(`
 D=data; CANDS=new Map(D.candidates.map(c=>[c.id,c]));
 for(const c of CANDS.values())if(estRetire(c.id))state.hiddenCands.add(c.id);
 buildAxes(D.schema);
 if(state.x!=='eco'||state.y!=='culturel'||!state.weighted||state.stat!=='robust')throw Error('Paramètres modifiés');
 visibleProps()
`,ctx);
assert.equal(ps.length,10796);assert.equal(ps.filter(p=>sample.has(p.id)).length,300);
function calc(key){
 ctx.sel=ps.map(p=>{const s=sample.get(p.id);return s&&key!=='origine'?{...p,t:s[key]}:p});
 assert.equal(new Set(ctx.sel.map(p=>p.id)).size,ps.length);
 return JSON.parse(vm.runInContext(`JSON.stringify((()=>{
  const gs=buildStars(sel);return {
   bulles:Object.fromEntries(gs.map(s=>[s.key,[s.n,s.sx?.c,s.sy?.c,s.sx?.n,s.sy?.n]])),
   etoiles:Object.fromEntries(centres(gs).map(e=>[e.c,[null,e.x,e.y]]))
  };
 })())`,ctx));
}
const scenarios=['origine','meca','apres'],cartes=Object.fromEntries(scenarios.map(s=>[s,calc(s)]));
const ref=JSON.parse(read('../../etude_themes_sujets_2027.html').split('type="application/json">')[1].split('</script>')[0]);
assert.deepEqual(cartes.origine,ref.avant);
// L’export de lecture a été réécrit. Contrôler les entrées pertinentes et
// reproduire en mémoire l’intégralité du calcul de l’étude de référence.
assert.deepEqual(ps.map(p=>[p.c,p.t,p.st??null,old[p.st]?.t??p.t,p.id]),ref.lignes.map(r=>r.slice(0,5)));
assert.equal(d.meta.genere_le,ref.date);
assert.deepEqual(Object.fromEntries(d.sous_themes.map(s=>[s.id,[s.label,s.t,s.page]])),ref.sujets);
const original=read(root+'/docs/notes/simuler_themes_2027.cjs');
// L'étude lit des chemins relatifs à la racine. Lui fournir uniquement la lecture.
const charger=nom=>{
 if(nom==='node:vm')return vm;
 assert.equal(nom,'node:fs');
 return {readFileSync:f=>read(path.join(root,f))};
};
assert(original.includes('const fichier ='));
vm.runInNewContext(original.split('const fichier =')[0]+';check(resultat)',{
 require:charger,URLSearchParams,check:r=>assert.deepEqual(JSON.parse(JSON.stringify(r)),ref)
},{filename:'étude',timeout:30000});
for(const s of scenarios)assert.equal(Object.values(cartes[s].bulles).reduce((n,b)=>n+b[0],0),ps.length);
const count=(f,z=rows)=>z.filter(f).length;
const totaux=Object.keys(themes).map(t=>({t,avant:count(r=>r.origine===t),meca:count(r=>r.meca===t),
  entrees:count(r=>r.apres===t&&r.origine!==t),sorties:count(r=>r.apres!==t&&r.origine===t),
  apres:count(r=>r.apres===t),sans:count(r=>!r.sid&&r.apres===t)}));
for(const t of totaux)assert.equal(t.apres,t.avant+t.entrees-t.sorties);
const {page_candidats_min:mc,page_propositions_min:mp}=JSON.parse(read(root+'/donnees/sous_themes_2027.json')).regles;
for(const s of grid){
 const z=rows.filter(r=>r.sid===s.id);
 s.n=z.length;s.c=new Set(z.map(r=>r.c)).size;s.l=count(r=>r.liens.some(v=>v.id===s.id));
 s.seuil=s.n>=mp&&s.c>=mc;
}
assert.equal(grid.reduce((n,s)=>n+s.n,0),count(r=>r.sid));
const bilan={date:d.meta.genere_le,n:rows.length,visible:ps.length,avant:count(r=>r.avant),apres:count(r=>r.sid),
  meca:count(r=>r.origine!==r.meca),depl:count(r=>r.origine!==r.apres),diff:count(r=>r.avant!==r.sid),
  gagnes:count(r=>!r.avant&&r.sid),perdus:count(r=>r.avant&&!r.sid),liens:rows.flatMap(r=>r.liens).length,
  un:count(r=>r.liens.length===1),deux:count(r=>r.liens.length===2),
  evites:count(r=>r.origine!==r.meca&&r.origine===r.apres),ajoutes:count(r=>r.origine===r.meca&&r.origine!==r.apres),
  rediriges:count(r=>r.origine!==r.meca&&r.origine!==r.apres&&r.meca!==r.apres)};
const noms=Object.fromEntries(rows.map(r=>[r.c,r.nom]));
const coords=[];
for(const genre of ['bulles','etoiles']){
 const keys=genre==='etoiles'?Object.keys(noms):[...new Set(scenarios.flatMap(k=>Object.keys(cartes[k].bulles)))];
 for(const key of keys.sort()){
   const [c,t]=key.split('|'),z={candidat:noms[c],theme:themes[t]||'Étoile',cle:key};
   for(const k of scenarios){
     const u=cartes[k][genre][key]||[];
     for(const [i,l] of ['effectif','eco','societe','notes_eco','notes_societe'].entries())z[k+'_'+l]=u[i]??'';
   }
   coords.push(z);
 }
}
console.log(bilan,totaux);
console.log('Seuils pilote',grid.filter(s=>s.seuil).map(s=>[s.id,s.n,s.c]));
console.log('Réponses',Object.entries(Object.groupBy(rows,r=>r.rep)).map(([k,z])=>[k,z.length]));
function output(name,s){fs.writeFileSync(path.join(__dirname,name),s)}
function csv(name,l){
 output(name,'\uFEFF'+[Object.keys(l[0]),...l.map(r=>Object.values(r))].map(r=>r.map(s=>'"'+String(s??'').replaceAll('"','""')+'"').join(';')).join('\r\n')+'\r\n');
}
const mapping=d.sous_themes.map(s=>({ancien:s.id,libelle:s.label,theme:s.t,
 voies:grid.filter(t=>t.from===s.id).map(t=>t.id).join(' | '),traitement:splits[s.id]?'Choix entre deux sujets':defs[s.id]?'Vérifier le périmètre':'Identifiant conservé'}));
const version='pilote-2027-v1';
output('grille.json',JSON.stringify({version,statut:'simulation',themes,regles:{principal_max:1,secondaires_max:2,secondaires_par_defaut_max:1,repli:'theme_publie',page_candidats_min:mc,page_propositions_min:mp},
 sujets:grid.map(({id,t,label,from,rule})=>({id,theme:t,label,ancien:from,regle:rule||undefined})),scissions:Object.fromEntries(Object.entries(splits).map(([s,ks])=>[s,ks.map(k=>byKey(k).id)]))},null,2)+'\n');
csv('correspondance.csv',mapping);
csv('grille.csv',grid.map(s=>({cle:s.id,libelle:s.label,parent:themes[s.t],ancien:s.from,action:s.action,frontiere:s.rule,principaux_pilote:s.n,candidats_pilote:s.c,liens_pilote:s.l,seuil_sur_pilote:s.seuil?'oui':'non'})));
csv('propositions.csv',rows.map(r=>({n:r.n,id:r.id,candidat:r.nom,titre:r.titre,theme_avant:themes[r.origine],sujet_avant:r.sujet,theme_mecanique:themes[r.meca],theme_simule:themes[r.apres],principal:r.principal,
 lien_1:r.liens[0]?.label,raison_1:r.liens[0]?.motif,lien_2:r.liens[1]?.label,raison_2:r.liens[1]?.motif,etat:r.etat,
 motif:r.motif,arbitrage:r.arbitrage,reponse:r.rep,version:r.version,strate:r.strate,ancien_id:r.avant,principal_id:r.sid,citation:r.citation,source:r.url})));
csv('coordonnees.csv',coords);
csv('flux.csv',totaux.map(({t,...r})=>({theme:themes[t],...r,...Object.fromEntries(Object.keys(themes).map(a=>['vers_'+a,count(x=>x.origine===t&&x.apres===a)]))})));
const data={version,bilan,rows,totaux,grid,cartes,noms,themes};
const html=read('modele.html').replace('/*DONNEES*/',()=>JSON.stringify(data).replaceAll('<','\\u003c'));
output('comparatif.html',html);
for(const [p,h] of inputs)assert.equal(sha(fs.readFileSync(p)),h);
output('reference.sha256',Array.from(inputs,([p,h])=>h+'  '+path.relative(root,p).replaceAll('\\','/')+'\n').join(''));

