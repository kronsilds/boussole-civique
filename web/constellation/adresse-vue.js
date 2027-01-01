"use strict";
// ---------- Adresse de la vue et menu « Vue » ----------
// Les vues (#carte?x=eco&y=ecolo…) sont des états de la même page : seul « data » concerne le chargement.
// Les rubriques gardent leur ancre (#methode?x=eco…) pour retrouver la vue au retour.
// Noms masqués : ce qui désigne un candidat précis (fiche, étoile ou
// proposition ouverte, candidats comparés) n'est pas écrit, pour que l'adresse ne lève pas l'anonymat.
const HALOS = ["importance", "n", "rupture", "feasibility", "rights_income", "precision_llm"];
const VUE_STAT = { robust: "robuste", median: "mediane", mean: "moyenne" };
const VUE_OPTIONS = [["ponderer", "weighted"], ["centres", "centres"], ["etiquettes", "labels"], ["cadrer", "fit"], ["pictos", "pictos"], ["zones", "zonesMarges"], ["etoiles", "etoilesThemes"], ["vides", "axesVides"]];
// Vues prêtes : un nom et des paramètres d'adresse. Une vue dont un axe manque dans l'export n'est pas proposée.
const VUES_PRETES = [
  ["Tous les sujets", "affichage=sujet"],
  ["Économie", "affichage=rangees&x=eco"],
  ["Libertés et ordre", "affichage=rangees&x=soc"],
  ["Environnement", "affichage=rangees&x=ecolo"],
  ["Société", "affichage=rangees&x=culturel"],
  ["Immigration", "affichage=rangees&x=ouverture"],
  ["Europe ou nation", "affichage=rangees&x=sov"],
  ["Contre-pouvoirs", "affichage=rangees&x=inst"],
  ["Alliances", "affichage=rangees&x=inter"],
  ["Défense", "affichage=rangees&x=defense"],
  ["Vue d’ensemble", ""],
  ["Étoiles et thèmes", "etoiles=1"],
  ["Comparer à noms masqués", "noms=masques"],
  ["Travail et retraites", "x=eco&y=inst&themes=emploi,retraites&etoiles=1"],
  ["Logement et environnement", "x=eco&y=ecolo&themes=logement&etoiles=1"],
  ["Gauche – droite et Europe", "x=ideologie&y=sov"],
  ["Économie et environnement", "x=eco&y=ecolo"],
  ["Libertés et immigration", "x=soc&y=ouverture"],
  ["Contre-pouvoirs et libertés", "x=inst&y=soc"],
  ["Alliances et défense", "x=inter&y=defense"],
  ["Ampleur du changement et obstacles", "x=rupture&y=feasibility"],
  ["Écologie, énergie, agriculture", "x=eco&y=ecolo&themes=ecologie,energie,agriculture&etoiles=1"],
  ["Sécurité et immigration", "x=soc&y=ouverture&themes=securite,immigration&etoiles=1"],
  ["Europe, alliances et défense", "x=sov&y=inter&themes=europe,international&etoiles=1"],
];
const MES_VUES = "constellation-vues", MES_VUES_MAX = 30;
let DEPART = null, URL_T = 0;

function copieVue(s) {
  return { ...s, w: { ...s.w }, hiddenCands: new Set(s.hiddenCands), hiddenThemes: new Set(s.hiddenThemes), compare: [...s.compare],
    sujets: [...s.sujets], sort: { ...s.sort }, selected: s.selected ? { ...s.selected } : null };
}
// Paramètres d'adresse d'un réglage (écarts au départ), dans un ordre fixe : [[clé, valeur], …].
function paramsVue(s = state) {
  const d = DEPART, p = [], ids = [...CANDS.keys()];
  const sel = s.masked ? {} : (s.selected || {});
  const etoile = sel.star || "";
  // Candidat de la proposition ou de l'étoile ouverte : la lecture de l'adresse l'affiche d'office (retiré compris),
  // inutile donc d'écrire toute la liste des candidats pour lui.
  const implicite = (sel.star || "").split("|")[0];
  const cacheDepart = id => d.hiddenCands.has(id) && id !== implicite;
  for (const k of ["x", "y", "halo"]) if (s[k] !== d[k]) p.push([k, s[k]]);
  if (!s.masked && ids.some(id => s.hiddenCands.has(id) !== cacheDepart(id))) {
    const on = ids.filter(id => !s.hiddenCands.has(id));
    p.push(["candidats", on.length === ids.length ? "tous" : on.length ? on.join(",") : "aucun"]);
  }
  if (s.hiddenThemes.size) p.push(["themes", [...THEMES.keys()].filter(id => !s.hiddenThemes.has(id)).join(",") || "aucun"]);
  if (!s.masked && s.colorMode === "compare") p.push(["comparer", s.compare.join(",")]);
  if (s.scope === "n8") p.push(["propositions", "8"]);
  if (s.stat !== d.stat) p.push(["stat", VUE_STAT[s.stat]]);
  for (const [nom, k] of VUE_OPTIONS) if (s[k] !== d[k]) p.push([nom, s[k] ? "1" : "0"]);
  if (s.propsSujets) p.push(["points", "1"]);
  const w = Object.keys(d.w).filter(k => Math.abs(s.w[k] - d.w[k]) > 1e-9);
  if (w.length) p.push(["poids", w.map(k => k + ":" + Math.round(s.w[k] * 1000) / 1000).join(",")]);
  if (s.search) p.push(["recherche", s.search]);
  if (s.list) p.push(["vue", "liste"]);
  if (!s.themeCompare) p.push(["contexte", "seul"]);
  else if (s.themeCam === "theme") p.push(["contexte", "theme"]);
  if (s.list && s.tab === "props") p.push(["onglet", "propositions"]);
  if (s.list && (s.sort.key !== (s.tab === "props" ? "imp" : "n") || s.sort.dir !== -1))
    p.push(["tri", (s.sort.dir === -1 ? "-" : "") + s.sort.key]);
  if (s.selected?.theme) p.push(["themeOuvert", s.selected.theme]);
  if (s.masked) p.push(["noms", "masques"]);
  else if (sel.prop) {
    p.push(["proposition", sel.prop]);
    if (sel.ensemble) p.push(["cadre", "ensemble"]);
  }
  else if (etoile) p.push(["etoile", etoile.replace("|", ":")]);
  else if (sel.cand) p.push(["fiche", sel.cand]);
  if (s.sujets.length) {  // avec les axes : sinon ceux du sujet les remplaceraient à la relecture du lien
    for (const k of ["x", "y"]) if (!p.some(e => e[0] === k)) p.push([k, s[k]]);
    p.push(["sujet", s.sujets.join(",")]);
  }
  if (s.affichage) p.push(["affichage", s.affichage]);
  return p;
}
// Virgules, deux-points et barres obliques restent lisibles dans l'adresse.
const serialiser = p => p.map(([k, v]) => k + "=" + encodeURIComponent(v).replace(/%2C/gi, ",").replace(/%3A/gi, ":").replace(/%2F/gi, "/")).join("&");
// Réglage décrit par une adresse, à partir du départ ; toute valeur inconnue est ignorée.
function lireVue(qs) {
  const s = copieVue(DEPART), q = new URLSearchParams(qs);
  const axe = k => (k && AXES[k] && !AXES[k].haloOnly ? k : null);
  const liste = (v, connus) => String(v || "").split(",").map(x => x.trim()).filter(x => connus.has(x));
  if (axe(q.get("x"))) s.x = q.get("x");
  if (axe(q.get("y"))) s.y = q.get("y");
  if (HALOS.includes(q.get("halo")) && AXES[q.get("halo")]) s.halo = q.get("halo");
  if (q.has("candidats")) {  // « tous » : retirés compris ; « aucun » : personne
    const v = q.get("candidats"), on = new Set(v === "tous" ? CANDS.keys() : liste(v, CANDS));
    s.hiddenCands = new Set([...CANDS.keys()].filter(id => !on.has(id)));
  }
  if (q.has("themes")) { const on = new Set(liste(q.get("themes"), THEMES)); s.hiddenThemes = new Set([...THEMES.keys()].filter(id => !on.has(id))); }  // « aucun » : liste vide
  if (q.has("comparer")) { s.colorMode = "compare"; s.compare = [...new Set(liste(q.get("comparer"), CANDS))].slice(0, 3); for (const id of s.compare) s.hiddenCands.delete(id); }
  if (q.get("propositions") === "8") s.scope = "n8";
  const stat = Object.keys(VUE_STAT).find(k => VUE_STAT[k] === q.get("stat")); if (stat) s.stat = stat;
  for (const [nom, k] of VUE_OPTIONS) if (q.get(nom) === "1" || q.get(nom) === "0") s[k] = q.get(nom) === "1";
  s.propsSujets = q.get("points") === "1";  // rangées, thème ouvert : les propositions de chaque sujet
  for (const paire of String(q.get("poids") || "").split(",")) {
    const [k, v] = paire.split(":"), n = Number(v);
    if (Object.prototype.hasOwnProperty.call(s.w, k) && v !== "" && isFinite(n) && n >= 0 && n <= 3) s.w[k] = n;
  }
  if (q.get("recherche")) s.search = q.get("recherche").trim().slice(0, 200);
  // Un ancien lien sens=1 restaure le texte, sans autoriser un nouvel envoi.
  s.sujets = [...new Set(liste(q.get("sujet"), sujets()))];
  if (s.sujets.length && !q.has("x") && !q.has("y")) [s.x, s.y] = meilleursAxes(s.sujets);
  if (s.x === s.y) s.y = s.x === DEPART.y ? DEPART.x : DEPART.y;
  s.affichage = ["sujet", "rangees", "carte"].includes(q.get("affichage")) ? q.get("affichage") : "";
  s.list = q.get("vue") === "liste" && s.affichage !== "sujet";
  s.themeCompare = q.get("contexte") !== "seul";
  s.themeCam = q.get("contexte") === "theme" ? "theme" : "cadree";
  if (s.list && q.get("onglet") === "propositions") { s.tab = "props"; s.sort = { key: "imp", dir: -1 }; }
  const tri = /^(-?)(cand|theme|n|mx|my|halo|title|vx|vy|imp|prec|prox)$/.exec(q.get("tri"));
  if (s.list && tri) s.sort = { key: tri[2], dir: tri[1] ? -1 : 1 };
  s.masked = q.get("noms") === "masques";
  const ouvert = q.get("themeOuvert");
  if (s.affichage !== "sujet" && !s.list && !s.sujets.length && THEMES.has(ouvert)) s.selected = { theme: ouvert };
  if (!s.masked) {
    const demandee = PAR_UID.get(q.get("proposition")), prop = porteuse(demandee);  // une reprise ouvre sa fiche de référence
    const [c, t] = String(q.get("etoile") || "").split(":");
    const carte = !s.list && (s.affichage ? s.affichage === "carte" : !s.sujets.length || deuxAxes(s.sujets));
    if (prop) {  // une proposition partagée s'affiche, même si son candidat ou son thème était masqué
      const key = prop.c + "|" + prop.t;
      s.selected = { prop: prop.id, star: key };
      if (q.get("cadre") === "ensemble") s.selected.ensemble = true;
      if (ouvert === prop.t && !s.sujets.length && !s.list && s.affichage !== "sujet") s.selected.theme = ouvert;
      s.zoom = carte && !s.selected.ensemble && !s.selected.theme ? key : null;
      s.hiddenCands.delete(prop.c); s.hiddenThemes.delete(prop.t);
    } else if (CANDS.has(c) && THEMES.has(t)) {
      const key = c + "|" + t;
      s.selected = { star: key }; s.zoom = carte ? key : null;
      s.hiddenCands.delete(c); s.hiddenThemes.delete(t);
    } else if (CANDS.has(q.get("fiche"))) s.selected = { cand: q.get("fiche") };
    else if (demandee && CANDS.has(demandee.c)) s.selected = { cand: demandee.c };  // texte sans mesure : hors de la carte
  }
  return s;
}
const signatureVue = s => serialiser(paramsVue(s.affichage === "carte" && !s.sujets.length ? { ...s, affichage: "" } : s));
const normaliserVue = qs => signatureVue(lireVue(qs));
// Les commandes reprennent le réglage (au chargement et quand une vue est choisie).
function syncControles() {
  $("axisX").value = state.x; $("axisY").value = state.y; $("axisHalo").value = state.halo;
  $("scope").value = state.scope; $("stat").value = state.stat;
  for (const [, k] of VUE_OPTIONS) $(k).checked = state[k];
  $("search").value = state.search;
  for (const id of ["axisX", "axisY"]) $(id).title = aideAxe($(id).value);
  $("weights").replaceChildren(); buildWeights();
  syncMasque(); syncView();
}
function appliquerVue(qs) {
  const masque = state.masked, suivante = lireVue(qs);
  if (!masque && !suivante.masked && !suivante.list && !suivante.sujets.length && (!suivante.affichage || suivante.affichage === "carte")
    && (state.x !== suivante.x || state.y !== suivante.y)) GLISSEMENT = positionsEtoiles();
  Object.assign(state, suivante);
  FILTRE_SUJET = ""; SENS_MESSAGE = ""; ORDRE = [...state.compare];
  if (state.masked && !masque) buildMask();
  AXES_AVANT = state.sujets.length ? { x: DEPART.x, y: DEPART.y } : null;
  if (CHOIX) fermerChoix(false);
  syncControles();
  USER_CAM = false; PENDING = null;
  render(); markSelectedCand();
  ecrireUrl();
}
// Anciens liens /?fiche=… et /?x=…#methode compris. Les valeurs sont encodées par serialiser.
function requeteVue() {
  const i = location.hash.indexOf("?");
  return i < 0 ? location.search.slice(1) : location.hash.slice(i + 1);
}
// Une entrée par niveau ou vue, sans encombrer l’historique à chaque frappe.
let DERNIER_NIVEAU = null, DERNIERE_RECHERCHE = null;
function planUrl() {
  if (!DEPART) return;
  clearTimeout(URL_T);
  URL_T = setTimeout(ecrireUrl, document.activeElement === $("search") ? 140 : 0);
}
function revenirAdresse() {
  if (!DEPART) return;
  // Les liens internes vers une rubrique ne précisent que son ancre.
  if (pageCourante() && !location.hash.includes("?")) { ecrireUrl(); return; }
  const qs = requeteVue();
  if (qs === DERNIERE_RECHERCHE) return;
  clearTimeout(URL_T);
  DERNIER_NIVEAU = null;
  appliquerVue(qs);
  allerQuestion(new URLSearchParams(qs).get("question"));
}
function adresseVue() {
  const data = DATA_PARAM ? "?" + serialiser([["data", DATA_PARAM]]) : "";
  const params = paramsVue();
  const demande = new URLSearchParams(requeteVue());
  if (demande.has("question") && state.selected?.prop && demande.get("proposition") === state.selected.prop
      && demande.get("sujet") === state.sujets.join(",") && state.affichage === "sujet") {
    params.push(["question", demande.get("question")]);
  }
  const qs = serialiser(params);
  const ancre = location.hash.startsWith("#carte?") ? "" : location.hash.split("?")[0];
  return location.pathname + data + (qs ? (ancre || "#carte") + "?" + qs : ancre);
}
function ecrireUrl() {
  if (!DEPART) return;
  clearTimeout(URL_T);
  const url = adresseVue();
  const niveau = JSON.stringify([state.affichage, state.list, state.sujets, choisisThemes(), state.masked ? null : state.selected]);
  if (url !== location.pathname + location.search + location.hash) {
    const pas = DERNIER_NIVEAU !== null && DERNIER_NIVEAU !== niveau && !VISITE && !pageCourante()
      && !state.masked && document.activeElement !== $("search");
    try {
      if (pas) history.pushState(null, "", url);
      else history.replaceState(history.state, "", url);
    } catch {}
  }
  DERNIER_NIVEAU = niveau; DERNIERE_RECHERCHE = requeteVue();
  const retour = location.hash.includes("?") ? "#carte?" + DERNIERE_RECHERCHE : "#";
  for (const a of document.querySelectorAll('a.page-retour, header a[data-page=""]')) a.href = retour;
  const nom = nomVue();
  $("vuesNom").textContent = nom;
  $("vuesBtn").title = `Vues et partage · vue affichée : ${nom}`;
  const lien = $("vuesLien"); if (lien) lien.value = location.href;
  mesureEtat();  // mesure d'audience (mesure.js) : inerte tant que le serveur ne l'ouvre pas
}
function lireMesVues() {
  try { const v = JSON.parse(localStorage.getItem(MES_VUES) || "[]"); return Array.isArray(v) ? v.filter(x => x && typeof x.nom === "string" && typeof x.qs === "string") : []; }
  catch { return []; }
}
function ecrireMesVues(v) { try { localStorage.setItem(MES_VUES, JSON.stringify(v)); return true; } catch { return false; } }
const vueValide = qs => { const q = new URLSearchParams(qs); return ["x", "y"].every(k => !q.has(k) || (AXES[q.get(k)] && !AXES[q.get(k)].haloOnly)); };
// Nom de la vue affichée : une vue prête ou enregistrée qui donne exactement ce réglage, sinon « Vue libre ».
function nomVue() {
  const ici = signatureVue(state);
  const perso = lireMesVues().find(v => normaliserVue(v.qs) === ici);
  if (perso) return perso.nom;
  return VUES_PRETES.find(([, qs]) => vueValide(qs) && normaliserVue(qs) === ici)?.[0] || "Personnalisée";
}
// Une ligne qui dit ce que montre une vue : axes, thèmes, candidats, réglages notables.
function decrireVue(qs) {
  const s = lireVue(qs);
  const parts = [s.affichage === "sujet" ? "Sujet" : s.affichage === "rangees" ? `Rangées · ${uiOf(s.x).title}`
    : `Carte · ${uiOf(s.x).title} × ${uiOf(s.y).title}`];
  if (s.sujets.length) parts.push(nomSujets(s.sujets));
  const themes = [...THEMES.keys()].filter(id => !s.hiddenThemes.has(id));
  if (themes.length < THEMES.size) parts.push(themes.length <= 3 ? themes.map(themeName).join(", ") : `${themes.length} thèmes`);
  const cands = [...CANDS.keys()].filter(id => !s.hiddenCands.has(id));
  if (cands.length !== [...CANDS.keys()].filter(id => !DEPART.hiddenCands.has(id)).length || cands.some(id => DEPART.hiddenCands.has(id)))
    parts.push(cands.length === 1 ? (s.masked ? "1 candidat" : CANDS.get(cands[0]).name) : `${cands.length} candidats`);
  if (s.colorMode === "compare") parts.push("comparaison");
  if (s.scope === "n8") parts.push("8 propositions par thème");
  if (s.search) parts.push(`« ${s.search} »`);
  if (s.masked) parts.push("noms masqués");
  if (s.list) parts.push("liste");
  return parts.join(" · ");
}
// Un seul menu de sélection, ancré au filtre qui l’a ouvert.
let CHOIX = null;  // null (fermé), "cands", "themes" ou "sujets"
// liste choisie : [onglet, contenu, bouton de la barre]
const ONGLETS = { cands: ["ongletCands", "choixCands", "candsBtn"], themes: ["ongletThemes", "choixThemes", "themesBtn"], sujets: ["ongletSujets", "choixSujets", "sujetsBtn"] };
function ouvrirChoix(liste) {
  $("vues").open = false; $("settingsPanel").open = false;
  CHOIX = CHOIX === liste ? null : liste;
  syncChoix();
  if (CHOIX && LAST_TYPE === "key") $(ONGLETS[CHOIX][0]).focus({ preventScroll: true });
}
function fermerChoix(focus) {
  const b = $("choixPanneau").ancre;
  CHOIX = null; syncChoix();
  if (focus) b?.focus({ preventScroll: true });
}
function partirDuChoix(e) {
  if (!CHOIX || VISITE || (e.type === "keydown" && e.key !== "Enter" && e.key !== " ")) return;
  if (!e.target.closest?.(".menu-btn, .cmp-bandeau, #choixPanneau")) fermerChoix(false);
}
function syncChoix() {
  $("choixPanneau").classList.toggle("hidden", !CHOIX);
  for (const [liste, [onglet, contenu, barre]] of Object.entries(ONGLETS)) {
    $(contenu).hidden = CHOIX !== liste;
    $(onglet).setAttribute("aria-pressed", String((CHOIX || "cands") === liste));
    $(barre).setAttribute("aria-expanded", String(CHOIX === liste));
  }
  if (!CHOIX) finApercu();
  else {
    const bouton = $(ONGLETS[CHOIX][2]);
    placerMenu($("choixPanneau"), bouton.offsetWidth ? bouton : $("reglagesBtn"));
  }
}
function initMenus() {
  for (const [liste, [onglet, , barre]] of Object.entries(ONGLETS)) {
    $(barre).addEventListener("click", () => ouvrirChoix(liste));
    $(onglet).addEventListener("click", () => { CHOIX = liste; syncChoix(); });
  }
  $("choixFermer").addEventListener("click", () => fermerChoix(true));
  $("choixPanneau").addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); fermerChoix(true); } });
  document.addEventListener("click", partirDuChoix, true);  // en capture : des marques du graphique arrêtent la propagation
  document.addEventListener("keydown", partirDuChoix, true);
  // Aperçu des listes (apercuChoix) : en quittant la liste, la vue revient à son cadrage d'avant.
  for (const id of ["legend", "themeLegend"]) {
    $(id).addEventListener("pointerleave", e => { if (e.pointerType !== "touch") finApercu(); });
    // clavier : la liste est reconstruite à chaque choix (le focus revient sur la puce) ; on regarde où il est après coup
    $(id).addEventListener("focusout", () => { if (LAST_TYPE === "key") setTimeout(() => { if (!$(id).contains(document.activeElement)) finApercu(); }, 0); });
  }
}
// Comparaison : les autres candidats sont masqués, ou montrés en gris (bouton du bandeau).
const autresEnGris = () => [...CANDS.keys()].some(id => !state.compare.includes(id) && !state.hiddenCands.has(id));
function initVues() {
  initMenus();
  window.addEventListener("popstate", revenirAdresse);
  window.addEventListener("hashchange", revenirAdresse);
  for (const { id, label } of sujetsAvecQuestion()) {
    const [x, y] = meilleursAxes([id]);
    VUES_PRETES.push([label, `affichage=sujet&sujet=${id}&x=${x}&y=${y}`]);
  }
  const vues = $("vues");
  vues.addEventListener("toggle", () => {
    if (!vues.open) return;
    remplirVues();
  });

  document.addEventListener("keydown", e => { if (e.key === "Escape" && vues.open) { e.preventDefault(); vues.open = false; $("vuesBtn").focus(); } });
  $("vuesNom").textContent = nomVue();
}
function remplirVues() {
  ecrireUrl();
  const box = $("vuesPanneau"), ici = signatureVue(state);
  box.replaceChildren();
  const section = titre => {
    const h = document.createElement("h3"); h.textContent = titre;
    const ul = document.createElement("ul"); box.append(h, ul); return ul;
  };
  const ligne = (ul, nom, qs, supprimer) => {
    const li = document.createElement("li");
    const b = document.createElement("button"); b.type = "button"; b.className = "vue-choix";
    b.setAttribute("aria-pressed", String(normaliserVue(qs) === ici));
    const n = document.createElement("span"); n.className = "vue-nom"; n.textContent = nom;
    const st = sujets().get(new URLSearchParams(qs).get("sujet"));
    if (st) n.prepend(pictoEl(st.t));
    b.append(n);
    if (supprimer || !qs || qs.includes("themes=")) b.append(creer("span", "vue-desc", decrireVue(qs)));
    b.addEventListener("click", () => {
      appliquerVue(!supprimer && state.masked ? qs + "&noms=masques" : qs);
      feuilleReglages(false);
      requestAnimationFrame(() => vueActive().scrollIntoView({ block: "start" }));
      (UNE_COLONNE.matches ? $("reglagesBtn") : $("vuesBtn")).focus({ preventScroll: true });
    });
    li.append(b);
    if (supprimer) {
      const x = document.createElement("button"); x.type = "button"; x.className = "vue-suppr"; x.textContent = "×";
      x.title = `Supprimer la vue « ${nom} »`; x.setAttribute("aria-label", x.title);
      x.addEventListener("click", e => { e.stopPropagation(); supprimer(); });
      li.append(x);
    }
    ul.append(li);
  };
  const mes = lireMesVues();
  if (mes.length) {
    const ul = section("Mes vues (gardées dans ce navigateur)");
    mes.forEach((v, i) => ligne(ul, v.nom, v.qs, () => { mes.splice(i, 1); ecrireMesVues(mes); remplirVues(); $("vuesNom").textContent = nomVue(); }));
  }
  const groupes = creer("div", "vues-groupes");
  for (const [id, titre] of [["sujet", "Sujet"], ["rangees", "Rangées"], ["carte", "Carte"]]) {
    const groupe = creer("details"), resume = creer("summary");
    resume.innerHTML = dessinIcone(id === "carte" ? "constellation" : id);
    resume.append(titre);
    groupe.open = id === forme();
    const ul = creer("ul");
    for (const [nom, qs] of VUES_PRETES) {
      if (vueValide(qs) && (new URLSearchParams(qs).get("affichage") || "carte") === id) ligne(ul, nom, qs);
    }
    resume.append(creer("span", "muted", String(ul.childElementCount)));
    groupe.append(resume, ul); groupes.append(groupe);
  }
  box.append(groupes);
  const act = document.createElement("div"); act.className = "vues-actions";
  const msg = document.createElement("div"); msg.className = "vues-msg"; msg.setAttribute("aria-live", "polite");
  // Lien de la vue affichée, à copier.
  const lib = document.createElement("label"); lib.htmlFor = "vuesLien"; lib.textContent = "Partager cette vue";
  const l1 = document.createElement("div"); l1.className = "vues-ligne";
  const lien = document.createElement("input"); lien.type = "text"; lien.id = "vuesLien"; lien.readOnly = true; lien.value = location.href;
  lien.addEventListener("focus", () => lien.select());
  const copier = document.createElement("button"); copier.type = "button"; copier.textContent = "Copier";
  copier.addEventListener("click", async () => {
    ecrireUrl(); lien.value = location.href;
    let ok = false;
    try { await navigator.clipboard.writeText(location.href); ok = true; } catch {}
    if (!ok) { lien.focus(); lien.select(); try { ok = document.execCommand("copy"); } catch {} }
    msg.textContent = ok ? "Lien copié." : "Copie impossible ici : sélectionnez le lien et copiez-le.";
  });
  l1.append(lien, copier);
  // Enregistrer la vue affichée sous un nom (localStorage : ce navigateur seulement).
  const form = document.createElement("form"); form.className = "vues-ligne";
  const nom = document.createElement("input"); nom.type = "text"; nom.maxLength = 60; nom.required = true;
  nom.placeholder = "Nom de la vue"; nom.setAttribute("aria-label", "Nom de la vue à enregistrer");
  const enr = document.createElement("button"); enr.type = "submit"; enr.textContent = "Enregistrer";
  form.append(nom, enr);
  form.addEventListener("submit", e => {
    e.preventDefault();
    const n = nom.value.trim().slice(0, 60); if (!n) return;
    const liste = lireMesVues().filter(v => v.nom !== n);
    liste.push({ nom: n, qs: serialiser(paramsVue()) });
    if (!ecrireMesVues(liste.slice(-MES_VUES_MAX))) { msg.textContent = "Ce navigateur n’accepte pas l’enregistrement ; le lien reste valable."; return; }
    remplirVues(); $("vuesNom").textContent = nomVue();
    $("vuesPanneau").querySelector(".vues-msg").textContent = `Vue « ${n} » enregistrée.`;
  });
  act.append(lib, l1, form, msg);
  if (state.masked) act.append(creer("small", "", "Noms masqués : ni la fiche ni le choix de candidats ne sont enregistrés dans le lien."));
  box.prepend(act);
}
