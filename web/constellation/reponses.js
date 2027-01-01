"use strict";
// ---------- Qui répond quoi : l'affichage « Sujet » (sans axes) et le rapprochement des réponses ----------
// Pour certains sujets, l'export porte des questions à réponses fermées (sujet.q) et, sur chaque proposition lue,
// un code par question (p.rp) : une option, « X » (autre aspect) ou « N » (ne tranche pas). Les codes viennent d'un modèle,
// non vérifiés. Une proposition sans p.rp n'a pas été lue : ne pas dire qu'elle ne répond pas.
const questionsDe = st => (st && sujets().get(st)?.q) || null;
const sujetsAvecQuestion = () => {
  const ordre = D.themes.map(t => t.id);
  return [...sujets().values()].filter(s => s.q && s.page).sort((a, b) => ordre.indexOf(a.t) - ordre.indexOf(b.t));
};
// Sans clé (carte ou recherche), un signe unique n'est possible que si les rapprochements concordent.
function relation(p, q, cle) {
  const qs = questionsDe(p.st);
  if (!qs || p.st !== q?.st) return null;
  const vus = new Set();
  qs.forEach((Q, i) => {
    if (cle != null && cle !== (Q.cle || String(i + 1))) return;
    const x = p.rp?.[i], y = q.rp?.[i];
    if (!(x in Q.options) || !(y in Q.options)) return;
    const camps = Q.camps || [], cx = camps.findIndex(c => c.includes(x)), cy = camps.findIndex(c => c.includes(y));
    if (x === y) vus.add(cx >= 0 && camps.length >= 2 ? "meme" : "categorie");
    else vus.add(cx >= 0 && cy >= 0 && cx !== cy ? "oppose" : "autre");
  });
  return vus.size > 1 ? "mixte" : [...vus][0] || "sans";
}
// Une réponse est une catégorie écrite pour le sujet, parfois large (« … ou … ») : la partager n'est pas proposer la même mesure.
const RELATIONS = [["meme", "Même catégorie de réponse", "="], ["oppose", "Catégorie de réponse opposée", "≠"], ["categorie", "Même catégorie descriptive", "≈"], ["autre", "Autre catégorie", "·"]];
const comparable = p => (questionsDe(p.st) || []).some((Q, i) => Q.camps?.length >= 2 && Q.camps.some(c => c.includes(p.rp?.[i])));
const repondA = p => (questionsDe(p.st) || []).map((Q, i) => [Q, Q.options[p.rp?.[i]]]).filter(x => x[1]);
const texteCamps = Q => Q.camps.map(c => c.filter(k => Q.options[k]).map(k => "« " + Q.options[k].toLowerCase() + " »").join(" ou ")).join(" contre ");
// `perimetre` : dans une fiche, ce que le classement couvre.
function noteCodage(perimetre) {
  const p = creer("p", "muted sj-codage", (perimetre ? perimetre + " Automatique" : "Classement automatique") + ", non vérifié par une personne. "), a = creer("a", "", "Comprendre ce classement");
  a.href = "#methode-reponses"; p.append(a); return p;
}

// ---------- la vue « Sujet » ----------
let FILTRE_SUJET = "";
function ligneReponse(p) {
  const li = ligneProp(p), b = li.firstChild;
  b.dataset.id = p.id; b.title = maskText(p.title) || "";
  return li;
}
function candidatDans(c, liste, cle) {
  const g = partie(creer("div", "sj-rep"), "c:" + c), h = creer("div", "sj-qui");
  g.style.setProperty("--cand", candColor(c));
  const nom = designe(bouton("", () => selectCand(c), "sj-candidat"), "c:" + c);
  nom.dataset.c = c;
  nom.append(etoileEl(c), nomCourtListe(c)); nom.title = `Fiche de ${candName(c)}`; h.append(nom);
  const ul = creer("ul"); ul.append(ligneReponse(liste[0]));
  g.append(h, ul);
  if (liste.length > 1) {
    if (liste.slice(1).some(p => p.id === state.selected?.prop)) DEPLIES.add(cle);
    const plus = bouton("", () => {
      if (DEPLIES.has(cle)) DEPLIES.delete(cle); else DEPLIES.add(cle);
      deplier(); marquerReponses();
    }, "sj-suite");
    const deplier = () => {
      const ouvert = DEPLIES.has(cle);
      plus.textContent = ouvert ? "−" : `+${liste.length - 1}`;
      plus.title = ouvert ? "Replier" : `Voir les ${nbProps(liste.length)}`;
      plus.setAttribute("aria-label", `${plus.title} · ${candName(c)}`);
      plus.setAttribute("aria-expanded", String(ouvert));
      if (ouvert) for (const p of liste.slice(1)) ul.append(ligneReponse(p));
      else while (ul.children.length > 1) ul.lastChild.remove();
    };
    h.append(plus); deplier();
  }
  return g;
}
function colonnesDe(props, cle) {
  const grille = creer("div", "sj-colonnes nv-liste");
  for (const [c, liste] of parCandidat(props)) grille.append(candidatDans(c, liste, cle + "|" + c));
  return grille;
}
// Les candidats qui comptent dans les absences : ceux choisis, sinon tous ceux en lice.
const attendus = () => (choisisCands().length ? choisisCands() : candidatsEnLice());
function ligneAbsents(titre, liste) {
  const p = creer("p", "sj-absents");
  p.append(creer("b", "", `${titre} (${liste.length}) : `), ...nomsDesignes([...liste].sort((a, b) => candShort(a).localeCompare(candShort(b), "fr"))), ".");
  return p;
}
// Des noms dans une phrase : chacun se survole, et ressort quand on survole son candidat ailleurs.
function nomsDesignes(liste, nom = candShort) {
  return liste.flatMap((c, i) => [i ? ", " : "", designe(creer("span", "nom-cand", nom(c)), "c:" + c)]).filter(Boolean);
}
function replie(cle, titre, contenu) {
  const d = creer("details", "sj-reste");
  d.open = DEPLIES.has(cle);
  d.addEventListener("toggle", () => { d.open ? DEPLIES.add(cle) : DEPLIES.delete(cle); });
  d.append(creer("summary", "", titre), contenu);
  return d;
}
function blocQuestion(st, Q, i, vus) {
  const bloc = partie(creer("section", "sj-question"), "s:" + st, "t:" + sujets().get(st).t), grille = creer("div", "sj-colonnes");
  bloc.dataset.q = Q.cle || String(i + 1);  // « question= » de l'adresse (allerQuestion)
  const titre = creer("h3", "", Q.question);
  if (state.sujets.length > 1) titre.prepend(creer("span", "sj-rappel", sujets().get(st).label));
  bloc.append(titre);
  const options = [...Q.echelle, ...Q.hors];
  grille.dataset.nombre = options.length;
  const parReponse = new Map();
  for (const p of vus) { const k = p.rp?.[i]; if (k in Q.options) (parReponse.get(k) || parReponse.set(k, []).get(k)).push(p); }
  for (const cle of options) {
    const col = creer("div", "sj-colonne" + (Q.hors.includes(cle) ? " hors" : "")), par = parCandidat(parReponse.get(cle) || []);
    const tete = creer("div", "sj-col-tete");
    tete.append(creer("h4", "", Q.options[cle]), creer("div", "sj-combien muted", par.size ? `${par.size} candidat${par.size > 1 ? "s" : ""}` : "Aucun candidat"));
    const listeCol = creer("div");
    for (const [c, liste] of par) listeCol.append(candidatDans(c, liste, `r|${st}|${i}|${cle}|${c}`));
    col.append(tete, listeCol);
    grille.append(col);
  }
  bloc.append(grille);
  // les trous : des silences à ne pas confondre (réponse illisible dans l'extrait, autre aspect du sujet, proposition pas encore
  // lue, aucune proposition)
  const ont = new Set([...parReponse.values()].flat().map(p => p.c));
  const lus = new Set(vus.filter(p => p.rp).map(p => p.c)), parlent = new Set(vus.map(p => p.c));
  const indeterminees = vus.filter(p => p.rp?.[i] === "N"), touchent = new Set(indeterminees.map(p => p.c));
  const absents = attendus().filter(c => !ont.has(c));
  const absences = creer("div");
  for (const [titre, liste] of [["Extrait ambigu", absents.filter(c => touchent.has(c))],
    ["Autre aspect du sujet", absents.filter(c => lus.has(c) && !touchent.has(c))],
    ["Propositions pas encore lues", absents.filter(c => !lus.has(c) && parlent.has(c))],
    ["Aucune proposition dans cette sélection", absents.filter(c => !parlent.has(c))]]) {
    if (liste.length) absences.append(ligneAbsents(titre, liste));
  }
  if (absents.length > 3) bloc.append(replie(`absents|${st}|${i}`, `${absents.length} candidats sans réponse classée`, absences));
  else bloc.append(...absences.childNodes);
  const ailleurs = vus.filter(p => p.rp && !(p.rp[i] in Q.options) && p.rp[i] !== "N"), nonLues = vus.filter(p => !p.rp);
  if (nonLues.some(p => p.id === state.selected?.prop)) DEPLIES.add(`n|${st}`);
  for (const [cle, titre, liste] of [["d", "avec un extrait ambigu", indeterminees], ["a", "sur un autre aspect du sujet", ailleurs]]) {
    if (!liste.length) continue;
    if (liste.some(p => p.id === state.selected?.prop)) DEPLIES.add(`${cle}|${st}|${i}`);
    bloc.append(replie(`${cle}|${st}|${i}`, `${nbProps(liste.length)} ${titre}`, colonnesDe(liste, `x${cle}|${st}|${i}`)));
  }
  if (nonLues.length && i === 0) bloc.append(replie(`n|${st}`, `${nbProps(nonLues.length)} en attente de lecture`, colonnesDe(nonLues, `y|${st}`)));
  return bloc;
}
// Aucun sujet choisi : la liste des sujets, ceux qui ont une question d'abord.
function ecranSujets(box) {
  const entete = creer("div", "sj-tete nv-tete");
  const themesChoisis = choisisThemes(), theme = themesChoisis.length === 1 && themesChoisis[0];
  const titre = creer("h2", "nv-titre", theme ? themeFull(theme) : "Explorer par sujet");
  if (theme) partie(titre, "t:" + theme).prepend(motNiveau("Thème"), themeEl(theme));
  entete.append(titre);
  const champ = creer("input", "sj-cherche nv-cherche"); champ.type = "search"; champ.value = FILTRE_SUJET;
  champ.placeholder = "Filtrer les sujets : loyers, école, retraite…"; champ.setAttribute("aria-label", "Filtrer les sujets");
  entete.append(champ);
  const vus = visibleProps(), compte = new Map();
  for (const p of vus) if (p.st) {
    if (!compte.has(p.st)) compte.set(p.st, { n: 0, c: new Set() });
    const ici = compte.get(p.st); ici.n++; ici.c.add(p.c);
  }
  const zone = creer("div");
  const dessiner = () => {
    const cherche = foldText(FILTRE_SUJET.trim()), liste = [...sujets().values()].filter(s => s.page && compte.has(s.id) && !state.hiddenThemes.has(s.t)
      && foldText(`${s.label} ${themeName(s.t)}`).includes(cherche));
    zone.replaceChildren();
    const prets = (cherche || theme) ? liste : sujetsAvecQuestion().filter(s => liste.includes(s));
    if (prets.length) {
      const titre = creer("h3", "nv-sous", cherche ? `Résultats (${prets.length})` : theme ? `Ses sujets (${prets.length})` : `Réponses par candidat (${prets.length} sujets)`);
      titre.append(creer("small", "", "Dans le rond, le nombre de propositions.")); zone.append(titre);
      const grille = creer("div", "nv-sujets");
      for (const s of prets) {
        const n = compte.get(s.id)?.n || 0, nc = compte.get(s.id)?.c.size || 0;
        const b = bouton("", () => choisirSujets([s.id]), "nv-sujet");
        b.dataset.sujet = s.id; designe(b, "s:" + s.id, "t:" + s.t);
        b.append(sujetEl(s.id, n), creer("b", "", s.label), creer("span", "muted", `${nc} candidat${nc > 1 ? "s" : ""}`)); b.title = nbProps(n);
        b.setAttribute("aria-label", `${s.label}, ${themeName(s.t)} : ${nbProps(n)}, ${nc} candidat${nc > 1 ? "s" : ""}`);
        if (!theme) { const de = creer("span", "nv-de"); de.append(pictoEl(s.t), themeName(s.t)); b.prepend(de); }
        grille.append(b);
      }
      zone.append(grille);
    }
    if (!liste.length) zone.append(creer("p", "muted", "Aucun sujet trouvé. Essayez un autre terme ou élargissez les filtres."));
    if (cherche || theme || !liste.length) return;
    zone.append(creer("h3", "nv-sous", `Tous les sujets par thème (${liste.length})`));
    const themes = creer("div", "nv-themes");
    for (const t of D.themes) {
      const ici = liste.filter(s => s.t === t.id);
      if (!ici.length) continue;
      const b = designe(bouton("", () => allerTheme(t.id), "nv-theme"), "t:" + t.id);
      b.append(themeEl(t.id), creer("b", "", t.label), creer("span", "muted", `${ici.length} sujet${ici.length > 1 ? "s" : ""}`));
      themes.append(b);
    }
    zone.append(themes);
  };
  champ.addEventListener("input", () => { FILTRE_SUJET = champ.value; dessiner(); });
  dessiner(); box.append(entete, zone);
}
// Sujet sans question : les propositions de chacun, et qui n'en a pas.
function listeSansQuestion(box, id) {
  const vus = visibleProps().filter(p => p.st === id), par = new Set(vus.map(p => p.c));
  box.append(creer("p", "muted sj-emploi", "Pas de question commune pour ce sujet. Ouvrez une proposition pour lire sa source."));
  box.append(colonnesDe(vus, `n|${id}`));
  const absents = attendus().filter(c => !par.has(c));
  if (absents.length) box.append(ligneAbsents("Aucune proposition dans cette sélection", absents));
}
// Une recherche en cours, sans carte : ce qu'elle trouve, candidat par candidat, et les sujets concernés.
function resultatsRecherche(box) {
  const vus = visibleProps(), ou = state.sujets.length ? ` dans « ${nomSujets(state.sujets)} »` : "";
  const tete = creer("div", "sj-tete nv-tete"), actions = creer("div", "sj-actions");
  const masques = sensActif() && !vus.length && SENS.scores.size > 0;
  const titre = !vus.length && SENS_ATTENTE ? "Recherche en cours" : masques ? "Résultats masqués" : vus.length ? "Résultats" : "Aucun résultat";
  tete.append(creer("h2", "nv-titre", titre + ` pour « ${state.search} »` + ou));
  actions.append(bouton("Effacer la recherche", () => { effacerRecherche(); render(); }));
  if (state.sujets.length) actions.append(bouton("Chercher dans tous les sujets", () => choisirSujets([])));
  if (!vus.length && SENS_ATTENTE) { box.append(tete, actions); return; }
  if (masques) {
    box.append(tete, creer("p", "muted sj-emploi", "Les filtres actuels masquent toutes les propositions trouvées."), actions);
    return;
  }
  box.append(tete, creer("p", "muted sj-emploi", sensActif() && SENS.ajouts
    ? (SENS.ajouts === SENS.scores.size ? "Formulations proches." : "Vos mots d’abord, puis les formulations proches.") + " Les avis peuvent être opposés."
    : "Tous les mots recherchés figurent dans le titre ou la citation."), actions);
  const par = [...parCandidat(vus)];
  if (sensActif()) {
    const rang = p => SENS.rang.get(p.id);
    for (const [, liste] of par) liste.sort((a, b) => rang(a) - rang(b));
    par.sort((a, b) => rang(a[1][0]) - rang(b[1][0]));
  }
  const nombre = new Map(), poids = new Map();
  for (const p of vus) if (p.st && sujets().get(p.st)?.page) {
    nombre.set(p.st, (nombre.get(p.st) || 0) + 1);
    poids.set(p.st, (poids.get(p.st) || 0) + (sensActif() ? SENS.scores.get(p.id) : 1));
  }
  const proches = [...poids.keys()].sort((a, b) => poids.get(b) - poids.get(a)).filter(id => !state.sujets.includes(id)).slice(0, 8);
  if (proches.length) {
    const puces = creer("div", "nv-puces");
    for (const id of proches) { const b = designe(bouton(sujets().get(id).label, () => choisirSujets([id]), "chip"), "s:" + id); b.prepend(sujetEl(id, nombre.get(id))); puces.append(b); }
    box.append(creer("h4", "nv-sous", "Explorer les sujets associés"), puces);
  }
  if (!par.length) return;
  const grille = creer("div", "sj-colonnes nv-liste");
  for (const [c, liste] of par) grille.append(candidatDans(c, liste, `r|${state.search}|${c}`));
  box.append(creer("h4", "nv-sous", "Par candidat"), grille);
}
function dessinerReponses() {
  const box = $("reponsesView"), focus = box.contains(document.activeElement) && document.activeElement.classList.contains("nv-cherche");
  QUESTIONS_VUES?.disconnect();
  box.replaceChildren(); box.dataset.lot = state.sujets.length ? "c t s" : "t";  // liste des sujets : seul un thème en réunit plusieurs
  if (state.search.trim()) { resultatsRecherche(box); marquerReponses(); return; }
  if (!state.sujets.length) { ecranSujets(box); if (focus) box.querySelector(".nv-cherche").focus(); return; }
  bandeauChoix(box);
  for (const id of state.sujets) {
    const tete = creer("div", "sj-tete nv-tete");
    const sujet = sujets().get(id), titre = creer("h2", "nv-titre");
    partie(titre, "s:" + id).append(motNiveau("Sujet"), sujetEl(id), sujet.label);
    tete.append(titre);
    box.append(tete);
    const qs = questionsDe(id);
    if (!qs) { listeSansQuestion(box, id); continue; }
    tete.append(noteCodage());
    const vus = visibleProps().filter(p => p.st === id);
    qs.forEach((Q, i) => box.append(blocQuestion(id, Q, i, vus)));
  }
  ancrerQuestions();
  marquerReponses();
}
// Lien d'une page fixe vers l'une des questions d'un sujet (« question=<clé> », lu au chargement seulement, jamais réécrit
// dans l'adresse) : la vue « Sujet » défile jusqu'à elle, sous la barre collée.
function allerQuestion(cle) {
  if (!cle || forme() !== "sujet") return;
  const bloc = [...$("reponsesView").querySelectorAll(".sj-question")].find(b => b.dataset.q === cle);
  if (!bloc) return;
  requestAnimationFrame(() => window.scrollTo(0, bloc.getBoundingClientRect().top + window.scrollY - document.querySelector(".filters").offsetHeight - 8));
}
// La proposition ouverte est cerclée ; les autres disent leur rapport à elle.
function marquerReponses() {
  const id = state.selected?.prop, p = id && D.proposals.find(q => q.id === id);
  const candidat = state.selected?.cand || state.selected?.star?.split("|")[0];
  for (const b of $("reponsesView").querySelectorAll(".sj-candidat")) {
    b.setAttribute("aria-pressed", String(b.dataset.c === candidat));
  }
  for (const b of $("reponsesView").querySelectorAll("button[data-id]")) {
    const cle = b.closest(".sj-question")?.dataset.q;
    const rel = p && p.id !== b.dataset.id ? relation(p, D.proposals.find(x => x.id === b.dataset.id), cle) : null;
    b.classList.toggle("sel", id === b.dataset.id);
    b.setAttribute("aria-pressed", String(id === b.dataset.id));
    for (const [r] of RELATIONS) b.classList.toggle("rel-" + r, rel === r);
    b.querySelector(".sj-signe")?.remove();
    const signe = RELATIONS.find(x => x[0] === rel);
    if (signe && rel !== "autre") { const s = creer("span", "sj-signe", signe[2]); s.title = signe[1]; s.setAttribute("role", "img"); s.setAttribute("aria-label", signe[1] + " : "); b.prepend(s); }
  }
}

// ---------- dans la fiche d'une proposition : son classement, puis les autres ----------
// Les passages sous la fiche : depuis « Sujet » vers les axes, depuis les axes vers « Sujet » ; puis la page du sujet.
const versAxes = () => bouton(state.sujets.length && formeAxes() === "rangees" ? `Voir l’axe ${uiOf(state.x).title}` : "Voir sur la carte", () => allerAffichage(""), "sj-btn");
function passages(s, p) {
  const actions = creer("div", "sj-actions");
  actions.append(state.affichage === "sujet" ? versAxes()
    : bouton("Comparer les candidats", () => {
      if (state.list) { state.list = false; syncView(); }
      state.affichage = "sujet"; choisirSujets([p.st], true);
    }, "sj-btn"));
  const lien = lienPage(s, p.id, "Citations →"); if (lien) actions.append(lien);
  return actions;
}
// Où en est la proposition sur chaque question de son sujet. Trois silences à ne pas confondre : l'extrait touche à la
// question sans permettre d'y répondre (N), la proposition parle d'autre chose (X), ou elle n'a pas encore été lue.
function bilanQuestions(p) {
  const bilan = { classees: [], indeterminees: [], ailleurs: [], nonLues: [] };
  (questionsDe(p.st) || []).forEach((Q, i) => {
    const code = p.rp?.[i], ligne = { Q, i, cle: Q.cle || String(i + 1), reponse: Q.options[code] };
    bilan[ligne.reponse ? "classees" : code === "N" ? "indeterminees" : code === "X" ? "ailleurs" : "nonLues"].push(ligne);
  });
  return bilan;
}
// Les candidats du sujet, question par question. Chacun a une place et une seule : les catégories où ses propositions sont
// classées (plusieurs parfois), sinon ce qui explique qu'il n'en ait pas, dans le même ordre que la vue « Sujet » (blocQuestion).
function repartition(p, Q, i) {
  const vus = visibleProps({ sujets: false }).filter(q => q.st === p.st && CANDS.has(q.c)), par = parCandidat(vus.includes(p) ? vus : [p, ...vus]);
  const options = [...Q.echelle, ...Q.hors], r = { options, classes: [], N: [], X: [], attente: [], absents: [] };
  for (const c of new Set([...attendus(), ...par.keys()])) {
    const ps = par.get(c) || [], codes = options.filter(k => ps.some(q => q.rp?.[i] === k));
    if (codes.length) r.classes.push({ c, codes });
    else r[ps.some(q => q.rp?.[i] === "N") ? "N" : ps.some(q => q.rp) ? "X" : ps.length ? "attente" : "absents"].push({ c, codes });
  }
  const nom = e => state.masked ? candName(e.c) : nomFamille(e.c), rang = e => e.codes.map(k => String.fromCharCode(65 + options.indexOf(k))).join("");
  for (const l of [r.classes, r.N, r.X, r.attente, r.absents]) l.sort((a, b) => rang(a).localeCompare(rang(b)) || nom(a).localeCompare(nom(b), "fr", { numeric: true }));
  return r;
}
const SANS_CATEGORIE = [["N", "Réponse non déterminée", "Leurs extraits touchent à la question sans permettre d’y répondre."],
  ["X", "Autre aspect du sujet", "Leurs propositions sur ce sujet ne touchent pas à cette question."],
  ["attente", "Pas encore lues", "Leurs propositions n’ont pas encore été lues pour cette question."],
  ["absents", "Aucune proposition", "Aucune proposition sur ce sujet dans cette sélection. Cela ne dit pas ce qu’ils en pensent."]];
// Une colonne par candidat, une ligne par catégorie : personne n'est compté deux fois, et un trait relie les catégories d'un
// même candidat. Étoile pleine : réponse classée ; vide : pas de réponse. Qui n'a aucune proposition est écrit, pas dessiné.
// Le graphique seul est muet : les noms sont dans chaque ligne pour un lecteur d'écran, et dessous, en clair, pour tous.
function graphiqueRepartition(p, Q, i) {
  const r = repartition(p, Q, i), noms = l => l.map(e => candShort(e.c)).join(", "), combien = n => `${n} candidat${n > 1 ? "s" : ""}`;
  const colonnes = [...r.classes, ...r.N, ...r.X, ...r.attente], total = colonnes.length + r.absents.length;
  const lignes = [...r.options.map(k => ({ k, titre: Q.options[k], a: e => e.codes.includes(k) })),
    ...SANS_CATEGORIE.slice(0, 3).filter(([k]) => r[k].length).map(([k, titre]) => ({ k, titre, vide: true, a: e => r[k].includes(e) }))];
  const box = creer("div", "sj-repartition"); box.dataset.lot = "c p e";
  const ul = creer("ul"), etendue = new Map(colonnes.map(e => [e, lignes.map((l, n) => l.a(e) ? n : -1).filter(n => n >= 0)]));
  ul.style.setProperty("--colonnes", Math.max(1, colonnes.length));
  ul.style.setProperty("--pas", Math.min(17, 188 / colonnes.length).toFixed(2) + "px");
  lignes.forEach((l, n) => {
    const eux = colonnes.filter(l.a), li = creer("li", (l.k === p.rp?.[i] ? "ici" : "") + (eux.length ? "" : " personne")), titre = creer(TOUCH && eux.length ? "button" : "span", "rp-titre"), cases = creer("span", "rp-cases");
    if (l.k === p.rp?.[i]) titre.append(creer("span", "sl-rond"), creer("span", "sr", "Cette proposition : "));
    titre.append(l.k === p.rp?.[i] ? creer("b", "", l.titre) : l.titre, creer("span", "sr", eux.length ? `. ${combien(eux.length)} : ${noms(eux)}.` : ". Aucun candidat."));
    // Une ligne entière est plus facile à toucher qu'une étoile. Les noms restent sous la réponse.
    if (titre.tagName === "BUTTON") {
      titre.type = "button";
      const nomsLigne = titre.lastChild;
      titre.setAttribute("aria-expanded", "false");
      titre.addEventListener("click", () => {
        const ouvert = titre.getAttribute("aria-expanded") !== "true";
        titre.setAttribute("aria-expanded", String(ouvert));
        nomsLigne.className = ouvert ? "rp-noms" : "sr";
        nomsLigne.textContent = ouvert ? noms(eux) : `. ${combien(eux.length)} : ${noms(eux)}.`;
      });
    }
    cases.setAttribute("aria-hidden", "true");
    for (const e of colonnes) {
      const c = designe(creer("span", "rp-case"), "c:" + e.c), [a, b] = [etendue.get(e)[0], etendue.get(e).at(-1)];
      c.style.setProperty("--c", candColor(e.c));
      if (a < b && n >= a && n <= b) c.classList.add("trait", ...(n === a ? ["debut"] : n === b ? ["fin"] : []));
      if (l.a(e)) { const s = etoileEl(e.c); s.setAttribute("class", "rp-etoile" + (l.vide ? " vide" : "") + (e.c === p.c ? " moi" : "")); c.append(s); }
      c.addEventListener("pointerenter", ev => { if (ev.pointerType !== "touch") showTip(ev.clientX, ev.clientY, { title: candName(e.c), ancre: c, gauche: true, paras: lignes.filter(l => l.a(e)).map(l => l.titre) }); });
      c.addEventListener("pointerleave", leaveTip);
      cases.append(c);
    }
    li.append(titre, cases); ul.append(li);
  });
  const plusieurs = r.classes.filter(e => e.codes.length > 1).length, muets = total - r.classes.length;
  box.append(ul, creer("p", "muted sj-regle", `${colonnes.length} candidats sur ${total}, une colonne chacun`.replace(/^1 candidats/, "1 candidat")
    + (r.absents.length ? ` ; ${r.absents.length} sans proposition sur ce sujet.` : ".")
    + (plusieurs ? ` Un trait relie les catégories d’un même candidat (${plusieurs} en ${plusieurs > 1 ? "ont" : "a"} plusieurs).` : "")));
  if (!muets) return { box, muets: "" };
  const z = creer("div");
  for (const [k, titre, sens] of SANS_CATEGORIE) if (r[k].length) { const m = creer("p", "muted", `${titre} : `); m.append(...nomsDesignes(r[k].map(e => e.c)), ". " + sens); z.append(m); }
  return { box, muets: replie(`muets|${p.st}|${i}`, `Sans réponse classée : ${combien(muets)}`, z) };
}
const SILENCES = {
  indeterminees: [() => "Extrait ambigu",
    "Le titre et l’extrait abordent la question sans permettre de trancher entre les réponses ci-dessous. Le reste du programme peut apporter des précisions."],
  ailleurs: [n => n > 1 ? "Questions auxquelles elle ne touche pas" : "Question à laquelle elle ne touche pas",
    "La proposition porte sur un autre aspect du sujet. Ce n’est ni un accord, ni un désaccord."],
  nonLues: [() => "Pas encore classée", "La proposition n’a pas encore été lue pour cette question : on ne sait pas si elle y répond."],
};
const courtDe = Q => { const t = Q.court || Q.question; return /^.[a-zà-ÿ’' ]/.test(t) ? t[0].toLowerCase() + t.slice(1) : t; };
// Un silence tient en une ligne ; les questions exactes et les réponses possibles se déplient.
function silence(p, sorte, lignes) {
  const [titre, sens] = SILENCES[sorte], corps = creer("div");
  corps.append(creer("p", "muted", sens));
  for (const { Q, i } of lignes) {
    const d = creer("div", "sj-reponse");
    d.append(creer("span", "", Q.question));
    if (sorte === "indeterminees") { const g = graphiqueRepartition(p, Q, i); g.box.append(g.muets); d.append(g.box); }  // ses lignes disent les réponses possibles
    else d.append(creer("span", "muted", "Réponses possibles : " + Object.values(Q.options).join(" ; ") + "."));
    // La vue « Sujet » montre tout ce que propose le candidat : ne pas laisser croire à une contradiction.
    const autres = propsDuSujet(p.st).filter(q => q.c === p.c && q.id !== p.id && q.rp?.[i] in Q.options);
    if (autres.length) {
      const ul = creer("ul"), n = autres.length;
      ul.append(...autres.slice(0, 3).map(ligneProp));
      d.append(creer("span", "muted", (n > 1 ? `${n} autres propositions du même candidat sont classées` : "Une autre proposition du même candidat est classée")
        + ` sur cette question${n > 3 ? ", par exemple" : ""} :`), ul);
    }
    corps.append(d);
  }
  const r = replie("silence|" + sorte, `${titre(lignes.length)} : ${lignes.map(l => courtDe(l.Q)).join(", ")}`, corps);
  r.classList.add("sj-silence");
  if (sorte === "indeterminees") {
    r.classList.add("sj-ambigu");
    r.querySelector("summary").prepend(pictoMot("aide"));
  }
  return r;
}
function voisinsSujet(box, p, s) {
  const qs = questionsDe(p.st), lue = qs && p.rp, bilan = bilanQuestions(p);
  const wrap = creer("div", "axlist voisins-props sj-bloc");
  wrap.append(creer("h4", "fiche-groupe", qs ? "Classement par l’Atlas" : "Le même sujet · " + s.label));
  if (qs) {
    const lien = creer("a", "sj-codage", "Classement automatique");
    lien.href = "#methode-reponses"; lien.title = "Lecture du titre et de l’extrait, sans validation humaine";
    wrap.firstChild.replaceChildren("Sur ce sujet", lien);
  }
  const tous = visibleProps({ sujets: false }).filter(q => q.st === p.st && q.c !== p.c && CANDS.has(q.c));
  const regles = creer("div");
  let categorie = false;
  // d'abord ce qui est classé, chaque réponse avec ses rapprochements
  for (const { Q, i, cle, reponse } of bilan.classees) {
    const d = creer("div", "sj-reponse");
    d.append(creer("span", "", Q.question));
    if (/ ou /.test(reponse)) regles.append(creer("p", "muted", (Q.court || Q.question) + " — La catégorie réunit plusieurs cas. La proposition peut n’en couvrir qu’un."));
    const { box: graphique, muets } = graphiqueRepartition(p, Q, i);
    wrap.append(d, graphique);
    // le graphique donne la répartition ; ces lignes, les noms, puis les propositions à ouvrir
    for (const [rel, titre, signe] of RELATIONS) {
      const par = parCandidat(tous.filter(q => relation(p, q, cle) === rel));
      if (!par.size) continue;
      if (rel === "categorie") categorie = true;
      const ul = creer("ul", "sj-lignes"), rang = replie(`rel|${p.id}|${cle}|${rel}`, "", ul);
      for (const [c, liste] of par) ul.append(ligneCandidat(c, liste, laPlusProche(p, liste), `${p.id}|${cle}|${rel}|${c}`));
      rang.classList.add("sj-rel", rel);
      rang.querySelector("summary").append(creer("b", "", `${signe} ${titre}\u00a0: `), ...nomsDesignes([...par.keys()], c => state.masked ? candName(c) : nomFamille(c)));
      wrap.append(rang);
    }
    if (muets) wrap.append(muets);
    if (Q.camps?.length >= 2) regles.append(creer("p", "muted sj-regle", (Q.court || Q.question) + " · " + texteCamps(Q) + "."));
    else categorie = true;
  }
  // puis les silences, chacun sous son nom
  for (const sorte of Object.keys(SILENCES)) if (bilan[sorte].length) wrap.append(silence(p, sorte, bilan[sorte]));
  if (bilan.classees.length) {
    regles.prepend(noteCodage(), creer("p", "muted sj-regle", "Deux propositions classées ensemble peuvent prévoir des mesures différentes."));
    if (categorie) regles.append(creer("p", "muted sj-regle", "Une catégorie descriptive n’a pas de catégorie opposée : la partager ne suffit pas à établir un accord."));
    if (forme() === "carte" && !state.list && comparable(p)) regles.append(creer("p", "muted sj-regle", "Un trait plein indique une même catégorie de réponse, un trait barré une catégorie opposée. Aucun trait en cas de résultats différents selon la question. Un seul trait de chaque type par candidat."));
    wrap.append(replie("regles", "Comment lire les rapprochements ?", regles));
  } else if (!lue) {
    const lignes = creer("ul", "sj-lignes"), autres = parCandidat(tous);
    for (const [c, liste] of autres) lignes.append(ligneCandidat(c, liste, laPlusProche(p, liste), p.id + "|" + c));
    wrap.append(lignes);
    if (!autres.size) wrap.append(creer("p", "muted", "Aucun autre candidat affiché n’a de proposition sur ce sujet."));
    const absentes = forme() === "carte" ? tous.filter(q => AXES[state.x].get(q) == null && AXES[state.y].get(q) == null).length : 0;
    wrap.append(creer("p", "muted", "Le même sujet, pas forcément le même avis."
      + (forme() !== "carte" || state.list || !tous.length ? "" : " Sur la carte, ce sont les points restés visibles"
        + (absentes ? `, sauf ${absentes} sans note sur ces deux axes.` : "."))));
  }
  box.append(wrap);
}

// ---------- l'accueil : entrer par un sujet ----------
function porteSujet(id) {
  porteDepart(); FILTRE_SUJET = ""; state.affichage = "sujet"; choisirSujets(id ? [id] : []); porteMontrer("reponsesView");
}
