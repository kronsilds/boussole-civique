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
  if (v === "carte" && themeRangees()) state.selected.theme = themeRangees();
  if (v === "sujet" && state.selected?.prop) delete state.selected.theme;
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
  const f = forme(), ici = state.list ? "" : f;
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
  // Déjà en rangées, et un autre niveau est demandé : les marques s'y déploient, la page ne bouge pas.
  const deployer = f === "rangees" && AFFICHE.startsWith("rangees|") && !rangees.classList.contains("hidden") && !VISITE && niveauRangees() !== NIVEAU_RANG;
  $("unrated").classList.toggle("sj-cache", f !== "carte" || state.list);
  rangees.classList.toggle("hidden", f !== "rangees");
  reponses.classList.toggle("hidden", f !== "sujet");
  if (f === "rangees") { if (deployer) changerRangees(RANG_SOURCE); else dessinerRangees(); marquerRangees(); RANG_SOURCE = ""; }
  if (f === "sujet") dessinerReponses();
  const vue = [f, state.sujets.join(), state.list, state.tab, !!state.search, f === "sujet" && choisisThemes().join()].join("|");
  if (AFFICHE && vue !== AFFICHE && !VISITE && !deployer) {
    const cible = vueActive();
    entree(cible);
    const haut = $("app").getBoundingClientRect().top + parseFloat(getComputedStyle($("app")).paddingTop);
    if (haut < 0 && !CHOIX) window.scrollBy(0, haut - document.querySelector(".filters").offsetHeight - 8);
  }
  AFFICHE = vue;
}
// Après chaque fiche : ce que la sélection change dans les vues.
function suivreSelection(vueRedessinee, source) {
  if (state.list) marquerListe();
  else if (forme() === "carte" && SCENE) {
    highlightSelectedProp();
    dessinerVoisinage();
    legendeCarte();
  } else if (!vueRedessinee) {
    // Lors d’un rendu complet, afficherVues construit déjà les rangées et les réponses.
    if (forme() === "sujet") marquerReponses();
    else suivreRangees(source);
  }
  majFil();
}

// ---------- le fil d'Ariane ----------
// Un seul pour les quatre vues, dans la barre collée : thème, sujet, candidat, proposition, selon ce qui est ouvert. Chaque
// niveau sauf le dernier y ramène. Sur une colonne, il reste sous les trois affichages.
let FIL = null;
// Le fil et le clic sur le fond remontent exactement la même hiérarchie.
const propDansSujet = sel => sel.prop && (state.sujets.length || state.search);
function niveauxFil() {
  const sel = state.selected || {}, [candidat, t] = (sel.star || "").split("|");
  const c = sel.cand || candidat, ids = state.sujets, choisis = choisisThemes();
  const parents = new Set(ids.map(id => sujets().get(id).t));
  const theme = parents.size === 1 ? [...parents][0] : choisis.length === 1 ? choisis[0] : "";
  const n = [];
  if (theme) n.push({ texte: themeName(theme), t: theme, aller: () => allerTheme(theme) });
  else if (choisis.length) n.push({ texte: `${choisis.length} thèmes`, aller: () => { effacerRecherche(); choisirSujets([]); } });
  if (ids.length) n.push({ texte: nomSujets(ids), aller: () => { effacerRecherche(); choisirSujets(ids); } });
  if (state.search) n.push({ texte: `${state.sens ? "Sens" : "Mots"} · « ${state.search} »`, aller: versEnsemble });
  const ouvert = themeCommun();
  if (ouvert) n.push({ texte: ouvert === theme ? (parSujets() ? "Sujets du thème" : "Propositions du thème") : themeName(ouvert), t: ouvert,
    aller: () => montrerFiche({ theme: ouvert }) });
  if (c && CANDS.has(c)) n.push({ texte: candName(c), c, aller: () => selectCand(c) });
  if (!ouvert && t && (t !== theme || !propDansSujet(sel))) n.push({ texte: t === theme ? "Propositions du thème" : themeName(t), t, aller: () => allerEtoile(sel.star) });
  const prop = sel.prop && D.proposals.find(q => q.id === sel.prop);
  if (prop) n.push({ texte: maskText(prop.title) || prop.id, point: true });
  return n;
}
function effacerRecherche() {
  state.search = $("search").value = "";
  SENS_MESSAGE = "";
}
function toutVoir() {
  FILTRE_SUJET = "";
  if (!state.search && !state.hiddenThemes.size && !state.sujets.length) return versEnsemble();
  effacerRecherche();
  poserThemes([]);
  choisirSujets([]);
}
function allerTheme(t) {
  FILTRE_SUJET = "";
  // En rangées, remonter d'un sujet : son thème ouvert, les sujets de chacun.
  if (!state.list && forme() === "rangees" && themeCommun() !== t) {
    effacerRecherche(); reprendreAxes();
    state.sujets = []; state.hiddenThemes.delete(t); state.zoom = null; state.selected = { theme: t };
    return render();
  }
  effacerRecherche();
  poserThemes([t]);
  choisirSujets([]);
}
function allerEtoile(key) {
  const s = LAST_STARS.find(q => q.key === key);
  if (s && !state.list && (s.sx || s.sy) && state.zoom !== s.key) return zoomIn(s);
  state.selected = { star: key }; renderDetail();
}
function remonter() {
  // L’auteur identifie la proposition, il ne constitue pas un niveau de comparaison.
  if (state.selected?.prop && themeCommun()) return montrerFiche({ theme: themeCommun() });
  if (state.selected?.theme) return versEnsemble();
  const n = niveauxFil();
  if (n.length) (n.at(-2)?.aller || toutVoir)();
  else if (forme() === "sujet" && FILTRE_SUJET) { FILTRE_SUJET = ""; render(); }
}
function clicFond(e) {
  if (clicsFermeture.has(e) || e.defaultPrevented || VISITE || e.detail > 1 || !getSelection().isCollapsed) return;
  if (e.target.closest("button, a, input, select, summary, label, [role=button], .clickable, #chart, #axePop, .side")) return;
  // Les gouttières, espaces entre colonnes et fonds des rangées, jamais le texte.
  if (e.target.matches("#app, .sj-reponses > div, .sj-question > h3, .sj-col-tete, .sj-reperes, .sj-tete, .sj-echelle, .crumbs, #chartView, #rangeesView, #reponsesView, .sj-rang, .sj-sujet-ligne, .sj-cle, .sj-zone, .sj-hors, .sj-zone svg, .sj-hors svg, .sj-colonnes, .sj-colonne, .sj-colonne > div:not(.sj-col-tete), .sj-rep, .sj-qui, .nv-sujets, .nv-themes, .nv-puces, .nv-tete, .sj-question")) remonter();
}
function majFil() {
  if (!FIL) return;
  const n = niveauxFil(), avait = FIL.contains(document.activeElement), ol = creer("ol");
  const tous = [{ texte: state.list ? "Liste" : state.affichage === "sujet" ? "Tous les sujets" : "Vue d’ensemble", aller: toutVoir }, ...n];
  tous.forEach((x, i) => {
    const li = creer("li"), ici = i === tous.length - 1, e = ici ? creer("span") : bouton("", x.aller);
    if (ici) e.setAttribute("aria-current", "page");
    if (x.c) e.append(etoileEl(x.c));
    if (x.t) e.append(pictoEl(x.t));
    if (x.point) e.append(creer("i", "fil-point"));
    e.append(creer("span", "fil-libelle", x.texte)); e.title = x.texte; li.append(e); ol.append(li);
  });
  FIL.replaceChildren(ol);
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
  $("app").addEventListener("click", clicFond);
  initFil();
  initSujets();
  initRangees();
}
