"use strict";
// Uniquement les documents PDF connus du lot. Les paramètres qui identifient un document sont conservés ;
// seuls les paramètres de suivi explicites et le fragment sont ignorés pour la recherche.
const NavigationPDF = (() => {
  const suivi = /^(utm_[a-z0-9_]+|fbclid|gclid|msclkid)$/i;
  function cle(url) {
    try {
      const u = new URL(url);
      if (u.protocol !== "https:" || u.username || u.password || u.port) return null;
      const params = new URLSearchParams(u.search);
      for (const k of [...params.keys()]) if (suivi.test(k)) params.delete(k);
      const q = params.toString();
      return u.hostname.replace(/^www\./, "") + u.pathname.replace(/\/+$/, "") + (q ? "?" + q : "");
    } catch { return null; }
  }
  function trouver(url, pages, cles = null) {
    const k = cle(url);
    if (!k) return null;
    const matches = pages.filter(d => d.pdf && cle(d.url) === k);
    // Si deux candidats/documents partagent l'URL, on ne devine jamais lequel lire.
    const relies = cles?.length ? matches.filter(d => cles.includes(d.cle)) : [];
    return relies.length === 1 ? relies[0] : matches.length === 1 ? matches[0] : null;
  }
  function page(url, defaut = null) {
    try {
      const m = /(?:^|[&#])page=(\d+)(?:&|$)/i.exec(new URL(url).hash);
      const n = m ? +m[1] : Number(defaut);
      return Number.isSafeInteger(n) && n > 0 && n <= 100000 ? n : null;
    } catch { return null; }
  }
  function lecteur(d, url = d.url, numero = null, version = null) {
    const q = new URLSearchParams({ cle: d.cle }), n = page(url, numero);
    if (n) q.set("page", n);
    if (version) q.set("v", version);
    return chrome.runtime.getURL("lecteur.html?" + q);
  }
  return { cle, trouver, page, lecteur };
})();
