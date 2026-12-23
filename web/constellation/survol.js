"use strict";
// ---------- Survoler un élément : il ressort partout où il est à l'écran ----------
// Un seul mécanisme pour les vues, la fiche et le fil d'Ariane. Un élément dit ce qu'il désigne (data-item) et tout ce dont il
// fait partie (data-dans) : « c:candidat », « t:thème », « s:sujet », « p:proposition », « e:candidat|thème » (une pastille).
// Le survoler (ou l'atteindre au clavier) marque ce qui lui correspond ; dans une zone data-lot, le reste s'efface, pour les
// genres qu'elle nomme. La carte et les rangées gardent leur propre mise en avant : elles la reçoivent (montrerDansVue) et la
// disent ici (applyHighlight). Une proposition n'efface rien dans un texte : on la survole en lisant.
function partie(e, ...dans) { e.dataset.dans = dans.filter(Boolean).join(" "); return e; }
function designe(e, item, ...dans) { e.dataset.item = item; return partie(e, item, ...dans); }
const propositionId = id => D.proposals.find(p => p.id === id);
const couperItem = item => [item.slice(0, 1), item.slice(2)];

let VALEUR = { item: "", par: "" };  // par : "carte" quand la mise en avant vient du graphique
function mettreEnValeur(item, par = "") {
  if (!item && par && VALEUR.par !== par) return;  // un survol plus récent est venu d'ailleurs
  const change = VALEUR.item !== item;
  VALEUR = { item, par: item ? par : "" };
  if (change) peindreValeur();
}
function peindreValeur() {
  for (const e of document.querySelectorAll(".lie, .proche, .efface")) e.classList.remove("lie", "proche", "efface");
  const { item } = VALEUR;
  if (!item) return;
  const [genre, id] = couperItem(item), dans = x => `[data-dans~="${CSS.escape(x)}"]`;
  // l'auteur d'une proposition ou d'une pastille : on le retrouve aussi, plus discrètement
  const c = genre === "p" ? propositionId(id)?.c : genre === "e" ? id.split("|")[0] : "", auteur = c && "c:" + c;
  for (const e of document.querySelectorAll(dans(item))) e.classList.add("lie");
  if (auteur) for (const e of document.querySelectorAll(dans(auteur))) if (!e.classList.contains("lie")) e.classList.add("proche");
  for (const lot of document.querySelectorAll("[data-lot]")) {
    if (!lot.dataset.lot.includes(genre)) continue;
    const garde = new Set();
    let vus = lot.querySelectorAll(dans(item));
    if (!vus.length && auteur) vus = lot.querySelectorAll(dans(auteur));
    for (const e of vus) for (let n = e; n && n !== lot; n = n.parentElement) garde.add(n);
    if (!garde.size) continue;  // rien de tel ici : ne pas tout éteindre
    for (const e of lot.querySelectorAll("[data-dans]:not(h2)")) if (!garde.has(e) && !e.closest(".efface, .lie, .proche")) e.classList.add("efface");
  }
}

// Ce que montrent la carte ou les rangées d'un élément désigné ailleurs (fiche, fil, listes). Désigné dans la vue même, il n'a
// pas besoin d'y être signalé.
function montrerDansVue(source, item, on) {
  if (state.list || forme() === "sujet") return;
  const [genre, id] = couperItem(item), p = genre === "p" && propositionId(id);
  if (forme() === "rangees") {
    // une proposition montre les autres du même sujet, chez chaque candidat
    if (parSujets() && (p || genre === "s")) comparerSujets(on ? p ? p.st || "" : id : null);
    else if (genre === "t" && rangeesParThemes()) comparerPastilles(on ? id : null);
    if ((p || genre === "e") && !source.closest("#rangeesView")) flashProp(p ? id : null, on, p ? p.c + "|" + p.t : id, true);
  } else if (p) flashProp(id, on, p.c + "|" + p.t, true);
  else if (genre === "e") flashProp(null, on, id, true);
  else if (genre === "s") signalerSujet(on ? id : null, source.dataset.qui || "");
  else if (SCENE) {
    HL.c = on && genre === "c" ? id : null; HL.t = on && genre === "t" ? id : null; HL.star = false; applyHighlight();
    if (genre !== "c" || source.closest("#choixPanneau, .cmp-bandeau")) return;  // le panneau cadre lui-même (apercuChoix)
    pingCentre(id, on); voirDansLaVue(on ? { cand: id } : null);
  }
}

let DESIGNE = null, DESIGNE_T = 0;  // élément désigné, et l'attente avant de le suivre
function suivreDesigne(e) {
  clearTimeout(DESIGNE_T);
  if (e === DESIGNE) return;
  const avant = DESIGNE; DESIGNE = e;
  if (avant?.dataset.item === e?.dataset.item) return peindreValeur();  // le même, à une autre place
  if (avant) montrerDansVue(avant, avant.dataset.item, false);
  if (e) montrerDansVue(e, e.dataset.item, true);
  mettreEnValeur(e?.dataset.item || "");
}
// Après un dessin : les marques sont neuves, et l'élément survolé n'est peut-être plus là.
function repeindreValeur() {
  if (DESIGNE && !DESIGNE.isConnected) { DESIGNE = null; clearTimeout(DESIGNE_T); if (VALEUR.par !== "carte") VALEUR = { item: "", par: "" }; }
  if (VALEUR.item) peindreValeur();
}
function initSurvol() {
  document.addEventListener("pointerover", ev => {
    if (ev.pointerType === "touch") return;
    const e = ev.target.closest?.("[data-item]") || null;
    clearTimeout(DESIGNE_T);
    if (e === DESIGNE) return;
    // Une souris qui file ne fait que traverser ; un court répit entre deux éléments évite de tout éteindre puis rallumer.
    const viser = () => { if (e && !e.isConnected) return; if (!e || vise()) suivreDesigne(e); else DESIGNE_T = setTimeout(viser, 50); };
    DESIGNE_T = setTimeout(viser, e ? 30 : 90);
  });
  document.documentElement.addEventListener("pointerleave", () => suivreDesigne(null));
  document.addEventListener("focusin", ev => { if (LAST_TYPE === "key") suivreDesigne(ev.target.closest?.("[data-item]") || null); });
  document.addEventListener("focusout", ev => { if (LAST_TYPE === "key" && !ev.relatedTarget) suivreDesigne(null); });
}

// ---------- « V » : la carte entière, le temps de situer ce qu'on survole ----------
// Maintenue, la touche montre toute la carte, la proposition survolée (sinon celle qui est ouverte) cerclée ; relâchée, on
// retrouve son cadrage. Un appui bref garde la vue d'ensemble jusqu'à l'appui suivant, Échap ou un clic. Tant que la touche est
// tenue, les survols sont figés (surseoir) : la carte bouge sous une souris immobile.
let ENSEMBLE = null, CADRE_RENDU = null;  // CADRE_RENDU : le cadrage qu'on est en train de retrouver, si l'on rappuie aussitôt
const surseoir = () => !!ENSEMBLE?.fige;
const APPUI_BREF = 300, PIED_ENSEMBLE = TOUCH ? "" : " Maintenir V : toute la carte.";
function ouvrirEnsemble() {
  const S = SCENE;
  if (ENSEMBLE || !S || !CAM || state.list || forme() !== "carte" || VISITE || PTS.size) return false;
  const [genre, designee] = couperItem(DESIGNE?.dataset.item || "");
  const id = HL.prop || genre === "p" && designee || state.selected?.prop, p = id && propositionId(id);
  const [c, t] = p ? [p.c, p.t] : [HL.c || state.selected?.cand || state.selected?.star?.split("|")[0], HL.t];
  const centre = S.centres.find(k => k.ctr.c === c)?.ctr, theme = [...S.stars, ...S.rails].find(k => k.s.c === c && k.s.t === t)?.s;
  const etendre = (a, b, valeurs, marge) => { const v = valeurs.filter(Number.isFinite); return [Math.min(a, ...v.map(x => x - marge)), Math.max(b, ...v.map(x => x + marge))]; };
  const O = OVERVIEW, [x0, x1] = etendre(O.x0, O.x1, [p && AXES[state.x].get(p), theme?.sx?.c, centre?.x], (O.x1 - O.x0) * .04);
  const [y0, y1] = etendre(O.y0, O.y1, [p && AXES[state.y].get(p), theme?.sy?.c, centre?.y], (O.y1 - O.y0) * .04);
  let cible = clampCam({ x0, x1, y0, y1 });
  // déjà au cadrage d'ensemble : toute l'étendue des deux axes
  if (["x0", "x1", "y0", "y1"].every(k => Math.abs(cible[k] - CAM[k]) < .5)) {
    const [ax, ay] = [AXES[state.x].range, AXES[state.y].range];
    cible = clampCam({ x0: ax[0], x1: ax[1], y0: ay[0], y1: ay[1] });
  }
  voirDansLaVue(null); clearTimeout(REPLI); clearTimeout(DESIGNE_T); hideTip();
  if (ANIM) { cancelAnimationFrame(ANIM); ANIM = 0; S.cadrage = false; }
  const depart = CADRE_RENDU?.fin > performance.now() && CADRE_RENDU.scene === S ? CADRE_RENDU : { cam: { ...CAM }, user: USER_CAM };
  ENSEMBLE = { cam: depart.cam, user: depart.user, t0: performance.now(), scene: S, marques: [], fige: true };
  $("chart").classList.add("ensemble");
  if (p) {
    ENSEMBLE.marques = [...$("chart").querySelectorAll(`[data-id="${CSS.escape(p.id)}"]`)];
    for (const g of ENSEMBLE.marques) marquerOuverte(g, true, true);
  }
  USER_CAM = true;
  animate(CAM, cible, S.pe ?? 1, S.pe ?? 1, null, 420);
  return true;
}
// La souris est peut-être ailleurs après ce mouvement de caméra : à son prochain geste, ce qui n'est plus survolé se replie.
function reprendreSurvols() {
  document.addEventListener("pointermove", () => {
    if (!surseoir() && !DESIGNE && !$("chart").querySelector(".star:hover, .centre:hover, .sj-point:hover")) unhoverCand();
  }, { once: true });
}
// garder : un geste reprend la main, la carte reste là où elle est.
function fermerEnsemble(garder) {
  const E = ENSEMBLE; if (!E) return;
  ENSEMBLE = null;
  $("chart").classList.remove("ensemble");
  for (const g of E.marques) marquerOuverte(g, g.dataset.id === state.selected?.prop);
  if (SCENE !== E.scene || !CAM) { USER_CAM = E.user; return; }
  if (!garder) {
    USER_CAM = E.user; CADRE_RENDU = { ...E, fin: performance.now() + 420 };
    animate(CAM, clampCam(E.cam), SCENE.pe ?? 1, SCENE.pe ?? 1, null, 420);
  }
  reprendreSurvols();
}
function initEnsemble() {
  const saisie = e => e.target.closest?.("input, textarea, select, [contenteditable]");
  document.addEventListener("keydown", e => {
    if (ENSEMBLE && e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); fermerEnsemble(); return; }
    if (ENSEMBLE && ["Enter", " "].includes(e.key)) fermerEnsemble(true);  // une commande au clavier, comme un clic
    if (e.key.toLowerCase() !== "v" || e.ctrlKey || e.metaKey || e.altKey || saisie(e) || document.querySelector("dialog[open]") || pageCourante()) return;
    if (e.repeat) { if (ENSEMBLE) e.preventDefault(); return; }
    if (ENSEMBLE) { e.preventDefault(); fermerEnsemble(); } else if (ouvrirEnsemble()) e.preventDefault();
  }, true);
  document.addEventListener("keyup", e => {
    if (!surseoir() || e.key.toLowerCase() !== "v") return;
    if (performance.now() - ENSEMBLE.t0 > APPUI_BREF) fermerEnsemble();
    else { ENSEMBLE.fige = false; reprendreSurvols(); }  // la vue reste, les survols reprennent
  });
  window.addEventListener("blur", () => fermerEnsemble());
  document.addEventListener("pointerdown", () => fermerEnsemble(true), true);
  $("chart").addEventListener("wheel", () => fermerEnsemble(true), { capture: true, passive: true });
}

// ---------- la proposition ouverte ----------
// Un anneau à l'encre, détaché du point par un filet de papier, qui respire lentement à l'ouverture puis tant que la souris est
// sur la vue : on retrouve sa place sans que rien ne bouge pendant qu'on lit la fiche. Le même signe dans les trois affichages.
function marquerOuverte(g, on, vif = false) {
  if (!on) { g._repere?.forEach(e => e.remove()); g._repere = null; return; }
  if (g._repere?.[0].isConnected) { g._repere[1].classList.toggle("vif", vif); return; }
  const rond = g.querySelector(".core") || g.lastElementChild, a = n => rond.getAttribute(n) || 0, r = +a("r") + 5;
  g._repere = ["repere-fond", "repere-ouvert"].map(nom => el("circle", { class: nom, cx: a("cx"), cy: a("cy"), r }));
  g._repere[1].classList.toggle("vif", vif);
  g.prepend(...g._repere);
}
// Ouverte depuis la fiche ou une liste, sa ligne ou sa rangée peut être hors de l'écran : l'y amener. En une colonne, c'est la
// fiche qu'on vient de demander.
let A_AMENER = false;
function suivreOuverte() {
  if (A_AMENER) { A_AMENER = false; amenerOuverte(); }
  repeindreValeur();
}
function amenerOuverte() {
  const id = state.selected?.prop;
  if (!id || state.list || UNE_COLONNE.matches || forme() === "carte") return;
  const marques = [...vueActive().querySelectorAll(`[data-id="${CSS.escape(id)}"]`)];
  const visible = m => { const r = m.getBoundingClientRect(), y = r.top + r.height / 2, d = document.elementFromPoint(r.left + r.width / 2, y); return y > 0 && y < innerHeight && !d?.closest(ENTETES_COLLES); };
  if (!marques.length || marques.some(visible)) return;
  const r = marques[0].getBoundingClientRect();
  window.scrollBy({ top: r.top + r.height / 2 - innerHeight / 2, behavior: reducedMotion() ? "auto" : "smooth" });
}
