"use strict";
// Le service de l'extension. Il répond à la porte (l'Atlas connaît-il cette page, ouvrir le panneau) avec ce qui est rangé sur l'appareil, et tient
// ces données à jour (lot.js). Chaque onglet a son propre panneau et son propre identifiant ; le miroir ne commande que sa paire explicite.
importScripts("adresse.js", "coffre.js", "lot.js", "navigation.js");
const nue = u => (u.hostname.replace(/^www\./, "") + u.pathname).replace(/\/+$/, "");
const INDEX = new Map();   // version -> index, gardé tant que le service vit
async function catalogue(version) {
  await Lot.pret().catch(console.warn);
  const a = await Coffre.acces(version);
  if (!INDEX.has(a.version)) INDEX.set(a.version, await a.part("index"));
  return { a, index: INDEX.get(a.version) };
}
async function trouver(url, version) {
  const u = new URL(url), { a, index: { adresses } } = await catalogue(version);
  const cle = adresses[nue(u) + u.search] || adresses[nue(u)], page = cle && (await a.part(`page:${cle}`));
  return page ? { ...page, version: a.version } : null;
}
const panneau = tabId => chrome.sidePanel.setOptions({ tabId, enabled: true, path: `panneau.html?tab=${tabId}` }).catch(console.warn);
chrome.sidePanel.setOptions({ enabled: false, path: "panneau.html" }).catch(console.warn);
async function pdfs(version) {
  const { a, index } = await catalogue(version);
  return { version: a.version, pages: index.pages.filter(d => d.pdf && Coffre.connue(d)).map(({ cle, url, pdf }) => ({ cle, url, pdf })) };
}
async function ouvrirPDF(m, tab) {
  const i = await pdfs(m.v), d = NavigationPDF.trouver(m.url, i.pages);
  if (!d) return false;
  const url = NavigationPDF.lecteur(d, m.url, null, i.version);
  if (m.nouveau) await chrome.tabs.create({ windowId: tab.windowId, openerTabId: tab.id, index: tab.index + 1, active: !!m.actif, url });
  else await chrome.tabs.update(tab.id, { url });
  return true;
}
chrome.runtime.onMessage.addListener((m, de, rendre) => {
  if (de.id !== chrome.runtime.id) return;
  if (de.url?.startsWith(chrome.runtime.getURL("")) && (m?.quoi === "pret" || m?.quoi === "actualiser")) {
    const lecture = de.tab && de.url.startsWith(chrome.runtime.getURL("lecteur.html?")) ? panneau(de.tab.id) : Promise.resolve();
    Promise.all([lecture, (m.quoi === "pret" ? Lot.pret() : Lot.actualiser(true)).catch(console.warn)]).then(() => rendre(true));
    return true;
  }
  if (!de.tab || de.frameId) return;
  if (m?.quoi === "panneau") return void chrome.sidePanel.open({ tabId: de.tab.id }).catch(() => {});
  if (m?.quoi === "prete") { panneau(de.tab.id); return; }
  if (m?.quoi === "pdfs") { pdfs().then(rendre, () => rendre(null)); return true; }
  if (m?.quoi === "pdf" && typeof m.url === "string") { ouvrirPDF(m,de.tab).then(rendre, () => rendre(false)); return true; }
  if (m?.quoi !== "page" || typeof m.url !== "string") return;
  trouver(m.url, m.version).then(async page => { if (page) await panneau(de.tab.id); rendre(page); }, () => rendre(null));
  return true;
});
// Les données : au démarrage du navigateur et toutes les six heures. Ces moments ne dépendent d'aucune page visitée.
chrome.runtime.onInstalled.addListener(() => { Lot.pret().catch(console.warn); });
chrome.runtime.onStartup.addListener(() => { Lot.actualiser(); });
chrome.alarms.onAlarm.addListener(a => { if (a.name === "donnees") Lot.actualiser(); });
chrome.alarms.get("donnees").then(a => a || chrome.alarms.create("donnees", { delayInMinutes: 1, periodInMinutes: 360 }));
