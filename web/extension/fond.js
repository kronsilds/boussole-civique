"use strict";
// Le service de l'extension. Il répond à la porte (l'Atlas connaît-il cette page, ouvrir le panneau) avec ce qui est rangé sur l'appareil, et tient
// ces données à jour (lot.js). Le panneau est celui de la fenêtre, pas d'un onglet : en miroir, il commande les deux sites et ne doit pas
// disparaître quand on passe de l'un à l'autre.
importScripts("adresse.js", "coffre.js", "lot.js");
const nue = u => (u.hostname.replace(/^www\./, "") + u.pathname).replace(/\/+$/, "");
const INDEX = new Map();   // version -> index, gardé tant que le service vit
async function trouver(url, version) {
  await Lot.pret().catch(console.warn);
  const u = new URL(url), a = await Coffre.acces(version);
  if (!INDEX.has(a.version)) INDEX.set(a.version, await a.part("index"));
  const { adresses } = INDEX.get(a.version), cle = adresses[nue(u) + u.search] || adresses[nue(u)], page = cle && (await a.part(`page:${cle}`));
  return page ? { ...page, version: a.version } : null;
}
chrome.sidePanel.setOptions({ enabled: true, path: "panneau.html" });
chrome.runtime.onMessage.addListener((m, de, rendre) => {
  if (de.id !== chrome.runtime.id) return;
  if (de.url?.startsWith(chrome.runtime.getURL("")) && (m?.quoi === "pret" || m?.quoi === "actualiser")) {   // nos propres pages seulement
    (m.quoi === "pret" ? Lot.pret() : Lot.actualiser(true)).catch(console.warn).then(() => rendre(true));
    return true;
  }
  if (!de.tab || de.frameId) return;
  if (m?.quoi === "panneau") return void chrome.sidePanel.open({ windowId: de.tab.windowId }).catch(() => {});   // sans rien attendre avant : c'est la suite d'un clic
  if (m?.quoi !== "page" || typeof m.url !== "string") return;
  trouver(m.url, m.version).then(rendre, () => rendre(null));
  return true;
});
// Les données : au démarrage du navigateur et toutes les six heures. Ces moments ne dépendent d'aucune page visitée.
chrome.runtime.onInstalled.addListener(() => { Lot.pret().catch(console.warn); });
chrome.runtime.onStartup.addListener(() => { Lot.actualiser(); });
chrome.alarms.onAlarm.addListener(a => { if (a.name === "donnees") Lot.actualiser(); });
chrome.alarms.get("donnees").then(a => a || chrome.alarms.create("donnees", { delayInMinutes: 1, periodInMinutes: 360 }));
