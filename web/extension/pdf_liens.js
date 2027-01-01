"use strict";
// La demande part du clic du visiteur, uniquement pour une URL PDF du catalogue public.
// Pas de requête HEAD, pas de permission réseau en plus, pas de changement dans les liens inconnus.
(() => {
  let index = null, revision = 0;
  const actualiser = () => { const r = ++revision; return chrome.runtime.sendMessage({ quoi: "pdfs" }).then(i => { if (r === revision) index = i || null; }).catch(() => {}); };
  actualiser();
  chrome.runtime.onMessage.addListener((m, qui) => { if (qui.id !== chrome.runtime.id) return; if (m?.quoi === "donnees") actualiser(); if (m?.quoi === "activation_modifiee") { if (m.oui) actualiser(); else { revision++; index = null; } } });
  function clic(e) {
    if (!index || !e.isTrusted || e.defaultPrevented || e.altKey || e.shiftKey || ![0, 1].includes(e.button)) return;
    if (e.type === "click" && e.button !== 0 || e.type === "auxclick" && e.button !== 1) return;
    const a = e.composedPath().find(x => x instanceof HTMLAnchorElement && x.hasAttribute("href"));
    if (!a || a.hasAttribute("download")) return;
    const cible = (a.target || document.querySelector("base[target]")?.target || "_self").toLowerCase();
    if (!["_self", "_top", "_parent", "_blank"].includes(cible)) return;
    const d = NavigationPDF.trouver(a.href,index.pages);
    if (!d) return;
    const nouvel = cible === "_blank" || e.ctrlKey || e.metaKey || e.button === 1;
    e.preventDefault();
    // L'onglet est déduit de l'expéditeur par le service, jamais d'un onglet actif ailleurs.
    chrome.runtime.sendMessage({ quoi: "pdf", url: a.href, v: index.version, nouveau: nouvel, actif: !(e.ctrlKey || e.metaKey || e.button === 1) })
      .then(ok => { if (!ok) { if (nouvel) window.open(a.href, "_blank", "noopener"); else location.assign(a.href); } })
      .catch(() => { if (nouvel) window.open(a.href, "_blank", "noopener"); else location.assign(a.href); });
  }
  document.addEventListener("click", clic);
  document.addEventListener("auxclick", clic);
})();
