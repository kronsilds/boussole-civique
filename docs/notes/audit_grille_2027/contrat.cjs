// Contrat expérimental pur. Tests sur données fictives uniquement.
const assert = require('node:assert/strict');
function projection(p, fiche, parents, themes, version, signature){
  const t_orig = p.t_orig ?? p.t;
  assert(themes.has(t_orig));
  const {st:ancien, rp, ...reste}=p;
  const valide=fiche && fiche.version===version && fiche.signature===signature;
  const etat=!fiche?'a_relire':valide?fiche.etat:'perime';
  assert(['classe','aucun','a_relire','perime'].includes(etat));
  const st=valide?fiche.principal:null, st2=valide?fiche.secondaires:[];
  assert(Array.isArray(st2)&&st2.length<=2);
  if(etat==='classe'){
    assert(new Set([st,...st2]).size===1+st2.length);
    for(const id of [st,...st2])assert(parents.has(id)&&themes.has(parents.get(id)));
  }else assert(st===null&&!st2.length);
  // rp ne revient qu'après validation séparée par le module de réponses.
  return {...reste,t_orig,t:st?parents.get(st):t_orig,st,st2:[...st2],etat};
}
function filtrer(liste,selection,actifs,liens=false){
  return liste.filter(p=>actifs.has(p.t)&&(!selection.size||selection.has(p.st)||
    (liens&&p.st2.some(s=>selection.has(s)))));
}
if(require.main===module){
  const parents=new Map([['a','A'],['b','B'],['c','B']]), themes=new Set(['A','B']);
  const source=Object.freeze({id:'test',t:'B',st:'b',rp:['A']});
  const classe={version:2,signature:'v',etat:'classe',principal:'a',secondaires:['b','c']};
  const tester=f=>projection(source,f,parents,themes,2,'v');
  const p=tester(classe);
  assert.deepEqual([p.t,p.t_orig,p.rp],['A','B',undefined]);
  for(const f of [{version:1},{signature:'autre'}])assert.equal(tester({...classe,...f}).etat,'perime');
  assert.equal(tester(null).etat,'a_relire');
  assert.equal(tester({...classe,etat:'aucun',principal:null,secondaires:[]}).t,'B');
  for(const secondaires of [['a'],['b','b'],['d'],['b','c','d']])assert.throws(()=>tester({...classe,secondaires}));
  assert.equal(filtrer([p],new Set(['b']),themes).length,0);
  assert.equal(filtrer([p],new Set(['b','c']),themes,true).length,1);
  assert.equal(filtrer([p],new Set(['a','b']),themes,true).length,1);
  assert.equal(filtrer([p],new Set(['b']),new Set(['B']),true).length,0);
  console.log('Contrat fictif vérifié');
}
