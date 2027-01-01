"use strict";
// Le service de l'extension. Il répond à la porte (l'Atlas connaît-il cette page, ouvrir le panneau) avec ce qui est rangé sur l'appareil, et tient
// ces données à jour (lot.js). Le panneau natif est global à une fenêtre : ses contextes de lecture sont isolés par onglet ou paire explicite.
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
// Ne jamais utiliser un panneau contextuel Chrome ici : le focus du document B le masquerait.
chrome.sidePanel.setOptions({ enabled: true, path: "panneau.html" }).catch(console.warn);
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
// Aucune demande distante ni lecture de page tant que l'utilisateur n'a pas accepté dans l'interface.
async function actualiser(force = false) { if (await Coffre.active()) return Lot.actualiser(force); }
async function activation(oui) {
  await Coffre.activer(oui);
  const m = { quoi: "activation_modifiee", oui };
  // Ces messages ne contiennent pas de données de lecture. Les portes des pages déjà ouvertes se (dé)branchent.
  chrome.runtime.sendMessage(m).catch(() => {});
  for (const t of await chrome.tabs.query({})) chrome.tabs.sendMessage(t.id, m).catch(() => {});
  return { ok: true };
}
chrome.runtime.onMessage.addListener((m, de, rendre) => {
  if (de.id !== chrome.runtime.id) return;
  if (m?.quoi === "activation") { Coffre.active().then(rendre, () => rendre(false)); return true; }
  const interne = de.url?.startsWith(chrome.runtime.getURL(""));
  if (interne && m?.quoi === "activation_changer" && typeof m.oui === "boolean") { activation(m.oui).then(rendre, () => rendre({ok:false})); return true; }
  if (interne && (m?.quoi === "pret" || m?.quoi === "actualiser")) {
    (m.quoi === "pret" ? Lot.pret() : actualiser(true)).catch(console.warn).then(() => rendre(true));
    return true;
  }
  if (!de.tab || de.frameId) return;
  if (m?.quoi === "panneau") return void chrome.sidePanel.open({ windowId: de.tab.windowId }).catch(() => {});
  if (m?.quoi === "prete") return;
  if (m?.quoi === "pdfs") { Coffre.active().then(oui => oui ? pdfs() : null).then(rendre, () => rendre(null)); return true; }
  if (m?.quoi === "pdf" && typeof m.url === "string") { Coffre.active().then(oui => oui && ouvrirPDF(m,de.tab)).then(rendre, () => rendre(false)); return true; }
  if (m?.quoi !== "page" || typeof m.url !== "string") return;
  Coffre.active().then(oui => oui ? trouver(m.url, m.version) : null).then(rendre, () => rendre(null));
  return true;
});
// Les données : au démarrage du navigateur et toutes les six heures. Ces moments ne dépendent d'aucune page visitée.
chrome.runtime.onInstalled.addListener(() => { Lot.pret().catch(console.warn); });
chrome.runtime.onStartup.addListener(() => { actualiser(); });
chrome.alarms.onAlarm.addListener(a => { if (a.name === "donnees") actualiser(); });
chrome.alarms.get("donnees").then(a => a || chrome.alarms.create("donnees", { delayInMinutes: 1, periodInMinutes: 360 }));
