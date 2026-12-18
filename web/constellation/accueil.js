"use strict";
// ---------- Accueil : points de départ ----------
// Chaque porte mène à une vue existante (thème d'un candidat, recherche en liste, comparaison) sans toucher au masquage
// des noms ni aux réglages avancés. Vu une fois : retenu dans ce navigateur ; le bouton « ? » le rouvre.
const ACCUEIL_VU = "constellation-accueil-vu";
const accueilVu = () => { try { return localStorage.getItem(ACCUEIL_VU) === "1"; } catch { return false; } };
const SVG_PORTES = {
  carte: `<svg viewBox="0 0 32 32" aria-hidden="true"><path d="${etoileBranches(9, 3.9)}" transform="translate(11 13)" fill="currentColor"/><path d="${etoileBranches(5, 2.2)}" transform="translate(25 9)" fill="currentColor" opacity=".55"/><path d="${etoileBranches(4.5, 2)}" transform="translate(23 25)" fill="currentColor" opacity=".35"/></svg>`,
  lire: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 7h20M6 13h20M6 19h12"/><path d="M22 20c0 3 1 5 4 6M18.5 20c0 3 1 5 4 6" stroke-width="1.6"/></svg>`,
  chercher: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="14" cy="14" r="8"/><path d="M20 20l7 7"/></svg>`,
  comparer: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="16" r="8"/><circle cx="20" cy="16" r="8" opacity=".6"/></svg>`,
  visite: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="25" r="2.2" fill="currentColor" stroke="none"/><path d="M8.5 23.5c4-1.5 5-5 9-6.5s5-4.5 7.5-8" stroke-dasharray="2 3"/><path d="${etoileBranches(5.5, 2.4)}" transform="translate(26 6.5)" fill="currentColor" stroke="none"/></svg>`,
};
const EXEMPLES_RECHERCHE = ["retraites", "nucléaire", "logement", "école", "police", "impôts", "hôpital"];
function initAccueil() {
  const d = $("accueil");
  $("accueilFermer").addEventListener("click", () => d.close());
  d.addEventListener("click", e => { if (e.target === d) d.close(); });  // clic sur le fond
  d.addEventListener("close", () => { try { localStorage.setItem(ACCUEIL_VU, "1"); } catch {} });
}
function ouvrirAccueil(ecran = "portes", arg) {
  const d = $("accueil");
  accueilEcran(ecran, arg);
  if (!d.open) { try { d.showModal(); } catch { d.setAttribute("open", ""); } }
  const premier = d.querySelector(".porte, .accueil-chips button, input");
  if (premier) premier.focus();
}
const candidatsEnLice = () => [...CANDS.keys()].filter(id => !estRetire(id)).sort((a, b) => candName(a).localeCompare(candName(b), "fr"));
function puceCandidat(id) {
  const b = document.createElement("button"); b.type = "button"; b.className = "chip";
  const sw = document.createElement("span"); sw.className = "sw"; sw.style.background = candColor(id);
  const t = document.createElement("span"); t.textContent = candName(id);
  b.append(sw, t); return b;
}
function accueilEcran(ecran, arg) {
  const corps = $("accueilCorps"); corps.replaceChildren();
  const titre = txt => { const h = document.createElement("h2"); h.id = "accueilTitre"; h.tabIndex = -1; h.textContent = txt; corps.append(h); return h; };
  const para = (txt, cls = "accueil-lead") => { const p = document.createElement("p"); p.className = cls; p.textContent = txt; corps.append(p); return p; };
  const retour = (vers = "portes", a) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "linkbtn accueil-retour"; b.textContent = "← Retour";
    b.addEventListener("click", () => { accueilEcran(vers, a); const f = corps.querySelector(".porte, .accueil-chips button, input"); if (f) f.focus(); });
    corps.append(b);
  };
  const fermer = () => $("accueil").close();
  if (ecran === "portes") {
    titre("Par où commencer ?");
    const nc = new Set(D.proposals.filter(p => !estRetire(p.c)).map(p => p.c)).size;
    const lead = para("");
    lead.innerHTML = `<b>${nbFr(D.proposals.length)}</b> propositions de <b>${nc}</b> candidats, citées mot pour mot depuis leurs programmes et placées sur des axes. Rien ne dit pour qui voter : la carte aide à comparer.`;
    const grille = document.createElement("div"); grille.className = "portes";
    const portes = [
      ["visite", "Découvrir en une minute", "Une visite guidée : la carte construite pas à pas, à partir d’un exemple."],
      ["carte", "Voir où se placent les candidats", "Une étoile par candidat, sur deux axes que vous choisissez."],
      ["lire", "Lire ce que propose un candidat", "Ses propositions sur un thème, avec la citation et le lien vers la source."],
      ["chercher", "Chercher un sujet", "Retraites, nucléaire, école : les propositions qui en parlent, chez tous les candidats."],
      ["comparer", "Comparer des candidats", "Deux ou trois candidats sur les mêmes axes, thème par thème."],
    ];
    const prets = sujetsAvecQuestion().length;
    if (prets) {  // la porte la plus simple d'abord : un sujet, sa question, la réponse de chacun
      const porte = portes.splice(portes.findIndex(x => x[0] === "chercher"), 1)[0];
      porte.splice(1, 2, "Qui propose quoi sur un sujet ?", "Nucléaire, loyers, retraite : une question, et la réponse de chacun. Sans axes à comprendre.");
      portes.unshift(porte);
    }
    for (const [id, t, desc] of portes) {
      const b = document.createElement("button"); b.type = "button"; b.className = "porte"; b.dataset.porte = id;
      b.innerHTML = `${SVG_PORTES[id]}<span class="porte-titre"></span><span class="porte-desc"></span>`;
      b.querySelector(".porte-titre").textContent = t; b.querySelector(".porte-desc").textContent = desc;
      b.addEventListener("click", () => {
        if (id === "carte") { fermer(); porteCarte(); return; }
        if (id === "visite") { fermer(); lancerVisite(); return; }
        accueilEcran(id); const f = corps.querySelector(".accueil-chips button, input"); if (f) f.focus();
      });
      grille.append(b);
    }
    corps.append(grille);
    para("Trois affichages, au choix dans la barre : Sujet (sans axe), Rangées (un axe), Carte (deux axes).", "muted nv-explique");
    const pied = document.createElement("p"); pied.className = "accueil-pied";
    const guide = document.createElement("button"); guide.type = "button"; guide.className = "linkbtn"; guide.textContent = "Comment lire la carte";
    guide.addEventListener("click", () => { fermer(); ouvrirGuide(); });
    const av = document.createElement("a"); av.href = "#avertissement"; av.textContent = "l’avertissement";
    av.addEventListener("click", fermer);
    pied.append(guide, " · Les positions sont produites par des modèles, en grande partie non relues : lire ", av, ".");
    corps.append(pied);
  } else if (ecran === "lire") {
    retour(); titre("Quel candidat ?");
    para("Vous choisirez ensuite un thème : ses propositions s’affichent une à une, avec la citation exacte et le lien vers son programme.");
    const box = document.createElement("div"); box.className = "accueil-chips";
    for (const id of candidatsEnLice()) { const b = puceCandidat(id); b.addEventListener("click", () => { accueilEcran("lire-theme", id); corps.querySelector(".accueil-chips button").focus(); }); box.append(b); }
    corps.append(box);
  } else if (ecran === "lire-theme") {
    const c = arg; retour("lire"); titre(`${candName(c)} : quel thème ?`);
    const n = new Map(); for (const p of D.proposals) if (p.c === c) n.set(p.t, (n.get(p.t) || 0) + 1);
    para(`${nbProps([...n.values()].reduce((a, b) => a + b, 0))}, du thème le plus fourni au moins fourni.`);
    const box = document.createElement("div"); box.className = "accueil-chips";
    for (const [t, k] of [...n].sort((a, b) => b[1] - a[1])) {
      const b = document.createElement("button"); b.type = "button"; b.className = "chip";
      b.append(pictoEl(t), themeName(t)); const sn = document.createElement("span"); sn.className = "n"; sn.textContent = k; b.append(sn);
      b.addEventListener("click", () => { fermer(); porteEtoile(c, t); });
      box.append(b);
    }
    corps.append(box);
    const act = document.createElement("div"); act.className = "accueil-actions";
    const fiche = document.createElement("button"); fiche.type = "button"; fiche.className = "linkbtn"; fiche.textContent = "Ou voir sa fiche, tous thèmes réunis";
    fiche.addEventListener("click", () => { fermer(); porteFiche(c); });
    act.append(fiche); corps.append(act);
  } else if (ecran === "chercher") {
    const prets = sujetsAvecQuestion();
    retour(); titre(prets.length ? "Quel sujet ?" : "Chercher un sujet");
    if (prets.length) {
      para(`Une question par sujet, et la réponse de chaque candidat. ${prets.length} sujets sont prêts.`);
      const chips = document.createElement("div"); chips.className = "accueil-chips sj-accueil";
      for (const s of prets) chips.append(bouton(s.label, () => { fermer(); porteSujet(s.id); }, "chip"));
      const sous = document.createElement("div"); sous.className = "accueil-sous"; sous.textContent = "Ou chercher des mots dans toutes les propositions";
      corps.append(chips, sous);
    } else para("Un ou plusieurs mots, cherchés dans le titre et la citation de chaque proposition.");
    const f = document.createElement("form"); f.className = "accueil-recherche";
    const inp = document.createElement("input"); inp.type = "search"; inp.placeholder = "retraites"; inp.setAttribute("aria-label", "Mots à chercher"); inp.autocomplete = "off";
    const ok = document.createElement("button"); ok.type = "submit"; ok.className = "btn-principal"; ok.textContent = "Chercher";
    const err = document.createElement("div"); err.className = "accueil-erreur"; err.setAttribute("aria-live", "polite");
    f.append(inp, ok);
    inp.addEventListener("input", () => { err.textContent = ""; });
    f.addEventListener("submit", e => {
      e.preventDefault();
      const q = inp.value.trim();
      if (!q) { err.textContent = "Écrivez un mot, ou choisissez un exemple."; inp.focus(); return; }
      fermer(); porteRecherche(q);
    });
    corps.append(f, err);
    const sous = document.createElement("div"); sous.className = "accueil-sous"; sous.textContent = "Exemples"; corps.append(sous);
    const box = document.createElement("div"); box.className = "accueil-chips";
    for (const q of EXEMPLES_RECHERCHE) { const b = document.createElement("button"); b.type = "button"; b.className = "chip"; b.textContent = q; b.addEventListener("click", () => { fermer(); porteRecherche(q); }); box.append(b); }
    corps.append(box);
  } else if (ecran === "comparer") {
    retour(); titre("Quels candidats comparer ?");
    para("Deux ou trois, chacun dans une couleur bien distincte ; les autres sont masqués. Au-dessus du graphique, « Tout afficher » les fait revenir.");
    const garder = !!(arg && arg.garder), choisis = (arg && arg.choisis || []).filter(id => candidatsEnLice().includes(id)).slice(0, 3);
    const box = document.createElement("div"); box.className = "accueil-chips";
    const act = document.createElement("div"); act.className = "accueil-actions";
    const ok = document.createElement("button"); ok.type = "button"; ok.className = "btn-principal";
    const err = document.createElement("div"); err.className = "accueil-erreur"; err.setAttribute("aria-live", "polite");
    const sync = () => {
      ok.textContent = choisis.length >= 2 ? `Comparer ces ${choisis.length} candidats` : "Comparer";
      for (const b of box.children) b.setAttribute("aria-pressed", String(choisis.includes(b.dataset.c)));
    };
    for (const id of candidatsEnLice()) {
      const b = puceCandidat(id); b.dataset.c = id;
      b.addEventListener("click", () => {
        err.textContent = "";
        const i = choisis.indexOf(id);
        if (i >= 0) choisis.splice(i, 1); else { if (choisis.length >= 3) choisis.shift(); choisis.push(id); }
        sync();
      });
      box.append(b);
    }
    ok.addEventListener("click", () => {
      if (choisis.length < 2) { err.textContent = "Choisissez au moins deux candidats."; return; }
      fermer(); porteComparer(choisis, garder);
    });
    act.append(ok, err); corps.append(box, act); sync();
  }
  const h = corps.querySelector("h2"); if (h && ecran !== "portes" && !corps.querySelector(".accueil-chips button, input")) h.focus();
}
// Les portes : chacune remet la carte en vue d'ensemble (sans recherche), puis ouvre ce qui est demandé.
function porteDepart() {
  VISITE = null;  // toute porte, la visite comprise, repart sans visite en cours
  state.search = ""; state.sens = false; $("search").value = ""; state.zoom = null; state.selected = null; USER_CAM = false;
  state.hiddenCands = new Set(DEPART.hiddenCands); state.hiddenThemes = new Set();  // tous les candidats en lice, tous les thèmes
  state.sujets = []; state.affichage = ""; reprendreAxes();
  if (state.colorMode === "compare") { state.colorMode = "party"; state.compare = []; }
  if (state.list) { state.list = false; syncView(); }
}
// Une colonne (téléphone, tablette) : le graphique est sous les réglages ; on l'amène à l'écran.
function porteMontrer(id = "chartView") {
  if (matchMedia("(max-width: 1000px)").matches) requestAnimationFrame(() => $(id).scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "start" }));
}
function porteCarte() {
  porteDepart(); render(); porteMontrer();
  for (const p of document.querySelectorAll(".axe-choix")) { p.classList.remove("attire"); void p.getBoundingClientRect(); p.classList.add("attire"); }
  setTimeout(() => document.querySelectorAll(".axe-choix.attire").forEach(p => p.classList.remove("attire")), 3600);
}
function porteEtoile(c, t) {
  porteDepart(); state.hiddenCands.delete(c); state.hiddenThemes.delete(t); render(); porteMontrer();
  const s = LAST_STARS.find(x => x.key === c + "|" + t);
  if (!s) return;
  if (s.sx || s.sy) zoomIn(s);
  else { state.selected = { star: s.key }; renderDetail(); markSelectedCand(); revealDetail(); }  // aucune proposition sur ces axes : sa fiche seule
}
function porteFiche(c) { porteDepart(); state.hiddenCands.delete(c); render(); selectCand(c); }
function porteRecherche(q) {
  porteDepart(); state.search = q.slice(0, 200); $("search").value = state.search;
  state.list = true; state.tab = "props"; state.sort = { key: "imp", dir: -1 }; state.rows = 200; syncView(); render(); porteMontrer("listView");
}
// garder : lancée depuis le panneau des candidats ou le bandeau de la comparaison, elle garde le reste de la vue (axes,
// thèmes, recherche, et les autres candidats en gris s'ils l'étaient).
function porteComparer(ids, garder = false) {
  const gris = garder && state.colorMode === "compare" && autresEnGris();
  if (!garder || VISITE) porteDepart();
  state.colorMode = "compare"; state.compare = ids.slice(0, 3);
  state.hiddenCands = gris ? new Set([...DEPART.hiddenCands].filter(id => !ids.includes(id))) : new Set([...CANDS.keys()].filter(id => !ids.includes(id)));
  if (state.selected && state.selected.cand && state.hiddenCands.has(state.selected.cand)) state.selected = null;
  render(); porteMontrer();
}
