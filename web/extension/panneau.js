"use strict";
// ---------- Le panneau latéral : la fiche de la carte, à côté du vrai site ----------
// propDetail (fiche.js) écrit la fiche avec les données de l'Atlas, comme sur la carte et sur la page de lecture : ses scripts sont repris tels
// quels, rien n'est recopié. Ce panneau ne parle qu'à la porte (porte.js) de son propre onglet, et ses liens ouvrent l'Atlas dans un autre onglet.
(async () => {
  const ONGLET = parseInt(new URLSearchParams(location.search).get("onglet"), 10);
  const RAISONS = { ambigu: "les mêmes mots figurent plusieurs fois, sans rien autour qui les distingue", modifie: "le passage a changé : ce qui l’entoure est là, pas ses mots",
    decoupe: "les mêmes lettres y sont, mais pas les mêmes mots", absent: "citation introuvable dans la page d’aujourd’hui" };
  let canal = null, V = null, FICHE = null, PRET = false, ECHEC = false, LISTE = false;
  const dire = (quoi, plus) => { try { canal?.postMessage({ quoi, ...plus }); } catch {} };
  const { TETE, BARRE, DIRE } = construire(); theme();

  function construire() {
    const app = creer("div", "px-plan"), cote = creer("aside", "side px-fiche"), detail = creer("div", "card detail"), corps = creer("div"), bulle = creer("div"), vides = creer("input");
    const TETE = creer("header", "px-tete"), BARRE = creer("div", "pg-barre"), DIRE = creer("p", "sr"), pied = creer("p", "px-pied");
    app.id = "app"; detail.id = "detail"; detail.tabIndex = -1; corps.id = "detailCorps"; corps.tabIndex = 0; corps.setAttribute("role", "region"); corps.setAttribute("aria-label", "Contenu de la fiche");
    bulle.id = "tooltip"; bulle.setAttribute("role", "status"); vides.type = "checkbox"; vides.id = "axesVides"; vides.hidden = true; DIRE.setAttribute("aria-live", "polite");
    pied.append("Ajouté par l’Atlas des programmes dans votre navigateur. Ce site n’y participe pas, et l’Atlas ne sait pas ce que vous lisez.");
    detail.append(corps); cote.append(BARRE, detail); app.append(cote); document.body.append(TETE, app, pied, DIRE, vides, bulle);
    return { TETE, BARRE, DIRE };
  }
  function theme() {
    const suivre = () => { document.documentElement.dataset.dark = SOMBRE.matches ? "1" : "0"; if (FICHE) dessiner(); }, SOMBRE = matchMedia("(prefers-color-scheme: dark)");
    SOMBRE.addEventListener("change", suivre); suivre();
  }
  const petit = (texte, titre, action) => { const b = bouton(texte, action, "pg-btn pg-petit"); b.title = titre; b.setAttribute("aria-label", titre); return b; };
  const de = id => FICHE?.propositions.find(x => x.id === id) || null, trouvee = x => V.places[x.id]?.some(r => r === null);
  const rangees = () => FICHE.propositions.filter(trouvee).sort((a, b) => V.ordre[a.id] - V.ordre[b.id]);   // l'ordre de la page
  const lignePubliee = x => PAR_UID.get(x.id) || null;

  function dessiner() {
    if (!FICHE || !V) return;
    const c = FICHE.candidat, x = LISTE ? null : de(V.garde), l = rangees(), i = l.findIndex(y => y.id === V.garde);
    const nom = creer("b", "", c.name), qui = creer("div", "px-qui"), n = l.length;
    qui.append(etoileEl(c.id), nom); TETE.replaceChildren(qui);
    const contours = bouton("Contours", () => dire("contours", { oui: !V.contours }), "pg-btn"), liste = bouton(x ? `${n} proposition${n > 1 ? "s" : ""}` : "Revenir à la fiche", () => { LISTE = !!x; dessiner(); $("detailCorps").focus({ preventScroll: true }); }, "pg-btn"), pas = creer("span", "pg-pas");
    contours.setAttribute("aria-pressed", String(V.contours)); liste.hidden = !x && !V.garde;
    pas.append(petit("‹", "Proposition précédente", () => dire("pas", { sens: -1 })), creer("span", "muted", i < 0 ? `${n} ici` : `${i + 1} / ${n}`), petit("›", "Proposition suivante", () => dire("pas", { sens: 1 })));
    BARRE.replaceChildren(liste, contours, pas);
    const box = $("detail"), corps = $("detailCorps"), ici = document.activeElement?.closest?.("#detail"), meme = corps.dataset.cle === (x?.id || "liste"), haut = meme ? corps.scrollTop : 0;
    hideTip(); box.replaceChildren(); box.classList.remove("guide", "a-cand"); box.style.removeProperty("--cand"); box.head = null;
    if (x) { box.head = creer("div", "detail-head"); box.append(box.head); }
    if (!x) sommaire(box);
    else if (ECHEC) box.append(creer("p", "pg-avis", "Fiche indisponible : les données de l’Atlas n’ont pas pu être lues."));
    else if (!PRET) box.append(creer("p", "muted", "Chargement de la fiche…"));
    else lireProposition(box, x);
    corps.replaceChildren(...[...box.childNodes].filter(e => e !== box.head)); box.append(corps); corps.scrollTop = haut; corps.dataset.cle = x?.id || "liste";
    if (ici) corps.focus({ preventScroll: true });
    versAtlas(box);
  }
  function lireProposition(box, x) {
    const q = lignePubliee(x), p = porteuse(q), manques = [...new Set((V.places[x.id] || []).filter(Boolean))];
    if (p) propDetail(box, p);
    else if (!q) box.append(creer("p", "muted", "Cette proposition n’est plus publiée."));
    else {   // principe, constat, passage pas encore classé : la carte n'en a pas de fiche
      enteteFiche(box, { c: q.c, t: q.t, st: "", titre: q.title }); couleurFiche(box, q.c); resumeDetail(box, q); extraitDetail(box, q);
      const s = creer("p", "fiche-statut"), a = q.ro === "a_classer";
      s.append(creer("b", "", a ? "Pas encore classé." : "Sans mesure précise."), a ? " L’Atlas ne place ni ne compare ce passage pour l’instant." : " Principe, constat ou objectif : l’Atlas ne le place pas et ne le compare pas."); box.append(s);
    }
    if (x.ref) box.append(creer("p", "pg-avis", `${x.ro === "reprise" ? "Ce passage redit" : "Ce passage fait partie de"} « ${x.ref} ». L’Atlas compte cette proposition une seule fois : la fiche est la sienne.`));
    if (manques.length) box.append(creer("p", "pg-avis", `${trouvee(x) ? "Contour partiel" : "Sans contour ici"} : ${manques.map(r => RAISONS[r] || RAISONS.absent).join(" ; ")}.`));
  }
  function sommaire(box) {
    const la = rangees(), non = FICHE.propositions.filter(x => !trouvee(x)), liste = creer("div", "axlist pg-liste"), ul = creer("ul");
    const ligne = x => { const li = creer("li"), b = bouton(x.title, () => { LISTE = false; dire("choisir", { id: x.id }); }, ""); if (x.id === V.garde) b.setAttribute("aria-current", "true"); li.append(b); return li; };
    box.classList.add("guide"); ul.append(...la.map(ligne)); liste.append(ul);
    box.append(creer("h2", "guide-titre", "Dans cette page"), creer("p", "muted", FICHE.titre));
    if (!la.length) box.append(creer("p", "pg-avis", "Les passages relevés par l’Atlas ne sont pas encore retrouvés dans cette page. Elle a pu changer depuis la lecture."));
    else box.append(creer("p", "", "Un contour, une proposition. Cliquez dans le texte entouré, ou choisissez ici."), liste);
    if (non.length) { const d = creer("details"), u = creer("ul"); u.append(...non.map(x => creer("li", "", `${x.title} : ${RAISONS[(V.places[x.id] || []).find(Boolean)] || RAISONS.absent}`))); d.append(creer("summary", "", `${non.length} sans contour dans cette page`), u); box.append(d); }
  }

  // Un lien de la fiche vers le site de l'Atlas s'ouvre dans un autre onglet : le visiteur ne quitte pas la page du candidat.
  function versAtlas(box) {
    for (const a of box.querySelectorAll("a[href]")) { const h = a.getAttribute("href"); if (/^[#/]/.test(h)) { a.href = ATLAS + (h[0] === "#" ? "/" : "") + h; a.target = "_blank"; a.rel = "noopener"; } }
  }
  const carte = ecarts => window.open(`${ATLAS}/#carte?${new URLSearchParams(ecarts)}`, "_blank", "noopener");
  render = renderDetail = dessiner;
  planUrl = revealDetail = ecrireUrl = () => {};
  fermerFiche = () => { LISTE = true; dessiner(); };
  selectCand = c => carte({ fiche: c });
  allerTheme = t => carte({ themeOuvert: t });
  ouvrirSujet = id => carte({ sujet: id, affichage: "sujet" });
  allerAffichage = () => { const p = porteuse(lignePubliee(de(V.garde) || {})); carte(p ? { proposition: p.id } : {}); };
  goToProp = (_, p) => { const x = [p, ...(RATTACHEES.get(p.id) || [])].map(m => de(m.id)).find(x => x && trouvee(x)); if (x) dire("choisir", { id: x.id }); else carte({ proposition: p.id }); };

  const json = async f => (await fetch(f)).json();
  // Le site change de page, ou se recharge : la porte s'en va puis revient. Le panneau attend la suivante.
  function relier() {
    const c = chrome.tabs.connect(ONGLET, { name: "panneau", frameId: 0 }); canal = c;
    c.onMessage.addListener(entendre);
    c.onDisconnect.addListener(() => { void chrome.runtime.lastError; if (canal === c) canal = null; setTimeout(relier, 400); });
  }
  async function entendre(m) {
    if (m.quoi !== "etat") return;
    const avant = V?.garde; V = m;
    if (m.garde && m.garde !== avant) LISTE = false;
    if (FICHE?.cle !== m.cle) {
      FICHE = await json(`donnees/pages/${m.cle}.json`);
      if (!PRET) { const c = FICHE.candidat; CANDS = new Map([[c.id, c]]); THEMES = new Map(); D = { proposals: [], sous_themes: [], themes: [], meta: {} }; }
    }
    dessiner();
    if (V.garde && V.garde !== avant) DIRE.textContent = `Proposition gardée : ${de(V.garde)?.title}.`;
  }
  relier();
  try {
    const flux = (await fetch("donnees/atlas.json.gz")).body.pipeThrough(new DecompressionStream("gzip"));
    poserDonnees(await new Response(flux).json()); DEPART = copieVue(state); state.affichage = "sujet"; initSurvol(); PRET = true;
  } catch (e) { console.error(e); ECHEC = true; }
  dessiner();
})();
