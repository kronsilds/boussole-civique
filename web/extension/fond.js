"use strict";
// Répond à deux demandes de la porte : l'Atlas connaît-il cette page, et ouvrir le panneau. Tout est rangé dans l'extension ; rien n'est
// demandé dehors. Le panneau n'existe que dans les onglets où une page est connue.
const lire = async f => (await fetch(chrome.runtime.getURL(f))).json();
let PAGES = null;
const nue = u => (u.hostname.replace(/^www\./, "") + u.pathname).replace(/\/+$/, "");
async function trouver(url) {
  const u = new URL(url); PAGES ||= await lire("donnees/pages.json");
  const cle = PAGES.adresses[nue(u) + u.search] || PAGES.adresses[nue(u)];
  return cle ? lire(`donnees/pages/${cle}.json`) : null;
}
chrome.sidePanel.setOptions({ enabled: false });
chrome.runtime.onMessage.addListener((m, de, rendre) => {
  const tabId = de.tab?.id;
  if (de.id !== chrome.runtime.id || !tabId || de.frameId) return;
  if (m?.quoi === "panneau") return void chrome.sidePanel.open({ tabId }).catch(() => {});   // sans rien attendre avant : c'est la suite d'un clic
  if (m?.quoi !== "page" || typeof m.url !== "string") return;
  trouver(m.url).catch(() => null).then(async page => {
    await chrome.sidePanel.setOptions(page ? { tabId, enabled: true, path: `panneau.html?onglet=${tabId}` } : { tabId, enabled: false }).catch(() => {});
    rendre(page);
  });
  return true;
});
