"use strict";
// ---------- Sur la carte : une proposition ouverte reliée aux autres du même sujet ----------
// Réutiliser les points déjà visibles, y compris ceux écartés pour éviter les superpositions.
function voisinage() {
  const sel = state.selected;
  if (!D || !SCENE || !CAM || !sel?.prop || state.list) return null;
  const p = D.proposals.find(q => q.id === sel.prop);
  if (!p?.st) return null;
  const autres = propsDuSujet(p.st).filter(q => q.id !== p.id && CANDS.has(q.c) && !state.hiddenCands.has(q.c)
    && !state.hiddenThemes.has(q.t) && (state.scope === "all" || q.sel === "n8")
    && (!searchWords().length || matchesSearch(q, searchWords())));
  return { p, autres };
}
// Place sur la carte ; une seule note : dans la marge de l'axe manquant ; hors du cadre : ramenée au bord et signalée.
function placeDe(q, m) {
  const vx = AXES[state.x].get(q), vy = AXES[state.y].get(q), G = SCENE.G;
  if (vx == null && vy == null) return null;
  let x = vx == null ? null : m.sx(vx), y = vy == null ? null : m.sy(vy), bord = false;
  if (x != null) { const c = clamp(x, G.M.l + 6, G.M.l + G.PW - 6); bord = bord || c !== x; x = c; }
  if (y != null) { const c = clamp(y, G.M.t + 6, G.M.t + G.PH - 6); bord = bord || c !== y; y = c; }
  if (x == null) { const b = railMarques("y"); x = b.x + b.width / 2; }
  if (y == null) { const b = railMarques("x"); y = b.y + b.height / 2; }
  return { x, y, bord, marge: vx == null ? "y" : vy == null ? "x" : "" };
}
// Écarte les points superposés ; dans une marge, surtout le long de celle-ci.
const PAS_VOISINS = [];
for (let dx = -48; dx <= 48; dx += 3) for (let dy = -48; dy <= 48; dy += 3) PAS_VOISINS.push([dx, dy]);
const coutPlace = marge => ([dx, dy]) => marge === "x" ? Math.abs(dx) + 4 * Math.abs(dy) : marge === "y" ? 4 * Math.abs(dx) + Math.abs(dy) : Math.hypot(dx, dy);
const ORDRES_VOISINS = Object.fromEntries(["", "x", "y"].map(m => [m, [...PAS_VOISINS].sort((a, b) => coutPlace(m)(a) - coutPlace(m)(b))]));
function ecarterVoisin(pt, poses) {
  for (const [dx, dy] of ORDRES_VOISINS[pt.marge || ""]) {
    const x = pt.x + dx, y = pt.y + dy;
    if (poses.every(o => (x - o.x) ** 2 + (y - o.y) ** 2 >= (pt.r + o.r + .5) ** 2)) { pt.x = x; pt.y = y; break; }
  }
  poses.push(pt);
}
// Seules les réponses se relient : un arc, bombé vers le haut pour que les traits ne se confondent pas quand les points sont
// alignés dans une marge ; barré au bout : catégorie opposée. Sans question (même sujet seulement), les points suffisent.
function lierVoisin(couche, a, b, rel) {
  if (rel !== "meme" && rel !== "oppose") return;
  const long = Math.hypot(b.x - a.x, b.y - a.y) || 1;
  let nx = -(b.y - a.y) / long, ny = (b.x - a.x) / long;
  if (ny > 0) { nx = -nx; ny = -ny; }
  const h = Math.min(long * .34, 190), cx = (a.x + b.x) / 2 + nx * h, cy = (a.y + b.y) / 2 + ny * h;
  const t = Math.hypot(b.x - cx, b.y - cy) || 1, ux = (b.x - cx) / t, uy = (b.y - cy) / t;  // direction d'arrivée
  const x = b.x - ux * (b.r + 2.5), y = b.y - uy * (b.r + 2.5);
  el("path", { class: "sj-lien " + rel, d: `M${a.x} ${a.y}Q${cx} ${cy} ${x} ${y}` }, couche);
  if (rel === "oppose") el("line", { class: "sj-lien oppose barre", x1: x - uy * 6, y1: y + ux * 6, x2: x + uy * 6, y2: y - ux * 6 }, couche);
}
// Sujet à question : un trait au plus par candidat pour « même catégorie » et un pour « opposée », vers la mesure la plus
// proche par le sens, sinon la plus importante. Les autres points restent, sans trait. Sans question : aucun trait.
function traitsUtiles(p, pts) {
  if (!questionsDe(p.st)) return new Set();
  const rang = pt => [(p.px || []).includes(pt.q.id) ? 1 : 0, importance(pt.q) || 0], choisis = new Map();
  for (const pt of pts) {
    const rel = relation(p, pt.q);
    if (pt.q.c === p.c || rel !== "meme" && rel !== "oppose") continue;
    const cle = pt.q.c + "|" + rel, deja = choisis.get(cle);
    if (!deja || rang(pt)[0] > rang(deja)[0] || rang(pt)[0] === rang(deja)[0] && rang(pt)[1] > rang(deja)[1]) choisis.set(cle, pt);
  }
  return new Set(choisis.values());
}
function contexteSujet(q) {
  const selection = state.selected?.star?.split("|")[1];
  if (!selection || q.t === selection || !q.st || !state.selected.prop) return "";
  if (!propsDuSujet(q.st).some(p => p.id === state.selected.prop)) return "";
  return "Autre thème · " + (THEMES.get(q.t)?.label || themeName(q.t)) + " — Sujet commun · " + nomSujets([q.st]);
}
function creerPointVoisin(calque, q) {
  const g = el("g", { class: "sj-point", tabindex: "0", role: "button" }, calque), c = el("circle", {}, g);
  g.dataset.id = q.id;
  const bulle = (cx, cy) => showTip(cx, cy, { title: `${candName(q.c)} : ${maskText(q.title)}`, ancre: c,
    rows: [{ k: state.x, v: AXES[state.x].get(q) }, { k: state.y, v: AXES[state.y].get(q) }],
    paras: [contexteSujet(q), g.classList.contains("bord") && "Hors du cadre · ramenée au bord."].filter(Boolean), foot: "Cliquer pour la fiche." + PIED_ENSEMBLE });
  const ouvrir = e => toucherProposition(e, g, { key: q.c + "|" + q.t }, q);
  // Dessiné par-dessus une marge, le point en fait partie : le survoler la garde ouverte, comme ses propres marques.
  let marge = null;
  const dansMarge = () => ["x", "y"].find(a => {
    const b = railBox(a), x = +c.getAttribute("cx"), y = +c.getAttribute("cy");
    return x >= b.x && x <= b.x + b.width && y >= b.y && y <= b.y + b.height;
  });
  g.addEventListener("pointerenter", e => {
    if (e.pointerType === "touch") return;
    marge = dansMarge();
    if (marge) { clearTimeout(RAIL_CLOSE); openRail(marge); }
    hoverStar(q, q.id, g);
    bulle(e.clientX, e.clientY);
  });
  g.addEventListener("pointerleave", e => {
    if (e.pointerType === "touch") return;
    leaveTip(e); unhoverCand(e);
    if (marge) { clearTimeout(RAIL_CLOSE); RAIL_CLOSE = setTimeout(() => openRail(null), 250); marge = null; }
  });
  g.addEventListener("click", ouvrir);
  g.addEventListener("pointerdown", e => { if (e.pointerType !== "touch") e.stopPropagation(); });
  g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ouvrir(e); } });
  return g;
}
function pointVoisin(calque, deja, q, pt, classes) {
  const g = deja.get(q.id) || creerPointVoisin(calque, q);
  deja.delete(q.id);
  for (const nom of ["bord", "sans", "ouverte"]) g.classList.toggle(nom, classes.includes(nom));
  g.style.setProperty("--cand", candColor(q.c));
  g.setAttribute("aria-label", [`${candName(q.c)} : ${maskText(q.title) || q.id}`, contexteSujet(q)].filter(Boolean).join(". "));
  for (const c of g.children) { c.setAttribute("cx", pt.x); c.setAttribute("cy", pt.y); }  // le point et ses ondes
  g.lastElementChild.setAttribute("r", pt.r);
  if (classes.includes("ouverte") || g._repere && !ENSEMBLE) marquerOuverte(g, classes.includes("ouverte"), !!ENSEMBLE);
  return g;
}
// Appelé à chaque mouvement de la carte, ouverture d'une marge comprise : les points gardent leur élément, pour ne perdre ni
// le survol ni le focus en route.
function dessinerVoisinage() {
  const svg = $("chart"), v = voisinage();
  let calque = svg.querySelector(".sj-calque");
  if (!v) { calque?.remove(); return; }
  if (!calque) { calque = el("g", { class: "sj-calque" }, svg); el("g", {}, calque); }
  else if (svg.lastElementChild !== calque) svg.append(calque);  // au-dessus des marges
  const m = mapper(CAM, SCENE.G), traits = calque.firstChild;
  traits.replaceChildren();
  const deja = new Map([...calque.querySelectorAll(".sj-point")].map(g => [g.dataset.id, g]));
  const places = new Map(), poses = [];
  const { M, PW, PH } = SCENE.G;
  for (const { q, x, y } of SCENE.props) {
    if (x >= M.l && x <= M.l + PW && y >= M.t && y <= M.t + PH) places.set(q.p.id, { x, y, r: q.r });
  }
  for (const { q, px, py } of SCENE.railProps) if (px != null) places.set(q.p.id, { x: px, y: py, r: 6 });
  const ancre = places.get(v.p.id) || placeDe(v.p, m);
  if (ancre) { ancre.r = 9; poses.push(ancre); }
  const pts = v.autres.map(q => ({ q, r: rayonPoint(q), ...(places.get(q.id) || placeDe(q, m)) })).filter(pt => pt.x != null);
  for (const [id, pt] of places) if (id !== v.p.id) poses.push(pt);
  for (const pt of [...pts].sort((a, b) => b.r - a.r)) if (!places.has(pt.q.id)) ecarterVoisin(pt, poses);
  const fixe = SCENE.ancreSurvol;
  if (fixe && calque.contains(fixe.g)) {
    const id = fixe.g.dataset.id;
    const pt = id === v.p.id ? ancre : pts.find(e => e.q.id === id);
    if (pt) { pt.x = fixe.x; pt.y = fixe.y; }
  }
  const lies = traitsUtiles(v.p, pts);
  for (const pt of pts) {
    const rel = relation(v.p, pt.q);
    if (ancre && lies.has(pt)) lierVoisin(traits, ancre, pt, rel);
    if (!places.has(pt.q.id)) pointVoisin(calque, deja, pt.q, pt, [pt.bord && "bord", rel === "sans" && "sans"]);
  }
  if (ancre && !places.has(v.p.id)) {
    const g = pointVoisin(calque, deja, v.p, ancre, ["ouverte"]);
    if (calque.lastElementChild !== g) calque.append(g);  // la proposition ouverte reste au-dessus
  }
  for (const g of deja.values()) g.remove();
  relierVoisin();
}
// Les propositions ajoutées par comparaison n’ont pas de branche dans la scène de base.
function relierVoisin() {
  const calque = $("chart").querySelector(".sj-calque");
  if (!calque) return;
  calque.querySelector(".sj-trajet")?.remove();
  if (!HL.prop || !SCENE) return;
  const point = calque.querySelector('.sj-point[data-id="' + CSS.escape(HL.prop) + '"]')?.lastElementChild;
  if (!point) return;
  const theme = [...SCENE.stars, ...SCENE.rails].find(e => e.s.c === HL.c && e.s.t === HL.t);
  if (theme?.px == null) return;
  el("line", { class: "sj-trajet", stroke: candColor(HL.c), x1: point.getAttribute("cx"), y1: point.getAttribute("cy"),
    x2: theme.px, y2: theme.py }, calque.firstChild);
}
