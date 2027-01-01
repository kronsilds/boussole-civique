"use strict";
// ---------- Le panneau latéral : la fiche de la carte, à côté du vrai site, ou de deux ----------
// propDetail (fiche.js) écrit la fiche avec les données de l'Atlas, comme sur la carte et sur la page de lecture, et programme_miroir.js la
// comparaison de deux passages : ces scripts sont repris tels quels, rien n'est recopié. Le panneau appartient à une fenêtre ; ses contextes appartiennent chacun à un onglet ou à une paire miroir. Il ne parle
// qu'aux portes (porte.js) des onglets qu'il montre, et ses liens ouvrent l'Atlas dans un autre onglet.
(async () => {
  if (!(await Activation.verifier())) return;
  const RAISONS = { ambigu: "les mêmes mots figurent plusieurs fois, sans rien autour qui les distingue", modifie: "le passage a changé : ce qui l’entoure est là, pas ses mots",
    decoupe: "les mêmes lettres y sont, mais pas les mêmes mots", absent: "citation introuvable dans la page d’aujourd’hui",
    attente: "recherche en cours", sans_texte: "page de PDF sans texte lisible, sans doute une image", incline: "texte incliné", sans_trace: "le PDF contient ces mots, mais rien ne s’en voit sur la page" };
  const COFFRE = await Coffre.pret(), FICHES = new Map(), lirePage = cle => FICHES.get(cle) || FICHES.set(cle, COFFRE.part(`page:${cle}`)).get(cle);   // une seule version, du début à la fin
  // Un côté : l'onglet suivi, le canal vers sa porte, l'état qu'elle raconte (V) et les propositions de sa page. SEUL suit l'onglet affiché ;
  // A et B sont ceux du miroir, et restent branchés si l'on va voir un autre onglet.
  const cote = lettre => ({ cote: lettre, tab: null, canal: null, V: null, page: null, dits: "", attendu: null, fait: "", saut: "", voulus: new Set() });   // voulus : choix demandés par le panneau, à ne pas prendre pour ceux du visiteur
  const SEUL = cote("A"), A = cote("A"), B = cote("B");
  let ACTIF = null, MIROIR = null, PRET = false, ECHEC = false, VUE = "", LU = "", SUIVRE = true;   // VUE : "", "liste", "choix" (le programme d'en face) ou "choixA" (celui d'ici) ; LU : "" compare, "A" ou "B"
  const { pages: TOUTES, candidats, date: DATE, sans_contour: ABSENTES = [] } = await COFFRE.part("index"), INDEX = await COFFRE.part("miroir"), PDFS = TOUTES.filter(d => d.pdf && Coffre.connue(d)), PAGES = TOUTES.filter(Coffre.connue).map(d => ({ ...d, url: Coffre.adresseDe(d) })), DONNEES = Coffre.jour(DATE);
  const FENETRE = (await chrome.windows.getCurrent()).id;
  // Un onglet extérieur ne peut jamais piloter un miroir en pause. Les ports ne sont ouverts que pour le contexte affiché.
  const CONTEXTES = new Map(); let TRANSITION = false;
  CANDS = new Map(candidats.map(c => [c.id, c])); THEMES = new Map(); D = { proposals: [], sous_themes: [], themes: [], meta: {} };   // l'essentiel, avant l'export
  const { TETE, BARRE, DIRE } = construire(); theme();

  function construire() {
    const app = creer("div", "px-plan"), cadre = creer("aside", "side px-fiche"), detail = creer("div", "card detail"), corps = creer("div"), bulle = creer("div"), vides = creer("input");
    const TETE = creer("header", "px-tete"), BARRE = creer("div", "pg-barre"), DIRE = creer("p", "sr"), pied = creer("p", "px-pied");
    app.id = "app"; detail.id = "detail"; detail.tabIndex = -1; corps.id = "detailCorps"; corps.tabIndex = 0; corps.setAttribute("role", "region"); corps.setAttribute("aria-label", "Contenu de la fiche");
    bulle.id = "tooltip"; bulle.setAttribute("role", "status"); vides.type = "checkbox"; vides.id = "axesVides"; vides.hidden = true; DIRE.setAttribute("aria-live", "polite");
    const conf = creer("a", "px-lien-atlas", "Confidentialité"); conf.href = `${ATLAS}/extension/confidentialite`; conf.target = "_blank"; conf.rel = "noopener";
    pied.append(`Ajouté par l’Atlas des programmes dans votre navigateur${DONNEES ? `, avec ses données du ${DONNEES}` : ""}. Les sites n’y participent pas, et l’Atlas ne sait pas ce que vous lisez. `, conf);
    const neuves = creer("button", "pg-btn", "Nouvelles données : recharger la fiche"); neuves.type = "button"; neuves.hidden = true; neuves.onclick = () => location.reload();
    chrome.runtime.onMessage.addListener((m, qui) => { if (m?.quoi === "donnees" && qui.id === chrome.runtime.id) Coffre.acces().then(a => { neuves.hidden = a.version === COFFRE.version; }); });
    pied.prepend(neuves);
    detail.append(corps); cadre.append(BARRE, detail); app.append(cadre); document.body.append(TETE, app, pied, DIRE, vides, bulle);
    return { TETE, BARRE, DIRE };
  }
  function theme() {
    const suivre = () => { document.documentElement.dataset.dark = SOMBRE.matches ? "1" : "0"; if (ACTIF !== null) dessiner(); }, SOMBRE = matchMedia("(prefers-color-scheme: dark)");
    SOMBRE.addEventListener("change", suivre); suivre();
  }

  // ---------- ce que chaque côté sait ----------
  const dire = (p, quoi, plus) => { try { p.canal?.postMessage({ quoi, ...plus }); } catch {} };
  const de = (p, id) => (id && p.page?.propositions.find(x => x.id === id)) || null, trouvee = (p, x) => !!p.V?.places[x.id]?.some(r => r === null);
  const vu = p => de(p, p.V?.survol) || de(p, p.V?.garde);
  const rangees = p => (p.page && p.V ? p.page.propositions.filter(x => trouvee(p, x)).sort((a, b) => p.V.ordre[a.id] - p.V.ordre[b.id]) : []);   // l'ordre de la page
  const lignePubliee = x => (x ? PAR_UID.get(x.id) || null : null), ficheDe = x => porteuse(lignePubliee(x));
  const enMiroir = () => !!MIROIR && (ACTIF === A.tab || ACTIF === B.tab), ici = () => (enMiroir() ? (LU === "B" ? B : A) : SEUL);
  const M = Miroir.entre({ A, B, lue: ficheDe, c: p => p.page.candidat.id, propositions: rangees, ligne: lignePubliee, ficheDe, total: (c, s) => INDEX.sujets[c]?.[s] || 0, lieu: "ce document",
    carte: a => `/#carte?${new URLSearchParams({ proposition: ficheDe(a).id, sujet: M.sujetDe(a), affichage: "sujet" })}`, entiere: p => { LU = p.cote; dessiner(); }, dansA: x => dire(A, "choisir", { id: x.id }), apercu: apercuMiroir });

  // ---------- les onglets ----------
  function quitter(p) { const c = p.canal; p.canal = p.V = p.page = null; p.dits = ""; c?.disconnect(); }
  function relier(p, tab) {
    quitter(p); p.tab = tab; p.fait = ""; p.saut = ""; p.voulus.clear();
    if (tab === null) return;
    const c = p.canal = chrome.tabs.connect(tab, { name: "panneau", frameId: 0 });
    c.onMessage.addListener(m => p.canal === c && entendre(p, m, c));
    dire(p, "version", { v: COFFRE.version });
    c.onDisconnect.addListener(() => { void chrome.runtime.lastError; if (p.canal === c) { p.canal = p.V = p.page = null; p.dits = ""; dessiner(); } });   // page inconnue de l'Atlas, ou qui se recharge
  }
  // Une page vient d'être reconnue dans un onglet suivi : on s'y branche. Rien d'autre ne passe par là.
  chrome.runtime.onMessage.addListener((m, qui) => {
    if (m?.quoi !== "prete" || qui.id !== chrome.runtime.id || !qui.tab) return;
    for (const p of MIROIR ? [A, B, SEUL] : [SEUL]) if (p.tab === qui.tab.id && !p.canal) relier(p, p.tab);
  });
  function oublier(ctx) { for (const [tab, c] of CONTEXTES) if (c === ctx) CONTEXTES.delete(tab); }
  function memoriser() {
    if (ACTIF === null) return;
    const ctx = { miroir: MIROIR, a: A.tab, b: B.tab, vue: VUE, lu: LU, suivre: SUIVRE, attenduA: A.attendu, attenduB: B.attendu };
    for (const tab of MIROIR ? [A.tab, B.tab] : [ACTIF]) if (tab !== null) CONTEXTES.set(tab, ctx);
    // Les sélections elles-mêmes restent dans chaque porte. Débrancher évite toute navigation en arrière-plan.
    for (const p of [SEUL, A, B]) { relier(p, null); p.attendu = null; }
  }
  function suivreOnglet(tab) {
    if (tab === ACTIF) return;
    if (MIROIR && (tab === A.tab || tab === B.tab)) { ACTIF = tab; dessiner(); return; }
    memoriser();
    const ctx = CONTEXTES.get(tab); if (ctx) oublier(ctx);
    ACTIF = tab; MIROIR = ctx?.miroir || null;
    VUE = ctx?.vue || ""; LU = ctx?.lu || ""; SUIVRE = ctx?.suivre ?? true;
    if (MIROIR) { A.attendu = ctx.attenduA; B.attendu = ctx.attenduB; relier(A, ctx.a); relier(B, ctx.b); }
    else relier(SEUL, tab);
    dessiner();
  }
  const suivreActif = async () => { const t = (await chrome.tabs.query({ active: true, windowId: FENETRE }))[0]; if (t) suivreOnglet(t.id); };
  chrome.tabs.onActivated.addListener(({ tabId, windowId }) => { if (!TRANSITION && windowId === FENETRE) suivreOnglet(tabId); });
  function retireContexte(tab) {
    const ctx = CONTEXTES.get(tab); if (ctx) oublier(ctx);
  }
  chrome.tabs.onRemoved.addListener(tab => {
    retireContexte(tab);
    if (MIROIR && !MIROIR.fini && (tab === A.tab || tab === B.tab)) finMiroir();
  });
  chrome.tabs.onUpdated.addListener((tab, quoi) => {
    if (quoi.splitViewId !== -1) return;
    retireContexte(tab);
    if (MIROIR && MIROIR.vue !== null && !MIROIR.fini && (tab === A.tab || tab === B.tab)) finMiroir();
  });

  async function entendre(p, m, canal) {
    if (m.quoi === "survol") { if (p.V) { p.V.survol = m.id; if (enMiroir()) { colorer(); bientot(m.id); } } return; }
    if (m.quoi === "autre") {   // notre lot n'est plus rangé (deux mises à jour depuis l'ouverture du panneau) : repartir du plus récent, une fois
      if (sessionStorage.recharge !== COFFRE.version) { sessionStorage.recharge = COFFRE.version; location.reload(); }
      return;
    }
    if (m.quoi !== "etat" || m.version !== COFFRE.version) return;   // jamais une page et des fiches de deux dates
    const connu = !!p.V, avant = p.V?.garde; p.V = { ...m, survol: p.V?.survol || null };
    if (p.page?.cle !== m.cle) { p.page = null; const page = await lirePage(m.cle); if (p.canal !== canal || p.V?.cle !== m.cle) return; p.page = page; }
    const change = p.V.garde !== avant, demande = p.voulus.delete(p.V.garde);
    if (change && p.V.garde && VUE === "liste") VUE = "";
    if (p === A && A.attendu) {   // A vient de changer de page pour suivre B : y choisir le passage dès qu'il est trouvé
      if (p.V.garde && !demande) A.attendu = null;   // le visiteur a déjà choisi
      else if (trouvee(A, { id: A.attendu })) { const id = A.attendu; A.attendu = null; colorer(); mener(A, id); return dessiner(); }
    }
    if (MIROIR) { colorer(); if (p === B && connu && change && !demande && p.V.garde) ramener(); else if (p === A && demande) B.fait = but(); else if (p === A ? change : p === B) aligner(); }
    dessiner();
    if (change && p.V.garde) { const rel = enMiroir() && PRET && Miroir.REL.get(M.relationDe(vu(A), vu(B))); DIRE.textContent = `Proposition gardée : ${de(p, p.V.garde)?.title}.${rel ? ` ${rel.mots}.` : ""}`; }
  }
  let APERCU = 0;
  const bientot = id => { clearTimeout(APERCU); APERCU = setTimeout(dessiner, id ? 60 : 140); };   // passer d'un contour au voisin ne fait pas clignoter la fiche

  // ---------- le miroir ----------
  // Les couleurs de relation ne sont que dans B, comme sur la page de lecture ; chaque site porte sa lettre.
  function colorer() {
    if (!MIROIR || !PRET) return;
    const etat = M.etats(A.page && vu(A));
    for (const p of [A, B]) {
      if (!p.canal || !p.page) continue;
      const r = p === B && A.page ? Object.fromEntries(p.page.propositions.map(x => [x.id, etat(x)])) : null, dits = p.cote + JSON.stringify(r);
      if (dits !== p.dits) { p.dits = dits; dire(p, "miroir", { r, cote: p.cote }); }
    }
  }
  // B suit le sujet de A : la première proposition comparable, à défaut la première du sujet, sinon aucune (et on le dit). Le site d'en face met
  // du temps à venir : on y retourne tant que rien n'est trouvé, une seule fois sinon, pour laisser le visiteur y choisir autre chose.
  const but = () => `${A.V?.cle}|${A.V?.garde}|${B.V?.cle}`, mener = (p, id) => { p.voulus.add(id); dire(p, "choisir", { id }); };
  // La première proposition du même sujet qui se compare à `x`, à défaut la première du sujet.
  const pareille = (x, l) => { const memes = l.filter(y => M.relationDe(x, y)); return memes.find(y => !["sans", "noq"].includes(M.relationDe(x, y))) || memes[0]; };
  // Une page de site ne parle souvent que de quelques sujets. Quand celui de `x` n'est pas dans la page de `p`, son candidat en parle peut-être dans
  // une autre : la plus fournie, d'abord sur le même site.
  const deSite = d => !d.pdf && new URL(d.url).host, pageDe = p => PAGES.find(d => d.cle === p.page?.cle);
  function autrePage(p, x) {
    const s = M.sujetDe(x), ici = pageDe(p); if (!s || !ici || p.page.propositions.some(y => M.sujetDe(y) === s)) return null;
    const meme = d => +!!(deSite(ici) && deSite(d) === deSite(ici));
    return PAGES.filter(d => d.c === ici.c && d.cle !== ici.cle && d.s[s]).sort((a, b) => meme(b) - meme(a) || b.s[s] - a.s[s])[0] || null;
  }
  async function allerPage(p, d, x) {
    p.saut = x.id; const tab = p.tab, miroir = MIROIR, page = await lirePage(d.cle), y = page && pareille(x, page.propositions); if (!y || !enMiroir() || MIROIR !== miroir || p.tab !== tab) return;
    quitter(p); p.attendu = y.id; p.fait = ""; if (LU === p.cote) LU = ""; dessiner(); await chrome.tabs.update(tab, { url: d.url });
  }
  // Un autre programme dans l'onglet lu : seul, ou en A face à B, où l'on va au passage du sujet choisi dans B s'il y en a un.
  async function changerIci(d, x) {
    VUE = "";
    if (!enMiroir()) { const tab = SEUL.tab; if (tab !== null && tab === ACTIF) await chrome.tabs.update(tab, { url: d.url }); return; }
    if (A.page?.cle === d.cle) return dessiner();
    const tab = A.tab, miroir = MIROIR, page = x && (await lirePage(d.cle)), y = page && pareille(x, page.propositions);
    if (MIROIR !== miroir || A.tab !== tab) return;
    quitter(A); LU = ""; A.attendu = y?.id || null; A.saut = x?.id || ""; A.fait = ""; dessiner(); await chrome.tabs.update(tab, { url: d.url });
  }
  // Suivre un sujet jusqu'à une autre page du même site : une seule fois par choix. Un PDF ou un autre site ne s'ouvre que sur le bouton.
  function suivrePage(p, x) {
    const d = p.saut !== x.id && autrePage(p, x); if (!d || !deSite(d) || deSite(d) !== deSite(pageDe(p))) return false;
    allerPage(p, d, x).catch(console.warn); return true;
  }
  // Dans l'autre sens : le visiteur choisit dans B, A va au même sujet, au besoin dans une autre page de son site. Si A y est déjà, il montre le passage.
  function ramener() {
    A.attendu = B.attendu = null; B.fait = but();
    if (!SUIVRE || !PRET || !A.page || !B.page) return;
    const b = de(B, B.V.garde), s = M.sujetDe(b);
    if (!s) return;
    const a = de(A, A.V.garde), comparable = y => !!y && !["sans", "noq", undefined, null].includes(M.relationDe(b, y)), x = comparable(a) ? a : pareille(b, rangees(A)) || (M.sujetDe(a) === s ? a : null);
    if (x) mener(A, x.id); else suivrePage(A, b);
  }
  function aligner(force) {
    if (!PRET || !B.page || !A.page) return;
    const la = rangees(B), a = de(A, A.V.garde), s = M.sujetDe(a);
    if (A.attendu) return;   // A change de page : il choisira tout à l'heure
    if (B.attendu) { const x = la.find(x => x.id === B.attendu); if (x) { B.attendu = null; B.fait = but(); mener(B, x.id); } if (x || !la.length) return; }
    if (!SUIVRE || !a || !la.length || (!force && B.fait === but())) return;
    if (!force && s && M.sujetDe(de(B, B.V.garde)) === s) { B.fait = but(); return; }
    const x = pareille(a, la);
    if (!x && suivrePage(B, a)) return;
    if (x) B.fait = but();
    if (x || B.V.garde) mener(B, x ? x.id : null);
  }
  async function ouvrirMiroir(doc, uid) {
    VUE = LU = ""; B.attendu = uid || null; B.fait = "";
    if (enMiroir()) {   // l'autre site est déjà en face : il change de page
      if (B.V?.cle === doc.cle) { aligner(true); return dessiner(); }
      quitter(B); dessiner(); return void await chrome.tabs.update(B.tab, { url: doc.url });
    }
    if (TRANSITION) return; TRANSITION = true;
    try {
    const moi = await chrome.tabs.get(ACTIF), cree = { windowId: moi.windowId, url: doc.url, index: moi.index + 1, active: false, pinned: moi.pinned, openerTabId: moi.id };
    let en_face = null, vue = null, avant = null;
    if (typeof chrome.tabs.createSplit === "function") {   // Chrome 155 et suivants : deux onglets côte à côte dans la même fenêtre
      en_face = await chrome.tabs.create(cree);
      try {
        if (moi.groupId > -1) await chrome.tabs.group({ groupId: moi.groupId, tabIds: en_face.id });
        vue = await chrome.tabs.createSplit([moi.id, en_face.id]);
      } catch (e) { console.warn(e); await chrome.tabs.remove(en_face.id).catch(() => {}); en_face = null; }
    }
    if (!en_face) {   // sinon, deux fenêtres côte à côte ; la première garde le panneau, donc un peu plus de place
      const f = await chrome.windows.get(FENETRE), { availLeft: x = 0, availTop: y = 0, availWidth: l, availHeight: h } = screen, large = Math.min(l - 420, Math.round((l + innerWidth) / 2));
      avant = { state: f.state, left: f.left, top: f.top, width: f.width, height: f.height };
      if (f.state !== "normal") await chrome.windows.update(FENETRE, { state: "normal" });
      await chrome.windows.update(FENETRE, { left: x, top: y, width: large, height: h });
      const place = { left: x + large, top: y, width: l - large, height: h }, g = await chrome.windows.create({ url: doc.url, ...place, focused: false });
      en_face = g.tabs[0]; await chrome.windows.update(g.id, place).catch(() => {});   // certaines versions n'en tiennent compte qu'ensuite
    }
    MIROIR = { vue, avant, premier: moi.id, ouvert: en_face.id }; relier(SEUL, null); relier(A, moi.id); B.tab = en_face.id; relier(B, B.tab);
    dessiner();
    } finally { TRANSITION = false; await suivreActif(); }
  }
  // Le miroir s'arrête, ici ou parce qu'un des deux onglets a disparu : les sites reprennent leurs couleurs, la fenêtre sa taille.
  async function finMiroir() {
    const { avant } = MIROIR; MIROIR = null; LU = ""; if (VUE.startsWith("choix")) VUE = "";
    for (const p of [A, B]) relier(p, null);
    if (avant) { const { state, ...bornes } = avant; await chrome.windows.update(FENETRE, bornes).catch(() => {}); if (state !== "normal") await chrome.windows.update(FENETRE, { state }).catch(() => {}); }
    ACTIF = null; await suivreActif();
  }
  // « Quitter » ne ferme que l'onglet que l'Atlas a ouvert, même après une inversion, et seulement s'il montre encore une page annotée : le
  // visiteur a pu y aller ailleurs.
  async function fermerMiroir() {
    const { vue, premier, ouvert } = MIROIR, connue = [A, B].some(p => p.tab === ouvert && p.canal);
    MIROIR.fini = true; TRANSITION = true;
    try {
    if (vue !== null) await chrome.tabs.unsplit(vue).catch(() => {});
    await chrome.tabs.update(premier, { active: true }).catch(() => {});
    if (connue) await chrome.tabs.remove(ouvert).catch(() => {});
    await finMiroir();
    } finally { TRANSITION = false; await suivreActif(); }
  }
  function inverser() { A.attendu = B.attendu = null; const a = A.tab, b = B.tab; LU = LU && (LU === "A" ? "B" : "A"); relier(A, b); relier(B, a); dessiner(); placer().catch(console.warn); }
  // A est à gauche : à l'écran, les documents suivent leur lettre. Dans une vue partagée, changer l'ordre des onglets les échange sans la défaire ;
  // sinon, ce sont les deux fenêtres qui changent de place, chacune gardant sa largeur.
  async function placer() {
    const [a, b] = await Promise.all([A, B].map(p => chrome.tabs.get(p.tab)));
    if (a.windowId === b.windowId) return void (a.index > b.index && (await chrome.tabs.move(a.id, { index: b.index })));
    const [f, g] = await Promise.all([a, b].map(t => chrome.windows.get(t.windowId)));
    if (f.left > g.left) { await chrome.windows.update(f.id, { left: g.left }); await chrome.windows.update(g.id, { left: g.left + f.width }); }
  }

  // ---------- dessiner ----------
  const petit = (texte, titre, action) => { const b = bouton(texte, action, "pg-btn pg-petit"); b.title = titre; b.setAttribute("aria-label", titre); return b; };
  const appuye = (b, oui) => { b.setAttribute("aria-pressed", String(!!oui)); return b; };
  const voir = vue => { VUE = VUE === vue ? "" : vue; dessiner(); if (VUE) (document.querySelector("#detail input") || $("detailCorps")).focus({ preventScroll: true }); };
  function tete() {
    const qui = p => { const e = creer("div", "px-qui"), c = p.page?.candidat; if (enMiroir()) e.append(Miroir.lettre(p)); if (c) e.append(etoileEl(c.id)); e.append(creer("b", "", c ? (enMiroir() ? candShort(c.id) : c.name) : enMiroir() ? "…" : "Atlas des programmes")); return e; };
    // Le nom ouvre la liste des programmes, des deux côtés.
    const choix = (p, vue, titre, dit) => { const b = appuye(bouton("", () => voir(vue), "pg-btn px-face"), VUE === vue); b.append(qui(p)); b.title = titre; b.setAttribute("aria-label", `${dit} : ${p.page?.candidat.name || "page en chargement"}. Changer`); return b; };
    if (!enMiroir()) return void TETE.replaceChildren(...(SEUL.page ? [choix(SEUL, "choixA", "Lire un autre programme", "Programme lu"), appuye(bouton("Miroir", () => voir("choix"), "pg-btn"), VUE === "choix")] : [qui(SEUL)]));
    TETE.replaceChildren(choix(A, "choixA", "Mettre un autre programme en A", "En A"), petit("⇄", "Inverser A et B", inverser), choix(B, "choix", "Mettre un autre programme en face", "En face"), petit("×", "Quitter le miroir", fermerMiroir));
  }
  function barre() {
    const p = ici(), l = rangees(p), n = l.length, i = l.findIndex(y => y.id === p.V?.garde), pas = creer("span", "pg-pas"), choix = VUE.startsWith("choix");
    BARRE.replaceChildren(); BARRE.hidden = choix || (!enMiroir() && !p.page);
    if (BARRE.hidden) return;
    const contours = appuye(bouton("Contours", () => { const oui = !p.V?.contours; for (const q of enMiroir() ? [A, B] : [p]) dire(q, "contours", { oui }); }, "pg-btn"), p.V?.contours);
    pas.append(petit("‹", "Proposition précédente", () => dire(p, "pas", { sens: -1 })), creer("span", "muted", i < 0 ? `${n} ici` : `${i + 1} / ${n}`), petit("›", "Proposition suivante", () => dire(p, "pas", { sens: 1 })));
    if (!enMiroir()) {
      const liste = bouton(VUE === "liste" ? "Revenir à la fiche" : `${n} proposition${n > 1 ? "s" : ""}`, () => voir("liste"), "pg-btn"); liste.hidden = !p.V.garde;
      return void BARRE.append(liste, contours, pas);
    }
    const s = creer("span", "seg"); s.setAttribute("role", "group"); s.setAttribute("aria-label", "Fiche affichée");
    for (const [k, mot, titre] of [["", "Comparer", "Comparer les deux passages"], ...[A, B].map(q => [q.cote, q.cote, `Fiche entière : ${q.page?.candidat.name || q.cote}`])]) {
      const t = appuye(bouton(mot, () => { LU = k; VUE = ""; dessiner(); }, ""), k === LU); t.title = titre; if (k) t.setAttribute("aria-label", titre); s.append(t);
    }
    const suivre = appuye(bouton("Suivre le sujet", () => { SUIVRE = !SUIVRE; if (SUIVRE) aligner(true); dessiner(); }, "pg-btn"), SUIVRE), liste = appuye(bouton("Liste", () => voir("liste"), "pg-btn"), VUE === "liste");
    suivre.title = "Choisir dans un site mène l’autre au même sujet"; liste.title = `Toutes les propositions de la page ${p.cote}`;
    BARRE.append(s, pas, liste, contours, suivre);
  }
  function dessiner() {
    if (ACTIF === null) return;
    tete(); barre();
    const p = ici(), a = enMiroir() ? vu(A) : null, b = enMiroir() ? vu(B) : null, x = VUE ? null : enMiroir() ? (LU ? vu(p) : a || b) : de(p, p.V?.garde);
    const cle = [enMiroir() ? MIROIR.premier : ACTIF, VUE, LU, enMiroir(), p.page?.cle, ...(enMiroir() && !LU ? [a?.id, b?.id] : [x?.id])].join("|");
    const box = $("detail"), corps = $("detailCorps"), foyer = document.activeElement?.closest?.("#detail") ? document.activeElement : null, nom = e => e.getAttribute("aria-label") || e.textContent, quoi = foyer && nom(foyer);
    if (VUE.startsWith("choix") && corps.dataset.cle === cle) return;   // une page qui bouge ne doit pas effacer ce qu'on tape
    const haut = corps.dataset.cle === cle ? corps.scrollTop : 0;
    hideTip(); box.replaceChildren(); box.classList.remove("guide", "a-cand"); box.style.removeProperty("--cand"); box.head = null;
    if (x) { box.head = creer("div", "detail-head"); box.append(box.head); }
    if (VUE.startsWith("choix")) choisirPage(box, VUE === "choix" ? "B" : "A");
    else if (!enMiroir() && !p.page) { if (p.canal) box.append(creer("p", "muted", "Lecture de la page…")); else choisirPage(box, ""); }
    else if (enMiroir() && (!A.page || !B.page) && !(LU && p.page)) attente(box);
    else if (!x) sommaire(box, p);
    else if (ECHEC) box.append(creer("p", "pg-avis", "Fiche indisponible : les données de l’Atlas n’ont pas pu être lues."));
    else if (!PRET) box.append(creer("p", "muted", "Chargement de la fiche…"));
    else if (enMiroir() && !LU) {
      const k = creer("div", "px-cles"); M.cles(k, a, B.V.garde, id => dire(B, "choisir", { id })); box.append(k); proposerPage(box, a, b); M.comparer(box, a, b);
      if (a) ailleurs(box, a, A);
      if (b && M.sujetDe(b) !== M.sujetDe(a)) ailleurs(box, b, B);
    }
    else { lireProposition(box, p, x); ailleurs(box, x, p); }
    corps.replaceChildren(...[...box.childNodes].filter(e => e !== box.head)); box.append(corps); corps.scrollTop = haut; corps.dataset.cle = cle;
    if (foyer && !foyer.isConnected) ([...corps.querySelectorAll("a, button, summary")].find(e => nom(e) === quoi) || corps).focus({ preventScroll: true });
    versAtlas(box);
  }
  // Rien à comparer dans une des deux pages, mais le candidat en parle ailleurs : le dire en haut, avec de quoi y aller.
  function proposerPage(box, a, b) {
    if (M.relationDe(a, b)) return;
    for (const [p, x] of [[A, b], [B, a]]) {
      const d = x && autrePage(p, x); if (!d) continue;
      const e = creer("div", "px-autre"), nom = CANDS.get(d.c).name;
      e.append(creer("p", "", `${nom} parle de ce sujet dans ${d.pdf ? "un PDF" : "une autre page"} : ${d.titre}.`), bouton(`L’ouvrir en ${p.cote}`, () => allerPage(p, d, x), "sj-btn")); box.append(e);
    }
  }
  function attente(box) {
    const p = A.page ? B : A;
    box.append(creer("p", "muted", `Le document ${p.cote} se charge…`), creer("p", "pg-avis", `Si rien ne vient, la page ouverte en ${p.cote} n’est pas une page annotée par l’Atlas : choisissez-en une autre, ou revenez en arrière sur le site. Pour un PDF, c’est là que l’extension demande à pouvoir le lire.`));
    box.append(bouton("Choisir une autre page", () => voir(p === B ? "choix" : "choixA"), "sj-btn"));
  }
  function lireProposition(box, p, x) {
    const q = lignePubliee(x), r = porteuse(q), manques = [...new Set((p.V.places[x.id] || []).filter(Boolean))];
    if (r) propDetail(box, r);
    else if (!q) box.append(creer("p", "muted", "Cette proposition n’est plus publiée."));
    else {   // principe, constat, passage pas encore classé : la carte n'en a pas de fiche
      enteteFiche(box, { c: q.c, t: q.t, st: "", titre: q.title }); couleurFiche(box, q.c); resumeDetail(box, q); extraitDetail(box, q);
      const s = creer("p", "fiche-statut"), a = q.ro === "a_classer";
      s.append(creer("b", "", a ? "Pas encore classé." : "Sans mesure précise."), a ? " L’Atlas ne place ni ne compare ce passage pour l’instant." : " Principe, constat ou objectif : l’Atlas ne le place pas et ne le compare pas."); box.append(s);
    }
    if (x.ref) box.append(creer("p", "pg-avis", `${x.ro === "reprise" ? "Ce passage redit" : "Ce passage fait partie de"} « ${x.ref} ». L’Atlas compte cette proposition une seule fois : la fiche est la sienne.`));
    if (manques.length) box.append(creer("p", "pg-avis", `${trouvee(p, x) ? "Contour partiel" : "Sans contour ici"} : ${manques.map(r => RAISONS[r] || RAISONS.absent).join(" ; ")}.`));
  }
  function listeAbsentes(l, titre) {
    if (!l.length) return null;
    const d = creer("details", "px-sans"), ul = creer("ul");
    d.append(creer("summary", "", titre || (l.length + " sans contour préparé — fiches sur l’Atlas")), ul);
    for (const x of l) {
      const li = creer("li"), a = creer("a", "", x.titre);
      a.href = ATLAS + "/#carte?" + new URLSearchParams({ proposition: x.id }); a.target = "_blank"; a.rel = "noopener";
      li.dataset.mots = foldText((CANDS.get(x.c)?.name || "") + " " + x.titre + " " + Coffre.raisonContour(x.raison));
      li.append(a, creer("small", "muted", Coffre.raisonContour(x.raison))); ul.append(li);
    }
    return d;
  }
  function sommaire(box, p) {
    const la = rangees(p), non = p.page.propositions.filter(x => !trouvee(p, x)), liste = creer("div", "axlist pg-liste"), ul = creer("ul");
    const ligne = x => { const li = creer("li"), b = bouton(x.title, () => { VUE = ""; dire(p, "choisir", { id: x.id }); }, ""); if (x.id === p.V.garde) b.setAttribute("aria-current", "true"); li.append(b); return li; };
    box.classList.add("guide"); ul.append(...la.map(ligne)); liste.append(ul);
    box.append(creer("h2", "guide-titre", enMiroir() ? `Dans la page ${p.cote}` : "Dans cette page"), creer("p", "muted", p.page.titre));
    if (!la.length) box.append(creer("p", "pg-avis", "Les passages relevés par l’Atlas ne sont pas encore retrouvés dans cette page. Elle a pu changer depuis la lecture."));
    else box.append(creer("p", "", enMiroir() && p === A ? "Choisissez une proposition dans A : celles du même sujet ressortent dans B." : "Un contour, une proposition. Cliquez dans le texte entouré, ou choisissez ici."), liste);
    if (non.length) { const d = creer("details"), u = creer("ul"); u.append(...non.map(x => creer("li", "", `${x.title} : ${RAISONS[(p.V.places[x.id] || []).find(Boolean)] || RAISONS.absent}`))); d.append(creer("summary", "", `${non.length} sans contour dans cette page`), u); box.append(d); }
    const manquantes = listeAbsentes(ABSENTES.filter(x => x.cles.includes(p.page.cle))); if (manquantes) box.append(manquantes);
  }

  // ---------- choisir une page ----------
  // La page de chaque autre candidat qui en dit le plus sur un sujet ; les plus fournies d'abord. Un PDF s'ouvre dans le lecteur de l'extension.
  function surLeSujet(s, c) {
    const par = new Map();
    for (const d of PAGES) if (d.c !== c && d.s[s] && !(par.get(d.c)?.s[s] >= d.s[s])) par.set(d.c, d);
    return [...par.values()].sort((a, b) => b.s[s] - a.s[s] || b.n - a.n);
  }
  function puce(d, n, aller = ouvrirMiroir) {
    const b = bouton("", () => aller(d), "sj-btn"); b.append(etoileEl(d.c), candShort(d.c), creer("span", "muted", String(n)));
    b.title = `${CANDS.get(d.c).name}, ${d.titre} : ${n} proposition${n > 1 ? "s" : ""}`; return b;
  }
  function ailleurs(box, x, ancre) {
    const s = M.sujetDe(x), miroir = enMiroir() ? MIROIR : null, tab = ACTIF;
    if (!s || !ancre.page) return;
    const c = ancre.page.candidat.id, exclus = new Set(miroir ? [A.page?.candidat.id, B.page?.candidat.id] : [c]);
    const l = surLeSujet(s, c).filter(d => !exclus.has(d.c));
    if (!l.length) return;
    const e = creer("p", "pg-ailleurs"), cote = miroir && ancre === B ? "A" : "B";
    const valide = () => miroir ? enMiroir() && MIROIR === miroir && ancre.page?.candidat.id === c : !enMiroir() && ACTIF === tab && SEUL.page?.candidat.id === c;
    const aller = async d => {
      if (!valide()) return;
      if (miroir && ancre === B) return changerIci(d, x);
      const page = await lirePage(d.cle), y = page && pareille(x, page.propositions);
      if (valide()) await ouvrirMiroir(d, y?.id || null);
    };
    if (miroir) {
      const section = creer("section", "px-autres-candidats"); section.dataset.cote = cote;
      section.append(creer("h4", "fiche-groupe", `Autres candidats sur ce sujet : ${sujets().get(s).label}`),
        creer("p", "muted", `Choisir un candidat remplace le document ${cote}, sans quitter le miroir.`));
      e.append(...l.map(d => { const b = puce(d, d.s[s], aller); b.setAttribute("aria-label", `Comparer avec ${CANDS.get(d.c).name} en ${cote}`); return b; }));
      section.append(e); box.append(section);
    } else { e.append("Même sujet, en miroir : ", ...l.map(d => puce(d, d.s[s], aller))); box.append(e); }
  }
  // `face` : pour mettre en regard ; sinon, pour ouvrir dans l'onglet affiché.
  // `ou` : le côté dont on choisit le programme, "B" en face, "A" ici ; vide quand l'onglet n'a pas de page connue. En miroir, le candidat de
  // l'autre côté n'y est pas, et les documents qui parlent du sujet choisi en face passent d'abord.
  function choisirPage(box, ou) {
    const autre = ou === "B" ? (enMiroir() ? A : SEUL) : ou === "A" && enMiroir() ? B : null, moi = autre?.page?.candidat.id || null;
    const x = autre && PRET ? de(autre, autre.V?.garde) : null, s = x && M.sujetDe(x), l = s ? surLeSujet(s, moi) : [];
    const tab = ACTIF, miroir = MIROIR, aller = d => { if (MIROIR !== miroir || (!miroir && ACTIF !== tab)) return; return ou === "B" ? ouvrirMiroir(d) : changerIci(d, x); }, nom = CANDS.get(moi)?.name;
    box.classList.add("guide");
    box.append(creer("h2", "guide-titre", nom ? `Qui mettre en face de ${nom} ?` : ou === "A" ? "Lire un autre programme" : "Lire un programme sur le site du candidat"));
    if (!ou) box.append(creer("p", "", "Aucune proposition de l’Atlas dans cet onglet. Voici les pages où il les entoure."));
    if (l.length) { const e = creer("p", "pg-ailleurs"); e.append(...l.map(d => puce(d, d.s[s], aller))); box.append(creer("h4", "fiche-groupe", `Sur le même sujet : ${sujets().get(s).label}`), e); }
    const q = creer("input", "px-chercher"), tous = creer("div", "px-tous"), rien = creer("p", "muted", "Aucune page ne contient ces mots."); rien.hidden = true;
    q.type = "search"; q.placeholder = "Chercher un candidat ou une page"; q.setAttribute("aria-label", q.placeholder); q.autocomplete = "off";
    for (const c of candidats) if (c.id !== moi) {
      const d = creer("details"), t = creer("summary"), ul = creer("ul"), pages = PAGES.filter(y => y.c === c.id).sort((a, b) => (a.pdf || 0) - (b.pdf || 0) || (s ? (b.s[s] || 0) - (a.s[s] || 0) : 0) || b.n - a.n), web = pages.filter(y => !y.pdf).length;
      t.append(etoileEl(c.id), creer("b", "", c.name), creer("span", "muted", [web && `${web} page${web > 1 ? "s" : ""}`, pages.length > web && `${pages.length - web} PDF`].filter(Boolean).join(", ")));
      for (const y of pages) {
        const li = creer("li"), mots = y.titre + (y.ou ? ` (${y.ou})` : "");
        li.append(bouton(mots, () => aller(y), ""), creer("small", "", (y.pdf ? "PDF · " : "") + (s && y.s[s] ? `${y.s[s]} sur ce sujet` : y.n)));
        li.dataset.mots = foldText(`${c.name} ${mots}`); ul.append(li);
      }
      d.append(t, ul); const non = listeAbsentes(ABSENTES.filter(x => x.c === c.id)); if (non) d.append(non); tous.append(d);
    }
    q.addEventListener("input", () => {
      const mots = foldText(q.value).split(/\s+/).filter(Boolean); let n = 0;
      for (const d of tous.children) { let k = 0; for (const li of d.querySelectorAll("li")) { li.hidden = !mots.every(m => li.dataset.mots.includes(m)); k += !li.hidden; } d.hidden = !k; d.open = !!mots.length && k > 0; const non = d.querySelector(".px-sans"); if (non) { non.hidden = !non.querySelector("li:not([hidden])"); if (mots.length) non.open = !non.hidden; } n += k; }
      rien.hidden = !!n;
    });
    if (l.length) box.append(creer("h4", "fiche-groupe", "Tous les candidats"));
    box.append(q, tous, rien);
  }

  // Un lien de la fiche vers le site de l'Atlas s'ouvre dans un autre onglet : le visiteur ne quitte pas la page du candidat.
  function versAtlas(box) {
    for (const a of box.querySelectorAll("a[href]")) {
      const h = a.getAttribute("href"), pdf = NavigationPDF.trouver(a.href, PDFS);
      if (pdf) {
        const source = a.closest(".fiche-source"), q = source && ficheDe(vu(ici()));
        a.href = NavigationPDF.lecteur(pdf, a.href, q?.url && NavigationPDF.cle(q.url) === NavigationPDF.cle(pdf.url) ? q.page : null, COFFRE.version);
        a.title = "Lire le PDF d’origine avec les contours de l’Atlas"; a.target = "_blank"; a.rel = "noopener";
      } else {
        if (/^[#/]/.test(h)) { a.href = ATLAS + (h[0] === "#" ? "/" : "") + h; a.target = "_blank"; a.rel = "noopener"; }
        // Le même emblème signale le domaine de l’Atlas et non les liens vers un programme, même en PDF.
        try { if (new URL(a.href).origin === new URL(ATLAS).origin) a.classList.add("px-lien-atlas"); } catch {}
      }
    }
    // Les boutons du fil d’Ariane et celui de la carte appellent les routes Atlas ci-dessous.
    for (const b of box.querySelectorAll("button.fil-lien, button.sj-btn")) {
      if (b.matches(".fil-lien") || /^(Voir sur la carte|Voir l’axe |Comparer les candidats$)/.test(b.textContent)) b.classList.add("px-lien-atlas");
    }
  }
  const lienOriginal = lienOrigine;
  lienOrigine = (p, mots, cls = "") => {
    const a = lienOriginal(p, mots, cls), d = NavigationPDF.trouver(p.url, PDFS, INDEX.propositions[p.id]);
    if (d) {
      a.href = NavigationPDF.lecteur(d, p.url, p.page, COFFRE.version);
      a.title = "Lire le PDF d’origine avec les contours de l’Atlas";
    }
    return a;
  };
  const carte = ecarts => window.open(`${ATLAS}/#carte?${new URLSearchParams(ecarts)}`, "_blank", "noopener");
  // Le passage est sous les yeux, entouré : la fiche ne le recopie pas, elle y ramène, et garde la citation dans un repli. Elle reste écrite quand
  // la page ne la montre pas en entier, ou quand la fiche cite un autre passage que celui de la page (4 % des cas) : elle dit alors pourquoi.
  const extraitCarte = extraitDetail, serre = t => foldText(t || "").replace(/[^\p{L}\p{N}]+/gu, "");
  // En comparaison, le résumé et les notes sont utiles ; une citation identique au passage
  // effectivement entouré et son lien source ne le sont pas. À défaut de contour exact, montrer la preuve.
  function apercuMiroir(box, q, p, x, rel) {
    resumeDetail(box, q);
    const places = x && p.V?.places[x.id] || [], visible = p.V?.contours !== false && places.length > 0 && places.every(r => r === null);
    const meme = q.quote && x && serre(x.f.map(f => f.q).join(" ")).includes(serre(q.quote));
    if (!visible || !meme) extraitDetail(box, q, false, p);
    lectureDetail(box, q);
    // Sans comparaison classée, conserver les positions individuelles, sans simuler un accord.
    if (!rel) {
      const l = tousLesAxes([]).map(k => [k, AXES[k].get(q)]).filter(([, v]) => v != null);
      if (l.length) {
        const d = creer("div", "px-positions"); d.append(creer("h5", "fiche-voix", "Positions de la proposition"));
        for (const [k,v] of l) d.append(creer("span", "px-position", `${uiOf(k).title} : ${motAxe(k,v)}${k.startsWith("revenu_") ? " (expérimental)" : ""}`));
        box.append(d);
      }
    }
    caracteristiquesDetail(box, q);
  }
  // Une source qui porte réellement la citation peut remplacer le document du même candidat,
  // mais uniquement si ce document et cette mesure sont présents dans le lot autorisé.
  function sourceDansCadre(box, p, q) {
    if (!enMiroir() || !p?.page || p.page.candidat.id !== q.c || !q.url) return;
    const cle = NavigationPDF.cle(q.url), cles = INDEX.propositions[q.id] || [];
    if (!cle) return;
    const matches = TOUTES.filter(d => d.c === q.c && cles.includes(d.cle) && Coffre.connue(d) && NavigationPDF.cle(d.url) === cle);
    if (matches.length !== 1) return; // source absente ou ambiguë : garder le vrai lien externe
    const d = matches[0];
    if (p.page.cle === d.cle) return; // le document source est déjà ouvert dans ce côté
    const a = box.querySelector(".fiche-source a[href]"); if (!a) return;
    const miroir = MIROIR, tab = p.tab, avant = p.page.cle, cote = p.cote;
    const adresse = d.pdf ? NavigationPDF.lecteur(d, q.url, q.page, COFFRE.version) : q.url;
    const valide = () => enMiroir() && MIROIR === miroir && p.tab === tab && p.page?.cle === avant;
    a.href = adresse; a.dataset.cadre = cote; a.title = `Ouvrir la citation d’origine dans ${cote} (Ctrl+clic : autre onglet)`;
    a.append(creer("span", "px-source-cadre", `en ${cote}`));
    a.addEventListener("click", async e => {
      if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || !valide()) return;
      e.preventDefault();
      const page = await lirePage(d.cle), x = page?.propositions.find(x => x.id === q.id);
      if (!valide() || !x) return; // ne pas piloter un autre contexte après un chargement asynchrone
      // Même onglet, même miroir. Garde explicite dans le document source, pas de rapprochement deviné.
      quitter(p); p.attendu = x.id; p.saut = x.id; p.fait = ""; dessiner();
      await chrome.tabs.update(tab, { url: adresse }).catch(console.warn);
    });
  }
  extraitDetail = (box, q, replier = false, cadre = null) => {
    const p = cadre || (ici().page?.candidat.id === q.c ? ici() : (enMiroir() ? [A, B] : [SEUL]).find(p => p.page?.candidat.id === q.c)), x = de(p, q.id), tout = creer("div");
    extraitCarte(tout, q);
    if (!p?.V || !x || !q.quote) return void extraitCarte(box, q, replier);
    const raisons = p.V.places[x.id] || [], manque = raisons.find(Boolean), entier = raisons.length > 0 && raisons.every(r => r === null);
    const meme = serre(x.f.map(f => f.q).join(" ")).includes(serre(q.quote)), lieu = enMiroir() ? `dans ${p.cote}` : "dans la page";
    if (!entier || !meme) {
      sourceDansCadre(tout, p, q);
      box.append(...tout.childNodes);
      if (entier) box.append(creer("p", "pg-avis", `Cette citation n’est pas le passage entouré ${lieu} : la proposition s’appuie sur plusieurs passages.`));
      else if (manque && enMiroir() && !LU) box.append(creer("p", "pg-avis", `${trouvee(p, x) ? "Contour partiel" : "Sans contour"} ${lieu} : ${RAISONS[manque] || RAISONS.absent}.`));
      return;
    }
    const source = tout.lastChild, ligne = creer("div", "px-passage"), corps = creer("div"); source.remove(); corps.append(...tout.childNodes);
    const y = bouton(`Passage ${p.V.contours === false ? "repéré" : "entouré"} ${lieu}`, () => dire(p, "choisir", { id: x.id }), "linkbtn"); y.title = "Y revenir";
    ligne.append(y, replie(`citation|${p.cote || ""}`, "Voir la citation", corps)); box.append(ligne, source);
  };
  render = renderDetail = dessiner;
  planUrl = revealDetail = ecrireUrl = () => {};
  fermerFiche = () => { if (enMiroir()) for (const p of [A, B]) dire(p, "choisir", { id: null }); else { VUE = "liste"; dessiner(); } };
  selectCand = c => carte({ fiche: c });
  allerTheme = t => carte({ themeOuvert: t });
  ouvrirSujet = id => carte({ sujet: id, affichage: "sujet" });
  // Le formulaire écrit au serveur de l'Atlas ; d'ici, rien ne part : le signalement se fait sur la carte, à la même proposition.
  signalerDetail = (box, p) => { const a = creer("a", "", "Signaler une erreur, sur l’Atlas"), l = creer("p", "px-signaler"); a.href = `/#carte?${new URLSearchParams({ proposition: p.id })}`; l.append(a); box.append(l); };
  allerAffichage = () => { const r = ficheDe(vu(ici())); carte(r ? { proposition: r.id } : {}); };
  // Une autre proposition : dans une page à l'écran, sinon en miroir sur le site de son candidat, sinon sur la carte.
  goToProp = (_, r) => {
    const memes = [r, ...(RATTACHEES.get(r.id) || [])];
    for (const p of enMiroir() ? [A, B] : [SEUL]) { const x = memes.map(m => de(p, m.id)).find(x => x && trouvee(p, x)); if (x) return dire(p, "choisir", { id: x.id }); }
    const m = memes.find(m => INDEX.propositions[m.id]), d = m && PAGES.find(d => d.cle === INDEX.propositions[m.id][0]), p = enMiroir() ? A : SEUL;
    if (d && p.page && d.c !== p.page.candidat.id) ouvrirMiroir(d, m.id); else carte({ proposition: r.id });
  };

  await suivreActif();
  try {
    poserDonnees(await COFFRE.part("atlas")); DEPART = copieVue(state); state.affichage = "sujet"; initSurvol(); PRET = true;
  } catch (e) { console.error(e); ECHEC = true; }
  if (MIROIR) { colorer(); aligner(); }
  $("detailCorps").dataset.cle = ""; dessiner();
})();
