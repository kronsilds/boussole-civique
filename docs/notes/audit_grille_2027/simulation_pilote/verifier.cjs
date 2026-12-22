// Tests de calcul et de génération du HTML hors navigateur. Node 24.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/comparatif.html','utf8');
const code=html.split('<script>')[1].split('</script>')[0];
class Element{
 constructor(){this.value='';this.children=[];this.innerHTML='';this.hidden=false;this.checked=false}
 append(e){this.children.push(e)}
 add(o){if(!this.children.length)this.value=o.value;this.append(o)}
 replaceChildren(){this.children=[];this.value=''}
 get firstChild(){return this.children[0]??new Element()}
 scrollIntoView(){}
}
const els=new Map([...html.split('<script>')[0].matchAll(/ id="(\w+)"/g)].map(m=>[m[1],new Element()]));
const document={getElementById:id=>{assert(els.has(id),id);return els.get(id)},createElement:()=>new Element()};
const ctx={document,window:{scrollTo(){}},Option:class{constructor(label,value){this.value=value}}};
vm.runInNewContext(code+'\nglobalThis.test={rows,grid,b,keys,cartes,groupKeys,openBubble,tab,fiches,draw,subjects,totaux}',ctx);
const {rows,grid,b,keys,cartes,groupKeys,openBubble,tab,fiches,draw,subjects,totaux}=ctx.test;
const el=id=>els.get(id);
assert.equal(el('flux').children.length,20);
assert.equal(el('list').children.length,195);
assert.equal(el('tabs').children.length,4);
assert.equal(b.depl,b.meca-b.evites+b.ajoutes);
for(const k of ['avant','meca','apres'])assert.equal(totaux.reduce((a,t)=>a+t[k],0),300);
assert.equal(rows.filter(r=>r.version).length,6);
assert.equal(rows.filter(r=>r.sid).length,260);
assert.equal(rows.filter(r=>r.origine!==r.apres).length,163);
assert.equal(rows.filter(r=>r.liens.length===2).length,13);
assert.equal(rows.filter(r=>r.liens.length===1).length,99);
assert.equal(rows.filter(r=>r.rep.startsWith('Écarter')).length,2);
assert.equal(groupKeys('Disparitions').length,8);
assert.equal(groupKeys('Créations').length,0);
assert.equal(groupKeys('Au moins 10 points').length,25);
assert.equal(groupKeys('10 points et 5 notes par côté').length,7);
for(const [id,n] of [['glucksmann|culture',12],['branco|sante',73],['markovic|international',0]]){
 openBubble(...id.split('|'));assert.equal(el('carte').hidden,false);
 assert.equal(cartes.apres.bulles[id]?.[0]||0,n);
}
assert(el('detail').innerHTML.includes('disparaîtrait'));
el('detail').children.at(-1).onclick();assert.equal(el('nb').textContent,'10 / 300');
for(const s of grid.filter(s=>s.n+s.l)){
 fiches({sujet:s.id});assert.equal((el('results').innerHTML.match(/<details/g)||[]).length,s.n);
 el('also').checked=true;draw();assert.equal((el('results').innerHTML.match(/<details/g)||[]).length,s.n+s.l);
}
fiches({sujet:'traites-commerciaux',also:true,search:'1'});
assert(el('results').innerHTML.includes('m-glucksmann-0155'));
el('also').checked=false;draw();assert.equal(el('results').innerHTML,'');
fiches({mode:'Sans principal'});assert.equal(el('nb').textContent,'40 / 300');
el('find').value='service-civique-national';subjects();assert.equal(el('list').children.length,2);
const high=(s,k)=>Math.max(0,...Object.entries(cartes[s].etoiles).flatMap(([c,z])=>[1,2].map(j=>Math.abs(z[j]-cartes.origine.etoiles[c][j]))));
assert(high('apres')<10);
console.log('Tests hors navigateur réussis.',b,'Écart maximal des étoiles',high('apres'));

