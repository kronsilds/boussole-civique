"use strict";
// ---------- Les sujets précis (sous-thèmes) : filtre, axes, colonne de droite et panneau de choix ----------
// Un sujet réunit les propositions qui parlent d'une même chose (nucléaire, loyers), chez tous les candidats.
const creer = (balise, classe, texte) => {
  const e = document.createElement(balise); if (classe) e.className = classe; if (texte != null) e.textContent = texte; return e;
};
const bouton = (texte, action, classe = "linkbtn") => {
  const b = creer("button", classe, texte); b.type = "button"; b.addEventListener("click", action); return b;
};
let SUJETS_MAP = null;
const sujets = () => SUJETS_MAP || (SUJETS_MAP = new Map((D.sous_themes || []).map(s => [s.id, s])));
let PAR_SUJET = null;
function propsDuSujet(id) {
  if (!PAR_SUJET) { PAR_SUJET = new Map(); for (const p of D.proposals) if (p.st) (PAR_SUJET.get(p.st) || PAR_SUJET.set(p.st, []).get(p.st)).push(p); }
  return PAR_SUJET.get(id) || [];
}
const DEPLIES = new Set();  // listes dépliées par le lecteur, gardées d'un rendu à l'autre
const nomSujets = ids => ids.length === 1 ? sujets().get(ids[0]).label : `${ids.length} sujets`;

// ---------- les axes du sujet ----------
// Sur un sujet, les axes habituels sont souvent presque vides : on prend les deux où il est le plus noté, et on le dit.
let AXES_AVANT = null;
function meilleursAxes(ids) {
  const props = ids.flatMap(propsDuSujet);
  return ["eco", "culturel", "sov", "ecolo", "inst", "inter", "defense"].filter(k => AXES[k])
    .map(k => [k, props.filter(p => AXES[k].get(p) != null).length]).sort((a, b) => b[1] - a[1]).map(x => x[0]);
}
function axesDuSujet(ids) {
  if (!ids.length) { reprendreAxes(); return; }
  AXES_AVANT = AXES_AVANT || { x: state.x, y: state.y };
  const [x, y] = meilleursAxes(ids);
  state.x = x; state.y = y; reglerAxes();
}
function reprendreAxes() {
  if (!AXES_AVANT) return;
  Object.assign(state, AXES_AVANT); AXES_AVANT = null; reglerAxes();
}
function reglerAxes() { for (const [id, k] of [["axisX", "x"], ["axisY", "y"]]) { $(id).value = state[k]; $(id).title = aideAxe(state[k]); } }

// garder : la fiche ouverte reste ouverte.
function choisirSujets(ids, garder) {
  const avant = state.sujets;
  if (avant.length && ids.length < avant.length && forme() === "rangees") state.affichage = "rangees";
  if (state.affichage === "sujet" && ids.length) effacerRecherche();  // ses réponses, pas la recherche
  state.sujets = ids; state.zoom = null; USER_CAM = false;
  if (!garder) state.selected = null;
  for (const id of ids) state.hiddenThemes.delete(sujets().get(id).t);  // un sujet demandé affiche son thème
  // axes rechoisis quand on change de sujet, pas quand on en ajoute ou retire un à côté des autres
  if (!ids.length || !avant.length || !ids.some(id => avant.includes(id))) axesDuSujet(ids);
  render();
}

// ---------- lien vers la page du sujet, et retour ----------
function lienPage(s, ancre, texte = "Toutes les citations du sujet →") {
  if (!s.page || state.masked) return null;
  const a = creer("a", "sj-btn", texte);
  a.href = `/themes/${s.t}/${s.id}` + (ancre ? "#" + ancre : "");
  a.addEventListener("click", () => {
    ecrireUrl();
    try { sessionStorage.setItem("atlas-retour", location.pathname + location.search + location.hash); } catch {}  // la page propose d'y revenir
  });
  return a;
}

// Le reste d'une liste de la fiche, à déplier.
function boutonReste(cle, texte, classe) {
  const ouvert = DEPLIES.has(cle);
  const b = bouton(ouvert ? "Replier" : texte, () => { ouvert ? DEPLIES.delete(cle) : DEPLIES.add(cle); renderDetail(); }, classe);
  b.setAttribute("aria-expanded", String(ouvert)); return b;
}

// ---------- listes par candidat ----------
const nomFamille = c => CANDS.get(c).last_name || CANDS.get(c).name || c;
const nomCourtListe = c => (state.masked ? candName(c) : nomFamille(c)) + (estRetire(c) ? " (retrait)" : "");
function parCandidat(props) {
  const m = new Map();
  for (const p of props) { if (!CANDS.has(p.c)) continue; if (!m.has(p.c)) m.set(p.c, []); m.get(p.c).push(p); }
  for (const l of m.values()) l.sort((a, b) => (importance(b) || 0) - (importance(a) || 0));
  const cle = c => state.masked ? candName(c) : nomFamille(c);  // noms masqués : l'ordre ne doit pas les trahir
  return new Map([...m].sort((a, b) => cle(a[0]).localeCompare(cle(b[0]), "fr", { numeric: true })));
}
// Une proposition proche de `p` par le sens (p.px), sinon la plus importante de la liste.
const laPlusProche = (p, liste) => liste.find(q => (p.px || []).includes(q.id)) || liste[0];
function ligneProp(p) {
  const li = creer("li"), b = bouton("", () => goToProp({ key: p.c + "|" + p.t }, p), "");
  b.append(creer("span", "", maskText(p.title) || p.id)); designe(b, "p:" + p.id);
  li.append(b); return li;
}
// Les propositions d'un candidat : `montre` d'abord, le reste à déplier.
function groupeCandidat(c, liste, montre, cle) {
  const g = creer("div", "sj-groupe"), h = creer("div", "sj-qui");
  g.style.setProperty("--branche", candColor(c));
  h.append(etoileEl(c), creer("b", "", candName(c)), creer("span", "muted", String(liste.length))); designe(h, "c:" + c);
  const ul = creer("ul", "fiche-props fiche-arbre"), ouvert = DEPLIES.has(cle);
  const ordre = [...montre, ...liste.filter(p => !montre.includes(p))];
  for (const p of ordre.slice(0, ouvert ? ordre.length : montre.length)) ul.append(ligneFicheProp(p, { key: p.c + "|" + p.t }, ["›"]));
  g.append(h, ul);
  const reste = ordre.length - montre.length;
  if (reste > 0) g.append(boutonReste(cle, reste > 1 ? `+ ${reste} autres` : "+ 1 autre", "linkbtn fiche-suite"));
  return g;
}
// Version serrée, pour que les curseurs de la fiche restent à portée : une ligne par candidat (sa proposition la plus proche).
function ligneCandidat(c, liste, proche, cle) {
  const li = creer("li", "sj-ligne"), ouvert = DEPLIES.has(cle);
  const b = bouton("", () => goToProp({ key: proche.c + "|" + proche.t }, proche), "sj-une");
  const qui = creer("b", "sj-nom"); qui.append(etoileEl(c), document.createTextNode(state.masked ? candName(c) : nomFamille(c)));
  b.append(qui, creer("span", "sj-titre", maskText(proche.title) || proche.id));
  b.title = maskText(proche.title) || "";
  designe(b, "p:" + proche.id); partie(li, "c:" + c);
  li.append(b);
  if (liste.length > 1) {
    const plus = bouton(ouvert ? "−" : "+" + (liste.length - 1), () => { ouvert ? DEPLIES.delete(cle) : DEPLIES.add(cle); renderDetail(); }, "sj-plus");
    plus.setAttribute("aria-expanded", String(ouvert));
    plus.title = ouvert ? "Replier" : "Voir ses autres propositions sur ce sujet";
    plus.setAttribute("aria-label", `${plus.title} · ${candName(c)}`);
    li.append(plus);
  }
  if (ouvert) { const ul = creer("ul"); for (const q of liste) if (q !== proche) ul.append(ligneProp(q)); li.append(ul); }
  return li;
}

// ---------- la colonne de droite ----------
// Sans sélection, la colonne montre les sujets choisis : qui en parle, et de quoi croiser des candidats.
function panneauSujet(box) {
  const choisis = state.sujets.map(id => sujets().get(id));
  box.replaceChildren();
  const tous = state.sujets.flatMap(propsDuSujet), qui = parCandidat(tous);
  const vus = visibleProps(), f = forme(), par = parCandidat(vus);
  const tete = creer("div", "detail-head fiche-sujet");
  const retour = state.list ? "la liste" : { rangees: "la rangée", sujet: "la comparaison", carte: "la carte" }[f];
  tete.append(bouton("↑ Revenir à " + retour, retourVue, "linkbtn backchart"));
  const titre = creer("h3", "fil-titre titre-sujet", nomSujets(state.sujets));
  if (choisis.length === 1) {
    const s = choisis[0], fil = creer("nav", "fil-titre fil-haut");
    fil.setAttribute("aria-label", "Thème du sujet");
    const parent = bouton("", () => allerTheme(s.t), "fil-niveau fil-lien");
    parent.append(motNiveau("Thème"), themeEl(s.t), themeName(s.t));
    fil.append(parent, creer("span", "sep", "›"), motNiveau("Sujet"), sujetEl(s.id));
    tete.append(fil);
    titre.textContent = s.label;
  }
  const quitter = bouton("×", () => fermerFiche(() => choisirSujets([])), "guide-fermer fiche-fermer");
  quitter.title = choisis.length > 1 ? "Retirer les sujets" : "Retirer le sujet";
  quitter.setAttribute("aria-label", quitter.title);
  tete.append(titre, quitter); box.head = tete; box.append(tete);
  if (choisis.length > 1) {
    const liste = creer("div", "sj-chips");
    for (const s of choisis) {
      const b = bouton(s.label + " ×", () => choisirSujets(state.sujets.filter(x => x !== s.id)), "sj-chip");
      b.title = "Retirer ce sujet"; liste.append(b);
    }
    box.append(liste);
  }
  const retirees = tous.filter(p => estRetire(p.c) && state.hiddenCands.has(p.c)).length;
  box.append(creer("p", "muted sj-bilan", `${nbProps(vus.length)}${vus.length === tous.length ? "" : " sur " + tous.length} · ${par.size} candidat${par.size > 1 ? "s" : ""}`
    + (retirees ? ` · ${retirees} proposition${retirees > 1 ? "s" : ""} de candidatures retirées non affichée${retirees > 1 ? "s" : ""}` : "")));
  const lecture = creer("div", "sj-lecture");
  if (f === "carte" && !state.list && AXES_AVANT && (AXES_AVANT.x !== state.x || AXES_AVANT.y !== state.y)) {
    const p = creer("p", "muted", `Axes du sujet : ${uiOf(state.x).title} et ${uiOf(state.y).title}. `);
    p.append(bouton("Reprendre mes axes", () => { reprendreAxes(); USER_CAM = false; render(); }));
    lecture.append(p);
  }
  if (f !== "sujet" && !state.list) {
    const hors = vus.filter(p => AXES[state.x].get(p) == null && (f === "rangees" || AXES[state.y].get(p) == null)).length;
    if (hors) lecture.append(creer("p", "muted sj-garde", `${nbProps(hors)} sans note sur ${f === "rangees"
      ? "cet axe : points creux à droite." : "les deux axes : à lire dans la liste ci-dessous."}`));
    if (f === "carte") lecture.append(creer("p", "muted sj-garde", "Deux points proches ne signifient pas que les candidats sont d’accord."));
  }
  const actions = creer("div", "sj-actions");
  if (f !== "sujet") actions.append(bouton("Comparer les candidats", () => allerAffichage("sujet"), "sj-btn"));
  for (const s of choisis) { const lien = lienPage(s, "", choisis.length > 1 ? `${s.label} →` : "Citations →"); if (lien) actions.append(lien); }
  if (actions.childElementCount) box.append(actions);
  // croiser des candidats : la même sélection que le panneau (un clic choisit, un second retire)
  const chips = creer("div", "sj-chips"), pris = choisisCands();
  if (lecture.childElementCount) box.append(repliAnalyse("axes-sujet", "Lire les axes du sujet", "", lecture));
  for (const c of qui.keys()) {
    const b = bouton("", () => { poserCands(basculer(choisisCands(), c)); state.zoom = null; USER_CAM = false; render(); }, "sj-chip");
    b.setAttribute("aria-pressed", String(pris.includes(c)));
    const astre = etoileEl(c); if (!pris.includes(c)) astre.firstChild.setAttribute("fill", couleurPropre(c));
    b.append(astre, creer("span", "", nomCourtListe(c))); designe(b, "c:" + c);
    chips.append(b);
  }
  if (pris.length) chips.append(bouton("Tout afficher", () => { poserCands([]); USER_CAM = false; render(); }));
  if (f === "sujet") {
    box.append(creer("h4", "fiche-groupe", "Filtrer par candidat"), chips);
    return;
  }
  const filtre = repliAnalyse("filtre-sujet", "Filtrer par candidat", pris.map(nomCourtListe).join(", "), chips);
  filtre.classList.add("sj-filtre");
  box.append(filtre, creer("h4", "fiche-groupe", "Propositions par candidat"));
  const wrap = creer("div", "sj-propositions");
  for (const [c, liste] of par) wrap.append(groupeCandidat(c, liste, liste.slice(0, pris.length ? 3 : 1), "s|" + c));
  box.append(wrap);
}
// Dans la fiche d'une pastille (candidat × thème) : ses sujets sur ce thème, un cran avant les propositions.
function sujetsDuTheme(box, s) {
  const compte = new Map();
  for (const p of D.proposals) if (p.c === s.c && p.t === s.t && p.st && sujets().has(p.st)) compte.set(p.st, (compte.get(p.st) || 0) + 1);
  if (!compte.size) return;
  const bloc = creer("div", "sj-chips sj-du-theme");
  bloc.append(creer("h4", "fiche-groupe", "Comparer sur un sujet"));
  const liste = [...compte].sort((a, b) => b[1] - a[1]);
  const plus = [];
  for (const [id, n] of liste) {
    const b = bouton("", () => sujetDansTheme(basculer(state.sujets, id)), "sj-chip");
    b.append(creer("span", "", sujets().get(id).label), creer("span", "muted", String(n)));
    b.setAttribute("aria-pressed", String(state.sujets.includes(id))); designe(b, "s:" + id);
    if (bloc.childElementCount > 4 && !state.sujets.includes(id)) plus.push(b);
    bloc.append(b);
  }
  if (plus.length) {
    const cle = "themes|" + s.key;
    const bascule = bouton("", () => {
      if (DEPLIES.has(cle)) DEPLIES.delete(cle); else DEPLIES.add(cle);
      afficher();
    });
    const afficher = () => {
      const ouvert = DEPLIES.has(cle);
      for (const b of plus) b.hidden = !ouvert;
      bascule.setAttribute("aria-expanded", String(ouvert));
      bascule.textContent = ouvert ? "Moins de sujets" : `+ ${plus.length} autre${plus.length > 1 ? "s" : ""}`;
    };
    afficher(); bloc.append(bascule);
  }
  if (state.sujets.length && AXES_AVANT && (AXES_AVANT.x !== state.x || AXES_AVANT.y !== state.y))
    bloc.append(creer("div", "muted", `Axes choisis pour ce sujet : ${uiOf(state.x).title} et ${uiOf(state.y).title}.`));
  box.append(bloc);
}
// Depuis un thème ouvert, on reste dans sa vue ; les autres affichages restent à un clic.
function sujetDansTheme(ids) {
  const zoom = state.zoom, sel = state.selected, avant = state.sujets;
  if (!state.affichage) state.affichage = forme();
  state.sujets = ids;
  if (!ids.length || !avant.length || !ids.some(id => avant.includes(id))) axesDuSujet(ids);
  state.zoom = zoom; state.selected = sel; USER_CAM = false;
  render();
  if (zoom && !state.zoom && state.selected?.star) { state.selected = null; render(); }  // plus de position sur ces axes
}

// ---------- le choix des sujets : même panneau que les candidats et les thèmes ----------
function listeSujets() {
  const liste = $("sujetLegend"), focus = document.activeElement?.dataset?.sujet, compte = new Map();
  for (const p of visibleProps({ sujets: false })) if (p.st) compte.set(p.st, (compte.get(p.st) || 0) + 1);  // candidats et thèmes affichés
  liste.replaceChildren(); liste.classList.toggle("a-choix", state.sujets.length > 0);
  const cherche = foldText($("sujetCherche").value);
  for (const t of D.themes) {
    if (state.hiddenThemes.has(t.id)) continue;
    const ici = [...sujets().values()].filter(s => s.t === t.id && s.page && (compte.get(s.id) || state.sujets.includes(s.id))
      && foldText(s.label + " " + t.label).includes(cherche));
    if (!ici.length) continue;
    const titre = creer("div", "legend-sous");
    titre.append(pictoEl(t.id), t.label);
    liste.append(titre);
    for (const s of ici) {
      const b = creer("button", "chip"); b.type = "button"; b.dataset.sujet = s.id;
      b.setAttribute("aria-pressed", String(state.sujets.includes(s.id))); designe(b, "s:" + s.id);
      b.title = "Clic : choisir ou retirer · Ctrl + clic : ce sujet seul";
      b.append(creer("span", "", s.label), creer("span", "n", String(compte.get(s.id) || 0)));
      b.addEventListener("click", e => choisirSujets(basculer(state.sujets, s.id, e.ctrlKey || e.metaKey)));
      liste.append(b);
    }
  }
  if (!liste.children.length) liste.append(creer("p", "muted", "Aucun sujet avec ces thèmes et ces candidats."));
  if (focus) liste.querySelector(`[data-sujet="${CSS.escape(focus)}"]`)?.focus({ preventScroll: true });
  $("sujetsHint").textContent = consigne(state.sujets.length, "tous les sujets", " La liste suit les thèmes et les candidats choisis.");
  $("sujetsOn").hidden = !state.sujets.length;
  $("sujetsNom").textContent = state.sujets.length ? nomSujets(state.sujets) : "Tous";
  $("sujetsBtn").classList.toggle("choisi", state.sujets.length > 0);
  $("sujetsBtn").classList.toggle("hidden", !sujets().size);
}
function initSujets() {
  $("sujetCherche").addEventListener("input", listeSujets);
  $("sujetsOn").addEventListener("click", () => choisirSujets([]));
}
