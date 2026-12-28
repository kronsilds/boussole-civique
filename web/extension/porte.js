// ---------- La porte : l'Atlas sur le vrai site d'un candidat, dans le navigateur du visiteur ----------
// Assemblé par extension_2027.py avec ancrage.js, programme_formes.js, contours.js et agent.js, dans une seule fonction : le site n'y gagne
// aucun nom. Ce fichier ouvre la page si l'Atlas la connaît, garde ce qui est choisi, et tient la languette. La fiche, elle, est dans le panneau
// latéral du navigateur (panneau.js) : à côté du site, qui se met à sa largeur, jamais par-dessus. Rien ne part d'ici : tout ce qui est lu est
// rangé dans l'extension.
const SOMBRE = matchMedia("(prefers-color-scheme: dark)"), CALME = matchMedia("(prefers-reduced-motion: reduce)");
const STYLE_PORTE = `:host{all:initial}*{box-sizing:border-box}
.porte{--fond:#fbf9f3;--creux:#ebe6d9;--encre:#1d1b17;--trait:#d6cebd;font:600 13px/1.3 "Segoe UI",system-ui,sans-serif;color:var(--encre)}
.porte.sombre{--fond:#1e1b18;--creux:#29251f;--encre:#efe9dd;--trait:#3a352d}
.languette{all:unset;box-sizing:border-box;position:fixed;right:0;top:38%;z-index:2147483000;display:flex;align-items:center;gap:7px;min-height:44px;padding:8px 10px 8px 12px;border:1px solid var(--trait);border-right:0;border-radius:12px 0 0 12px;background:var(--fond);color:var(--encre);box-shadow:0 4px 18px rgb(30 22 8/.18);cursor:pointer}
.languette:hover{background:var(--creux)}.languette:focus-visible{outline:2px solid var(--encre);outline-offset:2px}
.languette svg{width:17px;height:17px;overflow:visible;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linejoin:round}
.languette span{display:none}.languette:is(:hover,:focus-visible) span{display:inline}
.cote{position:fixed;right:0;top:38%;z-index:2147483000;display:grid;place-items:center;width:28px;height:32px;border:1px solid var(--trait);border-right:0;border-radius:9px 0 0 9px;background:var(--fond);color:var(--encre)}
[hidden]{display:none!important}
@media print{.porte{display:none}}`;
let PAGE = null, VUE = null, QUESTION = 0;

// L'agent écoute la page entière. Fermé, il ne doit plus rien entendre : ses écouteurs, ses minuteries et ses observateurs s'arrêtent ensemble.
function lancer(porte) {
  const fin = new AbortController(), s = fin.signal, W = window;
  agent(porte, {
    ecouter: (t, f, o) => W.addEventListener(t, f, { ...(typeof o === "object" ? o : { capture: !!o }), signal: s }),
    plusTard: (f, ms) => W.setTimeout(() => { if (!s.aborted) f(); }, ms),
    souvent: (f, ms) => { const n = W.setInterval(() => (s.aborted ? W.clearInterval(n) : f()), ms); return n; },
    Observateur: class { constructor(f) { this.o = new W.MutationObserver(l => { if (!s.aborted) f(l); }); s.addEventListener("abort", () => this.o.disconnect()); } observe(...a) { this.o.observe(...a); } },
  });
  return () => fin.abort();
}

function ouvrir(page) {
  const V = { garde: null, survol: null, contours: true, places: {}, ordre: {}, relations: null }, porte = { onmessage: null, postMessage: m => queueMicrotask(() => PAGE === moi && entendre(m)) };
  const par = new Map(page.propositions.map((x, i) => [x.id, { ...x, rang: i }])), connue = id => (par.has(id) ? id : null);
  const dire = (quoi, plus) => porte.onmessage?.({ data: { quoi, ...plus } });
  const etats = () => Object.fromEntries([...par.values()].map(x => [x.id, { sans: !!x.sans, mots: x.title, ...V.relations?.[x.id], garde: x.id === V.garde, vu: x.id === V.survol, rang: x.rang }]));
  const colorer = () => dire("etats", { etats: etats(), contours: V.contours });
  let canal = null;
  const raconter = () => { try { canal?.postMessage({ quoi: "etat", cle: page.cle, garde: V.garde, contours: V.contours, places: V.places, ordre: V.ordre }); } catch { canal = null; } };

  // La languette, dans un arbre fermé que les styles du site n'atteignent pas. Elle s'efface quand le panneau est ouvert.
  const hote = document.createElement("atlas-porte"), arbre = hote.attachShadow({ mode: "closed" }), style = document.createElement("style"), cadre = document.createElement("div");
  hote.setAttribute("style", "all:initial"); style.textContent = STYLE_PORTE;
  const n = page.propositions.length, languette = document.createElement("button"), mots = document.createElement("span"), nombre = document.createElement("b"), signe = document.createElement("div");
  const NS = "http://www.w3.org/2000/svg", sv = document.createElementNS(NS, "svg"), et = document.createElementNS(NS, "path");
  sv.setAttribute("viewBox", "-7 -7 14 14"); sv.setAttribute("aria-hidden", "true"); et.setAttribute("d", ETOILE_ATLAS); sv.append(et);
  languette.className = "languette"; languette.type = "button"; mots.textContent = `proposition${n > 1 ? "s" : ""} · Atlas`; nombre.textContent = n;
  languette.setAttribute("aria-label", `Atlas des programmes : ${n} proposition${n > 1 ? "s" : ""} relevée${n > 1 ? "s" : ""} dans cette page. Ouvrir la fiche`);
  languette.append(sv, nombre, mots);
  const theme = () => { cadre.className = "porte" + (SOMBRE.matches ? " sombre" : ""); };
  theme(); SOMBRE.addEventListener("change", theme); signe.className = "cote"; signe.hidden = true; cadre.append(languette, signe); arbre.append(style, cadre);
  // Le navigateur n'ouvre son panneau que sur un geste du visiteur : la demande part tout de suite, sans rien attendre.
  const montrerPanneau = () => { if (!canal) chrome.runtime.sendMessage({ quoi: "panneau" }).catch(() => {}); };
  languette.addEventListener("click", montrerPanneau);

  // Dans l'ordre de la page d'aujourd'hui, pas dans celui du document lu.
  const trouvees = () => [...par.keys()].filter(id => V.places[id]?.some(r => r === null)).sort((a, b) => V.ordre[a] - V.ordre[b]);
  function choisir(id, { viser = false, focus = false } = {}) {
    V.garde = id; V.survol = null; colorer();
    if (id) { montrerPanneau(); dire(...(viser ? ["montrer", { id, doux: !CALME.matches && !TACTILE, focus }] : ["signer", { id }])); }
    raconter();
  }
  const pas = (id, sens, focus) => { const l = trouvees(), i = l.indexOf(id), x = l[i < 0 ? (sens > 0 ? 0 : l.length - 1) : i + sens]; if (x) choisir(x, { viser: true, focus }); };
  function entendre(m) {
    if (m.quoi === "places") {
      V.places = {}; V.ordre = {};
      for (const [id, , raison, ou] of m.l) { (V.places[id] ||= []).push(raison || null); if (!raison && ou) V.ordre[id] = Math.min(V.ordre[id] ?? Infinity, ou[1]); }
      raconter();
    }
    else if (m.quoi === "survol") { if (V.survol !== connue(m.id)) { V.survol = connue(m.id); colorer(); try { canal?.postMessage({ quoi: "survol", id: V.survol }); } catch {} } }
    else if (m.quoi === "clic") { const l = m.ids.filter(connue); if (l.length) choisir(l[(l.indexOf(V.garde) + 1) % l.length]); }
    else if (m.quoi === "pas") pas(m.id, m.pas < 0 ? -1 : 1, true);
    else if (m.quoi === "echap" && V.garde) choisir(null);
  }
  // En miroir, le panneau dit de quel côté est cette page et, dans B, la relation de chaque passage à celui qu'on lit dans A.
  function miroir(r, lettre) { V.relations = r || null; signe.hidden = !lettre; signe.textContent = lettre; signe.title = `Document ${lettre} du miroir de l’Atlas`; colorer(); }
  const moi = { cle: page.cle,
    brancher(c) {
      canal?.disconnect(); canal = c; languette.hidden = true;   // un seul panneau à la fois : le dernier venu
      c.onDisconnect.addListener(() => { if (canal === c) { canal = null; languette.hidden = false; miroir(null, ""); } });
      c.onMessage.addListener(m => {
        if (m.quoi === "choisir") choisir(connue(m.id), { viser: true });
        else if (m.quoi === "pas") pas(V.garde, m.sens < 0 ? -1 : 1);
        else if (m.quoi === "contours") { V.contours = !!m.oui; colorer(); raconter(); }
        else if (m.quoi === "miroir") miroir(m.r, m.cote);
      });
      raconter();
    },
    fermer() { dire("fin"); arreter(); SOMBRE.removeEventListener("change", theme); hote.remove(); canal?.disconnect(); canal = null; } };
  PAGE = moi;
  const arreter = lancer(porte), { color: teinte, color_sombre: nuit } = page.candidat;
  dire("regle", { citations: page.propositions.map(x => ({ id: x.id, f: x.f })), etats: etats(), voulue: null, contours: true, teinte, nuit, etoile: ETOILE_ATLAS, doux: !CALME.matches, ouverture: true, site: location.origin });
  const poser = () => { if (PAGE === moi) document.documentElement.append(hote); };
  if (document.readyState === "complete") setTimeout(poser, 120); else addEventListener("load", () => setTimeout(poser, 120), { once: true });   // après l'agent : un site qui se construit lui-même relit sa page en arrivant
}

const TACTILE = matchMedia("(pointer: coarse)").matches;
// Beaucoup de sites changent de page sans la recharger : l'adresse est relue, et l'Atlas suit.
async function relire() {
  const adresse = location.href.split("#")[0];
  if (adresse === VUE) return;
  VUE = adresse; PAGE?.fermer(); PAGE = null;
  const moi = ++QUESTION;
  let page = null;
  try { page = await chrome.runtime.sendMessage({ quoi: "page", url: adresse }); } catch { return void clearInterval(RONDE); }   // extension retirée ou rechargée
  if (page && moi === QUESTION && !PAGE) { ouvrir(page); chrome.runtime.sendMessage({ quoi: "prete" }).catch(() => {}); }   // un panneau ouvert attend peut-être cette page
}
chrome.runtime.onConnect.addListener(c => { if (c.name === "panneau" && c.sender?.id === chrome.runtime.id && PAGE) PAGE.brancher(c); else c.disconnect(); });
const RONDE = setInterval(relire, 400); relire();
