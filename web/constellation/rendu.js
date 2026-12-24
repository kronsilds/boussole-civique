"use strict";
// ---------- Agrégation ----------
// sujets : faux pour compter sans le filtre par sujet (listes du panneau).
function visibleProps({ sujets = true } = {}) {
  const words = searchWords(), choisis = sujets ? state.sujets : [];
  return D.proposals.filter(p => !state.hiddenCands.has(p.c) && !state.hiddenThemes.has(p.t) && (state.scope === "all" || p.sel === "n8")
    && (!choisis.length || choisis.includes(p.st)) && (!words.length || matchesSearch(p, words)));
}
// La carte est filtrée (recherche ou sujet) : toutes les pastilles sont montrées, et les points quand ils restent lisibles.
const filtreActif = () => searchWords().length > 0 || state.sujets.length > 0;
// Recherche par mots, commune aux deux vues : tous les mots doivent figurer dans le titre ou la citation (sans tenir compte des accents ni de la casse),
// les siens ou ceux de ses autres formulations.
// Le texte cherché est celui qu'on voit : avec les noms masqués, un nom de candidat ne permet pas de retrouver une proposition.
const foldText = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
let SEARCH_KEY = null, SEARCH_WORDS = [];
function searchWords() {
  if (state.sens && !sensActif()) return [];  // « Sens » : rien n'est filtré tant que la réponse n'est pas là
  if (SEARCH_KEY !== state.search) { SEARCH_KEY = state.search; SEARCH_WORDS = foldText(state.search).split(/\s+/).filter(Boolean); }
  return SEARCH_WORDS;
}
const SEARCH_MAX_POINTS = 400;  // au-delà, trop de points pour rester lisibles : seules les étoiles sont tracées
let SEARCH_TEXT = new Map(), SEARCH_MASKED = null;
function matchesSearch(p, words) {
  return state.sens ? SENS.scores.has(p.id) : matchesWords(p, words);
}
function matchesWords(p, words) {
  if (SEARCH_MASKED !== state.masked) { SEARCH_TEXT = new Map(); SEARCH_MASKED = state.masked; }
  let t = SEARCH_TEXT.get(p.id);
  if (t === undefined) { t = foldText([p, ...(RATTACHEES.get(p.id) || [])].map(q => maskText(q.title) + " " + maskText(citationDe(q))).join(" \n ")); SEARCH_TEXT.set(p.id, t); }
  return words.every(w => t.includes(w));
}
function stats(values) {
  // values : [valeur, poids]. Centre selon la statistique choisie ; bande = quartiles (ou ± σ pour la moyenne simple).
  let sw = 0, s = 0;
  for (const [v, w] of values) { sw += w; s += v * w; }
  if (!sw) return null;
  const mean = s / sw;
  let sv = 0; for (const [v, w] of values) sv += w * (v - mean) ** 2;
  const sd = Math.sqrt(sv / sw);
  const sorted = values.slice().sort((a, b) => a[0] - b[0]);
  const q = f => { let acc = 0; for (const [v, w] of sorted) { acc += w; if (acc >= f * sw - 1e-9) return v; } return sorted[sorted.length - 1][0]; };
  const med = q(.5), q1 = q(.25), q3 = q(.75), lo20 = q(.2), hi80 = q(.8);
  // moyenne robuste : moyenne pondérée des valeurs entre les 20e et 80e centiles (les extrêmes de chaque côté sont écartés)
  let tw = 0, ts = 0; for (const [v, w] of sorted) if (v >= lo20 && v <= hi80) { tw += w; ts += v * w; }
  const trimmed = tw ? ts / tw : med;
  const c = state.stat === "median" ? med : state.stat === "robust" ? trimmed : mean, quart = state.stat !== "mean";
  // Part des propositions de chaque côté du centre d'un axe signé (hors zone neutre −10..+10), pour les phrases de lecture,
  // avec les mêmes poids que la position et la zone claire.
  let wNeg = 0, wPos = 0; for (const [v, w] of values) { if (v < -10) wNeg += w; else if (v > 10) wPos += w; }
  return { mean, sd, med, q1, q3, trimmed, n: values.length, c, lo: quart ? q1 : mean - sd, hi: quart ? q3 : mean + sd, fNeg: wNeg / sw, fPos: wPos / sw,
    min: sorted[0][0], max: sorted[sorted.length - 1][0] };
}
const STAT_NAME = { robust: "moyenne robuste", median: "médiane", mean: "moyenne" };
function weightOf(p) { if (!state.weighted) return 1; const i = importance(p); return i == null ? 0.5 : Math.max(i, 1) / 50; }
// Poids d'un thème dans le centre du candidat, sur un axe : importance moyenne de ses propositions × racine du nombre
// n de celles qui sont notées sur cet axe. L'importance (place et reprises dans le programme) compte d'abord ; un
// thème fourni pèse plus qu'un thème à une seule mesure, sans que le nombre l'emporte (4 fois plus de mesures = 2 fois
// plus de poids). Essais : docs/questionnaire_q2_2027.md. Thèmes égaux si la pondération par l'importance est désactivée.
function themeWeight(s, n) {
  if (!state.weighted) return 1;
  if (s._tw == null) s._tw = s.props.reduce((a, p) => a + weightOf(p), 0) / Math.max(s.props.length, 1);
  return s._tw * Math.sqrt(Math.max(n || 1, 1));
}
function axisVals(props, key) {
  const ax = AXES[key], out = [];
  for (const p of props) { const v = ax.get(p); if (v != null) out.push([v, weightOf(p)]); }
  return out;
}
function buildStars(props) {
  const groups = new Map();
  for (const p of props) { const k = p.c + "|" + p.t; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(p); }
  const stars = [];
  for (const [k, ps] of groups) {
    const [c, t] = k.split("|");
    const sx = stats(axisVals(ps, state.x)), sy = stats(axisVals(ps, state.y));
    let halo = null;
    if (state.halo === "n") halo = ps.length; else { const sh = stats(axisVals(ps, state.halo)); halo = sh && sh.c; }
    stars.push({ key: k, c, t, props: ps, n: ps.length, sx, sy, halo });
  }
  return stars;
}
function centres(stars) {
  // Centre d'un candidat, axe par axe : chaque coordonnée est la statistique choisie des étoiles concernées par cet axe
  // (chaque thème pèse selon l'importance moyenne de ses propositions et la racine du nombre de celles qui sont notées
  // sur l'axe), y compris les étoiles en marge.
  const by = new Map();
  for (const s of stars) { if (!s.sx && !s.sy) continue; if (!by.has(s.c)) by.set(s.c, []); by.get(s.c).push(s); }
  const out = [];
  for (const [c, ss] of by) {
    const xs = ss.filter(s => s.sx), ys = ss.filter(s => s.sy);
    if (!xs.length || !ys.length) continue;
    // axe simple : statistique des étoiles concernées ; axe combiné : combinaison des centres par composante
    const x = COMPOSITES[state.x] ? centreOf(ss, state.x) : stats(xs.map(s => [s.sx.c, themeWeight(s, s.sx.n)])).c;
    const y = COMPOSITES[state.y] ? centreOf(ss, state.y) : stats(ys.map(s => [s.sy.c, themeWeight(s, s.sy.n)])).c;
    if (x == null || y == null) continue;
    const fx = fiabilite(ss, state.x), fy = fiabilite(ss, state.y), axeFaible = fx <= fy ? state.x : state.y;
    out.push({ c, x, y, nx: xs.length, ny: ys.length, fiab: Math.min(fx, fy), axeFaible, faible: maillon(ss, axeFaible),
               fragile: Math.min(fx, fy) < SEUIL_FRAGILE });
  }
  return out;
}
// Étoile notée sur un seul des deux axes (dessinée en marge) : renvoie l'axe et sa statistique, sinon null.
// Tracé d'une étoile à cinq branches centrée en 0, pointe en haut (R : rayon des pointes, r : des creux).
function etoileBranches(R, r) {
  return Array.from({ length: 10 }, (_, i) => {
    const a = -Math.PI / 2 + i * Math.PI / 5, d = i % 2 ? r : R;
    return `${i ? "L" : "M"}${(d * Math.cos(a)).toFixed(2)} ${(d * Math.sin(a)).toFixed(2)}`;
  }).join("") + "Z";
}
function railOf(s) {
  if (s.sx && !s.sy) return { onX: true, k: state.x, st: s.sx, other: state.y };
  if (s.sy && !s.sx) return { onX: false, k: state.y, st: s.sy, other: state.x };
  return null;
}
// ---------- Rendu ----------
function render() {
  if (!D) return;
  if (VISITE) state.affichage = "";  // la visite se déroule sur la carte
  normaliserChoix();
  preparerVues();  // avant que la carte ne mesure sa place
  document.documentElement.dataset.dark = currentDark() ? "1" : "0";
  $("themeToggle").title = currentDark() ? "Passer au thème clair" : "Passer au thème sombre";
  syncSens();
  renderLegend();
  const props = visibleProps();
  const stars = buildStars(props);
  LAST_STARS = stars;
  // Une fiche ne doit pas survivre à la disparition de son contenu après filtrage.
  if (!VISITE) {
    const sel = state.selected, star = sel?.star && stars.find(s => s.key === sel.star);
    if (sel?.theme && sel.prop && !themeCommun()) delete sel.theme;
    if ((sel?.theme && (!themeCommun() || !stars.some(s => s.t === sel.theme)))
        || (sel?.prop && !star?.props.some(p => p.id === sel.prop)) || (sel?.star && !star)
        || (sel?.cand && !stars.some(s => s.c === sel.cand))) state.selected = null;
    const ensemble = themeCommun() || (sel?.ensemble && filtreActif() && props.length <= SEARCH_MAX_POINTS);
    state.zoom = !ensemble && !state.list && forme() === "carte" && state.selected && (star?.sx || star?.sy) ? star.key : null;
  }
  actualiserNombre(propositionsAffichees(props));
  const commun = themeCommun();
  const carte = commun && forme() === "carte" ? stars.filter(s => s.t === commun) : stars;
  if (VISITE && state.zoom && !stars.some(s => s.key === state.zoom)) state.zoom = null;
  $("chartView").classList.toggle("hidden", state.list);
  $("listView").classList.toggle("hidden", !state.list);
  if (state.list) renderList(stars, props); else renderChart(carte);
  renderDetail(stars, true);
  if (!state.list && forme() === "carte") renderUnrated(carte);
  afficherVues();
  listeSujets();
  espaceDefilement();
  placerMenus();
  planUrl();
  rendreFocus();
  suivreOuverte();
}

// Les listes du panneau (choix.js) : une puce choisie est cerclée ; rien de choisi, elles sont toutes pleines.
const AIDE_PUCE = seul => "Clic : choisir ou retirer · Ctrl + clic : " + seul;
function renderLegend() {
  const leg = $("legend"), ae = document.activeElement;
  const focC = ae && ae.closest && ae.closest("#legend") ? ae.dataset.cand : null, focT = ae && ae.closest && ae.closest("#themeLegend") ? ae.dataset.theme : null;
  const cands = choisisCands(), themes = choisisThemes();
  const nCands = compterSans("hiddenCands", "c"), nThemes = compterSans("hiddenThemes", "t", { sujets: false });
  leg.replaceChildren(); leg.classList.toggle("a-choix", cands.length > 0);
  const ordre = [...CANDIDATS_PUBLIES].sort((a, b) => (estRetire(a) - estRetire(b)) || candName(a).localeCompare(candName(b), "fr"));
  leg.append(creer("div", "legend-sous", "Candidats en lice"));
  let sous = false;
  for (const id of ordre) {
    if (estRetire(id) && !sous) {
      sous = true;
      const l = document.createElement("div"); l.className = "legend-sous"; l.textContent = "Candidatures retirées · masquées par défaut";
      leg.append(l);
    }
    const b = document.createElement("button"); b.className = "chip" + (estRetire(id) ? " retire" : ""); b.type = "button"; b.dataset.cand = id;
    b.setAttribute("aria-pressed", String(cands.includes(id)));
    const sw = etoileEl(id); sw.querySelector("path").setAttribute("fill", "var(--c)");  // l'étoile du candidat, comme sur la carte
    b.style.setProperty("--c", state.compare.includes(id) ? candColor(id) : couleurPropre(id));  // sa couleur, sauf comparé
    const t = document.createElement("span"); t.textContent = candName(id);
    b.append(sw, t); compte(b, nCands.get(id));
    b.title = (estRetire(id) ? retraitTexte(id) + " " : "") + AIDE_PUCE("ce candidat seul");
    b.addEventListener("click", e => { poserCands(basculer(choisisCands(), id, e.ctrlKey || e.metaKey)); render(); });
    designe(b, "c:" + id); apercuChoix(b, { c: id });
    leg.append(b);
  }
  if (focC) { const f = leg.querySelector(`[data-cand="${focC}"]`); if (f) f.focus({ preventScroll: true }); }
  const tl = $("themeLegend"); tl.replaceChildren(); tl.classList.toggle("a-choix", themes.length > 0);
  tl.append(creer("div", "legend-sous", "Thèmes du programme"));
  for (const [id, t] of THEMES) {
    const b = document.createElement("button"); b.className = "chip"; b.type = "button"; b.dataset.theme = id;
    b.setAttribute("aria-pressed", String(themes.includes(id)));
    b.innerHTML = document.getElementById("pi-" + id) ? `<svg class="chip-picto" viewBox="0 0 24 24" aria-hidden="true"><use href="#pi-${id}"/></svg>` : "";
    b.append(t.short || t.label); compte(b, nThemes.get(id));
    b.title = AIDE_PUCE("ce thème seul");
    b.addEventListener("click", e => { poserThemes(basculer(choisisThemes(), id, e.ctrlKey || e.metaKey)); render(); });
    designe(b, "t:" + id); apercuChoix(b, { t: id });
    tl.append(b);
  }
  if (focT) { const f = tl.querySelector(`[data-theme="${focT}"]`); if (f) f.focus({ preventScroll: true }); }
  const enLice = ordre.filter(id => !estRetire(id));
  // « choisi » : la valeur nomme le choix ; « plusieurs » : elle ne dit qu'un nombre, le libellé reste utile
  $("candsBtn").classList.toggle("choisi", cands.length > 0); $("candsBtn").classList.toggle("plusieurs", cands.length > 3);
  $("themesBtn").classList.toggle("choisi", themes.length > 0); $("themesBtn").classList.toggle("plusieurs", themes.length > 2);
  $("candsNom").textContent = !cands.length ? `Tous (${enLice.length})` : cands.length <= 3 ? cands.map(candShort).join(", ") : `${cands.length} choisis`;
  $("themesNom").textContent = !themes.length ? `Tous (${THEMES.size})` : themes.length <= 2 ? themes.map(themeName).join(", ") : `${themes.length} choisis`;
  $("compareHint").textContent = state.colorMode === "compare" ? `${cands.length} candidats comparés. Sélectionnez à nouveau un nom pour le retirer.`
    : consigne(cands.length, "tous les candidats en lice", " Choisissez-en deux ou trois pour comparer.");
  $("themesHint").textContent = consigne(themes.length, "tous les thèmes");
  $("allOn").hidden = !cands.length; $("themesOn").hidden = !themes.length;
}
// Survol d'un candidat ou d'un thème dans le panneau : après un court arrêt, la vue se recadre sur toutes ses étoiles si
// certaines sont hors de la vue (zoom, déplacement) ; en quittant la liste, elle revient au cadrage d'avant.
let APERCU_T = 0, APERCU = null;  // APERCU : caméra d'avant le premier recadrage
function apercuChoix(b, sel) {
  const entre = () => { clearTimeout(APERCU_T); APERCU_T = setTimeout(() => cadrerApercu(sel), 300); };
  b.addEventListener("pointerenter", e => { if (e.pointerType !== "touch") entre(); });
  b.addEventListener("focus", () => { if (LAST_TYPE === "key") entre(); });
  b.addEventListener("pointerleave", () => clearTimeout(APERCU_T));
  b.addEventListener("blur", () => clearTimeout(APERCU_T));
}
function cadrerApercu(sel) {
  const S = SCENE; if (!S || !CAM || state.list || VISITE || PTS.size) return;
  const siennes = [...S.stars, ...S.rails].filter(x => (sel.c ? x.s.c === sel.c : x.s.t === sel.t) && x.ox != null);
  if (!siennes.length) return;  // candidat ou thème masqué
  const G = S.G, m = 12;
  const dans = x => (x.R && !x.onX || (x.ox >= G.M.l + m && x.ox <= G.M.l + G.PW - m)) && (x.R && x.onX || (x.oy >= G.M.t + m && x.oy <= G.M.t + G.PH - m));
  let cible = null;
  if (!siennes.every(dans)) cible = sel.c ? candCam(sel.c) : clampCam(overviewCam(S.placed.filter(x => x.t === sel.t), S.singles.filter(x => x.t === sel.t)));
  else if (!APERCU) return;  // tout est déjà visible
  if (!cible) return;
  if (!APERCU) APERCU = { cam: { ...CAM }, user: USER_CAM };
  USER_CAM = true;
  const pe = S.pe == null ? 1 : S.pe;
  animate(CAM, cible, pe, pe, null, 500);
}
function finApercu() {
  clearTimeout(APERCU_T);
  const A = APERCU; APERCU = null;
  if (!A || !SCENE || !CAM || state.list) return;
  USER_CAM = A.user;
  const pe = SCENE.pe == null ? 1 : SCENE.pe;
  // vue réglée à la main : on y revient ; sinon, au cadrage du moment (un candidat a pu être masqué entre-temps)
  const cible = A.user ? clampCam(A.cam) : SCENE.zoomStar ? zoomCam(SCENE.zoomStar) : candFocus() ? candCam(candFocus()) : OVERVIEW;
  animate(CAM, cible, pe, pe, null, 500);
}
// Mise en avant d'un candidat (liens vers son centre) ou d'un thème (noms des candidats sur ses étoiles).
const HL = { c: null, t: null, prop: null, star: false, sur: "" };  // star : mise en avant venue d'une étoile ou d'un centre du graphique (et non d'une liste)
const itemHL = () => HL.prop ? "p:" + HL.prop : HL.c && HL.t ? `e:${HL.c}|${HL.t}` : HL.c ? "c:" + HL.c : HL.t ? "t:" + HL.t : "";
// Survol d'une étoile (ou du centre) d'un candidat : même effet que le survol de son nom dans la liste « Candidats ».
// `sur` : la pastille sous la souris ; son nom est toujours placé, même dans un endroit chargé (placerEtiquettes).
function hoverCand(c, sur = "") {
  if (surseoir()) return;
  clearTimeout(REPLI);
  if (HL.star && HL.c === c && HL.t == null) { if (HL.sur !== sur) { HL.sur = sur; placerEtiquettes(); } return; }
  Object.assign(HL, { c, t: null, star: true, sur });
  applyHighlight();
}
function hoverTheme(s, g) {
  if (state.zoom || themeCommun()) hoverStar(s, null, g);
  else {
    hoverCand(s.c, s.key);
    voirDansLaVue({ star: s.key, g });
  }
}
// Relier seulement la proposition visée à son thème, puis au centre du candidat.
function hoverStar(s, prop = null, g = null) {
  if (surseoir()) return;
  voirDansLaVue({ star: s.c + "|" + s.t, prop, g });
  clearTimeout(REPLI);
  if (HL.star && HL.c === s.c && HL.t === s.t && HL.prop === prop) return;
  Object.assign(HL, { c: s.c, t: s.t, prop, star: true, sur: s.c + "|" + s.t });
  applyHighlight();
}
// ---------- le survol selon l'élan de la souris ----------
// Une souris qui file (elle accélère ou garde son allure) va ailleurs : ce qu'elle traverse ne se déplie pas. Une souris qui
// ralentit, ou qui s'attarde, vise ce qu'elle survole.
const TRACE = [];  // [instant, x, y] des derniers mouvements
const TRANCHE = 60, REPOS = 50, LENTE = .15, VIVE = 1.4, FREIN = .7;  // ms ; px/ms
document.addEventListener("pointermove", e => {
  if (!e.isTrusted || e.pointerType !== "mouse") return;
  const t = performance.now();
  TRACE.push([t, e.clientX, e.clientY]);
  while (TRACE.length > 2 && TRACE[1][0] < t - 3 * TRANCHE) TRACE.shift();
}, true);
// Place du pointeur à un instant : entre deux mouvements rapprochés, on interpole ; après un repos, il était immobile.
function placeA(t) {
  let i = TRACE.length - 1;
  while (i > 0 && TRACE[i][0] > t) i--;
  const a = TRACE[i], b = TRACE[i + 1];
  if (!b || t <= a[0] || b[0] - a[0] > REPOS) return a;
  const f = (t - a[0]) / (b[0] - a[0]);
  return [t, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
}
function vise() {
  const fin = TRACE.length > 1 ? TRACE[TRACE.length - 1][0] : -Infinity;
  if (performance.now() - fin > REPOS) return true;  // arrêtée
  const allure = quand => { const a = placeA(quand - TRANCHE), b = placeA(quand); return Math.hypot(b[1] - a[1], b[2] - a[2]) / TRANCHE; };
  const recente = allure(fin), avant = allure(fin - TRANCHE);
  return recente < LENTE || (recente < VIVE && recente < FREIN * avant);
}
// `on` ouvre ou remplace une constellation : seulement quand la souris vise la marque (au moins `patience` ms après y être
// entrée). Tant qu'elle file, rien ne change, et quitter une marque qu'on n'a fait que traverser ne replie rien.
// Remplacer la constellation d'un autre candidat demande en plus un court arrêt : on la traverse souvent pour aller vers
// une étoile de celle qui est ouverte.
const PATIENCE = 150;
const patienceSurvol = (c, autreTheme) => autreTheme || (HL.star && HL.c && HL.c !== c) ? PATIENCE : 0;
function survolSelonElan(hit, on, off, patience = () => 0) {
  let attente = 0, ouvert = false, xy = null;
  const viser = () => {
    attente = 0;
    if (!hit.isConnected) return;
    if (vise()) { ouvert = true; on(...xy); } else attente = setTimeout(viser, 50);
  };
  hit.addEventListener("pointermove", e => {
    if (PTS.size) return;
    xy = [e.clientX, e.clientY];
    if (ouvert || e.pointerType !== "mouse") { ouvert = true; on(...xy); return; }  // ouvert : la bulle suit le pointeur
    if (!attente) attente = setTimeout(viser, patience());
  });
  hit.addEventListener("pointerleave", e => {
    clearTimeout(attente); attente = 0;
    if (ouvert) { ouvert = false; off(e); }
  });
}
// Départ simple : les étoiles dépliées d'un candidat restent un instant après le survol, le temps d'aller jusqu'à elles, et
// tant que la souris file ou passe sur l'une d'elles (au plus REPLI_MAX ms en route).
const REPLI_DELAI = 450, REPLI_MAX = 1600;
let REPLI = 0;
function unhoverCand(e) {
  if (surseoir()) return;  // vue d'ensemble : la carte bouge sous la souris, ce qu'on survolait reste montré
  // Le déplacement de la marque sous un pointeur immobile déclenche aussi pointerleave.
  // Garder le trajet lisible jusqu’au prochain geste intentionnel.
  if (e && (SCENE?.cadrage || SCENE?.railOpen) && CIBLE_VUE && $("chart").contains(e.relatedTarget)) {
    const cible = CIBLE_VUE;
    document.addEventListener("pointermove", () => {
      if (cible && CIBLE_VUE === cible) unhoverCand();
    }, { once: true, capture: true });
    return;
  }
  voirDansLaVue(null);
  if (!HL.star) return;
  clearTimeout(REPLI);
  const fin = () => { if (!HL.star) return; HL.c = null; HL.t = null; HL.star = false; applyHighlight(); };
  if (!SCENE || !SCENE.simple || state.zoom) { fin(); return; }
  const limite = performance.now() + REPLI_MAX;
  const attendre = () => {
    const sur = HL.c && $("chart").querySelector(`[data-c="${HL.c}"] :hover`);
    if (!sur && (vise() || performance.now() > limite)) fin(); else REPLI = setTimeout(attendre, 100);
  };
  REPLI = setTimeout(attendre, REPLI_DELAI);
}
// Nom affiché au survol sur une étoile (graphique et marges) : les thèmes du candidat survolé, les candidats du thème
// survolé ; null pour une étoile non concernée (aucun nom).
function hlLabel(s) {
  const { c, t } = HL;
  if ((c == null && t == null) || (c != null && s.c !== c) || (t != null && s.t !== t)) return null;
  // la pastille reliée à ce qu'on survole dit son thème, même quand un thème ouvert chez tous ne laisse que les noms des candidats
  if (c && t && (state.zoom || themeCommun())) return candShort(s.c) + " · " + themeName(s.t);
  return c != null ? themeName(s.t) : candShort(s.c);
}
function applyHighlight() {
  ecrireReplis();
  if (!HL.star || !HL.t) HL.prop = null;
  const { c, t } = HL, active = c != null || t != null;
  $("chart").querySelectorAll("[data-c]").forEach(e => {
    const centre = e.classList.contains("centre") || e.classList.contains("centre-etiq");
    const prop = e._pid || e.dataset.prop;
    const match = active && (!c || e.dataset.c === c) && (!t || e.dataset.t === t || (c && centre))
      && (!prop || !c || !t || prop === HL.prop);
    if (e.classList.contains("link")) { e.classList.toggle("hl", match && !!c); return; }  // traits vers le centre : survol d'un candidat seulement
    if (e.dataset.prop) e.classList.toggle("trajet", match && !!HL.prop);
    const point = e.classList.contains("pt") || e.classList.contains("plink");
    e.classList.toggle("dim", active && !match && !(point && (state.selected?.prop || (c && t && e.classList.contains("pt")))));
    e.classList.toggle("hl", match);
  });
  if (!SCENE) return;
  for (const { g, s } of SCENE.stars) {
    const tl = g._tl, txt = hlLabel(s);
    const t = txt ?? tl._def;
    if (tl.textContent !== t) tl.textContent = t;
    tl.classList.toggle("hlshow", txt != null);
  }
  placerEtiquettes();
  relierVoisin();
  mettreEnValeur(itemHL(), "carte");
}

function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.append(e);
  return e;
}
const lerp = (a, b, e) => a + (b - a) * e;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

function actualiserNombre(props) {
  // Toujours affiché, à droite du fil d'Ariane : combien de propositions la vue montre (ou ce que la recherche a trouvé).
  const compteur = $("searchCount");
  if (state.sens && SENS_ATTENTE) { compteur.textContent = "Recherche…"; return; }
  if (sensActif()) return compteurSens(compteur, props.length);
  const n = (SENS_MESSAGE ? SENS_MESSAGE + " " : "") + `${props.length.toLocaleString("fr-FR")} proposition${props.length > 1 ? "s" : ""}`;
  compteur.textContent = !searchWords().length ? n : n + ` trouvée${props.length > 1 ? "s" : ""}`
    + (props.length > SEARCH_MAX_POINTS && !state.list && forme() !== "sujet" ? " · Précisez la recherche pour afficher les points." : "");
}
