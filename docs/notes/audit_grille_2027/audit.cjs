// Exécuter depuis la racine. Aucune écriture hors de ce dossier.
const fs = require('node:fs'), crypto = require('node:crypto'), assert = require('node:assert/strict');
const lire = f => fs.readFileSync(f, 'utf8');
const donnees = f => JSON.parse(lire('donnees/'+f+'_2027.json'));
const sha = x => crypto.createHash('sha256').update(x).digest('hex');
const d = donnees('donnees_interface'), grille = donnees('sous_themes'), k = donnees('classement_sous_themes');
const base = new Map(donnees('base').mesures.map(m=>[m.uid,m]));
const html = 'docs/notes/etude_themes_sujets_2027.html';
const ref = JSON.parse(lire(html).split('type="application/json">')[1].split('</script>')[0]);
const tous = d.proposals, visibles = tous.filter(p=>ref.candidats[p.c]);
const sujets = new Map(d.sous_themes.map(s=>[s.id,s]));
const cible = p => p.st ? sujets.get(p.st).t : p.t;
const distinct = (l,champ='c') => new Set(l.map(p=>p[champ])).size;
const changes = l => l.filter(p=>p.t!==cible(p));
const sans = l => l.filter(p=>!p.st);
assert.equal(d.meta.genere_le,ref.date);
assert.equal(distinct(tous,'id'),tous.length);
assert.equal(sujets.size,grille.sous_themes.length);
assert.deepEqual(visibles.map(p=>[p.c,p.t,p.st??null,cible(p),p.id]),ref.lignes.map(r=>r.slice(0,5)));
assert.deepEqual([tous.length,changes(tous).length,sans(tous).length],ref.total);
function court(t,n){
  if(!t?.trim())return null;
  const a=Array.from(t.trim().replace(/\s+/gu,' '));
  return a.length<=n?a.join(''):a.slice(0,n-1).join('').trimEnd()+'…';
}
const ecarts = [];
for(const p of tous){
  const m=base.get(p.id), v=m.versions.at(-1), [st,h]=k[p.id];
  assert.equal(st,p.st??null);
  assert.equal(h,sha(JSON.stringify([v.title,v.description])).slice(0,16));
  const diff = sha(JSON.stringify([court(v.title,160),court(v.description,500)])).slice(0,16)!==sha(JSON.stringify([p.original?.title??p.title,p.original?.desc??p.desc])).slice(0,16);
  if(diff||p.t!==m.theme_id) ecarts.push([p.id,p.t,m.theme_id,diff?'oui':'non',p.badge||'',p.st||'']);
}
const actions = {
 'accords-commerciaux':'Scinder', 'sortie-traites':'Resserrer et renommer',
 'ia-usages':'Préciser les usages', 'recherche-universites':'Scinder',
 'service-civique-national':'Scinder et revoir les parents',
 'financement-securite-sociale':'Resserrer et renommer',
 'privatisations-entreprises-publiques':'Préciser la propriété',
 'politique-culturelle':'Inclure l’exception culturelle',
 'minima-sociaux':'Préciser les prestations', 'pauvrete-minima':'Resserrer et renommer'
};
const inventaire = grille.sous_themes.map(s=>{
  const a=tous.filter(p=>p.st===s.id), l=visibles.filter(p=>p.st===s.id), n=changes(l).length;
  const x=sujets.get(s.id);
  assert.equal(x.t,s.theme);
  assert.ok(ref.themes[x.t]);
  assert.equal(x.page,a.length>=15&&distinct(a)>=3);
  return [s.id,x.label,x.t,a.length,distinct(a),x.page?'oui':'non',l.length,distinct(l),n,
    (100*n/l.length).toFixed(1),a.filter(p=>p.rp).length,
    actions[s.id]||(l.length>=15&&n>l.length/2?'Revoir la frontière':'Conserver provisoirement'),
    Object.entries(Object.groupBy(l,p=>p.c)).map(([c,r])=>c+' '+r.length).join(', ')];
}).sort((a,b)=>b[8]-a[8]);
const flux = d.themes.map(({id})=>{
  const l=visibles.filter(p=>p.t===id), a=visibles.filter(p=>cible(p)===id);
  return [id,l.length,sans(l).length,changes(l).length,changes(a).length,a.length,
    ...d.themes.map(t=>l.filter(p=>cible(p)===t.id).length)];
});
// Échantillon de diagnostic, sans prédiction. Priorité aux candidats et thèmes peu représentés.
const pilote=[], pris=new Set(), nc=new Map(), nt=new Map();
function ajouter(p,motif){
  if(pris.has(p.id))return;
  pris.add(p.id); pilote.push([p,motif]);
  for(const [map,key] of [[nc,p.c],[nt,p.t]])map.set(key,(map.get(key)||0)+1);
}
const sport=p=>!p.st&&/\b(sport|athlèt)/i.test(p.title+' '+p.desc);
for(const p of visibles){
  if(p.id==='m-asselineau-0226'||p.id==='m-glucksmann-0155'||(p.c==='markovic'&&p.t==='international')||
    (p.c==='branco'&&p.t!==cible(p)&&[p.t,cible(p)].includes('sante')))ajouter(p,'cas de référence');
  if(sport(p))ajouter(p,'sport à vérifier');
}
function tirer(l,n,motif){
  const pool=l.filter(p=>!pris.has(p.id)).map(p=>[p,sha('grille-v1/'+p.id)]);
  const score=p=>(nc.get(p.c)||0)+(nt.get(p.t)||0);
  for(let i=0;i<n;i++){
    pool.sort(([p,h],[q,j])=>score(p)-score(q)||h.localeCompare(j));
    ajouter(pool.shift()[0],motif);
  }
}
for(const id of ['accords-commerciaux','ia-usages','recherche-universites','service-civique-national','financement-securite-sociale','privatisations-entreprises-publiques'])
  tirer(visibles.filter(p=>p.st===id),18,id);
tirer(visibles.filter(p=>['minima-sociaux','pauvrete-minima','sortie-traites'].includes(p.st)),20,'frontières voisines');
tirer(sans(visibles),34,'autres sans sujet');
tirer(visibles.filter(p=>p.st&&!sujets.get(p.st).page),16,'sans page');
tirer(changes(visibles),36,'autres déplacements');
tirer(visibles.filter(p=>p.st&&p.t===cible(p)&&!actions[p.st]),300-pilote.length,'témoin stable');
assert.equal(pris.size,300); assert.equal(nc.size,20); assert.equal(nt.size,20);
function csv(nom,colonnes,lignes){
  const chaine=[colonnes,...lignes].map(r=>r.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(';')).join('\n');
  fs.writeFileSync(__dirname+'/'+nom+'.csv','\uFEFF'+chaine+'\n');
}
csv('inventaire',['Sujet','Libellé','Parent','Total','Candidats','Page','Visibles','Candidats visibles','Déplacées visibles','% déplacées','Avec rp total','Proposition','Répartition visible'],inventaire);
csv('flux',['Origine','Visibles','Sans sujet','Sorties','Entrées','Après',...d.themes.map(t=>t.id)],flux);
csv('ecarts',['ID','Export','Base','Titre ou description différents','Badge','Sujet export'],ecarts);
csv('pilote',['ID','Strate','Candidat','Origine','Sujet actuel'],pilote.map(([p,m])=>[p.id,m,p.c,p.t,p.st||'']));
const simulation=lire('docs/notes/simuler_themes_2027.cjs');
const fin=simulation.indexOf('const fichier =');
assert.ok(fin>0);
require('node:vm').runInNewContext(simulation.slice(0,fin)+'verifier(resultat)',{
  require,URLSearchParams,verifier:r=>assert.ok(JSON.stringify(r)===JSON.stringify(ref),'Simulation différente')
});
console.log('Écarts texte avec sujet et avec réponse', ...['st','rp'].map(ch=>{
  const ids=new Set(ecarts.filter(r=>r[3]==='oui').map(r=>r[0]));
  return tous.filter(p=>ids.has(p.id)&&p[ch]).length;
}));
const fichiers=[html,'docs/notes/simuler_themes_2027.cjs',...['donnees_interface','base','sous_themes','classement_sous_themes','questions_sujets','reponses_sujets','candidats'].map(f=>'donnees/'+f+'_2027.json'),'donnees/gel_questions_sujets_2026-12-18.json',
 ...['base','sous_themes','reponses_sujets','export_interface','boussole','texte_lecture','recherche_semantique','pages_candidats'].map(f=>f+'_2027.py'),
 ...['etat','donnees','rendu','sujets','reponses','voisinage'].map(f=>'web/constellation/'+f+'.js')];
fs.writeFileSync(__dirname+'/reference.sha256',fichiers.map(f=>sha(fs.readFileSync(f))+'  '+f+'\n').join(''));
console.log('Écarts',ecarts.length,'thème',ecarts.filter(r=>r[1]!=r[2]).length,'texte',ecarts.filter(r=>r[3]==='oui').length,'révision',ecarts.filter(r=>r[4]==='en_revision').length,ecarts.slice(0,3));
console.log('Grille caractères',JSON.stringify(grille.sous_themes).length);
for(const l of [pilote.map(([p])=>p),visibles,tous,tous.filter(p=>p.rp)])console.log(l.length,'caractères moyens titre/description/citation',Math.round(l.reduce((n,p)=>n+JSON.stringify([p.title,p.desc,p.quote]).length,0)/l.length),'rp',l.filter(p=>p.rp).length);

