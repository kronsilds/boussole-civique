"use strict";
// ---------- Étiquettes ----------
// Une seule passe place tous les noms affichés : noms des candidats (pastilles), des étoiles des thèmes (survol d'un
// candidat ou d'un thème, thème ouvert, « Tous les noms », trois candidats au plus) et des étoiles en marge. Chaque nom
// essaie des places autour de son étoile, des plus proches aux plus lointaines (alors avec un trait de rappel), et prend la
// première qui ne couvre ni un nom déjà posé ni une étoile visible, reste dans sa zone (le graphique ; pour une marge, la
// marge et le bord du graphique) et ne se trouve pas plus près d'une autre étoile que de la sienne. À défaut, la moins
// gênante ; un nom qui couvrirait un autre nom ou sortirait de sa zone est caché, sauf ceux des candidats et du thème
// ouvert. Ordre : noms des candidats, du thème ouvert, survolés, puis les autres ; les plus entourés d'abord ; les noms
// estompés en dernier (ils ne gênent personne). La place de l'image précédente est reprise si elle reste libre : pas de nom
// qui saute pendant un zoom. Grille d'occupation : quelques dixièmes de milliseconde par image.
const DIRS_NOM = [[1, 0], [-1, 0], [.71, -.71], [.71, .71], [-.71, -.71], [-.71, .71], [0, -1], [0, 1]];
let MESURE_CTX = null, MESURE_FAMILLE = null;
const MESURES = new Map();
function largeurTexte(txt, taille, graisse) {
  const cle = taille + "|" + graisse + "|" + txt;
  let w = MESURES.get(cle);
  if (w == null) {  // canvas : mesurer ne force aucun recalcul de la page
    if (!MESURE_CTX) { MESURE_CTX = document.createElement("canvas").getContext("2d"); MESURE_FAMILLE = getComputedStyle($("chart")).fontFamily; }
    MESURE_CTX.font = `${graisse} ${taille}px ${MESURE_FAMILLE}`;
    w = MESURE_CTX.measureText(txt).width;
    if (MESURES.size > 5000) MESURES.clear();
    MESURES.set(cle, w);
  }
  return w;
}
// Places autour d'une étoile : huit directions, quatre distances (la boîte touche le point visé par son bord ou son milieu).
function essaisAutour(E) {
  const out = [], { x, y, rg, w, h } = E;
  const distances = [rg + 2, rg + 12, rg + 24, rg + 40];
  if (SCENE.compact) distances.push(rg + 58, rg + 78, rg + 98);
  for (const d of distances) for (const [dx, dy] of DIRS_NOM) {
    const ax = x + dx * d, ay = y + dy * d;
    const x0 = ax + (dx > .3 ? 0 : dx < -.3 ? -w : -w / 2), y0 = ay + (dy > .3 ? 0 : dy < -.3 ? -h : -h / 2);
    out.push({ b: [x0, y0, x0 + w, y0 + h], d, cout: 4 * (d - rg) });
  }
  // Sur téléphone, huit directions ne suffisent pas toujours. Essayer aussi des emplacements
  // alignés sur les bords, reliés au point réel par le même trait de rappel.
  if (E.mobile) {
    const [g, t, d, b] = E.zone;
    for (let haut = t; haut + h <= b; haut += 9) {
      for (const gauche of [g, d - w, clamp(x - w / 2, g, d - w)]) {
        const distance = Math.hypot(x - clamp(x, gauche, gauche + w), y - clamp(y, haut, haut + h));
        if (distance < rg) continue;
        out.push({ b: [gauche, haut, gauche + w, haut + h], d: distance, cout: distance * 4 + 30 });
      }
    }
  }
  return out;
}
// Places d'un nom d'étoile en marge : au-dessus (ou au-dessous, marge ouverte) dans la marge du bas, décalé de dx ; à
// droite (à gauche à défaut) dans celle de gauche, décalé de dy.
function essaisMarge(it, open) {
  return E => {
    const out = [], w = E.w, px = E.x, py = E.y;
    if (it.onX) {
      for (let k = 0; k < 8; k++) for (let dx = 0; dx <= 96; dx += 8) for (const sg of dx ? [1, -1] : [1]) {
        out.push({ dx: sg * dx, dy: -12 - 13 * k, cout: dx + 26 * k });
        if (open && k < 4) out.push({ dx: sg * dx, dy: 20 + 13 * k, cout: dx + 26 * k + 18 });
      }
    } else for (let k = 0; k <= 8; k++) for (const sg of k ? [1, -1] : [1]) for (const right of [true, false])
      out.push({ right, dy: 4 + sg * 13 * k, cout: 13 * k + (right ? 0 : 20) });
    out.sort((a, c) => a.cout - c.cout);
    for (const c of out) c.b = it.onX ? [px + c.dx - w / 2, py + c.dy - 10, px + c.dx + w / 2, py + c.dy + 3]
      : c.right ? [px + 12, py + c.dy - 10, px + 12 + w, py + c.dy + 3] : [px - 12 - w, py + c.dy - 10, px - 12, py + c.dy + 3];
    return out;
  };
}
function placerEtiquettes() {
  const S = SCENE; if (!S || !CAM || state.list || !S.rails) return;
  textesMarges();
  const G = S.G, zoneGraphe = [G.M.l + 2, G.M.t + 2, G.M.l + G.PW - 2, G.M.t + G.PH - 2];
  const RB = S.simple ? 12.5 : 11, rT = state.pictos ? 10 : 6;
  const cl = (g, c) => g.classList.contains(c);
  const estompe = g => cl(g, "dim") || (cl(g, "dimz") && !cl(g, "hl"));
  const survolee = s => HL.star && HL.sur === s.key;
  const deplie = g => !S.simple || cl(g, "hl") || cl(g, "montre") || cl(g, "sel-c");
  // Grille : obstacles (étoiles visibles) et noms posés, dans les cases qu'ils touchent.
  const CASE = 40, nc = Math.ceil(G.W / CASE) + 2, nr = Math.ceil(G.H / CASE) + 2, grilleO = new Array(nc * nr), grilleN = new Array(nc * nr);
  let tampon = 0;
  const cases = (b, f) => {
    const x0 = clamp(Math.floor(b[0] / CASE), 0, nc - 1), x1 = clamp(Math.floor(b[2] / CASE), 0, nc - 1);
    const y0 = clamp(Math.floor(b[1] / CASE), 0, nr - 1), y1 = clamp(Math.floor(b[3] / CASE), 0, nr - 1);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) f(y * nc + x);
  };
  const ajouter = (grille, o) => cases(o.b, i => (grille[i] || (grille[i] = [])).push(o));
  const parcourir = (grille, b, f) => { tampon++; cases(b, i => { const l = grille[i]; if (l) for (const o of l) if (o.vu !== tampon) { o.vu = tampon; f(o); } }); };
  const obstacle = (cle, x, y, r, amb) => ajouter(grilleO, { cle, x, y, b: [x - r, y - r, x + r, y + r], amb, vu: 0 });
  for (const C of S.centres) if (C.x != null && !estompe(C.g)) obstacle("c:" + C.ctr.c, C.x, C.y, RB * .8, "c");
  for (const st of S.stars) if (st.px != null && deplie(st.g) && !estompe(st.g)) obstacle(st.s.key, st.px, st.py, rT, "t");
  for (const it of S.rails) if (it.px != null && !estompe(it.g)) obstacle(it.s.key, it.px, it.py, rT, "t");
  for (const e of S.props) if (e.x != null && !estompe(e.g)) obstacle("p", e.x, e.y, e.q.r || 5, null);
  for (const e of S.railProps) if (e.px != null && !estompe(e.g)) obstacle("p", e.px, e.py, 4, null);
  for (const b of S.reperes || []) ajouter(grilleO, { cle: "r", b, vu: 0 });
  // Noms à placer.
  const etiq = [];
  for (const C of S.centres) {
    if (C.x == null) continue;
    const taille = S.simple || cl(C.g, "sel") ? 13 : 12;
    const mobile = TOUCH && UNE_COLONNE.matches && !VISITE;
    if (mobile) {
      const hors = C.x < zoneGraphe[0] || C.x > zoneGraphe[2] || C.y < zoneGraphe[1] || C.y > zoneGraphe[3];
      C.lg.style.display = hors ? "none" : "";
      if (hors) continue;
    }
    etiq.push({ cle: "c:" + C.ctr.c, amb: "c", prio: mobile && cl(C.g, "sel") ? 4 : 3, actif: !estompe(C.g), force: !mobile || cl(C.g, "sel"), mobile, x: C.x, y: C.y, rg: RB,
      w: largeurTexte(C.txt.textContent, taille, 700) + 12, h: S.compact ? 24 : S.simple ? 19 : 18, zone: zoneGraphe, essais: essaisAutour,
      cacher: () => { C.lg.style.display = "none"; },
      poser: (c, E) => {
        const b = c.b;
        setA(C.txt, { x: (b[0] - C.x + 6).toFixed(1), y: (b[3] - C.y - (S.compact ? 8 : 5.5)).toFixed(1), "text-anchor": "start" });
        setA(C.pill, { x: (b[0] - C.x).toFixed(1), y: (b[1] - C.y).toFixed(1), width: E.w.toFixed(1), height: E.h });
        trait(C.lead, c.d > RB + 3, C.x, C.y, b, RB * .75);
      } });
  }
  for (const st of S.stars) {
    const tl = st.g._tl, montre = st.px != null && (cl(tl, "show") || cl(tl, "hlshow")) && deplie(st.g);
    if (!montre) { tl.classList.add("cache"); if (st.g._lead) trait(st.g._lead, false); continue; }
    const ouverte = S.zoomStar && S.zoomStar.key === st.s.key;
    etiq.push({ cle: st.s.key, amb: "t", prio: ouverte || survolee(st.s) ? 2.5 : cl(tl, "hlshow") ? 2 : 1, actif: !estompe(st.g), force: ouverte || survolee(st.s),
      x: st.px, y: st.py, rg: rT, w: largeurTexte(tl.textContent, 11, 600) + 4, h: 15, zone: zoneGraphe, essais: essaisAutour,
      poser: (c, E) => {
        const b = c.b;
        st.g._lg.setAttribute("transform", `translate(${E.x.toFixed(1)},${E.y.toFixed(1)})`);
        setA(tl, { x: (b[0] - E.x + 2).toFixed(1), y: (b[3] - E.y - 4).toFixed(1) });
        tl.classList.remove("cache");
        trait(st.g._lead || (st.g._lead = el("line", { class: "lead-tl", visibility: "hidden" }, st.g._lg)), c.d > rT + 6, E.x, E.y, b, rT);
      },
      cacher: () => { tl.classList.add("cache"); if (st.g._lead) trait(st.g._lead, false); } });
  }
  for (const it of S.rails) {
    if (it.px == null || !cl(it.tl, "hlshow")) continue;
    const axis = it.onX ? "x" : "y", open = S.railOpen === axis, b = railMarques(axis);
    const zone = open ? [b.x + 2, b.y + 1, b.x + b.width - 2, b.y + b.height - 1]
      : it.onX ? [b.x + 2, G.M.t + 1, b.x + b.width - 2, b.y + b.height - 1] : [b.x + 2, b.y + 1, b.x + b.width + 168, b.y + b.height - 1];
    etiq.push({ cle: it.s.key, amb: "t", prio: survolee(it.s) ? 2.5 : 2, actif: !estompe(it.g), force: survolee(it.s), x: it.px, y: it.py, rg: 9,
      w: largeurTexte(it.tl.textContent, 10, 600) + 4, h: 13, zone, essais: essaisMarge(it, open),
      poser: c => {
        const tl = it.tl; tl.style.fontSize = "10px"; tl.classList.remove("cache");
        if (it.onX) {
          setA(tl, { x: c.dx, y: c.dy, "text-anchor": "middle" });
          const y2 = c.dy < 0 ? c.dy + 2 : c.dy - 10;
          setA(it.labelLead, { x1: 0, y1: 0, x2: c.dx, y2, visibility: Math.hypot(c.dx, y2) > 12 ? "visible" : "hidden" });
        } else {
          setA(tl, { x: c.right ? 12 : -12, y: c.dy, "text-anchor": c.right ? "start" : "end" });
          setA(it.labelLead, { x1: 0, y1: 0, x2: c.right ? 10 : -10, y2: c.dy - 4, visibility: Math.abs(c.dy - 4) > 6 ? "visible" : "hidden" });
        }
      },
      cacher: () => { it.tl.classList.add("cache"); it.labelLead.setAttribute("visibility", "hidden"); } });
  }
  // Ordre : actifs, priorité, les plus entourés (étoiles visibles proches), du haut vers le bas.
  for (const E of etiq) { let n = 0; parcourir(grilleO, [E.x - 110, E.y - 36, E.x + 110, E.y + 36], () => { n++; }); E.voisins = n; }
  etiq.sort((a, b) => (b.actif - a.actif) || (b.prio - a.prio) || (b.voisins - a.voisins) || (a.y - b.y));
  const aire = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const loin = (X, Y, b) => Math.hypot(X - clamp(X, b[0], b[2]), Y - clamp(Y, b[1], b[3]));
  const mem = S.memEtiq || (S.memEtiq = new Map());
  for (const E of etiq) {
    const essais = E.essais(E), z = E.zone, prec = mem.get(E.cle);
    const ordre = prec != null && prec < essais.length ? [prec, ...essais.keys()] : essais.keys();
    const strict = !E.force && (E.actif || E.mobile);  // ne peut ni couvrir un autre nom ni sortir de sa zone : de telles places sont écartées d'emblée
    let best = null;
    for (const k of ordre) {
      const c = essais[k], b = c.b;
      const debord = (Math.max(0, z[0] - b[0]) + Math.max(0, b[2] - z[2])) * E.h + (Math.max(0, z[1] - b[1]) + Math.max(0, b[3] - z[3])) * E.w;
      if ((strict || E.mobile) && debord > 0) continue;
      let chev = 0;
      parcourir(grilleN, b, o => { chev += aire(b, o.b); });
      if (strict && chev > 0) continue;
      let gene = 3 * debord + (chev ? (E.mobile ? 3000 : 600) + 3 * chev : 0);  // couvrir un autre nom coûte toujours plus que tout le reste
      parcourir(grilleO, b, o => { if (o.cle !== E.cle) gene += 2 * aire(b, o.b); });
      if (best && gene + c.cout >= best.cout) continue;
      // nom ambigu : une autre étoile de même sorte (candidat, ou thème) est aussi près de lui que la sienne
      const soi = loin(E.x, E.y, b);
      parcourir(grilleO, [b[0] - soi - 3, b[1] - soi - 3, b[2] + soi + 3, b[3] + soi + 3], o => { if (o.amb === E.amb && o.cle !== E.cle && loin(o.x, o.y, b) < soi + 3) gene += 120; });
      if (gene === 0 && (!E.mobile || k === prec || c.cout < 170)) { best = { c, k, cout: 0 }; break; }  // première place libre, dans l'ordre de préférence
      const cout = gene + c.cout;
      if (!best || cout < best.cout) best = { c, k, cout };
    }
    if (!best) { if (E.cacher) E.cacher(); mem.delete(E.cle); continue; }
    mem.set(E.cle, best.k);
    E.poser(best.c, E);
    ajouter(grilleN, { cle: E.cle, b: best.c.b, vu: 0 });
  }
}
// Trait de rappel d'un nom écarté : du bord de l'étoile (rayon r) au point du nom le plus proche, en coordonnées du groupe.
function trait(line, vis, x, y, b, r) {
  if (vis) {
    const nx = clamp(x, b[0], b[2]) - x, ny = clamp(y, b[1], b[3]) - y, n = Math.hypot(nx, ny) || 1;
    setA(line, { x1: (nx / n * r).toFixed(1), y1: (ny / n * r).toFixed(1), x2: nx.toFixed(1), y2: ny.toFixed(1) });
  }
  if (line._vis !== vis) { line._vis = vis; line.setAttribute("visibility", vis ? "visible" : "hidden"); }
}

// Écarte seulement le dessin des éléments qui se chevauchent. Leurs coordonnées réelles restent dans x0/y0 : un trait
// pointillé les relie au glyphe déplacé. Même fonction pour le graphique et les marges (accesseurs et bornes en options).
// Méthode, recalculée à chaque image (zoom, déplacement) :
//  1. relaxation : chaque paire trop proche est écartée, la plus lourde (options.masse : nombre de propositions)
//     bougeant moins ; un ressort (options.ressort, 0 dans les marges) ramène chaque glyphe vers sa place, fort au début
//     puis relâché : on ne déplace que le nécessaire. Distance à sa place limitée à « max », élargie dans un amas trop
//     dense pour y tenir (options.elargir) ;
//  2. décroisement : deux glyphes dont les traits se croisent échangent leurs places (traits plus courts, aucun
//     nouveau chevauchement puisque l'ensemble des places ne change pas) ;
//  3. mémoire (options.memoire et options.cle) : l'image suivante repart de ces décalages, en quelques tours, au lieu
//     de tout recalculer : pas de glyphes qui sautent pendant un zoom. Elle disparaît avec la scène (nouveau rendu).
// Grille de cases de côté « pas » dans des tableaux typés (pas de chaînes ni de Map) : quelques millisecondes pour
// plusieurs centaines d'éléments. Banc d'essai (2026-11-21) : docs/suivi, entrée « écartement des étoiles ».
function ecarterEtoiles(items, m, G, options = {}) {
  const petit = G.PW < 500, marge = options.marge ?? (TOUCH ? 17 : 12);
  const pas = options.pas ?? (TOUCH ? (petit ? 26 : 31) : (petit ? 20 : 23));
  const max = options.max ?? (petit ? 80 : TOUCH ? 54 : 46), tours = options.tours ?? (petit ? 60 : 40);
  const rect = options.rect || { l: G.M.l + marge, r: G.M.l + G.PW - marge, t: G.M.t + marge, b: G.M.t + G.PH - marge };
  const getX = options.x || (item => m.sx(item.s.sx.c)), getY = options.y || (item => m.sy(item.s.sy.c));
  const n = items.length;
  const X = new Float64Array(n), Y = new Float64Array(n), TX = new Float64Array(n), TY = new Float64Array(n);
  const OX = new Float64Array(n), OY = new Float64Array(n), IM = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const item = items[i];
    X[i] = TX[i] = getX(item); Y[i] = TY[i] = getY(item);
    OX[i] = options.originX ? options.originX(item) : X[i]; OY[i] = options.originY ? options.originY(item) : Y[i];
    IM[i] = options.masse ? 1 / (1 + Math.sqrt(Math.min(options.masse(item), 50)) / 3) : 1;  // inverse de la masse
  }
  // Mémoire (optionnelle) : chaque glyphe repart du décalage qu'il avait à l'image précédente (zoom, déplacement,
  // ouverture d'une marge). Sans elle, de petits changements de caméra font basculer des glyphes d'un côté à l'autre.
  const mem = options.memoire, cle = options.cle;
  let repris = 0;
  if (mem && cle) for (let i = 0; i < n; i++) {
    const e = mem.get(cle(items[i])); if (!e) continue;
    X[i] = TX[i] + e[0]; Y[i] = TY[i] + e[1]; repris++;
  }
  const chaud = repris > n * .8;
  // Grille : cases triées par comptage (tête de case + suivant), reconstruite à chaque tour.
  const x0g = rect.l - pas, y0g = rect.t - pas;
  const nc = Math.max(1, Math.ceil((rect.r - rect.l) / pas) + 3), nr = Math.max(1, Math.ceil((rect.b - rect.t) / pas) + 3);
  const tete = new Int32Array(nc * nr), suivant = new Int32Array(n), caseDe = new Int32Array(n);
  const grille = (PX = X, PY = Y) => {
    tete.fill(-1);
    for (let i = n - 1; i >= 0; i--) {
      const cx = clamp(Math.floor((PX[i] - x0g) / pas), 0, nc - 1), cy = clamp(Math.floor((PY[i] - y0g) / pas), 0, nr - 1);
      const c = cy * nc + cx; caseDe[i] = c; suivant[i] = tete[c]; tete[c] = i;
    }
  };
  // Parcourt chaque paire voisine (i < j) une fois, à « r » cases autour de celle de i.
  const voisins = (i, f, r = 1) => {
    const c = caseDe[i], cx = c % nc, cy = (c - cx) / nc;
    for (let vy = Math.max(0, cy - r); vy <= Math.min(nr - 1, cy + r); vy++)
      for (let vx = Math.max(0, cx - r); vx <= Math.min(nc - 1, cx + r); vx++)
        for (let j = tete[vy * nc + vx]; j !== -1; j = suivant[j]) if (j > i) f(i, j);
  };
  // Distance permise à sa place : « max », élargie dans un amas trop dense pour tenir dans ce rayon (k glyphes serrés
  // en nid d'abeille occupent un disque de rayon 0,53 × pas × √k), au plus le double.
  const MAXI = new Float64Array(n).fill(max);
  if (n > 1 && options.elargir !== false) {
    const r = Math.ceil(max / pas), K = new Int32Array(n).fill(1);
    grille(OX, OY);
    for (let i = 0; i < n; i++) voisins(i, (a, b) => { if (Math.hypot(OX[a] - OX[b], OY[a] - OY[b]) < max) { K[a]++; K[b]++; } }, r);
    for (let i = 0; i < n; i++) MAXI[i] = Math.min(2 * max, Math.max(max, .55 * pas * Math.sqrt(K[i])));
  }
  // La marque survolée reste fixe, les autres absorbent le déplacement.
  const ancre = SCENE?.ancreSurvol;
  const fixe = ancre ? items.findIndex(item => item.g === ancre.g) : -1;
  if (fixe >= 0) {
    IM[fixe] = 0;
    TX[fixe] = X[fixe] = ancre.x; TY[fixe] = Y[fixe] = ancre.y;
  }
  const borner = i => {
    if (i === fixe) return;
    let x = clamp(X[i], rect.l, rect.r), y = clamp(Y[i], rect.t, rect.b);
    const dx = x - OX[i], dy = y - OY[i], d = Math.hypot(dx, dy), lim = MAXI[i];
    if (d > lim) { x = OX[i] + dx * lim / d; y = OY[i] + dy * lim / d; }
    X[i] = x; Y[i] = y;
  };
  // Relaxation (boucle chaude : voisinage déroulé, sans fonction par paire).
  const pas2 = pas * pas;
  const nTours = chaud ? Math.min(tours, 14) : tours, ressort = options.ressort ?? .2;
  if (chaud) for (let i = 0; i < n; i++) borner(i);
  for (let tour = 0; tour < nTours; tour++) {
    // ressort vers la place réelle. À froid : fort au début (amas compacts), nul sur les derniers tours (chevauchements
    // résolus). À chaud : faible, il ramène peu à peu vers leur place les glyphes qui ont de nouveau la place.
    const k = ressort * (chaud ? (tour < 8 ? .2 : 0) : Math.pow(Math.max(0, 1 - tour / (.6 * tours)), 2));
    if (k) for (let i = 0; i < n; i++) { X[i] += (TX[i] - X[i]) * k; Y[i] += (TY[i] - Y[i]) * k; }
    grille();
    let pire = 0;
    const sens = tour % 2 ? -1 : 1;  // sens alterné : pas de biais d'ordre
    for (let q = 0; q < n; q++) {
      const i = sens > 0 ? q : n - 1 - q, c = caseDe[i], cx = c % nc, cy = (c - cx) / nc;
      const y1 = Math.min(nr - 1, cy + 1), x1 = Math.min(nc - 1, cx + 1);
      for (let vy = Math.max(0, cy - 1); vy <= y1; vy++) for (let vx = Math.max(0, cx - 1); vx <= x1; vx++) {
        for (let j = tete[vy * nc + vx]; j !== -1; j = suivant[j]) {
          if (j <= i) continue;
          let dx = X[j] - X[i], dy = Y[j] - Y[i];
          const d2 = dx * dx + dy * dy;
          if (d2 >= pas2) continue;
          let d = Math.sqrt(d2);
          if (d < .01) { const th = i * 2.39996 + j * .73; dx = Math.cos(th); dy = Math.sin(th); d = .01; } else { dx /= d; dy /= d; }
          const ov = pas - d, w = ov / (IM[i] + IM[j]), fi = w * IM[i], fj = w * IM[j];
          if (ov > pire) pire = ov;
          X[i] -= dx * fi; Y[i] -= dy * fi; X[j] += dx * fj; Y[j] += dy * fj;
        }
      }
      borner(i);
    }
    for (let i = 0; i < n; i++) borner(i);
    if (pire < .5 && !k) break;
  }
  // Décroisement : échange des places de deux glyphes voisins dont les traits se croisent, si l'échange respecte
  // les bornes et raccourcit les traits.
  const cote = (ax, ay, bx, by, cx, cy) => (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
  const croisent = (i, j) => {
    const a = cote(OX[i], OY[i], X[i], Y[i], OX[j], OY[j]), b = cote(OX[i], OY[i], X[i], Y[i], X[j], Y[j]);
    const c = cote(OX[j], OY[j], X[j], Y[j], OX[i], OY[i]), e = cote(OX[j], OY[j], X[j], Y[j], X[i], Y[i]);
    return a * b < 0 && c * e < 0;
  };
  const dist = (i, x, y) => Math.hypot(x - OX[i], y - OY[i]);
  const dans = (i, x, y) => x >= rect.l - .5 && x <= rect.r + .5 && y >= rect.t - .5 && y <= rect.b + .5 && dist(i, x, y) <= MAXI[i] + .5;
  // Voisinage des échanges : deux traits qui se croisent ont leurs glyphes à moins de deux longueurs de trait.
  const rayon = clamp(Math.ceil(2 * max / pas), 1, 4), deplace = i => Math.abs(X[i] - OX[i]) + Math.abs(Y[i] - OY[i]) > 2;
  let echanges = 0;
  const echanger = (i, j) => {
    if (i === fixe || j === fixe) return;
    if (!deplace(i) && !deplace(j)) return;
    if (!croisent(i, j)) return;
    const avant = dist(i, X[i], Y[i]) + dist(j, X[j], Y[j]), apres = dist(i, X[j], Y[j]) + dist(j, X[i], Y[i]);
    if (apres < avant - .5 && dans(i, X[j], Y[j]) && dans(j, X[i], Y[i])) {
      let t = X[i]; X[i] = X[j]; X[j] = t; t = Y[i]; Y[i] = Y[j]; Y[j] = t; echanges++;
    }
  };
  for (let passe = 0; passe < 3; passe++) {
    grille(); echanges = 0;
    for (let i = 0; i < n; i++) if (deplace(i)) voisins(i, echanger, rayon);
    if (!echanges) break;
  }
  if (mem && cle) { mem.clear(); for (let i = 0; i < n; i++) mem.set(cle(items[i]), [X[i] - OX[i], Y[i] - OY[i]]); }
  const pos = new Array(n);
  for (let i = 0; i < n; i++) pos[i] = { item: items[i], i, x0: OX[i], y0: OY[i], x: X[i], y: Y[i] };
  return pos;
}

// Propositions trop proches de l'étoile (au même endroit, ou presque) : disposées en couronne autour d'elle, sinon elles
// seraient cachées dessous et on ne pourrait pas les cliquer. Calculé à l'écran : en zoomant, chaque point reprend sa vraie
// place ; le trait vers l'étoile reste tracé. Les plus importantes occupent la couronne intérieure.
function ecarterDeLEtoile(props, m, cx, cy) {
  const pos = props.map(({ q }) => [m.sx(q.vx) + q.ox, m.sy(q.vy) + q.oy]);
  const r0 = TOUCH ? 28 : 22, pas = TOUCH ? 21 : 15, zone = r0 + 6;
  const near = [];
  pos.forEach((p, i) => { const d = Math.hypot(p[0] - cx, p[1] - cy); if (d < zone) near.push({ i, d, a: d > 1.5 ? Math.atan2(p[1] - cy, p[0] - cx) : 0 }); });
  for (let k = 0, from = 0; from < near.length; k++) {
    const r = r0 + k * pas, cap = Math.max(5, Math.floor(2 * Math.PI * r / pas)), ring = near.slice(from, from + cap);
    from += cap;
    ring.sort((u, v) => u.a - v.a);  // l'ordre garde grossièrement la direction réelle
    ring.forEach((n, j) => {
      const th = -Math.PI / 2 + (j + (k % 2 ? .5 : 0)) * 2 * Math.PI / ring.length;
      const w = clamp((zone - n.d) / (zone - 14), 0, 1), s = w * w * (3 - 2 * w);  // plein près de l'étoile, fondu vers la vraie place
      pos[n.i] = [lerp(pos[n.i][0], cx + r * Math.cos(th), s), lerp(pos[n.i][1], cy + r * Math.sin(th), s)];
    });
  }
  return pos;
}

// Marges : largeur normale (G.R) ou élargie au survol ; marques étalées sur plusieurs rangées quand la marge est ouverte.
// En s'ouvrant, la marge prend sa place sur le graphique, qui se retire d'autant (même domaine affiché, rien n'est recouvert) ;
// les repères de l'axe horizontal restent sous la marge.
const TITRE_MARGE = 13;  // au bord extérieur de chaque marge : la ligne de son titre, que les marques ne recouvrent pas
const RAIL_OPEN = { x: 132 + TITRE_MARGE, y: 160 + TITRE_MARGE };  // place pour les noms de thèmes quand la marge est déployée
let RAIL_CLOSE = 0;  // un seul minuteur : quitter l'autre marge ne doit pas fermer celle qui vient d'être ouverte
let RAIL_ANIM = 0;
function railBox(axis) {
  const G = SCENE.G;
  return axis === "x" ? { x: G.M.l, y: G.M.t + G.PH + 3, width: G.PW, height: G.Ex - 6 }
    : { x: G.M.l - G.Ey + 3, y: G.M.t, width: G.Ey - 6, height: G.PH };
}
// La part d'une marge réservée aux marques : tout sauf la ligne du titre (en bas pour l'une, à gauche pour l'autre).
function railMarques(axis) {
  const b = railBox(axis);
  return axis === "x" ? { ...b, height: b.height - TITRE_MARGE } : { ...b, x: b.x + TITRE_MARGE, width: b.width - TITRE_MARGE };
}
// Boîte d'une marge une fois l'ouverture ou la fermeture en cours terminée (mêmes calculs que setGeom et railBox) :
// l'infobulle de la marge se place hors de la marge ouverte, même pendant que celle-ci s'élargit.
function railBoxCible(axis) {
  const G0 = SCENE.G0, Ex = railExtent("x"), Ey = railExtent("y");
  const l = G0.M.l + Ey - G0.R, PW = G0.PW - (Ey - G0.R), PH = G0.PH - (Ex - G0.R);
  return axis === "x" ? { x: l, y: G0.M.t + PH + 3, width: PW, height: Ex - 6 } : { x: l - Ey + 3, y: G0.M.t, width: Ey - 6, height: PH };
}
// Largeur visée d'une marge : ouverte, la place des noms, davantage si elle est très chargée (le graphique en garde au moins la moitié).
function railExtent(axis) {
  const S = SCENE, G0 = S.G0;
  if (S.railOpen !== axis) return G0.R;
  const n = S.rails.filter(e => e.onX === (axis === "x")).length;
  const dense = axis === "x" ? G0.PW < 560 && n > 20 : n > Math.floor((G0.PH - 6) / 15);
  const demi = Math.round((axis === "x" ? G0.PH : G0.PW) / 2);
  // Même en paysage, conserver au moins la moitié du graphique à l'ouverture de la marge.
  return Math.min(G0.R + demi, dense ? Math.max(RAIL_OPEN[axis], demi) : RAIL_OPEN[axis]);
}
// Le défilement de la page dégage la hauteur du bandeau. Les deux colonnes
// utilisent le même bord inférieur, même lorsque la fiche est beaucoup plus longue.
function espaceDefilement() {
  const app = $("app");
  if (UNE_COLONNE.matches) { app.style.minHeight = ""; app.style.removeProperty("--lecture"); return; }
  const cs = getComputedStyle(app), pt = parseFloat(cs.paddingTop), pb = parseFloat(cs.paddingBottom);
  const ancre = document.querySelector(".filters").offsetHeight + 8;
  app.style.minHeight = (pt + innerHeight - ancre) + "px";
  const haut = Math.max(ancre, app.getBoundingClientRect().top + pt);
  app.style.setProperty("--lecture", Math.max(180, innerHeight - haut - pb) + "px");
}
function ajusterHauteur() {
  const S = SCENE;
  if (!S || state.list || $("chartView").classList.contains("hidden")) return;
  const H = hauteurGraphique(S.G0.W), dH = H - S.G0.H;
  if (Math.abs(dH) < 1) return;
  S.G0 = { ...S.G0, H, PH: S.G0.PH + dH };
  $("chart").setAttribute("viewBox", `0 0 ${S.G0.W} ${H}`);
  setGeom(railExtent("x"), railExtent("y"));
  if (CAM) layout(CAM, S.pe == null ? 1 : S.pe);
}
function setGeom(Ex, Ey) {
  const S = SCENE, G0 = S.G0, M = { ...G0.M, l: G0.M.l + Ey - G0.R };
  const G = S.G = { ...G0, M, Ex, Ey, PW: G0.PW - (Ey - G0.R), PH: G0.PH - (Ex - G0.R) };
  const E = S.geomEls, plot = { x: M.l, y: M.t, width: G.PW, height: G.PH };
  setA(E.plotClip, plot); setA(E.plotBg, plot);
  setA(E.frame, { x: M.l + .5, y: M.t + .5, width: G.PW - 1, height: G.PH - 1 });
  setA(E.linkClip, { x: M.l - Ey, y: M.t, width: G.PW + Ey, height: G.PH + Ex });
}
// Ouverture ou fermeture : les marges et le graphique glissent vers leur nouvelle largeur.
function animateRails() {
  const S = SCENE; cancelAnimationFrame(RAIL_ANIM);
  const fx = S.G.Ex, fy = S.G.Ey, tx = railExtent("x"), ty = railExtent("y");
  const step = e => { setGeom(lerp(fx, tx, e), lerp(fy, ty, e)); if (CAM) layout(CAM, S.pe == null ? 1 : S.pe); };
  if (reducedMotion() || (fx === tx && fy === ty)) { step(1); return; }
  const t0 = performance.now();
  const frame = now => {
    if (SCENE !== S) return;
    const t = clamp((now - t0) / 180, 0, 1);  // l'horodatage d'une image peut précéder t0
    step(1 - Math.pow(1 - t, 3));
    if (t < 1) RAIL_ANIM = requestAnimationFrame(frame);
  };
  RAIL_ANIM = requestAnimationFrame(frame);
}
function layoutRails(m) {
  const S = SCENE; if (!S || !S.railClip) return;
  m = m || mapper(CAM, S.G);
  const G = S.G, pe = S.pe == null ? 1 : S.pe;
  for (const axis of ["x", "y"]) { const b = railBox(axis); setA(S.railClip[axis], b); setA(S.railBg[axis], b); }
  for (const axis of ["x", "y"]) {
    const bande = railBox(axis), titre = S.railTitres[axis];  // le titre reste au bord extérieur, qui ne bouge pas à l'ouverture
    if (axis === "x") setA(titre, { x: (bande.x + bande.width - 6).toFixed(1), y: (bande.y + bande.height - 3).toFixed(1) });
    else setA(titre, { transform: `translate(${(bande.x + 10).toFixed(1)},${(bande.y + 6).toFixed(1)}) rotate(-90)` });
    const onX = axis === "x", open = S.railOpen === axis, b = railMarques(axis), E = (onX ? b.height : b.width) + 6;
    const items = [...S.rails.filter(e => e.onX === onX), ...S.railProps.filter(e => e.onX === onX)];
    if (!items.length) continue;
    // centre de la bande ; origine des traits de décalage : le milieu de la bande fermée (bord extérieur)
    const cy = b.y + b.height / 2, cx = b.x + b.width / 2;
    const demi = (G.R - 6 - TITRE_MARGE) / 2;  // demi-épaisseur de la bande de marques fermée
    const originY = b.y + b.height - demi, originX = b.x + demi, marge = open ? 9 : 6;
    const dec = item => open ? ((item.i % 7) - 3) * 10 : item.j;
    const places = ecarterEtoiles(items, m, G, {
      pas: open ? (TOUCH ? 26 : 20) : (TOUCH ? 14 : state.pictos ? 12 : 10),
      max: open ? Math.max(onX ? 110 : 130, E) : 24, tours: open ? (items.length > 150 ? 96 : b.width < 500 ? 64 : 36) : 18,
      ressort: 0, elargir: false,  // bande étroite, rangées imposées : seulement écarter
      rect: { l: b.x + marge, r: b.x + b.width - marge, t: b.y + marge, b: b.y + b.height - marge },
      x: item => onX ? m.sx(item.v) : cx + dec(item), y: item => onX ? cy + dec(item) : m.sy(item.v),
      originX: item => onX ? m.sx(item.v) : originX, originY: item => onX ? originY : m.sy(item.v),
    });
    for (const p of places) {
      const item = p.item, t = `translate(${p.x.toFixed(1)},${p.y.toFixed(1)})`;
      item.px = p.x; item.py = p.y; item.ox = p.x0; item.oy = p.y0;
      item.g.setAttribute("transform", t);
      ancre(item.anchor, p);
      if (item.q) { opacite(item.g, pe); opacite(item.anchor, pe); }
      if (item.lg) item.lg.setAttribute("transform", t);
    }
  }
  // Traits entre une proposition en marge et son étoile (graphique ou marge), comme dans le graphique.
  const posEtoile = new Map([...S.stars, ...S.rails].filter(e => e.px != null).map(e => [e.s.key, e]));
  for (const e of S.railProps) {
    const st = posEtoile.get(e.s.key), vis = !!st && e.px != null;
    if (vis) { setA(e.line, { x1: st.px.toFixed(1), y1: st.py.toFixed(1), x2: e.px.toFixed(1), y2: e.py.toFixed(1) }); opacite(e.line, pe); }
    if (e.line._vis !== vis) { e.line._vis = vis; e.line.setAttribute("visibility", vis ? "visible" : "hidden"); }
  }
}
// Noms des étoiles en marge : seulement celles du candidat ou du thème survolé (hlLabel), ou du thème ouvert. Le texte est
// choisi ici ; la place, avec tous les autres noms (placerEtiquettes). Marge fermée : les noms débordent sur le graphique,
// au-dessus de la marge du bas ou à droite de celle de gauche.
function textesMarges() {
  const S = SCENE, z = S.zoomStar, oui = z && state.themeCompare && !state.labels ? nommes(z) : null;
  for (const item of S.rails) {
    const open = S.railOpen === (item.onX ? "x" : "y");
    const ouvert = z && (z === item.s || (state.themeCompare && item.s.t === z.t));  // thème ouvert : comme sur le graphique
    const autre = oui && ouvert && item.s !== z;
    const txt = item.px == null ? null : hlLabel(item.s)
      ?? (themeCommun() ? candShort(item.s.c) : !ouvert ? null : !autre ? candShort(item.s.c) + " · " + themeName(item.s.t) : oui.has(item.s.c) ? candShort(item.s.c) : null);
    item.tl.classList.toggle("hlshow", txt != null);
    item.tl.classList.toggle("rail-tl", open);
    if (txt == null) { item.labelLead.setAttribute("visibility", "hidden"); continue; }
    if (item.tl.textContent !== txt) item.tl.textContent = txt;
  }
}
const layoutRailLabels = () => placerEtiquettes();
function layoutCandidateLinks(m) {
  const S = SCENE; if (!S || !CAM) return;
  m = m || mapper(CAM, S.G);
  const pos = new Map(S.stars.map(st => [st.s.key, st]));
  for (const { el: ln, s, ctr, rail } of S.links) {
    const p = rail || pos.get(s.key);
    const x1 = p && p.px != null ? p.px : m.sx(s.sx.c), y1 = p && p.py != null ? p.py : m.sy(s.sy.c);
    setA(ln, { x1: x1.toFixed(1), y1: y1.toFixed(1), x2: m.sx(ctr.x).toFixed(1), y2: m.sy(ctr.y).toFixed(1) });
  }
}
// L'explication d'une marge ne s'ouvre pas avec elle : seulement au survol de son titre (showRailHelp).
function openRail(axis) {
  const S = SCENE; if (!S || surseoir()) return;
  clearTimeout(RAIL_CLOSE);
  if (PTS.size && (PAN?.axe || PINCH?.axe)) axis = PAN?.axe || PINCH?.axe;
  if (axis == null && S.railForce) axis = S.railForce;  // thème ouvert dans une marge : elle reste ouverte
  if (S.railOpen === axis) return;
  S.railOpen = axis;
  if (axis) $("chart").append(axis === "x" ? S.railX : S.railY, S.railLinkG, S.etiqG, S.railLabelG);  // au premier plan (noms au-dessus)
  animateRails();
  if (!axis && TIP_RAIL) hideTip();  // ne pas effacer l'infobulle d'un autre élément survolé après avoir quitté la marge
}
function showRailHelp(axis) {
  const S = SCENE;
  if (S && S.railOpen === axis && S.railHelp[axis]) showTip(0, 0, S.railHelp[axis]);
}

// Zones au survol d'une étoile (et autour de l'étoile ouverte), axe par axe, calculées comme sa position et les barres
// des infobulles. Zone en pointillés : l'écart où se trouve une proposition sur deux (du premier au troisième quartile) ;
// zone pâle autour : l'écart total, de la proposition la plus basse à la plus haute. Elles ne sont pas centrées sur
// l'étoile : elles s'étendent du côté où les propositions s'étalent.
// Par défaut, toutes les propositions notées sur l'axe comptent, marges comprises. Option « graphique et marges à part »
// (state.zonesMarges) : les zones ne comptent que les propositions placées dans le graphique (notées sur les deux axes) ;
// celles des marges ont leurs propres zones, dessinées dans leur marge (zonesMarge).
function zonesEtoile(s) {
  if (!state.zonesMarges) return { zx: s.sx, zy: s.sy, bx: null, by: null };
  if (!s._zones) {  // les étoiles sont recréées à chaque rendu : pas d'invalidation à prévoir
    const ax = AXES[state.x], ay = AXES[state.y], both = [[], []], solo = [[], []];
    for (const p of s.props) {
      const vx = ax.get(p), vy = ay.get(p), w = weightOf(p);
      if (vx != null && vy != null) { both[0].push([vx, w]); both[1].push([vy, w]); }
      else if (vx != null) solo[0].push([vx, w]); else if (vy != null) solo[1].push([vy, w]);
    }
    s._zones = { zx: stats(both[0]), zy: stats(both[1]), bx: stats(solo[0]), by: stats(solo[1]) };
  }
  return s._zones;
}
function boite(r, m, xa, xb, ya, yb) {
  const MIN = 14, x0 = m.sx(xa), x1 = m.sx(xb), y0 = m.sy(ya), y1 = m.sy(yb);
  let x = Math.min(x0, x1), y = Math.min(y0, y1), w = Math.abs(x1 - x0), h = Math.abs(y1 - y0);
  if (w < MIN) { x -= (MIN - w) / 2; w = MIN; }  // écart nul (propositions toutes à la même note) : bande étroite, visible
  if (h < MIN) { y -= (MIN - h) / 2; h = MIN; }
  setA(r, { x, y, width: w, height: h, rx: Math.min(10, w / 2, h / 2) });
}
// Zones dans une marge : sur toute l'épaisseur de la bande, mêmes formes que dans le graphique (pâle : écart total ;
// pointillés : une proposition sur deux).
function zonesMarge(axis, st, m, color) {
  const b = railMarques(axis), g = SCENE.braceG[axis], onX = axis === "x", pos = v => onX ? m.sx(v) : m.sy(v), MIN = 10;
  const bande = (va, vb, attrs) => {
    let a = pos(va), c = pos(vb); if (a > c) [a, c] = [c, a];
    if (c - a < MIN) { const k = (a + c) / 2; a = k - MIN / 2; c = k + MIN / 2; }
    el("rect", { ...attrs, rx: 4, ...(onX ? { x: a, width: c - a, y: b.y + 1, height: b.height - 2 } : { y: a, height: c - a, x: b.x + 1, width: b.width - 2 }) }, g);
  };
  bande(Math.min(st.min, st.lo), Math.max(st.max, st.hi), { fill: color, "fill-opacity": .07, stroke: color, "stroke-opacity": .45, "stroke-dasharray": "1.5 3", "stroke-width": 1 });
  bande(st.lo, st.hi, { fill: color, "fill-opacity": .16, stroke: color, "stroke-opacity": .8, "stroke-dasharray": "4 3", "stroke-width": 1.3 });
}
function layoutFocus(m) {
  const S = SCENE; if (!S || !CAM) return;
  m = m || mapper(CAM, S.G);
  for (const [key, e] of S.focusEls) if (!FOCUS.has(key)) { e.remove(); S.focusEls.delete(key); }
  if (S.braceG) for (const g of Object.values(S.braceG)) g.replaceChildren();
  for (const key of FOCUS) {
    const st = S.stars.find(x => x.s.key === key) || (S.rails || []).find(x => x.s.key === key); if (!st) continue;
    const s = st.s, color = candColor(s.c), z = zonesEtoile(s);
    if (S.braceG) { if (z.bx) zonesMarge("x", z.bx, m, color); if (z.by) zonesMarge("y", z.by, m, color); }
    let e = S.focusEls.get(key);
    if (!z.zx || !z.zy || z.zx.lo == null || z.zy.lo == null) { if (e) { e.remove(); S.focusEls.delete(key); } continue; }
    if (!e) {
      e = el("g", { class: "cloud" }, S.focusG);
      e._tout = el("rect", { fill: color, "fill-opacity": .035, stroke: color, "stroke-opacity": .4, "stroke-dasharray": "1.5 3", "stroke-width": 1 }, e);
      e._moitie = el("rect", { fill: color, "fill-opacity": .08, stroke: color, "stroke-opacity": .75, "stroke-dasharray": "4 3", "stroke-width": 1.3 }, e);
      S.focusEls.set(key, e);
    }
    const { zx, zy } = z;
    boite(e._tout, m, Math.min(zx.min, zx.lo), Math.max(zx.max, zx.hi), Math.min(zy.min, zy.lo), Math.max(zy.max, zy.hi));
    boite(e._moitie, m, zx.lo, zx.hi, zy.lo, zy.hi);
  }
}

// Noms des zones, au milieu de chaque quart visible (assez grand pour les accueillir).
function drawQuads(g, cam, m, G) {
  g.replaceChildren();
  // Les mêmes limites traversent le graphique et la marge de l’axe concerné.
  for (const axis of ["x", "y"]) {
    const horizontal = axis === "x", grille = SCENE.railGrid[axis], bande = railMarques(axis);
    grille.replaceChildren();
    const [lo, hi] = AXES[state[axis]].range;
    const projeter = horizontal ? m.sx : m.sy;
    const debut = horizontal ? G.M.l : G.M.t, fin = debut + (horizontal ? G.PW : G.PH);
    const ligne = (parent, v, a, b, classe) => {
      const pos = horizontal ? { x1: v, x2: v, y1: a, y2: b } : { x1: a, x2: b, y1: v, y2: v };
      el("line", { ...pos, class: classe }, parent);
    };
    const a = horizontal ? bande.y : bande.x, b = a + (horizontal ? bande.height : bande.width);
    for (const borne of bandMarks(state[axis]).bounds) {
      const v = projeter(borne);
      if (v <= debut + 2 || v >= fin - 2) continue;
      ligne(g, v, horizontal ? G.M.t : G.M.l, horizontal ? G.M.t + G.PH : G.M.l + G.PW, "graticule");
      ligne(grille, v, a, b, "graticule");
    }
    ligne(grille, projeter((lo + hi) / 2), a, b, "midline");
  }
  const ax = AXES[state.x], ay = AXES[state.y], ux = uiOf(state.x), uy = uiOf(state.y);
  const mx = (ax.range[0] + ax.range[1]) / 2, my = (ay.range[0] + ay.range[1]) / 2;
  const xs = [[cam.x0, Math.min(mx, cam.x1), 0], [Math.max(mx, cam.x0), cam.x1, 1]];
  const ys = [[cam.y0, Math.min(my, cam.y1), 0], [Math.max(my, cam.y0), cam.y1, 1]];
  for (const [xa, xb, xi] of xs) for (const [ya, yb, yi] of ys) {
    const w = (xb - xa) * m.kx, h = (yb - ya) * m.ky;
    const label = `${ux.poles[xi]} · ${uy.poles[yi].toLowerCase()}`;
    if (w < label.length * 8.5 + 20 || h < 60) continue;
    // au bord extérieur du quart (haut pour les quarts du haut, bas pour ceux du bas), là où les étoiles sont rares
    const y = yi ? Math.max(m.sy(yb), G.M.t) + 24 : Math.min(m.sy(ya), G.M.t + G.PH) - 14;
    el("text", { x: m.sx((xa + xb) / 2), y, "text-anchor": "middle", class: "quad" }, g).textContent = label;
  }
}

// Repères qualitatifs des axes (pas de graduation chiffrée).
function drawAxes(g, cam, m, G) {
  g.replaceChildren();
  const { W, H, M, PW, PH } = G, ux = uiOf(state.x), uy = uiOf(state.y);
  const xb = bandMarks(state.x), yb = bandMarks(state.y);
  const R = SCENE.compact ? 0 : G.Ex;  // les repères de l'axe horizontal passent sous la bande de marge (ouverte ou non)
  for (const b of xb.bounds) { const px = m.sx(b); if (px > M.l + 2 && px < M.l + PW - 2) el("line", { x1: px, x2: px, y1: M.t + PH + R, y2: M.t + PH + R + 6, class: "bandtick" }, g); }
  let xl = xb.labels.filter(([v]) => m.sx(v) >= M.l + 10 && m.sx(v) <= M.l + PW - 10);
  if (!xl.length && xb.labels.length) { const v = (cam.x0 + cam.x1) / 2; xl = [[v, qual(state.x, v)]]; }
  let lastR = -Infinity;
  for (const [v, label] of xl) {
    const w = label.length * 6.1, px = clamp(m.sx(v), M.l + w / 2, M.l + PW - w / 2);
    if (px - w / 2 < lastR + 8) continue;
    lastR = px + w / 2;
    el("text", { x: px, y: M.t + PH + R + 18, "text-anchor": "middle", class: "band" }, g).textContent = label;
  }
  // Titre de l'axe : bouton au milieu (choix de l'axe) ; pôles aux deux bouts, s'il reste la place.
  const P = SCENE && SCENE.pills, larg = t => (t.length + 2) * 6.8, xc = M.l + PW / 2, wx = P ? P.x._w : 0;
  if (P) P.x.setAttribute("transform", `translate(${xc},${H - 14})`);
  if (SCENE.compact && ux.poles[0] && larg(ux.poles[0]) + larg(ux.poles[1]) < PW) {
    for (const t of g.querySelectorAll(".band")) t.remove();
    el("text", { x: M.l, y: H - 35, class: "pole" }, g).textContent = "← " + ux.poles[0];
    el("text", { x: M.l + PW, y: H - 35, "text-anchor": "end", class: "pole" }, g).textContent = ux.poles[1] + " →";
  } else if (ux.poles[0] && M.l + larg(ux.poles[0]) + 10 < xc - wx / 2 && M.l + PW - larg(ux.poles[1]) - 10 > xc + wx / 2) {
    el("text", { x: M.l, y: H - 10, class: "pole" }, g).textContent = "← " + ux.poles[0];
    el("text", { x: M.l + PW, y: H - 10, "text-anchor": "end", class: "pole" }, g).textContent = ux.poles[1] + " →";
  }
  for (const b of yb.bounds) { const py = m.sy(b); if (py > M.t + 2 && py < M.t + PH - 2) el("line", { x1: M.l, x2: M.l + 6, y1: py, y2: py, class: "bandtick" }, g); }
  let yl = yb.labels.filter(([v]) => m.sy(v) >= M.t + 12 && m.sy(v) <= M.t + PH - 6);
  if (!yl.length && yb.labels.length) { const v = (cam.y0 + cam.y1) / 2; yl = [[v, qual(state.y, v)]]; }
  let lastY = Infinity;
  if (SCENE) SCENE.reperes = [];  // repères écrits dans le graphique : obstacles pour les noms (placerEtiquettes)
  for (const [v, label] of SCENE.compact ? [] : yl) {
    const py = m.sy(v) + 4;
    if (py > lastY - 14) continue;
    lastY = py;
    el("text", { x: M.l + 9, y: py, class: "band band-y" }, g).textContent = label;
    if (SCENE) SCENE.reperes.push([M.l + 7, py - 11, M.l + 11 + largeurTexte(label, 11, 400), py + 3]);
  }
  const cy = M.t + PH / 2, wy = P ? P.y._w : 0, rot = `translate(16,${cy}) rotate(-90)`;
  if (P) P.y.setAttribute("transform", rot);
  if (uy.poles[0] && larg(uy.poles[0]) + 10 < PH / 2 - wy / 2 && larg(uy.poles[1]) + 10 < PH / 2 - wy / 2) {
    el("text", { x: -PH / 2, y: 4, class: "pole", transform: rot }, g).textContent = "← " + uy.poles[0];
    el("text", { x: PH / 2, y: 4, "text-anchor": "end", class: "pole", transform: rot }, g).textContent = uy.poles[1] + " →";
  }
}
// Bouton « titre d'axe » du graphique : ouvre la liste des axes (même choix que les menus de « Plus de réglages »).
function pastilleAxe(cote, parent) {
  const k = state[cote], u = uiOf(k);
  const g = el("g", { class: "axe-choix", tabindex: 0, role: "button", "aria-haspopup": "dialog", "aria-expanded": "false", "data-axe": cote,
    "aria-label": `${cote === "x" ? "Axe horizontal" : "Axe vertical"} : ${u.title}${u.exp ? " (expérimental)" : ""}. Choisir un autre axe` }, parent);
  el("title", {}, g).textContent = `${aideAxe(k)} Cliquer pour choisir un autre axe ; flèches haut et bas : le précédent, le suivant.`;
  const r = el("rect", { y: -11, height: 22, rx: 11 }, g);
  const nom = u.title + (u.exp ? " (expérimental)" : ""), t = el("text", { y: 4.3 }, g); t.textContent = nom;
  let tw = 0; try { tw = t.getComputedTextLength(); } catch {}
  const w = (tw || nom.length * 7.2) + 34;
  setA(r, { x: -w / 2, width: w }); t.setAttribute("x", -w / 2 + 11);
  el("path", { class: "chevron", d: `M${(w / 2 - 17).toFixed(1)} -2l4 4l4 -4` }, g);
  g._w = w;
  const ouvrir = () => ouvrirChoixAxe(cote, g);
  g.addEventListener("pointerdown", e => e.stopPropagation());  // pas de déplacement de la carte depuis le bouton
  g.addEventListener("dblclick", e => e.stopPropagation());
  g.addEventListener("click", e => { e.stopPropagation(); ouvrir(); });
  g.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ouvrir(); }
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); axeVoisin(cote, e.key === "ArrowDown" ? 1 : -1); }
  });
  return g;
}
// Les axes des menus, dans l'ordre de la liste.
const axesDuMenu = () => AXE_GROUPES.flatMap(([, ks]) => ks).filter(k => AXES[k]);
// Combien de propositions affichées sont notées sur chacun : les mêmes nombres que dans la liste des rangées.
function nombresParAxe() {
  const vus = propositionsAffichees(visibleProps());
  return { n: new Map(axesDuMenu().map(k => [k, vus.filter(p => AXES[k].get(p) != null).length])), total: vus.length };
}
const rendreFocusAxe = cote => {
  const q = forme() === "rangees" && !state.list ? $("rangeesView").querySelector(".axe-bouton") : document.querySelector(`.axe-choix[data-axe="${cote}"]`);
  if (q) q.focus({ preventScroll: true });
};
// Flèche haut ou bas sur le titre d'un axe : l'axe précédent ou suivant de la liste, sans l'ouvrir. On saute l'axe de
// l'autre côté (la flèche ne doit pas échanger les deux) et ceux qu'aucune proposition affichée ne touche.
function axeVoisin(cote, pas) {
  fermerChoixAxe(false);
  const autre = state[cote === "x" ? "y" : "x"], { n } = nombresParAxe();
  const ordre = axesDuMenu().filter(k => k === state[cote] || (k !== autre && n.get(k)));
  if (ordre.length < 2) return;
  choisirAxe(cote, ordre[(ordre.indexOf(state[cote]) + pas + ordre.length) % ordre.length]);
  rendreFocusAxe(cote);  // le rendu a recréé le titre de l'axe
}
function fermerChoixAxe(rendreFocus) {
  const pop = $("axePop"); if (!pop) return;
  const cote = pop.dataset.axe; pop.remove();
  document.removeEventListener("click", fermerSiDehors, true);
  const pill = pop.pill?.isConnected ? pop.pill : document.querySelector(`.axe-choix[data-axe="${cote}"]`);
  if (pill) { pill.classList.remove("ouvert"); pill.setAttribute("aria-expanded", "false"); if (rendreFocus) pill.focus(); }
}
function fermerSiDehors(e) { const pop = $("axePop"); if (pop && !pop.contains(e.target) && !e.target.closest(".axe-choix, .axe-bouton")) fermerChoixAxe(false); }
// Le même menu sert aux titres d'axe de la carte et au bouton d'axe des rangées (pill.axe-bouton : un seul axe, ceux
// des orientations, AXES_RANGEES, ouvert sous le bouton).
function ouvrirChoixAxe(cote, pill) {
  const deja = $("axePop") && $("axePop").dataset.axe === cote;
  fermerChoixAxe(false);
  if (deja) { pill.focus(); return; }  // second clic sur le même titre : referme
  const autre = cote === "x" ? "y" : "x", rangees = pill.classList.contains("axe-bouton");
  const pop = document.createElement("div"); pop.className = "axe-pop"; pop.id = "axePop"; pop.dataset.axe = cote; pop.pill = pill;
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-label", rangees ? "Choisir l’axe des rangées" : cote === "x" ? "Choisir l’axe horizontal" : "Choisir l’axe vertical");
  const tete = document.createElement("div"); tete.className = "axe-pop-tete";
  tete.innerHTML = rangees ? "<b>Axe des rangées</b> : ce qui se lit de gauche à droite"
    : cote === "x" ? "<b>Axe horizontal</b> : ce qui se lit de gauche à droite" : "<b>Axe vertical</b> : ce qui se lit de bas en haut";
  const liste = document.createElement("div"); liste.className = "axe-pop-liste";
  const aide = document.createElement("div"); aide.className = "axe-aide"; aide.setAttribute("aria-live", "polite");
  const montrerAide = k => { aide.textContent = aideAxe(k) || ""; aide.scrollTop = 0; };
  let courant = null;
  const { n: notees, total } = nombresParAxe();
  for (const [nom, keys] of AXE_GROUPES) {
    const ks = keys.filter(k => AXES[k] && (!rangees || AXES_RANGEES.includes(k) || k === state[cote])); if (!ks.length) continue;
    const groupe = creer("section");
    const h = creer("h3", "", nom); groupe.append(h); liste.append(groupe);
    for (const k of ks) {
      const u = uiOf(k), b = document.createElement("button"); b.type = "button"; b.dataset.k = k;
      const n = document.createElement("span"); n.className = "axe-nom"; n.textContent = (u.menu || u.title) + (u.exp ? " (expérimental)" : "");
      if (!rangees && state[autre] === k) { const a = document.createElement("span"); a.className = "axe-autre"; a.textContent = `déjà ${autre === "x" ? "à l’horizontale" : "à la verticale"} : les deux axes s’échangent`; n.append(a); }
      const nb = document.createElement("span"); nb.className = "axe-n"; nb.textContent = `${nbFr(notees.get(k) || 0)} / ${nbFr(total)}`;
      nb.title = "Propositions affichées qui sont notées sur cet axe";
      b.append(n, nb);
      if (u.poles[0]) { const pl = document.createElement("span"); pl.className = "axe-poles"; pl.textContent = `${u.poles[0]} ↔ ${u.poles[1]}`; b.append(pl); }
      if (state[cote] === k) { b.setAttribute("aria-current", "true"); courant = b; }
      b.addEventListener("mouseenter", () => montrerAide(k)); b.addEventListener("focus", () => montrerAide(k));
      b.addEventListener("click", () => {
        fermerChoixAxe(false); choisirAxe(cote, k);
        requestAnimationFrame(() => rendreFocusAxe(cote));
      });
      groupe.append(b);
    }
  }
  montrerAide(state[cote]);
  pop.append(tete, liste, aide);
  pop.addEventListener("keydown", e => {
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); fermerChoixAxe(true); return; }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      const bs = [...liste.querySelectorAll("button")], i = bs.indexOf(document.activeElement);
      e.preventDefault(); bs[(i + (e.key === "ArrowDown" ? 1 : -1) + bs.length) % bs.length].focus();
    }
  });
  const fermer = bouton("Fermer", () => fermerChoixAxe(true), "linkbtn");
  tete.append(fermer);
  $("panneaux").append(pop);
  placerMenu(pop, pill);
  pill.classList.add("ouvert"); pill.setAttribute("aria-expanded", "true");
  (courant || liste.querySelector("button")).focus({ preventScroll: true });
  if (courant) liste.scrollTop = Math.max(0, courant.getBoundingClientRect().top - liste.getBoundingClientRect().top - liste.clientHeight / 2);
  document.addEventListener("click", fermerSiDehors, true);
}
