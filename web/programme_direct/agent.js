"use strict";
// ---------- L'agent : les contours de l'Atlas dans la page réelle d'un candidat ----------
// Ajouté en tête de la page par relais_site_2027.py, dans une fonction à part, avec ancrage.js, programme_formes.js et contours.js : la page
// n'y gagne aucun nom. Il cherche les citations dans ce qu'elle affiche, dessine les contours par-dessus sans toucher à son texte, et suit
// ce qui bouge. Il ne parle qu'à la page de lecture, par un canal que les scripts du site ne voient pas passer.
//
// Le même code sert à l'extension de navigateur (web/extension/, extension_2027.py) : là, `CHEZ_LUI` et `PORTE` existent, et la page est la
// vraie, sur le site du candidat, dans le navigateur du visiteur. Rien n'y est coupé ni détourné : liens, formulaires, sélection du texte et
// demandes de cookies restent au site et au visiteur.
const LUI = typeof CHEZ_LUI !== "undefined";

// La page n'a pas d'origine (bac à sable) : ce que le navigateur lui refuse, elle le reçoit en mémoire, le temps de la visite. Beaucoup de
// scripts s'arrêteraient sinon au premier « localStorage ». Rien n'est gardé, rien n'est partagé avec l'Atlas.
if (!LUI) {
  const poser = (objet, nom, quoi) => { try { Object.defineProperty(objet, nom, { configurable: true, ...quoi }); } catch {} };
  const manque = lire => { try { lire(); return false; } catch { return true; } };
  const magasin = () => {
    const m = new Map(), api = { getItem: k => m.get(String(k)) ?? null, setItem: (k, v) => void m.set(String(k), String(v)), removeItem: k => void m.delete(String(k)), clear: () => m.clear(), key: i => [...m.keys()][i] ?? null };
    return new Proxy(api, { get: (o, k) => (k === "length" ? m.size : k in o ? o[k] : m.get(String(k))), set: (o, k, v) => (m.set(String(k), String(v)), true),
      has: (o, k) => k in o || m.has(String(k)), deleteProperty: (o, k) => (m.delete(String(k)), true) });
  };
  for (const nom of ["localStorage", "sessionStorage"]) if (manque(() => window[nom].length)) poser(window, nom, { value: magasin() });
  if (manque(() => document.cookie)) {
    const pot = new Map();
    poser(document, "cookie", { get: () => [...pot].map(x => x.join("=")).join("; "),
      set: t => { const [, k, v] = String(t).match(/^\s*([^=;]*)=?([^;]*)/); if (/max-age=(0|-)|expires=[^;]*19[67]\d/i.test(t)) pot.delete(k); else pot.set(k, v); } });
  }
  if (manque(() => navigator.serviceWorker?.controller)) poser(navigator, "serviceWorker", { value: { controller: null, ready: new Promise(() => {}), register: () => Promise.reject(new Error("indisponible")), getRegistration: async () => undefined, getRegistrations: async () => [], addEventListener() {}, removeEventListener() {} } });
  for (const nom of ["pushState", "replaceState"]) { const vraie = history[nom]; history[nom] = function (...a) { try { return vraie.apply(this, a); } catch {} }; }
}

const PARENT = window.parent;
if (!LUI) try { window.parent = window; } catch {}   // la page se croit seule, comme chez elle : ses scripts ne cherchent pas à lire celle qui la montre
const CITATIONS = [], coupants = new Map();
let port = null, fini = false, regle = null, etats = {}, derniere = null, hote, arbre, svg, cadre, touche = 0, dits = "", visibles = "";
const dire = (quoi, plus) => port?.postMessage({ quoi, ...plus });

// Le canal : la page de lecture répond au premier appel par un port, que cet écouteur, posé avant tout script du site, garde pour lui.
addEventListener("message", e => {
  if (e.source !== PARENT || e.data?.atlas !== 1 || !e.ports[0]) return;
  e.stopImmediatePropagation();
  if (port) return;
  port = e.ports[0]; port.onmessage = m => recevoir(m.data);
}, true);
if (LUI) { port = PORTE; port.onmessage = m => recevoir(m.data); } else if (PARENT !== window) PARENT.postMessage({ atlas: 1 }, "*");

function recevoir(m) {
  if (m.quoi === "fin") { fini = true; hote?.remove(); }   // l'extension s'en va, ou le site est passé à une autre page
  else if (m.quoi === "regle") {
    regle = m; etats = m.etats; if (m.voulue) voulue = { m: { id: m.voulue }, touche };
    for (const { id, f } of m.citations) f.forEach((c, k) => CITATIONS.push({ id, k, f: c, l: null, raison: "absent" }));
    if (document.readyState === "loading") addEventListener("DOMContentLoaded", commencer, { once: true }); else commencer();
  } else if (m.quoi === "montrer" && !hote?.isConnected) voulue = { m, touche };
  else if (!hote) { if (m.quoi === "etats") etats = m.etats; }   // choisie pendant que la page se charge : son contour naîtra gardé
  else if (m.quoi === "etats") { etats = m.etats; cadre.classList.toggle("sans-contours", !m.contours); peindre(); }
  else if (m.quoi === "montrer") montrer(m);
  else if (m.quoi === "signer" && regle.doux) Formes.signer(traces(m.id));
}

function commencer() {
  // hors de <body> : la page peut refaire le sien sans l'effacer, et ses styles n'entrent pas dans un arbre fermé
  hote = document.createElement("atlas-contours"); hote.setAttribute("style", "all:initial;position:absolute;top:0;left:0;width:0;height:0;z-index:0;pointer-events:none");
  arbre = hote.attachShadow({ mode: "closed" });
  const style = document.createElement("style"); cadre = document.createElement("div");
  // les fenêtres de consentement connues sont masquées, sans rien accepter (voir aussi `refuser`)
  const bandeaux = document.createElement("style"); bandeaux.textContent = "#cmplz-cookiebanner-container,#cmplz-manage-consent,.cmplz-cookiebanner,#tarteaucitronRoot,#didomi-host,#axeptio_overlay,#onetrust-consent-sdk,#CybotCookiebotDialog,.cky-consent-container,#cookie-law-info-bar,#iubenda-cs-banner,#sliding-popup.sliding-popup-bottom{display:none!important}";
  style.textContent = STYLES + ".pg-page{position:absolute;inset:0;width:auto;margin:0;background:none;box-shadow:none}.pg-calque{inset:0 auto auto 0}" + (LUI ? ".pg-forme{pointer-events:none}" : "");
  const page = document.createElement("div"); page.className = "pg-page"; page.dataset.vue = "original"; page.style.cssText = `--cc:${regle.teinte};--cc-clair:${regle.teinte};--cc-nuit:${regle.nuit || regle.teinte}`;
  svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.setAttribute("class", "pg-calque"); svg.setAttribute("role", "group"); svg.setAttribute("aria-label", "Propositions relevées par l’Atlas dans cette page. Flèches pour passer de l’une à l’autre, Entrée pour garder.");
  cadre.className = regle.contours ? "" : "sans-contours"; page.append(svg); cadre.append(page); arbre.append(style, cadre);
  brancher(); devancer();
  // Une page qui se construit elle-même (React) relit <html> en arrivant : ne rien y ajouter avant qu'elle ait fini.
  const placer = () => { if (fini) return; if (!LUI) document.head.append(bandeaux); document.documentElement.append(hote); situer(); setInterval(tour, 250); if (!LUI) refuser(); setTimeout(() => { muet = false; situer(false); }, 4000); };
  if (document.readyState === "complete") setTimeout(placer, 60);
  else { let fait = false; const une = () => { if (!fait) { fait = true; setTimeout(placer, 60); } }; addEventListener("load", une, { once: true }); setTimeout(une, 4000); }
}

// Images et polices peuvent tarder plusieurs secondes : le texte est là avant. Aller tout de suite au passage demandé, sans rien écrire dans la page.
function devancer() {
  if (fini || hote.isConnected) return;
  const lot = CITATIONS.filter(c => c.id === voulue?.m.id && voulue.touche === touche);
  if (lot.length && !lot.some(c => c.l && intacte(c))) { coupants.clear(); chercher(lot); }
  const c = lot.find(c => boites(c).length), de = c ? boites(c)[0][1] - but() : 0;
  if (Math.abs(de) > 60) aller(defileur(c.l[0].startContainer.parentElement), de);
  setTimeout(devancer, 300);
}

// Une demande de cookies ou de mesure d'audience : la réponse est non, par le bouton du site. Tout ce qu'elle ouvrirait est déjà coupé.
const NON = /^(tout refuser|refuser( tout)?|je refuse|continuer sans accepter|non merci|reject all|decline)$/i, DEMANDE = /cookie|traceur|mesure d.audience|consentement/i;
function flottante(e) { for (let a = e; a && a !== document.body; a = a.parentElement) if (getComputedStyle(a).position === "fixed") return a; return null; }
async function refuser() {
  for (const ms of [0, 700, 1500, 3000]) {
    await pause(ms);
    const b = [...document.querySelectorAll("button,[role=button]")].find(b => NON.test(b.textContent.trim()) && seVoit(b) && DEMANDE.test(flottante(b)?.textContent || ""));
    if (b) return b.click();
  }
}
// Une fenêtre qui couvre la proposition demandée se ferme par sa propre croix ; sans croix, elle reste.
function decouvrir(c) {
  const r = boites(c)[0], sur = r && document.elementFromPoint(Math.min(innerWidth - 1, (r[0] + r[2]) / 2), (r[1] + r[3]) / 2), f = sur && !sur.contains(c.l[0].startContainer) && flottante(sur);
  if (!f || f.contains(c.l[0].startContainer) || f.offsetHeight < innerHeight * .6) return;
  [...f.querySelectorAll("button,[role=button],a")].find(b => /ferm|close/i.test((b.getAttribute("aria-label") || "") + " " + b.className) && seVoit(b))?.click();
}

// ---------- situer ----------
const seVoit = (e, tout) => (e.checkVisibility ? e.checkVisibility({ visibilityProperty: true, ...(tout && { opacityProperty: true }) }) : !!e.getClientRects().length);
// D'abord ce qui se voit ; à défaut ce qu'un volet cache : la citation y est, elle aura son contour quand il s'ouvrira.
function chercher(lot) {
  for (const garder of [e => seVoit(e), null]) {
    if (!lot.length) break;
    const index = Ancrage.indexNoeuds(Ancrage.noeuds(document.body, garder)), reste = [];
    for (const c of lot) {
      const r = Ancrage.chercher(index, c.f);
      c.l = null; c.raison = r.etat;
      if (r.de === undefined) { if (r.etat !== "ambigu") reste.push(c); continue; }
      c.l = Ancrage.intervalles(index, r); c.mots = c.l.map(String); c.raison = null; c.lu = [r.egalite, r.entourage]; c.ou = [1, r.de, r.a, !garder];
    }
    lot = reste;
  }
}
const intacte = c => c.l.every((i, k) => i.startContainer.isConnected && String(i) === c.mots[k]);
let muet = true;   // une page qui n'a encore rien écrit n'est pas une page où rien ne se trouve : le dire seulement après quatre secondes
function situer(tout = true) {
  const lot = CITATIONS.filter(c => tout || !c.l || !intacte(c));
  if (lot.length) { coupants.clear(); chercher(lot); }
  const l = CITATIONS.map(c => [c.id, c.k, c.raison, c.ou, c.lu]), t = JSON.stringify(l);
  tour();
  if (muet && !CITATIONS.some(c => c.l)) return;
  if (t !== dits) { muet = false; dits = t; dire("places", { l }); }
  if (voulue && voulue.touche !== touche) voulue = null;
  if (voulue && CITATIONS.some(c => c.id === voulue.m.id && c.l)) montrer(voulue.m);
}
let essais = 0, attente = 0;
function changee(ms) {   // la page a changé : relire ce qui manque ou a bougé, sans courir après un compte à rebours
  if (attente) return;
  attente = setTimeout(() => {
    attente = 0; coupants.clear();
    if (CITATIONS.some(c => c.l && !intacte(c))) situer(false); else if (essais < 40 && CITATIONS.some(c => !c.l)) { essais++; situer(false); } else tour();
  }, ms);
}

// ---------- dessiner ----------
// Les ancêtres qui coupent ce qui dépasse : un texte replié à une hauteur nulle a une place, mais ne se voit pas.
function coupe(e) {
  if (!coupants.has(e)) {
    const l = [];
    for (let a = e; a && a !== document.body; a = a.parentElement) { const s = getComputedStyle(a); if (s.display !== "inline" && (s.overflowX !== "visible" || s.overflowY !== "visible")) l.push(a); }
    coupants.set(e, l);
  }
  return coupants.get(e);
}
// `opaque` faux : la place d'un texte encore transparent, que le site fera paraître quand on y sera.
function boites(c, o = { left: 0, top: 0 }, opaque = true) {
  return (c.l || []).flatMap(i => {
    const e = i.startContainer.parentElement;
    if (!e?.isConnected || !seVoit(e, opaque)) return [];
    const bords = coupe(e).map(a => a.getBoundingClientRect());
    return [...i.getClientRects()].filter(q => { const x = (q.left + q.right) / 2, y = (q.top + q.bottom) / 2; return q.width && bords.every(r => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom); })
      .map(q => [q.left - o.left, q.top - o.top, q.right - o.left, q.bottom - o.top]);
  });
}
// Au-dessus du texte cité, sous ce que la page pose encore par-dessus (menu collé en haut) : le rang du texte dans la pile.
function niveau() {
  let z = 0;
  for (const c of CITATIONS) if (c.l) {
    let ici = 0;
    for (let a = c.l[0].startContainer.parentElement; a && a !== document.documentElement; a = a.parentElement) {
      const s = getComputedStyle(a), pile = s.zIndex !== "auto" && (s.position !== "static" || /flex|grid/.test(getComputedStyle(a.parentElement).display));
      if (pile) ici = +s.zIndex; else if (s.transform !== "none" || +s.opacity < 1 || /fixed|sticky/.test(s.position) || s.isolation === "isolate" || s.filter !== "none") ici = 0;
    }
    z = Math.max(z, ici);
  }
  hote.style.zIndex = z;
}
// Un texte clair est écrit sur un fond sombre : son contour prend les couleurs du thème sombre, sinon il ne se verrait pas.
const encres = new Map(); let goutte = null;
function clair(e) {
  const c = getComputedStyle(e).color;
  if (!encres.has(c)) {   // une couleur s'écrit de bien des façons (rgb, oklch…) : la peindre dit laquelle c'est
    goutte ||= Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true });
    goutte.clearRect(0, 0, 1, 1); goutte.fillStyle = c; goutte.fillRect(0, 0, 1, 1);
    const [r, v, b] = goutte.getImageData(0, 0, 1, 1).data; encres.set(c, .299 * r + .587 * v + .114 * b > 150);
  }
  return encres.get(c);
}
function tour() {
  if (fini) return;
  if (document.hidden || !hote.isConnected) return void (hote.isConnected || document.documentElement.append(hote));
  tenir();
  const o = hote.getBoundingClientRect(), par = new Map();
  for (const c of CITATIONS) { const b = boites(c, o); if (b.length) (par.get(c.id) || par.set(c.id, []).get(c.id)).push(b); }
  const cle = JSON.stringify([...par].map(([id, l]) => [id, l.map(b => b.map(r => r.map(Math.round)))]));
  if (cle === derniere) return;
  const premiere = derniere === null; derniere = cle; places = [...par].map(([id, l]) => [id, l.flat()]);
  const l = [...par.values()].flat(2), actif = arbre.activeElement?.dataset.id;
  svg.style.cssText = `width:${Math.max(0, ...l.map(r => r[2])) + 4}px;height:${Math.max(0, ...l.map(r => r[3])) + 4}px`;
  Formes.calque(svg, [...par].map(([id, boites]) => ({ id, boites })), { marge: 2, coule: true, lisere: true, etoile: regle.etoile });
  for (const g of svg.children) { const c = CITATIONS.find(c => c.id === g.dataset.id && par.get(c.id) && c.l?.[0]?.startContainer.parentElement); if (c) g.classList.toggle("fonce", clair(c.l[0].startContainer.parentElement)); }
  niveau(); peindre();
  if (actif) svg.querySelector(`.pg-forme[data-id="${CSS.escape(actif)}"]`)?.focus({ preventScroll: true });
  const vus = JSON.stringify([...par.keys()]); if (vus !== visibles) { visibles = vus; dire("vus", { ids: [...par.keys()] }); }
  if (premiere && l.length && regle.doux && regle.ouverture) Formes.ecrire([...svg.querySelectorAll(".pg-trace:not(.sans-mesure)>.pg-forme")].filter(f => { const r = f.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; }));
}
const traces = id => svg.querySelectorAll(`.pg-trace[data-id="${CSS.escape(id)}"]`);
const peindre = () => Formes.peindre(svg.querySelectorAll(".pg-trace"), id => etats[id], () => "");

// ---------- aller à une proposition ----------
const pause = ms => new Promise(f => setTimeout(f, ms));
// Un volet fermé s'ouvre comme le ferait le visiteur, par la commande du site, jamais par un lien ni un formulaire : celle qui se déclare
// (aria-controls), le titre cliquable juste au-dessus, ou un bouton voisin qui dit ce qu'il fait (« Charger plus », « Liste »).
const PLUS = /^(charger|voir|afficher|montrer|lire|déplier|tout)\b.{0,30}(plus|suite|tou(t|te|s|tes)|autres|liste|déplier|afficher|mesures|propositions)\b|^(liste|vue liste|en liste|texte intégral|tout déplier)$/i;
const sain = b => b && !b.form && seVoit(b) && (b.localName !== "a" || /^(#|$)/.test(b.getAttribute("href") || ""));
function ouvreur(e) {
  const dit = e.id && document.querySelector(`[aria-controls~="${CSS.escape(e.id)}"]:not([aria-expanded=true],[aria-selected=true])`), titre = e.previousElementSibling;
  if (sain(dit)) return dit;
  if (sain(titre) && titre.getAttribute("aria-expanded") !== "true" && getComputedStyle(titre).cursor === "pointer") return titre;
  for (let a = e.parentElement, n = 0; a && a !== document.body && n < 5; a = a.parentElement, n++) {
    const b = [...a.querySelectorAll("button,[role=button]")].find(b => sain(b) && b.getAttribute("aria-pressed") !== "true" && PLUS.test(b.textContent.trim().replace(/\s+/g, " ")));
    if (b) return b;
  }
  return null;
}
async function ouvrirVolets(c) {
  const hauts = [], fermee = () => !boites(c, undefined, false).length, close = e => { const s = getComputedStyle(e); return s.display === "none" || s.visibility === "hidden" || (s.overflowY !== "visible" && e.clientHeight < 4); };
  for (let e = c.l[0].startContainer.parentElement; e && e !== document.body; e = e.parentElement) hauts.unshift(e);
  for (let essai = 0, vides = 0; essai < 14 && vides < 4 && fermee(); essai++) {   // « Charger plus » se répète ; un site branche parfois ses volets une seconde après s'être affiché
    const e = hauts.find(e => (e.localName === "details" && !e.open) || close(e));
    if (!e) return;
    if (e.localName === "details") e.open = true; else { const b = ouvreur(e); if (b) b.click(); else vides++; }
    for (let i = 0; i < 10 && close(e); i++) await pause(50);
  }
  for (let i = 0; i < 10 && fermee(); i++) await pause(50);   // le temps qu'il se déplie
}
function defileur(e) {
  for (let a = e; a && a !== document.body; a = a.parentElement) if (a.scrollHeight > a.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(a).overflowY)) return a;
  const s = document.scrollingElement; return s.scrollHeight <= innerHeight + 4 && document.body.scrollHeight > document.body.clientHeight + 4 ? document.body : s;
}
// Un lien transparent posé sur toute une carte cache les contours au pointeur : ce qu'il y a dessous se retrouve par sa place. Un menu ou une
// image, eux, se voient : ce qu'ils couvrent reste couvert.
let places = [];
function dessous(e) {
  if (e.target === hote || !(e.target instanceof Element)) return [];
  const o = hote.getBoundingClientRect(), x = e.clientX - o.left, y = e.clientY - o.top, ids = places.filter(([, l]) => l.some(r => x >= r[0] - 2 && x <= r[2] + 2 && y >= r[1] - 2 && y <= r[3] + 2)).map(([id]) => id);
  if (!ids.length) return [];
  const pile = document.elementsFromPoint(e.clientX, e.clientY), rang = pile.indexOf(hote);
  const opaque = a => { const s = getComputedStyle(a); return s.backgroundImage !== "none" || !/^(rgba\(.*, 0\)|transparent)$/.test(s.backgroundColor) || /^(img|svg|video|canvas|iframe)$/i.test(a.localName) || [...a.childNodes].some(n => n.nodeType === 3 && n.data.trim()); };
  return rang > 0 && !pile.slice(0, rang).some(opaque) ? ids : [];
}
// Chez le visiteur, les contours laissent passer la souris : le texte se sélectionne et les liens s'ouvrent comme si l'Atlas n'était pas là. Ce
// qu'il y a sous le pointeur se retrouve par sa place, si le texte cité est bien ce qu'on voit là. L'étoile, au coin du contour, se clique toujours.
const PRISE = 13;
function sousLui(e) {
  const o = hote.getBoundingClientRect(), x = e.clientX - o.left, y = e.clientY - o.top, rien = { ids: [], etoile: false }, haut = e.target;
  if (!(haut instanceof Element) || !places.length) return rien;
  const pres = places.find(([id, l]) => (etats[id]?.vu || etats[id]?.garde) && !etats[id].rel && l[0] && Math.hypot(x - l[0][0] + 4, y - l[0][1]) <= PRISE);
  if (pres) return { ids: [pres[0]], etoile: true };
  const texte = id => CITATIONS.some(c => c.id === id && c.l?.some(i => { const p = i.startContainer.parentElement; return p && (haut.contains(p) || p.contains(haut)); }));
  const aire = l => l.reduce((s, r) => s + (r[2] - r[0]) * (r[3] - r[1]), 0);
  return { ids: places.filter(([id, l]) => l.some(r => x >= r[0] - 2 && x <= r[2] + 2 && y >= r[1] - 2 && y <= r[3] + 2) && texte(id)).sort((a, b) => aire(a[1]) - aire(b[1])).map(([id]) => id), etoile: false };
}
// Ce que le site rend cliquable lui revient : lien, bouton, champ, volet, ou tout élément sur lequel il montre une main.
const auSite = e => !!e.closest("a[href],button,input,select,textarea,label,summary,video,audio,[role=button],[role=tab],[contenteditable]") || getComputedStyle(e).cursor === "pointer";

let voulue = null;   // la proposition demandée avant que la page ait écrit son texte : on y va dès qu'elle paraît, sauf si le visiteur a pris la main
let visee = 0, geste = false, dite = 0;   // geste : le visiteur fait défiler lui-même
// Une place entière, pas un écart : c'est ce que Safari suit le mieux. « instant » passe outre le défilement animé que le site aurait choisi.
const but = () => Math.max(96, innerHeight * .28);
const aller = (d, de, doux) => d.scrollTo({ top: d.scrollTop + de, behavior: doux ? "smooth" : "instant" });
async function montrer(m) {
  const { id, k, doux, focus, reste } = m;
  geste = false; voulue = tenue = null;
  if (reste) {   // un tiroir va couvrir le bas de l'écran : remonter le passage touché, s'il est dessous
    const r = CITATIONS.filter(c => c.id === id && c.l).flatMap(c => boites(c)), trop = Math.min(Math.max(0, ...r.map(b => b[3])) - innerHeight + reste, Math.min(...r.map(b => b[1])) - 12);   // sans faire sortir le début par le haut
    if (r.length && trop > 0) aller(defileur(CITATIONS.find(c => c.id === id && c.l).l[0].startContainer.parentElement), trop, doux);
    return;
  }
  const moi = ++visee, ici = CITATIONS.filter(c => c.id === id && c.l), c = ici.find(c => c.k === k) || ici.find(c => boites(c).length) || ici[0];
  if (!c) return void (voulue = { m, touche });
  if (!boites(c).length) { await ouvrirVolets(c); if (moi !== visee) return; tour(); }
  const e = c.l[0].startContainer.parentElement, avant = touche;
  const ecart = () => { const b = boites(c)[0] || (r => [r.left, r.top])(e.getBoundingClientRect()); return b[1] - but(); };
  const d = defileur(e), loin = ecart(); route = performance.now() + 1600;
  if (doux && Math.abs(loin) > 4 * innerHeight) aller(d, loin - Math.sign(loin) * 1.2 * innerHeight);   // on s'approche, puis on glisse
  aller(d, ecart(), doux);
  // des images arrivent en chemin et poussent le texte : des corrections, sauf si le visiteur a pris la main
  for (const [i, ms] of (doux ? [600, 900] : [150, 450, 900, 1500]).entries()) {
    await pause(ms); if (moi !== visee || touche !== avant) return;
    const reste = ecart(); if (Math.abs(reste) > 60 && (reste < 0 || d.scrollTop + d.clientHeight < d.scrollHeight - 2)) aller(d, reste);
    if (i === (doux ? 0 : 1)) { if (!LUI) decouvrir(c); finir(); }
  }
  function finir() {
    tour();
    const g = traces(id);
    if (focus) g[0]?.querySelector(".pg-forme").focus({ preventScroll: true }); else if (regle.doux) Formes.signer(g);
  }
}

// Le panneau ou le miroir s'ouvre ou se ferme : la page change de largeur, son texte se remet en lignes, et le navigateur garde la hauteur de
// défilement, plus le passage. Ce qu'on lisait revient où il était : le passage gardé s'il était à l'écran, sinon le plus proche de la lecture.
let vue = { l: 0, y: 0 }, tenue = null, route = 0;   // vue : largeur et place du haut du document avant le changement ; route : `montrer` est en chemin
function tenir() {
  if (!LUI) return;
  const l = innerWidth, avant = vue, y = hote.getBoundingClientRect().top;
  if (l === avant.l) { avant.y = y; return; }
  vue = { l, y };
  if (tenue) return replacer(tenue);   // le panneau s'ouvre par étapes : toujours la même place
  if (!avant.l || performance.now() < route) return;
  const h = innerHeight, pres = places.map(([id, r]) => ({ id, y: r[0][1] + avant.y })), garde = pres.find(p => etats[p.id]?.garde && p.y > 0 && p.y < h);
  const p = garde || pres.filter(p => Math.abs(p.y - but()) < 1.5 * h).sort((a, b) => Math.abs(a.y - but()) - Math.abs(b.y - but()))[0];
  if (!p) return;
  const moi = tenue = { id: p.id, y: garde ? Math.min(Math.max(p.y, 96), h * .7) : p.y, touche };
  replacer(moi);
  for (const ms of [150, 450, 900]) setTimeout(() => { if (tenue !== moi) return; replacer(moi); if (ms === 900) tenue = null; }, ms);   // le site finit de se remettre en place
}
function replacer(t) {
  if (t.touche !== touche) return void (tenue = null);   // le visiteur a pris la main
  const c = CITATIONS.find(c => c.id === t.id && c.l && boites(c).length); if (!c) return;
  const de = boites(c)[0][1] - t.y; if (Math.abs(de) > 2) aller(defileur(c.l[0].startContainer.parentElement), de);
}

// ---------- souris, doigt, clavier ----------
function brancher() {
  const forme = e => e.target.closest?.(".pg-forme"), sous = e => [...new Set(arbre.elementsFromPoint(e.clientX, e.clientY).filter(x => x.matches(".pg-forme")).map(x => x.dataset.id))];
  svg.addEventListener("pointerover", e => { if (forme(e) && e.pointerType !== "touch") dire("survol", { id: sous(e)[0] || forme(e).dataset.id }); });
  svg.addEventListener("pointerout", e => { if (forme(e) && e.pointerType !== "touch" && !e.relatedTarget?.closest?.(".pg-forme")) dire("survol", { id: null }); });
  svg.addEventListener("click", e => { if (forme(e)) { e.stopPropagation(); dire("clic", { ids: sous(e) }); } });
  svg.addEventListener("keydown", e => {
    const f = forme(e), pas = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!f || !(pas || e.key === "Enter" || e.key === " ")) return;
    e.preventDefault(); e.stopPropagation(); dire(pas ? "pas" : "clic", pas ? { id: f.dataset.id, pas } : { ids: [f.dataset.id] });
  });
  addEventListener("keydown", e => { touche++; if (e.key === "Escape") dire("echap"); }, true);
  for (const t of ["wheel", "touchmove", "pointerdown"]) addEventListener(t, () => { touche++; if (t !== "pointerdown") geste = true; }, { capture: true, passive: true });
  // Un lien du site ne mène nulle part ici : la page de lecture le montre, le visiteur l'ouvre s'il veut. Les ancres et les volets marchent.
  let survole = null, S = 0;
  addEventListener("pointermove", e => {
    if (e.pointerType === "touch" || e.buttons || S) return;
    S = requestAnimationFrame(() => { S = 0; if (fini) return; if (e.target === hote) { survole = null; return; } const id = (LUI ? sousLui(e).ids : dessous(e))[0] || null; if (id !== survole) { survole = id; dire("survol", { id }); } });
  }, { capture: true, passive: true });
  if (LUI) addEventListener("click", e => {
    const { ids, etoile } = e.isTrusted && !e.button ? sousLui(e) : { ids: [] };
    suivre();
    if (!ids.length || (!etoile && (auSite(e.target) || String(getSelection())))) return;
    if (etoile) { e.preventDefault(); e.stopImmediatePropagation(); }
    dire("clic", { ids });
  }, true);
  else addEventListener("click", e => {
    const ids = e.isTrusted ? dessous(e) : [];
    if (ids.length) { e.preventDefault(); e.stopImmediatePropagation(); return dire("clic", { ids }); }
    const a = e.target.closest?.("a[href],area[href]"); suivre();
    if (!a || !e.isTrusted) return;
    const u = new URL(a.getAttribute("href"), document.baseURI);
    if (u.href.split("#")[0] === location.href.split("#")[0] || !/^https?:$/.test(u.protocol)) { if (!/^(https?|javascript):$/.test(u.protocol)) e.preventDefault(); return; }
    e.preventDefault(); dire("lien", { url: u.origin === location.origin ? regle.site + u.pathname + u.search + u.hash : u.href });
  }, true);
  if (!LUI) addEventListener("submit", e => e.preventDefault(), true);
  // Ce qui bouge : la page elle-même, une zone qui défile à part, un volet qui s'ouvre.
  let T = 0; const suivre = () => { const fin = performance.now() + 700; cancelAnimationFrame(T); const pas = () => { tour(); if (performance.now() < fin) T = requestAnimationFrame(pas); }; T = requestAnimationFrame(pas); };
  addEventListener("scroll", e => {
    if (e.target !== document) tour(); else if (hote.isConnected) tenir();
    const d = e.target === document ? document.scrollingElement : e.target, t = performance.now();
    if (geste && d.clientHeight > innerHeight / 2 && t - dite > 50) { dite = t; dire("defile", { y: d.scrollTop }); }
  }, { capture: true, passive: true });
  addEventListener("resize", () => { coupants.clear(); tour(); });
  document.fonts?.addEventListener?.("loadingdone", tour);
  new MutationObserver(l => changee(l.some(m => m.type !== "attributes") ? 300 : 700)).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["class", "style", "hidden", "open"] });
}
