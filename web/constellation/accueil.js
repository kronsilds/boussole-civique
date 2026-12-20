"use strict";
// ---------- Accueil : points de départ ----------
// Chaque porte mène à une vue existante (thème d'un candidat, recherche en liste, comparaison) sans toucher au masquage
// des noms ni aux réglages avancés. Vu une fois : retenu dans ce navigateur ; le bouton « Aide » le rouvre.
const ACCUEIL_VU = "constellation-accueil-vu";
const accueilVu = () => { try { return localStorage.getItem(ACCUEIL_VU) === "1"; } catch { return false; } };
const SVG_PORTES = {
  chercher: `<svg viewBox="0 0 152 60" aria-hidden="true">
    ${[18, 60, 102].map((x, i) => `<g transform="translate(${x} 8)">
      <rect width="32" height="5" rx="2.5" fill="currentColor" opacity=".35"/>
      ${[0, 1, 2].slice(i).map((_, j) => `<g transform="translate(4 ${16 + j * 13})"><path d="${etoileBranches(4.5, 2)}" fill="currentColor"/><path d="M9 0h17" stroke="currentColor" stroke-linecap="round" stroke-width="3" opacity=".55"/></g>`).join("")}
    </g>`).join("")}</svg>`,
  rangees: `<svg viewBox="0 0 152 60" aria-hidden="true">
    ${[54, 106, 78].map((x, i) => `<g transform="translate(0 ${12 + 18 * i})">
      <path d="M15 0h122" stroke="currentColor" opacity=".3"/><path d="${etoileBranches(7, 3)}" transform="translate(${x} 0)" fill="currentColor"/>
      <g fill="currentColor" opacity=".5"><circle cx="${x - 20}" r="2.5"/><circle cx="${x + 16}" r="3"/><circle cx="${x - 29}" r="2"/></g>
    </g>`).join("")}</svg>`,
  carte: `<svg viewBox="0 0 152 60" aria-hidden="true">
    <path d="M16 30h120M76 4v52" stroke="currentColor" opacity=".25" stroke-dasharray="2 3"/>
    <path d="M29 22 56 37 40 51M56 37 72 16M87 45 107 18 130 26" fill="none" stroke="currentColor" opacity=".55"/>
    ${[[56, 37], [107, 18]].map(([x, y]) => `<path d="${etoileBranches(10, 4.2)}" transform="translate(${x} ${y})" fill="currentColor"/>`).join("")}
    <g fill="var(--surface-1)" stroke="currentColor" stroke-width="1.6"><circle cx="29" cy="22" r="4"/><circle cx="40" cy="51" r="3"/><circle cx="72" cy="16" r="4"/><circle cx="87" cy="45" r="4"/><circle cx="130" cy="26" r="3"/></g></svg>`,
  lire: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 7h20M6 13h20M6 19h12"/><path d="M22 20c0 3 1 5 4 6M18.5 20c0 3 1 5 4 6" stroke-width="1.6"/></svg>`,
  comparer: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="16" r="8"/><circle cx="20" cy="16" r="8" opacity=".6"/></svg>`,
  visite: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="25" r="2.2" fill="currentColor" stroke="none"/><path d="M8.5 23.5c4-1.5 5-5 9-6.5s5-4.5 7.5-8" stroke-dasharray="2 3"/><path d="${etoileBranches(5.5, 2.4)}" transform="translate(26 6.5)" fill="currentColor" stroke="none"/></svg>`,
};
const EXEMPLES_RECHERCHE = ["retraites", "nucléaire", "logement", "école", "police", "impôts", "hôpital"];
function initAccueil() {
  const d = $("accueil");
  $("retourVue").addEventListener("click", () => {
    document.querySelector("header a[data-page='']").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  });
  $("accueilFermer").addEventListener("click", () => d.close());
  d.addEventListener("click", e => { if (e.target === d) d.close(); });  // clic sur le fond
  d.addEventListener("close", () => { try { localStorage.setItem(ACCUEIL_VU, "1"); } catch {} });
}
function ouvrirAccueil(ecran = "portes", arg) {
  const d = $("accueil");
  accueilEcran(ecran, arg);
  if (!d.open) { try { d.showModal(); } catch { d.setAttribute("open", ""); } }
  const premier = ecran === "portes" ? $("accueilTitre") : d.querySelector(".accueil-chips button, input");
  if (premier) premier.focus();
}
const candidatsEnLice = () => CANDIDATS_PUBLIES.filter(id => !estRetire(id)).sort((a, b) => candName(a).localeCompare(candName(b), "fr"));
function puceCandidat(id) {
  const b = document.createElement("button"); b.type = "button"; b.className = "chip";
  const sw = etoileEl(id);
  const t = document.createElement("span"); t.textContent = candName(id);
  b.append(sw, t); return b;
}
function accueilEcran(ecran, arg) {
  const corps = $("accueilCorps"); corps.replaceChildren();
  if ($("accueil").open) { $("accueil").scrollTop = 0; entree(corps); }
  const titre = txt => { const h = document.createElement("h2"); h.id = "accueilTitre"; h.tabIndex = -1; h.textContent = txt; corps.append(h); return h; };
  const para = (txt, cls = "accueil-lead") => { const p = document.createElement("p"); p.className = cls; p.textContent = txt; corps.append(p); return p; };
  const retour = (vers = "portes", a) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "linkbtn accueil-retour"; b.textContent = "← Retour";
    b.addEventListener("click", () => { accueilEcran(vers, a); const f = corps.querySelector(".porte, .accueil-chips button, input"); if (f) f.focus(); });
    corps.append(b);
  };
  const fermer = () => $("accueil").close();
  if (ecran === "portes") {
    titre("Comparez les programmes de la présidentielle 2027");
    para(`Explorez ${nbFr(D.proposals.length)} propositions avec leurs citations et leurs sources.`);
    const grille = document.createElement("div"); grille.className = "portes";
    const portes = [
      ["chercher", "Sujet", "Qui propose quoi sur les retraites, les loyers ou l’école ?"],
      ["rangees", "Rangées", "Comparez les candidats sur un axe de votre choix."],
      ["carte", "Carte", "Explorez la constellation sur deux axes au choix."],
      ["lire", "Lire un programme", "Par candidat et par thème"],
      ["comparer", "Comparer", "Deux ou trois candidats"],
      ["visite", "Visite guidée", "La carte en une minute"],
    ];
    for (const [id, t, desc] of portes) {
      const b = creer("button", grille.children.length < 3 ? "porte porte-vue" : "porte"); b.type = "button"; b.dataset.porte = id;
      b.innerHTML = `${SVG_PORTES[id]}<span class="porte-titre"></span><span class="porte-desc"></span>`;
      b.querySelector(".porte-titre").textContent = t; b.querySelector(".porte-desc").textContent = desc;
      b.addEventListener("click", () => {
        if (id === "carte") { fermer(); porteCarte(); return; }
        if (id === "rangees") { fermer(); porteDepart(); allerAffichage("rangees"); porteMontrer("rangeesView"); return; }
        if (id === "visite") { fermer(); lancerVisite(); return; }
        accueilEcran(id); const f = corps.querySelector(".accueil-chips button, input"); if (f) f.focus();
      });
      grille.append(b);
    }
    corps.append(grille);
    const gestes = creer("p", "accueil-gestes");
    gestes.append(creer("b", "", "★ Candidat"), " ─ ", pictoEl("logement"), " Thème ─ ● Proposition",
      creer("span", "", "Ouvrez un élément pour le détailler. Cliquez dans le vide pour remonter."));
    corps.append(gestes);
    const pied = document.createElement("p"); pied.className = "accueil-pied";
    const guide = document.createElement("button"); guide.type = "button"; guide.className = "linkbtn"; guide.textContent = "Comment lire la carte";
    guide.addEventListener("click", () => { fermer(); ouvrirGuide(); });
    const av = document.createElement("a"); av.href = "#avertissement"; av.textContent = "Avertissement";
    av.addEventListener("click", fermer);
    pied.append(guide, creer("span", "", "Résumés et notes automatiques, en grande partie non relus."), av);
    corps.append(pied);
  } else if (ecran === "lire") {
    retour(); titre("Quel candidat ?");
    para("Choisissez ensuite un thème ou ouvrez la fiche du candidat.");
    const box = document.createElement("div"); box.className = "accueil-chips";
    for (const id of candidatsEnLice()) { const b = puceCandidat(id); b.addEventListener("click", () => { accueilEcran("lire-theme", id); corps.querySelector(".accueil-chips button").focus(); }); box.append(b); }
    corps.append(box);
  } else if (ecran === "lire-theme") {
    const c = arg; retour("lire"); titre(`${candName(c)} : quel thème ?`);
    const n = new Map(); for (const p of D.proposals) if (p.c === c) n.set(p.t, (n.get(p.t) || 0) + 1);
    para(`${nbProps([...n.values()].reduce((a, b) => a + b, 0))} réparties entre ${n.size} thèmes.`);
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
      para(`${prets.length} sujets à comparer, question par question.`);
      const chips = document.createElement("div"); chips.className = "accueil-chips sj-accueil";
      const exemples = new Set(["loyers", "nucleaire", "temps-de-travail", "age-depart", "remboursement", "ecole-privee-mixite"]);
      for (const s of [...prets].sort((a,b) => exemples.has(b.id) - exemples.has(a.id)).slice(0, 6)) {
        const b = bouton(s.label, () => { fermer(); porteSujet(s.id); }, "chip");
        b.prepend(pictoEl(s.t)); chips.append(b);
      }
      corps.append(chips, bouton("Voir tous les sujets par thème", () => { fermer(); porteSujet(); }),
        creer("div", "accueil-sous", "Chercher une proposition"));
    } else para("Un ou plusieurs mots, cherchés dans le titre et la citation de chaque proposition.");
    const f = document.createElement("form"); f.className = "accueil-recherche";
    const inp = document.createElement("input"); inp.type = "search"; inp.placeholder = "retraites"; inp.setAttribute("aria-label", "Mots à chercher"); inp.autocomplete = "off";
    const ok = document.createElement("button"); ok.type = "submit"; ok.className = "btn-principal"; ok.textContent = "Chercher";
    const err = document.createElement("div"); err.className = "accueil-erreur"; err.setAttribute("aria-live", "polite");
    let sens = false;
    inp.maxLength = 200;
    const mode = creer("span", "seg"), note = creer("p", "muted");
    const mots = bouton("Mots", () => basculerMode(false), ""), sensBtn = bouton("Sens", () => basculerMode(true), "");
    function basculerMode(actif) {
      sens = actif;
      mots.setAttribute("aria-pressed", String(!sens));
      sensBtn.setAttribute("aria-pressed", String(sens));
      inp.placeholder = sens ? "Comment réduire le coût du logement ?" : "Titre ou citation";
      note.textContent = sens ? "OpenRouter recevra votre phrase pour trouver des idées proches. Évitez les informations personnelles." : "Tous les mots doivent figurer dans le titre ou la citation.";
      inp.setAttribute("aria-label", sens ? "Idée à rechercher" : "Mots à rechercher");
    }
    basculerMode(false);
    mode.append(mots, sensBtn);
    if (SENS_OUVERTE) f.append(mode);
    f.append(inp, ok);
    inp.addEventListener("input", () => { err.textContent = ""; });
    f.addEventListener("submit", e => {
      e.preventDefault();
      const q = inp.value.trim();
      if (!q) { err.textContent = "Saisissez un mot à rechercher."; inp.focus(); return; }
      fermer(); porteRecherche(q, sens);
    });
    corps.append(f, note, err);
    if (!prets.length) {
      const box = creer("div", "accueil-chips");
      for (const q of EXEMPLES_RECHERCHE) box.append(bouton(q, () => { fermer(); porteRecherche(q); }, "chip"));
      corps.append(creer("div", "accueil-sous", "Exemples"), box);
    }
  } else if (ecran === "comparer") {
    retour(); titre("Quels candidats comparer ?");
    para("Choisissez deux ou trois noms. « Tout afficher » rétablira les autres candidats.");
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
  FILTRE_SUJET = ""; SENS_MESSAGE = "";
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
function porteRecherche(q, sens = false) {
  porteDepart(); state.sens = sens; state.search = q.slice(0, 200); $("search").value = state.search;
  state.affichage = "sujet"; state.rows = 200; syncView(); render(); porteMontrer("reponsesView");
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
