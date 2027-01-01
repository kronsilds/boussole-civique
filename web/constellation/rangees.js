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
  g.addEventListener("blur", () => { if (LAST_TYPE === "key") hideTip(); });
  g.addEventListener("click", ouvrir);
  g.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ouvrir(); } });
  return g;
}
function montrerFiche(sel) {
  state.selected = sel;
  renderDetail();
  // Au doigt, garder les marques qui viennent de se déployer sous les yeux.
  if (forme() !== "rangees" || !rangeesParThemes()) revealDetail();
}
function pointRang(p, x, y, r, k) {
  const g = el("g", { class: "sj-point", tabindex: "0", role: "button", "aria-label": `${candName(p.c)} : ${maskText(p.title) || p.id}` });
  g.dataset.id = p.id; g.dataset.sujet = p.st || ""; designe(g, "p:" + p.id);
  el("circle", { cx: x, cy: y, r }, g);
  const sujet = p.st && state.sujets.length !== 1 && sujets().has(p.st) ? ["Sujet · " + nomSujet(p.st)] : [];
  return marque(g, (cx, cy) => showTip(cx, cy, { title: maskText(p.title), ancre: g, rows: [{ k, v: AXES[k].get(p) }], paras: sujet, foot: "Cliquer pour la fiche" }),
    e => toucherProposition(e, g, { key: p.c + "|" + p.t }, p));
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
  // Un seul sujet : ses propositions partent de sa pastille ; sinon, de l’étoile du candidat.
  const sujet = state.sujets.length === 1 && !searchWords().length ? { id: state.sujets[0], props, n: props.length, st: centre } : null;
  const poses = centre ? [{ x: xDe(centre.c), y: 0, r: sujet ? rayonSujet(sujet.n) + 1 : 10 }] : [];
  const pts = notes.map(p => ({ p, x0: xDe(AXES[k].get(p)), r: rayonPoint(p) })).sort((a, b) => b.r - a.r);
  for (const pt of pts) placerPoint(pt, poses, W);
  const wh = hors.clientWidth, pas = 13, colonnes = Math.max(1, Math.floor(wh / pas)), hHors = Math.ceil(sans.length / colonnes) * pas + 6;
  const H = Math.ceil(Math.max(28, hHors, ...pts.map(pt => 2 * (Math.abs(pt.y) + pt.r) + 8)));
  const svg = el("svg", { width: W, height: H }), cy = H / 2;
  for (const b of bandMarks(k).bounds) el("line", { class: "repere", x1: xDe(b), x2: xDe(b), y1: 0, y2: H }, svg);
  if (centre) {
    for (const pt of pts) el("line", { class: "brin", pathLength: 1, "data-prop": pt.p.id, x1: xDe(centre.c), y1: cy, x2: pt.x, y2: cy + pt.y }, svg);
    svg.append(sujet ? pastilleSujet(c, sujet, xDe(centre.c), cy, k, true) : astreRang(c, centre.c, false, xDe(centre.c), cy, k, notes.length));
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
let RANG_DEPLIE = "", THEME_DEPLIE = "";

// Montrer la même pastille dans les rangées repliées sans modifier leur hauteur.
function comparerPastilles(t) {
  const box = $("rangeesView");
  box.querySelectorAll(".sj-apercu").forEach(g => g.remove());
  box.classList.toggle("sj-compare", !!t);
  for (const g of box.querySelectorAll(".sj-pastille")) g.classList.toggle("correspond", g.dataset.theme === t);
  if (!t || THEME_DEPLIE || !rangeesParThemes()) return;
  const [lo, hi] = AXES[state.x].range;
  for (const s of LAST_STARS) {
    if (s.t !== t) continue;
    const r = box.querySelector('.sj-rang[data-c="' + CSS.escape(s.c) + '"]');
    if (!r || r.querySelector(".sj-pastille")) continue;
    const zone = r.querySelector(s.sx ? ".sj-zone" : ".sj-hors");
    const x = s.sx ? 12 + (s.sx.c - lo) / (hi - lo) * (zone.clientWidth - 24) : zone.clientWidth / 2;
    const svg = el("svg", { class: "sj-apercu", width: "100%", height: "100%", "aria-hidden": "true" });
    svg.append(pastilleRang(s, x, zone.clientHeight / 2, state.x, true));
    zone.append(svg);
  }
}
function pastilleRang(s, x, y, k, apercu = false) {
  const couleur = candColor(s.c), nom = `${candName(s.c)} · ${themeName(s.t)}`;
  const g = el("g", { class: "sj-pastille", tabindex: "0", role: "button", transform: `translate(${x} ${y})`, "aria-label": nom });
  g.dataset.key = s.key; g.dataset.theme = s.t; if (!apercu) designe(g, "t:" + s.t);
  if (state.pictos) { el("circle", { r: 9, fill: "var(--surface-1)", stroke: couleur, "stroke-width": 2 }, g); pictoSvg(g, s.t, couleur); }
  else el("circle", { r: 5, fill: couleur, stroke: "var(--surface-1)", "stroke-width": 1.5 }, g);
  if (apercu) { g.removeAttribute("tabindex"); g.classList.add("correspond"); return g; }
  return marque(g, (cx, cy) => showTip(cx, cy, { title: nom, c: s.c, ancre: g, rows: s.sx ? [{ k, v: s.sx.c }] : [], foot: sujets().size ? `${nbProps(s.n)}, ${new Set(s.props.map(p => p.st)).size} sujets. Cliquer pour les déployer.` : `${nbProps(s.n)} sur ce thème. Cliquer pour les voir.` }),
    () => { hideTip(); montrerFiche({ star: s.key }); });
}
function astreRang(c, centre, fragile, x, y, k, n) {
  const a = el("path", { class: "sj-astre" + (fragile ? " fragile" : ""), d: etoileBranches(10, 4.4), transform: `translate(${x} ${y})`, tabindex: "0", role: "button" });
  const nom = centre == null ? `${candName(c)} : pas de position sur cet axe`
    : `${candName(c)} : ${qual(k, centre)}, ${n ? "au centre de " + nbProps(n) : "tous thèmes réunis"}${fragile ? " (peu de propositions : position fragile)" : ""}`;
  a.setAttribute("aria-label", nom); el("title", {}, a).textContent = nom; designe(a, "c:" + c);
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
  const H = Math.ceil(Math.max(27, hHors, ...pts.map(pt => 2 * (Math.abs(pt.y) + pt.r) + 6)));
  const svg = el("svg", { width: W, height: H }), cy = H / 2;
  for (const b of bandMarks(k).bounds) el("line", { class: "repere", x1: xDe(b), x2: xDe(b), y1: 0, y2: H }, svg);
  if (centre != null) {
    for (const pt of pts) el("line", { class: "brin", pathLength: 1, x1: xDe(centre), y1: cy, x2: pt.x, y2: cy + pt.y }, svg);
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
let LARGEUR_RANGEES = 0, NIVEAU_RANG = "";
// Ce que montrent les rangées : quand cela change, les marques se déploient au lieu de se remplacer.
const niveauRangees = () => JSON.stringify([themeRangees(), state.sujets, rangeesParThemes(), themeRangees() ? "" : candSel(),
  state.etoilesThemes, state.propsSujets, [...RANGS_SUJETS]]);
// sans sujet ni recherche assez étroite : une étoile par candidat et par thème ; sinon un point par proposition
const rangeesParThemes = () => !state.sujets.length && !(searchWords().length && LAST_STARS.reduce((n, s) => n + s.n, 0) <= SEARCH_MAX_POINTS);
// Le thème appartient à toutes les rangées. Seule une proposition désigne son auteur.
function themeRangees() {
  if (state.list || forme() !== "rangees" || !rangeesParThemes()) return "";
  return state.selected?.theme || state.selected?.star?.split("|")[1] || "";
}
function themeCommun() {
  return !state.list && forme() === "carte" ? state.selected?.theme || "" : themeRangees();
}
function propositionsAffichees(props) {
  const t = themeCommun();
  return t ? props.filter(p => p.t === t) : props;
}
function dessinerRangees() {
  const box = $("rangeesView");
  const surAxe = document.activeElement?.classList?.contains("axe-bouton");  // garder le focus sur le bouton recréé
  box.classList.remove("sj-compare"); box.replaceChildren(); box.dataset.lot = state.sujets.length ? "c p" : "c";  // un thème ouvert a sa propre comparaison (comparerSujets)
  const k = state.x, u = uiOf(k), [lo, hi] = AXES[k].range;
  const vus = propositionsAffichees(visibleProps());  // les nombres par axe suivent les candidats affichés
  const parThemes = rangeesParThemes();
  RANG_DEPLIE = candSel();
  const ouvert = THEME_DEPLIE = themeRangees();

  const cands = [...parCandidat(vus)], avecSujets = parSujets();
  if (!state.sujets.length) preparerDeplies(avecSujets ? ouvert : "", cands.map(([c]) => c));  // un sujet ouvert : on retrouvera les mêmes en remontant
  if (avecSujets) ordonnerSujets(vus);

  bandeauChoix(box);  // qui est choisi, comme au-dessus de la carte
  // L'axe se choisit dans le même menu que les titres d'axe de la carte (groupes, nombres, aide de chaque axe).
  const reperes = creer("div", "sj-reperes"), tete = creer("div", "sj-tete"), select = creer("button", "axe-bouton");
  const notees = vus.filter(p => AXES[k].get(p) != null).length;
  select.type = "button"; select.dataset.axe = "x";
  select.setAttribute("aria-haspopup", "dialog"); select.setAttribute("aria-expanded", "false");
  select.setAttribute("aria-label", `Axe des rangées : ${u.title}${u.exp ? " (expérimental)" : ""}, ${nbFr(notees)} propositions notées sur ${nbFr(vus.length)}. Changer d’axe`);
  select.title = aideAxe(k) || "Changer d’axe";
  select.append(creer("span", "axe-bouton-lib", "Axe"), creer("span", "axe-bouton-nom", u.title),
    creer("span", "axe-bouton-n", `${nbFr(notees)} notées${u.exp ? " · expérimental" : ""}`));
  select.addEventListener("click", () => ouvrirChoixAxe("x", select));
  tete.append(select);
  if (ouvert) {
    const retour = bouton("", () => fermerFiche(versEnsemble), "sj-btn");
    retour.append(pictoEl(ouvert), themeName(ouvert) + " ×");
    retour.title = "Revenir aux thèmes";
    tete.append(retour);
    if (avecSujets) tete.append(choixMarques([[false, "Sujets"], [true, "+ propositions"]], "propsSujets"));
  } else if (parThemes) {
    tete.append(choixMarques([[false, "Candidats"], [true, "+ thèmes"]], "etoilesThemes"));
  } else tete.append(creer("span", "sj-emploi", "Un point par proposition. Deux points proches ne signifient pas un accord."));
  const conseil = (ouvert || state.sujets.length) && conseilAxe(vus);
  if (conseil) tete.append(conseil);
  tete.append(boutonAide());
  reperes.append(tete);
  if (avecSujets) (box.clientWidth <= 590 ? box : reperes).append(cleFormes(ouvert));  // téléphone : elle ne reste pas collée

  const rang = (classe = "sj-rang") => creer("div", classe);
  const echelle = rang("sj-rang sj-echelle"), axe = creer("div", "sj-axe-zone");
  axe.append(creer("span", "sj-pole g", "← " + u.poles[0]), creer("span", "sj-pole d", u.poles[1] + " →"));
  const poles = u.poles.map(t => (t || "").toLowerCase());
  for (const [v, texte] of bandMarks(k).labels) {
    if (poles.includes(texte.toLowerCase())) continue;  // déjà écrit au-dessus, au bout de l'échelle
    const b = creer("span", "sj-bande", texte), f = (v - lo) / (hi - lo);
    b.style.left = `calc(12px + (100% - 24px) * ${f})`; axe.append(b);
  }
  const hors = creer("span", "sj-hors-titre", "Hors axe");
  hors.title = "Sans note sur cet axe, pas nécessairement neutre";
  echelle.append(creer("span", "sj-libelle", "Candidat"), axe, hors);
  reperes.append(echelle); box.append(reperes);

  const dessins = [];
  for (const [c, props] of cands) {
    const r = partie(rang(), "c:" + c); r.dataset.c = c; r.style.setProperty("--cand", candColor(c));
    const nom = bouton("", () => avecSujets ? basculerRang(c) : montrerFiche({ cand: c }), "sj-rang-nom"), deplie = avecSujets && RANGS_SUJETS.has(c);
    r.classList.toggle("deplie", deplie);
    nom.title = parThemes ? "Ouvrir sa fiche et déplier ses thèmes" : "Ouvrir sa fiche";
    nom.append(etoileEl(c), creer("span", "", nomCourtListe(c)), creer("span", "sj-nombre", nbFr(props.length)));
    nom.setAttribute("aria-label", `${candName(c)} · ${nbProps(props.length)}`); designe(nom, "c:" + c);
    nom.title += ` · ${nbProps(props.length)}`;
    if (avecSujets) {
      nom.title = `${deplie ? "Replier" : "Lire un par un"} ses sujets sur ce thème · ${nbProps(props.length)}`;
      nom.setAttribute("aria-expanded", String(deplie));
    } else if (ouvert) nom.title = "Revenir aux thèmes de " + candName(c);
    const zone = creer("div", "sj-zone"), hors = creer("div", "sj-hors");
    zone.style.setProperty("--fond", gradientCss(k));
    if (deplie || (parThemes && !ouvert && RANG_DEPLIE === c && UNE_COLONNE.matches)) {
      const libelle = creer("div", "sj-rang-liens");
      libelle.append(nom, deplie ? bouton("Sa fiche", () => montrerFiche({ cand: c }), "linkbtn") : bouton("Fiche ↓", revealDetail, "linkbtn"));
      r.append(libelle);
    } else r.append(nom);
    r.append(zone, hors); box.append(r);
    dessins.push([r, zone, hors, c, props]);
  }
  box.style.setProperty("--nb-rangs", Math.max(1, dessins.length));
  for (const [r, zone, hors, c, props] of dessins) {
    if (avecSujets) dessinerRangSujets(r, zone, hors, c, props, k, ouvert);
    else if (parThemes && !ouvert) dessinerRangThemes(zone, hors, c, LAST_STARS.filter(s => s.c === c), k, state.etoilesThemes || c === RANG_DEPLIE);
    else dessinerRang(zone, hors, c, props, k);
  }
  if (!dessins.length) box.append(creer("p", "muted", "Aucune proposition dans cette sélection. Élargissez les filtres ou modifiez la recherche."));
  LARGEUR_RANGEES = box.clientWidth; NIVEAU_RANG = niveauRangees();
  if (surAxe) select.focus({ preventScroll: true });
}
// Deux boutons : le niveau affiché, ou aussi celui d'en dessous.
function choixMarques(choix, reglage) {
  const seg = creer("span", "seg sj-marques"); seg.setAttribute("role", "group"); seg.setAttribute("aria-label", "Marques affichées");
  for (const [val, texte] of choix) {
    const b = bouton(texte, () => { state[reglage] = val; if ($(reglage)) $(reglage).checked = val; render(); }, "");
    b.setAttribute("aria-pressed", String(state[reglage] === val)); seg.append(b);
  }
  return seg;
}
function marquerRangees() {
  const box = $("rangeesView"), sel = state.selected || {}, c = candSel();
  for (const g of box.querySelectorAll(".sj-point")) { const ici = g.dataset.id === sel.prop; g.classList.toggle("sel", ici); if (ici || g._repere) marquerOuverte(g, ici); }
  for (const l of box.querySelectorAll(".brin[data-prop]")) l.classList.toggle("sel", l.dataset.prop === sel.prop);
  for (const g of box.querySelectorAll(".sj-pastille")) g.classList.toggle("sel", g.dataset.key === sel.star);
  for (const r of box.querySelectorAll(".sj-rang[data-c]")) r.classList.toggle("sel", r.dataset.c === c);
}
// Au survol, signaler la marque en place. Seul un choix explicite peut déplacer la page.
function flashRang(points, on, starKey) {
  const box = $("rangeesView");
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
}
function suivreRangees(source) {
  if (forme() !== "rangees") return;
  const box = $("rangeesView"), prop = state.selected?.prop, c = source?.split("|")[0] || candSel();
  // Une proposition ouverte d'ailleurs, dont la rangée est repliée : la déplier pour montrer son point.
  if (prop && parSujets() && themeRangees() === THEME_DEPLIE && !box.querySelector(`.sj-point[data-id="${CSS.escape(prop)}"]`)) RANGS_SUJETS.add(c);
  if (box.clientWidth && !state.sujets.length && rangeesParThemes() && niveauRangees() !== NIVEAU_RANG) {
    changerRangees(c);
    actualiserNombre(propositionsAffichees(visibleProps()));
  }
  marquerRangees();
}
// Sans sujet ni fiche ouverte, le guide parle des rangées, pas de la carte.
const PAS_RANGEES = [
  ["Une étoile par candidat.", "Ouvrez son nom pour voir sa fiche et déplier ses thèmes."],
  ["Une pastille par thème.", "« + thèmes » les montre pour tous. Survolez une pastille pour comparer les positions. Cliquez : ses sujets se déploient, puis leurs propositions."],
  ["Le nombre à côté du nom", "compte les propositions dans la sélection, même sans note sur cet axe."],
  ["Une étoile en pointillés", "repose sur peu de propositions. Sa position est fragile."],
];
function guideRangees(box) {
  const pas = box.querySelector(".guide-pas");
  if (!pas) return;
  box.querySelector(".guide-titre").textContent = "Lire les rangées";
  const conseils = themeRangees() ? [
    ["Une rangée par candidat.", "Comparez les propositions sur le même axe."],
    ["Un point par proposition.", "Sélectionnez-le pour lire la citation et sa source."],
    ["Sans note sur cet axe", "les propositions restent visibles en marge."]
  ] : PAS_RANGEES;
  pas.replaceChildren(...conseils.map(([fort, suite]) => { const li = creer("li"); li.append(creer("b", "", fort), " " + suite); return li; }));
  box.querySelector("details.guide-plus")?.remove();  // « Ce que montrent les formes » décrit la carte
}
function initRangees() {
  if (window.ResizeObserver) new ResizeObserver(() => {
    const box = $("rangeesView");
    if (box.clientWidth && Math.abs(box.clientWidth - LARGEUR_RANGEES) > 2) requestAnimationFrame(() => { dessinerRangees(); marquerRangees(); rendreFocus(); });
  }).observe($("rangeesView"));
}
