"use strict";
// ---------- Infobulle ----------
function miniBar(k, v, range) {
  const ax = AXES[k], [lo, hi] = ax.range, pct = x => clamp((x - lo) / (hi - lo) * 100, 0, 100);
  const bar = document.createElement("div"); bar.className = "mb"; bar.style.background = gradientCss(k);
  if (range && range[0] != null) { const r = document.createElement("span"); r.className = "mb-r"; r.style.left = pct(range[0]) + "%"; r.style.width = Math.max(pct(range[1]) - pct(range[0]), 2) + "%"; bar.append(r); }
  if (v != null) { const d = document.createElement("span"); d.className = "mb-d"; d.style.left = pct(v) + "%"; bar.append(d); }
  return bar;
}
const leaveTip = e => { if (e.pointerType !== "touch") hideTip(); };  // au doigt, l'infobulle reste jusqu'au toucher suivant
let POINT_APERCU = null;
let GESTE_FERME = false;  // ce toucher a refermé un aperçu ou une marge ouverte (le clic sur le fond qui suit ne remonte pas)
document.addEventListener("pointerdown", e => {
  LAST_TYPE = e.pointerType || "mouse";
  GESTE_FERME = LAST_TYPE === "touch" && !!(SCENE?.railOpen || POINT_APERCU);
  if (LAST_TYPE !== "touch") return;
  DOIGT = true;
  if (POINT_APERCU && (POINT_APERCU.contains(e.target) || $("tooltip").contains(e.target))) return;
  hideTip();
}, true);
// Doigt posé : aucune infobulle tant qu'il n'est pas relevé (un glisser, pour défiler ou déplacer la carte, n'en ouvre pas) ;
// le toucher, lui, l'ouvre au relâchement (clic).
let DOIGT = false;
for (const type of ["pointerup", "pointercancel"]) document.addEventListener(type, e => { if (e.pointerType === "touch") DOIGT = false; }, true);
document.addEventListener("keydown", () => { LAST_TYPE = "key"; }, true);
let TIP_FIXED = null, TIP_RAIL = null, TIP_ANCRE = null;
function showTip(x, y, tip) {
  if (DOIGT || surseoir()) return;
  const t = $("tooltip");
  if (POINT_APERCU) hideTip();

  if (tip.fixedRail && TIP_FIXED === tip && t.style.display === "block") return;  // l'aide de la marge ne suit pas le pointeur
  // Sur une marque (tip.ancre), la bulle se pose d'après la marque, pas d'après le pointeur, et n'en bouge plus tant qu'on
  // la survole : en suivant la souris au-dessus d'une étoile, elle sautait d'un côté à l'autre.
  const m = tip.ancre && LAST_TYPE !== "touch" ? tip.ancre.getBoundingClientRect() : null;
  if (m) {
    x = m.left + m.width / 2; y = m.top + m.height / 2;
    if (TIP_ANCRE && TIP_ANCRE.el === tip.ancre && t.style.display === "block" && Math.hypot(x - TIP_ANCRE.x, y - TIP_ANCRE.y) < 4) return;
  }
  TIP_ANCRE = m && { el: tip.ancre, x, y };
  TIP_FIXED = tip.fixedRail ? tip : null;
  TIP_RAIL = tip.outsideRail || tip.fixedRail || null;
  t.replaceChildren();
  const h = document.createElement("div"); h.className = "tt-title"; h.textContent = tip.title || ""; t.append(h);
  if (tip.rows && tip.rows.length) {
    const grid = document.createElement("div"); grid.className = "tt-grid";
    const vus = new Set();  // l'importance peut être aussi l'un des axes affichés : une ligne par axe
    for (const r of tip.rows) {
      if (vus.has(r.k)) continue;
      vus.add(r.k);
      const name = document.createElement("span"); name.className = "tt-k"; name.textContent = uiOf(r.k).title;
      const q = document.createElement("strong"); q.textContent = r.v == null ? (r.vide || "sans rapport") : qual(r.k, r.v);
      if (r.v == null) q.className = "tt-na";
      const bar = miniBar(r.k, r.v, r.range); if (r.v == null) bar.classList.add("mb-na");
      grid.append(name, bar, q);
      if (r.note) { const nt = document.createElement("div"); nt.className = "tt-note"; nt.textContent = r.note; grid.append(nt); }
    }
    t.append(grid);
  }
  for (const txt of tip.paras || []) { const d = document.createElement("p"); d.className = "tt-para"; d.textContent = txt; t.append(d); }
  if (tip.foot) { const f = document.createElement("div"); f.className = "tt-foot"; f.textContent = LAST_TYPE === "touch" ? tip.foot.replace("Cliquer", "Touchez") : tip.foot; t.append(f); }
  if (tip.ouvrir) {
    POINT_APERCU = tip.ancre;
    POINT_APERCU.classList.add("en-apercu");
    t.classList.add("apercu-point");
    const lire = bouton("Voir la fiche →", tip.ouvrir, "sj-btn");
    h.prepend(etoileEl(tip.c));
    h.append(lire);
  }
  t.style.display = "block";
  const w = t.offsetWidth, hh = t.offsetHeight;
  const place = cands => placeTip(t, cands, w, hh, tip, x, y);
  const railAxis = tip.outsideRail || tip.fixedRail;
  if (railAxis && SCENE) {  // toujours hors de la bande : au-dessus en horizontal, sur le côté libre en vertical
    const b = railBoxCible(railAxis), svg = $("chart"), p1 = svg.createSVGPoint(), p2 = svg.createSVGPoint();
    p1.x = b.x; p1.y = b.y; p2.x = b.x + b.width; p2.y = b.y + b.height;
    const a = p1.matrixTransform(svg.getScreenCTM()), z = p2.matrixTransform(svg.getScreenCTM());
    const box = { l: Math.min(a.x, z.x), r: Math.max(a.x, z.x), t: Math.min(a.y, z.y), b: Math.max(a.y, z.y) };
    if (railAxis === "x") {
      const cx = tip.fixedRail && !m ? (box.l + box.r) / 2 : x, above = box.t - hh - 8, top = above >= 8 ? above : box.b + 8;
      place([[cx - w / 2, top], [x + 12, top], [x - w - 12, top]]);
      return;
    }
    const cy = tip.fixedRail && !m ? (box.t + box.b) / 2 : y, left = box.l - w - 8, right = box.r + 8;
    // à gauche si possible, sinon à droite de la marge
    const side = left >= 8 ? left : right + w <= innerWidth - 8 ? right : null;
    if (side != null) { place([[side, cy - hh / 2], [side, cy + 12], [side, cy - hh - 12]]); return; }
    // petit écran : aucun côté assez large ; au-dessus de la marge, ou en dessous à défaut
    const above = box.t - hh - 8;
    place([[(box.l + box.r) / 2 - w / 2, above >= 8 ? above : box.b + 8]]);
    return;
  }
  if (LAST_TYPE === "touch") {  // au-dessus du doigt, centrée : la main ne la cache pas
    const above = [x - w / 2, y - hh - 28], below = [x - w / 2, y + 34];
    place([...(y - hh - 28 >= 8 ? [above, below] : [below, above]), [x - w - 24, y - hh / 2], [x + 24, y - hh / 2]]);
    return;
  }
  if (m) {  // à côté de la marque, sans la recouvrir
    const dessous = m.bottom + 4, dessus = m.top - hh - 4;
    const d = [[m.right + 4, dessous], [m.right + 4, dessus]], g = [[m.left - w - 4, dessous], [m.left - w - 4, dessus]];
    place(m.right + 4 + w > innerWidth - 8 ? [...g, ...d] : [...d, ...g]);
    return;
  }
  // À droite du curseur s'il y a la place ; sinon à gauche (fiche de détail, bord droit de l'écran). Dessous, sinon dessus.
  const gauche = tip.gauche || x + 14 + w > innerWidth - 8;
  const g = [[x - w - 14, y + 14], [x - w - 14, y - hh - 14]], d = [[x + 14, y + 14], [x + 14, y - hh - 14]];
  place(tip.gauche ? g : gauche ? [...g, ...d] : [...d, ...g]);
}
// Pose l'infobulle à la première position proposée qui ne recouvre ni le centre de son candidat ni le pointeur ;
// à défaut, à celle qui en recouvre le moins.
function placeTip(t, cands, w, hh, tip, x, y) {
  const maxX = Math.max(8, innerWidth - w - 8), maxY = Math.max(8, innerHeight - hh - 8), obst = [];
  const C = tip.c && SCENE && SCENE.centres.find(C => C.ctr.c === tip.c);
  if (C) {
    const r = C.g.getBoundingClientRect();
    if (r.width) obst.push({ l: r.left - 6, r: r.right + 6, t: r.top - 6, b: r.bottom + 6, k: 1 });
  }
  if (!tip.fixedRail) obst.push({ l: x - 4, r: x + 4, t: y - 4, b: y + 4, k: 50 });  // ne pas cacher l'élément visé
  for (const [elem, k] of [[tip.ancre, 50], [tip.eviter, 1]]) {  // la marque survolée et son nom
    const r = elem && elem.getBoundingClientRect();
    if (r && r.width) obst.push({ l: r.left - 2, r: r.right + 2, t: r.top - 2, b: r.bottom + 2, k });
  }
  let best = null, bestA = Infinity;
  for (const [l0, t0] of cands) {
    const l = clamp(l0, 8, maxX), tp = clamp(t0, 8, maxY);
    const a = obst.reduce((s, o) => s + o.k * Math.max(0, Math.min(l + w, o.r) - Math.max(l, o.l)) * Math.max(0, Math.min(tp + hh, o.b) - Math.max(tp, o.t)), 0);
    if (a < bestA) { best = [l, tp]; bestA = a; if (!a) break; }
  }
  t.style.left = best[0] + "px"; t.style.top = best[1] + "px";
}
function hideTip() {
  TIP_FIXED = null; TIP_RAIL = null; TIP_ANCRE = null;
  const t = $("tooltip");
  if (POINT_APERCU) {
    POINT_APERCU.classList.remove("en-apercu");
    POINT_APERCU = null;
    t.classList.remove("apercu-point");
    t.replaceChildren();
  }
  t.style.display = "none";
}
// Au doigt, la première tape laisse la sélection et la caméra intactes.
function toucherProposition(e, g, s, p) {
  e?.stopPropagation();
  if (e?.type === "click" && DRAGGED && g.closest("#chart") && (LAST_TYPE === "touch" || !g.classList.contains("sj-point"))) return;
  const tactile = LAST_TYPE === "touch" && !VISITE;
  const ouvrir = () => { hideTip(); goToProp(s, p, tactile); };
  // En mode Explication, la première tape a déjà ouvert l’aide du point.
  if (!tactile || AIDE || POINT_APERCU === g) return ouvrir();
  const r = g.getBoundingClientRect();
  const resume = maskText(resumeAffiche(p) ? p.desc : p.title);
  showTip(r.left + r.width / 2, r.top + r.height / 2, {
    title: candName(p.c), c: p.c, ancre: g, paras: [resume], ouvrir
  });
}
window.addEventListener("scroll", () => { if (POINT_APERCU) hideTip(); }, { passive: true });
window.addEventListener("resize", () => { if (POINT_APERCU) hideTip(); });
