"use strict";
// ---------- Aide « Qu'est-ce que c'est ? » : expliquer ce qu'on pointe, à tout moment ----------
// L'aide accompagne sans rien bloquer : ce qu'on survole s'encadre et s'explique dans un panneau posé dans un coin, un
// clic agit comme d'habitude. Au doigt, un premier toucher explique et un second agit. L'infobulle ordinaire est masquée le temps de l'aide.
// Les définitions de DEFS servent aussi à la visite guidée (visite.js) : une explication ne se corrige qu'ici.

const DEFS = {
  // Ce qu'un axe demande, en une phrase ; les deux axes combinés ont la leur (leur aide parle de réglages).
  question: k => ({
    culturel: "Cet axe réunit deux questions : la mesure étend-elle les libertés ou renforce-t-elle l’ordre ? Ouvre-t-elle ou ferme-t-elle à l’immigration ?",
    ideologie: "Cet axe résume l’économie, la société, l’Europe et l’environnement en une seule ligne : une convention, pas une mesure directe.",
  })[k] || aideAxe(k),
  sens: (cote, k) => `Plus une proposition est ${cote === "x" ? "à gauche" : "en bas"}, plus elle va vers « ${uiOf(k).poles[0]} » ; plus elle est ${cote === "x" ? "à droite" : "en haut"}, vers « ${uiOf(k).poles[1]} ».`,
  titreAxe: (cote, k) => `${cote === "x" ? "De gauche à droite" : "De bas en haut"} : ${uiOf(k).title}`,
  marges: "Les deux bandes, sous la carte et à sa gauche, recueillent ce qui ne touche qu’à un seul des deux axes : on le range à sa place sur celui-là, sans inventer l’autre.",
  zones: "Le cadre en tirets contient une proposition sur deux ; le cadre pâle, en petits points, les contient toutes. Petits cadres : des propositions proches. Grands cadres : des propositions variées.",
  pastille: "La pastille ronde les résume : elle est placée au milieu d’elles. Son pictogramme dit le thème, sa couleur le candidat.",
  quarts: "Les deux traits du milieu découpent la carte en quatre quarts, nommés d’après les deux axes.",
  proches: "Deux étoiles proches le sont sur ces deux axes, pas forcément ailleurs.",
  fragile: C => {
    const n = C.ctr.faible.n;
    return `Pâle, contour en pointillés : la place de cette étoile repose sur trop peu de propositions. Ici, ${candName(C.ctr.c)} n’en a ${n ? `que ${n}` : "aucune"} sur « ${uiOf(C.ctr.faible.k).title} » (il en faut 7). `
      + "Quelques-unes de plus, par exemple dans un programme complété, pourraient la déplacer nettement. Cela ne dit rien de sa candidature.";
  },
};

// Commandes et panneaux hors du graphique : le premier sélecteur qui contient ce qu'on pointe l'emporte.
const AIDE_INTERFACE = [
  [".carte-grand", "Carte en plein écran", "Agrandissez la carte pour la déplacer avec un doigt et zoomer en pinçant. Réduire ramène à la page."],
  ["#carteLecture select", "Repérer un candidat", "Choisissez un nom pour le repérer sur la carte, puis ouvrez sa fiche."],
  ["#carteLecture button", "Voir la fiche", "Retrouvez la sélection sous la carte. Le lien de retour vous ramène à la même vue."],
  [".fiche-sujet .fil-lien", "Retour au thème", "Retrouvez les autres sujets de ce thème, tous candidats confondus."],
  [".fiche-sujet .titre-sujet", "Le sujet choisi", "La fiche rassemble les propositions par candidat. Comparez les réponses ou consultez les citations."],
  ["#detail .sj-chip[aria-pressed]", "Filtrer par candidat", "Sélectionnez un ou plusieurs noms pour les comparer. Désélectionnez-les pour retrouver tous les candidats."],
  [".sj-filtre > summary", "Filtrer par candidat", "Ouvrez la liste et choisissez les personnes à comparer."],
  [".sj-propositions .fiche-suite", "Autres propositions", "Dépliez les autres propositions de ce candidat sur le même sujet."],
  [".fiche-prop, .sj-une", "Ouvrir la proposition", "La fiche présente le résumé, la source et les positions. Dépliez la citation pour lire les mots du document."],
  [".sj-actions .sj-btn", e => e.textContent.trim(), e => e.matches("a") ? "Ouvrez la page du sujet pour retrouver les extraits dans leur contexte." : forme() === "sujet" ? "Retrouvez la proposition sur les axes de la carte ou des rangées." : "Comparez les réponses des candidats question par question."],
  [".fiche-citation > summary", "Citation et contexte", "Dépliez ce passage pour distinguer les mots du document du résumé de la fiche."],
  ["#detail .slider .badge.exp", "Revenus expérimentaux", e => e.title],
  ["#detail .sl-info", "Détail de la position", "Affichez la note, son échelle et la règle de calcul."],
  ["#detail .sl-conf", "Confiance déclarée", e => e.title],
  [".axe-pop button[data-k]", e => uiOf(e.dataset.k).title, e => aideAxe(e.dataset.k)],
  ["#niveauChoix", "Affichage", "« Sujet » : une question et la réponse de chacun, sans axes. « Rangées » : un seul axe, une rangée par candidat. « Carte » : deux axes."],
  [".sj-repartition", "Les candidats par catégorie", "Une colonne par candidat : chacun n’est compté qu’une fois. L’étoile pleine dit dans quelle catégorie sa proposition est classée ; un trait relie ses étoiles s’il en a plusieurs. Étoile vide : ses propositions ne permettent pas de répondre, ou parlent d’autre chose. Une même catégorie peut réunir des mesures différentes."],
  [".sj-rel", "Les autres candidats", "Leurs noms, puis, au clic, leurs propositions sur ce sujet. = : même catégorie de réponse ; ≠ : catégorie opposée. Ce n’est ni un accord ni un désaccord établi : ouvrez la proposition pour lire son extrait."],
  [".sj-silence", "Sans réponse classée", "La question reste ouverte : l’extrait ne permet pas de choisir une réponse, ou la proposition parle d’autre chose. Un clic montre les questions exactes et les réponses possibles."],
  [".sj-bloc", "Classement par l’Atlas", "Un modèle range cette proposition, question par question, à partir de son titre et de son extrait. Ce classement n’est pas vérifié par une personne. Dessous, les autres candidats sur le même sujet."],
  [".sj-colonne", "Une colonne par réponse", "Un modèle a classé ces propositions dans la même colonne. Une catégorie commune ne suffit pas à établir un accord. Ouvrez un titre pour lire la citation et la source."],
  [".sj-rep", "Les propositions du candidat", "Ouvrez le nom pour sa fiche ou le titre pour sa source. Le bouton + indique combien d’autres propositions sont disponibles."],
  [".nv-sujet", "Un sujet", "Un thème se divise en sujets précis. Le nombre dans le rond compte les propositions des candidats affichés. Un clic les compare."],
  [".nv-theme", "Un thème", "Un clic montre ses sujets."],
  ["#reponsesView", "Sujet", "Un sujet, sa question, et la réponse de chaque candidat, sans axes."],
  [".sj-pastille.sj-moyeu", "Le thème ouvert", "La pastille du thème, au centre des propositions du candidat. Ses sujets s’en déploient au bout d’une branche. Un clic montre ses sujets un par un, ou les replie."],
  [".sj-pastille", "Un thème", "Survolez une pastille pour comparer les positions. Cliquez pour ouvrir ce thème chez tous les candidats : ses sujets se déploient."],
  [".sj-sujet.sj-moyeu", "Le sujet ouvert", "Le rond est au centre des propositions du candidat sur ce sujet ; le nombre les compte. Un clic ouvre la fiche du candidat."],
  [".sj-sujet", "Un sujet", "Un thème se divise en sujets précis. Le nombre compte les propositions du candidat sur ce sujet ; le rond est au centre d’elles sur l’axe. Survolez-le pour le retrouver chez les autres, cliquez pour comparer toutes les propositions."],
  [".sj-sujet-nom, .sj-sujets", "Un sujet", "Un thème se divise en sujets précis. Survolez son nom pour le repérer chez chaque candidat, cliquez pour comparer toutes leurs propositions sur ce sujet."],
  [".sj-cle", "Les formes", "Un thème contient des sujets, un sujet contient des propositions. Chaque trait relie une marque à celle qui la contient."],
  [".sj-conseil", "Un axe mieux adapté", "Peu de propositions de cette sélection sont notées sur l’axe affiché. Celui-ci en place davantage."],
  [".fs-groupe", "Un sujet de la fiche", "Le nombre compte les propositions du candidat sur ce sujet. Un clic les déplie ; « Comparer » montre les autres candidats sur le même sujet."],
  [".sj-point.sel", "La proposition ouverte", "Un anneau noir la cerne tant que sa fiche est ouverte."],
  [".sj-point", "Une proposition", () => TOUCH ? "Chaque point représente une proposition. Touchez à nouveau pour ouvrir sa fiche." : "Un point par proposition. Un clic ouvre sa fiche."],
  [".sj-reperes", "Un seul axe", "Le nombre près de l’axe compte les propositions notées sur cet axe parmi la sélection. Celles sans note se rangent à droite, hors axe."],
  ["#rangeesView", "Rangées", "Une rangée par candidat. L’étoile marque sa position sur l’axe ; un thème ouvert, puis un sujet, prennent sa place au centre de leurs propositions. Le nombre près du nom compte ses propositions dans la sélection."],
  ["#sujetsBtn", "Sujets", "Ouvre la liste des sujets précis (nucléaire, loyers…) : en choisir un ne garde que les propositions qui en parlent."],
  [".rattachees", "Autres passages de ses documents", "La même mesure répétée ailleurs par ce candidat, ou une partie de cette mesure. Chaque passage garde sa citation et sa source ; l’ensemble ne compte qu’une fois."],
  [".voisins-props", "Le même sujet ailleurs", "Les propositions les plus proches par le sens chez d’autres candidats : le même sujet, pas forcément le même avis."],
  [".vue-etoiles", "Candidats ou + thèmes", "« Candidats » ne montre qu’une étoile par candidat ; « + thèmes » ajoute les pastilles de thème de tous."],
  [".zoomctl", "Zoom", () => TOUCH && UNE_COLONNE.matches ? "En plein écran, glissez pour déplacer la carte et pincez pour zoomer. « Recadrer » revient à la vue de départ." : "Glissez pour déplacer la carte. « Recadrer » revient à la vue de départ. Maintenez V pour voir toute la carte ou appuyez brièvement pour garder cette vue."],
  [".cmp-bandeau", "Candidats choisis", "Les candidats choisis ; à deux ou trois, chacun prend une couleur distincte. On en retire, on en ajoute ou on affiche tout ici."],
  [".fil-ariane", "Où l’on est", "Toujours dans cet ordre : le thème (disque et dessin), le sujet (rond et nombre de propositions), le candidat (étoile), la proposition (point). Un clic sur un niveau l’ouvre : un thème ou un sujet chez tous les candidats, un candidat avec tous ses thèmes. La première entrée referme tout."],
  ["#crumbs", "La carte", "Cette ligne dit ce que montre la carte, et porte les boutons pour changer les marques ou le cadrage."],
  ["#vues", "Vues et partage", "Des exemples pour les trois affichages, vos vues enregistrées dans ce navigateur et le lien à partager."],
  [".recherche", "Recherche", "Saisissez un mot ou une question et validez avec Entrée ou la loupe. L’Atlas cherche vos mots, puis peut ajouter des propositions formulées autrement."],
  ["#candsBtn", "Candidats", "Ouvre la liste des candidats, à côté de la carte : un clic en choisit un, deux ou trois choisis se comparent."],
  ["#themesBtn", "Thèmes", "Ouvre la liste des thèmes : seuls les thèmes choisis comptent dans la carte et dans la position des candidats."],
  ["#choixPanneau", "Choisir", "Un clic choisit, un second retire ; rien de choisi veut dire tous. Au survol, ce que désigne la ligne ressort sur la carte."],
  ["#guideBtn", "Aide", "Les points de départ, la visite guidée et le guide de lecture."],
  ["#masked", "Noms masqués", "Cache les noms et les couleurs pour comparer les positions sans savoir qui est qui."],
  ["#viewToggle", "Carte ou liste", "La liste donne les mêmes données dans un tableau à trier."],
  ["#themeToggle", "Clair ou sombre", "Change l’habillage de la page, pas les données."],
  ["#chercherBtn", "Chercher", "Ouvre le champ de recherche. Validez avec Entrée ou la loupe."],
  ["#reglagesBtn", "Filtres", "Ouvre la recherche, le partage et les réglages de la vue."],
  [".field:has(#axisX), .field:has(#axisY)", "Choisir les axes", "Ce que la carte montre de gauche à droite et de bas en haut. On les change aussi en cliquant leur titre sur la carte, avec les flèches haut et bas quand ce titre a le focus, ou depuis une fiche, en cliquant le nom d’un axe."],
  [".field:has(#axisHalo)", "Halo", "Le halo autour d’une pastille : plus il est grand, plus la valeur choisie ici est forte."],
  [".field:has(#scope)", "Quelles propositions", "Toutes les propositions notées, ou les huit plus importantes par thème et candidat, pour comparer à volume égal."],
  [".field:has(#stat)", "Position d’une pastille", "La façon de résumer les propositions en un point. La moyenne robuste écarte les extrêmes."],
  [".toggle:has(input)", "Réglage d’affichage", null],  // son libellé et son infobulle disent ce qu'il fait
  ["#weights", "Poids", "Comment se composent les axes qui en réunissent plusieurs : une convention que vous pouvez changer."],
  ["#settingsPanel", "Plus de réglages", "Axes, halo, nombre de propositions, pondération : ce qui change la façon de calculer et de dessiner la carte."],
  ["#notice", "Avertissement", "Les positions viennent de notes produites par des modèles à partir des textes, sans le nom des candidats."],
  [".pagenav", "Les pages du site", "Avertissement, Méthode, Coulisses, Journal, Sources : d’où viennent les données, et ce qu’elles ne disent pas."],
  ["#detail .fiche-texte", "Le résumé", "La proposition en une ou deux phrases. La ligne au-dessus dit qui l’a écrit quand on le sait : un modèle, ou la campagne. Les mots exacts du document sont dans l’extrait, dessous."],
  ["#detail .fiche-lecture", "Qui a vérifié la proposition ?", "Ouvrez les repères pour distinguer l’accord des modèles, l’arbitrage et la relecture humaine. Les réponses aux questions du sujet sont classées séparément."],
  ["#detail .fiche-repli", "Détail de l’analyse", "Ce que demande la mesure et ses autres axes. Un clic déplie les explications."],
  ["#detail blockquote", "L’extrait", "Les mots exacts du document. Le document peut parler du candidat à la troisième personne : ce n’est pas toujours lui qui s’exprime."],
  ["#detail .fiche-source .vers-document", "Lire le passage dans son document", "Ouvre le document à cet endroit, avec la citation entourée par l’Atlas. « Document d’origine » mène au site où il a été publié ; « Sur la carte » ramène ici."],
  ["#detail a[href^='http']", "La source", "Le document d’où vient la citation, sur le site où il a été publié."],
  [".sl-axe, .sl-choix", "Changer d’axe", "Montre cet axe dans la vue : à l’horizontale ou à la verticale sur la carte, de gauche à droite dans les rangées."],
  [".sl-count", "Combien de propositions", "Le nombre de propositions notées sur cet axe. Un clic les affiche."],
  [".axes-vides", "Sans note", "Ces axes ne permettent pas de situer le texte. Une absence de note ne signifie pas que la position est neutre."],
  [".slider", e => e.querySelector(".sl-head span").textContent, e =>
    "Le rond situe la position entre les deux pôles." + (e.querySelector(".sl-etoile") ? " L’étoile situe tout le programme du candidat, tous thèmes réunis, comme sur la carte." : "")
      + (e.querySelector(".sl-cran") ? " Les points sont les paliers de cette note." : "") + (e.querySelector(".sl-conf") ? " À droite, la confiance que le modèle déclare dans sa réponse, de une à quatre barres." : "") + (e.querySelector(".sl-range") ? " La bande indique la dispersion des propositions." : "")
      + (e.querySelector(".sl-axe") ? " Cliquez le nom de l’axe pour l’afficher dans la vue" + (e.draggable ? ", ou glissez cette ligne sur un axe de la carte." : ".") : "")],
  [".a-cand .fil-titre", "Où c’est rangé, et qui le propose", "Le thème et le sujet, puis le candidat, comme dans le chemin en haut de la page. Survolez un nom pour le repérer dans la vue, cliquez pour l’ouvrir."],
  [".fiche-fermer, .backchart", "Retour", e => e.title || e.textContent],
  ["#detail", "La fiche", "Le détail de la sélection : un candidat, un thème ou une proposition, jusqu’à la citation et la source."],
  ["#unrated", "Hors carte", "Les thèmes ou propositions sans note sur les deux axes. On peut ouvrir leurs fiches ici."],
  ["#tabStars, #tabProps", "Deux tableaux", "Les pastilles (un candidat sur un thème) ou les propositions une à une."],
  ["#table th", "Trier", "Un clic sur un titre de colonne range le tableau selon cette colonne."],
  ["#listView", "La liste", "Les mêmes données que la carte, en tableau. Une ligne ouvre le détail."],
];

// cle : ce qui est expliqué ; arme : élément au doigt déjà expliqué (le toucher suivant agit) ; dernier : dernier élément
// cliqué, celui dont parlent les boutons du panneau (ils restent ainsi atteignables, quoi qu'on survole en chemin).
let AIDE = null;

function basculerAide() { if (AIDE) fermerAide(); else ouvrirAide(); }
function ouvrirAide() {
  if (AIDE || !D || pageCourante() || document.querySelector("dialog[open]")) return;
  if (VISITE) finVisite(true);
  hideTip();
  mesurer("outil", "aide");
  const T = creerCalque("Qu’est-ce que c’est ?");
  T.voile.style.display = T.fleche.style.display = "none";  // rien ne s'assombrit : la carte reste à manipuler
  T.bulle.classList.add("aide-panneau");
  document.body.append(T.calque, T.bulle);
  document.body.classList.add("en-aide");
  AIDE = { T, vue: null, dernier: null, arme: null, point: null, attente: 0 };
  const suivre = () => { if (!AIDE) return; encadrerAide(); T.raf = requestAnimationFrame(suivre); };
  montrerAide(null);
  T.raf = requestAnimationFrame(suivre);
}
function fermerAide() {
  if (!AIDE) return;
  const { T, attente } = AIDE;
  clearTimeout(attente); cancelAnimationFrame(T.raf); AIDE = null;
  T.calque.remove(); T.bulle.remove();
  document.body.classList.remove("en-aide");
}
// Cadres autour de ce qui est expliqué, relus à chaque image (la caméra bouge) ; écrits seulement s'ils changent.
function encadrerAide() {
  const T = AIDE.T, cache = !!document.querySelector("dialog[open]");
  const rs = cache || !AIDE.vue ? [] : AIDE.vue.rects().filter(r => r.w > 4 && r.h > 4);
  const trace = JSON.stringify([cache, rs.map(r => [r.x, r.y, r.w, r.h].map(Math.round))]);
  if (trace === T.trace) return;
  T.trace = trace;
  T.calque.style.display = T.bulle.style.display = cache ? "none" : "";
  T.cadres.replaceChildren();
  for (const r of rs) {
    const a = { x: r.x, y: r.y, width: r.w, height: r.h, rx: 10 };
    el("rect", { ...a, class: "visite-cadre-fond" }, T.cadres);
    el("rect", { ...a, class: "visite-cadre" }, T.cadres);
  }
}
function montrerAide(vue) {
  const A = AIDE, T = A.T, b = T.bulle;
  const cle = (vue ? vue.cle : "") + "|" + (A.dernier ? A.dernier.cle : "");
  if (vue && A.vue?.cle === vue.cle && A.vue.element !== vue.element) T.cle = null;
  A.vue = vue;
  if (cle === T.cle) return;
  T.cle = cle; T.trace = "";
  b.replaceChildren();
  const tete = document.createElement("div"); tete.className = "visite-tete";
  const num = document.createElement("span"); num.className = "visite-num"; num.textContent = "Qu’est-ce que c’est ?";
  const cote = document.createElement("button"); cote.type = "button"; cote.className = "aide-cote"; cote.textContent = "⇄";
  cote.title = "Déplacer ce panneau"; cote.setAttribute("aria-label", cote.title);
  cote.addEventListener("click", () => b.classList.toggle("ailleurs"));
  const fermer = document.createElement("button"); fermer.type = "button"; fermer.className = "visite-passer"; fermer.textContent = "Fermer";
  fermer.addEventListener("click", fermerAide);
  tete.append(num, cote, fermer);
  const corps = document.createElement("div"); corps.setAttribute("aria-live", "polite");
  const h = document.createElement("h2"); h.className = "visite-titre"; h.textContent = vue ? vue.titre : "Montrez ce qui vous intrigue";
  const t = document.createElement("p"); t.className = "visite-texte";
  t.textContent = vue ? vue.texte : (TOUCH ? "Touchez une fois pour comprendre, une seconde fois pour agir."
    : "Survolez un élément : il s’encadre et s’explique. Cliquez pour agir, comme d’habitude. Échap pour fermer.");
  corps.append(h, t);
  b.append(tete, corps);
  const d = A.dernier;
  if (!d || !d.chapitre || (TOUCH && vue && d.cle !== vue.cle)) return;
  const sur = document.createElement("p"); sur.className = "visite-note"; sur.textContent = `À propos de : ${d.titre}`;
  const actions = document.createElement("div"); actions.className = "visite-actions";
  const bt = document.createElement("button"); bt.type = "button"; bt.textContent = "Voir dans la visite";
  bt.addEventListener("click", () => visiterDepuisAide(d.chapitre, d.c));
  const a = document.createElement("a"); a.href = "#methode"; a.textContent = "Méthode";
  actions.append(bt, a);
  b.append(sur, actions);
}
// Le chapitre qui parle de ce qu'on a cliqué ; sans candidat désigné, la visite commence par son choix.
function visiterDepuisAide(chapitre, c) {
  fermerAide();
  lancerVisite();
  if (c && choisirVisite(c) && chapitre > 1) etapeVisite(chapitre);
}

// ----- Ce qu'on pointe -----
const agir = () => TOUCH ? "Touchez encore" : "Cliquez";
const rectDe = e => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
const dans = (x, y, r, marge = 0) => x >= r.x - marge && x <= r.x + r.w + marge && y >= r.y - marge && y <= r.y + r.h + marge;
const vu = e => !!e && e.isConnected && getComputedStyle(e).visibility !== "hidden";
// Distance d'un point à un trait du graphique, en pixels de la fenêtre.
function distanceTrait(x, y, l) {
  const m = l.getScreenCTM(); if (!m) return Infinity;
  const p = n => new DOMPoint(+l.getAttribute("x" + n), +l.getAttribute("y" + n)).matrixTransform(m);
  const a = p(1), b = p(2), dx = b.x - a.x, dy = b.y - a.y, L = dx * dx + dy * dy;
  const u = L ? clamp(((x - a.x) * dx + (y - a.y) * dy) / L, 0, 1) : 0;
  return Math.hypot(x - a.x - u * dx, y - a.y - u * dy);
}
function reperer(x, y) {
  if (!AIDE) return null;
  const dessous = document.elementFromPoint(x, y);
  if (!dessous || dessous.closest(".visite-bulle")) return null;
  if (dessous.closest(".aide-btn")) return { cle: "aide", titre: "Cette aide", texte: "Un second clic sur ce bouton, ou Échap, la referme.", rects: () => [rectDe(dessous)] };
  const axe = dessous.closest(".axe-choix[data-axe]");
  if (axe) return aideAxeCarte(axe.dataset.axe);
  if (dessous.closest("#chart") && SCENE && !state.list) return reperer_carte(x, y);
  for (const [sel, titre, texte] of AIDE_INTERFACE) {
    const e = dessous.closest(sel); if (!e) continue;
    const lire = v => typeof v === "function" ? v(e) : v;
    const nom = lire(titre), t = lire(texte) || [e.textContent.trim(), e.title].filter(Boolean).join(". ");
    return { element: e, cle: sel + "|" + nom + "|" + t, titre: nom, texte: t, rects: () => e.isConnected ? [rectDe(e)] : [] };
  }
  return null;
}
function reperer_carte(x, y) {
  const S = SCENE, svg = $("chart");
  // La marque la plus proche du pointeur : proposition, étoile de candidat, pastille.
  let mieux = null;
  const essayer = (e, portee, fiche) => {
    if (!vu(e)) return;
    const r = rectDe(e.querySelector(".core, .ctr-etoile") || e), d = Math.hypot(x - r.x - r.w / 2, y - r.y - r.h / 2);
    if (d <= Math.max(portee, r.w / 2) && (!mieux || d < mieux.d)) mieux = { d, fiche };
  };
  for (const p of [...S.props, ...S.railProps]) essayer(p.g, 9, () => aideProposition(p));
  for (const C of S.centres) essayer(C.g, 16, () => aideCandidat(C));
  for (const st of [...S.stars, ...S.rails]) essayer(st.g, 12, () => aidePastille(st));
  if (mieux) return mieux.fiche();
  // Les noms, qui se cliquent comme leur marque.
  for (const C of S.centres) if (vu(C.pill) && dans(x, y, rectDe(C.pill))) return aideCandidat(C);
  for (const st of [...S.stars, ...S.rails]) {
    const tl = (st.g._lg || st.lg || st.g).querySelector("text");
    if (tl && vu(tl) && dans(x, y, rectDe(tl), 2)) return aidePastille(st);
  }
  for (const cote of ["x", "y"]) if (reperesAxe(cote).some(r => dans(x, y, r))) return aideAxeCarte(cote);
  if (dansGraphique("text.quad").some(t => dans(x, y, rectDe(t), 3))) return aideQuarts(x, y);
  for (const l of dansGraphique("line.star-anchor")) if (vu(l) && distanceTrait(x, y, l) < 5) return aideTrait(l, "Vraie place", "La pastille a été écartée pour rester lisible ; ce trait mène à sa vraie place.");
  for (const { el: l } of S.links) if (vu(l) && distanceTrait(x, y, l) < 5)
    return aideTrait(l, "Un trait vers le candidat", "Il relie une pastille à l’étoile de son candidat. Plus il est long, plus ce thème s’écarte de sa position d’ensemble.");
  for (const l of dansGraphique("line.plink")) if (vu(l) && distanceTrait(x, y, l) < 4)
    return aideTrait(l, "Un trait vers la pastille", "Il relie une proposition à la pastille de son thème. En tirets, il part d’une marge.");
  // Les zones d'une pastille, puis les marges, puis le fond.
  const zones = [...S.focusEls.values()].flatMap(g => [...g.children]).concat(Object.values(S.braceG || {}).flatMap(g => [...g.children]));
  const zone = zones.filter(z => dans(x, y, rectDe(z))).sort((a, b) => rectDe(a).w * rectDe(a).h - rectDe(b).w * rectDe(b).h)[0];
  if (zone) return { cle: "zones", titre: "Les cadres en pointillés", texte: DEFS.zones, chapitre: 2,
    rects: () => dansLeCadre(ensemble([...(zone.parentNode || svg).children].filter(vu), 2)) };
  for (const [axe, fond] of Object.entries(S.railBg || {})) if (vu(fond) && dans(x, y, rectDe(fond))) {
    const aide = S.railHelp[axe];
    return { cle: "marge" + axe, titre: aide ? aide.title : "Les marges", texte: DEFS.marges, chapitre: 1, rects: () => ensemble([fond], 2) };
  }
  if ([S.midX, S.midY].some(l => distanceTrait(x, y, l) < 6)) return aideQuarts(x, y);
  if (dans(x, y, rectDe(S.geomEls.plotBg))) return aideQuarts(x, y);
  return null;
}
function aideProposition(e) {
  const { q, s, onX } = e, seul = onX !== undefined;
  return { cle: "p" + q.p.id, titre: maskText(q.p.title), chapitre: 1, c: s.c,
    texte: `Un point, c’est une proposition : ici, de ${candName(s.c)} sur « ${themeName(s.t)} ». Sa place vient de ce qu’elle dit, lue sans le nom de son auteur ; sa taille dit son importance.`
      + (seul ? ` Elle ne touche qu’à « ${uiOf(onX ? state.x : state.y).title} » : elle est dans la marge.` : "")
      + ` ${agir()} pour lire la citation et la source.`,
    rects: () => autour(e.g, 30) };
}
function aideCandidat(C) {
  const c = C.ctr.c, x = C.ctr.x, y = C.ctr.y;
  const ou = [x != null && `« ${qual(state.x, x)} » (${uiOf(state.x).title})`, y != null && `« ${qual(state.y, y)} » (${uiOf(state.y).title})`].filter(Boolean).join(" et ");
  return { cle: "c" + c, titre: candName(c), chapitre: C.ctr.fragile ? 4 : 3, c,
    texte: `Une étoile à cinq branches : un candidat, tous thèmes réunis. Elle est placée ici : ${ou}. ${DEFS.proches} `
      + (C.ctr.fragile ? DEFS.fragile(C) : `${agir()} pour ouvrir sa fiche.`),
    rects: () => autour(C.g, 44) };
}
function aidePastille(st) {
  const s = st.s, R = railOf(s);
  return { cle: "s" + s.key, titre: `${candName(s.c)} · ${themeName(s.t)}`, chapitre: 2, c: s.c,
    texte: `Un candidat sur un seul thème, ici ${nbProps(s.n)}. ${DEFS.pastille}`
      + (R ? ` Ce thème ne touche qu’à « ${uiOf(R.k).title} » : la pastille est dans la marge.` : "")
      + (s.halo != null && !R ? " Le halo autour d’elle est d’autant plus grand que le thème compte." : "")
      + (s.n < 10 ? " Peu de propositions : sa place peut encore bouger." : ""),
    rects: () => autour(st.g, 36) };
}
function aideAxeCarte(cote) {
  const k = state[cote];
  return { cle: "axe" + cote + k, titre: DEFS.titreAxe(cote, k), chapitre: 1,
    texte: `${DEFS.question(k)} ${DEFS.sens(cote, k)} ${agir()} sur le titre de l’axe pour en choisir un autre.` + (revenusDeux() && AXES_REVENU.includes(k) ? " " + regleRevenu(k) : ""),
    rects: () => reperesAxe(cote) };
}
function aideQuarts(x, y) {
  const S = SCENE, f = rectDe(S.geomEls.plotBg);
  const mx = rectDe(S.midX).x, my = rectDe(S.midY).y, droite = x > mx ? 1 : 0, haut = y < my ? 1 : 0;
  const nom = `${uiOf(state.x).poles[droite]} · ${uiOf(state.y).poles[haut].toLowerCase()}`;
  return { cle: "q" + droite + haut, titre: nom, chapitre: 4, texte: `${DEFS.quarts} Celui-ci : « ${nom} ». ${DEFS.proches}`,
    rects: () => {
      const g = rectDe(S.geomEls.plotBg), cx = clamp(rectDe(S.midX).x, g.x, g.x + g.w), cy = clamp(rectDe(S.midY).y, g.y, g.y + g.h);
      return [{ x: droite ? cx : g.x, y: haut ? g.y : cy, w: droite ? g.x + g.w - cx : cx - g.x, h: haut ? cy - g.y : g.y + g.h - cy }];
    } };
}
function aideTrait(l, titre, texte) { return { cle: titre + l.getAttribute("x1") + l.getAttribute("y1"), titre, texte, chapitre: 3, rects: () => vu(l) ? ensemble([l], 5) : [] }; }

// Bouton « ? » (au-dessus du graphique et dans la liste), touche « ? » et Échap ; au clavier, l'élément atteint s'explique.
function boutonAide() {
  const b = document.createElement("button"); b.type = "button"; b.className = "aide-btn"; b.innerHTML = "?<span> Expliquer</span>";
  b.setAttribute("aria-label", "Qu’est-ce que c’est ?");
  b.title = "Expliquer ce qu’on pointe (touche ?)";
  b.addEventListener("click", basculerAide);
  return b;
}
function initAide() {
  document.querySelector("#listView .tabs").append(boutonAide());
  const aPointer = e => AIDE && !(e.target.closest && e.target.closest(".visite-bulle"));
  // Souris et stylet : l'explication suit le pointeur quand il se pose (pas à chaque élément traversé).
  document.addEventListener("pointermove", e => {
    if (!aPointer(e) || e.pointerType === "touch" || e.buttons) { if (AIDE) { clearTimeout(AIDE.attente); AIDE.attente = 0; } return; }
    AIDE.point = [e.clientX, e.clientY];
    clearTimeout(AIDE.attente);
    AIDE.attente = setTimeout(() => { if (!AIDE) return; AIDE.attente = 0; const v = reperer(...AIDE.point); if (v) montrerAide(v); }, 120);
  }, true);
  // Lu avant que la page n'agisse. Au doigt, le premier toucher d'un élément l'explique seulement ; une saisie ou un menu s'ouvrent tout de suite.
  document.addEventListener("click", e => {
    if (!e.isTrusted || !aPointer(e) || e.target.closest(".aide-btn")) return;
    const vue = reperer(e.clientX, e.clientY);
    if (!vue) return;
    clearTimeout(AIDE.attente); AIDE.attente = 0;
    if (LAST_TYPE === "touch") {
      const premier = AIDE.arme?.cle !== vue.cle || AIDE.arme?.element !== vue.element;
      AIDE.arme = premier ? vue : null;
      if (premier && !e.target.closest("select, input[type=search], input[type=text], textarea")) { e.preventDefault(); e.stopImmediatePropagation(); }
    }
    AIDE.dernier = vue;
    montrerAide(vue);
  }, true);
  document.addEventListener("focusin", e => {
    if (!aPointer(e) || LAST_TYPE !== "key" || !e.target.getBoundingClientRect) return;
    const r = e.target.getBoundingClientRect(), v = reperer(r.left + r.width / 2, r.top + r.height / 2);
    if (v) { AIDE.dernier = v; montrerAide(v); }
  });
  document.addEventListener("keydown", e => {
    const saisie = e.target.matches && e.target.matches("input, textarea, select");
    if (e.key === "?" && !saisie && !e.ctrlKey && !e.metaKey) { e.preventDefault(); basculerAide(); return; }
    if (AIDE && e.key === "Escape" && !document.querySelector("dialog[open], #axePop")) { e.preventDefault(); e.stopImmediatePropagation(); fermerAide(); }
  }, true);
  window.addEventListener("hashchange", fermerAide);
}
