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
// La page annotée où lire une proposition. `meme` : c'est bien le document que la fiche nomme comme source.
function pageAnnotee(p) {
  const l = (!state.masked && PROGRAMMES?.propositions[p.id]) || [], url = (p.url || "").split("#")[0];
  const cle = url && l.find(c => PROGRAMMES.documents.find(d => d.cle === c)?.url === url);
  return cle ? { cle, meme: true } : l.length ? { cle: l[0], meme: false } : null;
}
function lienOrigine(p, mots, cls = "") {
  const a = creer("a", cls, mots); a.href = p.url; a.target = "_blank"; a.rel = "noopener";
  return a;
}
// La source d'une fiche : son titre mène au passage, dans la page annotée, et le document d'origine reste juste à côté, car c'est lui la
// preuve. Le titre garde l'adresse d'origine quand la rubrique est fermée, ou quand le passage n'est annoté que dans un autre document.
function titreSource(p, mots) {
  const l = pageAnnotee(p);
  if (!l?.meme) return p.url ? lienOrigine(p, mots) : mots;
  const a = lienProgrammeVers(l.cle, p.id, mots);
  a.title = "Lire le passage dans le document, annoté par l’Atlas";
  return a;
}
function suiteSource(p) {
  const l = pageAnnotee(p);
  return l ? [" · ", l.meme ? lienOrigine(p, "Document d’origine", "source-origine") : lienProgrammeVers(l.cle, p.id, "Lire dans le document →")] : [];
}
// Le programme annoté d'un candidat, le plus fourni s'il y en a plusieurs.
function lireProgrammeDe(c) {
  const d = !state.masked && PROGRAMMES?.documents.filter(x => x.c === c).sort((a, b) => b.n - a.n)[0];
  return d ? [" · ", lienProgrammeVers(d.cle, null, "Lire un document annoté →")] : [];
}
