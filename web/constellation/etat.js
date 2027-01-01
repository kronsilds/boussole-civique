"use strict";
const DATA_PARAM = new URLSearchParams(location.search).get("data");
const DATA_URL = DATA_PARAM && /^[\w./-]+\.json$/.test(DATA_PARAM) && !DATA_PARAM.includes("..") ? DATA_PARAM : "../donnees/donnees_interface_2027.json";
const NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
let LAST_TYPE = "mouse";
const TOUCH = matchMedia("(pointer: coarse)").matches;  // écran tactile : zones de toucher plus grandes, gestes du doigt
const state = {
  x: "eco", y: "culturel", halo: "importance", scope: "all", colorMode: "party", weighted: true, centres: true,
  labels: false, fit: true, pictos: true, zonesMarges: false, etoilesThemes: false, propsSujets: false, axesVides: false, themeCompare: true, themeCam: "cadree", candSort: "n", stat: "robust", masked: false, list: false, tab: "stars", search: "", sens: false, zoom: null, selected: null,
  listAxis: null, hiddenCands: new Set(), hiddenThemes: new Set(), compare: [], rows: 200, sort: { key: "n", dir: -1 },
  sujets: [],     // sujets précis choisis (vide : tous) ; tableau remplacé à chaque choix, jamais modifié sur place
  affichage: "",  // "sujet" (sans axe), "rangees" (un axe), "carte" (deux) ; "" : rangées ou carte d'après le sujet (forme)
  w: { cult_soc: 1, cult_ouv: 1, ideo_eco: 1, ideo_cult: 2, ideo_sov: .5, ideo_ecolo: .5, imp_programme: .5, imp_media: .25, imp_votes: .25 },
};
let D, AXES, CANDS, THEMES, MASK = {}, LAST_STARS = [];

// ---------- Lecture qualitative des axes ----------
// bands : libellés courts calés sur les ancres de l'échelle ; light : nuances proches du centre (axes signés).
// cuts : seuils pour les axes 0..100. colors : teinte du pôle bas et du pôle haut (fond et curseurs).
// crans : axes calculés qui n'ont que quelques paliers ; la jauge d'une proposition les montre, au lieu d'une échelle continue.
// aide : une phrase en mots courants, affichée au survol des menus d'axes et dans l'infobulle des marges.
// menu : libellé du menu quand le titre seul ne suffit pas (axe combiné).
// exp : dimension expérimentale ; la phrase dit pourquoi (menus, pastille à côté du curseur).
const regleRevenu = k => k === "revenu_position"
  ? "Les deux modèles identifient un effet sur les ménages. Leurs estimations du public visé diffèrent de 25 points au plus. La note est leur moyenne."
  : "Les deux modèles identifient un effet sur les ménages et s’accordent sur le sens de cet axe. La note est leur moyenne.";
const EXP_REVENU_DEUX = "Expérimental. La note repose sur l’accord de deux modèles d’IA. Lors du contrôle humain, l’effet sur le revenu a été confirmé dans 25 cas sur 28. Les cinq classes ont le même poids et représentent environ 30, 30, 30, 9 et 1 % des ménages.";
const EXP_REVENU = "Expérimental : les classes de revenu sont la famille de questions la moins fiable (de 55 à 70 % de réponses justes sur les cas disputés relus à la main), et les cinq classes pèsent pareil alors qu’elles regroupent environ 30, 30, 30, 9 et 1 % des ménages.";
const UI = {
  eco: { title: "Économie", poles: ["Plus d’État", "Plus de marché"], colors: ["red", "blue"],
    aide: "Impôts, dépenses publiques, droit du travail, services publics : la mesure donne-t-elle plus de place à l’État et à la redistribution, ou au marché ?",
    // Libellés fidèles au calcul (sens État/redistribution × force du levier × ampleur), pas à une étiquette idéologique.
    bands: ["Intervention forte", "Plus d’État, redistribution", "Neutre ou mixte", "Moins d’État, allègements", "Retrait fort de l’État"],
    light: ["Correctif social", "Allègement ciblé"] },
  culturel: { title: "Société", menu: "Société (libertés et immigration)", poles: ["Libertés, accueil", "Ordre, fermeture"], colors: ["teal", "ochre"],
    aide: "Réunit deux axes : « Libertés et ordre » et « Immigration ». Les poids se règlent dans « Plus de réglages ».",
    bands: ["Très ouvert", "Libertés, accueil", "Équilibré", "Ordre, fermeture", "Fermeture forte"], light: ["Plutôt ouvert", "Plutôt d’ordre"] },
  ideologie: { title: "Gauche – droite", menu: "Gauche – droite (synthèse de quatre axes)", poles: ["Gauche", "Droite"], colors: ["red", "blue"],
    aide: "Synthèse de l’économie, de la société, de l’Europe et de l’environnement, selon des poids réglables dans « Plus de réglages ». Une convention, pas une mesure directe.",
    bands: ["Très à gauche", "Gauche", "Centre", "Droite", "Très à droite"], light: ["Centre gauche", "Centre droit"] },
  soc: { title: "Libertés et ordre", poles: ["Libertés", "Ordre, autorité"], colors: ["teal", "ochre"],
    aide: "Justice pénale, sécurité, mœurs, laïcité, droits individuels : la mesure étend-elle les libertés ou renforce-t-elle l’ordre et l’autorité ?",
    bands: ["Libertés étendues", "Libertés", "Équilibré", "Ordre, autorité", "Ordre strict"], light: ["Plutôt libertés", "Plutôt autorité"] },
  ouverture: { title: "Immigration", poles: ["Accueil", "Fermeture"], colors: ["teal", "ochre"],
    aide: "Entrée, séjour, asile, naturalisation, et droits des étrangers (aides, priorité nationale) : la mesure ouvre-t-elle ou ferme-t-elle ?",
    bands: ["Ouverture large", "Ouverture encadrée", "Équilibré", "Contrôle renforcé", "Fermeture"], light: ["Plutôt accueil", "Plutôt contrôle"] },
  sov: { title: "Europe ou nation", poles: ["Europe", "Nation"], colors: ["indigo", "ochre"],
    aide: "Qui décide : l’Union européenne et les accords internationaux, ou la France seule ?",
    bands: ["Fédéralisme européen", "Coopération européenne", "Équilibre", "Autonomie nationale", "Sortie des traités"], light: ["Plutôt européen", "Plutôt national"] },
  ecolo: { title: "Environnement", poles: ["Production d’abord", "Transition"], colors: ["grey", "green"],
    aide: "La mesure allège-t-elle les contraintes environnementales pour produire, ou renforce-t-elle la protection de l’environnement ?",
    bands: ["Production d’abord", "Normes allégées", "Neutre", "Protection renforcée", "Transition contraignante"], light: ["Légère priorité production", "Légère protection"] },
  // Axes ajoutés par le questionnaire q2 (affichés seulement si l'export en contient des notes).
  inst: { title: "Contre-pouvoirs", poles: ["Renforcés", "Affaiblis"], colors: ["teal", "ochre"],
    aide: "Juges, Parlement, presse, autorités indépendantes : la mesure renforce-t-elle ou affaiblit-elle ceux qui contrôlent le pouvoir ?",
    bands: ["Nettement renforcés", "Renforcés", "Inchangés", "Affaiblis", "Nettement affaiblis"], light: ["Un peu renforcés", "Un peu affaiblis"] },
  inter: { title: "Alliances", poles: ["Engagement", "Non-alignement"], colors: ["indigo", "ochre"],
    aide: "OTAN, soutien aux alliés, coalitions : la France s’engage-t-elle davantage avec ses alliés, ou prend-elle ses distances ?",
    bands: ["Engagement fort", "Engagement", "Équilibre", "Distance", "Non-alignement"], light: ["Plutôt engagé", "Plutôt distant"] },
  defense: { title: "Défense", poles: ["Moins de moyens", "Plus de moyens"], colors: ["grey", "indigo"],
    aide: "Budget, effectifs et équipements militaires : en baisse ou en hausse ?",
    bands: ["Forte baisse", "Baisse", "Inchangé", "Hausse", "Forte hausse"], light: ["Légère baisse", "Légère hausse"] },
  rupture: { title: "Ampleur du changement", poles: ["Ajustement", "Rupture"], colors: ["grey", "indigo"],
    // Une réforme annoncée sans détail est lue comme un ajustement : ne pas l'écrire « statu quo » (décision du 2026-12-26).
    aide: "Ajustement, réforme notable, ou rupture qui change tout un système ? Quel qu’en soit le sens. Une réforme annoncée sans dire ce qui change compte comme un ajustement : ce n’est pas un jugement sur son importance.",
    crans: [0, 50, 100], cuts: [17, 50, 83], bands: ["Ajustement ou peu détaillé", "Plutôt ajustement", "Réforme", "Refonte"] },
  rights_income: { title: "Public touché", poles: ["Quelques-uns", "Tout le monde"], colors: ["grey", "indigo"],
    aide: "Combien de personnes la mesure touche-t-elle directement : un petit groupe, une catégorie, ou toute la population ?",
    crans: [0, 50, 100], cuts: [17, 50, 83], bands: ["Quelques acteurs", "Catégorie ciblée", "Grande catégorie", "Toute la population"] },
  // Les trois dimensions de revenu sont marquées expérimentales (décision du 2026-11-23, revue d'Opus) : `exp` s'affiche
  // dans les menus et à côté du curseur.
  revenu_position: { title: "Ménages visés", poles: ["Modestes", "Très aisés"], colors: ["teal", "ochre"], exp: EXP_REVENU,
    aide: "Pour les mesures qui touchent le revenu des ménages : lesquels sont concernés, des plus modestes aux plus aisés ?",
    bands: ["Surtout les modestes", "Modestes et classes moyennes", "Tous les niveaux", "Cadres et aisés", "Surtout les très hauts revenus"],
    light: ["Plutôt modestes", "Plutôt aisés"] },
  revenu_redistrib: { title: "Redistribution", poles: ["Vers les modestes", "Vers les aisés"], colors: ["teal", "ochre"], exp: EXP_REVENU,
    aide: "Qui y gagne et qui y perd : l’argent va-t-il plutôt vers les ménages modestes ou vers les ménages aisés ?",
    bands: ["Nettement vers les modestes", "Vers les modestes", "Sans effet redistributif", "Vers les aisés", "Nettement vers les aisés"],
    light: ["Légèrement vers les modestes", "Légèrement vers les aisés"] },
  revenu_effet: { title: "Gain ou perte des ménages", poles: ["Ils perdent", "Ils gagnent"], colors: ["ochre", "indigo"], exp: EXP_REVENU,
    aide: "Les ménages touchés par la mesure y gagnent-ils ou y perdent-ils, en revenu ?",
    bands: ["Perdent fortement", "Perdent", "Neutre", "Gagnent", "Gagnent fortement"], light: ["Perdent un peu", "Gagnent un peu"] },
  // Accès aux droits selon le statut : compris dans l'axe Immigration (q2) ; gardé pour lire d'anciennes données, hors menus.
  rights_status: { title: "Accès aux droits des étrangers", poles: ["Réservé aux nationaux", "Universel"], colors: ["ochre", "teal"],
    cuts: [12.5, 37.5, 62.5, 87.5], bands: ["Réservé aux nationaux", "Conditionné", "Inchangé", "Étendu", "Universel"] },
  // Ancienne « faisabilité » (renommée le 2026-11-23 : le mot laissait croire à une estimation des chances d'aboutir).
  // Même champ et même échelle : 0 = obstacle majeur (révision de la Constitution), 100 = aucun obstacle (décret).
  // Ni vert ni ocre (2026-12-23) : ils jugeaient la mesure, et se confondent pour une partie des daltoniens.
  feasibility: { title: "Obstacle juridique", poles: ["Obstacle majeur", "Aucun obstacle"], colors: ["indigo", "grey"],
    aide: "Quel texte faut-il pour appliquer la mesure : un simple décret (aucun obstacle), une loi, un traité, une révision de la Constitution (obstacle majeur) ? Ce n’est pas une estimation des chances d’aboutir.",
    crans: [0, 25, 50, 75, 100], cuts: [12.5, 37.5, 62.5, 87.5], bands: ["Majeur", "Fort", "Moyen", "Faible", "Aucun"] },
  importance: { title: "Importance dans le programme", poles: ["Secondaire", "Centrale"], colors: ["grey", "indigo"],
    aide: "Place de la mesure dans le programme : reprise, précise, mise en avant, ou mentionnée en passant.",
    cuts: [30, 45, 60], bands: ["Secondaire", "Notable", "Importante", "Centrale"] },
  precision_llm: { title: "Précision", poles: ["Vague", "Très précise"], colors: ["grey", "indigo"],
    aide: "La mesure est-elle chiffrée et détaillée, ou reste-t-elle une orientation générale ?",
    cuts: [25, 50, 75], bands: ["Vague", "Générale", "Précise", "Très précise"] },
  n: { title: "Nombre de propositions", poles: ["Peu", "Beaucoup"], colors: ["grey", "indigo"] },
};
// Menus d'axes, par famille. « Effet sur les revenus » (identique à « Gain ou perte des ménages » en q2) et « Accès aux
// droits » (compris dans « Immigration » en q2) n'y figurent plus : ils doublaient un autre axe.
const AXE_GROUPES = [
  ["Grandes orientations", ["eco", "culturel", "ideologie"]],
  ["Orientations par sujet", ["soc", "ouverture", "sov", "ecolo", "inst", "inter", "defense"]],
  ["Qui est concerné, qui y gagne", ["rights_income", "revenu_position", "revenu_effet", "revenu_redistrib"]],
  ["Nature de la mesure", ["rupture", "feasibility", "importance", "precision_llm"]],
];
const uiOf = k => UI[k] || { title: AXES[k].label, poles: [AXES[k].low || "", AXES[k].high || ""], colors: ["grey", "indigo"] };
function qual(k, v) {
  if (v == null) return "sans rapport";
  const u = UI[k];
  if (!u || !u.bands) return fmtAxis(k, v);
  if (u.cuts) { const i = u.cuts.findIndex(c => v < c); return u.bands[i < 0 ? u.bands.length - 1 : i]; }
  const [b0, b1, b2, b3, b4] = u.bands, [l1, l3] = u.light;
  return v <= -65 ? b0 : v <= -30 ? b1 : v < -10 ? l1 : v <= 10 ? b2 : v < 30 ? l3 : v < 65 ? b3 : b4;
}
// Le même mot au milieu d'une phrase : seule l'initiale change (« plus d'État » garde sa majuscule).
const motAxe = (k, v) => { const t = qual(k, v); return t[0].toLowerCase() + t.slice(1); };
// Repères posés sur un axe : centre de chaque bande (libellé) et limites entre bandes (petits traits).
function bandMarks(k) {
  const u = UI[k], [lo, hi] = AXES[k].range;
  if (!u || !u.bands) return { labels: [], bounds: [] };
  if (!u.cuts) return { labels: [[-82.5, u.bands[0]], [-47.5, u.bands[1]], [0, u.bands[2]], [47.5, u.bands[3]], [82.5, u.bands[4]]], bounds: [-65, -30, 30, 65] };
  const edges = [lo, ...u.cuts, hi];
  return { labels: u.bands.map((b, i) => [(edges[i] + edges[i + 1]) / 2, b]), bounds: u.cuts };
}
const poleColors = k => uiOf(k).colors.map(c => `var(--pole-${c})`);
function gradientCss(k) {
  const [a, b] = poleColors(k);
  return `linear-gradient(90deg, color-mix(in srgb, ${a} 60%, var(--surface-2)), var(--surface-2) 50%, color-mix(in srgb, ${b} 60%, var(--surface-2)))`;
}
function confWord(c) { return c == null ? "" : c < .4 ? "faible" : c < .65 ? "moyenne" : c < .85 ? "élevée" : "très élevée"; }
const axisOption = k => { const u = uiOf(k), exp = u.exp ? " (expérimental)" : ""; return u.poles[0] ? `${u.menu || u.title}${exp} : ${u.poles[0]} ↔ ${u.poles[1]}` : (u.menu || u.title) + exp; };
const expAxe = u => u.exp === EXP_REVENU && revenusDeux() ? EXP_REVENU_DEUX : u.exp;
const aideAxe = k => { const u = uiOf(k); return [expAxe(u), u.aide].filter(Boolean).join(" "); };
