"use strict";
// ---------- Qui répond quoi : l'affichage « Sujet » (sans axes) et le rapprochement des réponses ----------
// Pour certains sujets, l'export porte une ou deux questions à réponses fermées (sujet.q) et, sur chaque proposition lue,
// un code par question (p.rp) : une option, « X » (autre aspect) ou « N » (ne tranche pas). Les codes viennent d'un modèle,
// non vérifiés. Une proposition sans p.rp n'a pas été lue : ne pas dire qu'elle ne répond pas.
const questionsDe = st => (st && sujets().get(st)?.q) || null;
const sujetsAvecQuestion = () => {
  const ordre = D.themes.map(t => t.id);
  return [...sujets().values()].filter(s => s.q && s.page).sort((a, b) => ordre.indexOf(a.t) - ordre.indexOf(b.t));
};
// Entre deux propositions d'un même sujet : "meme", "oppose", "autre", "sans" (pas comparables) ; null : sujet sans question.
function relation(p, q) {
  const qs = questionsDe(p.st);
  if (!qs || p.st !== q.st) return null;
  const vus = new Set();
  qs.forEach((Q, i) => {
    const x = p.rp?.[i], y = q.rp?.[i];
    if (!(x in Q.options) || !(y in Q.options)) return;
    const cx = Q.camps.findIndex(c => c.includes(x)), cy = Q.camps.findIndex(c => c.includes(y));
    vus.add(x === y ? "meme" : cx >= 0 && cy >= 0 && cx !== cy ? "oppose" : "autre");
  });
  return ["oppose", "meme", "autre"].find(r => vus.has(r)) || "sans";
}
const RELATIONS = [["meme", "Même réponse", "="], ["oppose", "Réponse opposée", "≠"], ["autre", "Autre réponse", "·"]];
const repondA = p => (questionsDe(p.st) || []).map((Q, i) => [Q, Q.options[p.rp?.[i]]]).filter(x => x[1]);
const texteCamps = Q => Q.camps.map(c => c.filter(k => Q.options[k]).map(k => "« " + Q.options[k].toLowerCase() + " »").join(" ou ")).join(" contre ");
const NOTE_CODAGE = "Réponses codées par un modèle à partir du titre et de la citation, non vérifiées par une personne : la citation et le document font foi. ";
function noteCodage() {
  const p = creer("p", "muted sj-codage", NOTE_CODAGE), a = creer("a", "", "Méthode");
  a.href = "#methode"; p.append(a); return p;
}

// ---------- la vue « Sujet » ----------
let FILTRE_SUJET = "";
function ligneReponse(p) {
  const li = ligneProp(p), b = li.firstChild;
  b.dataset.id = p.id; b.title = maskText(p.title) || "";
  return li;
}
function candidatDans(c, liste, cle) {
  const g = creer("div", "sj-rep"), h = creer("div", "sj-qui"), ouvert = DEPLIES.has(cle);
  h.append(etoileEl(c), creer("b", "", nomCourtListe(c)));
  const ul = creer("ul");
  for (const p of ouvert ? liste : liste.slice(0, 1)) ul.append(ligneReponse(p));
  g.append(h, ul);
  if (liste.length > 1) g.append(bouton(ouvert ? "Replier" : `+ ${liste.length - 1}`,
    () => { ouvert ? DEPLIES.delete(cle) : DEPLIES.add(cle); render(); }, "linkbtn sj-suite"));
  return g;
}
function colonnesDe(props, cle) {
  const grille = creer("div", "sj-colonnes nv-liste");
  for (const [c, liste] of parCandidat(props)) grille.append(candidatDans(c, liste, cle + "|" + c));
  return grille;
}
// Les candidats qui comptent dans les absences : ceux choisis, sinon tous ceux en lice.
const attendus = () => (choisisCands().length ? choisisCands() : [...CANDS.keys()].filter(c => !estRetire(c)));
function ligneAbsents(titre, liste) {
  const p = creer("p", "sj-absents");
  p.append(creer("b", "", `${titre} (${liste.length}) : `),
    document.createTextNode(liste.map(candShort).sort((a, b) => a.localeCompare(b, "fr")).join(", ") + "."));
  return p;
}
function replie(cle, titre, contenu) {
  const d = creer("details", "sj-reste");
  d.open = DEPLIES.has(cle);
  d.addEventListener("toggle", () => { d.open ? DEPLIES.add(cle) : DEPLIES.delete(cle); });
  d.append(creer("summary", "", titre), contenu);
  return d;
}
function blocQuestion(st, Q, i, vus) {
  const bloc = creer("section", "sj-question"), grille = creer("div", "sj-colonnes");
  bloc.append(creer("h3", "", Q.question));
  const parReponse = new Map();
  for (const p of vus) { const k = p.rp?.[i]; if (k in Q.options) (parReponse.get(k) || parReponse.set(k, []).get(k)).push(p); }
  for (const cle of [...Q.echelle, ...Q.hors]) {
    const col = creer("div", "sj-colonne" + (Q.hors.includes(cle) ? " hors" : "")), par = parCandidat(parReponse.get(cle) || []);
    const tete = creer("div", "sj-col-tete");
    tete.append(creer("h4", "", Q.options[cle]), creer("div", "sj-combien muted", par.size ? `${par.size} candidat${par.size > 1 ? "s" : ""}` : "personne ici"));
    col.append(tete);
    for (const [c, liste] of par) col.append(candidatDans(c, liste, `r|${st}|${i}|${cle}|${c}`));
    grille.append(col);
  }
  bloc.append(grille);
  // les trous : trois silences à ne pas confondre (réponse absente, proposition pas encore lue, aucune proposition)
  const ont = new Set([...parReponse.values()].flat().map(p => p.c));
  const lus = new Set(vus.filter(p => p.rp).map(p => p.c)), parlent = new Set(vus.map(p => p.c));
  const absents = attendus().filter(c => !ont.has(c));
  for (const [titre, liste] of [["En parlent sans répondre à cette question", absents.filter(c => lus.has(c))],
    ["En parlent, pas encore rapprochés des réponses", absents.filter(c => !lus.has(c) && parlent.has(c))],
    ["Aucune proposition relevée sur ce sujet", absents.filter(c => !parlent.has(c))]]) {
    if (liste.length) bloc.append(ligneAbsents(titre, liste));
  }
  const reste = vus.filter(p => p.rp && !(p.rp[i] in Q.options)), nonLues = vus.filter(p => !p.rp);
  if (reste.length) bloc.append(replie(`d|${st}|${i}`, `${nbProps(reste.length)} du sujet sans réponse à cette question (autre aspect, ou ne tranche pas)`, colonnesDe(reste, `x|${st}|${i}`)));
  if (nonLues.length && i === 0) bloc.append(replie(`n|${st}`, `${nbProps(nonLues.length)} du sujet pas encore rapprochée${nonLues.length > 1 ? "s" : ""} des réponses`, colonnesDe(nonLues, `y|${st}`)));
  return bloc;
}
// Aucun sujet choisi : la liste des sujets, ceux qui ont une question d'abord.
function ecranSujets(box) {
  box.append(creer("h3", "nv-titre", "Quel sujet ?"));
  box.append(creer("p", "muted", "Une question par sujet quand elle est prête, et la réponse de chaque candidat. Aucun axe à comprendre. Avec vos propres mots : la recherche, dans la barre, par les mots ou par le sens."));
  const champ = creer("input", "sj-cherche nv-cherche"); champ.type = "search"; champ.value = FILTRE_SUJET;
  champ.placeholder = "Chercher un sujet : loyers, école, retraite…"; champ.setAttribute("aria-label", "Chercher un sujet");
  const zone = creer("div");
  const dessiner = () => {
    const cherche = foldText(FILTRE_SUJET), liste = [...sujets().values()].filter(s => s.page && foldText(s.label).includes(cherche));
    const puce = s => bouton(s.label, () => choisirSujets([s.id]), "chip");
    zone.replaceChildren();
    const prets = sujetsAvecQuestion().filter(s => liste.includes(s));
    if (prets.length) {
      zone.append(creer("h4", "nv-sous", `Avec une question (${prets.length})`));
      const c = creer("div", "nv-puces"); c.append(...prets.map(puce)); zone.append(c);
    }
    zone.append(creer("h4", "nv-sous", "Tous les sujets, par thème"));
    for (const t of D.themes) {
      const ici = liste.filter(s => s.t === t.id);
      if (!ici.length) continue;
      const d = creer("details", "nv-theme"); d.open = !!cherche || DEPLIES.has("nv|" + t.id);
      d.addEventListener("toggle", () => { if (!cherche) d.open ? DEPLIES.add("nv|" + t.id) : DEPLIES.delete("nv|" + t.id); });
      const c = creer("div", "nv-puces"); c.append(...ici.map(puce));
      d.append(creer("summary", "", `${t.label} · ${ici.length}`), c); zone.append(d);
    }
    if (!liste.length) zone.append(creer("p", "muted", "Aucun sujet de ce nom."));
  };
  champ.addEventListener("input", () => { FILTRE_SUJET = champ.value; dessiner(); });
  dessiner(); box.append(champ, zone);
}
// Sujet sans question : les propositions de chacun, et qui n'en a pas.
function listeSansQuestion(box, id) {
  const vus = visibleProps().filter(p => p.st === id), par = new Set(vus.map(p => p.c));
  box.append(creer("p", "muted sj-emploi", "Pas encore de question pour ce sujet : voici les propositions de chacun, par ordre alphabétique."));
  box.append(colonnesDe(vus, `n|${id}`));
  const absents = attendus().filter(c => !par.has(c));
  if (absents.length) box.append(ligneAbsents("Aucune proposition relevée sur ce sujet", absents));
}
// Une recherche en cours, sans carte : ce qu'elle trouve, candidat par candidat, et les sujets concernés.
function resultatsRecherche(box) {
  if (state.sens && !sensActif()) { box.append(creer("p", "muted", SENS_ATTENTE ? "Recherche…" : "Appuyez sur Entrée ou sur « Chercher » pour chercher par le sens.")); return; }
  const vus = visibleProps(), ou = state.sujets.length ? ` dans « ${nomSujets(state.sujets)} »` : "";
  const tete = creer("div", "sj-tete nv-tete"), actions = creer("div", "sj-actions");
  tete.append(creer("h3", "nv-titre", (vus.length ? "Ce que la recherche trouve" : "Rien de trouvé") + ou));
  actions.append(bouton("Effacer la recherche", () => { state.search = ""; $("search").value = ""; render(); }));
  if (state.sujets.length) actions.append(bouton("Chercher dans tous les sujets", () => choisirSujets([])));
  box.append(tete, creer("p", "muted sj-emploi", state.sens
    ? "Par le sens : les plus proches de votre phrase d’abord. Le sujet est retrouvé, pas l’avis : des positions opposées sortent ensemble."
    : "Les propositions qui contiennent ces mots, dans le titre ou la citation."), actions);
  const par = [...parCandidat(vus)];
  if (state.sens) {
    const rang = p => SENS.rang.get(p.id);
    for (const [, liste] of par) liste.sort((a, b) => rang(a) - rang(b));
    par.sort((a, b) => rang(a[1][0]) - rang(b[1][0]));
  }
  const nombre = new Map(), poids = new Map();
  for (const p of vus) if (p.st && sujets().get(p.st)?.page) {
    nombre.set(p.st, (nombre.get(p.st) || 0) + 1);
    poids.set(p.st, (poids.get(p.st) || 0) + (state.sens ? SENS.scores.get(p.id) : 1));
  }
  const proches = [...poids.keys()].sort((a, b) => poids.get(b) - poids.get(a)).filter(id => !state.sujets.includes(id)).slice(0, 8);
  if (proches.length) {
    const puces = creer("div", "nv-puces");
    for (const id of proches) puces.append(bouton(`${sujets().get(id).label} · ${nombre.get(id)}`, () => choisirSujets([id]), "chip"));
    box.append(creer("h4", "nv-sous", "Sujets concernés : voir qui répond quoi"), puces);
  }
  if (!par.length) return;
  const grille = creer("div", "sj-colonnes nv-liste");
  for (const [c, liste] of par) grille.append(candidatDans(c, liste, `r|${state.search}|${c}`));
  box.append(creer("h4", "nv-sous", "Par candidat"), grille);
}
function dessinerReponses() {
  const box = $("reponsesView"), focus = box.contains(document.activeElement) && document.activeElement.classList.contains("nv-cherche");
  box.replaceChildren();
  if (state.search.trim()) { resultatsRecherche(box); marquerReponses(); return; }
  if (!state.sujets.length) { ecranSujets(box); if (focus) box.querySelector(".nv-cherche").focus(); return; }
  bandeauChoix(box);
  for (const id of state.sujets) {
    const tete = creer("div", "sj-tete nv-tete");
    tete.append(creer("h3", "nv-titre", sujets().get(id).label));
    box.append(tete);
    const qs = questionsDe(id);
    if (!qs) { listeSansQuestion(box, id); continue; }
    box.append(creer("p", "muted sj-emploi", "Une colonne par réponse : qui est dans la même colonne propose la même chose. Cliquer une proposition pour la lire et voir qui répond à l’inverse."));
    box.append(noteCodage());
    const vus = visibleProps().filter(p => p.st === id);
    qs.forEach((Q, i) => box.append(blocQuestion(id, Q, i, vus)));
  }
  ancrerQuestions();
  marquerReponses();
}
// La proposition ouverte est cerclée ; les autres disent leur rapport à elle.
function marquerReponses() {
  const id = state.selected?.prop, p = id && D.proposals.find(q => q.id === id);
  for (const b of $("reponsesView").querySelectorAll("button[data-id]")) {
    const q = D.proposals.find(x => x.id === b.dataset.id);
    const rel = p && p.id !== q.id ? relation(p, q) : null;
    b.classList.toggle("sel", id === q.id);
    for (const [r] of RELATIONS) b.classList.toggle("rel-" + r, rel === r);
    b.querySelector(".sj-signe")?.remove();
    const signe = RELATIONS.find(x => x[0] === rel);
    if (signe && rel !== "autre") { const s = creer("span", "sj-signe", signe[2]); s.title = signe[1]; b.prepend(s); }
  }
}

// ---------- dans la fiche d'une proposition : sa réponse, puis les autres ----------
// Les passages sous la fiche : depuis « Sujet » vers les axes, depuis les axes vers « Sujet » ; puis la page du sujet.
const versAxes = () => bouton(state.sujets.length && formeAxes() === "rangees" ? "Voir en rangées" : "Voir sur la carte", () => allerAffichage(""), "sj-btn");
function passages(s, p) {
  const actions = creer("div", "sj-actions");
  actions.append(state.affichage === "sujet" ? versAxes()
    : bouton(questionsDe(p.st) ? "Voir qui répond quoi" : "Voir qui propose quoi", () => { state.affichage = "sujet"; choisirSujets([p.st], true); }, "sj-btn"));
  const lien = lienPage(s, p.id); if (lien) actions.append(lien);
  return actions;
}
function voisinsSujet(box, p, s) {
  const qs = questionsDe(p.st), lue = qs && p.rp;
  const wrap = creer("div", "axlist voisins-props sj-bloc");
  wrap.append(creer("h4", "", (lue ? "Sa réponse · " : "Sur le même sujet : ") + s.label));
  const repond = lue ? repondA(p) : [];
  for (const [Q, r] of repond) { const d = creer("div", "sj-reponse"); d.append(creer("span", "muted", Q.question), creer("b", "", r)); wrap.append(d); }
  if (lue && !repond.length) wrap.append(creer("p", "muted", "Cette mesure ne répond pas à la question du sujet : elle porte sur un autre aspect, ou ne tranche pas. Rien à rapprocher ni à opposer."));
  if (qs && !p.rp) wrap.append(creer("p", "muted", "Cette proposition n’a pas encore été rapprochée des réponses à la question du sujet."));
  const tous = propsDuSujet(p.st).filter(q => q.id !== p.id && q.c !== p.c && CANDS.has(q.c) && !state.hiddenCands.has(q.c));
  if (repond.length) {
    for (const [rel, titre, signe] of RELATIONS) {
      const par = parCandidat(tous.filter(q => relation(p, q) === rel));
      if (!par.size) continue;
      wrap.append(creer("h5", "sj-rel " + rel, `${signe} ${titre} · ${par.size} candidat${par.size > 1 ? "s" : ""}`));
      const ul = creer("ul", "sj-lignes");
      for (const [c, liste] of par) ul.append(ligneCandidat(c, liste, laPlusProche(p, liste), `${p.id}|${rel}|${c}`));
      wrap.append(ul);
    }
    for (const [i, Q] of qs.entries()) if (p.rp[i] in Q.options) wrap.append(creer("p", "muted sj-regle", "Comptées comme opposées : " + texteCamps(Q) + "."));
    if (forme() === "carte" && !state.list) wrap.append(creer("p", "muted sj-regle", "Sur la carte, au plus un trait par candidat : plein, même réponse ; barré, réponse opposée. Sans trait : autre réponse, ou pas comparable."));
    wrap.append(noteCodage());
  } else if (!lue) {
    const lignes = creer("ul", "sj-lignes"), autres = parCandidat(tous);
    for (const [c, liste] of autres) lignes.append(ligneCandidat(c, liste, laPlusProche(p, liste), p.id + "|" + c));
    wrap.append(lignes);
    if (!autres.size) wrap.append(creer("p", "muted", "Aucun autre candidat affiché n’a de proposition sur ce sujet."));
    const absentes = forme() === "carte" ? tous.filter(q => AXES[state.x].get(q) == null && AXES[state.y].get(q) == null).length : 0;
    wrap.append(creer("p", "muted", "Le même sujet, pas forcément le même avis."
      + (forme() !== "carte" || state.list || !tous.length ? "" : " Sur la carte, elles sont reliées à la proposition ouverte"
        + (absentes ? `, sauf ${absentes} sans note sur ces deux axes.` : "."))));
  }
  wrap.append(passages(s, p)); box.append(wrap);
}

// ---------- l'accueil : entrer par un sujet ----------
function porteSujet(id) {
  porteDepart(); state.affichage = "sujet"; choisirSujets([id]); porteMontrer("reponsesView");
}
