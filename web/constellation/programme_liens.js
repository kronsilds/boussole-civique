"use strict";
// ---------- De la carte au document ----------
// Une fiche mène au passage du programme qu'elle cite (/programme/…), et la vue quittée part avec elle : la page y ramène.
// La rubrique est fermée par défaut ; ces liens n'existent que si le serveur l'annonce (sens.js), et jamais en noms masqués.
let PROGRAMMES = null;   // { documents, propositions : uid → [clés de document] }
function ouvrirProgrammes() {
  fetch("/programme/donnees/index.json").then(r => (r.ok ? r.json() : null)).then(j => {
    if (!j?.documents) return;
    PROGRAMMES = j; if (D && state.selected) renderDetail();
  }).catch(() => {});
}
// Le miroir, l'échelle et la présentation de la dernière lecture sont repris : revenir au document, c'est revenir où on était.
function adresseProgramme(cle, uid) {
  const q = new URLSearchParams(); let avant = "";
  try { avant = sessionStorage.getItem("atlas-programme") || ""; } catch {}
  const m = /^\/programme\/([\w-]+)\?(.*)$/.exec(avant);
  if (m) {
    const a = new URLSearchParams(m[2]), meme = m[1] === cle;
    for (const k of ["miroir", "suivre", "contours", ...(meme ? ["vue", "zoom", ...(uid ? [] : ["proposition", "page"])] : [])])
      if (a.has(k) && !(k === "miroir" && a.get(k) === cle)) q.set(k, a.get(k));
  }
  if (uid) q.set("proposition", uid);
  q.set("carte", serialiser(paramsVue()));
  return `/programme/${cle}?${q}`;
}
function lienProgrammeVers(cle, uid, mots) {
  const a = creer("a", "vers-document", mots), aller = () => { a.href = adresseProgramme(cle, uid); };
  aller();
  for (const e of ["pointerdown", "focus", "click"]) a.addEventListener(e, aller);   // la vue peut avoir bougé sans que la fiche soit redessinée
  return a;
}
// Le document d'une proposition : de préférence celui que la fiche nomme comme source.
function lireDansDocument(p) {
  const l = (!state.masked && PROGRAMMES?.propositions[p.id]) || [];
  if (!l.length) return [];
  const url = (p.url || "").split("#")[0], cle = l.find(c => PROGRAMMES.documents.find(d => d.cle === c)?.url === url) || l[0];
  return [" · ", lienProgrammeVers(cle, p.id, "Lire dans le document →")];
}
// Le programme annoté d'un candidat, le plus fourni s'il y en a plusieurs.
function lireProgrammeDe(c) {
  const d = !state.masked && PROGRAMMES?.documents.filter(x => x.c === c).sort((a, b) => b.n - a.n)[0];
  return d ? [" · ", lienProgrammeVers(d.cle, null, "Lire un document annoté →")] : [];
}
