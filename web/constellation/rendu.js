"use strict";
// ---------- Agrégation ----------
function visibleProps() {
  const words = searchWords();
  return D.proposals.filter(p => !state.hiddenCands.has(p.c) && !state.hiddenThemes.has(p.t) && (state.scope === "all" || p.sel === "n8")
    && (!words.length || matchesSearch(p, words)));
}
// Recherche par mots, commune aux deux vues : tous les mots doivent figurer dans le titre ou la citation (sans tenir compte des accents ni de la casse).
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
  if (t === undefined) { t = foldText(maskText(p.title) + " " + maskText(p.quote)); SEARCH_TEXT.set(p.id, t); }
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
  document.documentElement.dataset.dark = currentDark() ? "1" : "0";
  syncSens();
  renderLegend();
  const props = visibleProps();
  const stars = buildStars(props);
  LAST_STARS = stars;
  const n = `${props.length.toLocaleString("fr-FR")} proposition${props.length > 1 ? "s" : ""}`;
  $("searchCount").textContent = state.sens && SENS_ATTENTE ? "Recherche…" : !searchWords().length ? SENS_MESSAGE
    : (SENS_MESSAGE ? SENS_MESSAGE + " " : "") + n + (state.sens ? ` proche${props.length > 1 ? "s" : ""} du sujet` + (SENS.faible ? " · correspondance faible : le sujet est peut-être absent des programmes" : "") : ` trouvée${props.length > 1 ? "s" : ""}`)
    + (props.length > SEARCH_MAX_POINTS && !state.list ? ` · plus de ${SEARCH_MAX_POINTS} : précisez la recherche pour les voir une à une` : "");
  if (state.zoom && !stars.find(s => s.key === state.zoom && (s.sx || s.sy))) state.zoom = null;  // une étoile en marge s'ouvre aussi
  $("chartView").classList.toggle("hidden", state.list);
  $("listView").classList.toggle("hidden", !state.list);
  if (state.list) renderList(stars, props); else renderChart(stars);
  renderDetail(stars);
  renderUnrated(stars);
  espaceDefilement();
  planUrl();
}

function renderLegend() {
  const leg = $("legend"), ae = document.activeElement;
  const focC = ae && ae.closest && ae.closest("#legend") ? ae.dataset.cand : null, focT = ae && ae.closest && ae.closest("#themeLegend") ? ae.dataset.theme : null;
  leg.replaceChildren();
  const ordre = [...CANDS.keys()].sort((a, b) => (estRetire(a) - estRetire(b)) || candName(a).localeCompare(candName(b), "fr"));
  let sous = false;
  for (const id of ordre) {
    if (estRetire(id) && !sous) {
      sous = true;
      const l = document.createElement("div"); l.className = "legend-sous"; l.textContent = "Candidatures retirées (masquées au départ)";
      leg.append(l);
    }
    const b = document.createElement("button"); b.className = "chip" + (estRetire(id) ? " retire" : ""); b.type = "button"; b.dataset.cand = id;
    const on = !state.hiddenCands.has(id);
    b.setAttribute("aria-pressed", String(on));
    const sw = document.createElement("span"); sw.className = "sw"; sw.style.background = candColor(id);
    const t = document.createElement("span"); t.textContent = candName(id);
    b.append(sw, t);
    b.title = (estRetire(id) ? retraitTexte(id) + " " : "")
      + (state.colorMode === "compare" ? "Clic : ajouter à la comparaison ou l’en retirer (3 au plus)" : "Clic : afficher / masquer · survol : faire ressortir")
      + " · Ctrl + clic : afficher uniquement ce candidat";
    b.addEventListener("click", e => {
      if (e.ctrlKey || e.metaKey) {  // raccourci « aucun, puis ce candidat » ; Cmd + clic sur Mac
        for (const autre of CANDS.keys()) state.hiddenCands.add(autre);
        state.hiddenCands.delete(id);
      } else if (state.colorMode === "compare") {  // retiré de la comparaison : masqué, ou en gris avec les autres
        const gris = autresEnGris(), i = state.compare.indexOf(id);
        if (i >= 0) { state.compare.splice(i, 1); if (!gris) state.hiddenCands.add(id); }
        else { if (state.compare.length >= 3) { const sorti = state.compare.shift(); if (!gris) state.hiddenCands.add(sorti); } state.compare.push(id); state.hiddenCands.delete(id); }
        if (!state.compare.length) finComparaison();
      } else if (state.hiddenCands.has(id)) state.hiddenCands.delete(id); else state.hiddenCands.add(id);
      render();
    });
    hoverable(b, { c: id }); apercuChoix(b, { c: id });
    leg.append(b);
  }
  const enLice = [...CANDS.keys()].filter(id => !estRetire(id)), vis = [...CANDS.keys()].filter(id => !state.hiddenCands.has(id));
  $("candsNom").textContent = state.colorMode === "compare" && state.compare.length ? `Comparaison (${state.compare.length})`
    : vis.length === 1 ? candShort(vis[0]) : vis.length === enLice.length && vis.every(id => !estRetire(id)) ? `Tous (${vis.length})`
    : `${vis.length} sur ${enLice.length}`;
  const thVis = [...THEMES.keys()].filter(id => !state.hiddenThemes.has(id));
  $("themesNom").textContent = thVis.length === THEMES.size ? `Tous (${thVis.length})` : thVis.length <= 2 && thVis.length ? thVis.map(themeName).join(", ") : `${thVis.length} sur ${THEMES.size}`;
  $("compareHint").textContent = state.colorMode === "compare"
    ? "Comparaison en cours : un clic ajoute un candidat ou le retire (trois au plus)."
    : "Un clic affiche ou masque un candidat ; au survol, il ressort sur la carte.";
  if (focC) { const f = leg.querySelector(`[data-cand="${focC}"]`); if (f) f.focus({ preventScroll: true }); }
  const tl = $("themeLegend"); tl.replaceChildren();
  for (const [id, t] of THEMES) {
    const b = document.createElement("button"); b.className = "chip"; b.type = "button"; b.dataset.theme = id;
    b.setAttribute("aria-pressed", String(!state.hiddenThemes.has(id)));
    b.innerHTML = document.getElementById("pi-" + id) ? `<svg class="chip-picto" viewBox="0 0 24 24" aria-hidden="true"><use href="#pi-${id}"/></svg>` : "";
    b.append(t.short || t.label);
    b.title = "Clic : afficher / masquer · survol : faire ressortir ce thème chez tous les candidats";
    b.addEventListener("click", () => { if (state.hiddenThemes.has(id)) state.hiddenThemes.delete(id); else state.hiddenThemes.add(id); render(); });
    hoverable(b, { t: id }); apercuChoix(b, { t: id });
    tl.append(b);
  }
  if (focT) { const f = tl.querySelector(`[data-theme="${focT}"]`); if (f) f.focus({ preventScroll: true }); }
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
const HL = { c: null, t: null, star: false };  // star : mise en avant venue d'une étoile ou d'un centre du graphique (et non d'une liste)
function hoverable(node, sel) {
  const on = () => { HL.c = sel.c || null; HL.t = sel.t || null; HL.star = false; applyHighlight(); };
  const off = () => { HL.c = null; HL.t = null; HL.star = false; applyHighlight(); };
  node.addEventListener("mouseenter", on); node.addEventListener("mouseleave", off);
  node.addEventListener("focus", on); node.addEventListener("blur", off);
}
// Survol d'une étoile (ou du centre) d'un candidat : même effet que le survol de son nom dans la liste « Candidats ».
function hoverCand(c) { clearTimeout(REPLI); if (HL.star && HL.c === c && HL.t == null) return; HL.c = c; HL.t = null; HL.star = true; applyHighlight(); }
// Survol d'une proposition : seule son étoile ressort, sans les autres thèmes du candidat ni ses traits vers le centre.
function hoverStar(s) { clearTimeout(REPLI); if (HL.star && HL.c === s.c && HL.t === s.t) return; HL.c = s.c; HL.t = s.t; HL.star = true; applyHighlight(); }
// Départ simple : les étoiles dépliées d'un candidat restent un instant après le survol, le temps d'aller jusqu'à elles.
let REPLI = 0;
function unhoverCand() {
  if (!HL.star) return;
  clearTimeout(REPLI);
  const fin = () => { if (!HL.star) return; HL.c = null; HL.t = null; HL.star = false; applyHighlight(); };
  if (SCENE && SCENE.simple && !state.zoom) REPLI = setTimeout(fin, 450); else fin();
}
// Nom affiché au survol sur une étoile (graphique et marges) : les thèmes du candidat survolé, les candidats du thème
// survolé ; null pour une étoile non concernée (aucun nom).
function hlLabel(s) {
  const { c, t } = HL;
  if ((c == null && t == null) || (c != null && s.c !== c) || (t != null && s.t !== t)) return null;
  return c != null ? themeName(s.t) : candShort(s.c);
}
function applyHighlight() {
  ecrireReplis();
  const { c, t } = HL, active = c != null || t != null;
  $("chart").querySelectorAll("[data-c]").forEach(e => {
    const match = active && (c == null || e.dataset.c === c) && (t == null || e.dataset.t === t);
    if (e.classList.contains("link")) { e.classList.toggle("hl", match); return; }  // traits vers le centre : survol d'un candidat seulement
    e.classList.toggle("dim", active && !match);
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
