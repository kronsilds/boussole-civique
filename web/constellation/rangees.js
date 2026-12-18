"use strict";
// ---------- Rangées : un seul axe, une rangée par candidat ----------
// C'est la vue d'un sujet dont les propositions ne sont presque jamais notées sur deux axes à la fois, et au choix celle
// de toute la constellation (sans sujet : l'étoile de chaque candidat, et ses pastilles de thème).
const AXES_RANGEES = ["eco", "culturel", "soc", "ouverture", "sov", "ecolo", "inst", "inter", "defense"];
const DEUX_AXES = new Map();
// Un sujet n'a « deux axes » que si la moitié au moins de ses propositions sont notées sur les deux meilleurs.
function deuxAxes(ids) {
  const cle = ids.join();
  if (!DEUX_AXES.has(cle)) {
    const [x, y] = meilleursAxes(ids), props = ids.flatMap(propsDuSujet);
    DEUX_AXES.set(cle, props.filter(p => AXES[x].get(p) != null && AXES[y].get(p) != null).length >= props.length / 2);
  }
  return DEUX_AXES.get(cle);
}
const formeAxes = () => deuxAxes(state.sujets) ? "carte" : "rangees";
// Ce qui est à l'écran : "sujet", "rangees" ou "carte" (la vue en liste compte comme la carte).
function forme() {
  if (state.affichage === "sujet") return "sujet";
  if (state.list) return "carte";
  if (!state.sujets.length) return state.affichage === "rangees" ? "rangees" : "carte";
  return state.affichage || formeAxes();
}

const rayonPoint = p => 3.6 + 3 * Math.min(importance(p) ?? 50, 100) / 100;
// Places essayées autour de la vraie valeur : surtout en hauteur, à peine de côté.
const ECARTS_RANG = [];
for (let dy = -300; dy <= 300; dy += 2) for (let dx = -9; dx <= 9; dx += 3) ECARTS_RANG.push([dx, dy]);
ECARTS_RANG.sort((a, b) => Math.abs(a[1]) + 1.6 * Math.abs(a[0]) - (Math.abs(b[1]) + 1.6 * Math.abs(b[0])) || a[1] - b[1]);

// Une marque qui se survole, se focalise et s'active au clavier comme au clic.
function marque(g, bulle, ouvrir) {
  g.addEventListener("pointerenter", e => { if (e.pointerType !== "touch") bulle(e.clientX, e.clientY); });
  g.addEventListener("pointerleave", leaveTip);
  g.addEventListener("focus", () => { if (LAST_TYPE !== "key") return; const b = g.getBoundingClientRect(); bulle(b.right, b.top); });
  g.addEventListener("blur", hideTip);
  g.addEventListener("click", ouvrir);
  g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ouvrir(); } });
  return g;
}
const montrerFiche = sel => { state.selected = sel; renderDetail(); revealDetail(); };
function pointRang(p, x, y, r, k) {
  const g = el("g", { class: "sj-point", tabindex: "0", role: "button", "aria-label": `${candName(p.c)} : ${maskText(p.title) || p.id}` });
  g.dataset.id = p.id;
  el("circle", { cx: x, cy: y, r }, g);
  return marque(g, (cx, cy) => showTip(cx, cy, { title: maskText(p.title), ancre: g, rows: [{ k, v: AXES[k].get(p) }], foot: "Cliquer pour la fiche" }),
    () => { hideTip(); goToProp({ key: p.c + "|" + p.t }, p); revealDetail(); });
}
// Écarte un point trop proche des précédents, surtout en hauteur.
function placerPoint(pt, poses, W) {
  pt.x = pt.x0; pt.y = 0;
  for (const [dx, dy] of ECARTS_RANG) {
    const x = Math.min(W - pt.r - 1, Math.max(pt.r + 1, pt.x0 + dx));
    if (poses.every(q => (x - q.x) ** 2 + (dy - q.y) ** 2 >= (pt.r + q.r + .6) ** 2)) { pt.x = x; pt.y = dy; break; }
  }
  poses.push(pt);
}

// Une rangée : l'étoile au centre des propositions notées (même calcul que sur la carte), les autres à droite.
function dessinerRang(zone, hors, c, props, k) {
  const [lo, hi] = AXES[k].range, W = zone.clientWidth, M = 12;
  const xDe = v => M + (v - lo) / (hi - lo) * (W - 2 * M);
  const notes = props.filter(p => AXES[k].get(p) != null), sans = props.filter(p => AXES[k].get(p) == null);
  const centre = stats(axisVals(notes, k));
  const poses = centre ? [{ x: xDe(centre.c), y: 0, r: 10 }] : [];
  const pts = notes.map(p => ({ p, x0: xDe(AXES[k].get(p)), r: rayonPoint(p) })).sort((a, b) => b.r - a.r);
  for (const pt of pts) placerPoint(pt, poses, W);
  const wh = hors.clientWidth, pas = 13, colonnes = Math.max(1, Math.floor(wh / pas)), hHors = Math.ceil(sans.length / colonnes) * pas + 6;
  const H = Math.ceil(Math.max(32, hHors, ...pts.map(pt => 2 * (Math.abs(pt.y) + pt.r) + 8)));
  const svg = el("svg", { width: W, height: H }), cy = H / 2;
  for (const b of bandMarks(k).bounds) el("line", { class: "repere", x1: xDe(b), x2: xDe(b), y1: 0, y2: H }, svg);
  if (centre) {
    for (const pt of pts) el("line", { class: "brin", x1: xDe(centre.c), y1: cy, x2: pt.x, y2: cy + pt.y }, svg);
    const a = el("path", { class: "sj-astre", d: etoileBranches(10, 4.4), transform: `translate(${xDe(centre.c)} ${cy})` }, svg);
    el("title", {}, a).textContent = `${candName(c)} : ${qual(k, centre.c)}, au centre de ${nbProps(notes.length)}`;
    a.addEventListener("click", () => montrerFiche({ cand: c }));
  }
  for (const pt of pts) svg.append(pointRang(pt.p, pt.x, cy + pt.y, pt.r, k));
  zone.append(svg);
  if (!sans.length) return;
  const h = el("svg", { width: wh, height: H }), haut = (H - hHors + 6) / 2;
  sans.forEach((p, i) => h.append(pointRang(p, (i % colonnes) * pas + pas / 2, haut + Math.floor(i / colonnes) * pas + pas / 2, Math.min(rayonPoint(p), 5.4), k)));
  hors.append(h);
}

// ---------- sans sujet : la constellation sur un seul axe ----------
// Une rangée par candidat, son étoile (même calcul que sur la carte) ; ses pastilles de thème avec « + thèmes », ou quand
// il est choisi.
const candSel = () => { const s = state.selected || {}; return s.cand || (s.prop && D.proposals.find(p => p.id === s.prop)?.c) || (s.star && s.star.split("|")[0]) || ""; };
let RANG_DEPLIE = "";

function pastilleRang(s, x, y, k) {
  const couleur = candColor(s.c), nom = `${candName(s.c)} · ${themeName(s.t)}`;
  const g = el("g", { class: "sj-pastille", tabindex: "0", role: "button", transform: `translate(${x} ${y})`, "aria-label": nom });
  g.dataset.key = s.key;
  if (state.pictos) { el("circle", { r: 9, fill: "var(--surface-1)", stroke: couleur, "stroke-width": 2 }, g); pictoSvg(g, s.t, couleur); }
  else el("circle", { r: 5, fill: couleur, stroke: "var(--surface-1)", "stroke-width": 1.5 }, g);
  return marque(g, (cx, cy) => showTip(cx, cy, { title: nom, c: s.c, ancre: g, rows: s.sx ? [{ k, v: s.sx.c }] : [], foot: `${nbProps(s.n)} sur ce thème. Cliquer pour les voir.` }),
    () => { hideTip(); montrerFiche({ star: s.key }); });
}
function astreRang(c, centre, fragile, x, y, k) {
  const a = el("path", { class: "sj-astre" + (fragile ? " fragile" : ""), d: etoileBranches(10, 4.4), transform: `translate(${x} ${y})`, tabindex: "0", role: "button" });
  const nom = centre == null ? `${candName(c)} : pas de position sur cet axe`
    : `${candName(c)} : ${qual(k, centre)}, tous thèmes réunis${fragile ? " (peu de propositions : position fragile)" : ""}`;
  a.setAttribute("aria-label", nom); el("title", {}, a).textContent = nom;
  const ouvrir = () => montrerFiche({ cand: c });
  a.addEventListener("click", ouvrir);
  a.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ouvrir(); } });
  return a;
}
function dessinerRangThemes(zone, hors, c, ss, k, ouvert) {
  const [lo, hi] = AXES[k].range, W = zone.clientWidth, M = 12;
  const xDe = v => M + (v - lo) / (hi - lo) * (W - 2 * M);
  const notes = ss.filter(s => s.sx), sans = ouvert ? ss.filter(s => !s.sx) : [];
  const centre = !notes.length ? null : COMPOSITES[k] ? centreOf(ss, k) : stats(notes.map(s => [s.sx.c, themeWeight(s, s.sx.n)])).c;
  const poses = centre == null ? [] : [{ x: xDe(centre), y: 0, r: 11 }];
  const pts = ouvert ? notes.map(s => ({ s, x0: xDe(s.sx.c), r: 9, poids: themeWeight(s, s.sx.n) })).sort((a, b) => b.poids - a.poids) : [];
  for (const pt of pts) placerPoint(pt, poses, W);
  const wh = hors.clientWidth, pas = 20, colonnes = Math.max(1, Math.floor(wh / pas)), hHors = Math.ceil(sans.length / colonnes) * pas + 6;
  const H = Math.ceil(Math.max(30, hHors, ...pts.map(pt => 2 * (Math.abs(pt.y) + pt.r) + 6)));
  const svg = el("svg", { width: W, height: H }), cy = H / 2;
  for (const b of bandMarks(k).bounds) el("line", { class: "repere", x1: xDe(b), x2: xDe(b), y1: 0, y2: H }, svg);
  if (centre != null) {
    for (const pt of pts) el("line", { class: "brin", x1: xDe(centre), y1: cy, x2: pt.x, y2: cy + pt.y }, svg);
    svg.append(astreRang(c, centre, fiabilite(ss, k) < SEUIL_FRAGILE, xDe(centre), cy, k));
  }
  for (const pt of pts) svg.append(pastilleRang(pt.s, pt.x, cy + pt.y, k));
  zone.append(svg);
  if (!sans.length && centre != null) return;
  const h = el("svg", { width: wh, height: H }), haut = (H - hHors + 6) / 2;
  if (centre == null) h.append(astreRang(c, null, true, wh / 2, H / 2, k));
  sans.forEach((s, i) => h.append(pastilleRang(s, (i % colonnes) * pas + pas / 2, haut + Math.floor(i / colonnes) * pas + pas / 2, k)));
  hors.append(h);
}

// ---------- la vue ----------
let LARGEUR_RANGEES = 0;
// sans sujet ni recherche assez étroite : une étoile par candidat et par thème ; sinon un point par proposition
const rangeesParThemes = vus => !state.sujets.length && !(searchWords().length && vus.length <= SEARCH_MAX_POINTS);
function dessinerRangees() {
  const box = $("rangeesView"), defile = box.scrollTop;
  const surAxe = document.activeElement === box.querySelector(".sj-axe select");  // flèches sur la liste fermée : garder le focus
  box.replaceChildren();
  const k = state.x, u = uiOf(k), [lo, hi] = AXES[k].range;
  const vus = visibleProps();  // les nombres par axe suivent les candidats affichés
  const parThemes = rangeesParThemes(vus);
  RANG_DEPLIE = candSel();

  bandeauChoix(box);  // qui est choisi, comme au-dessus de la carte
  const tete = creer("div", "sj-tete"), lab = creer("label", "sj-axe", "Axe"), select = creer("select");
  for (const [a, n] of AXES_RANGEES.filter(a => AXES[a]).map(a => [a, vus.filter(p => AXES[a].get(p) != null).length])
    .filter(([a, n]) => n || a === k).sort((a, b) => b[1] - a[1])) select.append(new Option(`${uiOf(a).title} (${n} sur ${vus.length})`, a));
  if (!AXES_RANGEES.includes(k)) select.prepend(new Option(uiOf(k).title, k));  // un axe de la carte absent de cette liste
  select.value = k;
  select.addEventListener("change", () => { if (select.value === state.y) state.y = state.x; state.x = select.value; reglerAxes(); render(); });
  lab.append(select); tete.append(lab);
  if (parThemes) {
    const seg = creer("span", "seg sj-marques"); seg.setAttribute("role", "group"); seg.setAttribute("aria-label", "Marques affichées");
    for (const [val, texte] of [[false, "Candidats"], [true, "+ thèmes"]]) {
      const b = bouton(texte, () => { state.etoilesThemes = val; $("etoilesThemes").checked = val; render(); }, "");
      b.setAttribute("aria-pressed", String(state.etoilesThemes === val)); seg.append(b);
    }
    tete.append(seg);
  }
  box.append(tete);
  box.append(creer("p", "muted sj-emploi", parThemes
    ? "Une rangée par candidat, dans l’ordre alphabétique. L’étoile : sa position sur cet axe, tous thèmes réunis. Cliquer un nom déplie ses thèmes, une pastille chacun."
    : "Une rangée par candidat, dans l’ordre alphabétique. Un point par proposition, plus gros selon sa place dans le programme ; l’étoile marque leur centre. Les points trop proches sont écartés."));
  if (!parThemes) box.append(creer("p", "sj-alerte", "Deux points voisins peuvent défendre des avis opposés : l’axe est général, il ne dit pas qui est pour ou contre."));

  const rang = (classe = "sj-rang") => creer("div", classe);
  const echelle = rang("sj-rang sj-echelle"), axe = creer("div", "sj-axe-zone");
  axe.append(creer("span", "sj-pole g", "← " + u.poles[0]), creer("span", "sj-pole d", u.poles[1] + " →"));
  for (const [v, texte] of bandMarks(k).labels) {
    const b = creer("span", "sj-bande", texte), f = (v - lo) / (hi - lo);
    b.style.left = `calc(12px + (100% - 24px) * ${f})`; axe.append(b);
  }
  echelle.append(creer("span"), axe, creer("span", "sj-hors-titre", "sans rapport avec cet axe"));
  box.append(echelle);

  const dessins = [];
  for (const [c, props] of parCandidat(vus)) {
    const r = rang(); r.dataset.c = c; r.style.setProperty("--cand", candColor(c));
    const nom = bouton("", () => montrerFiche({ cand: c }), "sj-rang-nom");
    nom.title = parThemes ? "Ouvrir sa fiche et déplier ses thèmes" : "Ouvrir sa fiche";
    nom.append(etoileEl(c), creer("span", "", nomCourtListe(c)));
    const zone = creer("div", "sj-zone"), hors = creer("div", "sj-hors");
    zone.style.setProperty("--fond", gradientCss(k));
    r.append(nom, zone, hors); box.append(r);
    dessins.push([zone, hors, c, props]);
  }
  for (const [zone, hors, c, props] of dessins) {
    if (parThemes) dessinerRangThemes(zone, hors, c, LAST_STARS.filter(s => s.c === c), k, state.etoilesThemes || c === RANG_DEPLIE);
    else dessinerRang(zone, hors, c, props, k);
  }
  if (!dessins.length) box.append(creer("p", "muted", state.sujets.length ? "Aucun candidat affiché n’a de proposition sur ce sujet." : "Aucune proposition à montrer."));
  LARGEUR_RANGEES = box.clientWidth; box.scrollTop = defile;
  if (surAxe) select.focus({ preventScroll: true });
}
function marquerRangees() {
  const box = $("rangeesView"), sel = state.selected || {}, c = candSel();
  for (const g of box.querySelectorAll(".sj-point")) g.classList.toggle("sel", g.dataset.id === sel.prop);
  for (const g of box.querySelectorAll(".sj-pastille")) g.classList.toggle("sel", g.dataset.key === sel.star);
  for (const r of box.querySelectorAll(".sj-rang[data-c]")) r.classList.toggle("sel", r.dataset.c === c);
}
// Survol dans la fiche : le point, sinon la pastille de son thème, sinon l'étoile du candidat ; sa rangée se teinte, et la
// liste défile jusqu'à elle si elle est hors de la vue (la page, elle, ne bouge pas).
let VOIR_RANG_T = 0;
function flashRang(points, on, starKey) {
  const box = $("rangeesView");
  clearTimeout(VOIR_RANG_T);
  if (on) for (const m of box.querySelectorAll(".flash")) signalerMarque(m, false);  // une seule marque signalée à la fois
  let cibles = points.filter(g => box.contains(g));
  if (!cibles.length && starKey) {
    const marque = box.querySelector(`.sj-pastille[data-key="${CSS.escape(starKey)}"]`)
      || box.querySelector(`.sj-rang[data-c="${CSS.escape(starKey.split("|")[0])}"] .sj-astre`);
    cibles = marque ? [marque] : [];
  }
  for (const m of cibles) signalerMarque(m, on);
  const rang = cibles[0]?.closest(".sj-rang");
  for (const r of box.querySelectorAll(".sj-rang.vise")) r.classList.toggle("vise", !!r.querySelector(".flash"));
  if (!on || !rang) return;
  rang.classList.add("vise");
  VOIR_RANG_T = setTimeout(() => voirRang(rang), 200);  // après un court arrêt : parcourir une liste ne fait pas défiler
}
function voirRang(rang) {
  const box = $("rangeesView");
  if (box.scrollHeight <= box.clientHeight || !rang.isConnected) return;
  const b = box.getBoundingClientRect(), r = rang.getBoundingClientRect(), haut = b.top + box.querySelector(".sj-echelle").offsetHeight;
  if (r.top >= haut && r.bottom <= b.bottom) return;
  box.scrollBy({ top: r.top - haut - (b.bottom - haut - r.height) / 2, behavior: reducedMotion() ? "auto" : "smooth" });
}
// Après la fiche : la rangée du candidat choisi se déplie, la sélection se marque.
function suivreRangees() {
  if (forme() !== "rangees") return;
  if (!state.sujets.length && $("rangeesView").clientWidth && candSel() !== RANG_DEPLIE) dessinerRangees();
  marquerRangees();
}
// Sans sujet ni fiche ouverte, le guide parle des rangées, pas de la carte.
const PAS_RANGEES = [
  ["Une rangée par candidat, un seul axe.", "Les deux pôles sont à gauche et à droite ; la liste « Axe » en choisit un autre."],
  ["L’étoile, c’est le candidat, tous thèmes réunis.", "Même calcul que sur la carte. Cliquez son nom : sa fiche s’ouvre et ses thèmes se déplient."],
  ["Une pastille ronde, c’est un candidat sur un thème.", "« + thèmes » les montre pour tous. Cliquez-en une pour voir ses propositions."],
  ["Une étoile pâle, en pointillés,", "repose sur peu de propositions : sa place peut encore beaucoup bouger."],
];
function guideRangees(box) {
  const pas = box.querySelector(".guide-pas");
  if (!pas) return;
  box.querySelector(".guide-titre").textContent = "Comment lire les rangées";
  pas.replaceChildren(...PAS_RANGEES.map(([fort, suite]) => { const li = creer("li"); li.append(creer("b", "", fort), " " + suite); return li; }));
  box.querySelector("details.guide-plus")?.remove();  // « Ce que montrent les formes » décrit la carte
}
function initRangees() {
  if (window.ResizeObserver) new ResizeObserver(() => {
    const box = $("rangeesView");
    if (box.clientWidth && Math.abs(box.clientWidth - LARGEUR_RANGEES) > 2) requestAnimationFrame(() => { dessinerRangees(); marquerRangees(); });
  }).observe($("rangeesView"));
}
