"use strict";
// ---------- Un programme en PDF, lu à son adresse d'origine ----------
// Le navigateur du visiteur demande le fichier à celui qui le publie ; l'Atlas n'en a pas de copie et n'en sert aucune. La page est dessinée par
// PDF.js (pdf.js), les citations y sont cherchées mot pour mot (ancrage.js), et les contours sont ceux des sites (programme_formes.js,
// contours.js). La porte (porte.js) est la même que sur un site : le panneau et le miroir ne font pas de différence. `agent` tient ici le
// rôle de programme_direct/agent.js, pour des pages dessinées au lieu d'une page web.
const PARAMETRES = new URLSearchParams(location.search), CLE = PARAMETRES.get("cle") || "", VOULUE = PARAMETRES.get("v") || undefined, PAGE_LUE = Math.max(1, Number(PARAMETRES.get("page")) || 1), PDFJS = chrome.runtime.getURL("pdfjs/");
const SOURCES_PDF = { lieu: PDFJS, source: () => ({ url: DOC.page.url }) };
const DOC = { page: null, blocs: [], n: 0 };
const NOMS_ERREUR = { InvalidPDFException: "Le fichier reçu n’est pas un PDF lisible.", PasswordException: "Ce PDF demande un mot de passe." };
const creer = (nom, cls, texte) => { const e = document.createElement(nom); if (cls) e.className = cls; if (texte) e.textContent = texte; return e; };
const vers = (texte, url) => { const a = creer("a", "", texte); a.href = url; a.target = "_blank"; a.rel = "noopener"; return a; };
const bouton = (texte, action, titre) => { const b = creer("button", "lc-btn", texte); b.type = "button"; b.onclick = action; if (titre) { b.title = titre; b.setAttribute("aria-label", titre); } return b; };
const TETE = creer("header", "lc-tete"), CORPS = creer("main", "lc-pages"), PAGES_N = creer("span", "lc-n");
let ZOOM = 1, PLACE = null;   // PLACE : la ligne qu'on lit, avec la largeur où elle a été relevée
// Le zoom : la taille de départ montre la page entière en largeur, 960 pixels au plus. « Largeur » prend toute la fenêtre.
const LOUPE = creer("div", "lc-loupe"), POUR_CENT = bouton("100 %", () => zoomer(1), "Revenir à 100 %"), LARGEUR = bouton("Largeur", () => zoomer(enLargeur()), "Ajuster à la largeur de la fenêtre");
// La barre prend la fenêtre, pas la page agrandie : elle reste sous les yeux quand on se déplace sur le côté.
new ResizeObserver(() => { document.documentElement.style.setProperty("--vue", document.documentElement.clientWidth + "px"); replacer(); }).observe(document.documentElement);
LOUPE.setAttribute("role", "group"); LOUPE.setAttribute("aria-label", "Taille du document"); LOUPE.title = "Ctrl + molette, ou Ctrl et + ou −";
LOUPE.append(bouton("−", () => zoomer(ZOOM / 1.25), "Réduire"), POUR_CENT, bouton("+", () => zoomer(ZOOM * 1.25), "Agrandir"), LARGEUR);

function message(titre, textes, ...actions) {
  const m = creer("section", "lc-message"), l = creer("p", "lc-actions");
  l.append(...actions); m.append(creer("h1", "", titre), ...textes.map(t => creer("p", "", t)), l); CORPS.replaceChildren(m);
}
const original = () => vers("Ouvrir le PDF sans contours", DOC.page.url);

(async () => {
  if (!(await Activation.verifier())) return;
  document.body.append(TETE, CORPS);
  try { if (!/^[a-z0-9-]{3,60}$/.test(CLE)) throw 0; const a = await Coffre.pret(VOULUE); DOC.page = { ...(await a.part(`page:${CLE}`)), version: a.version }; DOC.origines = Coffre.origines(DOC.page.url); if (!DOC.origines.length) throw 0; }
  catch { return message("Document inconnu", ["L’Atlas n’a pas de PDF à cette adresse."]); }
  const { page } = DOC, hote = new URL(page.url).hostname, titres = creer("div", "lc-titre"), d = creer("span", "", `PDF d’origine, chez ${hote}`);
  document.title = `${page.titre} | ${page.candidat.name}`;
  titres.append(creer("b", "", `${page.candidat.name} · ${page.titre}`), d);
  TETE.append(titres, PAGES_N, LOUPE, vers("Original", page.url));
  const permis = { origins: DOC.origines };
  if (await chrome.permissions.contains(permis)) return lire();
  message("Lire ce programme avec les contours", [`Ce PDF est publié sur ${hote}. Pour l’afficher ici, l’extension doit pouvoir le lire à cette adresse ; votre navigateur va vous demander si vous êtes d’accord.`,
    "Il est demandé directement à ce site, sans passer par l’Atlas, comme si vous l’ouvriez vous-même. Rien d’autre n’est envoyé."],
    bouton("Autoriser et lire", async () => { if (await chrome.permissions.request(permis).catch(() => false)) lire(); }), original());
  CORPS.querySelector("button").focus();
})();

async function lire() {
  CORPS.replaceChildren(creer("p", "lc-attente", "Chargement du PDF…"));
  try {
    const { pdf } = await LecteurPDF.ouvrir(CLE), premiere = await LecteurPDF.page(CLE, 1);
    DOC.n = pdf.numPages;
    DOC.blocs = Array.from({ length: DOC.n }, (_, i) => {
      const b = creer("div", "pg-page"), svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      b.dataset.n = i + 1; b.dataset.vue = "original"; b.style.aspectRatio = `${premiere.vue.width} / ${premiere.vue.height}`;
      svg.setAttribute("class", "pg-calque"); svg.setAttribute("role", "group"); svg.setAttribute("aria-label", `Propositions relevées par l’Atlas, page ${i + 1}. Flèches pour passer de l’une à l’autre, Entrée pour garder.`);
      b.append(svg); return b;
    });
    CORPS.style.setProperty("--cc", page().candidat.color); CORPS.style.setProperty("--cc-clair", page().candidat.color);
    CORPS.replaceChildren(...DOC.blocs); if (Number.isSafeInteger(PAGE_LUE) && PAGE_LUE > 1 && PAGE_LUE <= DOC.n) DOC.blocs[PAGE_LUE - 1].scrollIntoView(); numero(); retenir(); addEventListener("scroll", () => { numero(); retenir(); }, { passive: true });
  } catch (e) {
    console.warn(e);
    return message("Ce PDF n’a pas pu être lu", [e?.status ? `Le site qui le publie a répondu « ${e.status} » : le document a pu être déplacé ou retiré.` : NOMS_ERREUR[e?.name] || "Le site qui le publie n’a pas répondu.",
      "Les propositions relevées par l’Atlas restent lisibles sur sa page."], original(), vers("Ses propositions, dans l’Atlas", `${ATLAS}/candidats/${page().candidat.id}`));
  }
  chrome.runtime.onConnect.addListener(c => { if (c.name === "panneau" && c.sender?.id === chrome.runtime.id && PAGE) PAGE.brancher(c); else c.disconnect(); });
  ouvrir(DOC.page); chrome.runtime.sendMessage({ quoi: "prete" }).catch(() => {});
}
const page = () => DOC.page;
// Le panneau lit un autre lot de données (porte.js) : relire le document avec celui-là.
async function renouveler(version) {
  if ((await Coffre.acces(version)).version !== version) return false;
  location.replace("lecteur.html?" + new URLSearchParams({ cle: CLE, v: version, page: String(courante() + 1) })); return true;
}
const courante = () => { const m = innerHeight * .4; let i = DOC.blocs.findIndex(b => b.getBoundingClientRect().bottom > m); return i < 0 ? DOC.n - 1 : i; };
function numero() { PAGES_N.textContent = `${courante() + 1} / ${DOC.n}`; }
// Ce qui est sous le pointeur, ou au milieu de l'écran, y reste.
const depart = () => Math.min(960, document.documentElement.clientWidth - 48), enLargeur = () => (document.documentElement.clientWidth - 12) / depart();
function zoomer(z, x = innerWidth / 2, y = innerHeight / 2) {
  z = Math.min(5, Math.max(.5, z)); if (!DOC.n || Math.abs(z - ZOOM) < .005) return;
  let b = DOC.blocs.find(b => b.getBoundingClientRect().bottom > y) || DOC.blocs.at(-1);
  const r = b.getBoundingClientRect(), px = (x - r.left) / r.width, py = (y - r.top) / r.height;
  ZOOM = z; CORPS.style.setProperty("--z", z); POUR_CENT.textContent = `${Math.round(z * 100)} %`;
  const q = b.getBoundingClientRect(); scrollBy({ left: q.left + px * q.width - x, top: q.top + py * q.height - y, behavior: "instant" }); numero();
}
// Le panneau ou le miroir change la largeur, donc la taille des pages : la ligne qu'on lisait reste à sa hauteur.
function retenir() {
  if (PLACE && PLACE.l !== document.documentElement.clientWidth) return;   // le navigateur a défilé de lui-même : `replacer` n'est pas encore passé
  const y = innerHeight * .28, b = DOC.blocs.find(b => b.getBoundingClientRect().bottom > y) || DOC.blocs.at(-1), r = b.getBoundingClientRect();
  PLACE = { b, l: document.documentElement.clientWidth, part: (y - r.top) / r.height };
}
function replacer() {
  if (!PLACE || PLACE.l === document.documentElement.clientWidth) return;
  const r = PLACE.b.getBoundingClientRect(); PLACE.l = document.documentElement.clientWidth;
  scrollBy({ top: r.top + PLACE.part * r.height - innerHeight * .28, behavior: "instant" }); numero();
}
addEventListener("wheel", e => { if (!e.ctrlKey || !DOC.n) return; e.preventDefault(); zoomer(ZOOM * Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) / 300), e.clientX, e.clientY); }, { passive: false });
addEventListener("keydown", e => {
  if (!(e.ctrlKey || e.metaKey) || e.altKey || !DOC.n) return;
  const z = { "+": ZOOM * 1.25, "=": ZOOM * 1.25, "-": ZOOM / 1.25, "0": 1 }[e.key]; if (z) { e.preventDefault(); zoomer(z); }
});

function agent(PORTE, { ecouter, plusTard, souvent }) {
  const dire = (quoi, plus) => PORTE.postMessage({ quoi, ...plus }), CITATIONS = [], ALLUMEES = [], PRES = 900, GARDEES = 8;
  let regle = null, etats = {}, voulue = null, geste = 0, visee = 0, dits = "", finie = false, survole = null;
  PORTE.onmessage = ({ data: m }) => {
    if (m.quoi === "fin") finie = true;
    else if (m.quoi === "regle") {
      regle = m; etats = m.etats;
      for (const { id, f } of m.citations) f.forEach((c, k) => CITATIONS.push({ id, k, f: c, p: c.p, raison: "attente", r: null }));
      situer().catch(console.error);
    } else if (m.quoi === "etats") { etats = m.etats; CORPS.classList.toggle("sans-contours", !m.contours); peindre(); }
    else if (m.quoi === "montrer") montrer(m);
    else if (m.quoi === "signer" && regle.doux) Formes.signer(traces(m.id));
  };
  const traces = id => CORPS.querySelectorAll(`.pg-trace[data-id="${CSS.escape(id)}"]`);
  const peindre = () => Formes.peindre(CORPS.querySelectorAll(".pg-trace"), id => etats[id], g => g.closest(".pg-page").dataset.n);

  // ---------- situer : page par page, puis ailleurs ce qui manque à sa page ----------
  function raconter() {
    const l = CITATIONS.map(c => [c.id, c.k, c.raison, c.r && [c.p, c.p * 1e7 + c.r.de]]), t = JSON.stringify(l);
    if (t !== dits) { dits = t; dire("places", { l }); }
    if (voulue && voulue.geste !== geste) voulue = null;
    if (voulue && CITATIONS.some(c => c.id === voulue.m.id && c.r)) montrer(voulue.m);
  }
  const trouver = (c, n, r) => { c.p = n; c.r = r; c.raison = null; };
  async function situer() {
    const vides = new Set(); let dernier = performance.now();
    for (const b of DOC.blocs) {
      const n = +b.dataset.n;
      try {
        b.pg = await LecteurPDF.page(CLE, n); if (finie) return;
        b.style.aspectRatio = `${b.pg.vue.width} / ${b.pg.vue.height}`;
        if (!b.pg.lignes.some(l => l.str.trim())) vides.add(n);
        for (const c of CITATIONS) if (c.f.p === n) { const r = Ancrage.chercher(b.pg.index, c.f); if (r.de === undefined) c.raison = vides.has(n) ? "sans_texte" : r.etat; else trouver(c, n, r); }
        PROCHES.observe(b); TAILLES.observe(b);
      } catch (e) { console.warn(e); b.classList.add("lc-ratee"); for (const c of CITATIONS) if (c.f.p === n) c.raison = "sans_texte"; }
      if (performance.now() - dernier > 250) { raconter(); await new Promise(f => setTimeout(f)); dernier = performance.now(); }
    }
    for (const c of CITATIONS) if (!c.r && c.raison !== "ambigu") {   // le document a pu être remis en page depuis la lecture
      const la = [];
      for (const b of DOC.blocs) if (b.pg && +b.dataset.n !== c.f.p) { const r = Ancrage.chercher(b.pg.index, c.f); if (r.de !== undefined || r.etat === "ambigu") la.push([+b.dataset.n, r]); }
      if (la.length === 1 && la[0][1].de !== undefined) trouver(c, ...la[0]); else if (la.length) c.raison = "ambigu"; else if (c.raison === "attente") c.raison = "absent";
    }
    for (const b of ALLUMEES) if (LecteurPDF.dessinee(b)) placer(b);
    raconter();
  }

  // ---------- dessiner ce qui approche de l'écran, éteindre ce qui s'en éloigne ----------
  const PROCHES = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) allumer(e.target); }, { rootMargin: `${PRES}px 0px` });
  const TAILLES = new ResizeObserver(es => { for (const { target: b } of es) if (b.prete) {
    calquer(b); if (LecteurPDF.floue(b)) { clearTimeout(b.tard); b.tard = plusTard(() => LecteurPDF.dessinee(b) && LecteurPDF.peindre(b, b.pg).catch(annule), 160); } } });
  const annule = e => { if (e?.name !== "RenderingCancelledException") console.warn(e); };
  async function allumer(b) {
    if (b.occupee || LecteurPDF.dessinee(b)) return;
    b.occupee = true;
    try {
      await LecteurPDF.peindre(b, b.pg);
      if (!b.querySelector(".pg-mots")) b.append(await LecteurPDF.mots(b, b.pg));
      b.prete = true; placer(b); raconter();
    } catch (e) { annule(e); } finally { b.occupee = false; }
    ALLUMEES.push(b);
    const loin = x => { const r = x.getBoundingClientRect(); return r.bottom < -PRES - 200 || r.top > innerHeight + PRES + 200; };
    for (const x of ALLUMEES.filter(loin).slice(0, Math.max(0, ALLUMEES.length - GARDEES))) { LecteurPDF.eteindre(x); ALLUMEES.splice(ALLUMEES.indexOf(x), 1); PROCHES.unobserve(x); PROCHES.observe(x); }
  }
  // Des mots du fichier que la page ne montre pas n'ont pas de contour, et le panneau le dit.
  function placer(b) {
    const voit = LecteurPDF.visibles(b);
    for (const c of CITATIONS) if (c.r && c.p === +b.dataset.n) { const l = LecteurPDF.boites(b.pg, c.r), vus = l?.filter(voit); c.dessin = vus?.length ? vus : null; c.raison = !l ? "incline" : vus.length ? null : "sans_trace"; }
    calquer(b);
  }
  function calquer(b) {
    const L = b.clientWidth, H = b.clientHeight, svg = b.querySelector(".pg-calque"), actif = document.activeElement?.closest?.(".pg-forme"), id = b.contains(actif) && actif.dataset.id, par = new Map();
    if (!L) return;
    LecteurPDF.ajuster(b); svg.setAttribute("viewBox", `0 0 ${L} ${H}`);
    for (const c of CITATIONS) if (c.dessin && c.p === +b.dataset.n) (par.get(c.id) || par.set(c.id, []).get(c.id)).push(c.dessin.map(([x, y, u, v]) => [x * L / 100, y * H / 100, u * L / 100, v * H / 100]));
    Formes.calque(svg, [...par].map(([id, boites]) => ({ id, boites })), { marge: Math.max(1.5, L / 330), coule: false, lisere: true, etoile: regle.etoile });
    peindre();
    if (id) svg.querySelector(`.pg-forme[data-id="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
  }

  // ---------- aller à une proposition ----------
  async function montrer(m) {
    const moi = ++visee, c = CITATIONS.find(c => c.id === m.id && c.r);
    voulue = c ? null : { m, geste };
    if (!c) return;
    const b = DOC.blocs[c.p - 1], avant = geste, haut = (LecteurPDF.boites(b.pg, c.r)?.[0]?.[1] || 0) / 100;
    const ecart = () => { const r = b.getBoundingClientRect(); return r.top + haut * r.height - Math.max(110, innerHeight * .28); };
    const doux = m.doux && Math.abs(ecart()) < 4 * innerHeight;
    scrollBy({ top: ecart(), behavior: doux ? "smooth" : "instant" });
    for (let i = 0; i < 40 && !traces(m.id).length; i++) await new Promise(f => setTimeout(f, 100));   // le temps que la page se dessine
    if (doux) await new Promise(f => setTimeout(f, 500));
    if (moi !== visee || finie) return;
    if (avant === geste && Math.abs(ecart()) > 40 && !(ecart() > 0 && scrollY + innerHeight >= document.documentElement.scrollHeight - 2)) scrollBy({ top: ecart(), behavior: "instant" });
    const g = traces(m.id), f = g[0]?.querySelector(".pg-forme").getBoundingClientRect();
    if (f && (f.left < 0 || f.right > innerWidth)) scrollBy({ left: f.width > innerWidth - 40 ? f.left - 20 : f.left + f.width / 2 - innerWidth / 2, behavior: "instant" });   // page agrandie : le passage peut être sur le côté
    if (m.focus) g[0]?.querySelector(".pg-forme").focus({ preventScroll: true }); else if (regle.doux) Formes.signer(g);
  }

  // ---------- souris et clavier : les mots, au-dessus des contours, restent à sélectionner ----------
  const sous = e => [...new Set(document.elementsFromPoint(e.clientX, e.clientY).filter(x => x.matches(".pg-forme")).map(x => x.dataset.id))];
  const survoler = id => { if (id !== survole) { survole = id; CORPS.classList.toggle("sur-contour", !!id); dire("survol", { id }); } };
  ecouter("pointermove", e => { if (e.pointerType !== "touch" && !e.buttons) survoler(sous(e)[0] || null); }, { passive: true });
  ecouter("click", e => { if (!CORPS.contains(e.target) || String(getSelection())) return; const ids = sous(e); if (ids.length) dire("clic", { ids }); });
  ecouter("keydown", e => {
    geste++;
    if (e.key === "Escape") return dire("echap");
    const f = e.target.closest?.(".pg-forme"), pas = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!f || !(pas || e.key === "Enter" || e.key === " ")) return;
    e.preventDefault(); dire(pas ? "pas" : "clic", pas ? { id: f.dataset.id, pas } : { ids: [f.dataset.id] });
  });
  for (const t of ["wheel", "touchmove"]) ecouter(t, () => { geste++; }, { passive: true });
}
