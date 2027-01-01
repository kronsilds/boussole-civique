"use strict";
// ---------- Données ----------

let CANDIDATS_PUBLIES;
// Fiches sans poids propre (`ro`, roles_2027.py) : reprise d'une autre fiche, incluse dans une plus large, sans mesure, ou pas
// encore classée. Elles sortent de D.proposals, que lisent la carte, les listes et tous les calculs. Une reprise ou une fiche
// incluse reste lisible, avec sa source, dans la fiche vers laquelle elle renvoie (`rv`).
let PAR_UID = new Map(), RATTACHEES = new Map(), SANS_MESURE = new Map();
function porteuse(p) {
  for (let i = 0; p?.ro && i < 10; i++) p = PAR_UID.get(p.rv);
  return p && !p.ro ? p : null;
}
const propositionDe = id => porteuse(PAR_UID.get(id));  // la proposition qui compte, depuis n'importe quel identifiant publié
function separerFiches() {
  PAR_UID = new Map(D.proposals.map(p => [p.id, p])); RATTACHEES = new Map(); SANS_MESURE = new Map();
  for (const p of D.proposals) if (p.ro) {
    const vers = porteuse(p);
    if (vers) (RATTACHEES.get(vers.id) || RATTACHEES.set(vers.id, []).get(vers.id)).push(p);
    else if (p.ro !== "a_classer") SANS_MESURE.set(p.c, (SANS_MESURE.get(p.c) || 0) + 1);
  }
  D.proposals = D.proposals.filter(p => !p.ro);
}
// Les données, sans rien dessiner : la carte (init) et la page d'un programme annoté (programme.js) partent du même état.
function poserDonnees(data) {
  D = data; SUJETS_MAP = null;
  separerFiches();
  CANDS = new Map(data.candidates.map(c => [c.id, { ...c, code: codeOf(c) }]));
  CANDIDATS_PUBLIES = [...new Set(D.proposals.map(p => p.c))].filter(c => CANDS.has(c));
  ensureUniqueCodes();
  for (const c of CANDS.values()) if (estRetire(c.id)) state.hiddenCands.add(c.id);  // retirés : masqués par défaut, consultables
  THEMES = new Map(data.themes.map(t => [t.id, t]));
  buildAxes(data.schema);
}
function init(data) {
  poserDonnees(data);
  const q3 = Object.keys(data.meta?.methodes || {}).some(k => k.startsWith("q3-"));
  $("methodeQ2").hidden = !q3 && !data.meta?.questionnaires?.q2;
  for (const x of document.querySelectorAll("[data-grille-q3]")) x.hidden = !q3;
  for (const x of document.querySelectorAll("[data-sujets]")) x.hidden = !(data.meta || {}).roles;  // un seul classement, par sujet
  for (const x of document.querySelectorAll("[data-revenus]")) x.hidden = (x.dataset.revenus === "deux") !== revenusDeux();
  const horsEco = ((data.meta || {}).q3_intermediaire || {}).hors_eco;  // règles pour des professionnels, hors de l'axe économie
  $("methodeHorsEco").hidden = !horsEco;
  if (horsEco) for (const [k, v] of [["n", nbFr(horsEco.n)], ["max", decFr(horsEco.max)], ["moyen", decFr(horsEco.moyen)]]) $("methodeHorsEco").querySelector(`[data-he="${k}"]`).textContent = v;
  buildMask();
  DEPART = copieVue(state);  // réglage de départ : référence des écarts écrits dans l'adresse
  const qs = requeteVue();
  Object.assign(state, lireVue(qs));  // vue demandée par l'adresse (lien partagé, vue enregistrée)
  if (state.masked) buildMask();
  // lien vers un sujet sans axes (page du sujet) : ceux où il est le plus noté
  const demande = new URLSearchParams(qs);
  if (state.sujets.length) AXES_AVANT = { x: DEPART.x, y: DEPART.y };
  buildControls();
  syncControles();
  initVues();
  sousTitre();
  $("loading").classList.add("hidden");
  $("app").classList.remove("hidden");
  render();
  markSelectedCand();
  allerQuestion(demande.get("question"));  // lien d'une page fixe vers l'une des questions du sujet
  signalerJournal();
  if (pageCourante()) { remplirPage(pageCourante()); montrerRubrique(); }  // page ouverte avant la fin du chargement
  // Première visite, sans vue dans l'adresse ni page ouverte : les points de départ (un lien partagé ouvre directement sa vue).
  const vueDemandee = [...demande.keys()].some(k => k !== "data");
  if (!vueDemandee && !pageCourante() && !accueilVu()) ouvrirAccueil();
}

// Sous-titre : ce que montre la page, chiffré depuis l'export (texte statique de repli tant que les données ne sont pas là).
function sousTitre() {
  const nc = CANDIDATS_PUBLIES.filter(c => !estRetire(c)).length, nr = CANDIDATS_PUBLIES.length - nc;
  const docs = D.sources ? new Set(D.sources.filter(s => s.ext > 0).map(s => s.id)).size : 0;
  const nb = (n, un, plus) => `<b>${nbFr(n)}</b> ${n > 1 ? plus : un}`;
  $("sousTitre").innerHTML = [nb(D.proposals.length, "proposition au total", "propositions au total"), nb(nc, "candidat", "candidats"),
    nr && nb(nr, "retrait", "retraits"), docs && `<a href="#sources">${nb(docs, "document", "documents")}</a>`,
    D.meta?.genere_le && `<a href="#journal" title="Dernière mise à jour">${escHtml(dateFr(D.meta.genere_le))}</a>`]
    .filter(Boolean).map(s => `<span>${s}</span>`).join("");
}
function codeOf(c) {
  const last = (c.last_name || c.name || c.id).replace(/^(de|d’|d')\s*/i, "");
  return last.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z]/g, "").slice(0, 3).toUpperCase();
}
function ensureUniqueCodes() {
  const seen = new Map();
  for (const c of CANDS.values()) { const n = (seen.get(c.code) || 0) + 1; seen.set(c.code, n); if (n > 1) c.code += n; }
}

function buildAxes(schema) {
  AXES = {};
  const numeric = ["eco", "soc", "sov", "ouverture", "ecolo", ...AXES_Q2, "income_direction", "rupture", "rights_income", "revenu_position", "revenu_redistrib", "revenu_effet", "rights_status", "feasibility", "precision_llm"];
  for (const k of numeric) {
    const s = schema[k]; if (!s) continue;
    if (AXES_Q2.includes(k) && !D.proposals.some(p => p.v[k] != null)) continue;  // q2 : axe sans aucune note, pas proposé
    if (sansRevenus() && AXES_REVENU.includes(k)) continue;  // q3 : revenus séparés, lus plus tard avec une autre question
    if (revenusDeux() && AXES_REVENU.includes(k) && !D.proposals.some(p => p.v[k] != null)) continue;  // axe écarté par le contrôle
    AXES[k] = { label: s.label, range: s.range, low: s.low_label, high: s.high_label, signed: s.range[0] < 0,
      get: k === "precision_llm" ? p => p.prec_llm : p => p.v[k] };
  }
  // Gain ou perte des ménages : en q2, « income_direction » en est la copie exacte ; repli sur lui pour une mesure encore lue en q1.
  if (AXES.revenu_effet) AXES.revenu_effet.get = p => p.v.revenu_effet ?? p.v.income_direction ?? null;
  if (!AXES.precision_llm) AXES.precision_llm = { label: "Précision", range: [0, 100], signed: false, get: p => p.prec_llm };
  AXES.rights_status.low = "réservé aux nationaux"; AXES.rights_status.high = "universel";
  AXES.culturel = { label: "Société (libertés et ordre, immigration et droits des étrangers)", range: [-100, 100], signed: true,
    low: "libertés, accueil", high: "ordre, fermeture", get: culturel };
  AXES.ideologie = { label: "Gauche – droite (économie, société, Europe, environnement pondérés)", range: [-100, 100], signed: true,
    low: "gauche", high: "droite", get: ideologie };
  AXES.importance = { label: "Importance dans le programme", range: [0, 100], signed: false, low: "secondaire", high: "centrale", get: importance };
  AXES.n = { label: "Nombre de propositions", range: [0, 1], signed: false, haloOnly: true };
}

// Revenus séparés de la grille q3 (questionnaire_q2_2027.REVENUS_RETENUS) : aucun de ces axes n'est proposé, même si une
// proposition en révision garde une ancienne valeur dans l'export.
const AXES_REVENU = ["income_direction", "revenu_position", "revenu_redistrib", "revenu_effet"];
const sansRevenus = () => ((D.meta || {}).formules_q2 || {}).revenus === false;
// Version intermédiaire de Q3 (q3_intermediaire_2027.py) : une note de revenu n'existe que si les deux lecteurs s'accordent, sans arbitre.
const revenusDeux = () => ((D.meta || {}).formules_q2 || {}).revenus === "deux_lecteurs";
const AXES_Q2 = ["inst", "inter", "defense"];  // contre-pouvoirs, alliances, défense (questionnaire q2)
// Axes de position d'une proposition : une proposition qui n'en a aucun n'est pas sur la carte (taux par candidat dans sa fiche).
const AXES_POSITION = ["eco", "soc", "sov", "ouverture", "ecolo", ...AXES_Q2];
const sansAxe = p => AXES_POSITION.every(k => p.v[k] == null);
// Lectures toutes faites du gauche – droite (poids des quatre composantes), pour montrer combien le classement dépend des
// poids : la fiche d'un candidat donne l'étendue de sa position et de son rang, Coulisses le tableau des rangs.
const W_DEFAUT = { ...state.w };
const LECTURES_IDEO = [
  ["defaut", "Réglage par défaut", { ideo_eco: W_DEFAUT.ideo_eco, ideo_cult: W_DEFAUT.ideo_cult, ideo_sov: W_DEFAUT.ideo_sov, ideo_ecolo: W_DEFAUT.ideo_ecolo }],
  ["eco", "Économie seule", { ideo_eco: 1, ideo_cult: 0, ideo_sov: 0, ideo_ecolo: 0 }],
  ["soc", "Société seule", { ideo_eco: 0, ideo_cult: 1, ideo_sov: 0, ideo_ecolo: 0 }],
  ["sans", "Sans Europe ni écologie", { ideo_eco: W_DEFAUT.ideo_eco, ideo_cult: W_DEFAUT.ideo_cult, ideo_sov: 0, ideo_ecolo: 0 }],
  ["egaux", "Quatre poids égaux", { ideo_eco: 1, ideo_cult: 1, ideo_sov: 1, ideo_ecolo: 1 }],
];
// Centre et rang de chaque candidat sur le gauche – droite pour chaque lecture : Map candidat -> { lecture: { x, rang, n,
// fragile } } ; fragile : fiabilité sous SEUIL_FRAGILE avec ces poids (par exemple « société seule » pour un candidat qui
// n'a que trois propositions notées sur la société).
function sensibiliteIdeo(stars) {
  const par = new Map();
  for (const s of stars) { if (!par.has(s.c)) par.set(s.c, []); par.get(s.c).push(s); }
  const garde = { ...state.w }, out = new Map();
  try {
    for (const [cle, , w] of LECTURES_IDEO) {
      Object.assign(state.w, w);
      const v = [...par].map(([c, ss]) => [c, centreOf(ss, "ideologie"), fiabilite(ss, "ideologie")]).filter(x => x[1] != null).sort((a, b) => a[1] - b[1]);
      v.forEach(([c, x, f], i) => { if (!out.has(c)) out.set(c, {}); out.get(c)[cle] = { x, rang: i + 1, n: v.length, fragile: f < SEUIL_FRAGILE }; });
    }
  } finally { Object.assign(state.w, garde); }
  return out;
}
const rsSigned = p => (p.v.rights_status == null ? null : (50 - p.v.rights_status) * 2);
function wmean(parts) {
  let s = 0, w = 0;
  for (const [v, wt] of parts) if (v != null && wt > 0) { s += v * wt; w += wt; }
  return w ? s / w : null;
}
// L'accès aux droits selon le statut est compris dans l'axe immigration (repli quand la mesure ne touche pas à l'entrée
// ni au séjour, calculé à l'export) : il ne compte plus à part dans l'axe société (décision du 2026-11-11).
function culturel(p) { return wmean([[p.v.soc, state.w.cult_soc], [p.v.ouverture, state.w.cult_ouv]]); }
// L'Europe et l'environnement complètent une position gauche – droite, ils n'en donnent pas une à eux seuls : sans note en
// économie ni en société (libertés, immigration), refuser un accord commercial plaçait une proposition tout à droite
// (décision du 2026-12-31, signalement e-0001). La position d'un candidat se calcule autrement (centreOf) et n'en dépend pas.
function ideologie(p) {
  const fond = [[p.v.eco, state.w.ideo_eco], [culturel(p), state.w.ideo_cult]];
  if (wmean(fond) == null) return null;
  return wmean([...fond, [p.v.sov, state.w.ideo_sov], [p.v.ecolo == null ? null : -p.v.ecolo, state.w.ideo_ecolo]]);
}
// Axes combinés : composantes [axe, clé de poids, signe]. Le centre d'un candidat sur un axe combiné est la combinaison
// de ses centres sur chaque composante (sinon les thèmes notés sur une seule composante, souvent l'économie, l'emportent),
// chaque composante pesant son poids réglé multiplié par sa fiabilité (pleine à partir de PLEIN mesures).
const COMPOSITES = {
  culturel: [["soc", "cult_soc", 1], ["ouverture", "cult_ouv", 1]],
  ideologie: [["eco", "ideo_eco", 1], ["culturel", "ideo_cult", 1], ["sov", "ideo_sov", 1], ["ecolo", "ideo_ecolo", -1]],
};
function starStat(s, key) {
  s._stat = s._stat || {};
  if (!(key in s._stat)) { const get = key === "rights_status" ? rsSigned : AXES[key].get; const v = [];
    for (const p of s.props) { const x = get(p); if (x != null) v.push([x, weightOf(p)]); }
    s._stat[key] = v.length ? stats(v).c : null; (s._n = s._n || {})[key] = v.length; }
  return s._stat[key];
}
function centreOf(stars, key) {
  const comp = COMPOSITES[key];
  if (!comp) { const v = stars.map(s => { const c = starStat(s, key); return [c, themeWeight(s, s._n[key])]; }).filter(x => x[0] != null);
    return v.length ? stats(v).c : null; }
  return wmean(comp.map(([k, wk, sign]) => { const c = centreOf(stars, k);
    return [c == null ? null : sign * c, state.w[wk] * fiabilite(stars, k)]; }));
}
// Fiabilité du centre d'un candidat (0 à 1) : min(1, n / PLEIN) sur un axe simple (n = mesures notées sur l'axe) ;
// sur un axe combiné, moyenne des fiabilités des composantes selon leurs poids réglés. Une composante notée sur une ou
// deux mesures ne pèse donc presque rien, au lieu de compter autant qu'une composante bien fournie.
const PLEIN = 10, SEUIL_FRAGILE = .7;
// Tout le programme d'un candidat, thème par thème, sans les filtres de la vue : `centreOf` et `fiabilite` en tirent sa
// position d'ensemble sur n'importe quel axe, la même que celle de son étoile sur la carte au départ.
function programmeDe(c) {
  const par = new Map();
  for (const p of D.proposals) if (p.c === c && (state.scope === "all" || p.sel === "n8")) (par.get(p.t) || par.set(p.t, []).get(p.t)).push(p);
  return [...par].map(([t, props]) => ({ c, t, props }));
}
function nAxe(stars, key) {
  const get = key === "rights_status" ? rsSigned : AXES[key].get; let n = 0;
  for (const s of stars) for (const p of s.props) if (get(p) != null) n++;
  return n;
}
function fiabilite(stars, key) {
  const comp = COMPOSITES[key];
  if (!comp) return Math.min(1, nAxe(stars, key) / PLEIN);
  const ws = comp.filter(([, wk]) => state.w[wk] > 0), tot = ws.reduce((a, [, wk]) => a + state.w[wk], 0);
  return tot ? ws.reduce((a, [k, wk]) => a + state.w[wk] * fiabilite(stars, k), 0) / tot : 0;
}
// Composante la moins fournie d'un axe (l'axe lui-même s'il est simple), pour l'expliquer : { k, n }.
function maillon(stars, key) {
  const comp = COMPOSITES[key];
  if (!comp) return { k: key, n: nAxe(stars, key) };
  const ms = comp.filter(([, wk]) => state.w[wk] > 0).map(([k]) => maillon(stars, k));
  return ms.length ? ms.reduce((a, b) => (b.n < a.n ? b : a)) : { k: key, n: 0 };
}
function importance(p) {
  const s = p.imp_src || {};
  return wmean([[s.programme, state.w.imp_programme], [s.media, state.w.imp_media], [s.votes, state.w.imp_votes]]);
}

// Icônes des boutons du bandeau (traits en currentColor : suivent le thème et l'état pressé).
const ICONES = {
  sujet: '<path d="M4 4.5h16v12H10l-5 4v-4H4zM8 9h8M8 12h5"/>',
  chercher: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>',
  rangees: '<path d="M3 5h18M3 12h18M3 19h18M8 3v4m8 3v4m-6 3v4"/>',
  reglages: '<path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2.3"/><circle cx="15" cy="17" r="2.3"/>',
  aide: '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.6"/><circle cx="12" cy="16.9" r=".6" fill="currentColor"/>',
  oeil: '<path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
  oeilBarre: '<path d="M2.5 12s3.5-6.5 9.5-6.5c1.6 0 3 .4 4.2 1M21.5 12s-3.5 6.5-9.5 6.5c-1.6 0-3-.4-4.2-1M4 20 20 4"/><path d="M9.6 13.4a2.8 2.8 0 0 1 3.8-3.8"/>',
  liste: '<path d="M9 6.5h11M9 12h11M9 17.5h11"/><circle cx="4.6" cy="6.5" r="1" fill="currentColor"/><circle cx="4.6" cy="12" r="1" fill="currentColor"/><circle cx="4.6" cy="17.5" r="1" fill="currentColor"/>',
  constellation: '<path d="M5 18 10 9l5 5 4-9"/><circle cx="5" cy="18" r="1.6" fill="currentColor"/><circle cx="10" cy="9" r="1.6" fill="currentColor"/><circle cx="15" cy="14" r="1.6" fill="currentColor"/><circle cx="19" cy="5" r="1.6" fill="currentColor"/>',
  contraste: '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor"/>',
  // Dans une fiche, toujours avec leurs mots. Aucun ne reprend le pictogramme d'un thème (la balance est celui de la sécurité), et
  // seule une validation humaine reçoit une coche.
  source: '<path d="M6 3h8.5L19 7.5V21H6z"/><path d="M14.5 3v4.5H19M9 12h7M9 16h7"/>',
  relu: '<circle cx="9" cy="8" r="3.4"/><path d="M2.8 20c0-3.7 2.6-6.2 6.2-6.2 1.2 0 2.3.3 3.2.8"/><path d="m14 18.2 2.5 2.5 5-5.4"/>',
  accord: '<circle cx="9" cy="12" r="6.5"/><circle cx="15" cy="12" r="6.5"/>',
  arbitrage: '<path d="M3 5h4l7 7h7M3 19h4l7-7m4-3 3 3-3 3"/>',
  doute: '<path d="M12 3 2 21h20L12 3zM12 10v4m0 3v.2"/>',
  analyseIA: '<rect x="5" y="5" width="14" height="14" rx="3"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/>',
  nonRelu: '<circle cx="9" cy="8" r="3.4" stroke-dasharray="2.6 2.2"/><path stroke-dasharray="2.6 2.2" d="M2.8 20c0-3.7 2.6-6.2 6.2-6.2s6.2 2.5 6.2 6.2"/>',
  financement: '<rect x="2.5" y="6.5" width="19" height="11" rx="1.5"/><circle cx="12" cy="12" r="2.7"/><path d="M5.8 10v4M18.2 10v4"/>',
  public: '<circle cx="12" cy="7.4" r="2.6"/><circle cx="4.9" cy="9.4" r="1.9"/><circle cx="19.1" cy="9.4" r="1.9"/><path d="M7 19c0-3.4 2-5.6 5-5.6s5 2.2 5 5.6M1.8 17.4c0-2.4 1.2-4 3.2-4M22.2 17.4c0-2.4-1.2-4-3.2-4"/>',
  juridique: '<path d="M16 6.3c-.4-2-2-3.1-4-3.1-2.2 0-3.9 1.2-3.9 3 0 4 8.6 3.6 8.6 7.8 0 1.6-1.4 2.7-3 3"/><path d="M8 17.7c.4 2 2 3.1 4 3.1 2.2 0 3.9-1.2 3.9-3 0-4-8.6-3.6-8.6-7.8 0-1.6 1.4-2.7 3-3"/>',
  partage: '<path d="M12 3.5v11M7.8 7.7 12 3.5l4.2 4.2"/><path d="M5.5 11.5v8h13v-8"/>',
};
const dessinIcone = nom => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${ICONES[nom]}</svg>`;
function icone(btn, nom) { btn.innerHTML = dessinIcone(nom); }
const pictoMot = nom => { const s = creer("span", "picto-mot"); s.dataset.picto = nom; icone(s, nom); return s; };
function syncMasque() {
  document.querySelector(".sommaire").hidden = state.masked;
  const b = $("masked"); b.setAttribute("aria-pressed", String(state.masked)); icone(b, state.masked ? "oeilBarre" : "oeil");
  b.title = state.masked ? "Noms masqués (actif) : cliquer pour révéler les noms" : "Noms masqués : comparer les positions sans révéler les candidats";
}
// Noms masqués : correspondance et couleurs redistribuées au hasard à chaque activation (« teinte » : candidat dont la
// couleur est empruntée, pour garder ensemble sa couleur claire et sa couleur sombre).
function buildMask() {
  const ids = [...CANDS.keys()];
  const letters = shuffle(ids.map((_, i) => String.fromCharCode(65 + i)));
  const teintes = shuffle(ids.slice());
  MASK = {};
  ids.forEach((id, i) => { MASK[id] = { code: letters[i], name: "Candidat " + letters[i], teinte: teintes[i] }; });
}
function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
const estRetire = id => (CANDS.get(id) || {}).status === "retire";
// Retrait en mots (date, candidat soutenu) : légende, fiche du candidat.
function retraitTexte(id) {
  const r = CANDS.get(id).retrait || {};
  const soutien = r.soutien && CANDS.has(r.soutien) ? candName(r.soutien) : null;
  return "Candidature retirée" + (r.date ? " le " + dateFr(r.date) : "") + (soutien ? " ; soutien : " + soutien : "") + ".";
}
const candName = id => state.masked ? MASK[id].name : CANDS.get(id).name;
const candCode = id => state.masked ? MASK[id].code : CANDS.get(id).code;
const candShort = id => state.masked ? MASK[id].name : (CANDS.get(id).last_name || CANDS.get(id).name);
function candColor(id) {
  if (state.colorMode === "compare") {
    const i = state.compare.indexOf(id);
    return i >= 0 ? `var(--cmp-${i + 1})` : "var(--muted-mark)";
  }
  const base = teinte(CANDS.get(state.masked ? MASK[id].teinte : id));
  return estRetire(id) ? `color-mix(in oklab, ${base} 45%, #9ca3af)` : base;  // retiré : teinte grisée, encore reconnaissable
}
// Couleur d'un candidat dans le thème courant : le registre donne deux palettes (claire, sombre), choisies pour que deux
// candidats ne se confondent pas ; sans couleur sombre, la claire éclaircie.
function teinte(c) {
  if (document.documentElement.dataset.dark !== "1") return c.color;
  return c.color_sombre || `color-mix(in oklab, ${c.color} 62%, white)`;
}
// Pictos des thèmes : symboles dessinés au trait (#pi-<thème>, en tête du corps de page), dans la couleur du candidat sur le
// graphique ; même dessin sur tous les systèmes. Thème sans symbole : un point.
// Fiches et menus : picto du thème (dans la couleur du candidat) et étoile à branches du candidat, devant un nom.
function pictoEl(t, color) {
  const sv = document.createElementNS(NS, "svg"); sv.setAttribute("viewBox", "0 0 24 24"); sv.setAttribute("class", "chip-picto fiche-picto"); sv.setAttribute("aria-hidden", "true");
  if (color) sv.style.color = color;
  const u = document.createElementNS(NS, "use"); u.setAttribute("href", "#pi-" + t); sv.append(u); return sv;
}
function etoileEl(c) {
  const sv = document.createElementNS(NS, "svg"); sv.setAttribute("viewBox", "-14 -14 28 28"); sv.setAttribute("class", "fiche-etoile"); sv.setAttribute("aria-hidden", "true");
  const pa = document.createElementNS(NS, "path"); pa.setAttribute("d", etoileBranches(12.5, 5.3)); pa.setAttribute("fill", candColor(c)); sv.append(pa); return sv;
}
// Un signe par niveau, le même que dans les rangées et sur la carte : disque et picto pour un thème, rond et nombre de
// propositions pour un sujet, étoile pour un candidat, point pour une proposition. Le picto d'un thème ne sert jamais à un sujet.
function themeEl(t, couleur) {
  const e = creer("span", "sg-theme"); e.setAttribute("aria-hidden", "true");
  if (couleur) e.style.setProperty("--c", couleur);
  e.append(pictoEl(t)); return e;
}
function sujetEl(id, n = propsDuSujet(id).filter(p => CANDS.has(p.c) && !state.hiddenCands.has(p.c)).length) {
  const e = creer("span", "sg-sujet", String(n)); e.setAttribute("aria-hidden", "true"); return e;
}
const motNiveau = mot => creer("span", "sg-mot", mot);
// Fiche d'un candidat, d'un thème ou d'une proposition : un liseré de la couleur du candidat en haut du tiroir.
function couleurFiche(box, c) { box.classList.add("a-cand"); box.style.setProperty("--cand", candColor(c)); }
function pictoSvg(g, id, color) {
  if (document.getElementById("pi-" + id)) {
    el("use", { href: "#pi-" + id, x: -5.8, y: -5.8, width: 11.6, height: 11.6, class: "picto-trait", "pointer-events": "none", style: `color:${color || "var(--text-secondary)"}` }, g);
  } else el("circle", { r: 2.2, fill: color || "var(--text-secondary)", "pointer-events": "none" }, g);
}
const themeName = id => (THEMES.get(id) || {}).short || id;
const themeFull = id => themeName(id);  // nom du thème (les pictos ne sont plus des émojis dans les textes)
