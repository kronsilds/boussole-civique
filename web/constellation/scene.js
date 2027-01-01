"use strict";
// ---------- Constellation : une scène fixe en coordonnées d'échelle, vue par une caméra ----------
// La caméra (domaine visible) change au zoom et au déplacement ; le fond coloré, les repères et les étoiles
// restent attachés à leurs valeurs : on ne perd pas l'orientation.
let SCENE = null, CAM = null, OVERVIEW = null, USER_CAM = false, PENDING = null, ANIM = 0;
const FOCUS = new Set();

// Hauteur du graphique. Deux colonnes : la carte va jusqu'en bas de l'écran, où qu'elle soit. En haut de page, sous le
// bandeau et les réglages, elle est entière à l'écran dès l'arrivée ; au défilement, son haut monte jusqu'à la barre
// collée et le graphique grandit d'autant (bas de la carte « collé » au bas de l'écran, ajusterHauteur).
function hauteurGraphique(W) {
  if (UNE_COLONNE.matches) {
    // En plein écran, CSS réserve la place réelle des commandes et des zones sûres.
    // La hauteur du SVG y est indépendante de son viewBox, même après rotation.
    if ($("chartView").classList.contains("agrandie")) return Math.max(155, $("chart").clientHeight);
    if (VISITE && innerWidth <= 640) return Math.round(clamp(innerHeight * .49, 225, 490));
    return Math.round(clamp(innerHeight * .54, TOUCH ? Math.min(380, innerHeight * .58) : 380, Math.max(510, W * .9)));
  }
  let fenetre = Infinity;
  if (innerWidth > 1000) {
    const svg = $("chart"), carte = $("chartView"), hs = svg.getBoundingClientRect().height;
    const cadre = carte.offsetHeight && hs ? carte.offsetHeight - hs : 60;  // fil d'Ariane et bords de la carte
    const colle = (document.querySelector(".filters")?.offsetHeight || 0) + 8;  // haut de la carte une fois collée
    const haut = Math.max(carte.getBoundingClientRect().top, colle);
    fenetre = innerHeight - haut - cadre - 14;
  }
  return Math.round(Math.max(fenetre, 320));
}
function geom(compact) {
  const svg = $("chart");
  const W = Math.max(svg.clientWidth || 800, 240);
  const H = hauteurGraphique(W);
  const R = 26 + TITRE_MARGE;  // bandes de marge : étoiles et propositions notées sur un seul axe, et le titre de la marge
  const M = compact ? { l: 35, r: 5, t: 5, b: 58 } : { l: 30 + R, r: 10, t: 10, b: 54 + R };
  return { W, H, M, R, Ex: R, Ey: R, PW: W - M.l - M.r, PH: H - M.t - M.b };  // Ex, Ey : largeur actuelle des marges (bas, gauche)
}
function mapper(cam, G) {
  const kx = G.PW / (cam.x1 - cam.x0), ky = G.PH / (cam.y1 - cam.y0);
  return { kx, ky, sx: v => G.M.l + (v - cam.x0) * kx, sy: v => G.M.t + G.PH - (v - cam.y0) * ky };
}

function renderChart(stars) {
  if (POINT_APERCU) hideTip();
  voirDansLaVue(null); cancelAnimationFrame(ANIM); ANIM = 0; cancelAnimationFrame(RAIL_ANIM); clearTimeout(RAIL_CLOSE); WZ = null;
  clearTimeout(REPLI);
  if (HL.star) { HL.c = null; HL.t = null; HL.star = false; }  // les éléments survolés viennent d'être remplacés : pas de mise en avant orpheline
  // La liste des étoiles suffit aux deux autres affichages : pas de mise en page d'un SVG invisible à chaque frappe.
  if (forme() !== "carte") { SCENE = null; PENDING = null; return; }
  const zoomStar = state.zoom && stars.find(s => s.key === state.zoom);
  renderCrumbs(zoomStar);  // avant geom : la hauteur du fil d'Ariane entre dans celle du graphique (carte collante)
  // Au doigt, sans survol ni thèmes dépliés, les marges seraient vides. Cadrer sur les étoiles visibles.
  const commun = themeCommun(), presents = commun && new Set(stars.map(s => s.c));
  const ctrs = state.centres ? centres(LAST_STARS).filter(c => !presents || presents.has(c.c)) : [];
  const compact = ctrs.length > 0 && TOUCH && UNE_COLONNE.matches && !VISITE && !state.selected && !zoomStar && state.centres
    && !state.etoilesThemes && !filtreActif() && visibleCandCount() > 3 && !choisisCands().length;
  const svg = $("chart"), G = geom(compact);
  svg.setAttribute("viewBox", `0 0 ${G.W} ${G.H}`); svg.replaceChildren();
  const defs = el("defs", {}, svg);
  const plotClip = el("rect", { x: G.M.l, y: G.M.t, width: G.PW, height: G.PH, rx: 10 }, el("clipPath", { id: "plotclip" }, defs));
  zoneGradient(defs, "zx", [0, 0, 1, 0], poleColors(state.x));
  zoneGradient(defs, "zy", [0, 1, 0, 0], poleColors(state.y));
  const radials = new Map();
  const radialFor = color => {
    if (!radials.has(color)) {
      const id = "rg" + radials.size, g = el("radialGradient", { id }, defs);
      el("stop", { offset: 0, style: `stop-color:${color};stop-opacity:.42` }, g);
      el("stop", { offset: .55, style: `stop-color:${color};stop-opacity:.16` }, g);
      el("stop", { offset: 1, style: `stop-color:${color};stop-opacity:0` }, g);
      radials.set(color, id);
    }
    return `url(#${radials.get(color)})`;
  };
  const plot = el("g", { "clip-path": "url(#plotclip)" }, svg);
  const plotBg = el("rect", { x: G.M.l, y: G.M.t, width: G.PW, height: G.PH, class: "plotbg" }, plot);
  const S = SCENE = { G, G0: G, compact, stars: [], centres: [], links: [], props: [], zoomStar: null, focusEls: new Map() };
  // Départ simple : seules les étoiles à branches (les candidats) ; les étoiles des thèmes d'un candidat se déplient
  // au survol de son étoile, et restent affichées quand sa fiche est ouverte (markSelectedCand). Une recherche, un thème
  // ouvert, une comparaison ou trois candidats au plus les montrent d'office.
  S.simple = !commun && !state.etoilesThemes && !filtreActif();
  svg.classList.toggle("simple", S.simple);
  const montre = s => visibleCandCount() <= 3 || (state.colorMode === "compare" && state.compare.includes(s.c))
    || (zoomStar && (zoomStar === s || (state.themeCompare && s.t === zoomStar.t)));
  S.zx = el("rect", { fill: "url(#zx)" }, plot);
  S.zy = el("rect", { fill: "url(#zy)" }, plot);
  S.quadG = el("g", {}, plot);
  S.midX = el("line", { class: "midline" }, plot); S.midY = el("line", { class: "midline" }, plot);
  const linksG = el("g", {}, plot), anchorsG = el("g", {}, plot);
  S.focusG = el("g", {}, plot);
  const starsG = el("g", {}, plot), plinksG = el("g", {}, plot), propsG = el("g", {}, plot), centresG = el("g", {}, plot);
  S.axesG = el("g", {}, svg);
  S.pillsG = el("g", {}, svg);  // titres des axes cliquables : créés une fois par rendu, déplacés par drawAxes (le focus clavier reste)
  S.pills = { x: pastilleAxe("x", S.pillsG), y: pastilleAxe("y", S.pillsG) };
  const frame = el("rect", { x: G.M.l + .5, y: G.M.t + .5, width: G.PW - 1, height: G.PH - 1, rx: 10, fill: "none", stroke: "var(--line)" }, svg);
  // Bandes de marge : sous le graphique pour l'axe horizontal seul, à gauche pour l'axe vertical seul.
  const RX = { x: G.M.l, y: G.M.t + G.PH + 3, width: G.PW, height: G.R - 6 }, RY = { x: G.M.l - G.R + 3, y: G.M.t, width: G.R - 6, height: G.PH };
  S.railClip = { x: el("rect", RX, el("clipPath", { id: "railxclip" }, defs)), y: el("rect", RY, el("clipPath", { id: "railyclip" }, defs)) };
  S.railGrid = {}; S.railBg = {}; S.railHelp = {}; S.railTitres = {}; S.railOpen = null;
  S.railX = el("g", { "clip-path": "url(#railxclip)" }, svg);
  S.railY = el("g", { "clip-path": "url(#railyclip)" }, svg);
  // Traits partant d'une marge (étoile vers le centre du candidat, étoile ouverte vers ses propositions) : découpés sur le graphique et ses marges.
  const linkClip = el("rect", { x: G.M.l - G.R, y: G.M.t, width: G.PW + G.R, height: G.PH + G.R }, el("clipPath", { id: "linkclip" }, defs));
  S.geomEls = { plotClip, plotBg, frame, linkClip };  // suivent le retrait du graphique quand une marge s'ouvre (setGeom)
  S.railLinkG = el("g", { "clip-path": "url(#linkclip)" }, svg);
  // Noms des candidats et des étoiles des thèmes : au-dessus de tous les traits (y compris ceux qui partent des marges),
  // découpés sur le graphique.
  S.etiqG = el("g", { "clip-path": "url(#plotclip)", class: "etiquettes" }, svg);
  S.railLabelG = el("g", {}, svg);  // noms des étoiles en marge, hors découpe : ils débordent sur le graphique quand la marge est fermée
  for (const [r, g, k, other, axis] of [[RX, S.railX, state.x, state.y, "x"], [RY, S.railY, state.y, state.x, "y"]]) {
    const bg = el("rect", { ...r, rx: 5, class: "rail" }, g);
    S.railBg[axis] = bg;
    S.railGrid[axis] = el("g", { "pointer-events": "none", "aria-hidden": "true" }, g);
    S.braceG = S.braceG || {}; S.braceG[axis] = el("g", { "pointer-events": "none" }, g);  // zones de la marge (layoutFocus), sous les marques
    S.railHelp[axis] = { title: axis === "x" ? `Marge du bas : sans rapport avec « ${uiOf(other).title} »` : `Marge de gauche : sans rapport avec « ${uiOf(other).title} »`, rows: [], fixedRail: axis,
      foot: `Ces thèmes n’ont aucune proposition qui touche à « ${uiOf(other).title} » : on ne peut pas les placer ${axis === "x" ? "en hauteur" : "de gauche à droite"}. Ils sont rangés ici, ${axis === "x" ? "de gauche à droite" : "de bas en haut"}, selon leur seule position sur « ${uiOf(k).title} ». Ils comptent quand même dans la position d’ensemble du candidat. Les traits en tirets les relient à leur candidat.` };
    const titre = S.railTitres[axis] = el("text", { class: "rail-titre", "text-anchor": "end" }, g);
    titre.textContent = `ⓘ sans rapport avec « ${uiOf(other).title} »`;
    S.railHelp[axis].ancre = titre;
    // Survol : la marge s'élargit et ses marques s'étalent, pour viser plus facilement une proposition.
    // Souris : la marge s'ouvre au survol. Doigt : elle s'ouvre et se ferme par un tap sur son fond (elle se ferme aussi en touchant ailleurs).
    g.addEventListener("pointerenter", e => { if (e.pointerType === "touch" || (TOUCH && LAST_TYPE === "touch")) return; clearTimeout(RAIL_CLOSE); openRail(axis); });
    g.addEventListener("pointerleave", e => { if (e.pointerType === "touch") return; RAIL_CLOSE = setTimeout(() => openRail(null), 250); });
    let type = "mouse"; for (const n of [bg, titre]) n.addEventListener("pointerdown", e => { type = e.pointerType; });
    bg.addEventListener("click", () => { if (!DRAGGED && type !== "mouse") openRail(SCENE.railOpen === axis ? null : axis); });
    titre.addEventListener("pointermove", e => { if (e.pointerType !== "touch") showRailHelp(axis); });
    titre.addEventListener("pointerleave", leaveTip);
    titre.addEventListener("click", () => { if (!DRAGGED && type !== "mouse") { openRail(axis); showRailHelp(axis); } });
  }
  S.railAnchorG = { x: el("g", {}, S.railX), y: el("g", {}, S.railY) };
  S.rails = []; S.railProps = [];

  S.zoomStar = zoomStar || null;
  const placed = stars.filter(s => s.sx && s.sy).sort((a, b) => b.n - a.n);
  const hMax = state.halo === "n" ? Math.max(...stars.map(s => s.n), 1) : null;
  // Garder la position d’ensemble de chaque candidat, même si un seul thème est déplié.
  const ctrMap = new Map(ctrs.map(c => [c.c, c]));
  if (compact) {
    for (const g of [S.railX, S.railY]) g.setAttribute("display", "none");
  }
  for (const s of compact ? [] : placed) {
    const color = candColor(s.c);
    if (ctrMap.has(s.c)) S.links.push({ el: el("line", { class: "link", "data-c": s.c, "data-t": s.t, stroke: color }, linksG), s, ctr: ctrMap.get(s.c) });
    const g = buildStar(starsG, s, color, hMax, radialFor, zoomStar);
    g.classList.add("th"); if (montre(s)) g.classList.add("montre");
    const anchor = el("line", { class: "star-anchor", "data-c": s.c, "data-t": s.t, stroke: color, visibility: "hidden" }, anchorsG);
    S.stars.push({ g, s, anchor });
  }
  // Étoiles notées sur un seul axe : en marge, à leur position sur cet axe (aucune valeur inventée pour l'autre).
  const singles = stars.filter(railOf).sort((a, b) => b.n - a.n);
  if (!compact) singles.forEach((s, i) => {
    const R = railOf(s), color = candColor(s.c);
    const g = el("g", { class: "star rail-star", tabindex: 0, role: "button", "data-c": s.c, "data-t": s.t,
      style: `--fiab:${(Math.min(1, .3 + .7 * Math.min(s.n, 10) / 10)).toFixed(2)}`,
      "aria-label": `${candName(s.c)}, ${themeName(s.t)} : noté seulement sur ${uiOf(R.k).title}, ${qual(R.k, R.st.c)}` }, R.onX ? S.railX : S.railY);
    if (zoomStar && zoomStar !== s && !(state.themeCompare && s.t === zoomStar.t)) g.classList.add("dimz");
    g.classList.add("th"); if (montre(s)) g.classList.add("montre");
    el("circle", { r: state.pictos ? 9 : 5, fill: "var(--surface-1)", stroke: color, "stroke-width": 2, class: "core" }, g);
    if (state.pictos) pictoSvg(g, s.t, color);
    const hit = el("circle", { r: TOUCH ? 13 : state.pictos ? 10 : 7, class: "hit" }, g);
    const lg = el("g", {}, S.railLabelG);
    const labelLead = el("line", { class: "rail-label-lead", stroke: color, visibility: "hidden" }, lg);
    const tl = el("text", { class: "tl" }, lg);
    const tip = { title: `${candName(s.c)} · ${themeFull(s.t)}`, c: s.c, outsideRail: R.onX ? "x" : "y", ancre: hit, eviter: lg,
      rows: [{ k: R.k, v: R.st.c, range: [R.st.lo, R.st.hi], note: lecture(R.k, R.st) }, { k: R.other, v: null }],
      foot: `${s.n > 1 ? `Aucune de ses ${s.n} propositions ne touche` : "Sa seule proposition ne touche pas"} à « ${uiOf(R.other).title} » : la pastille est rangée dans la marge, à sa place sur « ${uiOf(R.k).title} ». Cliquer pour voir ${s.n > 1 ? "les propositions" : "la proposition"}.` };
    // option « graphique et marges à part » : les zones de l'étoile apparaissent dans sa marge pendant le survol (layoutFocus)
    const railOn = (x, y) => { showTip(x, y, tip); hoverTheme(s, g); if (!FOCUS.has(s.key)) { FOCUS.add(s.key); s._hoverFocus = true; layoutFocus(); } };
    survolSelonElan(hit, railOn, e => {
      leaveTip(e); if (e.pointerType !== "touch") unhoverCand(e);
      if (s._hoverFocus) { s._hoverFocus = false; FOCUS.delete(s.key); layoutFocus(); }
    }, () => patienceSurvol(s.c, zoomStar && s.t !== zoomStar.t));
    const open = () => zoomIn(s);  // comme une étoile du graphique : ouverture sur ses propositions, reliées à elle
    g.addEventListener("click", e => { if (DRAGGED) return; e.stopPropagation(); hideTip(); open(); });
    g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
    const anchor = el("line", { class: "star-anchor", "data-c": s.c, "data-t": s.t, stroke: color, visibility: "hidden" }, R.onX ? S.railAnchorG.x : S.railAnchorG.y);
    const entry = { g, s, R, i, j: ((i % 3) - 1) * 4, anchor, lg, tl, labelLead, labelW: 0, onX: R.onX, v: R.st.c };
    S.rails.push(entry);
    if (ctrMap.has(s.c)) S.links.push({ el: el("line", { class: "link via-marge", "data-c": s.c, "data-t": s.t, stroke: color }, S.railLinkG), s, ctr: ctrMap.get(s.c), rail: entry });
  });
  for (const ctr of ctrs) {
    const g = el("g", { class: "centre", "data-c": ctr.c }, centresG);
    const lg = el("g", { class: "centre-etiq", "data-c": ctr.c }, S.etiqG);  // son nom, au-dessus des traits
    if (zoomStar || commun) { g.classList.add("dimz"); lg.classList.add("dimz"); }
    const color = candColor(ctr.c);
    const lead = el("line", { class: "lead", stroke: "var(--text-muted)", "stroke-width": 1 }, lg);
    // Étoile à cinq branches : distincte des étoiles rondes des thèmes. Position fragile : pâle, contour en pointillés.
    const RB = S.simple ? 12.5 : 11;  // départ simple : les candidats sont seuls à l'écran, leur étoile est un peu plus grande
    el("path", { d: etoileBranches(RB + .5, RB * .45), fill: "none", stroke: "var(--plot-bg)", "stroke-width": 4, "stroke-linejoin": "round" }, g);
    el("path", { d: etoileBranches(RB, RB * .424), class: "ctr-etoile", fill: color, stroke: color, "stroke-width": 1.6, "stroke-linejoin": "round",
      ...(ctr.fragile ? { "fill-opacity": .35, "stroke-dasharray": "3 2.2" } : {}) }, g);
    const hit = el("circle", { r: TOUCH ? 20 : RB + 1.5, class: "hit" }, g);  // cible continue : aucun trou entre les branches
    if (ctr.fragile) g.classList.add("fragile");
    const pill = el("rect", { class: "centre-pill", rx: 7.5, stroke: color }, lg);  // nom dans une pastille
    const txt = el("text", { class: "centre-label" }, lg); txt.textContent = candShort(ctr.c);
    const tipCentre = () => ({
      title: candName(ctr.c), c: ctr.c, rows: [{ k: state.x, v: ctr.x }, { k: state.y, v: ctr.y }], ancre: hit, eviter: lg,
      foot: `Position d’ensemble du candidat, tous thèmes réunis (${ctr.nx} thème${ctr.nx > 1 ? "s" : ""} pour « ${uiOf(state.x).title} », ${ctr.ny} pour « ${uiOf(state.y).title} »). `
        + (state.weighted ? "Les thèmes les plus importants dans son programme comptent davantage." : "Chaque thème compte autant.")
        + (ctr.fragile ? ` Position incertaine sur « ${uiOf(ctr.faible.k).title} » : ${ctr.faible.n ? `seulement ${nbProps(ctr.faible.n)}` : "aucune proposition"}. Quelques propositions de plus pourraient la déplacer nettement.` : "")
        + " Cliquer pour ouvrir sa fiche." });
    g.setAttribute("tabindex", 0); g.setAttribute("role", "button");
    g.setAttribute("aria-label", `${candName(ctr.c)} : centre du candidat, ouvrir sa fiche`);
    survolSelonElan(hit, (x, y) => { showTip(x, y, tipCentre()); hoverCand(ctr.c); },
      e => { leaveTip(e); if (e.pointerType !== "touch") unhoverCand(e); }, () => patienceSurvol(ctr.c));
    g.addEventListener("focus", () => { if (LAST_TYPE !== "key") return; const r = g.getBoundingClientRect(); showTip(r.right, r.top, tipCentre()); hoverCand(ctr.c); });
    g.addEventListener("blur", () => { if (LAST_TYPE === "key") { hideTip(); unhoverCand(); } });  // au doigt, toucher la bulle ferait perdre le focus avant le clic
    // Clic : fiche du candidat dans la colonne de droite.
    g.addEventListener("click", e => {
      if (DRAGGED) return; e.stopPropagation();
      hideTip(); selectCand(ctr.c);
    });
    g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectCand(ctr.c); } });
    lierEtiquette(lg, g, hit);
    S.centres.push({ g, lg, txt, pill, lead, ctr });
  }
  FOCUS.clear();
  if (zoomStar) {
    FOCUS.add(zoomStar.key);
    buildProps(zoomStar, plinksG, propsG);
  }
  // Recherche en cours, sans étoile ouverte : les propositions trouvées apparaissent sur la carte (si elles restent lisibles).
  const nTrouvees = stars.reduce((a, s) => a + s.n, 0);
  S.search = !zoomStar && (!!commun || (filtreActif() && nTrouvees <= SEARCH_MAX_POINTS));
  svg.classList.toggle("recherche", S.search);
  let extra = null;
  if (S.search) {
    const count = new Map();
    for (const s of stars) buildProps(s, plinksG, propsG, count);
    extra = { xs: [], ys: [] };
    if (commun) for (const c of ctrs) { extra.xs.push(c.x); extra.ys.push(c.y); }
    for (const { q } of S.props) { extra.xs.push(q.vx); extra.ys.push(q.vy); }
    for (const { q, onX, v } of S.railProps) (onX ? extra.xs : extra.ys).push(v);
  }
  OVERVIEW = compact && ctrs.length && state.fit ? cadrageCandidats(ctrs) : overviewCam(placed, singles, extra);
  S.placed = placed; S.singles = singles;
  markSelectedCand();
  const target = (VISITE && camVisite(zoomStar)) || (USER_CAM && CAM ? clampCam(CAM) : zoomStar ? zoomCam(zoomStar) : candFocus() ? candCam(candFocus(), placed, singles) : OVERVIEW);
  if (PENDING) {
    const p = PENDING; PENDING = null;
    animate(p.from || target, target, p.p0, p.p1, null, p.dur);
  } else layout(target, 1);
  applyHighlight();
  decorerVisite(S);
  if (GLISSEMENT) { const avant = GLISSEMENT; GLISSEMENT = null; glisserEtoiles(avant); }
}
// Changement d'axe : chaque étoile glisse de son ancienne place à la nouvelle (on suit les mêmes objets). Ses éléments sont
// décalés puis ramenés (animation CSS sur les enfants : la position du groupe reste celle que layout a écrite).
let GLISSEMENT = null;  // positions avant un changement d'axe (GLISSE, lui, sert au glisser-déposer d'un curseur)
const lireTranslate = g => { const m = /translate\(([-\d.]+),([-\d.]+)\)/.exec(g.getAttribute("transform") || ""); return m ? [parseFloat(m[1]), parseFloat(m[2])] : null; };
function positionsEtoiles() {
  if (!SCENE || state.list) return null;
  const pos = new Map();
  for (const C of SCENE.centres) { const q = lireTranslate(C.g); if (q) pos.set("c:" + C.ctr.c, q); }
  if (!SCENE.simple) for (const st of SCENE.stars) { const q = lireTranslate(st.g); if (q) pos.set(st.s.key, q); }
  return pos;
}
function glisserEtoiles(avant) {
  if (!avant || !SCENE || reducedMotion() || !Element.prototype.animate) return;
  const anime = (g, cle, nom) => {  // nom : groupe du nom, dans le calque des noms, à la même place que l'étoile
    const a = avant.get(cle), b = lireTranslate(g);
    if (!a || !b) return;
    const dx = a[0] - b[0], dy = a[1] - b[1];
    if (Math.hypot(dx, dy) < 1) return;
    for (const ch of [...g.children, ...(nom ? nom.children : [])]) ch.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "translate(0px, 0px)" }], { duration: 900, easing: "cubic-bezier(.2, .8, .3, 1)" });
  };
  for (const C of SCENE.centres) anime(C.g, "c:" + C.ctr.c, C.lg);
  if (!SCENE.simple) for (const st of SCENE.stars) anime(st.g, st.s.key, st.g._lg);
}
function zoneGradient(defs, id, [x1, y1, x2, y2], [a, b]) {
  const g = el("linearGradient", { id, x1, y1, x2, y2 }, defs);
  el("stop", { offset: 0, style: `stop-color:${a};stop-opacity:var(--zone-op)` }, g);
  el("stop", { offset: .5, style: `stop-color:${a};stop-opacity:0` }, g);
  el("stop", { offset: .5, style: `stop-color:${b};stop-opacity:0` }, g);
  el("stop", { offset: 1, style: `stop-color:${b};stop-opacity:var(--zone-op)` }, g);
}


// Un nom (celui d'un candidat ou d'une étoile) se survole, se touche et se clique comme son étoile : mêmes infobulles,
// même clic, même ouverture au toucher.
function lierEtiquette(lg, g, hit) {
  const xy = e => ({ pointerType: e.pointerType, clientX: e.clientX, clientY: e.clientY });
  lg.addEventListener("click", e => { e.stopPropagation(); if (VISITE) return; g.dispatchEvent(new MouseEvent("click", { clientX: e.clientX, clientY: e.clientY, detail: e.detail })); });
  // Le nom reste cliquable, sans déplier une autre étoile pendant l’exploration.
  const survolActif = () => !(VISITE || state.selected || state.sujets.length || state.hiddenThemes.size || state.search);
  lg.addEventListener("pointermove", e => {
    if (!survolActif()) return;
    hit.dispatchEvent(new PointerEvent("pointermove", xy(e)));
  });
  lg.addEventListener("pointerleave", e => survolActif() && hit.dispatchEvent(new PointerEvent("pointerleave", xy(e))));
}
// Thème ouvert chez beaucoup de candidats : seuls les plus proches sur les axes affichés sont nommés, les autres au survol.
const NOMS_MAX = 6, NOMS_PROCHES = 3;
let NOMMER_TOUS = false;
const autresDuTheme = z => (LAST_STARS || []).filter(s => s.t === z.t && s.c !== z.c && (s.sx || s.sy));
function nommes(z) {
  const autres = autresDuTheme(z);
  if (NOMMER_TOUS || autres.length <= NOMS_MAX) return new Set(autres.map(s => s.c));
  const ecart = s => {
    const d = ["sx", "sy"].filter(k => s[k] && z[k]).map(k => Math.abs(s[k].c - z[k].c));
    return d.length ? d.reduce((a, b) => a + b, 0) / d.length : Infinity;
  };
  return new Set([...autres].sort((a, b) => ecart(a) - ecart(b)).slice(0, NOMS_PROCHES).map(s => s.c)
    .concat(state.colorMode === "compare" ? state.compare : []));
}
// Sous la barre du thème ouvert : combien sont nommés, et de quoi les nommer tous.
function ligneNoms(c, z) {
  const n = autresDuTheme(z).length;
  if (!state.themeCompare || state.labels || n <= NOMS_MAX) return;
  const ligne = creer("span", "sj-nommer", NOMMER_TOUS ? `${n} autres nommés · ` : `${NOMS_PROCHES} plus proches nommés sur ${n} · `);
  ligne.title = "Les autres candidats sur ce thème : les plus proches sur ces axes sont nommés, les autres au survol.";
  ligne.append(bouton(NOMMER_TOUS ? `N’en nommer que ${NOMS_PROCHES}` : "Tous", () => { NOMMER_TOUS = !NOMMER_TOUS; render(); }, "linkbtn"));
  c.append(ligne);
}

function buildStar(layer, s, color, hMax, radialFor, zoomStar) {
  const reliability = Math.min(1, .3 + .7 * Math.min(s.n, 10) / 10);
  const g = el("g", { class: "star", tabindex: 0, role: "button", "data-c": s.c, "data-t": s.t, style: `--fiab:${reliability.toFixed(2)}`, "aria-label": starLabel(s) }, layer);
  const lg = el("g", { class: "etiq", "data-c": s.c, "data-t": s.t }, SCENE.etiqG);  // son nom, au-dessus des traits (placerEtiquettes)
  const memeTheme = zoomStar && zoomStar !== s && state.themeCompare && s.t === zoomStar.t;
  if (zoomStar && zoomStar !== s && !memeTheme) { g.classList.add("dimz"); lg.classList.add("dimz"); }
  if (s.halo != null) {
    const ax = AXES[state.halo];
    const norm = state.halo === "n" ? s.halo / hMax : (s.halo - ax.range[0]) / (ax.range[1] - ax.range[0]);
    el("circle", { r: 7 + 20 * clamp(norm, 0, 1), fill: radialFor(color), class: "halo" }, g);
  }
  if (state.pictos) {
    el("circle", { r: 9, fill: "var(--surface-1)", stroke: color, "stroke-width": 2, class: "core" }, g);
    pictoSvg(g, s.t, color);
  } else el("circle", { r: 5, fill: color, stroke: "var(--surface-1)", "stroke-width": 1.5, class: "core" }, g);
  const hit = el("circle", { r: TOUCH ? 20 : 13, class: "hit" }, g);
  const tl = el("text", { x: 12, y: 4, class: "tl" }, lg);
  const peu = visibleCandCount() <= 3;
  // thème ouvert : l'étoile ouverte et celles des autres candidats sur ce thème portent « Candidat · Thème »
  const autre = memeTheme && !state.labels;  // les autres candidats du thème ouvert : leur nom seul, et pas tous (nommes)
  tl.textContent = autre ? candShort(s.c) : state.labels || zoomStar === s || memeTheme ? candShort(s.c) + " · " + themeName(s.t) : peu ? themeName(s.t) : candShort(s.c);
  if ((state.labels || peu || zoomStar === s || memeTheme) && !(autre && !nommes(zoomStar).has(s.c))) tl.classList.add("show");
  if (themeCommun()) { tl.textContent = candShort(s.c); tl.classList.add("show"); }
  g._tl = tl; g._lg = lg; tl._def = tl.textContent;  // nom par défaut, remplacé le temps d'un survol (applyHighlight)
  const tipOn = (x, y) => { showTip(x, y, { ...starTip(s), ancre: hit, eviter: lg }); hoverTheme(s, g); if (!FOCUS.has(s.key)) { FOCUS.add(s.key); s._hoverFocus = true; layoutFocus(); } };
  const tipOff = e => { hideTip(); unhoverCand(e); if (s._hoverFocus) { s._hoverFocus = false; FOCUS.delete(s.key); layoutFocus(); } };
  g.addEventListener("click", e => { if (DRAGGED) return; e.stopPropagation(); hideTip(); zoomIn(s); });
  g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); zoomIn(s); } });
  // thème ouvert : l'étoile d'un autre thème (souvent sur le chemin d'un autre candidat) demande aussi un court arrêt
  survolSelonElan(hit, tipOn, e => { if (e.pointerType !== "touch") tipOff(e); }, () => patienceSurvol(s.c, zoomStar && s.t !== zoomStar.t));
  // Focus au clavier seulement : à la souris, le focus pris au bouton enfoncé sélectionnait l'étoile, la fiche ouverte
  // redessinait ou déplaçait l'étoile avant le bouton relâché, et le clic se perdait (il fallait cliquer deux fois).
  g.addEventListener("focus", () => { if (LAST_TYPE !== "key") return; const r = g.getBoundingClientRect(); tipOn(r.right, r.top); });
  g.addEventListener("blur", () => { if (LAST_TYPE === "key") tipOff(); });  // au doigt, toucher la bulle ferait perdre le focus avant le clic
  lierEtiquette(lg, g, hit);
  return g;
}

// Recherche : propositions de toutes les étoiles à leur vraie place, reliées à leur étoile comme dans un thème ouvert.
// count est alors partagé entre les étoiles pour que des notes identiques de candidats différents ne se superposent pas.
function buildProps(s, plinksG, propsG, count = new Map()) {
  const color = candColor(s.c), ax = AXES[state.x], ay = AXES[state.y];
  const pts = s.props.map(p => ({ p, vx: ax.get(p), vy: ay.get(p), imp: importance(p) })).filter(q => q.vx != null && q.vy != null)
    .sort((a, b) => (b.imp || 0) - (a.imp || 0));
  // Propositions de même note : disposées en tournesol autour du point (écart fixe à l'écran, aucune valeur déplacée).
  for (const q of pts) {
    const key = q.vx + "|" + q.vy, i = count.get(key) || 0; count.set(key, i + 1);
    const r = 9 * Math.sqrt(i), th = i * 2.39996;
    q.ox = r * Math.cos(th); q.oy = r * Math.sin(th);
    const line = el("line", { class: "plink", "data-c": s.c, "data-t": s.t, stroke: color }, plinksG);
    const isSel = state.selected && state.selected.prop === q.p.id;
    const g = el("g", { class: "star", tabindex: 0, role: "button", "data-c": s.c, "data-t": s.t,
      "aria-label": `${maskText(q.p.title)} : ${qual(state.x, q.vx)}, ${qual(state.y, q.vy)}` }, propsG);
    g.classList.add("pt");
    q.r = 3.5 + 6 * clamp((q.imp || 0) / 80, 0, 1);
    el("circle", { r: q.r, fill: color, "fill-opacity": .9,
      stroke: isSel ? "var(--text-primary)" : "var(--surface-1)", "stroke-width": isSel ? 2 : 1.2, class: "core" }, g);
    const hit = el("circle", { r: TOUCH ? 14 : 10, class: "hit" }, g);
    const open = e => toucherProposition(e, g, s, q.p);
    const tip = { title: `${candName(s.c)} · ${maskText(q.p.title)}`, c: s.c, ancre: hit, rows: [{ k: state.x, v: q.vx }, { k: state.y, v: q.vy }, { k: "importance", v: q.imp }], foot: "Cliquer pour lire la citation et la source." + PIED_ENSEMBLE };
    g.addEventListener("click", open);
    g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
    hit.addEventListener("pointermove", e => { if (!PTS.size) { showTip(e.clientX, e.clientY, { ...tip, paras: [contexteSujet(q.p)].filter(Boolean) }); hoverStar(s, q.p.id, g); } });
    hit.addEventListener("pointerleave", e => { leaveTip(e); if (e.pointerType !== "touch") unhoverCand(e); });
    g._pid = g.dataset.id = q.p.id; line.dataset.prop = q.p.id;
    SCENE.props.push({ g, line, q, s });
  }
  // Propositions notées sur un seul des deux axes : en marge, à leur valeur sur cet axe.
  const solo = s.props.map(p => ({ p, vx: ax.get(p), vy: ay.get(p), imp: importance(p) })).filter(q => (q.vx == null) !== (q.vy == null));
  const base = SCENE.railProps.length;
  solo.forEach((q, i0) => {
    const i = base + i0, onX = q.vx != null, k = onX ? state.x : state.y, v = onX ? q.vx : q.vy;
    const isSel = state.selected && state.selected.prop === q.p.id;
    const line = el("line", { class: "plink via-marge", "data-c": s.c, "data-t": s.t, stroke: color }, SCENE.railLinkG);  // trait vers son étoile, en tirets
    const g = el("g", { class: "star rail-prop pt", tabindex: 0, role: "button", "data-c": s.c, "data-t": s.t,
      "aria-label": `${maskText(q.p.title)} : ${qual(k, v)} (noté seulement sur cet axe)` }, onX ? SCENE.railX : SCENE.railY);
    el("circle", { r: 3 + 3 * clamp((q.imp || 0) / 80, 0, 1), fill: color, "fill-opacity": .85,
      stroke: isSel ? "var(--text-primary)" : "var(--surface-1)", "stroke-width": isSel ? 2 : 1, class: "core" }, g);
    const hit = el("circle", { r: TOUCH ? 11 : 7, class: "hit" }, g);
    const open = e => toucherProposition(e, g, s, q.p);
    const tip = { title: `${candName(s.c)} · ${maskText(q.p.title)}`, c: s.c, outsideRail: onX ? "x" : "y", ancre: hit,
      rows: [{ k, v }, { k: onX ? state.y : state.x, v: null }, ...(q.imp != null ? [{ k: "importance", v: q.imp }] : [])],
      foot: `Cette proposition ne touche pas à « ${uiOf(onX ? state.y : state.x).title} » : elle est rangée dans la marge, à sa place sur « ${uiOf(k).title} ». Le trait en tirets la relie à sa pastille. Cliquer pour lire la citation et la source.${PIED_ENSEMBLE}` };
    g.addEventListener("click", open);
    g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
    hit.addEventListener("pointermove", e => { if (!PTS.size) { showTip(e.clientX, e.clientY, { ...tip, paras: [contexteSujet(q.p)].filter(Boolean) }); hoverStar(s, q.p.id, g); } });
    hit.addEventListener("pointerleave", e => { leaveTip(e); if (e.pointerType !== "touch") unhoverCand(e); });
    g._pid = g.dataset.id = q.p.id; line.dataset.prop = q.p.id;
    const anchor = el("line", { class: "star-anchor", "data-c": s.c, "data-t": s.t, stroke: color, visibility: "hidden" }, onX ? SCENE.railAnchorG.x : SCENE.railAnchorG.y);
    SCENE.railProps.push({ g, q, s, onX, v, i, j: ((i % 3) - 1) * 4, anchor, line });
  });
}
function centrerCarte() {
  requestAnimationFrame(() => {
    if (!SCENE || state.list || VISITE || retourPleinEcran || $("chartView").classList.contains("agrandie")) return;
    defilerSousBarre($("chartView"));
  });
}
// Sur mobile, une sélection sur le dessin ne fait pas perdre la carte. La barre en bas indique
// la cible et ouvre sa fiche sur demande. Le sélecteur permet aussi de viser deux étoiles voisines.
function lectureCarte() {
  const box = $("carteLecture");
  if (!box) return;
  box.replaceChildren();
  box.hidden = !TOUCH || !UNE_COLONNE.matches || !!VISITE;
  if (box.hidden) return;
  const sel = state.selected || {}, p = sel.prop && propositionDe(sel.prop);
  const c = sel.cand || p?.c || sel.star?.split("|")[0];
  const nom = c && candName(c), t = sel.star?.split("|")[1];
  if (p || t) {
    const titre = creer("span", "carte-cible");
    titre.append(etoileEl(c), nom, " · ", p ? maskText(p.title) : themeName(t));
    box.append(titre);
  } else {
    const choix = creer("select");
    choix.setAttribute("aria-label", "Repérer un candidat sur la carte");
    choix.add(new Option("Repérer un candidat", ""));
    const affiches = new Set(SCENE.centres.map(e => e.ctr.c));
    const ids = [...new Set(LAST_STARS.filter(s => !themeCommun() || s.t === themeCommun()).map(s => s.c))].sort((a, b) => candName(a).localeCompare(candName(b), "fr", { numeric: true }));
    for (const id of ids) choix.add(new Option(candName(id) + (affiches.has(id) || !state.centres ? "" : " (sans étoile)"), id));
    choix.value = c || "";
    choix.addEventListener("change", () => {
      if (choix.value) selectCand(choix.value);
      else versEnsemble();
      if (LAST_TYPE === "key") box.querySelector("select")?.focus({ preventScroll: true });
    });
    box.append(choix);
  }
  if (c) {
    const lire = bouton("Voir la fiche ↓", () => { defilerFiche(); if (LAST_TYPE === "key") focusTitre(); }, "sj-btn");
    lire.setAttribute("aria-controls", "detail"); box.append(lire);
  }
  ajusterHauteur();
}
let retourPleinEcran = false;
function defilerFiche() {
  if ($("chartView").classList.contains("agrandie")) {
    modeCarteTactile(false);
    retourPleinEcran = true;
  }
  defilerSousBarre($("detail"));
}
function defilerSousBarre(element) {
  const dy = element.getBoundingClientRect().top - document.querySelector(".filters").offsetHeight - 8;
  if (Math.abs(dy) > 2) window.scrollTo({ top: scrollY + dy, behavior: reducedMotion() ? "auto" : "smooth" });
}
// Sur une colonne, la fiche peut être plusieurs écrans sous la proposition choisie.
function revealDetail(validee = false) {
  if (!UNE_COLONNE.matches) return;
  if (!validee && LAST_TYPE === "touch" && SCENE && !state.list && !VISITE && forme() === "carte" && SUR_CARTE) {
    centrerCarte();
    return;
  }
  requestAnimationFrame(() => {
    const d = $("detail");
    if (!state.selected || !d.offsetHeight) return;
    defilerFiche();
    if (LAST_TYPE === "key" && !VISITE && !focusTitre()) d.focus({ preventScroll: true });
  });
}
function retourVue() {
  const vue = vueActive(), ligne = vue.querySelector(".sj-rep button.sel, .sj-rang.sel, tr.sel");
  if (retourPleinEcran && vue === $("chartView") && vue.querySelector(".carte-grand")) {
    retourPleinEcran = false;
    modeCarteTactile(true);
    if (LAST_TYPE === "key") vue.querySelector(".carte-grand").focus({ preventScroll: true });
    return;
  }
  const cible = ligne || vue, clavier = LAST_TYPE === "key";
  cible.scrollIntoView({ behavior: clavier || reducedMotion() ? "auto" : "smooth", block: ligne ? "center" : "start" });
  if (clavier) { viserVue(state.selected || {}); rendreFocus(); }  // une rangée dépliée dépasse l'écran : viser ce qu'on lisait
}
function highlightSelectedProp() {
  for (const { g, line } of [...SCENE.props, ...SCENE.railProps]) {
    const sel = !!state.selected?.prop && state.selected.prop === g._pid, c = g.querySelector(".core");
    c.setAttribute("stroke", sel ? "var(--text-primary)" : "var(--surface-1)"); c.setAttribute("stroke-width", sel ? 2 : 1.2);
    if (sel || g._repere) marquerOuverte(g, sel);
    line?.classList.toggle("ouverte", !!sel);
    if (sel && g.nextSibling) g.parentNode.append(g);  // au-dessus des points voisins
  }
}

// Place tous les éléments pour une caméra donnée ; pe = déploiement des propositions (0 = repliées sur l'étoile).
// Appelée à chaque image d'un zoom ou d'un déplacement : on n'écrit un attribut que s'il change (un attribut écrit oblige
// le navigateur à recalculer le style de l'élément), les positions à l'écran sont gardées pour les étiquettes.
function layout(cam, pe = 1) {
  const S = SCENE; if (!S) return;
  CAM = cam;
  const G = S.G, m = mapper(cam, G), ax = AXES[state.x], ay = AXES[state.y];
  const X0 = m.sx(ax.range[0]), X1 = m.sx(ax.range[1]), Y0 = m.sy(ay.range[1]), Y1 = m.sy(ay.range[0]);
  setA(S.zx, { x: X0, y: G.M.t, width: X1 - X0, height: G.PH });
  setA(S.zy, { x: G.M.l, y: Y0, width: G.PW, height: Y1 - Y0 });
  const mx = m.sx((ax.range[0] + ax.range[1]) / 2), my = m.sy((ay.range[0] + ay.range[1]) / 2);
  setA(S.midX, { x1: mx, x2: mx, y1: G.M.t, y2: G.M.t + G.PH });
  setA(S.midY, { x1: G.M.l, x2: G.M.l + G.PW, y1: my, y2: my });
  const places = ecarterEtoiles(S.stars, m, G, { masse: e => e.s.n, memoire: S.memEtoiles || (S.memEtoiles = new Map()), cle: e => e.s.key }), starPos = new Map();
  for (const C of S.centres) {
    C.x = m.sx(C.ctr.x); C.y = m.sy(C.ctr.y);
    const t = `translate(${C.x.toFixed(1)},${C.y.toFixed(1)})`;
    C.g.setAttribute("transform", t); C.lg.setAttribute("transform", t);
  }
  // départ simple : une étoile de thème repliée est rangée sous l'étoile de son candidat, d'où elle se déplie (CSS --dx, --dy)
  const ctrPos = new Map(S.simple ? S.centres.map(C => [C.ctr.c, [C.x, C.y]]) : []);
  for (const p of places) {
    const st = p.item;
    st.px = p.x; st.py = p.y; st.ox = p.x0; st.oy = p.y0;  // place dessinée (écartée) et vraie place
    st.g.setAttribute("transform", `translate(${p.x.toFixed(1)},${p.y.toFixed(1)})`);
    const cp = ctrPos.get(st.s.c);
    if (cp) { st.vdx = cp[0] - p.x; st.vdy = cp[1] - p.y; }  // écrit seulement quand l'étoile se plie ou se déplie (ecrireReplis)
    ancre(st.anchor, p);
    starPos.set(st.s.key, p);
  }
  S.pe = pe;
  if (!S.compact) layoutRails(m);
  layoutCandidateLinks(m);
  if (S.zoomStar && S.props.length) {  // une étoile en marge n'a que des propositions en marge (layoutRails)
    const ouverte = starPos.get(S.zoomStar.key), cx = ouverte ? ouverte.x : m.sx(S.zoomStar.sx.c), cy = ouverte ? ouverte.y : m.sy(S.zoomStar.sy.c);
    const pos = ecarterDeLEtoile(S.props, m, cx, cy);
    S.props.forEach((e, i) => {
      const fixe = S.ancreSurvol?.g === e.g;
      const x = e.x = fixe ? S.ancreSurvol.x : lerp(cx, pos[i][0], pe);
      const y = e.y = fixe ? S.ancreSurvol.y : lerp(cy, pos[i][1], pe);
      e.g.setAttribute("transform", `translate(${x.toFixed(1)},${y.toFixed(1)})`); opacite(e.g, pe);
      setA(e.line, { x1: cx.toFixed(1), y1: cy.toFixed(1), x2: x.toFixed(1), y2: y.toFixed(1) });
    });
  } else if (S.search) {
    for (const e of S.props) {
      const x = e.x = m.sx(e.q.vx) + e.q.ox, y = e.y = m.sy(e.q.vy) + e.q.oy, etoile = starPos.get(e.s.key);
      e.g.setAttribute("transform", `translate(${x.toFixed(1)},${y.toFixed(1)})`); opacite(e.g, 1);
      setA(e.line, { x1: etoile.x.toFixed(1), y1: etoile.y.toFixed(1), x2: x.toFixed(1), y2: y.toFixed(1) });
    }
  }
  layoutFocus(m);
  drawQuads(S.quadG, cam, m, G);
  drawAxes(S.axesG, cam, m, G);
  placerEtiquettes();
  dessinerVoisinage();
}
function setA(e, attrs) { for (const k in attrs) e.setAttribute(k, attrs[k]); }
// Trait d'un glyphe écarté vers sa vraie place : tracé seulement si le glyphe a bougé de plus de 2 px.
function ancre(line, p) {
  const vis = Math.hypot(p.x - p.x0, p.y - p.y0) > 2;
  if (vis) setA(line, { x1: p.x0.toFixed(1), y1: p.y0.toFixed(1), x2: p.x.toFixed(1), y2: p.y.toFixed(1) });
  if (line._vis !== vis) { line._vis = vis; line.setAttribute("visibility", vis ? "visible" : "hidden"); }
}
// Départ simple : une étoile de thème repliée est rangée sous l'étoile de son candidat, d'où elle se déplie (transition CSS
// depuis translate(--dx, --dy) scale(.3)). L'écart n'est écrit qu'avant qu'une étoile se plie ou se déplie (survol, fiche,
// visite), puis le style est recalculé une fois : la transition part de la bonne place. L'écrire à chaque image d'un zoom
// recalculait le style de toutes les étoiles cachées (de 57 à 26 images par seconde).
function ecrireReplis() {
  const S = SCENE; if (!S || !S.simple) return;
  let ecrit = false;
  for (const st of S.stars) {
    if (st.vdx == null) continue;
    const dx = st.vdx.toFixed(0) + "px", dy = st.vdy.toFixed(0) + "px";
    if (dx !== st.dx) { st.dx = dx; st.g.style.setProperty("--dx", dx); ecrit = true; }
    if (dy !== st.dy) { st.dy = dy; st.g.style.setProperty("--dy", dy); ecrit = true; }
  }
  if (!ecrit) return;
  // sans transition le temps d'écrire : sinon l'étoile repliée glisserait d'abord de son ancienne place à la nouvelle
  const svg = $("chart"); svg.classList.add("fige");
  getComputedStyle(S.stars[0].g.firstChild).transform;  // style à jour avant le changement de classe
  svg.classList.remove("fige");
}
// Opacité d'un groupe (propositions qui sortent de leur étoile) : retirée à 1, pour qu'aucune couche ne soit créée.
function opacite(g, v) {
  if (g._op === v) return;
  g._op = v;
  if (v >= 1) g.removeAttribute("opacity"); else g.setAttribute("opacity", v);
}
