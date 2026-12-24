"use strict";
// ---------- Commandes ----------
const UNE_COLONNE = matchMedia("(max-width: 1000px)");

// Les menus flottent hors de la grille. Suivre le bouton, même lorsque la barre
// devient collante ou que le filtrage change la largeur d’un libellé.
function placerMenu(menu, ancre = menu.ancre) {
  menu.ancre = ancre;
  if (!ancre?.isConnected || !menu.offsetWidth) return;
  const r = ancre.getBoundingClientRect(), bord = 8, w = document.documentElement.clientWidth;
  const bas = innerHeight - r.bottom - 14, haut = r.top - 14;
  // Axes au bas de la carte, ou sous-menu d’un écran en paysage.
  const dessus = bas < 280 && haut > bas;
  const x = menu.classList.contains("menu-large") ? (w - menu.offsetWidth) / 2
    : menu.classList.contains("menu-droite") ? r.right - menu.offsetWidth : r.left;
  menu.style.left = clamp(x, bord, w - menu.offsetWidth - bord) + "px";
  menu.style.maxHeight = Math.max(0, dessus ? haut : bas) + "px";
  menu.style.top = dessus ? "auto" : (r.bottom + 6) + "px";
  menu.style.bottom = dessus ? (innerHeight - r.top + 6) + "px" : "auto";
}
function placerMenus() {
  for (const menu of $("panneaux").children) {
    if (menu.id === "axePop" && !menu.ancre?.isConnected) fermerChoixAxe(false);
    else if (menu.ancre) placerMenu(menu);
  }
}
function feuilleReglages(ouverte) {
  document.body.classList.toggle("reglages-ouverts", ouverte);
  const btn = $("reglagesBtn");
  btn.setAttribute("aria-expanded", String(ouverte));
  btn.innerHTML = dessinIcone("reglages") + (ouverte ? "Fermer" : "Filtres");
  if (ouverte) placerMenu($("outils"), btn);
  else {
    $("vues").open = false; $("settingsPanel").open = false;
    if (CHOIX) fermerChoix(false);
  }
}
// Le même clic ne doit pas à la fois fermer un menu et remonter dans la vue.
const clicsFermeture = new WeakSet();
function initReglages() {
  const btn = $("reglagesBtn"), panneau = $("settingsPanel"), titre = panneau.querySelector("summary");
  let ouvreur = btn;  // le bouton qui a ouvert la feuille : Échap y ramène
  icone(titre, "reglages");
  $("panneaux").append($("choixPanneau"));
  for (const [menu, contenu] of [[panneau, panneau.querySelector(".settings-contenu")], [$("vues"), $("vuesPanneau")]]) {
    const resume = menu.querySelector("summary");
    const cadre = creer("div", menu === panneau ? "menu-large" : "menu-droite");
    const fermer = bouton("Fermer", () => { menu.open = false; resume.focus({ preventScroll: true }); }, "linkbtn");
    const tete = creer("div", "panneau-tete");
    tete.append(creer("strong", "", resume.dataset.libelle), fermer);
    cadre.append(tete);
    menu.addEventListener("toggle", () => {
      resume.setAttribute("aria-expanded", String(menu.open));
      if (!menu.open) { menu.append(contenu); cadre.remove(); return; }
      cadre.append(contenu);
      $("panneaux").append(cadre);
      placerMenu(cadre, resume);
      if (LAST_TYPE === "key") fermer.focus({ preventScroll: true });
    });
  }
  const placer = () => {
    feuilleReglages(false);
    if (UNE_COLONNE.matches) $("panneaux").prepend($("outils"));
    else $("etatVue").before($("outils"));
  };
  UNE_COLONNE.addEventListener("change", placer); placer();
  btn.addEventListener("click", () => { ouvreur = btn; feuilleReglages(!document.body.classList.contains("reglages-ouverts")); });
  const chercher = $("chercherBtn");
  chercher.innerHTML = dessinIcone("chercher") + "<span>Chercher</span>";
  chercher.addEventListener("click", () => { ouvreur = chercher; feuilleReglages(true); $("search").focus({ preventScroll: true }); $("search").select(); });
  document.addEventListener("click", e => {
    // En capture, avant que les différents menus se referment.
    const vues = $("vues");
    if (e.target.closest("#app") && (CHOIX || panneau.open || vues.open || $("axePop") || btn.getAttribute("aria-expanded") === "true")) {
      clicsFermeture.add(e);
    }
    if (vues.open && !vues.contains(e.target) && !e.target.closest(".menu-droite")) vues.open = false;
    if (!panneau.contains(e.target) && !e.target.closest(".menu-large")) panneau.open = false;
    if (document.body.classList.contains("reglages-ouverts") && !e.target.closest("#reglagesBtn, #panneaux")) feuilleReglages(false);
  }, true);
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape" || $("accueil").open || $("vues").open || e.defaultPrevented) return;
    if (CHOIX) fermerChoix(true);
    else if (panneau.open) { panneau.open = false; titre.focus({ preventScroll: true }); }
    else if (document.body.classList.contains("reglages-ouverts")) { feuilleReglages(false); ouvreur.focus({ preventScroll: true }); }
    else return;
    e.preventDefault();
  });
  window.addEventListener("scroll", placerMenus, { passive: true });
  window.addEventListener("resize", placerMenus);
  $("outils").addEventListener("scroll", placerMenus, { passive: true });
}
function buildControls() {
  // Menus d'axes groupés par famille ; l'aide de l'axe choisi s'affiche au survol du menu.
  const opts = sel => sel.replaceChildren(...AXE_GROUPES.map(([nom, keys]) => {
    const g = document.createElement("optgroup"); g.label = nom;
    g.append(...keys.filter(k => AXES[k]).map(k => { const o = new Option(axisOption(k), k); o.title = aideAxe(k); return o; }));
    return g;
  }).filter(g => g.children.length));
  opts($("axisX")); opts($("axisY"));
  $("axisHalo").replaceChildren(...HALOS.filter(k => AXES[k]).map(k => new Option(uiOf(k).title, k)));
  $("axisX").value = state.x; $("axisY").value = state.y; $("axisHalo").value = state.halo;
  const aideMenus = () => { for (const id of ["axisX", "axisY"]) $(id).title = aideAxe($(id).value); };
  aideMenus();
  icone($("guideBtn"), "aide"); icone($("themeToggle"), "contraste"); syncMasque(); syncView();
  $("vuesBtn").insertAdjacentHTML("afterbegin", dessinIcone("partage"));
  $("guideBtn").addEventListener("click", () => { feuilleReglages(false); ouvrirAccueil(); });
  initAccueil();
  initAide();
  initReglages();
  for (const [id, key] of [["axisX", "x"], ["axisY", "y"], ["axisHalo", "halo"], ["scope", "scope"], ["stat", "stat"]])
    $(id).addEventListener("change", e => {
      if (key === "x" || key === "y") GLISSEMENT = positionsEtoiles();  // les étoiles glisseront de l'ancienne place à la nouvelle
      if (key === "x" || key === "y") {
        const autre = key === "x" ? "y" : "x";
        if (state[autre] === e.target.value) state[autre] = state[key];
      }
      state[key] = e.target.value; reglerAxes();
      if (key === "x" || key === "y" || key === "scope") {  // la fiche d'un candidat suit les nouveaux axes
        USER_CAM = false;
      }
      render();
    });
  for (const [id, key] of [["weighted", "weighted"], ["centres", "centres"], ["labels", "labels"], ["fit", "fit"], ["pictos", "pictos"], ["zonesMarges", "zonesMarges"], ["etoilesThemes", "etoilesThemes"], ["axesVides", "axesVides"]])
    $(id).addEventListener("change", e => { state[key] = e.target.checked; if (key === "fit") USER_CAM = false; render(); });
  $("masked").addEventListener("click", () => {
    state.masked = !state.masked; if (state.masked) buildMask();
    syncMasque();
    render();
  });
  $("viewToggle").addEventListener("click", () => { feuilleReglages(false); state.list = !state.list;
    if (state.list && (state.search || state.selected?.prop)) {
      state.tab = "props"; state.sort = sensActif() ? { key: "prox", dir: 1 } : { key: "imp", dir: -1 };
    }
    syncView(); render(); });
  // Le choix est gardé dans ce navigateur : les pages /candidats/ et /themes/ le reprennent (script en tête de page).
  // Le cache arrière/avant peut restaurer un document qui portait l’ancien thème.
  function actualiserTheme() {
    try {
      const t = localStorage.getItem("atlas-theme");
      if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
    } catch {}
    if (document.documentElement.dataset.dark === (currentDark() ? "1" : "0")) return;
    render();
    if (pageCourante()) remplirPage(pageCourante());
  }
  window.addEventListener("pageshow", actualiserTheme);
  window.addEventListener("storage", e => { if (e.key === "atlas-theme") actualiserTheme(); });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", actualiserTheme);
  $("themeToggle").addEventListener("click", () => {
    const theme = currentDark() ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("atlas-theme", theme); } catch {}
    actualiserTheme();
  });
  $("tabStars").addEventListener("click", () => { state.tab = "stars"; state.sort = { key: "n", dir: -1 }; state.rows = 200; render(); });
  $("tabProps").addEventListener("click", () => { state.tab = "props"; state.sort = sensActif() ? { key: "prox", dir: 1 } : { key: "imp", dir: -1 }; state.rows = 200; render(); });
  $("search").addEventListener("input", e => {
    SENS_MESSAGE = "";
    if (state.sens) {
      if (state.search && e.target.value.trim() !== state.search) { state.search = ""; render(); }
      return;
    }
    state.search = e.target.value.trim(); state.rows = 200; render(); });
  initSens();
  initAffichage();
  $("more").addEventListener("click", () => { state.rows += 300; render(); });
  // « Tout afficher » : plus rien de choisi ; le bouton disparaît, le clavier revient sur la première puce
  for (const [id, liste, vider] of [["allOn", "legend", () => poserCands([])], ["themesOn", "themeLegend", () => poserThemes([])]])
    $(id).addEventListener("click", () => { vider(); render(); $(liste).querySelector(".chip")?.focus({ preventScroll: true }); });
  buildWeights();
  if (TOUCH) $("chart").classList.add("scrollmode");
  setupPanZoom();
  let rz = 0; window.addEventListener("resize", () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(() => render()); });
  let hz = 0; const hauteur = () => { cancelAnimationFrame(hz); hz = requestAnimationFrame(() => { espaceDefilement(); ajusterHauteur(); }); };
  if (window.ResizeObserver) new ResizeObserver(() => {
    const w = $("chart").clientWidth;
    if (!SCENE || state.list || w < 320 || Math.abs(w - SCENE.G0.W) <= 2) return;
    cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { if (CAM && !PENDING) PENDING = { from: CAM, p0: 1, p1: 1 }; render(); });
  }).observe($("chartView"));
  // La légende de la carte peut gagner une ligne sans changement de largeur.
  if (window.ResizeObserver) new ResizeObserver(hauteur).observe($("crumbs"));
  window.addEventListener("scroll", hauteur, { passive: true });
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape" || e.defaultPrevented || document.querySelector("dialog[open], #axePop, #vues[open]")) return;
    if (VISITE && !document.querySelector("dialog[open], #axePop")) { finVisite(true); return; }
    if (pageCourante()) return;
    if (state.zoom || state.selected) fermerFiche(versEnsemble);
    else if (forme() === "rangees" && !state.list && state.sujets.length) fermerFiche(remonter);
  });
}
function currentDark() {
  const t = document.documentElement.dataset.theme;
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
}

function buildWeights() {
  const groups = [
    ["Axe société", [["cult_soc", "Libertés et ordre"], ["cult_ouv", "Immigration"]], 3],
    ["Gauche – droite", [["ideo_eco", "Économie"], ["ideo_cult", "Société"], ["ideo_sov", "Europe ou nation (nation à droite)"], ["ideo_ecolo", "Environnement (transition à gauche)"]], 3],
    ["Importance", [["imp_programme", "Programme (structure du document)"], ["imp_media", "Médias (non mesuré)"]], 1],
  ];
  const root = $("weights");
  for (const [title, rows, max] of groups) {
    const g = document.createElement("div"); g.className = "wgroup";
    const h = document.createElement("h3"); h.textContent = "Poids : " + title; g.append(h);
    for (const [key, label] of rows) {
      const row = document.createElement("label"); row.className = "wrow";
      const span = document.createElement("span"); span.textContent = label;
      const input = document.createElement("input"); input.type = "range"; input.min = 0; input.max = max; input.step = max / 12;
      input.value = state.w[key];
      const out = document.createElement("output"); out.textContent = fmtW(state.w[key]);
      input.addEventListener("input", () => { state.w[key] = +input.value; out.textContent = fmtW(+input.value); syncLectures(); render(); });
      row.append(span, input, out); g.append(row);
    }
    if (rows.some(([k]) => k === "ideo_eco")) {
      // Lectures toutes faites : le classement change-t-il selon les poids ? (étendue par candidat dans sa fiche)
      const pre = document.createElement("div"); pre.className = "wpresets";
      const lib = document.createElement("span"); lib.className = "muted"; lib.textContent = "Lectures :";
      pre.append(lib);
      for (const [, nom, w] of LECTURES_IDEO) {
        const b = document.createElement("button"); b.type = "button"; b.className = "chip"; b.textContent = nom;
        b.setAttribute("aria-pressed", String(Object.entries(w).every(([k, v]) => state.w[k] === v)));
        b._w = w;
        b.addEventListener("click", () => { Object.assign(state.w, w); root.innerHTML = ""; buildWeights(); render(); });
        pre.append(b);
      }
      g.append(pre);
    }
    root.append(g);
  }
}
const fmtW = v => (Math.round(v * 100) / 100).toString().replace(".", ",");
function syncLectures() {
  for (const b of document.querySelectorAll("#weights .wpresets button"))
    b.setAttribute("aria-pressed", String(Object.entries(b._w).every(([k, v]) => Math.abs(state.w[k] - v) < 1e-9)));
}
