// ---------- Sur un site : quelle page est affichée ----------
// Assemblé après porte.js dans contenu.js. Le lecteur de PDF (lecteur.js) ouvre la porte lui-même.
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
