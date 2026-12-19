"use strict";
// ---------- Un seul choix d'affichage : « Sujet · Rangées · Carte » (sans axe, un axe, deux axes) ----------
// Tant qu'on n'a choisi ni « Rangées » ni « Carte », le sujet décide : les rangées s'il ne se lit que sur un axe, la carte
// sinon. Les réglages restent un menu : ils peuvent agir sur les trois.

// v : "sujet", "rangees", "carte", ou "" (rangées ou carte, d'après le sujet)
function allerAffichage(v) {
  feuilleReglages(false);
  if (v === state.affichage && !state.list) return;
  state.zoom = null; USER_CAM = false;
  if (state.list) { state.list = false; syncView(); }
  state.affichage = v;
  if (v === "sujet" && !state.search && !state.sujets.length) {
    const p = state.selected?.prop && D.proposals.find(q => q.id === state.selected.prop);
    if (p?.st && sujets().has(p.st)) return choisirSujets([p.st], true);
    state.selected = null;
  }
  render();
}
// Avant que la carte ne mesure sa place : la barre, et la note d'un sujet qui se lit mal sur deux axes.
function preparerVues() {
  const f = forme(), ici = state.affichage === "sujet" ? "sujet" : state.list ? state.affichage || (state.sujets.length ? formeAxes() : "carte") : f;
  for (const b of $("niveauChoix").querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.vue === ici));
  document.body.classList.toggle("affichage-sujet", state.affichage === "sujet");
  document.body.classList.toggle("affichage-rangees", f === "rangees");
  $("chartView").classList.toggle("sj-cache", f !== "carte");
  $("nvAxe")?.remove();
  if (f === "carte" && !state.list && state.sujets.length && formeAxes() === "rangees") {
    const note = creer("p", "sj-alerte"); note.id = "nvAxe";
    note.append("Peu de propositions sont notées sur deux axes. ",
      bouton("Voir en rangées", () => allerAffichage("rangees")));
    $("chartView").prepend(note);
  }
}
// Après le rendu : seule la vue choisie reste à l'écran.
let AFFICHE = "";
function entree(element) {
  if (!reducedMotion() && element.animate) element.animate([{ opacity: .35 }, { opacity: 1 }], { duration: 190, easing: "ease-out" });
}
function vueActive() {
  return state.list ? $("listView") : forme() === "sujet" ? $("reponsesView") : forme() === "rangees" ? $("rangeesView") : $("chartView");
}
function afficherVues() {
  const f = forme(), rangees = $("rangeesView"), reponses = $("reponsesView");
  $("unrated").classList.toggle("sj-cache", f !== "carte" || state.list);
  rangees.classList.toggle("hidden", f !== "rangees");
  reponses.classList.toggle("hidden", f !== "sujet");
  if (f === "rangees") { dessinerRangees(); marquerRangees(); }
  if (f === "sujet") dessinerReponses();
  const vue = [f, state.sujets.join(), state.list].join("|");
  if (AFFICHE && vue !== AFFICHE && !VISITE) {
    const cible = vueActive();
    cible.scrollTop = 0;
    entree(cible);
    const haut = $("app").getBoundingClientRect().top + parseFloat(getComputedStyle($("app")).paddingTop);
    if (haut < 0) window.scrollBy(0, haut - document.querySelector(".filters").offsetHeight - 8);
  }
  AFFICHE = vue;
}
// Après chaque fiche : ce que la sélection change dans les vues.
function suivreSelection() {
  if (state.list) marquerListe();
  if (forme() === "sujet") marquerReponses();
  suivreRangees();
  dessinerVoisinage();
  if (forme() === "carte" && !state.list) legendeCarte();
  majFil();
}

// ---------- le fil d'Ariane ----------
// Un seul pour les quatre vues, dans la barre collée : thème, sujet, candidat, proposition, selon ce qui est ouvert. Chaque
// niveau sauf le dernier y ramène. Sur une colonne, il reste sous les trois affichages.
let FIL = null;
function niveauxFil() {
  const sel = state.selected || {}, prop = sel.prop && D.proposals.find(q => q.id === sel.prop);
  const etoile = sel.cand ? "" : state.zoom || sel.star || (prop ? prop.c + "|" + prop.t : "");
  const [ec, et] = etoile.split("|"), c = sel.cand || ec;
  const ids = state.sujets, ts = [...new Set(ids.map(id => sujets().get(id).t))], choisi = choisisThemes();
  const theme = ids.length ? (ts.length === 1 ? ts[0] : "") : choisi.length === 1 ? choisi[0] : "";
  const n = [];
  if (theme) n.push({ texte: themeName(theme), aller: () => allerTheme(theme) });
  if (ids.length) n.push({ texte: nomSujets(ids), aller: () => { state.selected = null; state.zoom = null; USER_CAM = false; render(); } });
  if (c && CANDS.has(c)) n.push({ texte: candName(c), c, aller: () => selectCand(c) });
  if (et && et !== theme) n.push({ texte: themeName(et), aller: () => allerEtoile(etoile) });
  if (prop) n.push({ texte: maskText(prop.title) || prop.id });
  return n;
}
function toutVoir() {
  FILTRE_SUJET = "";
  const seul = choisisThemes().length === 1;
  if (!seul && !state.sujets.length && forme() === "carte") return versEnsemble();  // la carte y glisse
  if (seul) poserThemes([]);
  choisirSujets([]);
}
function allerTheme(t) {
  FILTRE_SUJET = "";
  if (state.affichage === "sujet") DEPLIES.add("nv|" + t);
  poserThemes([t]);
  choisirSujets([]);
}
function allerEtoile(key) {
  const s = LAST_STARS.find(q => q.key === key);
  if (s && !state.list && (s.sx || s.sy) && state.zoom !== s.key) return zoomIn(s);
  state.selected = { star: key }; renderDetail(); if (SCENE && SCENE.props.length) highlightSelectedProp();
}
function majFil() {
  if (!FIL) return;
  const n = niveauxFil(), avait = FIL.contains(document.activeElement), ol = creer("ol");
  const tous = [{ texte: state.affichage === "sujet" ? "Tous les sujets" : "Vue d’ensemble", aller: toutVoir }, ...n];
  tous.forEach((x, i) => {
    const li = creer("li"), ici = i === tous.length - 1, e = ici ? creer("span") : bouton("", x.aller);
    if (ici) e.setAttribute("aria-current", "page");
    if (x.c) e.append(etoileEl(x.c));
    e.append(x.texte); e.title = x.texte; li.append(e); ol.append(li);
  });
  FIL.replaceChildren(ol);
  if (!avait) FIL.scrollLeft = FIL.scrollWidth;
  if (avait) FIL.querySelector("li:nth-last-child(2) button")?.focus({ preventScroll: true });
}
function initFil() {
  FIL = creer("nav", "fil-ariane"); FIL.setAttribute("aria-label", "Fil d’Ariane");
  $("etatVue").prepend(FIL);
  const filtres = document.querySelector(".filters");
  const mesurer = () => {
    document.documentElement.style.setProperty("--filtres-h", filtres.offsetHeight + "px");
    requestAnimationFrame(() => { espaceDefilement(); ajusterHauteur(); });
  };
  mesurer();
  if (window.ResizeObserver) new ResizeObserver(mesurer).observe(filtres);
}

// « Sujet » : la question et les titres des colonnes restent collés pendant qu'on défile ; les titres se placent sous la
// question, dont la hauteur change avec la largeur.
let QUESTIONS_VUES = null;
function ancrerQuestions() {
  if (!window.ResizeObserver) return;
  QUESTIONS_VUES = QUESTIONS_VUES || new ResizeObserver(es => {
    for (const e of es) e.target.parentElement?.style.setProperty("--q-h", e.target.offsetHeight + "px");
  });
  QUESTIONS_VUES.disconnect();
  for (const h of $("reponsesView").querySelectorAll(".sj-question > h3")) QUESTIONS_VUES.observe(h);
}
function initAffichage() {
  for (const b of $("niveauChoix").querySelectorAll("button")) {
    b.insertAdjacentHTML("afterbegin", dessinIcone(b.dataset.vue === "carte" ? "constellation" : b.dataset.vue));
    b.addEventListener("click", () => allerAffichage(b.dataset.vue));
  }
  initFil();
  initSujets();
  initRangees();
}
