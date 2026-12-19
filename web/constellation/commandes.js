"use strict";
// ---------- Commandes ----------
const UNE_COLONNE = matchMedia("(max-width: 1000px)");

function feuilleReglages(ouverte) {
  document.body.classList.toggle("reglages-ouverts", ouverte);
  const btn = $("reglagesBtn");
  btn.setAttribute("aria-expanded", String(ouverte));
  btn.innerHTML = dessinIcone("reglages") + (ouverte ? "Fermer" : "Filtres");
  if (!ouverte) { $("vues").open = false; $("settingsPanel").open = false; }
}
function initReglages() {
  const btn = $("reglagesBtn"), panneau = $("settingsPanel"), titre = panneau.querySelector("summary");
  icone(titre, "reglages");
  panneau.addEventListener("toggle", () => {
    if (!panneau.open || !UNE_COLONNE.matches) return;
    const outils = $("outils");
    outils.scrollTop += titre.getBoundingClientRect().top - outils.getBoundingClientRect().top - 8;
  });
  // Sur une colonne, les choix doivent rester accessibles sans traverser toute la liste des réponses.
  const placer = () => {
    feuilleReglages(false);
    const choix = $("choixPanneau");
    if (UNE_COLONNE.matches) document.querySelector(".filters").append(choix);
    else $("detail").before(choix);
  };
  UNE_COLONNE.addEventListener("change", placer); placer();
  btn.addEventListener("click", () => {
    if (CHOIX) fermerChoix(false);
    const ouvrir = !document.body.classList.contains("reglages-ouverts");
    feuilleReglages(ouvrir);
    if (ouvrir) $("outils").scrollTop = 0;
  });
  document.addEventListener("click", e => {
    if (!panneau.contains(e.target)) panneau.open = false;
    if (document.body.classList.contains("reglages-ouverts") && !e.target.closest(".filters")) feuilleReglages(false);
  }, true);
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape" || $("accueil").open || $("vues").open) return;
    if (panneau.open) { panneau.open = false; titre.focus(); }
    else if (document.body.classList.contains("reglages-ouverts")) { feuilleReglages(false); btn.focus(); }
    else return;
    e.preventDefault();
  });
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
      state[key] = e.target.value; aideMenus();
      if (key === "x" || key === "y" || key === "scope") {  // la fiche d'un candidat suit les nouveaux axes
        if (!(GARDER_SELECTION && key !== "scope")) { state.zoom = null; if (!(state.selected && state.selected.cand)) state.selected = null; }  // un axe déposé garde l'étoile ouverte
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
  $("viewToggle").addEventListener("click", () => { feuilleReglages(false); state.list = !state.list; syncView(); render(); });
  // Le choix est gardé dans ce navigateur : les pages /candidats/ et /themes/ le reprennent (script en tête de page).
  $("themeToggle").addEventListener("click", () => {
    const theme = currentDark() ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("atlas-theme", theme); } catch {}
    render();
  });
  $("tabStars").addEventListener("click", () => { state.tab = "stars"; state.sort = { key: "n", dir: -1 }; state.rows = 200; render(); });
  $("tabProps").addEventListener("click", () => { state.tab = "props"; state.sort = sensActif() ? { key: "prox", dir: 1 } : { key: "imp", dir: -1 }; state.rows = 200; render(); });
  $("search").addEventListener("input", e => {
    if (state.sens) { if (!e.target.value.trim() && state.search) { state.search = ""; render(); } return; }  // « Sens » : sur Entrée
    state.search = e.target.value.trim(); state.rows = 200; render(); });
  initSens();
  initAffichage();
  $("more").addEventListener("click", () => { state.rows += 300; render(); });
  // « Tout afficher » : plus rien de choisi ; le bouton disparaît, le clavier revient sur la première puce
  for (const [id, liste, vider] of [["allOn", "legend", () => poserCands([])], ["themesOn", "themeLegend", () => poserThemes([])]])
    $(id).addEventListener("click", () => { vider(); render(); $(liste).querySelector(".chip")?.focus({ preventScroll: true }); });
  buildWeights();
  setupPanZoom();
  let rz = 0; window.addEventListener("resize", () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(() => render()); });
  let hz = 0; const hauteur = () => { cancelAnimationFrame(hz); hz = requestAnimationFrame(() => { espaceDefilement(); ajusterHauteur(); }); };
  if (window.ResizeObserver) new ResizeObserver(() => {
    const w = $("chart").clientWidth;
    if (!SCENE || state.list || w < 320 || Math.abs(w - SCENE.G0.W) <= 2) return;
    cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { if (CAM && !PENDING) PENDING = { from: CAM, p0: 1, p1: 1 }; render(); });
  }).observe($("chartView"));
  window.addEventListener("scroll", () => { collerColonne(); cancelAnimationFrame(hz); hz = requestAnimationFrame(ajusterHauteur); }, { passive: true });
  if (window.ResizeObserver) new ResizeObserver(() => collerColonne()).observe(document.querySelector(".side"));
  $("settingsPanel").addEventListener("toggle", hauteur);
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape" || e.defaultPrevented || document.querySelector("dialog[open], #axePop, #vues[open]")) return;
    if (VISITE && !document.querySelector("dialog[open], #axePop")) { finVisite(true); return; }
    if (state.zoom || state.selected) versEnsemble();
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
