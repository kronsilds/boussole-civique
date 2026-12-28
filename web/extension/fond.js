"use strict";
// Répond à deux demandes de la porte : l'Atlas connaît-il cette page, et ouvrir le panneau. Tout est rangé dans l'extension ; rien n'est
// demandé dehors. Le panneau est celui de la fenêtre, pas d'un onglet : en miroir, il commande les deux sites et ne doit pas disparaître
// quand on passe de l'un à l'autre.
const lire = async f => (await fetch(chrome.runtime.getURL(f))).json();
let PAGES = null;
const nue = u => (u.hostname.replace(/^www\./, "") + u.pathname).replace(/\/+$/, "");
async function trouver(url) {
  const u = new URL(url); PAGES ||= await lire("donnees/pages.json");
  const cle = PAGES.adresses[nue(u) + u.search] || PAGES.adresses[nue(u)];
  return cle ? lire(`donnees/pages/${cle}.json`) : null;
}
chrome.sidePanel.setOptions({ enabled: true, path: "panneau.html" });
chrome.runtime.onMessage.addListener((m, de, rendre) => {
  if (de.id !== chrome.runtime.id || !de.tab || de.frameId) return;
  if (m?.quoi === "panneau") return void chrome.sidePanel.open({ windowId: de.tab.windowId }).catch(() => {});   // sans rien attendre avant : c'est la suite d'un clic
  if (m?.quoi !== "page" || typeof m.url !== "string") return;
  trouver(m.url).then(rendre, () => rendre(null));
  return true;
});
