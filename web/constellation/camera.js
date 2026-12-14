"use strict";
// ---------- Caméra ----------
function overviewCam(placed, singles = [], extra = null) {
  const ax = AXES[state.x], ay = AXES[state.y];
  if (!state.fit || !placed.length) return { x0: ax.range[0], x1: ax.range[1], y0: ay.range[0], y1: ay.range[1] };
  const fit = (vals, range) => {
    const lo = Math.min(...vals), hi = Math.max(...vals), pad = Math.max((hi - lo) * .1, 8);
    return [Math.max(range[0], lo - pad), Math.min(range[1], hi + pad)];
  };
  // le cadrage couvre aussi les étoiles en marge, sur leur axe
  const xs = [...placed.map(s => s.sx.c), ...singles.filter(s => s.sx).map(s => s.sx.c)];
  const ys = [...placed.map(s => s.sy.c), ...singles.filter(s => s.sy).map(s => s.sy.c)];
  if (extra) { xs.push(...extra.xs); ys.push(...extra.ys); }  // recherche : le cadrage couvre aussi les propositions trouvées
  const [x0, x1] = fit(xs, ax.range), [y0, y1] = fit(ys, ay.range);
  return { x0, x1, y0, y1 };
}
// Cadrage d'un thème ouvert : sur l'étoile et ses propositions (vue cadrée) ou sur toutes les étoiles du thème.
function zoomCam(s) {
  if (!state.themeCompare || state.themeCam !== "theme" || !SCENE) return starCam(s);
  const placed = SCENE.placed.filter(x => x.t === s.t), singles = SCENE.singles.filter(x => x.t === s.t);
  return clampCam(overviewCam(placed.length ? placed : s.sx && s.sy ? [s] : [], singles));
}
// Fiche d'un candidat ouverte : cadrage sur ses étoiles (marges comprises), sans zoomer plus de 3 fois la vue d'ensemble.
function candCam(id, placed = SCENE ? SCENE.placed : [], singles = SCENE ? SCENE.singles : []) {
  const p = placed.filter(s => s.c === id), q = singles.filter(s => s.c === id), O = OVERVIEW;
  if (!state.fit || (!p.length && !q.length) || !O) return O;
  const c = overviewCam(p, q);
  const large = (a, b, o0, o1) => { const w = Math.max(b - a, (o1 - o0) / 3), m = (a + b) / 2; return [m - w / 2, m + w / 2]; };
  const [x0, x1] = large(c.x0, c.x1, O.x0, O.x1), [y0, y1] = large(c.y0, c.y1, O.y0, O.y1);
  return clampCam({ x0, x1, y0, y1 });
}
// Candidat dont la fiche est ouverte (hors thème ouvert et vue en liste) : la constellation est cadrée sur lui.
const candFocus = () => (!state.list && !state.zoom && state.selected && state.selected.cand) || null;
// Zoom sur une étoile : même facteur sur les deux axes (les proportions de la vue d'ensemble sont conservées).
function starCam(s) {
  const ax = AXES[state.x], ay = AXES[state.y], O = OVERVIEW;
  // Étoile en marge : un seul axe noté ; l'autre garde le centre de la vue d'ensemble et ne limite pas le zoom.
  const xs = s.sx ? [s.sx.c] : [], ys = s.sy ? [s.sy.c] : [];
  for (const p of s.props) { const x = ax.get(p), y = ay.get(p); if (x != null) xs.push(x); if (y != null) ys.push(y); }
  const bx = xs.length ? [Math.min(...xs), Math.max(...xs)] : null, by = ys.length ? [Math.min(...ys), Math.max(...ys)] : null;
  const kx = bx ? (O.x1 - O.x0) / Math.max((bx[1] - bx[0]) * 1.3, 14) : Infinity;
  const ky = by ? (O.y1 - O.y0) / Math.max((by[1] - by[0]) * 1.3, 14) : Infinity;
  const k = clamp(Math.min(kx, ky), 1, 7);
  const wx = (O.x1 - O.x0) / k, wy = (O.y1 - O.y0) / k;
  const cx = bx ? (bx[0] + bx[1]) / 2 : (O.x0 + O.x1) / 2, cy = by ? (by[0] + by[1]) / 2 : (O.y0 + O.y1) / 2;
  return clampCam({ x0: cx - wx / 2, x1: cx + wx / 2, y0: cy - wy / 2, y1: cy + wy / 2 });
}
function clampCam(c) {
  const fix = (a, b, [lo, hi]) => {
    const pad = (hi - lo) * .04, span = clamp(b - a, (hi - lo) / 40, hi - lo + 2 * pad);  // au plus 40 fois
    let mid = (a + b) / 2;
    mid = clamp(mid, lo - pad + span / 2, hi + pad - span / 2);
    return [mid - span / 2, mid + span / 2];
  };
  const [x0, x1] = fix(c.x0, c.x1, AXES[state.x].range), [y0, y1] = fix(c.y0, c.y1, AXES[state.y].range);
  return { x0, x1, y0, y1 };
}
// Transition : largeur interpolée en échelle logarithmique, centre suivant la même progression (le point visé ne dérive pas).
function animate(from, to, p0, p1, done, dur = 650) {
  cancelAnimationFrame(ANIM); hideTip(); WZ = null;
  if (reducedMotion() || !from) { layout(to, p1); if (done) done(); return; }
  const t0 = performance.now();
  const sx0 = from.x1 - from.x0, sx1 = to.x1 - to.x0, sy0 = from.y1 - from.y0, sy1 = to.y1 - to.y0;
  const fcx = (from.x0 + from.x1) / 2, tcx = (to.x0 + to.x1) / 2, fcy = (from.y0 + from.y1) / 2, tcy = (to.y0 + to.y1) / 2;
  const step = now => {
    const t = Math.min(1, (now - t0) / dur), e = t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    const sx = Math.exp(lerp(Math.log(sx0), Math.log(sx1), e)), sy = Math.exp(lerp(Math.log(sy0), Math.log(sy1), e));
    const w = Math.abs(1 / sx1 - 1 / sx0) > 1e-9 ? (1 / sx - 1 / sx0) / (1 / sx1 - 1 / sx0) : e;
    const cx = lerp(fcx, tcx, w), cy = lerp(fcy, tcy, w);
    layout({ x0: cx - sx / 2, x1: cx + sx / 2, y0: cy - sy / 2, y1: cy + sy / 2 }, lerp(p0, p1, e));
    if (t < 1) ANIM = requestAnimationFrame(step); else if (done) done();
  };
  ANIM = requestAnimationFrame(step);
}
function zoomIn(s) {
  if (state.zoom === s.key) return;
  const from = CAM;
  state.zoom = s.key; state.selected = { star: s.key }; USER_CAM = false;
  PENDING = { from, p0: 0, p1: 1 };
  render();
}
function zoomOut() {
  USER_CAM = false;
  if (!state.zoom) { animate(CAM, OVERVIEW, 1, 1); return; }
  animate(CAM, OVERVIEW, 1, 0, () => { state.zoom = null; state.selected = null; render(); }, 560);
}
function recentre() {
  USER_CAM = false;
  if (SCENE && SCENE.zoomStar) animate(CAM, zoomCam(SCENE.zoomStar), 1, 1, null, 450);
  else animate(CAM, candFocus() ? candCam(candFocus()) : OVERVIEW, 1, 1, null, 450);
}
// Retour à la vue d'ensemble, depuis le graphique ou la fiche : thème refermé, fiche vidée, cadrage d'ensemble.
function versEnsemble() {
  if (state.zoom) return zoomOut();
  state.selected = null; USER_CAM = false;
  renderDetail(); markSelectedCand();
  if (!state.list) animate(CAM, OVERVIEW, 1, 1, null, 450);
}
// Remonter d'un cran, comme le fil d'Ariane de la fiche : proposition → thème → candidat → vue d'ensemble (clic sur le
// fond du graphique, sans glisser).
function remonter() {
  const sel = state.selected;
  if (sel && sel.prop) {
    const p = D.proposals.find(q => q.id === sel.prop), key = sel.star || (p && p.c + "|" + p.t);
    state.selected = key ? { star: key } : null;
    renderDetail(); if (SCENE && !state.list) highlightSelectedProp();
    return;
  }
  const key = state.zoom || (sel && sel.star);
  if (key) { const s = LAST_STARS.find(q => q.key === key); if (s) return selectCand(s.c); }
  if (state.zoom || (sel && sel.cand)) return versEnsemble();
}
// axe : "x" ou "y" pour ne zoomer que sur cet axe (geste fait dans une marge) ; sinon les deux, au même facteur.
function zoomBy(f, px, py, cam = CAM, axe = null) {
  if (!cam || !SCENE) return;
  const G = SCENE.G, m = mapper(cam, G);
  const wx = px == null ? (cam.x0 + cam.x1) / 2 : cam.x0 + (px - G.M.l) / m.kx;
  const wy = py == null ? (cam.y0 + cam.y1) / 2 : cam.y0 + (G.M.t + G.PH - py) / m.ky;
  const fx = axe === "y" ? 1 : f, fy = axe === "x" ? 1 : f;
  const c = { x0: wx - (wx - cam.x0) / fx, x1: wx + (cam.x1 - wx) / fx, y0: wy - (wy - cam.y0) / fy, y1: wy + (cam.y1 - wy) / fy };
  USER_CAM = true;
  return clampCam(c);
}
// Déplacement et zoom : souris (glisser, Ctrl + molette, double-clic) et doigts (glisser, pincer, double tap).
// Les pointeurs actifs sont suivis : un doigt déplace, deux doigts pincent (zoom centré entre les doigts) et déplacent.
let PAN = null, PINCH = null, DRAGGED = false;
const PTS = new Map();
function setupPanZoom() {
  const svg = $("chart");
  const toLocal = e => { const r = svg.getBoundingClientRect(), k = SCENE.G.W / r.width; return [(e.clientX - r.left) * k, (e.clientY - r.top) * k]; };
  const deuxDoigts = () => { const [a, b] = [...PTS.values()]; return { d: Math.max(Math.hypot(a[0] - b[0], a[1] - b[1]), 1), mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] }; };
  const dansMarge = t => SCENE && ((SCENE.railX && SCENE.railX.contains(t)) || (SCENE.railY && SCENE.railY.contains(t)));
  // Marge du bas : seul l'axe horizontal y a un sens ; marge de gauche : seul l'axe vertical. Zoom et déplacement s'y limitent.
  const axeDeMarge = t => !SCENE ? null : SCENE.railX && SCENE.railX.contains(t) ? "x" : SCENE.railY && SCENE.railY.contains(t) ? "y" : null;
  let dernierTap = null, PAN0_AXE = null;  // marge où le geste a commencé (premier doigt)
  svg.addEventListener("pointerdown", e => {
    if ((e.pointerType === "mouse" && e.button !== 0) || !CAM) return;
    WZ = null;  // un zoom molette en cours s'arrête dès qu'on saisit le graphique
    if (e.pointerType === "mouse") PTS.clear();  // un pointeur « fantôme » (bouton relâché hors de la page) ne doit pas déclencher un pincement
    if (e.pointerType !== "mouse" && SCENE.railOpen && !dansMarge(e.target)) openRail(null);  // au doigt, la marge ouverte se referme en touchant ailleurs
    PTS.set(e.pointerId, toLocal(e));
    if (PTS.size === 1) { DRAGGED = false; PAN0_AXE = axeDeMarge(e.target); PAN = { start: toLocal(e), cam: { ...CAM }, id: e.pointerId, axe: PAN0_AXE }; }
    else if (PTS.size === 2) {  // deuxième doigt : on passe en pincement ; plus aucun clic ne doit partir de ce geste
      cancelAnimationFrame(ANIM); hideTip();
      DRAGGED = true; PAN = null; svg.classList.add("panning");
      for (const id of PTS.keys()) { try { svg.setPointerCapture(id); } catch (_) {} }
      PINCH = { cam: { ...CAM }, ...deuxDoigts(), axe: PAN0_AXE };
    }
  });
  svg.addEventListener("pointermove", e => {
    if (!PTS.has(e.pointerId)) return;
    PTS.set(e.pointerId, toLocal(e));
    if (PINCH && PTS.size >= 2) {
      const { d, mid } = deuxDoigts(), G = SCENE.G, c0 = PINCH.cam, m0 = mapper(c0, G);
      const f = d / PINCH.d, sx = (c0.x1 - c0.x0) / f, sy = (c0.y1 - c0.y0) / f, kx = G.PW / sx, ky = G.PH / sy;
      // le point du graphique qui était entre les doigts au départ reste sous le milieu des doigts
      const wx = c0.x0 + (PINCH.mid[0] - G.M.l) / m0.kx, wy = c0.y0 + (G.M.t + G.PH - PINCH.mid[1]) / m0.ky;
      const x0 = wx - (mid[0] - G.M.l) / kx, y0 = wy - (G.M.t + G.PH - mid[1]) / ky;
      USER_CAM = true;
      if (PINCH.axe === "x") layout(clampCam({ x0, x1: x0 + sx, y0: c0.y0, y1: c0.y1 }));  // pincement dans une marge : son axe seul
      else if (PINCH.axe === "y") layout(clampCam({ x0: c0.x0, x1: c0.x1, y0, y1: y0 + sy }));
      else layout(clampCam({ x0, x1: x0 + sx, y0, y1: y0 + sy }));
      return;
    }
    if (!PAN || PAN.id !== e.pointerId) return;
    const [x, y] = toLocal(e), dx = PAN.axe === "y" ? 0 : x - PAN.start[0], dy = PAN.axe === "x" ? 0 : y - PAN.start[1];
    if (!DRAGGED && Math.hypot(x - PAN.start[0], y - PAN.start[1]) < (e.pointerType === "mouse" ? 4 : 8)) return;
    if (!DRAGGED) { DRAGGED = true; svg.classList.add("panning"); try { svg.setPointerCapture(PAN.id); } catch (_) {} hideTip(); }
    const m = mapper(PAN.cam, SCENE.G);
    USER_CAM = true;
    layout(clampCam({ x0: PAN.cam.x0 - dx / m.kx, x1: PAN.cam.x1 - dx / m.kx, y0: PAN.cam.y0 + dy / m.ky, y1: PAN.cam.y1 + dy / m.ky }));
  });
  const end = e => {
    if (!PTS.has(e.pointerId)) return;
    const etaitTap = PAN && PAN.id === e.pointerId && !DRAGGED, [px, py] = PTS.get(e.pointerId);
    PTS.delete(e.pointerId);
    if (PINCH && PTS.size < 2) {
      PINCH = null;  // un doigt reste posé : il continue à déplacer, depuis sa position actuelle
      if (PTS.size === 1) { const [id, pos] = [...PTS][0]; PAN = { start: pos, cam: { ...CAM }, id }; } else PAN = null;
    } else if (PAN && PAN.id === e.pointerId) PAN = null;
    if (!PTS.size) {
      svg.classList.remove("panning"); PINCH = null;
      // DRAGGED reste vrai jusqu'au prochain toucher : au doigt, le clic qui suit un glisser peut arriver après un setTimeout 0
      // (et, le doigt ayant été capturé par le graphique, il tombe sur le fond ou sur une étoile : il ne doit rien ouvrir ni remonter)
    }
    // Double tap (doigt ou stylet) sur le fond : zoom avant ; sur une étoile, le premier tap l'a déjà ouverte.
    if (etaitTap && e.type === "pointerup" && e.pointerType !== "mouse" && !e.target.closest(".star, .centre, .rail, .etiq, .centre-etiq")) {
      const now = performance.now();
      if (dernierTap && now - dernierTap.t < 320 && Math.hypot(px - dernierTap.x, py - dernierTap.y) < 30) {
        dernierTap = null; animate(CAM, zoomBy(2, px, py), 1, 1, null, 300);
      } else dernierTap = { t: now, x: px, y: py };
    }
  };
  svg.addEventListener("pointerup", end); svg.addEventListener("pointercancel", end);
  // Clic sur le fond, sans glisser : remonter d'un cran. Attendu un instant : un double-clic zoome sans remonter. Au doigt,
  // un toucher qui referme un aperçu ou une marge ouverte ne fait rien d'autre.
  let remonte = 0;
  svg.addEventListener("click", e => {
    clearTimeout(remonte);
    if (DRAGGED || !SCENE || VISITE || e.detail > 1 || GESTE_FERME || e.target.closest(".star, .centre, .rail, .axe-choix, .etiq, .centre-etiq")) return;
    remonte = setTimeout(remonter, 280);
  });
  svg.addEventListener("dblclick", e => {  // souris : double-clic sur le fond (ou une marge : son axe seul) ; Maj + double-clic dézoome
    if (!CAM || e.target.closest(".star, .centre, .etiq, .centre-etiq")) return;
    const [x, y] = toLocal(e);
    animate(CAM, zoomBy(e.shiftKey ? 1 / 2 : 2, x, y, CAM, axeDeMarge(e.target)), 1, 1, null, 300);
  });
  // Molette : chaque cran déplace la caméra visée (WZ), et la caméra réelle la rattrape à chaque image (lissage exponentiel,
  // largeur en échelle logarithmique, centre calé pour que le point sous le curseur reste fixe) : le zoom glisse au lieu de sauter.
  svg.addEventListener("wheel", e => {
    if (!e.ctrlKey || !CAM) return;
    e.preventDefault();
    const [x, y] = toLocal(e);
    const dy = clamp(e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1), -240, 240);
    const cible = zoomBy(Math.exp(-dy * .0035), x, y, WZ ? WZ.cam : CAM, axeDeMarge(e.target));
    if (reducedMotion()) { layout(cible); return; }
    if (WZ) { WZ.cam = cible; return; }
    cancelAnimationFrame(ANIM); hideTip();
    WZ = { cam: cible, t: performance.now() };
    ANIM = requestAnimationFrame(pasMolette);
  }, { passive: false });
}
let WZ = null;  // caméra visée par la molette (null : aucun zoom molette en cours)
function pasMolette(now) {
  if (!WZ) return;
  const dt = Math.min(Math.max(now - WZ.t, 0), 50), a = 1 - Math.exp(-dt / 80), c = CAM, T = WZ.cam;
  WZ.t = now;
  const approche = (lo, hi, tlo, thi) => {
    const s0 = hi - lo, s1 = thi - tlo, s = Math.exp(lerp(Math.log(s0), Math.log(s1), a));
    const w = Math.abs(1 / s1 - 1 / s0) > 1e-12 ? (1 / s - 1 / s0) / (1 / s1 - 1 / s0) : a;
    const mid = lerp((lo + hi) / 2, (tlo + thi) / 2, w);
    return { lo: mid - s / 2, hi: mid + s / 2, ecart: Math.abs(Math.log(s / s1)) };
  };
  const X = approche(c.x0, c.x1, T.x0, T.x1), Y = approche(c.y0, c.y1, T.y0, T.y1);
  const fini = X.ecart < .002 && Y.ecart < .002;
  layout(fini ? T : { x0: X.lo, x1: X.hi, y0: Y.lo, y1: Y.hi });
  if (fini) WZ = null; else ANIM = requestAnimationFrame(pasMolette);
}

const visibleCandCount = () => CANDS.size - state.hiddenCands.size;
function starLabel(s) {
  return `${candName(s.c)}, ${themeName(s.t)} : ${s.n} propositions ; ${uiOf(state.x).title} ${qual(state.x, s.sx.c)} ; ${uiOf(state.y).title} ${qual(state.y, s.sy.c)}`;
}
// Lecture en mots de la répartition des propositions sur un axe (zone claire des barres), sans chiffre ni jugement :
// d'abord le sens (axe signé : combien vont vers chaque pôle), puis où se trouve une proposition sur deux (quartiles,
// ou ± un écart-type en moyenne simple : deux sur trois environ) et si elles sont proches ou variées.
const PROPORTION = f => f >= .9 ? "presque toutes" : f >= .65 ? "la plupart" : f >= .45 ? "environ la moitié" : f >= .25 ? "certaines" : "quelques-unes";
function lecture(k, st) {
  if (!st || st.lo == null) return "";
  const u = uiOf(k), n = st.n, q = v => `« ${qual(k, v)} »`;
  if (n === 1) return `Une seule proposition notée sur cet axe : ${q(st.c)}.`;
  if (n === 2) return qual(k, st.lo) === qual(k, st.hi) ? `Deux propositions notées, toutes deux ${q(st.lo)}.` : `Deux propositions notées : l’une ${q(st.lo)}, l’autre ${q(st.hi)}.`;
  const phrases = [];
  if (AXES[k] && AXES[k].signed && u.poles[0]) {
    const [p0, p1] = u.poles.map(p => `« ${p} »`), fN = st.fNeg, fP = st.fPos, fM = 1 - fN - fP;
    const [fA, fB, pA, pB] = fN >= fP ? [fN, fP, p0, p1] : [fP, fN, p1, p0];
    let s;
    const autres = fB >= .1 ? "dans les deux sens" : `vers ${pA}`;
    if (fM >= .6) s = `La plupart sont neutres ou mixtes sur cet axe` + (fA >= .15 ? `, les autres vont ${autres}` : "");
    else if (fB >= .25) s = Math.abs(fA - fB) < .15 ? `Elles vont dans les deux sens, à parts presque égales : vers ${p0} et vers ${p1}` : `Elles vont dans les deux sens, plus souvent vers ${pA} que vers ${pB}`;
    else if (fM >= fA) s = `Beaucoup sont neutres ou mixtes, les autres vont ${fB >= .1 ? `surtout vers ${pA}` : `vers ${pA}`}`;
    else if (fA >= .9) s = `Presque toutes vont vers ${pA}`;
    else s = `${PROPORTION(fA).replace(/^./, c => c.toUpperCase())} vont vers ${pA}` + (fB >= .05 ? `, ${PROPORTION(fB)} vers ${pB}` : "") + (fM >= .15 ? `, les autres sont neutres` : "");
    phrases.push(s + ".");
  }
  const [lo, hi] = AXES[k].range, largeur = (Math.min(st.hi, hi) - Math.max(st.lo, lo)) / (hi - lo);
  const proches = largeur <= .1 ? "très proches les unes des autres" : largeur <= .25 ? "assez proches" : largeur <= .45 ? "assez variées" : "très variées";
  const part = state.stat === "mean" ? "Deux sur trois environ" : "Une sur deux";
  const a = qual(k, st.lo), b = qual(k, st.hi);
  phrases.push(a === b ? `${part} au moins se classe ${q(st.lo)} : elles sont ${proches}.` : `${part} se situe entre ${q(st.lo)} et ${q(st.hi)} : elles sont ${proches}.`);
  return phrases.join(" ");
}
const nbProps = n => `${n} proposition${n > 1 ? "s" : ""}`;
// Part des propositions d'un thème qui touchent à un axe, en une phrase.
const partAxe = (n, tot) => tot === 1 ? "La seule proposition de ce thème touche à cet axe." : n === tot ? `Les ${tot} propositions de ce thème touchent à cet axe.` : `${n} des ${tot} propositions de ce thème touche${n > 1 ? "nt" : ""} à cet axe.`;
function starTip(s) {
  const rows = [{ k: state.x, v: s.sx.c, range: [s.sx.lo, s.sx.hi], note: lecture(state.x, s.sx) },
    { k: state.y, v: s.sy.c, range: [s.sy.lo, s.sy.hi], note: lecture(state.y, s.sy) }];
  if (state.halo !== "n" && state.halo !== state.x && state.halo !== state.y) rows.push({ k: state.halo, v: s.halo });
  const few = s.n < 10 ? " C’est peu : la place de l’étoile peut encore bouger." : "";
  return { title: `${candName(s.c)} · ${themeFull(s.t)}`, rows, c: s.c,
    foot: `${nbProps(s.n)} sur ce thème.${few} Cliquer pour les voir une à une.` };
}

function renderCrumbs(zoomStar) {
  const c = $("crumbs"); c.replaceChildren();
  c.classList.toggle("crumbs-visite", !!VISITE);
  if (VISITE) return;
  const msg = document.createElement("span"); msg.className = "msg";
  if (!zoomStar) {
    const sansEffet = searchWords().length > 0 || visibleCandCount() <= 3;  // les étoiles des thèmes sont alors montrées d'office
    const simple = !state.etoilesThemes && !sansEffet;
    msg.textContent = simple
      ? (TOUCH ? "Chaque étoile à branches est un candidat. Touchez-la pour déplier ses thèmes et ouvrir sa fiche."
        : "Chaque étoile à branches est un candidat. Survolez-la : elle se déplie en étoiles rondes, une par thème. Cliquez pour sa fiche.")
      : TOUCH ? "Touchez une étoile pour la voir, touchez-la encore pour ouvrir ses propositions. Un doigt déplace, deux doigts pincent pour zoomer, double tap sur le fond pour zoomer."
      : "Cliquez une étoile ronde pour ouvrir ses propositions, l’étoile à branches d’un candidat pour sa fiche. Glissez pour vous déplacer, Ctrl + molette ou double-clic pour zoomer.";
    // Étoiles affichées : les candidats seuls (départ simple) ou aussi les thèmes de tous
    const vue = document.createElement("span"); vue.className = "vue-etoiles";
    const seg = document.createElement("span"); seg.className = "seg"; seg.setAttribute("role", "group"); seg.setAttribute("aria-label", "Étoiles affichées");
    for (const [val, txt, tt] of [[false, "Candidats", "Une étoile par candidat ; ses thèmes se déplient au survol"],
      [true, "+ thèmes", "Aussi les étoiles rondes des thèmes de tous les candidats"]]) {
      const bt = document.createElement("button"); bt.type = "button"; bt.textContent = txt; bt.title = tt;
      bt.setAttribute("aria-pressed", String(state.etoilesThemes === val));
      bt.addEventListener("click", () => { if (state.etoilesThemes === val) return; state.etoilesThemes = val; $("etoilesThemes").checked = val; render(); });
      seg.append(bt);
    }
    vue.append(seg);
    if (state.colorMode === "compare") bandeauComparaison(c);
    else if (sansEffet) c.append(msg); else c.append(vue, msg);
  } else {
    const back = document.createElement("button"); back.textContent = "← Vue d’ensemble";
    back.addEventListener("click", zoomOut);
    const b = document.createElement("b"); b.append(etoileEl(zoomStar.c), candName(zoomStar.c) + " · ", pictoEl(zoomStar.t, candColor(zoomStar.c)), themeName(zoomStar.t));
    msg.textContent = `Chaque point est une proposition (taille = importance) ; l’étoile est leur centre de gravité. Les points trop proches d’elle sont écartés autour (zoomez pour les voir à leur vraie place).` + (TOUCH ? " Touchez le fond pour remonter." : " Clic sur le fond pour remonter.");
    // Autres candidats sur ce thème (actif par défaut) et cadrage : sur l'étoile ou sur tout le thème.
    const lbl = document.createElement("label"); lbl.className = "toggle";
    const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = state.themeCompare;
    cb.addEventListener("change", () => { state.themeCompare = cb.checked; USER_CAM = false; PENDING = { from: CAM, p0: 1, p1: 1 }; render(); });
    lbl.append(cb, document.createTextNode(" Autres candidats sur ce thème"));
    const seg = document.createElement("span"); seg.className = "seg"; seg.setAttribute("role", "group"); seg.setAttribute("aria-label", "Cadrage");
    for (const [val, txt, tt] of [["cadree", "Vue cadrée", "Cadrer sur l’étoile ouverte et ses propositions"], ["theme", "Vue du thème", "Cadrer sur toutes les étoiles de ce thème"]]) {
      const bt = document.createElement("button"); bt.textContent = txt; bt.title = tt;
      bt.setAttribute("aria-pressed", String(state.themeCam === val)); bt.disabled = !state.themeCompare && val === "theme";
      bt.addEventListener("click", () => { state.themeCam = val; USER_CAM = false; animate(CAM, zoomCam(zoomStar), 1, 1, null, 450); renderCrumbs(zoomStar); });
      seg.append(bt);
    }
    c.append(back, b, lbl, seg, msg);
  }
  const ctl = document.createElement("span"); ctl.className = "zoomctl";
  if (TOUCH) {  // une colonne : le graphique occupe l'écran ; ce bouton rend le défilement de la page au doigt (sinon le doigt déplace la carte)
    const sb = document.createElement("button"); sb.type = "button"; sb.className = "scrollmode-btn";
    const sync = () => { const on = $("chart").classList.contains("scrollmode"); sb.setAttribute("aria-pressed", String(on)); sb.textContent = on ? "Carte figée" : "Page : défiler"; };
    sb.title = "Activer pour faire défiler la page en glissant sur le graphique (le zoom et le déplacement de la carte sont alors désactivés)";
    sb.addEventListener("click", () => { $("chart").classList.toggle("scrollmode"); sync(); });
    sync(); ctl.append(sb);
  }
  for (const [label, title, fn] of [["−", "Dézoomer", () => animate(CAM, zoomBy(1 / 1.6), 1, 1, null, 300)],
    ["+", "Zoomer", () => animate(CAM, zoomBy(1.6), 1, 1, null, 300)], ["Recadrer", "Revenir au cadrage initial", recentre]]) {
    const b = document.createElement("button"); b.textContent = label; b.title = title; b.setAttribute("aria-label", title);
    b.addEventListener("click", fn); ctl.append(b);
  }
  c.append(ctl);
}

// Comparaison en cours : qui est comparé (retirer d'un clic), en ajouter ou changer (assistant), les autres en gris, terminer.
function bandeauComparaison(c) {
  const box = document.createElement("span"); box.className = "cmp-bandeau";
  const t = document.createElement("b"); t.textContent = "Comparaison"; box.append(t);
  for (const id of state.compare) {
    const ch = document.createElement("span"); ch.className = "chip";
    const sw = document.createElement("span"); sw.className = "sw"; sw.style.background = candColor(id);
    const n = document.createElement("span"); n.textContent = candShort(id);
    const x = document.createElement("button"); x.type = "button"; x.className = "cmp-retirer"; x.textContent = "×";
    x.title = `Retirer ${candName(id)} de la comparaison`; x.setAttribute("aria-label", x.title);
    x.addEventListener("click", () => {
      const gris = autresEnGris();
      state.compare = state.compare.filter(k => k !== id); if (!gris) state.hiddenCands.add(id);
      if (!state.compare.length) finComparaison();
      if (state.selected && state.selected.cand === id) state.selected = null;
      render();
    });
    ch.append(sw, n, x); hoverable(ch, { c: id }); box.append(ch);
  }
  const plus = document.createElement("button"); plus.type = "button"; plus.className = "linkbtn";
  plus.textContent = state.compare.length < 2 ? "+ Ajouter un candidat" : state.compare.length < 3 ? "+ Ajouter" : "Changer";
  plus.addEventListener("click", () => ouvrirAccueil("comparer", { choisis: state.compare.slice(), garder: true }));
  const lbl = document.createElement("label"); lbl.className = "toggle";
  const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = autresEnGris();
  cb.addEventListener("change", () => {
    state.hiddenCands = cb.checked ? new Set([...DEPART.hiddenCands].filter(id => !state.compare.includes(id))) : new Set([...CANDS.keys()].filter(id => !state.compare.includes(id)));
    render();
  });
  lbl.append(cb, document.createTextNode(" Autres candidats en gris"));
  const fin = document.createElement("button"); fin.type = "button"; fin.textContent = "Terminer la comparaison";
  fin.addEventListener("click", () => { finComparaison(); render(); });
  box.append(plus, lbl, fin);
  c.append(box);
}
