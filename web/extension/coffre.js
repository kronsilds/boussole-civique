"use strict";
// ---------- Le coffre : les données de l'Atlas, rangées sur cet appareil ----------
// Le code est dans l'extension ; les données sont un lot daté, publié en entier par l'Atlas et rangé ici (IndexedDB) par lot.js. Ce fichier ne
// fait que lire : le panneau, la liste et le lecteur s'en servent, et aucun ne demande rien dehors. Une page ouverte garde la version avec laquelle
// elle a commencé : l'avant-dernier lot reste rangé pour elle, et deux versions ne se mélangent jamais. Sans coffre utilisable (disque plein,
// données effacées), le lot livré avec l'extension est lu tel quel.
const Coffre = (() => {
  const SCHEMA = 1, moi = f => chrome.runtime.getURL(f);
  let base = null, secours = null;
  const attendre = q => new Promise((oui, non) => { q.onsuccess = () => oui(q.result); q.onerror = () => non(q.error); });
  function ouvrir() {
    return (base ||= new Promise((oui, non) => {
      const q = indexedDB.open("atlas", 1);
      q.onupgradeneeded = () => q.result.createObjectStore("lots");
      q.onsuccess = () => { const b = q.result; b.onversionchange = () => { b.close(); base = null; }; b.onclose = () => { base = null; }; oui(b); };
      q.onerror = () => non(q.error); q.onblocked = () => non(new Error("coffre bloqué"));
    }).catch(e => { base = null; throw e; }));
  }
  const lire = async cle => attendre((await ouvrir()).transaction("lots").objectStore("lots").get(cle));
  const etat = async () => (await lire("etat")) || null;
  // L'accord reste sur l'appareil : il ne contient ni adresse ni identifiant et survit aux mises à jour du lot.
  const active = async () => { try { return (await etat())?.activation === 1; } catch { return false; } };
  async function activer(oui) {
    const t = (await ouvrir()).transaction("lots", "readwrite"), s = t.objectStore("lots");
    const fini = new Promise((ok, non) => { t.oncomplete = () => ok(!!oui); t.onabort = t.onerror = () => non(t.error); });
    const e = (await attendre(s.get("etat"))) || {};
    s.put({ ...e, activation: oui ? 1 : 0 }, "etat"); return fini;
  }
  // Un lot en parties : reconnaître une page ne demande pas de relire toutes les fiches.
  const parties = lot => new Map([["index", { adresses: lot.adresses, candidats: lot.candidats, pages: lot.pages, date: lot.date, sans_contour: lot.sans_contour || [] }], ["miroir", { sujets: lot.sujets, propositions: lot.places }], ["atlas", lot.atlas],
    ...Object.entries(lot.documents).map(([cle, d]) => [`page:${cle}`, d])]);
  const degonfler = (octets, max = Infinity) => recevoir(new Blob([octets]).stream().pipeThrough(new DecompressionStream("gzip")), max);
  async function recevoir(flux, max) {
    const l = []; let n = 0;
    for (const r = flux.getReader(); ;) {
      const { done, value } = await r.read(); if (done) break;
      if ((n += value.length) > max) { r.cancel().catch(() => {}); throw new RangeError("trop long"); }
      l.push(value);
    }
    const out = new Uint8Array(n); let i = 0; for (const x of l) { out.set(x, i); i += x.length; } return out;
  }
  const embarque = async () => ({ manifeste: await (await fetch(moi("donnees/manifeste.json"))).json(), octets: new Uint8Array(await (await fetch(moi("donnees/lot.json.gz"))).arrayBuffer()) });
  const livre = () => (secours ||= embarque().then(async ({ manifeste, octets }) => ({ version: manifeste.version, parties: parties(JSON.parse(new TextDecoder().decode(await degonfler(octets)))) })));
  // `version` : celle qu'une page ouverte a déjà lue. Si elle n'est plus rangée, c'est la version active qui répond, et `version` le dit.
  async function acces(version) {
    try {
      const e = await etat(), v = e && [e.actif, e.precedent].includes(version) ? version : e?.actif;
      if (v && e.schema === SCHEMA && (await lire(`${v}/index`))) return { version: v, etat: e, part: async nom => (await lire(`${v}/${nom}`)) || null };
    } catch (e) { console.warn(e); }
    const l = await livre();
    return { version: l.version, etat: null, part: async nom => l.parties.get(nom) || null };
  }
  // Demander d'abord au service de l'extension que le lot livré soit rangé ; s'il ne répond pas, `acces` se débrouille sans lui.
  const pret = version => chrome.runtime.sendMessage({ quoi: "pret" }).catch(() => {}).then(() => acces(version));

  // ---------- ce que l'extension installée a le droit d'ouvrir : les données ne peuvent pas l'agrandir ----------
  const MARQUE = chrome.runtime.getManifest(), PDF = MARQUE.optional_host_permissions || MARQUE.host_permissions || [], WEB = MARQUE.content_scripts.filter(c => c.js.includes("contenu.js")).flatMap(c => c.matches);
  const couvre = (motif, u) => { const [, hote, chemin] = motif.match(/^https:\/\/([^/]+)(\/.*)$/) || []; return !!hote && u.protocol === "https:" && u.host === hote && (chemin.endsWith("*") ? u.pathname.startsWith(chemin.slice(0, -1)) : u.pathname === chemin); };
  const nu = h => h.replace(/^www\./, "");
  // Un site renvoie souvent de l'adresse avec www à celle sans : les deux sont demandées ensemble.
  const origines = url => { const u = new URL(url); return PDF.some(m => couvre(m, u)) ? PDF.filter(m => nu(new URL(m.slice(0, -1)).host) === nu(u.host)) : []; };
  const connue = d => { try { return d.pdf ? origines(d.url).length > 0 : WEB.some(m => couvre(m, new URL(d.url))); } catch { return false; } };
  const adresseDe = d => (d.pdf ? moi(`lecteur.html?cle=${d.cle}`) : d.url);
  const raisonContour = r => ({ source_non_preparee: "Source non préparée pour l’extension", ancrage_non_verifie: "Passage non situé dans le document préparé", citation_modifiee: "Citation modifiée depuis la préparation", hors_catalogue: "Document hors du catalogue courant de l’extension" })[r] || "Aucun contour préparé";
  const jour = iso => (iso ? new Date(iso).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Paris" }).replace(/^1 /, "1er ") : "");
  return { SCHEMA, attendre, ouvrir, lire, etat, active, activer, parties, recevoir, degonfler, embarque, acces, pret, origines, connue, adresseDe, jour, raisonContour };
})();
