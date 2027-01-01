"use strict";
// ---------- Visite guidée : construire la vue par l'exemple ----------
// Six chapitres, du concret à l'abstrait : une proposition, son thème, tous les thèmes du candidat, les autres candidats, un
// autre axe, puis la main au lecteur. Chaque chapitre est découpé en pas (CHAPITRES) : un cadre sur ce dont on parle, une
// flèche qui le désigne et une infobulle à côté ; le premier pas d'un chapitre repart de ce qu'on vient de voir. Le
// visiteur choisit le candidat (ou le hasard, ou les noms masqués) : le site ne met personne en avant. L'exemple du
// chapitre 1 suit une règle fixe : parmi les propositions placées sur les deux axes, la plus importante (relue d'abord) du
// thème où le candidat en a le plus.
let VISITE = null;
const VISITE_DERNIERE = 6;
function lancerVisite() {
  fermerAide();
  if ($("chartView").classList.contains("agrandie")) modeCarteTactile(false);
  mesurer("outil", "visite");
  const depart = serialiser(paramsVue());
  porteDepart();
  VISITE = { etape: 0, pas: 0, c: null, depart, y1: state.y };
  state.etoilesThemes = false; $("etoilesThemes").checked = false;
  render(); porteMontrer();
}
// Repli : un candidat sans proposition placée sur les deux axes affichés prend une proposition rangée dans une marge.
function exempleVisite(c) {
  const ax = AXES[state.x], ay = AXES[state.y];
  const choisir = garder => {
    const parTheme = new Map();
    for (const p of D.proposals) if (p.c === c && garder(ax.get(p) != null, ay.get(p) != null)) { if (!parTheme.has(p.t)) parTheme.set(p.t, []); parTheme.get(p.t).push(p); }
    return [...parTheme].sort((a, b) => b[1].length - a[1].length)[0];
  };
  const plein = choisir((x, y) => x && y) || choisir((x, y) => x || y);
  if (!plein) return null;
  const relue = p => (lectureDe(p).val ? 1 : 0), repond = p => (repondA(p).length ? 1 : 0);
  // à thème égal, on préfère une proposition qui répond à la question d'un sujet : la visite peut alors la montrer
  const ex = plein[1].slice().sort((a, b) => repond(b) - repond(a) || relue(b) - relue(a) || (importance(b) ?? -1) - (importance(a) ?? -1))[0];
  return { t: plein[0], p: ex };
}
function choisirVisite(c) {
  const ex = exempleVisite(c);
  if (!ex) { VISITE.erreur = `Aucune proposition de ${candName(c)} ne touche à ces axes : choisissez-en un autre.`; render(); return false; }
  VISITE.erreur = null;
  Object.assign(VISITE, { c, t: ex.t, pid: ex.p.id, y2: VISITE.y1 === "ecolo" ? "sov" : "ecolo" });
  etapeVisite(1);
  return true;
}
function etapeVisite(n, pas = 0) {
  const V = VISITE; if (!V) return;
  n = clamp(n, 0, VISITE_DERNIERE);
  V.pas = pas;
  const avant = V.etape;
  // Du thème aux thèmes du candidat : ses propositions rentrent d'abord dans leur étoile, puis la vue recule.
  if (avant === 2 && n === 3 && SCENE && SCENE.zoomStar && CAM && !reducedMotion()) {
    if (V.repli) return;
    V.repli = true;
    animate(CAM, CAM, 1, 0, () => { V.repli = false; if (VISITE === V) poserEtape(n, avant); }, 450);
    return;
  }
  poserEtape(n, avant);
}
function poserEtape(n, avant) {
  const V = VISITE;
  V.etape = n;
  V.effet = n > avant ? n : null;  // apparitions (decorerVisite) seulement en avançant
  V.from = n > avant && CAM ? { ...CAM } : null;  // en avançant, la vue recule toujours (camVisite)
  const tous = () => new Set(DEPART.hiddenCands), seul = c => new Set([...CANDS.keys()].filter(id => id !== c));
  USER_CAM = false;
  if (state.list) { state.list = false; syncView(); }
  if (n < VISITE_DERNIERE && state.search) { state.search = ""; $("search").value = ""; }
  const axeY = n >= 5 ? V.y2 : V.y1, axeChange = state.y !== axeY;
  if (n === 0) { state.zoom = null; state.selected = null; state.hiddenCands = tous(); }
  else if (n <= 2) {
    const key = V.c + "|" + V.t;
    state.hiddenCands = seul(V.c); state.zoom = key;
    state.selected = n === 1 ? { prop: V.pid, star: key } : { star: key };
  } else if (n === 3) { state.zoom = null; state.hiddenCands = seul(V.c); state.selected = { cand: V.c }; }
  else if (n === 4) { state.zoom = null; state.hiddenCands = tous(); state.selected = { cand: V.c }; }  // ses thèmes restent dépliés
  else { state.zoom = null; state.hiddenCands = tous(); state.selected = null; }
  if (axeChange && n === 5) { PENDING = null; choisirAxe("y", V.y2); markSelectedCand(); return; }  // les étoiles glissent
  if (axeChange) { GLISSEMENT = positionsEtoiles(); state.y = axeY; $("axisY").value = axeY; }  // retour en arrière : elles reglissent
  // La caméra va de la vue de l'étape précédente à celle-ci (camVisite) ; à l'étape 1, la proposition sort de son étoile.
  PENDING = !axeChange && SCENE && CAM && !reducedMotion() ? { from: { ...CAM }, p0: n === 1 && avant === 0 ? 0 : 1, p1: 1, dur: 1100 } : null;
  render(); markSelectedCand();
  if (n >= 1 && n <= 4) revealDetail();
}
// Vue de chaque étape, centrée sur ce qu'on suit : la proposition (serrée), l'étoile du thème, le centre du candidat, puis
// l'ensemble. Le cadre est rendu symétrique autour du point suivi, dans les limites des axes (clampCam).
function camVisite(zoomStar) {
  const V = VISITE, O = OVERVIEW;
  if (!V || !O || !SCENE) return null;
  if (!V.c || V.etape === 0 || V.etape >= 4) return O;
  const mx = (O.x0 + O.x1) / 2, my = (O.y0 + O.y1) / 2;
  const recul = 1.25, f = V.from;  // au moins 1,25 fois plus large que la vue de l'étape d'avant
  const centree = (cx, cy, cadre) => {
    let hx = Math.max(cx - cadre.x0, cadre.x1 - cx, 1), hy = Math.max(cy - cadre.y0, cadre.y1 - cy, 1);
    if (f) { hx = Math.max(hx, (f.x1 - f.x0) * recul / 2); hy = Math.max(hy, (f.y1 - f.y0) * recul / 2); }
    return clampCam({ x0: cx - hx, x1: cx + hx, y0: cy - hy, y1: cy + hy });
  };
  if (V.etape === 1) {
    const p = D.proposals.find(q => q.id === V.pid); if (!p) return null;
    const vx = AXES[state.x].get(p), vy = AXES[state.y].get(p), wx = (O.x1 - O.x0) / 5, wy = (O.y1 - O.y0) / 5;
    const cx = vx ?? mx, cy = vy ?? my;
    return clampCam({ x0: cx - wx / 2, x1: cx + wx / 2, y0: cy - wy / 2, y1: cy + wy / 2 });
  }
  if (V.etape === 2 && zoomStar) return centree(zoomStar.sx ? zoomStar.sx.c : mx, zoomStar.sy ? zoomStar.sy.c : my, zoomCam(zoomStar));
  if (V.etape === 3) { const C = SCENE.centres.find(x => x.ctr.c === V.c); if (C) return centree(C.ctr.x, C.ctr.y, candCam(V.c)); }
  return null;
}
function finVisite(garder = true) {
  const V = VISITE; if (!V) return;
  VISITE = null;
  retirerTour();
  if (V.etape === VISITE_DERNIERE && (state.search || state.list)) {
    state.search = ""; $("search").value = "";
    if (state.list) { state.list = false; syncView(); }
  }
  if (garder) render(); else appliquerVue(V.depart);
}
// Ce qui est montré à chaque chapitre (classes du graphique) ; puis l'infobulle et ses cadres.
function decorerVisite(S) {
  const svg = $("chart"), V = VISITE;
  svg.classList.toggle("visite", !!V);
  for (let i = 0; i <= VISITE_DERNIERE; i++) svg.classList.toggle("visite-e" + i, !!V && V.etape === i);
  if (S.focusG) S.focusG.style.opacity = V && V.etape === 1 ? "0" : "";
  if (!V) { retirerTour(); return; }
  if (V.effet === V.etape && !reducedMotion()) { V.effet = null; apparitionsVisite(S, V); }
  if (V.etape === 1) { const g = [...S.props, ...S.railProps].map(x => x.g).find(g => g._pid === V.pid); if (g) g.classList.add("visite-cible"); }
  majTour();
}
// Ce qui arrive à une étape apparaît en fondu, en partant de ce qu'on suivait : plus c'est loin, plus c'est tard.
function apparitionsVisite(S, V) {
  const O = OVERVIEW, sx = O ? O.x1 - O.x0 : 1, sy = O ? O.y1 - O.y0 : 1, svg = $("chart");
  const fondu = elements => {
    for (const [e, d] of elements) { e.style.opacity = "0"; e.style.transition = `opacity .6s ease ${Math.round(d)}ms`; }
    requestAnimationFrame(() => requestAnimationFrame(() => { for (const [e] of elements) e.style.opacity = ""; }));
  };
  if (V.etape === 2) {  // les autres propositions du thème, autour de celle de l'étape 1, puis l'étoile
    const f = D.proposals.find(q => q.id === V.pid), fx = f ? AXES[state.x].get(f) : null, fy = f ? AXES[state.y].get(f) : null;
    const els = [];
    for (const e of [...S.props, ...S.railProps]) {
      if (e.g._pid === V.pid) continue;
      const d = Math.hypot(e.q.vx != null && fx != null ? (e.q.vx - fx) / sx : .3, e.q.vy != null && fy != null ? (e.q.vy - fy) / sy : .3);
      const delai = Math.min(1000, 200 + d * 1600);
      els.push([e.g, delai]); if (e.line) els.push([e.line, delai]);
    }
    const st = [...S.stars, ...S.rails].find(x => x.s.key === V.c + "|" + V.t);
    if (st) { els.push([st.g, 500]); if (st.g._lg) els.push([st.g._lg, 500]); }
    fondu(els);
  } else if (V.etape === 3) {  // les étoiles des thèmes sortent de l'étoile du candidat, l'une après l'autre
    ecrireReplis();
    const siennes = [...S.stars, ...S.rails].filter(x => x.s.c === V.c);
    siennes.forEach((x, i) => { x.g.style.setProperty("--delai", `${Math.min(i * 50, 800)}ms`); x.g.classList.add("visite-replie"); });
    fondu(siennes.filter(x => x.g._lg).map((x, i) => [x.g._lg, 500 + Math.min(i * 50, 800)]));  // leurs noms, une fois sorties
    svg.classList.add("visite-lent");
    requestAnimationFrame(() => requestAnimationFrame(() => { for (const x of siennes) x.g.classList.remove("visite-replie"); }));
    setTimeout(() => svg.classList.remove("visite-lent"), 2400);
  } else if (V.etape === 4) {  // les autres candidats, du plus proche au plus lointain
    const C0 = S.centres.find(x => x.ctr.c === V.c);
    fondu(S.centres.filter(x => x.ctr.c !== V.c).flatMap(x => {
      const d = C0 ? Math.min(1300, 300 + Math.hypot((x.ctr.x - C0.ctr.x) / sx, (x.ctr.y - C0.ctr.y) / sy) * 1800) : 300;
      return [[x.g, d], [x.lg, d]];
    }));
  }
}
// ---------- Visite guidée : les pas, les cadres et l'infobulle ----------
// Une cible est un élément, ou un rectangle { x, y, w, h } en coordonnées de la fenêtre ; elle est relue à chaque image
// (la caméra bouge, le graphique est redessiné).
const sceneVisite = () => SCENE || { stars: [], rails: [], props: [], railProps: [], centres: [], focusEls: new Map() };
const propVisite = () => D.proposals.find(q => q.id === VISITE.pid);
const etoileVisite = () => { const S = sceneVisite(); return [...S.stars, ...S.rails].find(x => x.s.key === VISITE.c + "|" + VISITE.t); };
const centreVisite = () => sceneVisite().centres.find(x => x.ctr.c === VISITE.c);
// Marque ronde (proposition, étoile) : un carré fixe autour de son centre, assez large pour la désigner.
function autour(e, cote = 42) {
  if (!e || !e.isConnected) return [];
  const r = e.getBoundingClientRect(); if (!r.width && !r.height) return [];
  return [{ x: r.left + r.width / 2 - cote / 2, y: r.top + r.height / 2 - cote / 2, w: cote, h: cote }];
}
function ensemble(elements, marge = 4) {
  const rs = elements.filter(e => e && e.isConnected).map(e => e.getBoundingClientRect()).filter(r => r.width || r.height);
  if (!rs.length) return [];
  const x = Math.min(...rs.map(r => r.left)), y = Math.min(...rs.map(r => r.top));
  return [{ x: x - marge, y: y - marge, w: Math.max(...rs.map(r => r.right)) - x + 2 * marge, h: Math.max(...rs.map(r => r.bottom)) - y + 2 * marge }];
}
const dansGraphique = sel => [...$("chart").querySelectorAll(sel)];
function reperesAxe(cote) {
  const reperes = dansGraphique(cote === "x" ? "text.band:not(.band-y)" : "text.band-y");
  const poles = dansGraphique("text.pole").filter(t => t.hasAttribute("transform") === (cote === "y"));
  return ensemble([...reperes, ...poles, ...dansGraphique(`.axe-choix[data-axe="${cote}"]`)]);
}
const marges = () => Object.values(sceneVisite().railBg || {}).flatMap(r => ensemble([r], 2));
// Zones de l'étoile du thème ouvert : dans le graphique, ou dans sa marge.
function zonesVisite() {
  const S = sceneVisite(), nuage = S.focusEls.get(VISITE.c + "|" + VISITE.t);
  return nuage ? dansLeCadre(ensemble([...nuage.children])) : ensemble(Object.values(S.braceG || {}).flatMap(g => [...g.children]));
}
// Le graphique découpe ses zones ; leur cadre s'arrête au même endroit.
function dansLeCadre(rs) {
  const fond = $("chart").querySelector(".plotbg"); if (!fond) return rs;
  const f = fond.getBoundingClientRect();
  return rs.map(r => { const x = Math.max(r.x, f.left), y = Math.max(r.y, f.top); return { x, y, w: Math.min(r.x + r.w, f.right) - x, h: Math.min(r.y + r.h, f.bottom) - y }; });
}
function quartDe(C) {
  const ax = AXES[state.x], ay = AXES[state.y], ux = uiOf(state.x), uy = uiOf(state.y);
  if (!C || C.ctr.x == null || C.ctr.y == null) return null;
  return `${ux.poles[C.ctr.x > (ax.range[0] + ax.range[1]) / 2 ? 1 : 0]} · ${uy.poles[C.ctr.y > (ay.range[0] + ay.range[1]) / 2 ? 1 : 0].toLowerCase()}`;
}
const fragileVisite = () => sceneVisite().centres.find(C => C.ctr.fragile);
const texteFragile = () => { const C = fragileVisite(); return C ? DEFS.fragile(C) : ""; };
function voisinVisite() {
  const C0 = centreVisite(); if (!C0) return null;
  const d = C => Math.hypot(C.ctr.x - C0.ctr.x, C.ctr.y - C0.ctr.y);
  return sceneVisite().centres.filter(C => C !== C0 && C.ctr.x != null && C.ctr.y != null).sort((a, b) => d(a) - d(b))[0] || null;
}
const survol = () => TOUCH ? "Touchez" : "Survolez";
const CHAPITRES = [null,
  { titre: "Une proposition", pas: V => {
    const p = propVisite(), nom = candName(V.c), vx = p ? AXES[state.x].get(p) : null, vy = p ? AXES[state.y].get(p) : null;
    const axe = (cote, k, v) => ({
      titre: DEFS.titreAxe(cote, k),
      texte: `${DEFS.question(k)} ${DEFS.sens(cote, k)} `
        + (v == null ? "Cette proposition n’en dit rien." : `Cette proposition : «\u00a0${qual(k, v)}\u00a0».`),
      cible: () => reperesAxe(cote) });
    return [
      { titre: "Une proposition de " + nom, cible: () => ensemble([$("detail").querySelector(".fiche-texte") || $("detail").querySelector(".fiche-titre")], 5),
        texte: "La fiche présente d’abord la proposition en bref. Dépliez la citation pour lire les mots du document et retrouver la source." },
      { titre: "Sa place sur la carte", cible: () => autour([...sceneVisite().props, ...sceneVisite().railProps].map(x => x.g).find(g => g._pid === V.pid)),
        texte: "Chaque point représente une proposition, analysée sans le nom du candidat." + (TOUCH ? " Après la visite, touchez un point pour voir son résumé, puis ouvrez la fiche." : ""),
        note: "Exemple choisi par une règle fixe, la même pour tous : la plus importante de son thème le plus fourni." },
      axe("x", state.x, vx),
      axe("y", state.y, vy),
      { titre: "Les marges", cible: marges,
        texte: DEFS.marges + (vx == null || vy == null ? " C’est le cas de cette proposition." : "") },
      ...saReponse(p),
    ];
  } },
  { titre: "Son thème", pas: V => {
    const st = etoileVisite(), n = st ? st.s.n : 0;
    return [
      { titre: "Elle n’est pas seule", cible: () => autour([...sceneVisite().props, ...sceneVisite().railProps].map(x => x.g).find(g => g._pid === V.pid)),
        texte: `La proposition que vous venez de lire est ${n > 1 ? `l’une des ${n}` : "la seule"} de ${candName(V.c)} sur «\u00a0${themeName(V.t)}\u00a0».${n > 1 ? " Chaque point autour d’elle en est une autre." : ""}` },
      { titre: "La pastille du thème", cible: () => autour((etoileVisite() || {}).g),
        texte: DEFS.pastille
          + (st && railOf(st.s) ? " Ce thème ne touche qu’à un des deux axes : la pastille est dans la marge." : "") },
      { titre: "Les cadres en pointillés", cible: zonesVisite, facultatif: true,
        texte: DEFS.zones },
    ];
  } },
  { titre: "Tous ses thèmes", pas: V => [
    { titre: "Un thème parmi d’autres", cible: () => autour((etoileVisite() || {}).g),
      texte: `Voici de nouveau la pastille «\u00a0${themeName(V.t)}\u00a0». Chaque autre thème de ${candName(V.c)} a la sienne, dans la carte ou dans les marges.` },
    { titre: "L’étoile du candidat", facultatif: true, cible: () => autour((centreVisite() || {}).g, 48),
      texte: `C’est ${candName(V.c)}, tous thèmes réunis. Les traits la relient à ses thèmes${state.weighted ? " ; ceux qui pèsent plus dans son programme la tirent davantage" : ""}.` },
    { titre: "Les libellés", facultatif: true,
      cible: () => sceneVisite().stars.filter(x => x.s.c === V.c && x.g._lg).map(x => ensemble([...x.g._lg.querySelectorAll("text")], 3)).flat().slice(0, 3),
      texte: `Ils nomment le thème de chaque pastille. Faute de place, certains sont cachés : ${survol().toLowerCase()} la pastille pour le lire.` },
    { titre: "Sa fiche", cible: () => ensemble([$("detail").querySelector(".fiche-prop") || $("detail").querySelector(".detail-head")]),
      texte: "La fiche du candidat rassemble ses propositions les plus importantes. Sélectionnez un titre pour retrouver son résumé, ses positions et sa source." },
  ] },
  { titre: "Les autres candidats", pas: V => {
    const q = quartDe(centreVisite());
    return [
      // Un candidat qui ne touche qu'à un des deux axes n'a pas d'étoile à branches : on le dit, et on montre les autres.
      { titre: "Une étoile chacun", cible: () => centreVisite() ? autour(centreVisite().g, 48) : sceneVisite().centres.slice(0, 3).flatMap(C => autour(C.g, 40)),
        texte: centreVisite() ? `Les thèmes de ${candName(V.c)} se replient dans son étoile. Les autres candidats arrivent, chacun avec la sienne.`
          : `${candName(V.c)} ne touche qu’à un des deux axes : pas d’étoile ici. Les autres candidats arrivent, chacun avec la sienne.` },
      { titre: "Les quatre quarts", facultatif: true, cible: () => dansGraphique("text.quad").flatMap(t => ensemble([t], 5)),
        texte: DEFS.quarts + (q ? ` ${candName(V.c)} est dans «\u00a0${q}\u00a0».` : "") + ` ${DEFS.proches}` },
      { titre: "Une étoile pâle", facultatif: true, cible: () => autour((fragileVisite() || {}).g, 40),
        texte: texteFragile() },
      { titre: "Ouvrir un autre candidat", cible: () => autour((voisinVisite() || centreVisite() || sceneVisite().centres[0] || {}).g, 48),
        texte: TOUCH ? "Touchez une étoile : elle se déplie en thèmes. Touchez-la encore pour sa fiche."
          : "Survolez une étoile : elle se déplie en thèmes. Cliquez-la pour ouvrir sa fiche." },
    ];
  } },
  { titre: "Un autre axe", pas: V => [
    { titre: "Changer de regard", cible: () => reperesAxe("y"),
      texte: `De bas en haut, on lisait «\u00a0${uiOf(V.y1).title}\u00a0» ; on lit maintenant «\u00a0${uiOf(V.y2).title}\u00a0». Les mêmes étoiles ont glissé à leur nouvelle place. De gauche à droite, rien n’a changé.` },
    { titre: "Les titres sont des boutons", cible: () => dansGraphique(".axe-choix").flatMap(g => ensemble([g], 5)),
      texte: "Sélectionnez le titre d’un axe, en bas ou à gauche, pour en choisir un autre." },
  ] },
  { titre: "À vous", pas: () => [
    { titre: "Qui et quoi afficher", cible: () => commandes(["candsBtn", "themesBtn", "sujetsBtn"]),
      texte: "Choisissez un thème, un sujet ou plusieurs candidats. Deux ou trois candidats sélectionnés se comparent en couleurs distinctes." },
    { titre: "Chercher un mot ou une idée", mot: MOT_EXEMPLE, cible: () => commandes(["search"]),
      texte: "Validez avec Entrée ou la loupe pour chercher dans les titres et les citations. L’Atlas peut aussi trouver des formulations proches." },
    { titre: "Les résultats sur la carte", mot: MOT_EXEMPLE, cible: () => ensemble([$("chart")], 0),
      texte: texteRecherche() },
    { titre: "La même chose en liste", mot: MOT_EXEMPLE, liste: true, cible: () => [...hautDeListe(), ...commandes(["viewToggle"])],
      texte: "Triez les mêmes propositions en tableau. Sélectionnez une ligne pour ouvrir la fiche et sa source." },
    { titre: "Trois affichages", cible: () => commandes(["niveauChoix"]),
      texte: "«\u00a0Sujet\u00a0» : une question et la réponse de chacun, sans axes. «\u00a0Rangées\u00a0» : un seul axe, une rangée par candidat. «\u00a0Carte\u00a0» : deux axes, ce que vous venez de voir. Les réglages, eux, valent pour les trois." },
    { titre: "Revenir sur ses pas", cible: () => commandes(["etatVue"]),
      texte: "Le fil indique où vous êtes. Cliquez sur un niveau pour y revenir ou dans le vide pour remonter d’un cran. Le menu Vues et partage permet de retrouver ou de partager cette sélection." },
    { titre: "La carte est à vous", cible: () => commandes(["guideBtn"]),
      texte: "Après la visite, le bouton «\u00a0?\u00a0», au-dessus de la carte, explique ce que vous pointez. «\u00a0Aide\u00a0» relance cette visite. Les pages Méthode et Avertissement disent d’où viennent les positions, et ce qu’elles ne disent pas." },
  ] },
];
// La proposition de l'exemple répond-elle à la question d'un sujet ? Alors on le dit : sa place ne le montre pas.
function saReponse(p) {
  const [r] = p ? repondA(p) : [];
  if (!r) return [];
  return [{ titre: "Son classement sur le sujet", facultatif: true,
    cible: () => ensemble([$("detail").querySelector(".sj-bloc .sj-reponse"), $("detail").querySelector(".sj-bloc .sj-repartition")], 4),
    texte: "Sur ce sujet, les étoiles permettent de comparer les réponses. Deux propositions proches sur la carte peuvent donner des réponses différentes." }];
}
const MOT_EXEMPLE = "forêt";  // un mot d'usage courant, présent chez plusieurs candidats sans en désigner un
function texteRecherche() {
  const n = LAST_STARS.reduce((a, s) => a + s.n, 0), c = new Set(LAST_STARS.map(s => s.c)).size;
  return `${nbProps(n)} contiennent «\u00a0${MOT_EXEMPLE}\u00a0», chez ${c} candidats. `
    + (n <= SEARCH_MAX_POINTS ? `Chaque point en est une, dans la carte ou ses marges : ${survol().toLowerCase()}-le pour la lire.` : "Trop nombreuses pour être dessinées : les pastilles montrent où elles se trouvent.");
}
function hautDeListe() {
  return ensemble([$("listView")], 0).map(r => ({ ...r, h: Math.min(r.h, 240) }));
}
// Au dernier chapitre, chaque pas règle lui-même la recherche et la vue (carte ou liste).
function reglerPas(P) {
  const mot = P.mot || "", liste = !!P.liste;
  if (!state.sens && state.search === mot && state.list === liste) return;
  state.sens = false; state.search = mot; $("search").value = mot;
  if (state.list !== liste) {
    state.list = liste;
    if (liste) { state.tab = "props"; state.sort = { key: "imp", dir: -1 }; state.rows = 200; }
    syncView();
  }
  render();
}
// Commandes de la barre ; sur téléphone elles sont dans la feuille des réglages, désignée par son bouton.
function commandes(ids) {
  const vues = ids.flatMap(id => ensemble([$(id)], 5)).filter(r => r.y + r.h > 0 && r.y < innerHeight);
  return vues.length ? vues : ensemble([$(ids.includes("search") ? "chercherBtn" : "reglagesBtn")], 5);
}
// Les pas du chapitre en cours ; un pas facultatif sans rien à montrer est sauté.
function pasVisite() {
  const V = VISITE; return V.etape ? CHAPITRES[V.etape].pas(V) : [];
}
function avancerVisite(sens) {
  const V = VISITE; if (!V || !V.etape) return;
  const pas = pasVisite();
  let i = V.pas + sens;
  while (pas[i] && pas[i].facultatif && !pas[i].cible().length) i += sens;
  if (pas[i]) { V.pas = i; majTour(); return; }
  if (sens > 0) { if (V.etape < VISITE_DERNIERE) etapeVisite(V.etape + 1); return; }
  const n = V.etape - 1;
  etapeVisite(n, n ? CHAPITRES[n].pas(V).length - 1 : 0);
  const P = n && VISITE && VISITE.etape === n && pasVisite()[VISITE.pas];
  if (P && P.facultatif && !P.cible().length) avancerVisite(-1);
}

let TOUR = null;  // calque (voile, cadres, flèche) et infobulle, tant que la visite est en cours
// Le même calque sert à la visite et à l'aide (aide.js) ; jamais les deux à la fois.
function creerCalque(nom) {
  const calque = document.createElement("div"); calque.className = "visite-calque"; calque.setAttribute("aria-hidden", "true");
  const svg = el("svg", { class: "visite-voile" }, calque);
  const masque = el("mask", { id: "visiteTrous" }, el("defs", {}, svg));
  el("rect", { width: "100%", height: "100%", fill: "white" }, masque);
  const trous = el("g", {}, masque);
  const voile = el("rect", { width: "100%", height: "100%", class: "voile", mask: "url(#visiteTrous)" }, svg);
  const cadres = el("g", {}, svg);
  const fleche = document.createElement("div"); fleche.className = "visite-fleche";
  fleche.innerHTML = `<svg viewBox="0 0 24 24"><path d="M12 22 4 12h5V2h6v10h5z"/></svg>`;
  calque.append(fleche);
  const bulle = document.createElement("div"); bulle.className = "visite-bulle"; bulle.setAttribute("role", "dialog"); bulle.setAttribute("aria-label", nom);
  return { calque, trous, voile, cadres, fleche, bulle, cle: null, pas: null, trace: "", raf: 0, defiler: 0 };
}
function creerTour() {
  TOUR = creerCalque("Visite guidée");
  const { calque, bulle } = TOUR;
  bulle.addEventListener("keydown", e => {
    if (e.target.matches("input") || (e.key !== "ArrowRight" && e.key !== "ArrowLeft")) return;
    e.preventDefault(); avancerVisite(e.key === "ArrowRight" ? 1 : -1);
  });
  document.body.append(calque, bulle);
  document.body.classList.add("en-visite");
  window.addEventListener("resize", recalerVisite);
  const suivre = () => { if (!VISITE) { retirerTour(); return; } placerTour(); TOUR.raf = requestAnimationFrame(suivre); };
  TOUR.raf = requestAnimationFrame(suivre);
}
function recalerVisite() {
  if (!TOUR) return;
  clearTimeout(TOUR.defiler);
  TOUR.defiler = setTimeout(montrerCible, 300);
}
function retirerTour() {
  window.removeEventListener("resize", recalerVisite);
  if (!TOUR) return;
  cancelAnimationFrame(TOUR.raf); clearTimeout(TOUR.defiler);
  TOUR.calque.remove(); TOUR.bulle.remove(); TOUR = null;
  document.body.classList.remove("en-visite");
}
// Contenu de l'infobulle : reconstruit seulement quand le pas change (les rendus du graphique ne volent pas le focus).
function majTour() {
  const V = VISITE; if (!V) return;
  if (!TOUR) creerTour();
  const e = V.etape;
  if (e === VISITE_DERNIERE) reglerPas(pasVisite()[V.pas] || {});
  const pas = pasVisite();
  V.pas = clamp(V.pas, 0, Math.max(pas.length - 1, 0));
  const P = TOUR.pas = e ? pas[V.pas] : { titre: "Découvrir la carte en une minute", cible: () => [] };
  const cle = [e, V.pas, V.c, state.masked, V.erreur || ""].join("|");
  if (cle === TOUR.cle) return;
  TOUR.cle = cle; TOUR.trace = "";
  const b = TOUR.bulle; b.scrollTop = 0; b.replaceChildren(); b.classList.toggle("visite-intro", !e);
  const tete = document.createElement("div"); tete.className = "visite-tete";
  const num = document.createElement("span"); num.className = "visite-num"; num.textContent = e ? `${e} · ${CHAPITRES[e].titre}` : "Visite guidée";
  const points = document.createElement("span"); points.className = "visite-points"; points.setAttribute("aria-label", e ? `Chapitre ${e} sur ${VISITE_DERNIERE}` : `${VISITE_DERNIERE} chapitres`);
  for (let i = 1; i <= VISITE_DERNIERE; i++) { const d = document.createElement("i"); if (i < e) d.className = "on"; else if (i === e) d.className = "ici"; points.append(d); }
  const passer = document.createElement("button"); passer.type = "button"; passer.className = "visite-passer"; passer.textContent = "Quitter";
  passer.addEventListener("click", () => finVisite(true));
  tete.append(num, points, passer);
  const h = document.createElement("h2"); h.className = "visite-titre"; h.textContent = P.titre;
  const corps = document.createElement("div"); corps.setAttribute("aria-live", "polite");
  const t = document.createElement("p"); t.className = "visite-texte"; corps.append(h, t);
  const actions = document.createElement("div"); actions.className = "visite-actions";
  const bouton = (txt, fn, principal) => { const bt = document.createElement("button"); bt.type = "button"; bt.textContent = txt; if (principal) bt.className = "btn-principal"; bt.addEventListener("click", fn); actions.append(bt); return bt; };
  let principal = null;
  if (!e) {
    t.textContent = "On construit la carte à partir d’un exemple. Choisissez un candidat pour commencer : le site n’en met aucun en avant.";
    b.append(tete, corps);
    if (V.erreur) { const er = document.createElement("p"); er.className = "accueil-erreur"; er.textContent = V.erreur; b.append(er); }
    const chips = document.createElement("div"); chips.className = "accueil-chips visite-chips";
    for (const id of candidatsEnLice()) { const bt = puceCandidat(id); bt.addEventListener("click", () => choisirVisite(id)); chips.append(bt); }
    b.append(chips);
    principal = bouton("Au hasard", () => { const ids = shuffle(candidatsEnLice()); for (const id of ids) if (choisirVisite(id)) return; });
    const lab = document.createElement("label"); lab.className = "toggle visite-masque";
    const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = state.masked;
    cb.addEventListener("change", () => { state.masked = cb.checked; if (state.masked) buildMask(); syncMasque(); render(); });
    lab.append(cb, " Noms masqués");
    actions.append(lab);
  } else {
    t.textContent = P.texte;
    b.append(tete, corps);
    if (P.note) { const n = document.createElement("p"); n.className = "visite-note"; n.textContent = P.note; b.append(n); }
    bouton("Précédent", () => avancerVisite(-1));
    const dernier = V.pas === pas.length - 1;
    if (dernier && e === VISITE_DERNIERE) { principal = bouton("Garder cette vue", () => finVisite(true), true); bouton("Vue de départ", () => finVisite(false)); }
    else principal = bouton(dernier ? `Ensuite : ${CHAPITRES[e + 1].titre.toLowerCase()} →` : "Suivant", () => avancerVisite(1), true);
    const rang = document.createElement("span"); rang.className = "visite-rang"; rang.textContent = `${V.pas + 1}/${pas.length}`; actions.append(rang);
  }
  b.append(actions);
  requestAnimationFrame(() => principal && principal.isConnected && principal.focus({ preventScroll: true }));
  clearTimeout(TOUR.defiler);
  TOUR.defiler = setTimeout(montrerCible, e ? 250 : 0);
}
// Amène à l'écran ce que le pas désigne : le graphique entier si c'est lui, sinon la cible.
function montrerCible() {
  if (!TOUR || !VISITE || !VISITE.etape) return;
  const corps = $("detailCorps");
  let rs = TOUR.pas.cible(); if (!rs.length) return;
  if (!UNE_COLONNE.matches && corps.scrollHeight > corps.clientHeight) {
    const cadre = corps.getBoundingClientRect(), r = rs[0];
    if (r.x >= cadre.left - 6 && r.x < cadre.right && (r.y < cadre.top || r.y + r.h > cadre.bottom)) {
      corps.scrollTop += r.y - cadre.top - 10;
      rs = TOUR.pas.cible();
    }
  }
  const feuille = matchMedia("(max-width: 640px)").matches ? TOUR.bulle.offsetHeight + 16 : 0;
  const barre = document.querySelector(".filters").offsetHeight;
  const retour = document.querySelector("#detail .fiche-retour");
  const haut = barre + 8 + (retour && rs[0].y >= $("detail").getBoundingClientRect().top ? retour.offsetHeight : 0);
  const bas = innerHeight - feuille - 8;
  let y0 = Math.min(...rs.map(r => r.y)), y1 = Math.max(...rs.map(r => r.y + r.h));
  const g = $("chart").getBoundingClientRect();
  if (y0 >= g.top - 30 && y1 <= g.bottom + 30 && g.height <= bas - haut) { y0 = g.top; y1 = g.bottom; }
  if (y0 >= haut && y1 <= bas) return;
  const marge = Math.max((bas - haut - (y1 - y0)) / 2, 0);
  window.scrollBy({ top: y0 - haut - marge, behavior: reducedMotion() ? "auto" : "smooth" });
}
// Voile percé, cadres, infobulle à côté de la cible sans la couvrir, flèche entre les deux. Rien n'est écrit tant que
// rien n'a bougé.
function placerTour() {
  const T = TOUR, V = VISITE;
  const cache = !!pageCourante() || (state.list && !(T.pas && T.pas.liste)) || !!$("axePop") || !!document.querySelector("dialog[open]");
  placerCalque(T, cache, cache ? [] : T.pas.cible(), !V.etape);
}
// surGraphique : accueil de la visite, sans voile, l'infobulle posée sur la carte.
function placerCalque(T, cache, cibles, surGraphique) {
  const W = document.documentElement.clientWidth, H = innerHeight;
  const rs = cibles.map(r => {  // bornées à la fenêtre
    const x = Math.max(r.x, 2), y = Math.max(r.y, 2);
    return { x, y, w: Math.min(r.x + r.w, W - 2) - x, h: Math.min(r.y + r.h, H - 2) - y };
  }).filter(r => r.w > 4 && r.h > 4);
  const b = T.bulle, bw = b.offsetWidth, bh = b.offsetHeight;
  const trace = JSON.stringify([cache, W, H, bw, bh, rs.map(r => [r.x, r.y, r.w, r.h].map(Math.round))]);
  if (trace === T.trace) return;
  T.trace = trace;
  T.calque.style.display = b.style.display = cache ? "none" : "";
  if (cache) return;
  T.trous.replaceChildren(); T.cadres.replaceChildren();
  for (const r of rs) {
    const a = { x: r.x, y: r.y, width: r.w, height: r.h, rx: 10 };
    el("rect", { ...a, fill: "black" }, T.trous);
    el("rect", { ...a, class: "visite-cadre-fond" }, T.cadres);
    el("rect", { ...a, class: "visite-cadre" }, T.cadres);
  }
  T.voile.style.display = !surGraphique && rs.length ? "" : "none";
  const feuille = matchMedia("(max-width: 640px)").matches, E = 46;  // écart laissé à la flèche
  let x, y;
  const borne = (v, max) => clamp(v, 10, Math.max(max - 10, 10));
  if (!rs.length) {
    const g = $("chart").getBoundingClientRect();
    x = borne((surGraphique ? g.left * 2 + g.width : W) / 2 - bw / 2, W - bw);
    y = surGraphique ? borne(Math.max(g.top, 0) + 24, H - bh) : H - bh - 16;
  } else {
    const x0 = Math.min(...rs.map(r => r.x)), y0 = Math.min(...rs.map(r => r.y)), x1 = Math.max(...rs.map(r => r.x + r.w)), y1 = Math.max(...rs.map(r => r.y + r.h));
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    const places = [[x1 + E, cy - bh / 2], [x0 - E - bw, cy - bh / 2], [cx - bw / 2, y1 + E], [cx - bw / 2, y0 - E - bh],
      [W - bw - 10, H - bh - 10], [10, H - bh - 10], [W - bw - 10, 10], [10, 10]].map(([px, py]) => [borne(px, W - bw), borne(py, H - bh)]);
    const couvert = ([px, py]) => rs.reduce((s, r) => s + Math.max(0, Math.min(px + bw, r.x + r.w + E / 2) - Math.max(px, r.x - E / 2))
      * Math.max(0, Math.min(py + bh, r.y + r.h + E / 2) - Math.max(py, r.y - E / 2)), 0);
    [x, y] = places.find(p => !couvert(p)) || places.slice().sort((a, c) => couvert(a) - couvert(c))[0];
  }
  // Feuille du téléphone : en haut quand, en bas, elle cacherait ce qu'elle montre (bouton fixe, bas de page).
  const enHaut = feuille && rs.some(r => r.y + r.h > H - bh - 16) && rs.every(r => r.y > bh + 16);
  b.classList.toggle("en-haut", enHaut);
  b.style.left = feuille ? "" : `${Math.round(x)}px`; b.style.top = feuille ? "" : `${Math.round(y)}px`;
  // La flèche part du côté de l'infobulle vers la première cible ; côtés sans place : le côté opposé.
  const r = rs[0];
  T.fleche.style.display = r ? "" : "none";
  if (!r) return;
  const bx = feuille ? W / 2 : x + bw / 2, by = feuille ? (enHaut ? bh / 2 : H - bh / 2) : y + bh / 2;
  const dx = bx - (r.x + r.w / 2), dy = by - (r.y + r.h / 2);
  const place = { haut: r.y, bas: H - r.y - r.h, gauche: r.x, droite: W - r.x - r.w };
  const vers = Math.abs(dx) / (r.w + bw) > Math.abs(dy) / (r.h + bh) ? (dx > 0 ? "droite" : "gauche") : (dy > 0 ? "bas" : "haut");
  const points = { haut: [r.x + r.w / 2, r.y - 22, 0], bas: [r.x + r.w / 2, r.y + r.h + 22, 180],
    gauche: [r.x - 22, r.y + r.h / 2, -90], droite: [r.x + r.w + 22, r.y + r.h / 2, 90] };
  // Ni hors de la fenêtre, ni posée sur un autre cadre.
  const libre = c => { const [px, py] = points[c]; return (Math.abs(px - bx) > bw / 2 + 16 || Math.abs(py - by) > bh / 2 + 16) && place[c] >= 40 && !rs.some(o => px + 16 > o.x && px - 16 < o.x + o.w && py + 16 > o.y && py - 16 < o.y + o.h); };
  const cote = [vers, "bas", "haut", "gauche", "droite"].find(libre);
  if (!cote) { T.fleche.style.display = "none"; return; }
  const [fx, fy, angle] = points[cote];
  T.fleche.style.transform = `translate(${Math.round(fx - 16)}px, ${Math.round(fy - 16)}px) rotate(${angle}deg)`;
}
