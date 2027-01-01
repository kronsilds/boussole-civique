"use strict";
// ---------- Fiche détaillée ----------
const LABELS = {
  chiffre: "chiffrée", precis: "précise", orientation_generale: "orientation générale",
  decret_ou_arrete: "décret ou arrêté", loi_ordinaire: "loi ordinaire", loi_de_finances_ou_securite_sociale: "loi de finances ou de sécurité sociale",
  loi_organique: "loi organique", revision_constitutionnelle: "révision constitutionnelle", traite_europeen_ou_international: "traité européen ou international",
  non_identifiable: "non identifiable", immediat_moins_1_an: "moins d’un an", mandat_1_a_5_ans: "pendant le quinquennat",
  long_terme_plus_5_ans: "plus de cinq ans", non_precise: "non précisé",
};
const lab = v => v == null ? "—" : (LABELS[v] || String(v).replaceAll("_", " "));
const METH = { jev: "1re lecture", revision: "relu", relecture: "relu (ciblé)", corpus: "corpus", derive: "déduit", "questionnaire-q1": "", "questionnaire-q2": "" };
const FIN_LABELS = { non_finance: "non financé : rien n’est dit", evoque: "évoqué, sans mécanisme vérifiable", designe: "recette ou économie désignée" };
// q2 : la portée n'est posée que si la mesure a un public (ménages, entreprises, environnement) ; sinon elle reste vide.
const SANS_PUBLIC = "portée non évaluée";
// Repères calculés (export : p.tags, libellés historiques du pipeline, repérés ici par leur pictogramme). Affichés en mots
// factuels, sans pictogramme ni jugement : ils disent ce que demande la mesure, pas ce qu'elle vaut.
const SIG_LIBELLES = {
  "📢": ["orientation générale", "Le texte donne un objectif ou une intention, sans dire par quel moyen l’atteindre (loi, budget, organisme…)."],
  "🦄": ["Constitution ou accord international", "Pour aboutir, la mesure suppose de réviser la Constitution ou d’obtenir l’accord d’autres pays : un traité, une règle ou un budget de l’Union européenne, un accord international."],
  "💸": ["plus de 10 Md€ par an (estimation)", "Coût estimé à plus de 10 milliards d’euros par an. C’est un ordre de grandeur estimé par le modèle, pas un montant publié par le candidat."],
  "🎯": ["public très restreint", "La mesure ne concerne qu’un cas précis ou un très petit nombre de personnes."],
  "⚖️": ["question constitutionnelle", "La mesure pourrait être jugée contraire à la Constitution."],
  "🤝": ["soutenue au-delà de son camp", "Une proposition proche existe chez des candidats d’autres familles politiques."],
};
// « Public très restreint » (portée au plus bas) se dit par les publics, quand leurs tailles sont lues (v8) : une mention
// par public touché. Une lecture d'avant la v8 n'a que la portée, et garde la mention générale.
function publicsRestreints(p) {
  const d = p.d || {};
  return [d.tp === "petit_groupe" && "moins de 10 000 personnes", d.tr === "quelques_acteurs" && "une ou quelques organisations"].filter(Boolean);
}
const AIDE_RESTREINT = "Le public touché est dans la plus petite taille du questionnaire. C’est une estimation du modèle.";
// Précision « chiffrée » (p.prec) et financement (p.cat.financement, posé seulement pour une mesure qui coûte).
const CHIFFREE = ["chiffrée", "La mesure s’engage sur un chiffre : un montant, un nombre, un taux, un seuil, une durée ou une échéance."];
const FINANCEMENT = {
  non_finance: ["financement non précisé", "La mesure a un coût, et le texte ne dit pas comment la payer."],
  evoque: ["financement évoqué", "Le texte parle du financement sans mécanisme vérifiable (croissance attendue, lutte contre la fraude…)."],
  designe: ["financement désigné", "Le texte désigne une recette, une économie ou un redéploiement précis pour payer la mesure."],
};
// Lecture d'une proposition (export : p.lec ; lecteurs et arbitre les plus fréquents dans meta.lecture, notés 1 sur la ligne).
const LIT_LIBELLES = { sens: "le sens de la mesure (ce qui la place sur les axes)", revenus: "l’effet sur les revenus des ménages",
  revenus_coherence: "l’accord entre l’effet sur les ménages et le reste de la lecture", portee: "le public touché", degre: "l’ampleur du changement" };
// Questions du questionnaire q2 qui produisent chaque repère (pour dire si les modèles en ont débattu).
const SIG_QUESTIONS = { "📢": ["levier", "chiffree"], "🦄": ["instrument"], "💸": ["cout"], "🎯": ["portee"] };
const nomQuestion = k => { const Q = D.meta.questionnaire_q2, q = Q?.questions?.[k] || Q?.complements?.[k]; return LIT_LIBELLES[k] || (q ? `« ${q.libelle} »` : k); };
const enListe = xs => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} et ${xs[xs.length - 1]}`;
function lectureDe(p) {
  const l = p.lec || {}, L = D.meta.lecture || {};
  return { ...l, m: l.m === 1 ? L.m : l.m, arb: l.arb === 1 ? L.arb : l.arb };
}
// Un accord porte uniquement sur les réponses décisives comparées. Le complément sur la destination
// de l’argent a son propre arbitrage, distinct de la lecture principale.
function bilanLecture(l) {
  if (!l.m?.length) return ["inconnu", "Lecture non renseignée"];
  if (l.m.length === 1) return ["unique", "Un seul modèle"];
  if (l.arb || l.destination_arbitree) return ["arbitrage", "Désaccord arbitré"];
  if (l.lit?.length || l.axes_un_lecteur?.length || l.sig?.length) return ["divergence", "Lectures divergentes"];
  return ["accord", "Accord des modèles"];
}
function parasLecture(p) {
  const l = lectureDe(p), out = [];
  if (!l.m?.length) return ["Le détail de la lecture n’est pas disponible pour cette version."];
  const grille = l.methode?.startsWith("q3-") ? "Grille Q3. " : "";
  out.push(grille + "Lecture sans le nom du candidat par " + enListe(l.m) + ".");
  if (l.m.length > 1) {
    const litiges = Object.keys(l.arbitrages || {});
    const points = litiges.length ? litiges : l.lit || [];
    if (points.length) out.push("Désaccord sur " + enListe(points.map(nomQuestion)) + ".");
    if (l.arb) {
      out.push(l.vote
        ? `${l.arb} a relu la proposition. La réponse majoritaire est retenue lorsqu’elle existe.`
        : `${l.arb} a tranché les questions en litige sans connaître l’auteur de chaque lecture.`);
    } else if (!points.length && !l.axes_un_lecteur?.length && !l.sig?.length) {
      out.push("Les deux modèles s’accordent sur le sens, la portée et le degré de changement" + (sansRevenus() || revenusDeux() ? "." : " ainsi que sur l’effet sur les revenus."));
    }
    if (bilanLecture(l)[0] === "accord") out.push("Cet accord ne garantit pas que l’interprétation soit juste.");
    if (l.raison) out.push(`${l.vote ? "Note du troisième modèle" : "Motif de l’arbitrage"} « ${maskText(l.raison)} »`);
    if (revenusDeux() && AXES_REVENU.some(k => p.v?.[k] != null)) out.push("Les notes de revenu combinent les deux lectures initiales, sans arbitrage.");
    if (l.destination_arbitree != null) out.push("Destination de l’argent public " + (l.destination_arbitree
      ? "— un troisième modèle a départagé les deux lectures." : "— les deux modèles sont d’accord."));
    if (!l.vote) out.push("Le moyen d’action, le coût, le financement, le chiffrage et le texte juridique requis viennent du premier modèle.");
    for (const k of l.axes_un_lecteur || []) {
      const corrige = D.meta.formules_q2?.deux_lecteurs?.[k]?.some(q => l.corrections?.includes(q));
      out.push(`${uiOf(k).title} — un seul modèle a répondu. ${corrige ? "Une correction permet de calculer la position." : "L’axe reste sans note."}`);
    }
  }
  if (l.sig?.length) out.push(`À vérifier en priorité — ${enListe(l.sig.map(nomQuestion))}. ${l.vote
    ? "Les trois réponses divergent ou le troisième modèle a corrigé une réponse commune."
    : "L’arbitre hésite ou a choisi une autre réponse que les deux lecteurs."}`);
  if (l.corrections?.length) out.push("Réponses corrigées par une personne — " + enListe(l.corrections.map(nomQuestion)) + ".");
  out.push("Les positions sont calculées à partir des réponses. Le classement par sujet est indépendant de cette lecture.");
  return out;
}
function parasStatut(p) {
  const rel = p.badge === "non_relue" && lectureDe(p).rel || [], out = [];
  if (rel.includes("nouvelle_mesure")) out.push("Proposition arrivée avec une mise à jour récente du programme.");
  if (rel.includes("confiance_basse")) out.push("Au moins une réponse sur le sens de la mesure est peu sûre : le modèle s’est déclaré peu confiant (moins de 0,5 sur 1).");
  return out;
}
// Ce que les modèles ont fait de la ou des questions qui produisent une caractéristique.
function parasQuestion(p, qs) {
  const l = lectureDe(p), out = [];
  const debat = qs.filter(k => Object.hasOwn(l.arbitrages || {}, k) || (l.lit || []).includes(k)), douteux = qs.filter(k => (l.sig || []).includes(k));
  if (debat.length) out.push(`Les deux modèles ont répondu différemment à ${enListe(debat.map(nomQuestion))} ; ${l.arb ? (l.vote ? "la réponse retenue est celle d’au moins deux des trois modèles" : "un troisième a tranché") : "la réponse retenue est celle du premier"}.`);
  else if (l.m && l.m.length > 1 && qs.every(k => k === "portee" || k === "degre")) out.push("Les deux modèles ont donné la même réponse.");
  else if (l.m && l.m.length > 1 && l.arb && l.vote && !douteux.length) out.push("Réponse donnée par au moins deux des trois modèles qui ont lu la proposition.");
  else if (l.m && l.m.length > 1 && !douteux.length) out.push(`Question non arbitrée : la réponse retenue est celle du premier modèle (${l.m[0]}).`);
  if (douteux.length) out.push(l.vote ? `Pas de majorité entre les trois modèles sur ${enListe(douteux.map(nomQuestion))} (ou, pour les revenus, réponse commune des deux premiers corrigée par le troisième) : la question est signalée pour la relecture.`
    : `Point signalé pour la relecture : ${enListe(douteux.map(nomQuestion))}.`);
  const conf = { financement: p.conf.financement, cout: p.conf.cost_estimate, instrument: p.conf.legal_instrument }[qs[0]];
  if (conf != null) out.push(`Confiance déclarée : ${confWord(conf)}.`);
  return out;
}
// Statut de publication (export : p.badge). Ces mentions disent ce qui est enregistré, pas ce qui a eu lieu : une fiche peut avoir
// été relue sans que l'export le sache, et une fiche sans badge peut attendre une vérification (motifs sans badge dans la file).
// Il porte sur le résumé et les positions sur les axes, jamais sur le classement par sujet, fait à part.
const STATUTS = {
  non_relue: ["Analyse par IA", "Des modèles d’IA ont analysé cette proposition. Aucune validation humaine du résumé ni des positions n’est enregistrée pour cette version."],
  en_revision: ["En révision", "Cette fiche montre encore l’ancienne version de la proposition, jusqu’à ce qu’un relecteur valide la nouvelle."],
  non_reprise: ["Non reprise", "La dernière extraction n’a pas identifié cette proposition. Son statut reste à vérifier."],
};
const SANS_BADGE = ["Pas de relecture enregistrée", "Aucune validation humaine du résumé ni des positions n’est enregistrée pour cette version."];
// p.dv : le texte du résumé a été revu et validé par une personne, sans que ses positions l'aient été.
const resumeValide = date => ["Résumé validé, pas les positions", `Une personne a validé le texte du résumé le ${dateFr(date)}. Aucune validation humaine des positions n’est enregistrée pour cette version.`];
// lec.val : date de la décision « validation » prise sur la version du texte. Le tableau de bord la pose aussi pour dire seulement
// « mesure distincte », et une nouvelle lecture change les positions sans l'effacer : elle ne dit pas ce qui a été vérifié.
const validationEnregistree = (date, signale) => ["Validation humaine enregistrée", `Décision du ${dateFr(date)} sur cette version du texte. L’enregistrement ne dit pas ce qui a été vérifié (résumé, positions ou un seul point), ni si les positions ont changé depuis.${signale ? " Un point signalé après cette décision attend une vérification." : ""}`];
const COST_LABELS = { sans_impact_notable: "sans impact notable", cout_faible: "coût < 0,1 Md€/an", cout_modere: "coût 0,1–1 Md€/an",
  cout_important: "coût 1–10 Md€/an", cout_massif: "coût > 10 Md€/an", gain_faible: "gain < 0,1 Md€/an", gain_modere: "gain 0,1–1 Md€/an",
  gain_important: "gain 1–10 Md€/an", gain_massif: "gain > 10 Md€/an", indeterminable: "indéterminable" };
// Accès aux droits (compris dans Immigration) et effet sur les revenus (copie de Gain ou perte) ne sont plus listés à part.
const DIM_ROWS = ["eco", "soc", "ouverture", "sov", "ecolo", "inst", "inter", "defense", "rights_income", "revenu_position", "revenu_effet", "revenu_redistrib", "rupture", "feasibility"];
function axesAffiches() {
  if (forme() === "sujet") return [];
  return forme() === "rangees" || state.x === state.y ? [state.x] : [state.x, state.y];
}
const tousLesAxes = actifs => [...new Set([...actifs, ...DIM_ROWS])].filter(k => AXES[k] && !AXES[k].haloOnly);
// Fiche d'un thème : aucun axe en « Sujet ». Celle d'une proposition les garde tous, dans son repli « Autres axes ».
function axesFiche() {
  const actifs = axesAffiches();
  return actifs.length ? tousLesAxes(actifs) : [];
}
// Les curseurs des axes affichés viennent en tête de fiche ; les autres suivent, sous un libellé de groupe.
function autresAxes(box, autres) {
  if (!autres.childNodes.length) return;
  box.append(creer("h4", "fiche-groupe", "Autres axes"), autres);
}
// Axe sans note : par défaut seulement nommé, replié en bas de la fiche ; avec le réglage
// « Montrer les axes sans note », à sa place parmi les curseurs, piste hachurée et sans repère.
function sansNote(zone, k, vides, p) {
  if (state.axesVides) zone.append(sliderVide(k, p)); else vides.push(k);
}
function sliderVide(k, p) {
  const u = uiOf(k), wrap = creer("div", "slider sl-vide"), head = creer("div", "sl-head"), poles = creer("div", "sl-poles");
  const avant = p?.rev?.jev?.[k];
  head.append(creer("span", "", u.title), creer("span", "sl-meta", avant == null ? "" : `1re lecture : ${qual(k, avant)}`));
  head.firstChild.append("\u00a0: ", creer("b", "sl-val", "sans note"));
  poles.append(creer("span", "", u.poles[0] || ""), creer("span", "", u.poles[1] || ""));
  wrap.append(head, creer("div", "sl-track"), poles);
  wrap.setAttribute("role", "img");
  wrap.setAttribute("aria-label", `${u.title} : sans note, le texte ne s’applique pas à cet axe ou ne permet pas de trancher`);
  wrap.title = "Pas de note : ce n’est pas une position neutre.";
  return wrap;
}
// Règle pour des professionnels que la grille laisse hors de l'axe économie (`he`, q3_intermediaire_2027.py) : le dire, sans inventer de note.
const HORS_ECO = "Économie : cette règle touche des professionnels, mais elle n’a pas de note sur cet axe : les modèles n’y ont vu ni impôt, ni prix, ni aide, ni droit du travail, ni règle de marché. C’est une limite connue, expliquée dans la page Méthode.";
function axesSansNote(box, axes, p) {
  if (p?.he && AXES.eco) box.append(creer("p", "muted", HORS_ECO));
  if (!axes.length) return;
  const noms = axes.map(k => {
    const nom = uiOf(k).title, avant = p?.rev?.jev?.[k];
    return avant == null ? nom : `${nom} (1re lecture : ${qual(k, avant)})`;
  });
  const d = replie("axes-sans-note", axes.length === 1 ? "Un axe sans note" : `${axes.length} axes sans note`,
    creer("p", "", noms.join(" · ")));
  d.classList.add("axes-vides");
  const note = creer("p", "muted", "Une note absente n’est pas une position neutre : le texte ne s’applique pas à l’axe ou ne permet pas de trancher. ");
  const montrer = creer("button", "linkbtn", "Les montrer à leur place");
  montrer.type = "button";
  montrer.title = "Réglage gardé dans l’adresse de la vue (Réglages › Dans les fiches)";
  montrer.addEventListener("click", () => { state.axesVides = true; $("axesVides").checked = true; render(); });
  if (revenusDeux() && axes.some(k => AXES_REVENU.includes(k))) note.append("Pour les revenus, un accord suffisant entre les deux lectures est nécessaire. ");
  note.append(montrer);
  d.append(note);
  box.append(d);
}
const GUIDE_OUVERT = new Set();  // rubriques du guide dépliées par le lecteur
// Guide fermé par le lecteur : retenu dans ce navigateur (commodité seulement ; sans stockage, il reste ouvert).
let GUIDE_FERME = false;
try { GUIDE_FERME = localStorage.getItem("constellation-guide-ferme") === "1"; } catch {}
function guideFerme(v) {
  GUIDE_FERME = v;
  try { if (v) localStorage.setItem("constellation-guide-ferme", "1"); else localStorage.removeItem("constellation-guide-ferme"); } catch {}
}
// « Comment lire la carte » (accueil) : vue d'ensemble, guide affiché (rouvert s'il était fermé) et mis en vue.
function ouvrirGuide() {
  guideFerme(false);
  porteDepart(); render();
  requestAnimationFrame(() => $("detail").scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "nearest" }));
}
let DETAIL_CLE;
function renderDetail(stars = LAST_STARS, vueRedessinee = false) {
  const box = $("detail"), corps = $("detailCorps"), hors = $("unrated");
  const avant = DETAIL_CLE, position = corps.scrollTop, focus = garderFocus();
  // La pastille d’origine sert uniquement à l’animation, jamais au partage de la comparaison.
  const source = state.selected?.star && !state.selected.prop && themeRangees() ? state.selected.star : null;
  if (source) { RANG_SOURCE = source.split("|")[0]; state.selected = { theme: themeRangees() }; state.zoom = null; }
  renderDetailCorps(stars);
  // L’en-tête et le corps sont frères. On réutilise le même conteneur pour garder
  // la lecture en place lors d’un tri, d’un dépliage ou d’un changement de taille.
  corps.replaceChildren(...[...box.childNodes].filter(n => n !== box.head), hors);
  box.append(corps);
  if (UNE_COLONNE.matches && box.head?.querySelector(".backchart")) {
    const barre = creer("div", "fiche-retour");
    barre.append(box.head.querySelector(".backchart"));
    const fermer = box.head.querySelector(".fiche-fermer");
    if (fermer) barre.append(fermer);
    box.prepend(barre);
  }
  syncTiroir();
  corps.scrollTop = avant === DETAIL_CLE ? position : 0;
  if (avant !== undefined && avant !== DETAIL_CLE && state.selected) entree(corps);
  if (focus) { box.setAttribute("aria-live", "off"); focus(avant === DETAIL_CLE); }  // on y est : ne pas relire toute la fiche
  margeSelection(); suivreSelection(vueRedessinee, source);
  A_AMENER ||= avant !== undefined && avant !== DETAIL_CLE;
  if (!vueRedessinee) { rendreFocus(); suivreOuverte(); }  // sinon render() les appelle, une fois la vue dessinée
}
// Marge ouverte d'elle-même : thème ouvert rangé dans une marge, ou proposition affichée dans la fiche et rangée dans une
// marge. La marge se referme quand plus rien ne la retient.
function margeSelection() {
  const S = SCENE; if (!S || state.list || !S.railBg || forme() !== "carte") return;
  const pid = state.selected && state.selected.prop;
  const rp = pid ? S.railProps.find(e => e.g._pid === pid) : null;
  const theme = S.zoomStar && railOf(S.zoomStar);
  const force = theme ? (theme.onX ? "x" : "y") : rp ? (rp.onX ? "x" : "y") : null;
  const avant = S.railForce;
  S.railForce = force;
  if (force) openRail(force);
  else if (avant && S.railOpen === avant) openRail(null);
  pingSelection();
}
// Toute sélection est signalée un instant sur le graphique par l'anneau du survol : la proposition affichée (dans le
// graphique ou une marge ; son étoile si le thème n'est pas ouvert), l'étoile du thème, ou l'étoile du candidat.
// Une seule fois par sélection (un nouveau rendu ne la refait pas clignoter) ; pas pendant la visite, qui a son anneau.
let PING_CLE = null, PING_T = 0, PING_FIN = 0, PING_SIGNAL = null;
function pingSelection() {
  const sel = state.selected;
  const cle = !SCENE || state.list || !sel || VISITE ? null : sel.prop ? "p:" + sel.prop : sel.star ? "s:" + sel.star : sel.cand ? "c:" + sel.cand : null;
  if (cle !== PING_CLE) {
    clearTimeout(PING_T);
    // Fermer le signal précédent même lors de deux clics rapprochés.
    for (const g of $("chart").querySelectorAll(".flash")) signalerMarque(g, false);
    PING_CLE = null; PING_SIGNAL = null;
  }
  if (!cle) return;
  if (PING_CLE === cle) {  // graphique redessiné pendant le signal (tiroir ouvert, largeur changée) : on le remet sur la nouvelle scène
    if (PING_SIGNAL && performance.now() < PING_FIN) requestAnimationFrame(() => { if (PING_CLE === cle && performance.now() < PING_FIN) PING_SIGNAL(true); });
    return;
  }
  PING_CLE = cle;
  const signaler = PING_SIGNAL = on => sel.cand ? pingCentre(sel.cand, on) : flashProp(sel.prop || null, on, sel.star);
  PING_FIN = performance.now() + 2400;
  // une image plus tard : l'ouverture depuis une liste de la fiche (goToProp) efface d'abord la mise en avant du survol
  requestAnimationFrame(() => {
    if (PING_SIGNAL !== signaler || !SCENE || state.list) return;
    signaler(true);
    PING_T = setTimeout(() => { if (SCENE && !state.list) signaler(false); }, 2400);
  });
}
function pingCentre(c, on) {
  const C = SCENE && SCENE.centres.find(x => x.ctr.c === c); if (!C) return;
  C.g.classList.toggle("flash", on);
  if (on && !C.g.querySelector(".flash-ring")) C.g.insertBefore(el("circle", { r: 20, class: "flash-ring" }), C.g.firstChild);
}
// Deux colonnes : la colonne de droite (fiche, guide) n'est là que si elle a quelque chose à montrer.
function syncTiroir() {
  const ferme = $("detail").classList.contains("guide-ferme") && !UNE_COLONNE.matches;
  $("app").classList.toggle("tiroir-ferme", ferme);
}
function renderDetailCorps(stars = LAST_STARS) {
  planUrl();  // la fiche ouverte fait partie de l'adresse de la vue
  const box = $("detail"); box.replaceChildren(); box.classList.remove("guide", "guide-ferme", "a-cand"); box.style.removeProperty("--cand");
  box.head = null;  // en-tête de la fiche précédente (nom du candidat…) : ne pas le reprendre dans le guide
  const sel = state.selected?.theme && !state.selected.prop ? null : state.selected;
  box.setAttribute("aria-live", sel ? "polite" : "off");  // le guide ne se relit pas à chaque rendu
  const cle = JSON.stringify(sel ? { c: sel.cand, p: sel.prop, s: sel.star } : [forme(), state.list, state.sujets, themeCommun()]);
  if (cle !== DETAIL_CLE) {
    state.listAxis = null;
    DETAIL_CLE = cle;
  }
  if (sel) {
    box.head = document.createElement("div"); box.head.className = "detail-head"; box.append(box.head);
    // visible seulement en une colonne (tablette en portrait, téléphone) : la fiche est alors sous le graphique
    const retour = state.list ? "la liste" : { rangees: "la rangée", sujet: "la réponse", carte: "la carte" }[forme()];
    const up = bouton("↑ Revenir à " + retour, () => retourVue(), "linkbtn backchart");
    box.head.append(up);
  }
  const prop = sel && sel.prop && D.proposals.find(q => q.id === sel.prop), etoile = sel && sel.star && stars && stars.find(q => q.key === sel.star);
  const fiche = sel && sel.cand && CANDS.has(sel.cand) ? () => candDetail(box, sel.cand, stars || [])
    : prop ? () => propDetail(box, prop) : etoile ? () => starDetail(box, etoile) : null;
  if (fiche) return fiche();
  if (state.sujets.length) return panneauSujet(box);  // rien d'ouvert : les sujets choisis
  if (themeCommun() && sujets().size) return panneauTheme(box, themeCommun());  // un thème ouvert : ses sujets
  // « Sujet » sans sujet : la vue a tout dit, la colonne se referme
  if (state.affichage === "sujet") { box.classList.add("guide", "guide-ferme"); box.replaceChildren(); return; }
  // Rien d'ouvert : le guide de lecture, en haut de la colonne, à côté du graphique (refermable ; « Comment lire la carte » le rouvre).
  box.classList.add("guide");
  if (GUIDE_FERME && !VISITE) { box.classList.add("guide-ferme"); return; }
  box.append($("guideTpl").content.cloneNode(true));
  const fermer = document.createElement("button");
  fermer.type = "button"; fermer.className = "guide-fermer"; fermer.textContent = "×";
  fermer.setAttribute("aria-label", "Fermer le guide"); fermer.title = "Fermer le guide (« Aide », puis « Comment lire la carte », le rouvre)";
  fermer.addEventListener("click", () => { guideFerme(true); renderDetail(); $("guideBtn").focus(); });
  box.prepend(fermer);
  if (box.head) box.prepend(box.head);  // sélection disparue : l'en-tête reste en tête
  const ux = uiOf(state.x), uy = uiOf(state.y);
  if (state.list) {
    box.querySelector(".guide-titre").textContent = "Lire la liste";
    box.querySelector(".guide-pas").replaceChildren(...[
      "Sélectionnez un titre de colonne pour trier. Une deuxième fois inverse l’ordre.",
      "Ouvrez une ligne pour lire la fiche. Un tiret indique une note absente, pas une valeur nulle.",
    ].map(txt => creer("li", "", txt)));
    box.querySelector("details.guide-plus").remove();
  } else if (forme() === "rangees") guideRangees(box);
  else box.classList.add("guide-carte");
  const axes = box.querySelector('[data-guide="axes"]');
  if (axes) axes.textContent = `↔ ${ux.title} · ↕ ${uy.title}`;
  if (!VISITE) box.querySelector(".guide-pied").before(bouton("Visite guidée · 1 min", lancerVisite, "sj-btn visite-lien"));
  for (const d of box.querySelectorAll("details")) {  // garder ouvert ce que le lecteur a déplié
    const cle = d.querySelector("summary").textContent;
    d.open = GUIDE_OUVERT.has(cle);
    d.addEventListener("toggle", () => { if (d.open) GUIDE_OUVERT.add(cle); else GUIDE_OUVERT.delete(cle); });
  }
}
// Glisser-déposer d'un curseur de la fiche sur le graphique : deux zones de dépôt apparaissent, en bas (axe horizontal)
// et à gauche (axe vertical). L'axe déjà de l'autre côté est échangé. La fiche ouverte reste ouverte.
let GLISSE = null;
function zonesDepot() {
  let zx = $("depotX");
  if (zx) return [zx, $("depotY")];
  const mk = (id, cote) => {
    const d = document.createElement("div"); d.id = id; d.className = "depot depot-" + cote;
    d.addEventListener("dragover", e => { if (!GLISSE) return; e.preventDefault(); e.dataTransfer.dropEffect = "copy"; d.classList.add("survol"); });
    d.addEventListener("dragleave", () => d.classList.remove("survol"));
    d.addEventListener("drop", e => { e.preventDefault(); const k = GLISSE; finGlisse(); if (k) choisirAxe(cote, k); });
    $("chartView").append(d); return d;
  };
  return [mk("depotX", "x"), mk("depotY", "y")];
}
function debutGlisse(k) {
  GLISSE = k;
  const [zx, zy] = zonesDepot(), t = uiOf(k).title;
  zx.textContent = state.x === k ? `Déjà l’axe horizontal` : `Axe horizontal : « ${t} »${state.y === k ? " (échangé avec le vertical)" : ""}`;
  zy.textContent = state.y === k ? `Déjà l’axe vertical` : `Axe vertical : « ${t} »${state.x === k ? " (échangé avec l’horizontal)" : ""}`;
  if (state.list) return;  // vue en liste : pas de graphique où déposer
  $("chartView").classList.add("glisse");
}
function finGlisse() {
  GLISSE = null; $("chartView").classList.remove("glisse");
  for (const d of document.querySelectorAll(".depot")) d.classList.remove("survol");
}
// La même chose sans glisser, donc au clavier et au doigt : le nom de l'axe, dans la jauge, déplie les places possibles. Les
// « Rangées » n'ont qu'un axe, « Sujet » et la liste n'en montrent pas.
function axeDepuisFiche(k) {
  const cotes = state.list || VISITE ? [] : forme() === "carte" ? ["x", "y"] : forme() === "rangees" && AXES_RANGEES.includes(k) ? ["x"] : [];
  if (!cotes.length || ![...$("axisX").options].some(o => o.value === k)) return null;
  const nom = bouton(uiOf(k).title, () => { deplier(choix.hidden); if (!choix.hidden) choix.scrollIntoView({ block: "nearest" }); }, "sl-axe");
  const choix = creer("div", "sl-choix seg");
  const deplier = ouvert => { choix.hidden = !ouvert; nom.setAttribute("aria-expanded", String(ouvert)); };
  nom.dataset.signe = k;  // la jauge change de place en devenant un axe affiché : le focus la suit (signeDe)
  deplier(false);
  choix.setAttribute("role", "group"); choix.setAttribute("aria-label", `Montrer « ${uiOf(k).title} »`);
  for (const cote of cotes) {
    const ici = state[cote] === k, autre = cotes.length > 1 && state[cote === "x" ? "y" : "x"] === k;
    const b = bouton(cotes.length < 2 ? "Axe des rangées" : cote === "x" ? "Axe horizontal" : "Axe vertical", () => {
      if (choix.contains(document.activeElement)) nom.focus({ preventScroll: true });
      deplier(false); choisirAxe(cote, k);
    }, "");
    b.setAttribute("aria-pressed", String(ici));
    if (autre) b.title = "Les deux axes s’échangent";
    choix.append(b);
  }
  for (const e of [nom, choix]) e.addEventListener("keydown", ev => {
    if (ev.key !== "Escape" || choix.hidden) return;
    ev.preventDefault(); ev.stopPropagation(); deplier(false); nom.focus({ preventScroll: true });  // la fiche reste ouverte
  });
  return { nom, choix };
}
function choisirAxe(cote, k) {
  if (state[cote] === k) return;
  const sel = $(cote === "x" ? "axisX" : "axisY");
  sel.value = k;
  sel.dispatchEvent(new Event("change"));
}
// Curseur : piste colorée du pôle bas au pôle haut ; rond = valeur, dite en mots à côté du nom de l'axe ; zone claire = écart
// (moitié centrale) ; anneau = 1re lecture ; traits = bornes des bandes, celles des « Rangées ».
// Dans la fiche d'une proposition (`p`), la grammaire de la carte : le rond est la proposition, de la couleur du candidat, et
// son étoile est la position de tout son programme (`programme`, voir programmeDe) sur cet axe d'orientation. Tous deux restent sur
// la piste, même au même endroit : l'étoile, plus grande et dessous, dépasse autour du rond. Un axe à paliers
// montre ses crans ; pas pour un candidat ni un thème, dont la moyenne peut tomber entre deux.
function slider(k, { value, range, jev, meta, tip, p, programme }) {
  const ax = AXES[k], u = uiOf(k), [lo, hi] = ax.range, pct = v => clamp((v - lo) / (hi - lo) * 100, 0, 100);
  const wrap = document.createElement("div"); wrap.className = "slider";
  const head = document.createElement("div"); head.className = "sl-head";
  const name = document.createElement("span"), v = creer("b", "sl-val", motAxe(k, value)), axe = axeDepuisFiche(k);
  name.append(axe ? axe.nom : u.title, "\u00a0: ", v);
  v.title = `Note ${fmtAxis(k, value)}, sur une échelle de ${fmtAxis(k, lo)} à ${fmtAxis(k, hi)}`;
  if (u.exp) { const x = document.createElement("span"); x.className = "badge exp"; x.textContent = "expérimental"; x.title = expAxe(u); name.append(x); }
  const m = document.createElement("span"); m.className = "sl-meta"; for (const x of meta || []) if (x) m.append(x);
  head.append(name, m);
  const track = document.createElement("div"); track.className = "sl-track"; track.style.background = gradientCss(k);
  const crans = p && u.crans;
  for (const x of crans || bandMarks(k).bounds) { const t = creer("span", crans ? "sl-cran" : "sl-borne"); t.style.left = pct(x) + "%"; track.append(t); }
  if (range) { const r = document.createElement("span"); r.className = "sl-range"; r.style.left = pct(range[0]) + "%"; r.style.width = Math.max(pct(range[1]) - pct(range[0]), 1.5) + "%"; track.append(r); }
  if (jev != null) { const j = document.createElement("span"); j.className = "sl-jev"; j.style.left = pct(jev) + "%"; j.title = "1re lecture : " + qual(k, jev) + " (" + fmtAxis(k, jev) + ")"; track.append(j); }
  const ensemble = programme && AXES_RANGEES.includes(k) ? centreOf(programme, k) : null;
  if (ensemble != null) {
    const e = etoileEl(p.c); e.setAttribute("class", "sl-etoile"); e.style.left = pct(ensemble) + "%";
    e.classList.toggle("fragile", fiabilite(programme, k) < SEUIL_FRAGILE);
    track.append(e);
  }
  const mk = creer("span", "sl-mark" + (p ? " sl-prop" : "")); mk.style.left = pct(value) + "%"; track.append(mk);
  const poles = document.createElement("div"); poles.className = "sl-poles";
  const a = document.createElement("span"); a.textContent = u.poles[0] || "";
  const b = document.createElement("span"); b.textContent = u.poles[1] || "";
  poles.append(a, b);
  // Sur écran tactile, le détail reste dans le flux pour ne pas recouvrir les autres positions.
  const explication = tip && TOUCH ? creer("p", "muted sl-explication") : null;
  if (explication) {
    const ouvrir = m.querySelector(".sl-conf") || creer("button", "sl-info", "?");
    ouvrir.type = "button";
    if (!ouvrir.parentNode) {
      ouvrir.setAttribute("aria-label", "Détail de la position sur l’axe " + u.title);
      m.append(ouvrir);
    }
    const note = tip.rows?.[0]?.note;
    explication.textContent = [v.title + ".", note, tip.foot].filter(Boolean).join(" ");
    explication.hidden = true;
    ouvrir.setAttribute("aria-expanded", "false");
    ouvrir.addEventListener("click", () => {
      explication.hidden = !explication.hidden;
      ouvrir.setAttribute("aria-expanded", String(!explication.hidden));
    });
  }
  const interactif = axe || explication || (meta || []).some(x => x && x.tagName === "BUTTON");  // un bouton dans un role="img" serait inaccessible
  const desc = `${u.title} : ${v.textContent}, sur une échelle de « ${u.poles[0]} » à « ${u.poles[1]} »`
    + (ensemble == null ? "" : `. ${candName(p.c)}, tous thèmes réunis : ${motAxe(k, ensemble)}`);
  const dits = (meta || []).map(x => x?.getAttribute?.("aria-label") || (x?.textContent ?? x)).filter(Boolean).map(t => ". " + t[0].toUpperCase() + t.slice(1)).join("");  // un role="img" cache ce qu'il contient
  if (interactif) { track.setAttribute("role", "img"); track.setAttribute("aria-label", desc); } else { wrap.setAttribute("role", "img"); wrap.setAttribute("aria-label", desc + dits); }
  wrap.append(head, ...(axe ? [axe.choix] : []), track, poles);
  if (explication) wrap.append(explication);
  const glissable = !TOUCH && !state.list && forme() === "carte" && [...$("axisX").options].some(o => o.value === k);
  if (glissable) {
    wrap.draggable = true; wrap.classList.add("sl-drag");
    if (tip) tip = { ...tip, foot: (tip.foot ? tip.foot + " " : "") + "Pour en faire un axe de la carte : cliquer son nom, ou glisser ce curseur vers le bas du graphique ou son bord gauche." };
    wrap.addEventListener("dragstart", e => { e.dataTransfer.setData("text/plain", k); e.dataTransfer.effectAllowed = "copy"; hideTip(); debutGlisse(k); });
    wrap.addEventListener("dragend", finGlisse);
  }
  if (tip) {
    wrap.addEventListener("pointermove", e => { if (e.pointerType === "mouse") showTip(e.clientX, e.clientY, { ...tip, gauche: true }); });
    wrap.addEventListener("pointerleave", leaveTip);
  }
  return wrap;
}
// Confiance déclarée par le modèle : « confiance » et quatre barres, une par niveau de confWord. Le niveau en mots et la valeur sont
// dans l'infobulle et pour les lecteurs d'écran : écrit seul à côté d'une position (« protection renforcée … faible »), il s'y mêle.
const NIVEAUX_CONFIANCE = ["faible", "moyenne", "élevée", "très élevée"];
function barresConfiance(n) {
  const s = el("svg", { viewBox: "0 0 17 10", class: "conf-barres", "aria-hidden": "true" });
  NIVEAUX_CONFIANCE.forEach((_, i) => el("rect", { x: i * 4.6, y: 6 - 2 * i, width: 3.2, height: 4 + 2 * i, ...(i < n ? {} : { class: "vide" }) }, s));
  return s;
}
function confianceEl(v) {
  const e = creer(TOUCH ? "button" : "span", "sl-conf"), mot = confWord(v);
  e.append("confiance", barresConfiance(NIVEAUX_CONFIANCE.indexOf(mot) + 1));
  if (!TOUCH) e.setAttribute("role", "img");
  e.setAttribute("aria-label", `confiance du modèle : ${mot}`);
  e.title = `Confiance déclarée par le modèle : ${mot} (${v.toFixed(2).replace(".", ",")} sur 1). Ce n’est pas une probabilité mesurée.`;
  return e;
}
// Fiche d'un candidat : son centre sur les deux axes réglés, puis chaque thème avec son curseur sur ces axes.
// Le graphique suit : un thème ouvert se referme et la constellation se cadre sur le candidat.
function selectCand(id) {
  const quitterTheme = SCENE && themeCommun();
  state.selected = { cand: id }; state.listAxis = null;
  if (quitterTheme || SCENE?.compact) { USER_CAM = false; render(); revealDetail(); return; }
  if (!SCENE || state.list) state.zoom = null;
  renderDetail(); markSelectedCand(); revealDetail();
  if (state.list || !SCENE) return;
  USER_CAM = false;
  if (state.zoom) animate(CAM, candCam(id), 1, 0, () => { state.zoom = null; render(); }, 560);
  else animate(CAM, candCam(id), 1, 1, null, 450);
}
function markSelectedCand() {
  if (!SCENE) return;
  ecrireReplis();
  const id = state.selected && state.selected.cand;
  for (const { g, lg, ctr } of SCENE.centres) { g.classList.toggle("sel", ctr.c === id); lg.classList.toggle("sel", ctr.c === id); }
  for (const { g, s } of [...SCENE.stars, ...SCENE.rails]) g.classList.toggle("sel-c", s.c === id);  // départ simple : ses thèmes restent dépliés
  for (const L of SCENE.links) L.el.classList.toggle("sel-c", L.s.c === id);
  placerEtiquettes();
}
// En-tête de toutes les fiches, dans l'ordre du fil d'Ariane : où (thème › sujet), qui (candidat), quoi (proposition). Un même
// nom mène au même endroit partout : un thème, chez tous les candidats ; un sujet, sa comparaison ; un candidat, sa fiche.
// Au survol, chaque niveau se montre dans la vue (survol.js) ; s'il est sorti de la carte, la caméra va le chercher.
// × : fermer la fiche (vue d'ensemble).
function enteteFiche(box, { c, t, st, titre }) {
  const niveau = (contenu, item, aller, tt) => {
    const e = creer(aller ? "button" : "span", "fil-niveau" + (aller ? " fil-lien" : ""));
    if (aller) { e.type = "button"; e.title = tt; e.addEventListener("click", aller); }
    e.append(...contenu);
    return designe(e, item);
  };
  const sep = () => { const s = creer("span", "sep", "›"); s.setAttribute("aria-hidden", "true"); return s; };
  const qui = () => niveau([etoileEl(c), candName(c)], "c:" + c, t || titre ? () => selectCand(c) : null, "Fiche du candidat, tous thèmes réunis");
  const theme = () => niveau([titre && motNiveau("Thème"), themeEl(t, candColor(c)), themeName(t)].filter(Boolean), "t:" + t, () => allerTheme(t), "Ce thème chez tous les candidats");
  if (!titre) {
    const fil = creer("h3", "fil-titre");
    if (t) fil.append(theme(), sep());
    fil.append(qui()); box.head.append(fil);
  } else {
    // Proposition : son titre est le seul titre de la fiche. Au-dessus, en retrait, où elle est rangée, puis qui la porte.
    const ou = creer("nav", "fil-titre fil-haut"), auteur = creer("p", "fil-titre fil-haut fil-qui");
    ou.setAttribute("aria-label", "Thème et sujet de la proposition");
    ou.append(theme());
    if (st) ou.append(sep(), niveau([motNiveau("Sujet"), sujetEl(st), nomSujet(st)], "s:" + st, () => ouvrirSujet(st, c), "Comparer tous les candidats sur ce sujet"));
    auteur.append(qui());
    box.head.append(ou, auteur, creer("h3", "fiche-titre", titre));
  }
  const x = document.createElement("button"); x.type = "button"; x.className = "guide-fermer fiche-fermer"; x.textContent = "×";
  x.setAttribute("aria-label", "Fermer la fiche"); x.title = "Fermer la fiche (Échap)";
  x.addEventListener("click", () => fermerFiche(() => { if (UNE_COLONNE.matches && LAST_TYPE !== "key") retourVue(); if (themeCommun()) remonter(); else versEnsemble(); }));
  box.head.append(x);
}
// La carte et la fiche partagent la même temporisation. Un passage rapide ne déplace rien.
let VOIR_T = 0, CIBLE_VUE = null;
function voirDansLaVue(cible) {
  const S = SCENE;
  if (cible && ENSEMBLE) return;  // vue d'ensemble : tout est déjà à l'écran
  if (cible && CIBLE_VUE?.scene === S && CIBLE_VUE.g === cible.g && CIBLE_VUE.star === cible.star
      && CIBLE_VUE.prop === cible.prop && CIBLE_VUE.cand === cible.cand) return;
  clearTimeout(VOIR_T);
  CIBLE_VUE = null;
  if (S) S.ancreSurvol = null;
  if (!cible || !S || !CAM || state.list || VISITE || LAST_TYPE === "touch") return;
  CIBLE_VUE = { ...cible, scene: S };
  // Mémoriser la place dessinée avant même que la marge commence à s’ouvrir.
  if (cible.g) {
    const g = cible.g, rond = g.lastElementChild;
    const [x, y] = lireTranslate(g) || [+rond.getAttribute("cx"), +rond.getAttribute("cy")];
    S.ancreSurvol = { g, x, y };
  }
  const cadrer = () => {
    if (SCENE !== S || state.list || VISITE || PTS.size || WZ) return;
    if (ANIM) { VOIR_T = setTimeout(cadrer, 80); return; }
    const c = cible.cand || cible.star.split("|")[0];
    const centre = S.centres.find(k => k.ctr.c === c)?.ctr;
    const theme = cible.star && (S.stars.find(k => k.s.key === cible.star) || S.rails.find(k => k.s.key === cible.star))?.s;
    const point = cible.prop && (S.props.find(k => k.g._pid === cible.prop) || S.railProps.find(k => k.g._pid === cible.prop));
    const p = point?.q.p || (cible.prop && $("chart").querySelector('.sj-point[data-id="' + CSS.escape(cible.prop) + '"]')
      && D.proposals.find(q => q.id === cible.prop));
    const x = p ? AXES[state.x].get(p) : theme?.sx?.c;
    const y = p ? AXES[state.y].get(p) : theme?.sy?.c;
    const xs = [x, theme?.sx?.c, centre?.x].filter(Number.isFinite);
    const ys = [y, theme?.sy?.c, centre?.y].filter(Number.isFinite);
    cadrerLien(xs, ys, S.ancreSurvol && { x, y });
  };
  VOIR_T = setTimeout(cadrer, 250);
}
let CHIFFRES_OUVERT = false;  // fiche d'un candidat : « Détails chiffrés » replié tant que le lecteur ne l'ouvre pas
function lienProgramme(c, t) {
  if (state.masked) return null;
  const a = creer("a", "", t ? "Toutes ses citations sur ce thème →" : "Programme et sources →");
  a.href = `/candidats/${c}` + (t ? `/${t}` : "");
  return a;
}
// Sous l'en-tête des fiches candidat et pastille : une seule ligne d'indications (identité, décompte, lien vers les pages),
// du même style que la source sous la citation d'une proposition.
function ligneFiche(box, parts, lien) {
  const d = creer("div", "fiche-source fiche-ligne"), texte = parts.filter(Boolean).join(" · ");
  d.append(texte);
  if (lien) d.append(texte ? " · " : "", lien);
  box.append(d);
}
// Une proposition dans une liste de fiche : son titre, et à côté (ou dessous) ce qui la situe. Survol : repérée sur la vue.
function ligneFicheProp(p, s, meta, dessous) {
  const li = creer("li"), b = creer("button", "fiche-prop" + (dessous ? " dessous" : ""));
  b.type = "button"; b.title = "Lire la citation et la source";
  const m = creer("span", "fp-meta"); m.append(...meta);
  b.append(creer("span", "fp-titre", maskText(p.title) || p.id), m);
  b.addEventListener("click", () => goToProp(s, p));
  designe(b, "p:" + p.id, p.st && "s:" + p.st, dessous && "t:" + p.t, dessous && `e:${p.c}|${p.t}`);  // dessous : fiche du candidat, tous thèmes mêlés
  li.append(b);
  return li;
}
// Piste réduite (tableau des thèmes d'un candidat) : le dégradé de l'axe, la plage centrale et le repère, sans libellés.
function pisteMini(k, value, range) {
  const [lo, hi] = AXES[k].range, pct = v => clamp((v - lo) / (hi - lo) * 100, 0, 100);
  const track = creer("span", "sl-track sl-mini");
  if (value == null) { track.classList.add("vide"); return track; }
  track.style.background = gradientCss(k);
  if (range) { const r = creer("span", "sl-range"); r.style.left = pct(range[0]) + "%"; r.style.width = Math.max(pct(range[1]) - pct(range[0]), 2) + "%"; track.append(r); }
  const mk = creer("span", "sl-mark"); mk.style.left = pct(value) + "%"; track.append(mk);
  return track;
}
// Fiche d'un candidat, dans l'ordre de lecture : qui il est (une ligne) ; sa position sur les axes affichés ; ses propositions
// les plus importantes ; ses thèmes, en tableau (une ligne par thème, une colonne par axe) ; les détails chiffrés, repliés.
// Le graphique suit : un thème ouvert se referme et la constellation se cadre sur le candidat.
function candDetail(box, id, stars) {
  const c = CANDS.get(id);
  enteteFiche(box, { c: id }); couleurFiche(box, id);
  const mine = stars.filter(s => s.c === id).sort((a, b) => b.n - a.n);
  const nProps = mine.reduce((a, s) => a + s.n, 0);
  const ident = state.masked ? "" : [c.party_short, c.movement].filter((v, i, a) => v && a.indexOf(v) === i).join(" · ");
  ligneFiche(box, [ident, estRetire(id) ? retraitTexte(id).replace(/\.$/, "") : "", mine.length
    ? `${nProps.toLocaleString("fr-FR")} proposition${nProps > 1 ? "s" : ""} sur ${mine.length} thème${mine.length > 1 ? "s" : ""}`
    : "Aucune proposition affichée : candidat ou thèmes masqués, ou recherche sans résultat"], mine.length ? lienProgramme(id) : null);
  box.lastChild.append(...lireProgrammeDe(id));   // programme_liens.js
  if (!mine.length) return;
  // Un seul axe renseigné suffit pour la fiche, même quand il en faut deux pour placer l'étoile sur la carte.
  const actifs = axesAffiches(), vides = [], ici = document.createDocumentFragment();
  const points = forme() === "rangees" && !rangeesParThemes();
  for (const k of actifs) {
    const value = points ? stats(axisVals(mine.flatMap(s => s.props), k))?.c : centreOf(mine, k);
    if (value == null) { sansNote(ici, k, vides); continue; }
    const fragile = fiabilite(mine, k) < SEUIL_FRAGILE;
    const tip = { title: `${uiOf(k).title} · ${candName(id)}`, rows: [{ k, v: value }],
      foot: `Position du candidat pour la sélection affichée.${fragile ? " Peu de propositions : cette position peut encore bouger." : ""}` };
    ici.append(slider(k, { value, meta: [fragile ? "position fragile" : ""], tip }));
  }
  if (ici.childNodes.length) box.append(creer("h4", "fiche-groupe", actifs.length > 1 ? "Sur les axes affichés" : "Sur l’axe affiché"), ici);
  axesSansNote(box, vides);
  // Ses propositions les plus importantes (titre, thème), un clic ouvre la citation et la source.
  const top = mine.flatMap(s => s.props.map(p => ({ p, s, i: importance(p) }))).filter(x => x.i != null).sort((a, b) => b.i - a.i).slice(0, 4);
  if (top.length) {
    const ul = creer("ul", "fiche-props");
    for (const { p, s, i } of top) ul.append(ligneFicheProp(p, s, [pictoEl(s.t, candColor(s.c)), `${themeName(s.t)} · ${qual("importance", i).toLowerCase()}`], true));
    box.append(creer("h4", "fiche-groupe", "Ses propositions les plus importantes"), ul);
  }
  // Tri des thèmes : par nombre de propositions ou par importance (valeur centrale de l'importance de ses propositions, comme le halo).
  const imp = new Map(mine.map(s => { const st = stats(axisVals(s.props, "importance")); return [s.key, st ? st.c : null]; }));
  const parImp = state.candSort === "imp";
  if (parImp) mine.sort((a, b) => (imp.get(b.key) ?? -1) - (imp.get(a.key) ?? -1) || b.n - a.n);
  const tri = creer("div", "tri");
  const seg = creer("span", "seg"); seg.setAttribute("role", "group"); seg.setAttribute("aria-label", "Trier les thèmes");
  for (const [val, txt, tt] of [["n", "Plus fournis", "Du thème qui compte le plus de propositions au moins fourni"],
    ["imp", "Plus importants", "Du thème le plus important dans le programme au moins important (importance de ses propositions)"]]) {
    const b = bouton(txt, () => { state.candSort = val; renderDetail(); }); b.title = tt;
    b.setAttribute("aria-pressed", String((state.candSort || "n") === val));
    seg.append(b);
  }
  tri.append(creer("h4", "", `Ses thèmes · ${mine.length}`), seg);
  box.append(tri);
  // Tableau des thèmes : les axes affichés en colonnes, leur nom et leurs pôles une seule fois, en tête.
  const table = creer("div", "cand-themes");
  table.style.gridTemplateColumns = actifs.length ? `minmax(108px, .92fr) repeat(${actifs.length}, minmax(0, 1fr))` : "minmax(0, 1fr)";
  if (actifs.length) {
    const tete = creer("div", "ct-tete"); tete.setAttribute("aria-hidden", "true"); tete.append(creer("span"));
    for (const k of actifs) {
      const u = uiOf(k), h = creer("span", "ct-axe"), poles = creer("span", "ct-poles");
      poles.append(creer("span", "", "← " + (u.poles[0] || "")), creer("span", "", (u.poles[1] || "") + " →"));
      h.append(creer("span", "ct-axe-nom", u.title), poles);
      tete.append(h);
    }
    table.append(tete);
  }
  for (const s of mine) {
    const b = creer("button", "cand-theme"); b.type = "button"; b.title = "Ouvrir ce thème";
    const ns = sujets().size ? new Set(s.props.map(p => p.st)).size : 0;
    const nTxt = `${s.n} proposition${s.n > 1 ? "s" : ""}${ns > 1 ? ` · ${ns} sujets` : ""}${s.n < 10 ? " · fragile" : ""}`, iv = imp.get(s.key);
    const nom = creer("span", "ct-nom-cell"), t = creer("span", "ct-nom");
    t.append(pictoEl(s.t, candColor(s.c)), themeName(s.t));
    nom.append(t, creer("span", "ct-meta", parImp ? `${iv == null ? "importance inconnue" : qual("importance", iv).toLowerCase()} · ${s.n} prop.` : nTxt.replace(/ propositions?/, "\u00a0prop.").replace(/ (?=sujets)/, "\u00a0")));  // court : une ligne ; en entier dans aria-label
    b.append(nom);
    const desc = [`${themeName(s.t)} : ${nTxt}`];
    for (const k of actifs) {
      const st = k === state.x ? s.sx : s.sy, cell = creer("span", "ct-piste");
      const q = creer("span", "ct-qual", st ? qual(k, st.c) : "sans note");
      cell.append(pisteMini(k, st ? st.c : null, st ? [st.lo, st.hi] : null), q);
      desc.push(`${uiOf(k).title} : ${st ? qual(k, st.c) : "sans note"}`);
      if (st) {
        const tip = { title: `${uiOf(k).title} · ${themeName(s.t)}`, rows: [{ k, v: st.c, range: [st.lo, st.hi], note: lecture(k, st) }], foot: partAxe(st.n, s.n), gauche: true };
        cell.addEventListener("pointermove", e => showTip(e.clientX, e.clientY, tip));
        cell.addEventListener("pointerleave", leaveTip);
      }
      b.append(cell);
    }
    b.setAttribute("aria-label", desc.join(" ; "));
    b.addEventListener("click", () => {
      if (!state.list && (s.sx || s.sy) && state.zoom !== s.key) { zoomIn(s); revealDetail(); }
      else { state.selected = { star: s.key }; renderDetail(); }
    });
    designe(b, "e:" + s.key, "t:" + s.t);
    table.append(b);
  }
  box.append(table);
  const chiffres = creer("details", "cand-chiffres"); chiffres.open = CHIFFRES_OUVERT;
  chiffres.addEventListener("toggle", () => { CHIFFRES_OUVERT = chiffres.open; });
  chiffres.append(creer("summary", "", "Détails chiffrés : fréquences et couverture"), ...[frequenceCand(id), couvertureCand(id, mine, stars), profilCand(id)].filter(Boolean));
  box.append(chiffres);
  const sans = SANS_MESURE.get(id);
  if (sans && !state.masked) {
    const n = creer("p", "muted"), a = creer("a", "", `${nbFr(sans)} passage${sans > 1 ? "s" : ""} sans mesure précise`);
    a.href = `/candidats/${encodeURIComponent(id)}#sans-mesure`;
    n.append(a, " : hors de la carte et des positions."); box.append(n);
  }
}
// Une ligne des détails chiffrés : le nom et la valeur sur une ligne, l'explication dessous.
function chiffre(box, nom, val, note, aide) {
  const d = creer("div", "chiffre");
  d.append(creer("span", "ch-nom", nom), creer("span", "ch-val", val || ""));
  if (note) d.append(creer("span", "ch-note", note));
  if (aide) d.title = aide;
  box.append(d);
  return d;
}
// Indicateurs de fréquence : propositions comptées pour 1 000 propositions du programme (toutes celles de l'export, quels
// que soient les filtres), et non une position sur un axe.
// Un indicateur n'est affiché que si l'export en contient (démocratie directe et probité : questionnaire q2). « -k » :
// mesure qui retire de la décision directe, comptée en moins.
const INDICATEURS = {
  democratie_directe: ["Démocratie directe", "Propositions qui créent ou élargissent une procédure durable de décision par les citoyens (référendum d’initiative citoyenne, droit de pétition contraignant…), moins celles qui en retirent. Un référendum ponctuel n’est pas compté. Fréquence dans tout le programme, pas une position."],
  probite: ["Probité", "Propositions dont l’objet est la transparence, les conflits d’intérêts, la lutte contre la corruption ou l’encadrement du lobbying. Fréquence dans tout le programme, pas une position."],
  antidiscrimination: ["Protection contre les discriminations", "Propositions dont l’objet principal est de protéger contre une discrimination ou une violence liée à ce que sont les personnes (racisme, sexisme, homophobie, handicap, religion), qu’elles aient ou non une position sur l’axe des libertés. Fréquence dans tout le programme, pas une position."],
  decentralisation: ["Décentralisation", "Propositions qui renforcent les collectivités (communes, départements, régions, outre-mer), moins celles qui les affaiblissent. Fréquence dans tout le programme, pas une position."],
  mode_scrutin: ["Élections et mode de scrutin", "Propositions sur les élections et les mandats : mode de scrutin, proportionnelle, cumul, vote. Fréquence dans tout le programme, pas une position."],
  protection_commerciale: ["Protection commerciale", "Propositions sur le commerce qui ramènent la décision vers la nation, moins celles qui la portent vers l’Europe ou l’international. Fréquence dans tout le programme, pas une position."],
};
// « Constitution ou accord international » : deux parts, parce que les deux obstacles diffèrent beaucoup. Pas une note.
const INDICATEURS_INSTRUMENT = {
  revision_constitution: ["Révision de la Constitution", "Propositions qui supposent de réviser la Constitution. Les lois organiques n’y entrent pas. Fréquence dans tout le programme, pas une position."],
  accord_international: ["Traité, Union européenne ou accord international", "Propositions qui supposent un traité, une règle ou un budget de l’Union européenne, ou l’accord d’autres pays. Fréquence dans tout le programme, pas une position."],
};
const LIMITES_INSTRUMENT = "Proposer de changer les règles est un choix politique, pas un défaut. Le texte nécessaire est la réponse d’un seul modèle, sans arbitrage ; les parts d’un petit programme sont fragiles.";
// ---------- Réponses descriptives (questionnaire v8, export p.d) : des décomptes, jamais des positions ----------
// Chaque tableau : clé du champ -> [titre, libellés courts, sens lu sur un axe (axe, mot si > 0, mot si < 0)].
const PROFILS = {
  inst: ["Contre-pouvoirs par domaine", { executif: "Président et Gouvernement", parlement: "Parlement", election: "élections",
    juges: "juges", collectivites: "collectivités", medias_autorites: "médias et autorités indépendantes", citoyens: "citoyens" }, ["inst", "affaibli|affaiblis", "renforcé|renforcés"]],
  soc: ["Société par domaine", { penal_police: "police et justice pénale", protection: "protections", moeurs_famille: "mœurs et famille",
    identite_religion: "identité et religion", libertes_publiques: "libertés publiques", devoirs_civiques: "devoirs civiques",
    egalite_discriminations: "égalité et discriminations" }, ["soc", "côté ordre", "côté libertés"]],
  sov: ["Europe ou nation par domaine", { institutions_droit: "institutions et droit de l’Union", commerce: "commerce",
    monnaie_budget: "monnaie et budget", politiques_communes: "politiques communes", defense_diplomatie: "défense et diplomatie",
    organisations_internationales: "organisations internationales" }, ["sov", "vers la nation", "vers l’Europe ou l’international"]],
  st: ["Ménages par statut", { salaries: "salariés", fonctionnaires: "agents publics", independants: "indépendants",
    agriculteurs: "agriculteurs", retraites: "retraités", jeunes: "jeunes et étudiants", familles: "familles", locataires: "locataires",
    proprietaires: "propriétaires et épargnants", chomeurs_allocataires: "chômeurs et allocataires", tous: "tous les ménages" },
    ["revenu_effet", "gagnant|gagnants", "perdant|perdants"]],
  voie: ["Écologie par voie", { nucleaire_developper: "nucléaire, développer", nucleaire_reduire: "nucléaire, réduire",
    renouvelables: "énergies renouvelables", regles_sobriete: "règles et sobriété", equipements: "équipements",
    nature_agriculture: "nature et agriculture", cadre_general: "cadre général" }, ["ecolo", "protège|protègent", "allège|allègent"]],
};
const SANS_SENS = ["nucleaire_developper", "nucleaire_reduire"];   // l’option porte déjà son sens : jamais croisée avec l’axe
const AGES_V8 = { enfants: "enfants et adolescents", jeunes: "jeunes adultes", ages: "55 ans et plus" };
const ETENDUES_V8 = { locale: "locale", territoriale: "territoriale", outre_mer: "outre-mer", nationale: "nationale",
  europeenne: "à l’échelle européenne", mondiale: "à l’échelle mondiale" };
const PARTICULIERS_V8 = { petit_groupe: "un petit groupe", groupe: "un groupe", large: "plus d’un million de personnes" };
const PROFESSIONNELS_V8 = { quelques_acteurs: "quelques acteurs", filiere: "une filière", plusieurs_filieres: "plusieurs filières" };
const STATUT_MIN = 5;
// Décomptes par candidat et pour tout le corpus, sur tout l’export (quels que soient les filtres).
function profils() {
  if (D._prof) return D._prof;
  const vide = () => ({ n: 0, geo: {}, age: {}, inst: {}, soc: {}, sov: {}, st: {}, voie: {} });
  const par = new Map(), tous = vide(); let lus = 0;
  for (const p of D.proposals) {
    const f = par.get(p.c) || vide(); par.set(p.c, f);
    for (const x of [f, tous]) {
      x.n++;
      const d = p.d; if (!d) continue;
      for (const k of ["geo", "age"]) if (d[k]) x[k][d[k]] = (x[k][d[k]] || 0) + 1;
      for (const [k, [, , [axe]]] of Object.entries(PROFILS)) {
        if (!d[k]) continue;
        const t = x[k][d[k]] || (x[k][d[k]] = { n: 0, plus: 0, moins: 0 }), v = p.v[axe];
        t.n++; if (v > 0 && !SANS_SENS.includes(d[k])) t.plus++; else if (v < 0 && !SANS_SENS.includes(d[k])) t.moins++;
      }
    }
    if (p.d) lus++;
  }
  return (D._prof = { par, tous, lus });
}
const detailProfil = (k, cle, t) => {
  const [, , [, haut, bas]] = PROFILS[k], accord = (n, mots) => n && `${nbFr(n)} ${mots.split("|")[n > 1 && mots.includes("|") ? 1 : 0]}`,
    sens = [accord(t.plus, haut), accord(t.moins, bas)].filter(Boolean);
  return sens.length ? `${nbFr(t.n)} (${sens.join(", ")})` : nbFr(t.n);
};
function profilCand(id) {
  const box = document.createElement("div"); box.className = "cand-freq cand-profil";
  const P = profils(), f = P.par.get(id);
  if (!P.lus || !f || !f.n) return box;
  const ligne = (txt, aide) => { const d = document.createElement("div"); d.className = "muted"; d.textContent = txt; if (aide) d.title = aide; box.append(d); };
  for (const [k, [titre, libelles]] of Object.entries(PROFILS)) {
    const vus = Object.entries(f[k]).sort((a, b) => b[1].n - a[1].n);
    if (!vus.length || (k === "st" && vus.reduce((a, [, t]) => a + t.n, 0) < STATUT_MIN)) continue;
    ligne(`${titre} : ${vus.map(([c, t]) => `${libelles[c] || c} ${detailProfil(k, c, t)}`).join(" ; ")}.`,
      k === "st" ? "Un seul groupe par proposition, le principal. Peu de cas pour certains statuts : à lire avec prudence. Gagnants et perdants selon l’effet sur le budget des ménages."
        : "Nombre de propositions par domaine ; entre parenthèses, leur sens quand elles sont notées sur l’axe. Un décompte, pas une position.");
  }
  if (Object.keys(f.age).length) {
    ligne(`Âges visés, pour 1 000 propositions : ${Object.entries(AGES_V8).map(([k, lib]) => `${lib} ${nbFr(Math.round(1000 * (f.age[k] || 0) / f.n))} (moyenne des candidats : ${nbFr(Math.round(moyenneProfil(x => 1000 * (x.age[k] || 0) / x.n)))})`).join(" ; ")}.`,
      "À qui s’adresse la proposition, pas dans quel sens elle va.");
  }
  if (Object.keys(f.geo).length) {
    ligne(`Étendue : ${Object.entries(ETENDUES_V8).filter(([k]) => f.geo[k]).map(([k, lib]) => `${lib} ${pctFr(f.geo[k], f.n)} (moyenne : ${Math.round(moyenneProfil(x => 100 * (x.geo[k] || 0) / x.n))} %)`).join(" ; ")}.`,
      "Là où la proposition agit. « À l’échelle européenne » ne veut pas dire pro-européen : sortir de l’Union se joue aussi à cette échelle.");
  }
  return box;
}
function moyenneProfil(taux) {
  const xs = [...profils().par.values()].filter(x => x.n).map(taux);
  return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0;
}
// Lignes de la fiche d’une proposition : public touché en mots, étendue, domaines.
function lignesProfil(t, p) {
  const d = p.d; if (!d) return;
  const publics = [d.tp && `particuliers : ${PARTICULIERS_V8[d.tp]}`, d.tr && `professionnels : ${PROFESSIONNELS_V8[d.tr]}`].filter(Boolean);
  if (publics.length) addRow(t, ["Publics", publics.join(" · ")]);
  if (d.age && AGES_V8[d.age]) addRow(t, ["Âge visé", AGES_V8[d.age]]);
  if (d.geo) addRow(t, ["Étendue", ETENDUES_V8[d.geo] || d.geo]);
  for (const [k, [titre, libelles]] of Object.entries(PROFILS))
    if (d[k]) addRow(t, [{ inst: "Domaine institutionnel", soc: "Domaine de société", sov: "Domaine Europe ou nation", st: "Ménages visés", voie: "Voie écologique" }[k], libelles[d[k]] || d[k]]);
}
function frequences() {
  if (D._freq) return D._freq;
  const par = new Map(), vus = new Set();
  for (const p of D.proposals) { const f = par.get(p.c) || { n: 0 }; f.n++;
    for (const x of p.ind || []) { const moins = x[0] === "-", k = moins ? x.slice(1) : x; vus.add(k); f[k] = (f[k] || 0) + (moins ? -1 : 1); }
    par.set(p.c, f); }
  par.vus = vus;
  return (D._freq = par);
}
// Axes à sens unique (revue d'Opus, décision du 2026-11-23) : presque toutes les positions vont dans le même sens, et les
// centres se tassent (environnement : plusieurs candidats entre +42 et +46). La fiche d'un candidat donne aussi la
// fréquence nette : positions dans le sens dominant moins positions dans l'autre (hors zone neutre −10 à +10), pour
// 1 000 propositions du programme (tout l'export, quels que soient les filtres). 1 : pôle haut dominant ; −1 : pôle bas.
const SENS_UNIQUE = { ecolo: 1, defense: 1, inst: -1 };
function frequencesNettes() {
  if (D._net) return D._net;
  const par = new Map();
  for (const p of D.proposals) {
    const f = par.get(p.c) || { n: 0 }; f.n++;
    for (const [k, s] of Object.entries(SENS_UNIQUE)) {
      const x = p.v[k]; if (x == null) continue;
      const t = f[k] || (f[k] = { dom: 0, opp: 0 });
      if (s * x > 10) t.dom++; else if (s * x < -10) t.opp++;
    }
    par.set(p.c, f);
  }
  return (D._net = par);
}
function frequenceCand(id) {
  const box = creer("div", "cand-freq");
  box.append(creer("h5", "ch-groupe", "Fréquences, dans tout le programme"));
  const net = frequencesNettes(), g = net.get(id) || { n: 0 };
  const signe = x => (x > 0 ? "+" : "") + Math.round(x).toLocaleString("fr-FR").replace("-", "−");
  for (const [k, s] of Object.entries(SENS_UNIQUE)) {
    const t = g[k]; if (!AXES[k] || !t || !(t.dom + t.opp)) continue;
    const taux = [...net.values()].filter(x => x.n).map(x => (x[k] ? 1000 * (x[k].dom - x[k].opp) : 0) / x.n);
    const moy = taux.reduce((a, b) => a + b, 0) / taux.length, pole = uiOf(k).poles[s > 0 ? 1 : 0].toLowerCase();
    chiffre(box, `${uiOf(k).title}, fréquence nette`, `${signe(1000 * (t.dom - t.opp) / g.n)} pour 1 000`,
      `${t.dom} dans le sens « ${pole} », ${t.opp} dans l’autre, sur ${nbFr(g.n)} · moyenne des candidats : ${signe(moy)}`,
      "Sur cet axe, presque toutes les propositions vont dans le même sens : beaucoup de candidats ont presque le même centre. La fréquence nette compte les propositions qui vont dans ce sens, moins celles qui vont dans l’autre, pour 1 000 propositions du programme. Elle mesure la place du sujet dans le programme, pas une position ; elle dépend aussi du découpage des propositions.");
  }
  const par = frequences(), f = par.get(id) || { n: 0 }, dec = x => x.toLocaleString("fr-FR", { maximumFractionDigits: 1 });
  const ligne = ([k, [label, aide]]) => {
    const taux = f.n ? 1000 * (f[k] || 0) / f.n : null;
    const tous = [...par.values()].filter(x => x.n).map(x => 1000 * (x[k] || 0) / x.n);
    const moy = tous.length ? tous.reduce((a, b) => a + b, 0) / tous.length : null;
    chiffre(box, label, taux == null ? "—" : `${dec(taux)} pour 1 000`,
      `${f[k] || 0} sur ${nbFr(f.n)}${moy == null ? "" : ` · moyenne des candidats : ${dec(moy)}`}`, aide);
  };
  Object.entries(INDICATEURS).filter(([k]) => par.vus.has(k)).forEach(ligne);
  if (Object.keys(INDICATEURS_INSTRUMENT).some(k => par.vus.has(k))) {
    box.append(creer("h5", "ch-groupe", "Constitution ou accord international"));
    Object.entries(INDICATEURS_INSTRUMENT).forEach(ligne);
    box.append(creer("p", "ch-note", LIMITES_INSTRUMENT));
  }
  return box.childElementCount > 1 ? box : null;
}
// Couverture d'un candidat, sur tout l'export (quels que soient les filtres) : propositions sans aucun axe, lues avec
// l'ancienne rédaction du questionnaire (lec.v5), propositions écologiques dont l'effet sur les revenus est lu.
// Écologie et revenus : protection de l'environnement (écologie > 10) ; « vers les modestes » : redistribution < −10 (gains
// aux modestes ou pertes aux plus aisés) ; « à la charge des ménages » : effet moyen négatif sans redistribution vers les
// modestes. Peu de mesures sont concernées : l'indicateur est affiché à partir de ECO_REV_MIN mesures, avec un avertissement.
const ECO_REV_MIN = 5;
function couvertures() {
  if (D._cov) return D._cov;
  const par = new Map();
  for (const p of D.proposals) {
    const f = par.get(p.c) || { n: 0, sans: 0, v5: 0, eco: 0, prog: 0, charge: 0 };
    f.n++; if (sansAxe(p)) f.sans++; if (p.lec && p.lec.v5) f.v5++;
    const e = p.v.ecolo, r = sansRevenus() ? null : p.v.revenu_redistrib, ef = p.v.revenu_effet;
    if (e != null && e > 10 && r != null) { f.eco++; if (r < -10) f.prog++; else if (ef != null && ef < 0) f.charge++; }
    par.set(p.c, f);
  }
  return (D._cov = par);
}
function couvertureCand(id, mine, stars) {
  const box = creer("div", "cand-freq cand-couv");
  box.append(creer("h5", "ch-groupe", "Couverture et dispersion"));
  const cov = couvertures(), f = cov.get(id);
  if (f && f.n) {
    const taux = [...cov.values()].filter(x => x.n).map(x => x.sans / x.n), moy = taux.reduce((a, b) => a + b, 0) / taux.length;
    chiffre(box, "Sans position", pctFr(f.sans, f.n), `${nbFr(f.sans)} sur ${nbFr(f.n)} ne touchent aucun axe · moyenne des candidats : ${Math.round(100 * moy)} %`,
      "Propositions sans position sur aucun axe : déclarations sans dispositif, organisation de l’administration, procédure, ou sujet qu’aucun axe ne mesure (territoire, moyens de la police…). Elles restent dans les listes, mais pas sur la carte.");
    if ([...cov.values()].some(x => x.v5))
      chiffre(box, "Ancienne rédaction du questionnaire", pctFr(f.v5, f.n), "Propositions lues avant la réécriture de quatre groupes de questions.",
        "Deux rédactions du questionnaire coexistent (voir « Dans les coulisses », § 7). Un candidat ajouté récemment est surtout lu avec la nouvelle.");
    if (f.eco >= ECO_REV_MIN)
      chiffre(box, "Écologie et revenus", `${f.prog} sur ${f.eco} vers les modestes`,
        `Sur ${f.eco} propositions qui protègent l’environnement et dont l’effet sur les revenus est lu : ${f.prog} vont plutôt vers les ménages modestes, ${f.charge} sont à la charge des ménages sans les épargner. Peu de cas : à lire avec prudence.`,
        "Qui paie la transition : propositions notées du côté « plus de protection » de l’écologie et dont l’effet sur les cinq classes de revenu est lu. « Vers les modestes » : les gains vont aux modestes ou les pertes aux plus aisés. « À la charge des ménages » : les ménages touchés perdent en moyenne, sans que les modestes soient épargnés.");
  }
  // Dispersion sur les axes affichés : un même centre peut venir de propositions qui vont toutes dans le même sens, ou
  // de propositions opposées.
  const props = mine.flatMap(s => s.props);
  for (const k of axesAffiches()) {
    if (!AXES[k] || !AXES[k].signed) continue;
    const st = stats(axisVals(props, k)); if (!st || st.n < 3) continue;
    const [bas, haut] = uiOf(k).poles;
    chiffre(box, `Dispersion · ${uiOf(k).title}`, `${Math.round(100 * st.fNeg)} % / ${Math.round(100 * st.fPos)} %`,
      `${Math.round(100 * st.fNeg)} % de ses propositions notées côté « ${bas} », ${Math.round(100 * st.fPos)} % côté « ${haut} » · la moitié centrale va de ${fmt(st.q1)} à ${fmt(st.q3)}`,
      "Parts pondérées par l’importance des propositions, hors zone neutre (−10 à +10). Deux candidats au même centre peuvent avoir des programmes très homogènes ou très partagés.");
  }
  // Sensibilité du gauche – droite aux poids
  if (AXES.ideologie) {
    const sens = sensibiliteIdeo(stars).get(id);
    if (sens && Object.keys(sens).length > 1) {
      const vals = LECTURES_IDEO.filter(([k]) => sens[k]).map(([k, nom]) => ({ nom, ...sens[k] }));
      const solides = vals.filter(v => !v.fragile), base = solides.length > 1 ? solides : vals;
      const xs = base.map(v => v.x), rs = base.map(v => v.rang);
      const lo = base[xs.indexOf(Math.min(...xs))], hi = base[xs.indexOf(Math.max(...xs))];
      const ligne = chiffre(box, "Gauche – droite selon les poids", `${fmt(lo.x)} à ${fmt(hi.x)}`,
        `De ${fmt(lo.x)} (${lo.nom.toLowerCase()}) à ${fmt(hi.x)} (${hi.nom.toLowerCase()}) ; rang ${Math.min(...rs)} à ${Math.max(...rs)} sur ${vals[0].n} candidats affichés, du plus à gauche au plus à droite${base !== vals && solides.length < vals.length ? ", hors lectures qui reposent sur peu de propositions" : ""}.`);
      const d = creer("details", "cand-sens"), ul = creer("ul");
      for (const v of vals) ul.append(creer("li", "", `${v.nom} : ${fmt(v.x)}, rang ${v.rang}${v.fragile ? " (peu de propositions : fragile)" : ""}`));
      d.append(creer("summary", "", "Par jeu de poids"), ul);
      ligne.append(d);
    }
  }
  return box.childElementCount > 1 ? box : null;
}
// Fiche d'une pastille (un candidat sur un thème), dans le même ordre que celle d'un candidat : une ligne d'indications ;
// sa position sur les axes affichés ; ses propositions, sujet par sujet (rangees_sujets.js) ; les autres axes.
const PROPS_MONTREES = 5;
function starDetail(box, s) {
  couleurFiche(box, s.c);
  enteteFiche(box, { c: s.c, t: s.t });
  const vides = [], actifs = axesAffiches(), ici = document.createDocumentFragment(), autres = document.createDocumentFragment();
  const imp = stats(axisVals(s.props, "importance"));
  ligneFiche(box, [nbProps(s.n), imp && !actifs.includes("importance") ? `place moyenne : ${qual("importance", imp.c).toLowerCase()}` : "",
    s.n < 10 && forme() !== "sujet" ? "position fragile (peu de propositions)" : ""], lienProgramme(s.c, s.t));
  for (const k of axesFiche()) {
    const st = stats(axisVals(s.props, k));
    if (!st) { sansNote(actifs.includes(k) ? ici : autres, k, vides); continue; }
    const open = state.listAxis === k;
    // Le décompte est un bouton : il déplie la liste des propositions concernées (et de celles qui ne le sont pas).
    const n = document.createElement("button"); n.type = "button"; n.className = "sl-count";
    n.textContent = `${st.n} sur ${s.n} ${open ? "▴" : "▾"}`;
    n.setAttribute("aria-label", `${nbProps(st.n)} sur ${s.n} avec une note sur « ${uiOf(k).title} »`);
    n.setAttribute("aria-expanded", String(open));
    n.title = open ? "Masquer la liste des propositions" : "Voir quelles propositions sont notées sur cet axe";
    n.addEventListener("click", e => { e.stopPropagation(); state.listAxis = open ? null : k; renderDetail(); });
    const range = [st.lo, st.hi];
    const tip = { title: `${uiOf(k).title} · ${themeName(s.t)}`, rows: [{ k, v: st.c, range, note: lecture(k, st) }],
      foot: (uiOf(k).aide ? uiOf(k).aide + " " : "") + partAxe(st.n, s.n) };
    const zone = actifs.includes(k) ? ici : autres;
    zone.append(slider(k, { value: st.c, range, meta: [n], tip }));
    if (open) zone.append(axisList(s, k));
  }
  if (ici.childNodes.length) box.append(creer("h4", "fiche-groupe", actifs.length > 1 ? "Sur les axes affichés" : "Sur l’axe affiché"), ici);
  if (sujets().size) propositionsParSujet(box, s); else propositionsAPlat(box, s);
  if (state.sujets.length) sujetsDuTheme(box, s);  // filtre actif : changer de sujet sans quitter le thème
  autresAxes(box, autres);
  axesSansNote(box, vides);
}
function propositionsAPlat(box, s) {
  const tri = [...s.props].sort((a, b) => (importance(b) || 0) - (importance(a) || 0)), cle = "propositions|" + s.key, ouvert = DEPLIES.has(cle);
  const ul = creer("ul", "fiche-props");
  for (const p of tri.slice(0, ouvert ? tri.length : PROPS_MONTREES)) {
    const i = importance(p);
    ul.append(ligneFicheProp(p, s, [i == null ? "" : qual("importance", i).toLowerCase()]));
  }
  box.append(creer("h4", "fiche-groupe", s.n === 1 ? "Sa proposition" : `Ses propositions · ${s.n}`), ul);
  if (tri.length > PROPS_MONTREES) box.append(boutonReste(cle, `Voir les ${tri.length - PROPS_MONTREES} autres`, "linkbtn fiche-suite"));
}
// Liste des propositions d'une étoile pour un axe : notées (de la plus basse à la plus haute valeur), puis non concernées.
// Cliquer ouvre la proposition et, si l'étoile est placée, la fait apparaître sur le graphique ; le survol la repère.
function axisList(s, k) {
  const get = AXES[k].get, noted = [], other = [];
  for (const p of s.props) { const v = get(p); (v == null ? other : noted).push({ p, v }); }
  noted.sort((a, b) => a.v - b.v);
  const wrap = document.createElement("div"); wrap.className = "axlist";
  const group = (items, title, na) => {
    if (!items.length) return;
    if (title) { const h = document.createElement("h4"); h.textContent = title; wrap.append(h); }
    const ul = document.createElement("ul");
    for (const { p, v } of items) {
      const li = document.createElement("li"); if (na) li.className = "na";
      const b = document.createElement("button"); b.type = "button";
      const t = document.createElement("span"); t.textContent = maskText(p.title) || p.id;
      const val = document.createElement("span"); val.className = "al-v";
      val.textContent = v == null ? "" : qual(k, v);
      if (v != null) val.title = `Note ${fmtAxis(k, v)}`;
      b.append(t, val);
      b.addEventListener("click", () => goToProp(s, p));
      designe(b, "p:" + p.id);
      li.append(b); ul.append(li);
    }
    wrap.append(ul);
  };
  group(noted, `Notées sur « ${uiOf(k).title} » (${noted.length})`, false);
  group(other, `Non concernées (${other.length})`, true);
  return wrap;
}
// Ouvre une proposition depuis la fiche : zoome d'abord sur son étoile si elle est placée (le graphique la montre), puis la sélectionne.
function goToProp(s, p, validee = false) {
  // Une proposition liée peut venir d’un autre thème ou candidat hors sélection.
  if (!LAST_STARS.some(x => x.key === s.key && x.props.includes(p))) {
    state.hiddenCands.delete(p.c);
    state.hiddenThemes.delete(p.t);
    if (state.sujets.length && !state.sujets.includes(p.st)) { state.sujets = []; reprendreAxes(); }
    if (state.scope !== "all" && p.sel !== "n8") state.scope = $("scope").value = "all";
    if (state.search && (!searchWords().length || !matchesSearch(p, searchWords()))) effacerRecherche();
    state.selected = { prop: p.id, star: s.key }; USER_CAM = false;
    render(); revealDetail(validee); return;
  }
  const carte = !state.list && forme() === "carte";
  const star = carte && LAST_STARS.find(x => x.key === s.key);
  // Les points d’un sujet ou d’une recherche sont déjà sur la carte. Ouvrir
  // la fiche ne doit ni les remplacer par le seul thème ni recadrer la scène.
  const commun = carte && themeCommun();
  const ensemble = carte && SCENE?.search && (!commun || commun === p.t);
  if (!ensemble && star && (star.sx || star.sy) && state.zoom !== star.key) zoomIn(star);
  state.selected = { prop: p.id, star: s.key };
  if (ensemble && commun) state.selected.theme = commun;
  else if (ensemble) state.selected.ensemble = true;
  if (carte) unhoverCand();
  renderDetail(); revealDetail(validee);
  if (carte && SCENE) flashProp(p.id, false, s.key);
}
// La marque visée grossit et des ondes en partent (voir .onde), sur la carte comme dans les rangées.
function signalerMarque(m, on) {
  m.classList.toggle("flash", on);
  if (on && m._ondes?.[0].isConnected) return;  // déjà en cours : ne pas la relancer
  m._ondes?.forEach(o => o.remove()); m._ondes = null;
  if (!on) return;
  // au centre du point, de la marque déplacée dans son groupe, ou du tracé placé par « translate » (étoile d'une rangée)
  const rond = m.classList.contains("sj-point") ? m.lastElementChild : null, groupe = m.tagName === "g";
  const [, x = 0, y = 0] = (!groupe && /translate\(([-\d.]+)[ ,]+([-\d.]+)\)/.exec(m.getAttribute("transform"))) || [];
  m._ondes = [0, 1].map(() => el("circle", { cx: rond ? rond.getAttribute("cx") : x, cy: rond ? rond.getAttribute("cy") : y, r: 34, class: "onde" }));
  if (groupe) m.prepend(...m._ondes); else m.before(...m._ondes);
}
// Le signal reste local à la proposition ou à la pastille qui la contient.
function flashProp(id, on, starKey, survol = false) {
  if (state.list || forme() === "sujet") return;
  // La vue masquée peut encore contenir un point de la même proposition.
  const points = id ? [...vueActive().querySelectorAll(`.sj-point[data-id="${CSS.escape(id)}"]`)] : [];
  if (forme() === "rangees") {
    if (!id && starKey && !THEME_DEPLIE && rangeesParThemes()) return comparerPastilles(on ? starKey.split("|")[1] : null);
    return flashRang(points, on, starKey);
  }
  for (const g of points) signalerMarque(g, on);
  if (!SCENE) return;
  if (survol && starKey) {
    const [c, t] = starKey.split("|");
    if (on) hoverStar({ c, t }, id);
    else if (HL.c === c && HL.t === t) unhoverCand();
  }
  const enMarge = SCENE.railProps.find(({ g }) => g._pid === id);
  const cibles = [...SCENE.props, ...SCENE.railProps].filter(({ g }) => g._pid === id).map(({ g }) => g);
  // un point « sur le même sujet » déjà signalé suffit : ne pas allumer en plus l'étoile de son thème
  const etoile = !cibles.length && !(on && points.length) && starKey && [...SCENE.stars, ...(SCENE.rails || [])].find(x => x.s.key === starKey);
  if (etoile) cibles.push(etoile.g);
  // dans une marge (proposition, ou étoile d'un thème noté sur un seul axe) : la marge s'ouvre le temps du survol
  const marge = enMarge ? (enMarge.onX ? "x" : "y") : etoile && etoile.R ? (etoile.onX ? "x" : "y") : null;
  if (marge && on) openRail(marge);
  else if (marge) { clearTimeout(RAIL_CLOSE); RAIL_CLOSE = setTimeout(() => openRail(null), 250); }
  for (const g of cibles) {
    signalerMarque(g, on && !points.length);  // un point « sur le même sujet » porte déjà les ondes
    g.classList.toggle("flash", on);
    if (on && !g.querySelector(".flash-ring")) { const c = el("circle", { r: 15, class: "flash-ring" }); g.insertBefore(c, g.firstChild); }
    if (on) g.parentNode.append(g);  // au premier plan, au-dessus des points voisins
  }

}
const fmt = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(Math.round(v));
function fmtAxis(k, v) { return AXES[k] && AXES[k].signed ? fmt(v) : String(Math.round(v)); }
// Une propriété de la mesure : son nom, sa valeur en mots, et dessous ce qu'elle veut dire et comment elle a été lue.
function addRow(table, cells, paras = []) {
  const tr = document.createElement("tr");
  cells.forEach((c, i) => { const td = creer(i ? "td" : "th", i === 2 ? "num" : "", c); if (!i) td.scope = "row"; tr.append(td); });
  for (const t of paras) tr.children[1].append(creer("p", "muted", t));
  table.append(tr);
}
function maskText(text) {
  if (!state.masked || !text) return text;
  let out = text;
  for (const c of CANDS.values()) for (const n of [c.name, c.last_name, c.movement, c.party_short]) {
    if (n && n.length >= 2) out = out.split(n).join("[candidat]");
  }
  return out;
}
// La source précède les lectures de la mesure. L’origine de chaque texte reste explicite, même en mode anonyme.
// Ce que disent le rond et l'étoile des jauges, une fois pour toutes celles du groupe.
function cleJauges(p, pale) {
  const cle = creer("p", "sl-cle"), rond = creer("span", "sl-rond"), un = creer("span"), deux = creer("span");
  un.append(rond, "cette proposition");
  deux.append(etoileEl(p.c), `${candShort(p.c)}, tous thèmes réunis${pale ? " (pâle : peu de propositions sur cet axe)" : ""}`);
  cle.append(un, deux); return cle;
}
function propDetail(box, p) {
  enteteFiche(box, { c: p.c, t: p.t, st: sujets().has(p.st) ? p.st : "", titre: maskText(p.title) || p.id });
  couleurFiche(box, p.c);
  resumeDetail(box, p);
  extraitDetail(box, p, true);
  const sujet = sujets().get(p.st);
  if (sujet) box.append(passages(sujet, p));
  lectureDetail(box, p);
  // Sans axe à l'écran (« Sujet »), ceux d'orientation où elle est notée, trois au plus ; elle n'a pas ce groupe si elle n'a pas de note.
  const affiches = axesAffiches(), actifs = affiches.length ? affiches : AXES_RANGEES.filter(k => !COMPOSITES[k] && AXES[k]?.get(p) != null).slice(0, 3);
  const axes = axesProposition(p, actifs);
  if (axes.ici.childNodes.length) {
    const etoile = axes.ici.querySelector(".sl-etoile"), pale = axes.ici.querySelector(".sl-etoile.fragile");
    box.append(creer("h4", "fiche-groupe", !affiches.length ? "Où elle se place" : actifs.length > 1 ? "Sur les axes affichés" : "Sur l’axe affiché"), axes.ici);
    if (etoile) box.append(cleJauges(p, pale));
  }
  voisinsDetail(box, p);
  rattacheesDetail(box, p);
  if (!state.masked && p.votes && p.votes.length) votesDetail(box, p);  // le groupe et le lien officiel révéleraient le candidat
  box.append(creer("h4", "fiche-groupe", "Détail de l’analyse"));
  caracteristiquesDetail(box, p);
  autresAxesDetail(box, p, axes);
  signalerDetail(box, p);
}
const texteNu = t => (t || "").trim().replace(/,?\s+/g, " ").replace(/[.;:]$/, "");
const memeTexte = (a, b) => {
  // Garder les nombres, signes et accents. Une simple différence typographique ne justifie pas un second texte.
  const normalise = t => texteNu(t).normalize("NFC").toLocaleLowerCase("fr").replaceAll("’", "'")
    .replace(/^[«“"]\s*|\s*[»”"]$/g, "").replace(/[.;:]$/, "");
  return normalise(a) === normalise(b);
};
// Qui a écrit le résumé (export : p.ds, et p.dv si une personne l'a revu puis validé). Celui de la campagne est la description que
// sa page donne aux moteurs de recherche : on ne le lit pas sur la page, le libellé ne doit donc pas y renvoyer. Noms masqués : une
// campagne qui écrit ses résumés se reconnaîtrait à cela, l'auteur n'est pas dit. Export plus ancien : pas dit non plus.
const RESUMES = { modele: ["Résumé automatique", ", revu par une personne"], campagne: ["Résumé de la campagne", ", modifié par l’Atlas"] };
function nomResume(p) {
  const [nom, revu] = (!state.masked && Object.hasOwn(RESUMES, p.ds || "") && RESUMES[p.ds]) || ["Résumé", ""];
  return nom + (p.dv ? revu : "");
}
// Si le résumé reprend la citation à la ponctuation finale près, garder la citation, jamais l'inverse.
const resumeAffiche = p => !!p.desc && ![p.title, p.quote, citationDe(p)].some(t => memeTexte(t, p.desc));
function resumeDetail(box, p) {
  if (!resumeAffiche(p)) return;
  const texte = maskText(p.desc), paragraphe = creer("p", "fiche-texte", texte);
  box.append(voix(nomResume(p)), paragraphe);
  // Les résumés fournis peuvent prendre tout l'écran. Ne modifier ni le texte ni ses nuances.
  if (texte.length <= 260) return;
  const cle = "resume|" + p.id, debut = texte.slice(0, 210).replace(/\s+\S*$/, "");
  const suite = bouton("", () => {
    if (DEPLIES.has(cle)) DEPLIES.delete(cle); else DEPLIES.add(cle);
    afficher();
  }, "linkbtn");
  const contenu = paragraphe.firstChild;
  paragraphe.append(" ", suite);
  const afficher = () => {
    const ouvert = DEPLIES.has(cle);
    contenu.data = ouvert ? texte : debut + "…";
    suite.textContent = ouvert ? "Réduire" : "Lire la suite";
    suite.setAttribute("aria-expanded", String(ouvert));
  };
  afficher();
}
// Qui parle dans le bloc qui suit.
function voix(titre, precision) {
  const h = creer("h4", "fiche-voix", titre);
  if (precision) h.append(creer("span", "", ` · ${precision}`));
  return h;
}
// Une phrase coupée par un changement de page : son début (p.qd) ou sa fin (p.qs) sur la page voisine, [texte, page].
const citationDe = p => [p.qd?.[0], p.quote, p.qs?.[0]].reduce((t, bout) => { bout = (bout || "").trim(); return !t || !bout ? t || bout : t + (/^[,.…)]/.test(bout) ? "" : " ") + bout; }, "");
const pagesDe = p => p.page && `p. ${[p.qd?.[1], p.page, p.qs?.[1]].filter(Boolean).filter((n, i, l) => !i || i === l.length - 1).join("-")}`;
// L'extrait et ce qui l'entoure dans son point du programme (p.ctx : [avant, après]). Un guillemet ouvert dans l'extrait et
// refermé juste après appartient au document : il est rendu à l'extrait. Une suite sans lettre ni chiffre n'est pas à lire.
function passageDe(p) {
  let extrait = citationDe(p), [avant, apres] = (p.ctx || []).map(t => (t || "").trim());
  if (p.qd) avant = "";   // déjà dans le début de la phrase, ou dans sa fin
  if (p.qs) apres = "";
  for (const [ouvrant, fermant] of [["«", "»"], ["“", "”"]]) {
    if (extrait.split(ouvrant).length <= extrait.split(fermant).length || !apres?.startsWith(fermant)) continue;
    extrait += (fermant === "»" ? "\u00a0" : "") + fermant; apres = apres.slice(1).trim();
  }
  const lisible = t => (/[\p{L}\d\ufffc]/u.test(t || "") ? t : "");
  return { extrait, avant: lisible(avant), apres: lisible(apres) };
}
function extraitDetail(parent, p, replier = false) {
  if (p.quote) {
    // Une reprise littérale tient lieu de résumé. Si le titre la donne déjà, elle reste repliée.
    const identique = p.desc && memeTexte(p.desc, citationDe(p)) && !memeTexte(p.title, p.desc);
    const box = replier && !identique ? creer("div", "fiche-document") : parent;
    // Pas de guillemets ajoutés : le bloc et son titre disent que c'est un extrait, ceux qu'on y lit sont ceux du document.
    const { extrait, avant, apres } = passageDe(p), q = creer("blockquote", "extrait"), cle = "passage|" + p.id;
    // Un tableau du passage garde ses lignes et ses colonnes (tableaux.js), à sa place, une seule fois.
    const [cite] = tableauxDe(p, "citation"), avecTableau = tableauxDe(p, "avant", "apres", "page").length;
    if (avant) q.append(...passageEls(avant, tableauxDe(p, "avant")));
    q.append(cite ? citationTableau(p, cite) : creer("span", "cit", maskText(extrait)));
    if (apres) q.append(" ", ...passageEls(apres, tableauxDe(p, "apres")));
    if (box === parent) box.append(voix("Citation"));
    box.append(q);
    if (p.tbv) box.append(creer("p", "tab-note", "Cet extrait vient d’un tableau dont l’Atlas n’a pas pu relire les colonnes : les nombres se lisent dans le document."));
    const aPart = tableauxDe(p, "page").map(ref => {
      const d = creer("div", "fiche-tab"); d.append(voix("Tableau de la même page", "l’extrait en chevauche le bord"), tableauEl(ref)); return d;
    });
    // Contexte relevé ailleurs dans le document (p.cx), sauf s'il est déjà dans l'extrait ou son passage.
    const contexte = p.cx && !texteNu(`${avant} ${extrait} ${apres} ${texteDesTableaux(p)}`).includes(texteNu(p.cx)) ? creer("div", "fiche-cx") : null;
    if (contexte) contexte.append(voix("Contexte", "autre extrait du même document"), creer("blockquote", "", maskText(p.cx)));
    if (avant || apres || contexte || cite || aPart.length) {
      const passage = avant || apres || cite, b = bouton("", () => { montrer(!DEPLIES.has(cle)); if (!DEPLIES.has(cle)) montrerFocus(b); }, "linkbtn contexte"), l = creer("div", "fiche-passage");
      const montrer = ouvert => {
        if (ouvert) DEPLIES.add(cle); else DEPLIES.delete(cle);
        q.classList.toggle("avec-contexte", ouvert && !!passage);  // l'extrait ressort de ce qui l'entoure
        for (const e of [contexte, ...aPart]) if (e) e.hidden = !ouvert;
        b.setAttribute("aria-expanded", String(ouvert));
        b.textContent = ouvert ? "Réduire à l’extrait" : cite ? "Lire le tableau complet" : avecTableau ? "Lire le passage complet et son tableau"
          : passage ? "Lire le passage complet" : "Lire le contexte";
      };
      montrer(DEPLIES.has(cle));
      l.append(b);
      box.append(...[contexte, ...aPart, l].filter(Boolean));
    }
    if (box !== parent) {
      const d = replie("document|" + p.id, "Lire la citation", box);
      d.classList.add("fiche-citation");
      parent.append(d);
    }
  }
  parent.append(sourceDe(p));
}
// Le document, sa page et sa date quand on les connaît.
function sourceDe(p) {
  const src = creer("div", "fiche-source avec-picto"); src.append(pictoMot("source"));
  if (state.masked) { src.append("Source masquée pour préserver l’anonymat."); return src; }
  const titre = p.src || "Document source", ou = [pagesDe(p), p.date && dateFr(p.date)].filter(Boolean).join(", ");
  src.append("Source\u00a0: ");
  src.append(titreSource(p, titre));   // programme_liens.js
  if (ou) src.append(", " + ou);
  if (!p.url) src.append(" · sans lien public");
  src.append(...suiteSource(p));
  return src;
}
// La fiche dit-elle « Analyse par IA » ? Pas si une validation est enregistrée, même du seul résumé. Même compte dans les pages.
const resumeRelu = p => !!p.dv && resumeAffiche(p);
const ditNonRelue = p => p.badge === "non_relue" && !lectureDe(p).val && !resumeRelu(p);
// Ce qu'une personne a vérifié, en toutes lettres : la version affichée, puis la relecture.
function statutDetail(box, p, etiquette) {
  const val = lectureDe(p).val, badge = STATUTS[p.badge], lignes = [];
  if (p.revision) lignes.push(["en_revision", "En révision", "Cette fiche affiche la version actuelle et ses notes. La modification attend une validation humaine."]);
  if (p.badge === "non_reprise" && p.citation_presente === true) {
    lignes.push(["non_reprise", "Citation retrouvée", "Le passage figure encore dans les documents du candidat. La dernière extraction n’a pas identifié la proposition séparément."]);
  } else if (p.badge === "non_reprise" && p.citation_presente === false) {
    lignes.push(["non_reprise", "Citation à vérifier", "Le passage exact n’a pas été retrouvé dans les documents disponibles. Ce résultat ne permet pas de conclure à un retrait."]);
  } else if (badge && (p.badge !== "non_relue" || ditNonRelue(p))) lignes.push([p.badge, ...badge]);
  if (val) lignes.push(["validee", ...validationEnregistree(val, p.badge === "non_relue")]);
  else if (resumeRelu(p)) lignes.push(["", ...resumeValide(p.dv)]);
  else if (!badge && !p.revision) lignes.push(lectureDe(p).methode?.startsWith("q3-") && lectureDe(p).m?.length ? ["non_relue", ...STATUTS.non_relue] : ["", ...SANS_BADGE]);
  for (const [cls, mot, texte] of lignes) {
    const humain = cls === "validee" || resumeRelu(p) && !cls;
    const court = cls === "validee" ? "Validation humaine enregistrée" : humain ? "Résumé validé" : cls ? mot : "Aucune relecture enregistrée";
    const icone = humain ? "relu" : cls === "non_relue" ? "analyseIA" : "nonRelu";
    etiquette(cls || (humain ? "validee" : "inconnue"), icone, court, texte);
    const d = creer("p", ("fiche-statut avec-picto " + cls).trim());
    d.append(pictoMot(icone), creer("b", "", mot + "."), " " + texte); box.append(d);
  }
}
// Un repli du détail : son titre, un aperçu en mots, puis le contenu. Ouvert, il le reste d'une fiche à l'autre.
function repliAnalyse(cle, titre, apercu, ...contenu) {
  const corps = creer("div", "fiche-repli-corps"); corps.append(...contenu);
  const d = replie("fiche|" + cle, titre, corps);
  d.classList.add("fiche-repli");
  if (apercu) d.querySelector("summary").append(" ", creer("span", "fiche-apercu", apercu));
  return d;
}
// Ce que demande la mesure, en couples nom : valeur, chacun avec son explication et ce que les modèles ont répondu à la question
// qui le produit. Une valeur inconnue est dite inconnue, jamais nulle.
function caracteristiquesDetail(box, p) {
  const t = creer("table", "vals"), apercu = [], reperes = [], place = importance(p), touche = p.v.rights_income;
  // Un repère : un pictogramme et ses mots, dans l'aperçu, et le même devant la ligne du tableau (la dernière ajoutée).
  const repere = (nom, mot) => { reperes.push([nom, mot]); t.lastChild.firstChild.prepend(pictoMot(nom)); };
  const tags = new Map((p.tags || []).map(x => [x.split(" ")[0], SIG_LIBELLES[x.split(" ")[0]] || [x.replace(/^\S+\s/, ""), ""]]));
  const avecQuestion = (aide, ...qs) => [aide, ...parasQuestion(p, qs)].filter(Boolean);
  const paras = cle => avecQuestion(tags.get(cle)[1], ...(SIG_QUESTIONS[cle] || []));
  // précision, et l'orientation générale qui peut s'y ajouter
  const precision = [], dePrecision = [];
  if (p.prec === "chiffre") { precision.push(CHIFFREE[0]); dePrecision.push(...avecQuestion(CHIFFREE[1], "chiffree")); }
  else if (p.prec) precision.push(lab(p.prec));
  if (tags.has("📢")) { if (p.prec !== "orientation_generale") precision.push(tags.get("📢")[0]); dePrecision.push(...paras("📢")); }
  if (precision.length) { apercu.push(...precision); addRow(t, ["Précision", precision.join(", ")], dePrecision); }
  if (place != null) {
    const mot = qual("importance", place).toLowerCase(); apercu.push("place " + mot);
    addRow(t, ["Place dans le programme", `${mot} (${Math.round(place)} sur 100)`], [uiOf("importance").aide].filter(Boolean));
  }
  if (touche != null) {
    const publics = tags.has("🎯") ? publicsRestreints(p) : [], mot = publics.join(" et ") || motAxe("rights_income", touche);
    addRow(t, ["Public touché", mot], publics.length ? avecQuestion(AIDE_RESTREINT, "portee") : tags.has("🎯") ? paras("🎯") : [uiOf("rights_income").aide]);
    repere("public", `public : ${mot}`);
  } else if (tags.has("🎯")) { apercu.push(tags.get("🎯")[0]); addRow(t, ["Public touché", "très restreint"], paras("🎯")); }
  else if ( p.meth.rights_income === "questionnaire-q2") addRow(t, ["Public touché", SANS_PUBLIC],
    ["Le nombre de personnes touchées n’est estimé que pour une mesure qui s’adresse directement à des ménages, à des entreprises ou à l’environnement. Cela ne veut pas dire qu’elle ne touche personne."]);
  // Horizon : retiré du questionnaire (décision du 2026-11-06), toujours vide en q2 ; la ligne n'apparaît que s'il est renseigné.
  const texte = p.cat.legal_instrument;
  addRow(t, ["Instrument juridique", lab(texte)], tags.has("🦄") ? paras("🦄") : texte != null ? parasQuestion(p, ["instrument"]) : []);
  if (texte && texte !== "non_identifiable") repere("juridique", lab(texte));
  if (tags.has("🦄") && !["revision_constitutionnelle", "traite_europeen_ou_international"].includes(texte)) apercu.push(tags.get("🦄")[0]);  // sinon déjà dit
  if (p.cat.horizon != null) addRow(t, ["Horizon (indicatif)", lab(p.cat.horizon)]);
  // Ordre de grandeur estimé : jamais un montant publié, jamais additionné (inconnu ≠ zéro).
  const budget = p.v.budget_net_bn_year != null ? `publié : ${String(p.v.budget_net_bn_year).replace(".", ",")} Md€/an` : "non chiffré";
  const est = p.cat.cost_estimate != null ? ` · estimé : ${COST_LABELS[p.cat.cost_estimate] || lab(p.cat.cost_estimate)}` : "";
  if (tags.has("💸")) apercu.push(tags.get("💸")[0]);
  addRow(t, ["Budget (indicatif)", budget + est], tags.has("💸") ? paras("💸") : p.cat.cost_estimate != null ? parasQuestion(p, ["cout"]) : []);
  if (p.cat.financement != null) {
    const [mot, aide] = FINANCEMENT[p.cat.financement] || [];
    addRow(t, ["Financement", FIN_LABELS[p.cat.financement] || lab(p.cat.financement)], avecQuestion(aide, "financement", "cout"));
    if (mot) repere("financement", mot);
  }
  lignesProfil(t, p);
  for (const [cle, [mot]] of tags) if (!["📢", "🦄", "💸", "🎯"].includes(cle)) { apercu.push(mot); addRow(t, ["Repère", mot], paras(cle)); }
  if (p.sel === "theme_complet") addRow(t, ["Sélection", "hors des 8 premières"],
    ["Elle n’est pas parmi les 8 propositions les plus importantes de son thème chez ce candidat, les seules comptées dans les positions avec le réglage « 8 par thème et candidat »."]);
  const repli = repliAnalyse("caracteristiques", "Caractéristiques de la mesure", apercu.join(" · "), t);
  if (reperes.length) {
    const l = creer("span", "fiche-apercu fiche-reperes");
    for (const [nom, mot] of reperes) { const s = creer("span"); s.append(pictoMot(nom), mot); l.append(s, " "); }
    repli.querySelector("summary").insertBefore(l, repli.querySelector(".fiche-apercu"));
  }
  box.append(repli);
}
// Les axes de la proposition : ceux de la vue (ici), les autres, et ceux où elle n'a pas de note.
function axesProposition(p, actifs) {
  const dis = new Set((p.rev && p.rev.dis) || []), ici = document.createDocumentFragment(), autres = document.createDocumentFragment(), vides = [], mots = [], programme = programmeDe(p.c);
  for (const k of tousLesAxes(actifs)) {
    const val = AXES[k].get(p);
    if (val == null) { sansNote(actifs.includes(k) ? ici : autres, k, vides, p); continue; }
    const meth = p.meth[k];
    const badge = document.createElement("span");
    badge.className = "badge" + (dis.has(k) ? " dis" : meth === "revision" || meth === "relecture" ? " rev" : "");
    badge.textContent = dis.has(k) ? "lectures divergentes" : meth in METH ? METH[meth] : meth || "";
    // Le score de revenu combine deux lectures. La confiance d’un seul lecteur ne le décrit pas.
    const accordRevenu = revenusDeux() && AXES_REVENU.includes(k);
    const conf = accordRevenu || p.conf[k] == null ? "" : confianceEl(p.conf[k]);
    const jev = p.rev && p.rev.jev && k in p.rev.jev ? p.rev.jev[k] : null;
    const expl = (p.expl || {})[k];
    const tip = { title: AXES[k].label, rows: [{ k, v: val }],
      foot: accordRevenu ? regleRevenu(k) : (expl ? `Lecture : ${expl}. ` : "") + (p.conf[k] != null ? `Confiance déclarée par le modèle : ${confWord(p.conf[k])} (${p.conf[k].toFixed(2).replace(".", ",")}).` : aideAxe(k)) };
    // Méthode courante (questionnaire) : pas de pastille du tout (une pastille vide laissait un petit trait à côté de la confiance).
    const zone = actifs.includes(k) ? ici : autres;
    zone.append(slider(k, { value: val, jev, meta: badge.textContent ? [badge, conf] : [conf], tip, p, programme }));
    if (jev != null) zone.append(creer("div", "muted", "Anneau gris : note de première lecture."));
    if (zone === autres) mots.push(`${uiOf(k).title} : ${motAxe(k, val)}`);
  }
  return { ici, autres, vides, mots };
}
function autresAxesDetail(box, p, { autres, vides, mots }) {
  if (!autres.childNodes.length && !vides.length) return;
  const corps = creer("div"); corps.append(autres);
  axesSansNote(corps, vides, p);
  box.append(repliAnalyse("axes", "Autres axes", mots.join(" · ") || "aucune note", corps));
}
// Comment elle a été lue. L'accord des modèles n'est ni une relecture humaine, ni un avis sur le classement par sujet.
function lectureDetail(box, p) {
  const l = lectureDe(p), [etat, texte] = bilanLecture(l), corps = creer("div", "fiche-repli-corps");
  const d = replie("lecture|" + p.id, "", corps), resume = d.querySelector("summary");
  d.classList.add("fiche-lecture");
  const etiquette = (classe, icone, libelle, aide) => {
    const repere = creer("span", "lecture-label " + classe);
    repere.append(pictoMot(icone), libelle);
    // Le même contenu est lisible en ouvrant le repli, au clavier comme au doigt.
    if (aide) {
      repere.addEventListener("pointerenter", e => {
        if (e.pointerType === "mouse" && !d.open) showTip(e.clientX, e.clientY, { title: libelle, paras: [aide], ancre: repere, gauche: true });
      });
      repere.addEventListener("pointerleave", leaveTip);
    }
    resume.append(repere);
  };
  const aide = etat === "accord" ? "Les deux modèles ont donné les mêmes réponses aux questions décisives. Ils peuvent se tromper tous les deux."
    : etat === "arbitrage" ? "Les modèles ont divergé. Un troisième modèle les a départagés." : "";
  etiquette(etat, etat === "accord" ? "accord" : etat === "arbitrage" ? "arbitrage" : "aide", texte, aide);
  statutDetail(corps, p, etiquette);
  if (l.sig?.length || l.rel?.includes("confiance_basse")) etiquette("attention", "doute", "À vérifier", "Au moins une réponse reste incertaine.");
  if (l.corrections?.length) etiquette("validee", "relu", "Correction humaine", "Une personne a corrigé certaines réponses.");
  if (l.m?.length) corps.append(creer("b", "", "Lecture par les modèles"));
  for (const t of [...parasLecture(p), ...parasStatut(p)]) corps.append(creer("p", "", t));
  for (const [nom, note] of [["seconde lecture", p.rev?.note], ["relecture ciblée", p.rel?.note]])
    if (note) corps.append(creer("p", "note", `Note d’audit (${nom}) « ${maskText(note)}${note.length >= 219 ? "…" : ""} »`));
  resume.addEventListener("click", hideTip);
  box.append(d);
}
// Autres passages du même candidat comptés avec cette proposition : la même mesure ailleurs, ou une partie de celle-ci.
function rattacheesDetail(box, p) {
  const toutes = RATTACHEES.get(p.id) || [];
  if (!toutes.length) return;
  const d = creer("details", "report rattachees");
  d.append(creer("summary", "", `Autres passages de ses documents (${toutes.length})`));
  for (const [titre, liste] of [["La même mesure", toutes.filter(q => q.ro === "reprise")], ["Comprises dans cette mesure", toutes.filter(q => q.ro !== "reprise")]]) {
    if (!liste.length) continue;
    const ul = creer("ul");
    for (const q of liste) {
      const li = creer("li"); li.append(creer("b", "", maskText(q.title) || q.id));
      if (q.quote) li.append(creer("blockquote", "", `« ${maskText(citationDe(q))} »`));
      const src = creer("div", "fiche-source"), ou = (q.src || "Document source") + (q.page ? ", " + pagesDe(q) : "");
      if (state.masked) src.append("Source masquée.");
      else src.append(titreSource(q, ou));
      if (!state.masked && dateFr(q.date)) src.append(", " + dateFr(q.date));
      src.append(...suiteSource(q));
      li.append(src); ul.append(li);
    }
    d.append(creer("h5", "", titre), ul);
  }
  d.append(creer("p", "muted", "Comptées une seule fois, avec cette proposition."));
  box.append(d);
}
// Le même sujet chez d'autres candidats (p.px, calculé à l'export par le sens) : un par candidat, le plus proche d'abord.
let PAR_ID = null;
function voisinsDetail(box, p) {
  const sujet = p.st && sujets().get(p.st);
  if (sujet) return voisinsSujet(box, p, sujet);  // proposition classée : sa réponse et les autres du sujet (reponses.js)
  if (state.affichage === "sujet") { const r = creer("div", "sj-actions"); r.append(versAxes()); box.append(r); }
  if (!PAR_ID) PAR_ID = new Map(D.proposals.map(q => [q.id, q]));
  const proches = (p.px || []).map(id => PAR_ID.get(id)).filter(Boolean);
  if (!proches.length) return;
  const wrap = document.createElement("div"); wrap.className = "axlist voisins-props";
  const h = creer("h4", "fiche-groupe", "Le même sujet chez d’autres candidats");
  const ul = document.createElement("ul");
  for (const q of proches) {
    const li = document.createElement("li"), b = document.createElement("button"); b.type = "button";
    const qui = document.createElement("span"); qui.className = "vp-qui"; qui.append(etoileEl(q.c), candName(q.c));
    const t = document.createElement("span"); t.textContent = maskText(q.title) || q.id;
    b.append(qui, t);
    b.addEventListener("click", () => goToProp({ key: q.c + "|" + q.t }, q));
    designe(b, "p:" + q.id, "c:" + q.c);
    li.append(b); ul.append(li);
  }
  const n = document.createElement("div"); n.className = "muted"; n.textContent = "Rapprochement automatique par le sens : le même sujet, pas forcément le même avis.";
  wrap.append(h, ul, n); box.append(wrap);
}
// ---------- Signaler une erreur sur une proposition (relu au tableau de bord, onglet Signalements) ----------
const SIG_CATEGORIES = { extraction: "Extraction : la proposition elle-même", annotation: "Notation : une position ou une valeur", autre: "Autre" };
const SIG_EXTRACTION = { absente: "Absente du document, ou citation introuvable", deformee: "Mal résumée ou déformée",
  pas_une_proposition: "Pas une proposition (constat, slogan, rappel)", theme: "Mauvais thème", candidat: "Mauvais candidat ou mauvaise source",
  doublon: "Doublon d’une autre proposition" };
const SIG_AUTRES_VALEURS = { importance: "Importance", precision: "Précision", instrument: "Instrument juridique", cout: "Budget" };
let SIG_OUVERT = null, SIG_BROUILLON = null;
const SIG_ENVOYES = new Set();
const signalementsOuverts = () => SIG_OUVERT || (SIG_OUVERT = fetch("/api/contributions", { cache: "no-store" })
  .then(r => r.ok ? r.json() : null).then(j => !!(j && j.signalements)).catch(() => false));
function sigDetails(cat) {
  if (cat === "extraction") return SIG_EXTRACTION;
  if (cat === "annotation") return { ...Object.fromEntries(DIM_ROWS.filter(k => AXES[k]).map(k => [k, `Position : ${uiOf(k).title}`])), ...SIG_AUTRES_VALEURS };
  return null;
}
function signalerDetail(box, p) {
  const d = document.createElement("details"); d.className = "report";
  const sm = document.createElement("summary"); sm.textContent = "Signaler une erreur"; d.append(sm);
  if (SIG_ENVOYES.has(p.id)) {
    const ok = document.createElement("p"); ok.className = "muted"; ok.textContent = "Merci, votre signalement a été envoyé. Il sera relu à la main.";
    d.append(ok); box.append(d); return;
  }
  const f = document.createElement("form"); f.noValidate = true;
  f.innerHTML = `<fieldset><legend>Type d’erreur</legend>${Object.entries(SIG_CATEGORIES).map(([k, v]) =>
      `<label><input type="radio" name="categorie" value="${k}"> ${escHtml(v)}</label>`).join("")}</fieldset>
    <label class="field hidden" data-r="detail">Précision (facultatif)<select name="detail"></select></label>
    <label class="field">Ce qui est faux, et pourquoi (obligatoire)<textarea name="motif" maxlength="1500" placeholder="ex. le document dit l’inverse, page 12 : « … »"></textarea></label>
    <span class="compte" aria-hidden="true"></span>
    <label class="hp" aria-hidden="true">Site web<input name="site_web" tabindex="-1" autocomplete="off"></label>
    <div class="actions"><button type="submit" class="primary">Envoyer</button><span class="msg" role="status" aria-live="polite"></span></div>
    <p class="muted">Sans nom ni adresse électronique. Relu à la main : la proposition ne change qu’après correction par un relecteur.</p>`;
  d.append(f); box.append(d);
  const q = sel => f.querySelector(sel), msg = (t, g = "") => { const m = q(".msg"); m.textContent = t; m.className = "msg " + g; };
  const detailSel = q("[name=detail]"), motif = q("[name=motif]");
  const majDetails = () => {
    const cat = (q("[name=categorie]:checked") || {}).value, opts = sigDetails(cat);
    q("[data-r=detail]").classList.toggle("hidden", !opts);
    const garde = detailSel.value;
    detailSel.innerHTML = opts ? `<option value="">—</option>` + Object.entries(opts).map(([k, v]) => `<option value="${k}">${escHtml(v)}</option>`).join("") : "";
    if (opts && garde in opts) detailSel.value = garde;
  };
  const compte = () => { q(".compte").textContent = `${motif.value.trim().length} / 1500`; };
  const garder = () => { SIG_BROUILLON = { uid: p.id, open: d.open, cat: (q("[name=categorie]:checked") || {}).value, detail: detailSel.value, motif: motif.value }; };
  if (SIG_BROUILLON && SIG_BROUILLON.uid === p.id) {  // la fiche a été redessinée : on garde la saisie en cours
    const b = SIG_BROUILLON;
    if (b.cat) q(`[name=categorie][value=${b.cat}]`).checked = true;
    majDetails(); detailSel.value = b.detail || ""; motif.value = b.motif || ""; d.open = b.open;
  }
  compte();
  f.addEventListener("change", e => { if (e.target.name === "categorie") majDetails(); garder(); });
  f.addEventListener("input", () => { compte(); garder(); });
  d.addEventListener("toggle", () => {
    garder();
    if (d.open) signalementsOuverts().then(ouvert => {
      if (ouvert) return;
      f.querySelectorAll("input, select, textarea, button").forEach(x => { x.disabled = true; });
      msg("Le signalement n’est pas ouvert ici : page consultée hors du serveur de la constellation, ou contributions fermées.", "warn");
    });
  });
  f.addEventListener("submit", async ev => {
    ev.preventDefault();
    const cat = (q("[name=categorie]:checked") || {}).value, texte = motif.value.trim();
    if (!cat) { msg("Choisissez le type d’erreur.", "err"); return; }
    if (texte.length < 10) { msg("Expliquez l’erreur en quelques mots (10 caractères au moins).", "err"); motif.focus(); return; }
    const corps = { uid: p.id, categorie: cat, motif: texte, ...(detailSel.value ? { detail: detailSel.value } : {}),
      ...(q("[name=site_web]").value ? { site_web: q("[name=site_web]").value } : {}) };
    const bouton = q("button[type=submit]"); bouton.disabled = true; msg("Envoi…");
    try {
      const j = await envoyerContribution("/api/signalement", corps);
      SIG_ENVOYES.add(p.id); SIG_BROUILLON = null;
      f.replaceWith(Object.assign(document.createElement("p"), { className: "msg ok", textContent: `Merci ! Signalement enregistré${j.id ? ` (${j.id})` : ""}. Il sera relu à la main.` }));
    } catch (e) {
      msg(e.message === "Failed to fetch" ? "Envoi impossible : le serveur ne répond pas." : e.message, "err");
      bouton.disabled = false;
    }
  });
}
const VOTE_POS = { pour: "pour", contre: "contre", abstention: "abstention", non_votant: "non-votant", absent: "absent" };
const VOTE_REL = { conforme: "reprend la proposition", partielle: "la reprend en partie", contraire: "va à l’encontre de la proposition" };
const VOTE_PORTEE = { mesure: "vote sur la mesure", article: "article", amendement: "amendement", texte_compose: "texte composite" };
// Votes de l'Assemblée reliés à la main à cette proposition (tableau de bord, onglet Votes). Affichés, jamais déduits.
function votesDetail(box, p) {
  const wrap = document.createElement("div"); wrap.className = "votes";
  const h = creer("h4", "fiche-groupe"); h.textContent = p.votes.length > 1 ? `Votes à l’Assemblée (${p.votes.length})` : "Vote à l’Assemblée"; wrap.append(h);
  for (const v of p.votes) {
    const row = document.createElement("div"); row.className = "vote";
    const l1 = document.createElement("div");
    const pos = document.createElement("span"); pos.className = "pos"; pos.textContent = VOTE_POS[v.p] || v.p; l1.append(pos);
    let tail = ` · ${v.d || ""}`;
    if (v.dl) tail += " · par délégation (position du délégant)";
    if (v.mp) tail += ` · mise au point après le scrutin : ${VOTE_POS[v.mp] || v.mp}`;
    l1.append(tail);
    const l2 = document.createElement("div");
    if (v.u) { const a = document.createElement("a"); a.href = v.u; a.target = "_blank"; a.rel = "noopener"; a.textContent = v.t || "Scrutin"; l2.append(a); } else l2.textContent = v.t || "";
    const l3 = document.createElement("div"); l3.className = "muted";
    l3.textContent = `Le texte voté ${VOTE_REL[v.r] || v.r} · portée : ${VOTE_PORTEE[v.po] || v.po}${v.g ? ` · groupe ${v.g} : ${VOTE_POS[v.gp] || v.gp || "?"}` : ""}`;
    row.append(l1, l2, l3); wrap.append(row);
  }
  const n = document.createElement("div"); n.className = "muted";
  n.textContent = "Liens validés à la main, source : open data de l’Assemblée nationale. Le vote du groupe n’est donné que pour le contexte. Ces votes n’entrent pas dans l’importance ni dans les positions.";
  wrap.append(n); box.append(wrap);
}

// ---------- Non évalué ----------
let UNRATED_OUVERT = false;  // carte « Non placé sur ces axes » : repliée tant que le lecteur ne l'ouvre pas (ouverte avec un thème)
function renderUnrated(stars = LAST_STARS) {
  const cadre = $("unrated"); cadre.replaceChildren();
  const zoomStar = state.zoom && stars.find(s => s.key === state.zoom);
  const box = document.createElement("details"); box.open = UNRATED_OUVERT || !!zoomStar;
  const sum = document.createElement("summary"), h = document.createElement("h2");
  sum.append(h); box.append(sum); cadre.append(box);
  box.addEventListener("toggle", () => { if (!zoomStar) UNRATED_OUVERT = box.open; });
  if (zoomStar || themeCommun()) {
    const props = zoomStar ? zoomStar.props : stars.flatMap(s => s.props);
    const vx = p => AXES[state.x].get(p), vy = p => AXES[state.y].get(p);
    const marge = props.filter(p => (vx(p) == null) !== (vy(p) == null)).length;
    const miss = props.filter(p => vx(p) == null && vy(p) == null);
    h.textContent = `Propositions hors carte (${miss.length})`;
    const p = document.createElement("div");
    p.textContent = (marge ? `En marge : ${nbProps(marge)} avec une seule note. ` : "")
      + (miss.length ? "Sans note sur les deux axes :" : "Toutes les propositions sont placées.");
    box.append(p);
    if (miss.length) {
      const ul = document.createElement("ul");
      for (const q of miss) {
        const li = document.createElement("li"); const b = document.createElement("button"); b.className = "linkbtn";
        const titre = maskText(q.title) || q.id;
        b.textContent = zoomStar ? titre : candShort(q.c) + " · " + titre;
        b.addEventListener("click", () => goToProp(zoomStar || { key: q.c + "|" + q.t }, q));
        li.append(b); ul.append(li);
      }
      box.append(ul);
    }
    return;
  }
  const enMarge = stars.filter(railOf).length;
  const missing = stars.filter(s => !s.sx && !s.sy);
  h.textContent = `Pastilles hors carte (${missing.length})`;
  const p = document.createElement("div");
  p.textContent = (enMarge ? `En marge : ${enMarge} pastille${enMarge > 1 ? "s" : ""} avec une seule note. ` : "")
    + (missing.length ? "Sans note sur les deux axes :" : "Toutes les pastilles sont placées.");
  box.append(p);
  if (missing.length) {
    const ul = document.createElement("ul");
    for (const s of missing.sort((a, b) => candName(a.c).localeCompare(candName(b.c), "fr"))) {
      // le candidat ouvre sa fiche, le thème la fiche de l'étoile (absente du graphique, elle n'a pas de place où zoomer)
      const li = document.createElement("li");
      const bc = document.createElement("button"); bc.type = "button"; bc.className = "linkbtn"; bc.textContent = candShort(s.c);
      bc.title = "Ouvrir la fiche du candidat"; bc.addEventListener("click", () => selectCand(s.c));
      const bt = document.createElement("button"); bt.type = "button"; bt.className = "linkbtn"; bt.append(pictoEl(s.t, candColor(s.c)), `${themeName(s.t)} (${s.n})`);
      bt.title = "Voir ses propositions sur ce thème";
      bt.addEventListener("click", () => { state.selected = { star: s.key }; state.listAxis = null; renderDetail(); markSelectedCand(); revealDetail(); });
      li.append(bc, " · ", bt); ul.append(li);
    }
    box.append(ul);
  }
}
