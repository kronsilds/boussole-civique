"use strict";
// ---------- Rangées : un thème ouvert, ses sujets, leurs propositions ----------
// Même grammaire que la carte, un cran plus bas : la pastille du thème reste où elle était, ses sujets s'en déploient au bout
// d'une branche (un rond et le nombre de propositions), puis les propositions au bout d'une brindille. Un candidat déplié a
// une ligne par sujet, avec son nom ; les autres gardent leurs sujets sur une seule ligne, pour se comparer.
// Ouvrir un sujet, c'est choisir ce sujet (state.sujets) : même fil d'Ariane, même adresse et même colonne de droite.

const RANGS_SUJETS = new Set();  // candidats dépliés dans le thème ouvert
let RANGS_THEME = "";            // thème pour lequel ils l'ont été
let RANG_SOURCE = "";            // candidat dont une marque vient d'être ouverte : sa rangée reste sous les yeux
let ORDRE_SUJETS = new Map();    // rang de chaque sujet dans le thème, tous candidats affichés : même ordre partout

const nomSujet = id => sujets().get(id)?.label || "Autres propositions";
const parSujets = () => !!themeRangees() && sujets().size > 0;
const rayonSujet = n => clamp(7.6 + Math.sqrt(n) * .55, 8.5, 13);
function ordonnerSujets(props) {
  const n = new Map();
  for (const p of props) n.set(p.st || "", (n.get(p.st || "") || 0) + 1);
  ORDRE_SUJETS = new Map([...n].sort((a, b) => b[1] - a[1] || nomSujet(a[0]).localeCompare(nomSujet(b[0]), "fr")).map(([id], i) => [id, i]));
  return n;
}
// Les propositions d'un candidat, réunies par sujet ; st : leur centre sur l'axe (null : aucune n'y est notée).
function sujetsDe(props, k) {
  const m = new Map();
  for (const p of props) (m.get(p.st || "") || m.set(p.st || "", []).get(p.st || "")).push(p);
  return [...m].map(([id, ps]) => ({ id, props: ps, n: ps.length, st: k ? stats(axisVals(ps, k)) : null }))
    .sort((a, b) => (ORDRE_SUJETS.get(a.id) ?? 1e3) - (ORDRE_SUJETS.get(b.id) ?? 1e3) || b.n - a.n);
}
// Déplié : la rangée d'où l'on vient ; toutes quand on en compare trois au plus.
function preparerDeplies(theme, cands) {
  if (theme === RANGS_THEME) return;
  RANGS_THEME = theme; RANGS_SUJETS.clear();
  if (!theme) return;
  if (cands.length <= 3) for (const c of cands) RANGS_SUJETS.add(c);
  else if (RANG_SOURCE) RANGS_SUJETS.add(RANG_SOURCE);
  else if (state.selected?.prop) RANGS_SUJETS.add(candSel());  // lien vers une proposition : montrer son point
}
function basculerRang(c) {
  hideTip();
  if (!RANGS_SUJETS.delete(c)) RANGS_SUJETS.add(c);
  changerRangees(c, ".sj-rang-nom");
  marquerRangees();
}
// L'axe ne change pas : les marques se déploient depuis leur place.
function ouvrirSujet(id, c = "") {
  hideTip();
  if (!sujets().has(id)) return;
  if (forme() !== "rangees" || state.list) return choisirSujets([id]);
  RANG_SOURCE = c;
  state.sujets = [id]; state.selected = null; state.zoom = null; USER_CAM = false;
  state.hiddenThemes.delete(sujets().get(id).t);
  render();
}

// ---------- les marques ----------
function resumeSujet(g) {
  const tete = [...g.props].sort((a, b) => (importance(b) || 0) - (importance(a) || 0))[0], titre = maskText(tete.title) || tete.id;
  return g.n === 1 ? `Une proposition : ${titre}` : `${g.n} propositions, dont : ${titre}`;
}
// moyeu : le sujet ouvert, au centre de ses propositions
function pastilleSujet(c, g, x, y, k, moyeu = false) {
  const nom = `${candName(c)} · ${nomSujet(g.id)}`, r = rayonSujet(g.n);
  const e = el("g", { class: "sj-sujet" + (moyeu ? " sj-moyeu" : ""), tabindex: "0", role: "button", transform: `translate(${x} ${y})`,
    "aria-label": `${nom} : ${nbProps(g.n)}` });
  e.dataset.key = c + "|" + g.id; e.dataset.sujet = g.id; e._groupe = g; e._xy = [x, y];
  el("circle", { r }, e);
  el("text", { "text-anchor": "middle", dy: ".35em", "pointer-events": "none" }, e).textContent = g.n;
  if (!moyeu) {
    e.addEventListener("pointerenter", ev => { if (ev.pointerType !== "touch") comparerSujets(g.id); });
    e.addEventListener("pointerleave", () => comparerSujets(null));
    e.addEventListener("focus", () => { if (LAST_TYPE === "key") comparerSujets(g.id); });
    e.addEventListener("blur", () => comparerSujets(null));
  }
  return marque(e, (cx, cy) => showTip(cx, cy, { title: nom, c, ancre: e,
    rows: [{ k, v: g.st?.c ?? null, range: g.st && g.n > 1 ? [g.st.lo, g.st.hi] : null, vide: "sans note" }], paras: [resumeSujet(g)],
    foot: moyeu ? "Le sujet, au centre de ses propositions. Cliquer pour la fiche du candidat." : "Cliquer pour comparer tous les candidats sur ce sujet." }),
    () => { hideTip(); if (moyeu) montrerFiche({ cand: c }); else if (g.id) ouvrirSujet(g.id, c); else basculerRang(c); });
}
// La pastille du thème ouvert : pleine, au même endroit que dans les rangées par thème.
function moyeuTheme(c, t, x, y, k, st, n, ns) {
  const couleur = candColor(c), nom = `${candName(c)} · ${themeName(t)}`, ouvert = RANGS_SUJETS.has(c);
  const e = el("g", { class: "sj-pastille sj-moyeu", tabindex: "0", role: "button", transform: `translate(${x} ${y})`, "aria-expanded": String(ouvert), "aria-label": nom });
  e.dataset.key = c + "|" + t; e.dataset.theme = t;
  el("circle", { r: 11, fill: couleur, stroke: "var(--surface-1)", "stroke-width": 1.5 }, e);
  pictoSvg(e, t, "var(--surface-1)");
  return marque(e, (cx, cy) => showTip(cx, cy, { title: nom, c, ancre: e, rows: st ? [{ k, v: st.c }] : [],
    paras: [`${nbProps(n)}, ${ns} sujet${ns > 1 ? "s" : ""}.`], foot: ouvert ? "Cliquer pour replier ses sujets." : "Cliquer pour lire ses sujets un par un." }),
    () => basculerRang(c));
}

// ---------- une rangée ----------
const tracer = (classe, sujet, x1, y1, x2, y2, g) => { el("line", { class: classe, pathLength: 1, x1, y1, x2, y2, "data-sujet": sujet }, g); };
function dessinerRangSujets(r, zone, hors, c, props, k, t) {
  const [lo, hi] = AXES[k].range, W = zone.clientWidth, wh = hors.clientWidth, M = 12;
  const xDe = v => M + (v - lo) / (hi - lo) * (W - 2 * M), centre = stats(axisVals(props, k));
  const groupes = sujetsDe(props, k), ouvert = RANGS_SUJETS.has(c), etroit = r.clientWidth <= 550;
  const svg = el("svg", { width: W }), traits = el("g", {}, svg), marques = el("g", {}, svg);
  const cote = el("svg", { width: wh }), xc = centre && xDe(centre.c);
  const val = p => AXES[k].get(p), pointsDe = ps => ps.map(p => ({ p, x0: xDe(val(p)), r: rayonPoint(p) })).sort((a, b) => b.r - a.r);
  let H, yMoyeu;
  // Points sans note, en grille, dans la marge ; rend leur hauteur.
  const PAS = 13, colonnes = Math.max(1, Math.floor(wh / PAS)), decal = n => (wh - Math.min(colonnes, n) * PAS) / 2;
  const grille = (ps, y) => ps.forEach((p, i) => cote.append(pointRang(p, decal(ps.length) + (i % colonnes) * PAS + PAS / 2, y + Math.floor(i / colonnes) * PAS + PAS / 2, Math.min(rayonPoint(p), 5.4), k)));
  const hGrille = n => Math.ceil(n / colonnes) * PAS;

  if (ouvert) {
    // Le nom de chaque sujet, dans la colonne des noms (au-dessus de sa ligne sur un écran étroit) ; un nom long agrandit sa ligne.
    const lignes = groupes.map(g => {
      const ligne = creer("div", "sj-sujet-ligne"), nom = bouton("", () => ouvrirSujet(g.id, c), "sj-sujet-nom");
      ligne.dataset.sujet = g.id;
      nom.append(creer("span", "", nomSujet(g.id)));
      nom.title = g.id ? "Comparer tous les candidats sur ce sujet" : "Propositions sans sujet";
      nom.setAttribute("aria-label", `${nomSujet(g.id)} · ${candName(c)} : ${nbProps(g.n)}. ${nom.title}`);
      surSujet(nom, g.id);
      ligne.append(nom); r.append(ligne);
      return ligne;
    });
    const hNoms = lignes.map(l => l.firstChild.firstChild.offsetHeight);
    yMoyeu = 20; H = Math.max(etroit ? 46 : 52, r.querySelector(".sj-rang-liens").offsetHeight + 6);
    groupes.forEach((g, i) => {
      const pts = pointsDe(g.props.filter(p => val(p) != null)), sans = g.props.filter(p => val(p) == null), R = rayonSujet(g.n);
      const poses = g.st ? [{ x: xDe(g.st.c), y: 0, r: R + 1 }] : [];
      for (const pt of pts) placerPoint(pt, poses, W);
      const hSans = hGrille(sans.length) + (g.st ? 0 : 2 * R + 4);
      const demi = Math.ceil(Math.max(etroit ? 15 : Math.max(21, hNoms[i] / 2 + 5), hSans / 2 + 4, ...pts.map(pt => Math.abs(pt.y) + pt.r + 4)));
      const haut = H, y = haut + (etroit ? 22 : 0) + demi;
      H = y + demi;
      lignes[i].style.top = haut + "px"; lignes[i].style.height = H - haut + "px";
      if (g.st) {
        const x = xDe(g.st.c);
        tracer("branche", g.id, xc, yMoyeu, x, y, traits);
        for (const pt of pts) { tracer("brin", g.id, x, y, pt.x, y + pt.y, traits); marques.append(pointRang(pt.p, pt.x, y + pt.y, pt.r, k)); }
        marques.append(pastilleSujet(c, g, x, y, k));
        grille(sans, y - hSans / 2);
      } else {
        cote.append(pastilleSujet(c, g, wh / 2, y - hSans / 2 + R, k));
        grille(sans, y - hSans / 2 + 2 * R + 4);
      }
    });
    H += 6;
  } else {
    const poses = centre ? [{ x: xc, y: 0, r: 12 }] : [], notes = groupes.filter(g => g.st), sans = groupes.filter(g => !g.st);
    const ps = notes.map(g => ({ g, x0: xDe(g.st.c), r: rayonSujet(g.n) + 1 })).sort((a, b) => b.r - a.r);
    for (const pt of ps) placerPoint(pt, poses, W);
    const tous = state.propsSujets ? pointsDe(props.filter(p => val(p) != null)) : [], sansNote = state.propsSujets ? props.filter(p => val(p) == null) : [];
    for (const pt of tous) placerPoint(pt, poses, W);
    const pas = 24, nc = Math.max(1, Math.floor(wh / pas)), hPast = Math.ceil(sans.length / nc) * pas, hHors = hPast + hGrille(sansNote.length);
    H = Math.ceil(Math.max(36, hHors + 6, ...[...ps, ...tous].map(pt => 2 * (Math.abs(pt.y) + pt.r) + 8)));
    yMoyeu = H / 2;
    const ou = new Map(ps.map(pt => [pt.g.id, pt]));
    for (const pt of ps) tracer("branche", pt.g.id, xc, yMoyeu, pt.x, yMoyeu + pt.y, traits);
    for (const pt of tous) {
      const s = ou.get(pt.p.st || "");
      tracer("brin", pt.p.st || "", s.x, yMoyeu + s.y, pt.x, yMoyeu + pt.y, traits);
      marques.append(pointRang(pt.p, pt.x, yMoyeu + pt.y, pt.r, k));
    }
    for (const pt of ps) marques.append(pastilleSujet(c, pt.g, pt.x, yMoyeu + pt.y, k));
    const haut = (H - hHors) / 2, marge = (wh - Math.min(nc, sans.length) * pas) / 2;
    sans.forEach((g, i) => cote.append(pastilleSujet(c, g, marge + (i % nc) * pas + pas / 2, haut + Math.floor(i / nc) * pas + pas / 2, k)));
    grille(sansNote, haut + hPast);
  }
  // Aucun sujet placé sur l'axe : la pastille du thème reste en marge avec eux, sans position inventée.
  if (centre) marques.append(moyeuTheme(c, t, xc, yMoyeu, k, centre, props.length, groupes.length));
  for (const s of [svg, cote]) s.setAttribute("height", H);
  for (const b of bandMarks(k).bounds) traits.prepend(el("line", { class: "repere", x1: xDe(b), x2: xDe(b), y1: 0, y2: H }));
  zone.append(svg); hors.append(cote);
}

// ---------- le même sujet dans toutes les rangées ----------
// Au survol d'un sujet (sa pastille, son nom, ou la liste de droite) : il ressort chez chacun et ses propositions se déploient
// autour de lui, sans changer la hauteur des rangées. Les candidats qui n'en parlent pas s'effacent.
function surSujet(b, id) {
  b.addEventListener("pointerenter", e => { if (e.pointerType !== "touch") signalerSujet(id); });
  b.addEventListener("pointerleave", () => signalerSujet(null));
  b.addEventListener("focus", () => { if (LAST_TYPE === "key") signalerSujet(id); });
  b.addEventListener("blur", () => signalerSujet(null));
}
function signalerSujet(id, c = "") {
  if (state.list) return;
  if (forme() === "rangees") { if (parSujets()) comparerSujets(id); }
  else if (forme() === "carte" && SCENE) for (const { g, s, line, q } of [...SCENE.props, ...SCENE.railProps]) {
    const hors = id != null && ((q.p.st || "") !== id || (c && s.c !== c));
    g.classList.toggle("hors-sujet", hors); line?.classList.toggle("hors-sujet", hors);
  }
}
function comparerSujets(id) {
  const box = $("rangeesView");
  box.querySelectorAll(".sj-apercu").forEach(e => e.remove());
  box.classList.toggle("sj-compare", id != null);
  for (const e of box.querySelectorAll("[data-sujet]")) e.classList.toggle("correspond", id != null && e.dataset.sujet === id);
  for (const r of box.querySelectorAll(".sj-rang[data-c]")) {
    r.classList.toggle("sans-sujet", id != null && !r.querySelector(".correspond"));
    if (id != null && !r.classList.contains("deplie") && !state.propsSujets) deployerApercu(r, id);
  }
}
function deployerApercu(r, id) {
  const e = r.querySelector(".sj-zone .sj-sujet.correspond"); if (!e) return;
  const k = state.x, [lo, hi] = AXES[k].range, zone = r.querySelector(".sj-zone"), W = zone.clientWidth, [x, y] = e._xy;
  const H = +zone.querySelector("svg").getAttribute("height"), svg = el("svg", { class: "sj-apercu", width: W, height: H, "aria-hidden": "true" });
  svg.style.top = (zone.clientHeight - H) / 2 + "px";
  const poses = [{ x, y: 0, r: rayonSujet(e._groupe.n) + 1 }], traits = el("g", {}, svg);
  for (const p of e._groupe.props) {
    const v = AXES[k].get(p); if (v == null) continue;
    const pt = { x0: 12 + (v - lo) / (hi - lo) * (W - 24), r: Math.min(rayonPoint(p), 4.4) };
    placerPoint(pt, poses, W);
    if (Math.abs(pt.y) > 60) continue;  // l'aperçu reste près de sa rangée
    tracer("brin", id, x, y, pt.x, y + pt.y, traits);
    const c = el("circle", { cx: pt.x, cy: y + pt.y, r: pt.r }, svg);
    if (!reducedMotion()) c.animate([{ translate: `${x - pt.x}px ${-pt.y}px` }, { translate: "0 0" }], { duration: 220, easing: "cubic-bezier(.2,.7,.25,1)" });
  }
  zone.append(svg);
}

// ---------- d'un niveau à l'autre ----------
// Chaque marque part de sa place d'avant ou, si elle n'existait pas, de celle dont elle sort : un sujet sort de son thème, une
// proposition suit la branche jusqu'à son sujet puis s'écarte de lui. Les rangées voisines accompagnent les hauteurs.
const DUREE = 420, ELAN = "cubic-bezier(.2,.7,.25,1)";
function cleMarque(g, c) {
  return g.classList.contains("sj-point") ? "p:" + g.dataset.id : g.classList.contains("sj-sujet") ? "s:" + g.dataset.key
    : g.classList.contains("sj-pastille") ? "t:" + g.dataset.key : "c:" + c;
}
function lireRangees(box) {
  const rangs = new Map();
  for (const r of box.querySelectorAll(".sj-rang[data-c]")) {
    const b = r.getBoundingClientRect(), c = r.dataset.c, places = new Map();
    for (const g of r.querySelectorAll(".sj-point, .sj-pastille, .sj-sujet, .sj-astre")) {
      if (g.closest(".sj-apercu")) continue;
      const a = g.getBoundingClientRect(), xy = [a.left + a.width / 2 - b.left, a.top + a.height / 2 - b.top];
      places.set(cleMarque(g, c), xy);
      if (g.matches(".sj-astre, .sj-moyeu")) places.set("centre", xy);
    }
    rangs.set(c, { r, haut: b.top, bas: b.bottom, places });
  }
  return rangs;
}
function changerRangees(c = "", focus = ".sj-sujet, .sj-point, .sj-pastille, .sj-rang-nom") {
  const box = $("rangeesView"), clavier = LAST_TYPE === "key" && box.contains(document.activeElement);
  const avant = lireRangees(box), sousTete = () => box.querySelector(".sj-reperes").getBoundingClientRect().bottom;
  // La rangée qu'on garde en place : celle qu'on vient d'ouvrir, sinon la première à l'écran.
  const repere = avant.has(c) ? c : [...avant].find(([, a]) => a.bas > sousTete())?.[0];
  dessinerRangees();
  RANG_SOURCE = "";
  const cible = box.querySelector(`.sj-rang[data-c="${CSS.escape(repere || "")}"]`);
  if (cible) {
    const ecart = cible.getBoundingClientRect().top - avant.get(repere).haut;
    if (Math.abs(ecart) > 1) window.scrollBy(0, ecart);
    if (repere === c) {  // montrer ce qui vient de s'ouvrir, sans recentrer
      const r = cible.getBoundingClientRect(), haut = sousTete();
      const dy = r.top < haut ? r.top - haut : Math.min(r.top - haut, Math.max(0, r.bottom + 14 - innerHeight));
      if (Math.abs(dy) > 1) window.scrollBy(0, dy);
    }
  }
  // Liste raccourcie : ne pas laisser l'écran sur ce qui suit les rangées.
  const b = box.getBoundingClientRect(), manque = innerHeight - 20 - b.bottom, cache = document.querySelector(".filters").offsetHeight + 8 - b.top;
  if (manque > 1 && cache > 1) window.scrollBy(0, -Math.min(manque, cache));
  if (clavier) [...focus.split(", ")].map(s => cible?.querySelector(s)).find(Boolean)?.focus({ preventScroll: true });
  if (!reducedMotion()) animerRangees(avant, lireRangees(box));
}
function animerRangees(avant, apres) {
  let reste = 600;  // au-delà, les marques prennent leur place sans mouvement
  for (const [c, { r, haut, bas, places }] of apres) {
    const a = avant.get(c);
    if (!a) { entree(r); continue; }
    if (Math.min(haut, a.haut) > innerHeight || Math.max(bas, a.bas) < 0) continue;
    if (Math.abs(a.haut - haut) > 1) r.animate([{ transform: `translateY(${a.haut - haut}px)` }, { transform: "none" }], { duration: DUREE, easing: ELAN });
    const change = [...places.keys()].some(cle => !a.places.has(cle));
    if (!change) continue;
    for (const g of r.querySelectorAll(".sj-point, .sj-pastille, .sj-sujet, .sj-astre")) {
      const cle = cleMarque(g, c), ici = places.get(cle), sienne = a.places.get(cle);
      if (!ici || reste-- <= 0) continue;
      const vers = xy => `${xy[0] - ici[0]}px ${xy[1] - ici[1]}px`;
      const point = g.classList.contains("sj-point"), sujet = point ? "s:" + c + "|" + (g.dataset.sujet || "") : "";
      const depart = sienne || a.places.get(sujet) || a.places.get("centre");
      if (!depart) { entree(g); continue; }
      const parent = !sienne && places.get(sujet);
      if (parent) g.animate([{ translate: vers(depart), opacity: .5, easing: ELAN }, { translate: vers(parent), opacity: .8, offset: .52, easing: ELAN }, { translate: "0 0", opacity: 1 }],
        { duration: 2 * DUREE });
      else if (Math.hypot(depart[0] - ici[0], depart[1] - ici[1]) > 1)
        g.animate([{ translate: vers(depart), opacity: sienne ? 1 : .2 }, { translate: "0 0", opacity: 1 }], { duration: DUREE, easing: ELAN });
    }
    const brins = r.querySelectorAll(".brin"), apres = r.querySelector(".branche") ? DUREE : 0;  // après les branches
    for (const l of r.querySelectorAll(".branche")) pousser(l, 0);
    for (const l of brins) {
      if (brins.length <= 150) pousser(l, apres);
      else l.animate([{ visibility: "hidden" }, { visibility: "hidden" }], { duration: apres + DUREE * .7 });  // trop nombreuses pour pousser sans à-coups
    }
  }
}
// Un trait qui pousse depuis son origine (pathLength = 1).
function pousser(l, delay) {
  if (!l.hasAttribute("pathLength")) return entree(l);
  l.animate([{ strokeDasharray: "0 1" }, { strokeDasharray: "1 0" }], { duration: DUREE, delay, easing: ELAN, fill: "backwards" });
}

// ---------- la tête des rangées et la colonne de droite ----------
// Les formes à l'écran, dessinées comme dans les rangées.
function cleFormes(theme) {
  const box = creer("div", "sj-cle");
  const forme = (texte, dessiner, suite) => {
    const s = creer("span"), svg = el("svg", { viewBox: "-9 -9 18 18", "aria-hidden": "true" });
    dessiner(svg); s.append(svg, texte); if (suite) s.append(creer("i", "", suite)); box.append(s);
  };
  if (theme) forme("le thème", s => { el("circle", { r: 8.4, class: "plein" }, s); const g = el("g", { transform: "scale(.8)" }, s); pictoSvg(g, theme, "var(--surface-1)"); });
  forme("un sujet", s => { el("circle", { r: 7.6 }, s); el("text", { "text-anchor": "middle", dy: ".35em" }, s).textContent = "5"; }, "et son nombre de propositions");
  forme("une proposition", s => el("circle", { r: 4, class: "plein" }, s));
  return box;
}
// Un sujet peu noté sur l'axe affiché : proposer celui où il l'est le plus.
function conseilAxe(props) {
  const n = k => props.filter(p => AXES[k].get(p) != null).length, ici = n(state.x);
  const [mieux, nb] = AXES_RANGEES.filter(k => AXES[k]).map(k => [k, n(k)]).sort((a, b) => b[1] - a[1])[0] || [];
  if (!mieux || mieux === state.x || ici >= props.length / 3 || nb < Math.max(3, 2 * ici)) return null;
  const b = bouton(`Voir sur « ${uiOf(mieux).title} »`, () => choisirAxe("x", mieux), "sj-btn sj-conseil");
  b.title = `${nbFr(nb)} propositions notées sur cet axe, contre ${nbFr(ici)} sur « ${uiOf(state.x).title} »`;
  return b;
}
// Thème ouvert, rien d'autre de choisi : la liste de ses sujets, qui sert de légende aux rangées.
function panneauTheme(box, t) {
  box.replaceChildren();
  const props = propositionsAffichees(visibleProps()), n = ordonnerSujets(props), cands = new Map();
  for (const p of props) (cands.get(p.st || "") || cands.set(p.st || "", new Set()).get(p.st || "")).add(p.c);
  const tete = creer("div", "detail-head"), titre = creer("h3", "fil-titre");
  titre.append(pictoEl(t), themeName(t));
  const quitter = bouton("×", () => fermerFiche(versEnsemble), "guide-fermer fiche-fermer");
  quitter.title = "Fermer le thème"; quitter.setAttribute("aria-label", quitter.title);
  tete.append(titre, quitter); box.head = tete; box.append(tete);
  const lien = state.masked ? null : creer("a", "", "Toutes les citations →");
  if (lien) lien.href = "/themes/" + t;
  ligneFiche(box, [nbProps(props.length), `${new Set(props.map(p => p.c)).size} candidats`], lien);
  box.append(creer("h4", "fiche-groupe", `Ses sujets · ${n.size}`));
  box.append(creer("p", "muted", TOUCH ? "Touchez un sujet pour comparer les candidats." : "Survolez un sujet pour le repérer chez chaque candidat. Cliquez pour voir toutes ses propositions."));
  const ul = creer("ul", "fiche-props sj-sujets");
  for (const id of ORDRE_SUJETS.keys()) {
    const li = creer("li"), b = bouton("", () => ouvrirSujet(id), "fiche-prop"), nc = cands.get(id).size;
    b.append(creer("span", "fp-titre", nomSujet(id)), creer("span", "fp-meta", `${n.get(id)} prop. · ${nc} candidat${nc > 1 ? "s" : ""}`));
    b.disabled = !id;
    surSujet(b, id); li.append(b); ul.append(li);
  }
  box.append(ul);
}

// ---------- la fiche d'un candidat sur un thème : ses propositions, sujet par sujet ----------
const SUJETS_OUVERTS = 6;  // jusqu'à ce nombre de propositions, tout est déplié d'office
function propositionsParSujet(box, s) {
  ordonnerSujets(s.props);
  const groupes = sujetsDe(s.props), k = axesAffiches()[0];
  const tout = s.n <= SUJETS_OUVERTS || groupes.length === 1;
  box.append(creer("h4", "fiche-groupe", s.n === 1 ? "Sa proposition" : `Ses propositions, par sujet · ${groupes.length} sujet${groupes.length > 1 ? "s" : ""}`));
  for (const g of groupes) {
    const cle = "sujet|" + s.key + "|" + g.id, seule = g.n === 1, ouvert = seule || DEPLIES.has(cle) !== tout;
    const bloc = creer("div", "fs-groupe"), tete = creer("div", "fs-tete");
    // Une proposition seule se lit tout de suite : son sujet n'est alors qu'un titre.
    const nom = seule ? creer("span", "fs-nom") : bouton("", () => { DEPLIES.has(cle) ? DEPLIES.delete(cle) : DEPLIES.add(cle); renderDetail(); }, "fs-nom");
    const rond = creer("span", "fs-n", String(g.n)); rond.title = nbProps(g.n);
    nom.append(rond, creer("span", "", nomSujet(g.id)));
    if (!seule) nom.setAttribute("aria-expanded", String(ouvert));
    const st = k && stats(axisVals(g.props, k));
    if (st) nom.title = `${uiOf(k).title} : ${qual(k, st.c)}`;
    nom.addEventListener("pointerenter", e => { if (e.pointerType !== "touch") signalerSujet(g.id, s.c); });
    nom.addEventListener("pointerleave", () => signalerSujet(null));
    tete.append(nom);
    if (g.id) {
      const pris = state.sujets.includes(g.id);
      const comparer = bouton(pris ? "Tous ses sujets" : "Comparer", () => sujetDansTheme(pris ? [] : [g.id]), "linkbtn fs-comparer");
      comparer.title = pris ? "Ne plus filtrer sur ce sujet" : `Les autres candidats sur « ${nomSujet(g.id)} »`;
      comparer.setAttribute("aria-label", pris ? comparer.title : `Comparer les candidats sur « ${nomSujet(g.id)} »`);
      tete.append(comparer);
    }
    bloc.append(tete);
    if (ouvert) {
      const ps = [...g.props].sort((a, b) => (importance(b) || 0) - (importance(a) || 0)), plus = "propositions|" + cle, long = DEPLIES.has(plus);
      const ul = creer("ul", "fiche-props");
      for (const p of ps.slice(0, long ? ps.length : PROPS_MONTREES)) {
        const i = importance(p);
        ul.append(ligneFicheProp(p, s, [i == null ? "" : qual("importance", i).toLowerCase()]));
      }
      bloc.append(ul);
      if (ps.length > PROPS_MONTREES) bloc.append(bouton(long ? "Replier" : `Voir les ${ps.length - PROPS_MONTREES} autres`,
        () => { long ? DEPLIES.delete(plus) : DEPLIES.add(plus); renderDetail(); }, "linkbtn fiche-suite"));
    }
    box.append(bloc);
  }
}
