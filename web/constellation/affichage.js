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
  if (ici !== "carte" || VISITE || !UNE_COLONNE.matches) {
    retourPleinEcran = false;
    if ($("chartView").classList.contains("agrandie")) {
      $("chartView").classList.remove("agrandie");
      $("chart").classList.add("scrollmode");
    }
  }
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
    lectureCarte();
  } else if (!vueRedessinee) {
    // Lors d’un rendu complet, afficherVues construit déjà les rangées et les réponses.
    if (forme() === "sujet") marquerReponses();
    else suivreRangees(source);
  }
  majFil();
}

// ---------- le fil d'Ariane ----------
// Un seul pour les quatre vues, dans la barre collée, et un seul ordre : thème › sujet (où l'on est), candidat (qui), proposition.
// Une proposition a ainsi la même adresse quel que soit le chemin suivi, et chaque nom mène partout au même endroit : un thème,
// chez tous les candidats ; un sujet, sa comparaison ; un candidat, sa fiche. Sur une colonne, il reste sous les affichages.
let FIL = null;
function niveauxFil() {
  const sel = state.selected || {}, [candidat, tEtoile] = (sel.star || "").split("|"), p = sel.prop && propositionId(sel.prop);
  const c = sel.cand || candidat || p?.c, ids = state.sujets, choisis = choisisThemes();
  const rangee = !ids.length && p && sujets().has(p.st) ? p.st : "";  // le sujet de la proposition ouverte, même si l'on n'est pas passé par lui
  const parents = new Set((rangee ? [rangee] : ids).map(id => sujets().get(id).t));
  const theme = parents.size ? parents.size === 1 && [...parents][0] : themeCommun() || tEtoile || p?.t || (choisis.length === 1 && choisis[0]);
  const n = [];
  if (theme) n.push({ texte: themeName(theme), t: theme, item: "t:" + theme, aller: () => allerTheme(theme) });
  else if (choisis.length) n.push({ texte: `${choisis.length} thèmes`, aller: () => { effacerRecherche(); choisirSujets([]); } });
  if (rangee || ids.length === 1) {
    const id = rangee || ids[0];
    n.push({ texte: nomSujet(id), st: id, item: "s:" + id, aller: () => { effacerRecherche(); if (rangee) ouvrirSujet(id, c); else choisirSujets(ids); } });
  } else if (ids.length) n.push({ texte: nomSujets(ids), aller: () => { effacerRecherche(); choisirSujets(ids); } });
  if (state.search) n.push({ texte: `« ${state.search} »`, aller: versEnsemble });
  if (c && CANDS.has(c)) n.push({ texte: candName(c), c, item: "c:" + c, aller: () => selectCand(c) });
  if (p) n.push({ texte: maskText(p.title) || p.id, point: true, item: "p:" + p.id });
  return n;
}
function effacerRecherche() {
  state.sens = false; state.search = $("search").value = "";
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
  // En rangées et sur la carte : le thème ouvert chez tous les candidats. Dans « Sujet » et la liste, il filtre.
  if (!state.list && forme() !== "sujet") {
    const f = forme();
    effacerRecherche(); reprendreAxes();
    if (state.sujets.length) state.affichage = f;  // sans sujet, rester dans la vue où l'on est
    state.sujets = []; state.hiddenThemes.delete(t); state.zoom = null; state.selected = { theme: t }; USER_CAM = false;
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
// Un clic sur le fond referme ce qu'on vient d'ouvrir : la proposition, puis sa pastille, puis la fiche du candidat.
function remonter() {
  const sel = state.selected || {};
  // L’auteur identifie la proposition, il ne constitue pas un niveau de comparaison.
  if (sel.prop && themeCommun()) return montrerFiche({ theme: themeCommun() });
  if (sel.theme) return versEnsemble();
  if (sel.star && sel.prop && !state.sujets.length && !state.search) return allerEtoile(sel.star);
  if (sel.star) return selectCand(sel.star.split("|")[0]);
  if (sel.cand && !state.sujets.length && !state.search) return versEnsemble();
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
    if (x.item) designe(e, x.item);
    if (x.c) e.append(etoileEl(x.c));
    if (x.t) e.append(motNiveau("Thème"), themeEl(x.t));
    if (x.st) e.append(motNiveau("Sujet"), sujetEl(x.st));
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

// ---------- où l'on se retrouve en fermant une fiche ----------
// Au clavier, fermer rend le focus à la ligne ou à la marque de ce qu'on lisait. Les vues se redessinent en entier : on retient
// ce qu'un élément représente, jamais l'élément.
let ORIGINE = null;  // dernière marque activée dans la vue : d'où la fiche a été ouverte
let RETOUR = null;   // focus à rendre à la vue : ce qui était ouvert, et d'où l'on venait
const ENTETES_COLLES = ".filters, .sj-reperes, .sj-question > h3, .sj-col-tete, thead, .detail-head";
const REPERES = ["id", "key", "sujet", "theme", "c", "t", "q"];
const ACTIVABLES = "button, a[href], [tabindex]";
function empreinte(e) {
  const vue = vueActive();
  if (!e || !vue.contains(e)) return null;
  const chemin = [];
  for (let n = e; n && n !== vue; n = n.parentElement) {
    const traits = REPERES.filter(k => n.dataset[k]).map(k => `[data-${k}="${CSS.escape(n.dataset[k])}"]`).join("");
    if (traits || n === e) chemin.unshift(n.localName + (traits || (n.classList[0] ? "." + CSS.escape(n.classList[0]) : "")));
  }
  const selecteur = chemin.join(" ");
  return { selecteur, rang: marques(selecteur).indexOf(e), c: e.closest("[data-c]")?.dataset.c || e.dataset.key?.split("|")[0] };
}
const marques = selecteur => [...vueActive().querySelectorAll(selecteur)].filter(e => e.matches(ACTIVABLES));
const retrouver = o => { const m = o ? marques(o.selecteur) : []; return m[o?.rang] || m[0]; };
// Ce qui montre une sélection dans la vue, du plus précis au plus large : la proposition, son thème, son sujet, son candidat.
function marquesDe({ prop, star, sujet, cand }) {
  const d = (k, v) => `[data-${k}="${CSS.escape(v)}"]`, [c, t] = (star || "").split("|"), qui = cand || c, out = [];
  if (prop) out.push(`${d("id", prop)}, tr${d("key", prop)}`);
  if (star) out.push(`tr${d("key", star)}, .sj-pastille${d("key", star)}, .star${d("c", c)}${d("t", t)}:not(.pt)`);
  if (sujet) out.push(`.nv-sujet${d("sujet", sujet)}, .sj-sujet${d("key", qui + "|" + sujet)}`);
  if (qui) out.push(`.sj-candidat${d("c", qui)}, .centre${d("c", qui)}, .sj-rang${d("c", qui)} :is(.sj-rang-nom, .sj-astre, .sj-sujet.sj-moyeu)`);
  return out.map(marques);
}
const boutonVue = () => $("niveauChoix").querySelector('[aria-pressed="true"]') || $(UNE_COLONNE.matches ? "reglagesBtn" : "viewToggle");
// Toute croix et Échap passent par ici. À la souris, rien ne prend le focus.
function fermerFiche(fermer) {
  const ici = document.activeElement;
  RETOUR = LAST_TYPE !== "key" || VISITE ? null
    : { cle: DETAIL_CLE, sel: state.selected || {}, sujets: state.sujets, origine: ORIGINE, ici, dansVue: empreinte(ici), rendu: false };
  fermer();
  rendreFocus();
}
// Appelée après chaque dessin : la fermeture d'un thème est animée, et la colonne qui se referme fait redessiner la vue.
function rendreFocus() {
  const R = RETOUR, actif = document.activeElement;
  if (!R || DETAIL_CLE === R.cle) return;  // pas encore fermée
  const deja = R.rendu; R.rendu = true;
  if (deja ? actif && actif !== document.body : R.ici !== document.body && R.ici.isConnected && !$("detail").contains(R.ici)) return;  // focus en place
  // Un thème ou un sujet ouvert est commun à tous : on revient à sa marque chez le candidat où l'on était.
  const c = R.origine?.c, { prop, star, cand, theme } = R.sel, quitte = R.sujets.length === 1 && !state.sujets.length;
  const sel = prop || star || cand ? R.sel : { star: theme && c && c + "|" + theme, sujet: quitte && R.sujets[0], cand: c };
  const [exactes = [], ...larges] = marquesDe(sel), origine = retrouver(R.origine);
  const cibles = [retrouver(R.dansVue), exactes.includes(origine) && origine, ...exactes, origine, ...larges.flat(), ...marquesDe({ cand: c }).flat(), boutonVue()];
  // Le focus seul : ni bulle, ni constellation dépliée, ni caméra, que le survol au clavier déclencherait.
  LAST_TYPE = "touch";
  const e = cibles.find(e => { if (e) e.focus({ preventScroll: true }); return e && document.activeElement === e; });  // une marque repliée ne le prend pas
  LAST_TYPE = "key";
  if (!e) return;
  // Hors de l'écran ou sous un entête collé : la ramener au milieu. Une rangée qui glisse encore compte à sa place d'arrivée.
  const r = e.getBoundingClientRect(), rang = e.closest(".sj-rang"), glisse = rang ? new DOMMatrix(getComputedStyle(rang).transform).f : 0;
  const y = r.top + r.height / 2 - glisse, dessus = document.elementFromPoint(r.left + r.width / 2, y);
  if (!dessus || (!e.contains(dessus) && dessus.closest(ENTETES_COLLES))) centrerVue(y);
}
// ---------- où l'on se retrouve dans la fiche ----------
// Chaque commande de la fiche la redessine en entier : au clavier, on se retrouverait en haut de la page. Appelée avant de la
// redessiner, rend de quoi replacer le focus après. Même fiche : la même commande. Autre fiche : son titre. Autre vue
// (« Comparer les candidats », « Voir ce sujet sur l'axe ») : ce qu'on lisait, dans cette vue.
const ETATS = ["lie", "proche", "efface", "sel"];
// Une commande se reconnaît à son nom ; ce qui déplie, à son rang, car son nom change (« + 6 autres », « Replier ») ; à son
// `data-signe`, quand elle peut changer de place.
const signeDe = e => [e.localName, [...e.classList].find(c => !ETATS.includes(c)),
  e.dataset.signe ? "=" + e.dataset.signe : e.hasAttribute("aria-expanded") ? "" : "=" + (e.getAttribute("aria-label") || e.textContent)].join("|");
const pareilles = signe => [...$("detail").querySelectorAll(signe.split("|")[0])].filter(x => signeDe(x) === signe);
let VUE_FICHE = "";  // la vue pour laquelle la fiche est dessinée
function garderFocus() {
  const e = document.activeElement, vue = forme() + state.list, autreVue = vue !== VUE_FICHE;
  VUE_FICHE = vue;
  if (LAST_TYPE !== "key" || VISITE || RETOUR || !$("detail").contains(e)) return null;
  const signe = signeDe(e), rang = pareilles(signe).indexOf(e), titre = e.localName === "h3";
  return memeFiche => {
    if (autreVue) return viserVue(state.selected || {});
    const cible = !memeFiche || titre ? null : e.isConnected ? e : pareilles(signe)[rang];  // « Tout afficher » disparaît en servant : le titre
    cible?.focus({ preventScroll: true });
    if (!(cible && document.activeElement === cible) && !focusTitre()) return viserVue({});  // colonne refermée
    requestAnimationFrame(() => montrerFocus());  // sur une colonne, la vue du dessus change encore de hauteur
  };
}
// De la fiche vers la vue : rendreFocus y porte le focus, une fois la vue dessinée.
function viserVue(sel) { RETOUR = { sel, sujets: [], ici: document.activeElement, rendu: false }; }
// Le titre de la fiche ouverte, pas celui du guide : lu en premier, et Tab continue dans la fiche.
function focusTitre() {
  const h = $("detail").classList.contains("guide") ? null : $("detail").querySelector(".detail-head h3");
  if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); }
  return !!h && document.activeElement === h;
}
// Une liste repliée remonte sa commande : la ramener à l'écran, dans la colonne ou, sur une colonne, dans la page.
function montrerFocus(e = document.activeElement) {
  const corps = $("detailCorps");
  if (!$("detail").contains(e) || e === corps) return;
  const r = e.getBoundingClientRect(), y = r.top + r.height / 2, dessus = document.elementFromPoint(r.left + r.width / 2, y);
  if (dessus && (e.contains(dessus) || corps.contains(dessus) && dessus.contains(e))) return;
  if (UNE_COLONNE.matches) e.localName === "h3" ? defilerFiche() : window.scrollBy(0, y - innerHeight / 2);
  else if (corps.contains(e)) { const b = corps.getBoundingClientRect(); corps.scrollTop += y - b.top - b.height / 2; }
}
function initRetour() {
  const activer = e => { const m = e.target.closest?.(ACTIVABLES); if (m && vueActive().contains(m)) ORIGINE = empreinte(m); };
  $("app").addEventListener("click", activer, true);
  $("app").addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") activer(e); }, true);
  document.addEventListener("pointerdown", () => { RETOUR = null; }, true);
  document.addEventListener("keydown", () => { if (RETOUR?.rendu) RETOUR = null; }, true);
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
  initRetour();
  initSujets();
  initRangees();
  initSurvol();
  initEnsemble();
}
