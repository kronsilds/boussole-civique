"use strict";
// ---------- Mesure d'audience agrégée, sans cookie ni identifiant (mesure_2027.py, docs/notes/mesure_audience_2027.md) ----------
// Inerte sans la balise <meta name="atlas-mesure"> que le serveur n'ajoute qu'avec --mesure. Elle ne compte rien non plus :
// hors des hôtes de la balise (copie locale, aperçu), dans un navigateur piloté (tests), quand le navigateur demande de ne pas
// être suivi (Do Not Track, Global Privacy Control), ou après un refus dans les mentions légales (gardé dans ce navigateur).
// Elle n'envoie que des compteurs d'une liste fermée, recopiée de mesure_2027.EVENEMENTS (un test vérifie qu'elles
// concordent) : ni candidat, ni thème, ni sujet, ni proposition, ni texte tapé, ni adresse de page, ni site d'origine.
// Une action compte si elle vient d'un geste de la personne (clic, touche, choix dans une liste) et change vraiment ce qui
// est affiché ; un changement fait par le code (chargement d'un lien, visite guidée, effet de bord d'une autre action) ne
// compte pas. Les compteurs partent par paquets, sans ordre ni heure. Tout échec est ignoré : la page ne l'attend jamais.
const MESURE_EVENEMENTS = {
  vue: ["accueil", "vue_precise", "rubrique", "candidats", "candidat", "candidat_theme", "themes", "theme", "sujet", "presse", "autre"],
  provenance: ["direct", "interne", "moteur", "assistant", "linkedin", "facebook", "x", "autre_reseau", "presse", "autre"],
  affichage: ["sujet", "rangees", "carte", "liste"],
  fiche: ["proposition", "pastille", "candidat", "theme"],
  source: ["document", "passage"],
  recherche: ["mots", "sens"],
  filtre: ["candidats", "comparaison", "themes", "sujets", "axes", "halo", "propositions", "options", "poids", "tri"],
  partage: ["lien"],
  noms_masques: ["active", "desactive"],
  rubrique: ["avertissement", "methode", "coulisses", "journal", "sources", "contribuer", "mentions"],
  outil: ["visite", "aide", "vue_prete", "vue_mienne", "vue_enregistree"],
  accueil: ["chercher", "rangees", "carte", "lire", "comparer", "visite"],
};
const MESURE_CLES = new Set(Object.entries(MESURE_EVENEMENTS).flatMap(([e, vs]) => vs.map(v => e + "." + v)));
const MESURE_REFUS = "atlas-mesure";   // localStorage : "refus" = ce navigateur ne compte pas
const MESURE_DELAI = 5000, MESURE_GESTE = 2500, MESURE_ECART = 2000;
// Famille de la commande touchée : un changement d'état ne compte que pour la commande qui l'a demandé (plus précis d'abord).
const MESURE_FAMILLES = [
  ["#accueil", "accueil"], ["#vuesPanneau, #vuesBtn", "vues"],
  ["#niveauChoix, #viewToggle", "affichage"], ["#masked", "noms"],
  ["#legend, #allOn, #ongletCands, .cmp-bandeau", "candidats"], ["#themeLegend, #themesOn, #ongletThemes", "themes"],
  ["#sujetLegend, #sujetsOn, #sujetCherche, #ongletSujets", "sujets"],
  ["#axisX, #axisY, .axe-choix, .axe-bouton, #axePop, .sl-choix", "axes"], ["#axisHalo", "halo"], ["#scope", "propositions"],
  ["#weights", "poids"], ["#table thead, #tabStars, #tabProps", "tri"], ["#settingsPanel", "options"],
  ["#search, #modeRecherche, #sensBtn", "recherche"],
];
const MESURE_FILTRES = ["candidats", "themes", "sujets", "axes", "halo", "propositions", "options", "poids", "tri"];
// Liens vers un document source (fiche, pages fixes, page Sources) ; les autres liens sortants ne sont pas comptés.
const MESURE_SOURCES = ".fiche-source, .source, .passages, #page-sources, #page-journal";
// Provenance : seul le nom d'hôte du référent est lu, dans le navigateur, puis réduit à une famille.
const MESURE_PROVENANCES = [
  ["assistant", ["chatgpt.com", "chat.openai.com", "perplexity.ai", "gemini.google.com", "copilot.microsoft.com", "claude.ai",
    "chat.mistral.ai", "you.com", "chat.deepseek.com"]],
  ["moteur", ["google.", "bing.com", "duckduckgo.com", "qwant.com", "ecosia.org", "search.yahoo.", "yahoo.com", "startpage.com",
    "search.brave.com", "yandex.", "baidu.com", "lilo.org", "kagi.com", "search.lilo.org"]],
  ["linkedin", ["linkedin.com", "lnkd.in"]],
  ["facebook", ["facebook.com", "fb.com", "fb.me", "messenger.com"]],
  ["x", ["x.com", "twitter.com", "t.co"]],
  ["autre_reseau", ["instagram.com", "threads.net", "threads.com", "bsky.app", "mastodon.social", "mastodon.online", "reddit.com",
    "youtube.com", "youtu.be", "tiktok.com", "whatsapp.com", "t.me", "telegram.org", "discord.com", "snapchat.com", "pinterest.",
    "tumblr.com"]],
  ["presse", ["lemonde.fr", "lefigaro.fr", "liberation.fr", "leparisien.fr", "francetvinfo.fr", "franceinfo.fr", "radiofrance.fr",
    "franceinter.fr", "franceculture.fr", "francebleu.fr", "ici.fr", "rfi.fr", "france24.com", "tf1info.fr", "lci.fr", "bfmtv.com",
    "rmc.bfmtv.com", "europe1.fr", "rtl.fr", "cnews.fr", "lejdd.fr", "20minutes.fr", "ouest-france.fr", "sudouest.fr",
    "ladepeche.fr", "lavoixdunord.fr", "ledauphine.com", "leprogres.fr", "letelegramme.fr", "nicematin.com", "midilibre.fr",
    "lindependant.fr", "lamontagne.fr", "lalsace.fr", "dna.fr", "estrepublicain.fr", "republicain-lorrain.fr", "courrier-picard.fr",
    "paris-normandie.fr", "actu.fr", "lexpress.fr", "lepoint.fr", "nouvelobs.com", "marianne.net", "mediapart.fr", "humanite.fr",
    "la-croix.com", "lesechos.fr", "latribune.fr", "challenges.fr", "huffingtonpost.fr", "slate.fr", "valeursactuelles.com",
    "causeur.fr", "lopinion.fr", "telerama.fr", "courrierinternational.com", "alternatives-economiques.fr", "reporterre.net",
    "basta.media", "publicsenat.fr", "lcp.fr", "arte.tv", "tv5monde.com", "konbini.com", "brut.media", "numerama.com", "next.ink",
    "contexte.com", "acteurspublics.fr", "lagazettedescommunes.com", "rtbf.be", "lesoir.be", "lalibre.be", "letemps.ch", "rts.ch",
    "ledevoir.com", "radio-canada.ca", "afp.com", "mediacites.fr", "politis.fr", "atlantico.fr", "frontpopulaire.fr", "blast-info.fr",
    "streetpress.com", "lepetitjournal.com"]],
];
const MESURE = (() => {
  const m = { ouverte: false, actif: false, raison: "fermee", file: new Map(), minuterie: 0, appareil: "ordinateur", geste: null,
    base: null, episode: false, recherche: 0, derniers: new Map(), copie: 0 };
  const balise = document.querySelector('meta[name="atlas-mesure"]');
  if (!balise) return m;
  const reglage = Object.fromEntries(String(balise.content).split(";").map(x => x.split("=")));
  const hotes = String(reglage.hotes || "").split(",").filter(Boolean);
  m.ouverte = true;
  m.raison = !hotes.includes(location.hostname) ? "hote"
    : navigator.webdriver && reglage.automates !== "1" ? "automate"
    : mesureNePasSuivre() ? "nepassuivre"
    : mesureRefusee() ? "refus" : "";
  m.actif = !m.raison;
  return m;
})();
function mesureNePasSuivre() {
  const dnt = navigator.doNotTrack || window.doNotTrack || navigator.msDoNotTrack;
  return dnt === "1" || dnt === "yes" || navigator.globalPrivacyControl === true;
}
function mesureRefusee() { try { return localStorage.getItem(MESURE_REFUS) === "refus"; } catch { return false; } }

// Compteur d'une liste fermée : toute autre clé est ignorée.
function mesurer(evenement, valeur) {
  if (!MESURE.actif) return;
  const cle = evenement + "." + valeur;
  if (!MESURE_CLES.has(cle)) return;
  MESURE.file.set(cle, Math.min((MESURE.file.get(cle) || 0) + 1, 20));
  if (!MESURE.minuterie) MESURE.minuterie = setTimeout(mesureEnvoyer, MESURE_DELAI);
}
// Seulement si la personne vient d'agir (clic, touche, choix) : pas pour ce que la page fait seule au chargement.
function mesurerGeste(evenement, valeur) {
  if (MESURE.geste && performance.now() - MESURE.geste.t < MESURE_GESTE) mesurer(evenement, valeur);
}
function mesureEnvoyer() {
  clearTimeout(MESURE.minuterie); MESURE.minuterie = 0;
  if (!MESURE.actif || !MESURE.file.size) { MESURE.file.clear(); return; }
  const corps = JSON.stringify({ v: 1, a: MESURE.appareil, e: Object.fromEntries(MESURE.file) });
  MESURE.file.clear();
  try {
    fetch("/api/mesure", { method: "POST", keepalive: true, credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer",
      headers: { "Content-Type": "application/json", "X-Boussole": "1" }, body: corps })
      .then(r => { if (r.status === 404) MESURE.actif = false; }, () => {});
  } catch {}
}

// Catégorie de la page ouverte, jamais son adresse : « candidat », pas lequel.
function mesurePage() {
  const chemin = location.pathname, seg = chemin.split("/").filter(Boolean);
  if (["/", "/index.html", "/web/constellation_2027.html"].includes(chemin)) {
    const ancre = location.hash.slice(1).split("?")[0];
    if (ancre && ancre !== "carte") return "rubrique";
    return location.hash.includes("?") || location.search.length > 1 ? "vue_precise" : "accueil";
  }
  if (seg[0] === "candidats") return ["candidats", "candidat", "candidat_theme"][Math.min(seg.length, 3) - 1];
  if (seg[0] === "themes") return ["themes", "theme", "sujet"][Math.min(seg.length, 3) - 1];
  return seg[0] === "presse" ? "presse" : "autre";
}
function mesureProvenance() {
  let hote = "";
  try { hote = new URL(document.referrer).hostname; } catch {}
  return mesureFamilleHote(hote);
}
function mesureFamilleHote(hote) {
  hote = String(hote || "").toLowerCase();
  if (!hote) return "direct";
  if (hote === location.hostname) return "interne";
  hote = hote.replace(/^(www|m|l|lm|mobile|amp)\./, "");
  const correspond = motif => motif.endsWith(".") ? hote.startsWith(motif) || hote.includes("." + motif) : hote === motif || hote.endsWith("." + motif);
  for (const [famille, motifs] of MESURE_PROVENANCES) if (motifs.some(correspond)) return famille;
  return "autre";
}
// Trois familles d'appareil, d'après la largeur de la fenêtre et le type de pointeur.
function mesureAppareil() {
  const large = window.innerWidth || 1200, doigt = matchMedia("(pointer: coarse)").matches;
  return large < 700 ? "mobile" : doigt && large < 1200 ? "tablette" : "ordinateur";
}

// Geste de la personne : famille de la commande touchée. Glisser un curseur ne fait qu'un geste ; Tab, Maj… aucun. Un champ
// de texte émet « change » quand il perd le focus, au clic suivant : ce n'est pas un geste, il effacerait celui du clic.
function mesureGeste(e) {
  if (!e.isTrusted || (e.type === "keydown" && ["Tab", "Shift", "Control", "Alt", "Meta", "CapsLock"].includes(e.key))) return;
  const cible = e.target instanceof Element ? e.target : null;
  if (e.type === "change" && cible?.matches("input[type=text], input[type=search], input:not([type]), textarea")) return;
  const famille = cible ? (MESURE_FAMILLES.find(([sel]) => cible.closest(sel)) || [])[1] || null : null;
  MESURE.geste = { t: performance.now(), famille, lien: !!cible?.closest("a[href]"), comptes: new Set() };
}
// Un même compteur, une fois par geste ; un filtre ou un affichage, au plus une fois toutes les deux secondes.
function mesureCompter(evenement, valeur, ecart = 0) {
  const cle = evenement + "." + valeur, g = MESURE.geste, t = performance.now();
  if (g.comptes.has(cle) || (ecart && t - (MESURE.derniers.get(cle) || -1e9) < ecart)) return;
  g.comptes.add(cle); MESURE.derniers.set(cle, t);
  mesurer(evenement, valeur);
}
// Ce que montre la constellation, gardé en mémoire dans le navigateur pour voir ce qui change ; jamais envoyé.
function mesureInstantane() {
  const s = state, sel = s.selected;
  const fiche = !sel ? null : sel.prop ? ["proposition", sel.prop] : sel.star ? ["pastille", sel.star] : sel.cand ? ["candidat", sel.cand]
    : sel.theme ? ["theme", sel.theme] : null;
  return {
    affichage: s.list ? "liste" : forme(), fiche: fiche ? fiche[0] : "", ficheCle: fiche ? fiche.join("|") : "",
    candidats: [...s.hiddenCands].sort().join(), comparaison: s.colorMode === "compare", themes: [...s.hiddenThemes].sort().join(),
    sujets: s.sujets.join(), axes: s.x + "|" + s.y, halo: s.halo, propositions: s.scope + "|" + s.propsSujets,
    options: [s.stat, s.themeCompare, s.themeCam, ...VUE_OPTIONS.map(([, k]) => s[k])].join(), poids: JSON.stringify(s.w),
    tri: [s.list, s.tab, s.sort.key, s.sort.dir].join(), recherche: s.search, sens: s.sens, masque: s.masked,
    rubrique: pageCourante() || "",
  };
}
// Appelée après chaque écriture de l'adresse de la vue (ecrireUrl) : compte ce qu'un geste vient de changer.
function mesureEtat() {
  if (!MESURE.actif) return;
  try {
    const ici = mesureInstantane(), avant = MESURE.base;
    MESURE.base = ici;
    if (!avant || VISITE) return;
    const g = MESURE.geste, recent = g && performance.now() - g.t < MESURE_GESTE, change = k => ici[k] !== avant[k];
    // Recherche par les mots : une fois par recherche, quand la frappe s'arrête ; elle recommence quand le champ est vidé.
    if (!ici.recherche || ici.sens) { MESURE.episode = false; clearTimeout(MESURE.recherche); }
    else if (change("recherche") && !MESURE.episode && recent && g.famille === "recherche") {
      clearTimeout(MESURE.recherche);
      MESURE.recherche = setTimeout(() => {
        if (state.search && !state.sens && !MESURE.episode) { MESURE.episode = true; mesurer("recherche", "mots"); }
      }, 1200);
    }
    if (!recent) return;
    const fiche = ici.ficheCle && change("ficheCle"), rubrique = ici.rubrique && change("rubrique");
    const affichage = change("affichage") && g.famille === "affichage";
    if (affichage) mesureCompter("affichage", ici.affichage, MESURE_ECART);
    if (fiche) mesureCompter("fiche", ici.fiche);
    if (rubrique && g.lien) mesureCompter("rubrique", ici.rubrique);  // par un lien de la page, pas par l'adresse tapée
    if (change("masque") && g.famille === "noms") mesureCompter("noms_masques", ici.masque ? "active" : "desactive", MESURE_ECART);
    // Un filtre compte pour sa propre commande, ou pour un geste sans commande connue (pastille, puce d'une fiche) qui n'a
    // ni ouvert une fiche ni changé d'affichage : ouvrir une proposition peut afficher son candidat, sans être un filtre.
    const libre = g.famille === null && !fiche && !rubrique && !affichage;
    for (const f of MESURE_FILTRES) {
      if (!change(f) || (f === "axes" && change("sujets") && g.famille !== "axes")) continue;  // un sujet choisit ses axes
      if (g.famille === f || libre) mesureCompter("filtre", f, MESURE_ECART);
    }
    if (ici.comparaison && !avant.comparaison && (g.famille === "candidats" || libre)) mesureCompter("filtre", "comparaison", MESURE_ECART);
  } catch {}
}
// Commandes comptées au clic : portes de l'accueil, vues, lien copié, document source, passage déplié.
function mesureClic(e) {
  if (!e.isTrusted || !(e.target instanceof Element) || (e.type === "auxclick" && e.button !== 1)) return;
  const t = e.target;
  const porte = t.closest("#accueil button.porte[data-porte]");
  if (porte) return mesurer("accueil", porte.dataset.porte);
  const vue = t.closest("#vuesPanneau button.vue-choix");
  if (vue) return mesurer("outil", vue.closest("li")?.querySelector(".vue-suppr") ? "vue_mienne" : "vue_prete");
  if (t.closest("#vuesPanneau .vues-ligne > button[type=button]")) return mesureCopie();
  const lien = t.closest("a[href]");
  if (lien && lien.closest(MESURE_SOURCES)) {
    try { if (new URL(lien.href, location.href).origin !== location.origin) mesurer("source", "document"); } catch {}
    return;
  }
  const passage = t.closest("button.contexte");
  if (passage && passage.getAttribute("aria-expanded") === "false") mesurer("source", "passage");
}
function mesureCopie() {  // bouton « Copier » ou copie au clavier du lien : un seul partage
  if (performance.now() - MESURE.copie < 1500) return;
  MESURE.copie = performance.now();
  mesurer("partage", "lien");
}
function mesureEnvoi(e) {
  if (!e.isTrusted || !(e.target instanceof HTMLFormElement)) return;
  const f = e.target;
  if (f.closest("#vuesPanneau") && f.querySelector("input[type=text]")?.value.trim()) mesurer("outil", "vue_enregistree");
  if (f.matches("form.chercher") && f.elements.recherche?.value.trim()) {  // pages fixes : chercher dans la constellation, ou par le sens
    mesurer("recherche", f.elements.sens && !f.elements.sens.disabled ? "sens" : "mots");
  }
}
// Mentions légales : état de la mesure pour ce navigateur, et le bouton pour refuser ou revenir.
function mesureNotice() {
  const bouton = document.getElementById("mesureRefus"), etat = document.getElementById("mesureEtat");
  if (!bouton || !etat) return;
  const maj = () => {
    const r = MESURE.raison;
    bouton.hidden = !(r === "" || r === "refus");
    bouton.textContent = r === "refus" ? "Compter à nouveau mes visites" : "Ne pas compter mes visites";
    bouton.setAttribute("aria-pressed", String(r === "refus"));
    etat.textContent = r === "" ? "Les visites de ce navigateur sont comptées, sans identifiant."
      : r === "refus" ? "Ce navigateur ne compte rien : votre refus est gardé dans ce navigateur (stockage local, sans identifiant)."
      : r === "nepassuivre" ? "Votre navigateur demande à ne pas être suivi (Do Not Track ou Global Privacy Control) : rien n’est compté."
      : "Rien n’est compté sur cette adresse.";
  };
  bouton.addEventListener("click", () => {
    if (MESURE.raison === "refus") {
      try { localStorage.removeItem(MESURE_REFUS); } catch {}
      MESURE.raison = ""; MESURE.actif = true; MESURE.base = null;
    } else if (MESURE.raison === "") {
      MESURE.file.clear(); clearTimeout(MESURE.minuterie); MESURE.minuterie = 0;
      try { localStorage.setItem(MESURE_REFUS, "refus"); } catch {}
      MESURE.raison = "refus"; MESURE.actif = false;
    }
    maj();
  });
  maj();
}
(() => {
  mesureNotice();
  if (!MESURE.ouverte) return;
  MESURE.appareil = mesureAppareil();
  if (MESURE.actif) { mesurer("vue", mesurePage()); mesurer("provenance", mesureProvenance()); }
  // Écouteurs posés dès que le site mesure : un refus levé dans les mentions reprend aussitôt (chacun vérifie MESURE.actif).
  for (const type of ["pointerdown", "keydown", "change"]) document.addEventListener(type, mesureGeste, true);
  document.addEventListener("click", mesureClic, true);
  document.addEventListener("auxclick", mesureClic, true);
  document.addEventListener("submit", mesureEnvoi, true);
  document.addEventListener("copy", e => { if (e.isTrusted && e.target instanceof Element && e.target.closest("#vuesLien")) mesureCopie(); }, true);
  window.addEventListener("pagehide", mesureEnvoyer);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") mesureEnvoyer(); });
})();
