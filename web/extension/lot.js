"use strict";
// ---------- Le lot : recevoir, contrôler et ranger les données publiées par l'Atlas ----------
// Seul le service de l'extension (fond.js) charge ce fichier, et c'est le seul endroit qui demande quelque chose à l'Atlas : deux adresses fixes,
// les mêmes pour tout le monde, à heure régulière ou sur le bouton « Actualiser ». Jamais parce qu'une page ou un candidat est consulté.
// Un lot est rangé entier ou pas du tout, dans une seule écriture ; au moindre doute, celui d'avant reste.
const Lot = (() => {
  const { SCHEMA } = Coffre, ICI = `${ATLAS}/extension/donnees/${SCHEMA}/`, HEURE = 36e5;
  const MAX = { manifeste: 4096, lot: 25e6, brut: 150e6 };
  class Refus extends Error { constructor(code, mots) { super(mots); this.code = code; } }
  const exiger = (oui, mots) => { if (!oui) throw new Refus("invalide", mots); };
  const objet = v => !!v && typeof v === "object" && !Array.isArray(v), texte = (v, max) => typeof v === "string" && v.length <= max;
  const CLE = /^[a-z0-9-]{3,60}$/, NOM = /^[a-z0-9_-]{1,60}$/, UID = /^m-[a-z0-9-]{1,60}$/, COULEUR = /^#[0-9a-f]{3,8}$/i, VERSION = /^\d{4}-\d{2}-\d{2}-[0-9a-f]{12}$/, SHA = /^[0-9a-f]{64}$/;
  const plusPetite = (a, b) => { const [x, y] = [a, b].map(v => v.split(".").map(Number)); for (let i = 0; i < 4; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) < (y[i] || 0); return false; };

  // ---------- contrôles ----------
  function verifierManifeste(m, version = chrome.runtime.getManifest().version) {
    exiger(objet(m), "manifeste illisible");
    if (m.schema !== SCHEMA || (typeof m.extension_min === "string" && /^\d+(\.\d+){0,3}$/.test(m.extension_min) && plusPetite(version, m.extension_min))) throw new Refus("incompatible", "ces données demandent une autre version de l’extension");
    exiger(Object.keys(m).sort().join() === "date,extension_min,instantane,schema,sha256,taille,taille_brute,version", "champs du manifeste");
    exiger(/^\d+(\.\d+){0,3}$/.test(m.extension_min) && VERSION.test(m.version) && SHA.test(m.sha256) && SHA.test(m.instantane), "valeurs du manifeste");
    exiger(texte(m.date, 40) && /^\d{4}-\d\d-\d\dT/.test(m.date) && !isNaN(Date.parse(m.date)), "date");
    exiger(Number.isInteger(m.taille) && m.taille > 0 && m.taille <= MAX.lot && Number.isInteger(m.taille_brute) && m.taille_brute > 0 && m.taille_brute <= MAX.brut, "tailles");
    return m;
  }
  // Rien d'exécutable : des mots, des nombres et des adresses web. Les pages de l'extension écrivent ces textes comme du texte, et leur
  // politique de sécurité refuse tout script qui n'est pas dans son dossier ; ce contrôle-ci arrête le lot avant même qu'il soit rangé.
  function verifierValeurs(v, fond = 0) {
    exiger(fond < 14, "trop profond");
    if (typeof v === "string") exiger(v.length <= 60000 && !/^\s*(javascript|vbscript|data|file|blob|filesystem|chrome[\w-]*|about):/i.test(v) && !/<\s*\/?\s*(script|iframe|object|embed|svg|img|style|link|meta|base|form)\b/i.test(v), "texte refusé");
    else if (Array.isArray(v)) for (const x of v) verifierValeurs(x, fond + 1);
    else if (v && typeof v === "object") for (const k of Object.keys(v)) { exiger(k.length <= 300 && k !== "__proto__" && k !== "constructor" && k !== "prototype", "nom refusé"); verifierValeurs(v[k], fond + 1); }
    else exiger(v === null || typeof v === "boolean" || Number.isFinite(v), "valeur refusée");
  }
  const web = (u, https) => { if (!texte(u, 2000)) return false; try { const x = new URL(u); return (x.protocol === "https:" || (!https && x.protocol === "http:")) && !x.username && !x.password; } catch { return false; } };
  function verifierLot(l, m) {
    exiger(objet(l) && l.schema === SCHEMA && l.version === m.version && l.date === m.date && l.instantane === m.instantane, "ce lot n’est pas celui du manifeste");
    exiger(["adresses", "sujets", "places", "documents", "atlas", "nombres"].every(k => objet(l[k])) && Array.isArray(l.candidats) && Array.isArray(l.pages), "forme du lot");
    verifierValeurs(l);
    const a = l.atlas, unique = (liste, cle, mots) => { const s = new Set(liste.map(x => x?.[cle])); exiger(s.size === liste.length && !s.has(undefined), mots); return s; };
    exiger(["proposals", "candidates", "themes", "sous_themes"].every(k => Array.isArray(a[k]) && a[k].length) && objet(a.schema) && objet(a.meta), "forme des fiches");
    const candidats = unique(a.candidates, "id", "candidats en double"), themes = unique(a.themes, "id", "thèmes en double"), sujets = unique(a.sous_themes, "id", "sujets en double"), fiches = unique(a.proposals, "id", "propositions en double");
    for (const c of [...a.candidates, ...l.candidats]) exiger(NOM.test(c.id) && candidats.has(c.id) && texte(c.name, 120) && COULEUR.test(c.color) && COULEUR.test(c.color_sombre || c.color), "candidat");
    for (const s of a.sous_themes) exiger(NOM.test(s.id) && themes.has(s.t), "sujet");
    for (const p of a.proposals) {
      exiger(UID.test(p.id) && candidats.has(p.c) && texte(p.title, 2000) && texte(p.quote, 20000) && (p.st == null || p.st === "" || sujets.has(p.st)) && (p.t == null || themes.has(p.t)), "proposition");
      exiger((p.url == null || web(p.url)) && (!p.rv || fiches.has(p.rv)) && (p.votes || []).every(v => objet(v) && (v.u == null || web(v.u))), "lien d’une proposition");
    }
    const cles = unique(l.pages, "cle", "pages en double"); let propositions = 0, passages = 0;
    exiger(Object.keys(l.documents).length === cles.size, "pages et documents");
    for (const d of l.pages) {
      exiger(CLE.test(d.cle) && candidats.has(d.c) && texte(d.titre, 500) && web(d.url, true) && Object.hasOwn(l.documents, d.cle) && objet(d.s) && Object.keys(d.s).every(s => sujets.has(s)), "page");
      const x = l.documents[d.cle];
      exiger(objet(x) && x.cle === d.cle && x.url === d.url && x.candidat?.id === d.c && COULEUR.test(x.candidat.color) && COULEUR.test(x.candidat.color_sombre || x.candidat.color) && Array.isArray(x.propositions) && x.propositions.length === d.n, "document");
      unique(x.propositions, "id", "proposition deux fois dans une page");
      for (const p of x.propositions) {
        exiger(fiches.has(p.id) && texte(p.title, 2000) && Array.isArray(p.f) && p.f.length, "proposition d’une page"); propositions++;
        for (const f of p.f) { exiger(objet(f) && texte(f.q, 20000) && f.q && (f.av == null || texte(f.av, 200)) && (f.ap == null || texte(f.ap, 200)) && (d.pdf ? Number.isInteger(f.p) && f.p > 0 : f.p == null), "passage"); passages++; }
      }
    }
    exiger(Object.values(l.adresses).every(c => cles.has(c)) && Object.entries(l.places).every(([id, x]) => fiches.has(id) && Array.isArray(x) && x.length && x.every(c => cles.has(c))), "rattachements");
    exiger(Object.entries(l.sujets).every(([c, x]) => candidats.has(c) && objet(x) && Object.keys(x).every(s => sujets.has(s))), "sujets des candidats");
    if (l.sans_contour !== undefined) {
      exiger(Array.isArray(l.sans_contour), "fiches sans contour");
      const absentes = unique(l.sans_contour, "id", "fiche sans contour en double"), par = new Map(a.proposals.map(p => [p.id, p]));
      for (const x of l.sans_contour) exiger(fiches.has(x.id) && !Object.hasOwn(l.places, x.id) && par.get(x.id).c === x.c && par.get(x.id).title === x.titre &&
        ["hors_catalogue", "citation_modifiee", "ancrage_non_verifie", "source_non_preparee"].includes(x.raison) && Array.isArray(x.cles) && x.cles.every(c => cles.has(c)), "fiche sans contour");
      exiger(absentes.size + Object.keys(l.places).length === fiches.size && l.nombres.sans_contour === absentes.size, "couverture des fiches");
    }
    exiger(l.nombres.fiches === a.proposals.length && l.nombres.pages === l.pages.length && l.nombres.propositions === propositions && l.nombres.passages === passages, "nombres");
    return l;
  }
  const empreinte = async o => [...new Uint8Array(await crypto.subtle.digest("SHA-256", o))].map(x => x.toString(16).padStart(2, "0")).join("");
  async function ouvrirLot(octets, m) {
    if (octets.length !== m.taille || (await empreinte(octets)) !== m.sha256) throw new Refus("incomplet", "taille ou empreinte différente");
    let brut; try { brut = await Coffre.degonfler(octets, m.taille_brute); } catch { throw new Refus("invalide", "compression"); }
    exiger(brut.length === m.taille_brute, "taille dépliée");
    let lot; try { lot = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(brut)); } catch { throw new Refus("invalide", "JSON"); }
    return verifierLot(lot, m);
  }

  // ---------- ranger ----------
  // Une seule écriture : les parties du nouveau lot, le retrait des anciens et le nom de la version active passent ensemble, ou rien ne passe.
  async function ranger(lot, plus) {
    const b = await Coffre.ouvrir(), t = b.transaction("lots", "readwrite", { durability: "strict" }), s = t.objectStore("lots");
    const fini = new Promise((oui, non) => { t.oncomplete = oui; t.onabort = t.onerror = () => non(new Refus("stockage", String(t.error || "écriture interrompue"))); });
    try {
      const e = (await Coffre.attendre(s.get("etat"))) || {}, precedent = e.actif && e.actif !== lot.version && e.schema === SCHEMA ? e.actif : e.actif === lot.version ? e.precedent || null : null;
      for (const cle of await Coffre.attendre(s.getAllKeys())) if (cle !== "etat" && !cle.startsWith(`${precedent}/`)) s.delete(cle);
      for (const [nom, v] of Coffre.parties(lot)) s.put(v, `${lot.version}/${nom}`);
      s.put({ ...e, schema: SCHEMA, actif: lot.version, precedent, date: lot.date, ...plus }, "etat");
    } catch (x) { try { t.abort(); } catch {} fini.catch(() => {}); throw x instanceof Refus ? x : new Refus("stockage", String(x)); }
    await fini;
  }
  async function noter(plus) {
    const t = (await Coffre.ouvrir()).transaction("lots", "readwrite"), s = t.objectStore("lots"), e = (await Coffre.attendre(s.get("etat"))) || {};
    s.put({ ...e, ...plus }, "etat");
    await new Promise((oui, non) => { t.oncomplete = oui; t.onabort = () => non(t.error); });
  }

  // ---------- le lot livré avec l'extension : au premier démarrage, après une mise à jour, ou si le coffre est abîmé ----------
  let PRET = null, ENCOURS = null;
  const pret = () => (PRET ||= (async () => {
    const e = await Coffre.etat(), m = await (await fetch(chrome.runtime.getURL("donnees/manifeste.json"))).json();
    const sain = e?.actif && e.schema === SCHEMA && (await Coffre.lire(`${e.actif}/index`)) && (await Coffre.lire(`${e.actif}/miroir`));
    if (sain && (e.embarque === m.version || !(m.date > e.date))) return void (e.embarque !== m.version && (await noter({ embarque: m.version })));
    const { manifeste, octets } = await Coffre.embarque();
    await ranger(await ouvrirLot(octets, verifierManifeste(manifeste)), { source: "extension", embarque: m.version, refusee: null });
  })().catch(e => { PRET = null; throw e; }));

  // ---------- demander à l'Atlas ----------
  // Ni cookie, ni identifiant, ni page d'origine ; pas de renvoi vers une autre adresse. Le navigateur compare lui-même l'ETag (304 si rien n'a changé).
  async function demander(nom, max, delai, cache) {
    let r;
    try { r = await fetch(ICI + nom, { credentials: "omit", referrerPolicy: "no-referrer", redirect: "error", cache, signal: AbortSignal.timeout(delai) }); } catch (e) { throw new Refus("hors_ligne", String(e)); }
    if (!r.ok) throw new Refus("indisponible", `réponse ${r.status}`);
    try { return await Coffre.recevoir(r.body, max); } catch (e) { throw e instanceof RangeError ? new Refus("invalide", "trop long") : new Refus("hors_ligne", String(e)); }
  }
  async function faire(force) {
    await pret().catch(console.warn);
    const e = (await Coffre.etat()) || {}, quand = Date.now();
    if (!force && quand - (e.essai || 0) < HEURE && quand >= e.essai) return;   // démarrage et minuterie coup sur coup
    await noter({ essai: quand });
    let m = null;
    try {
      const brut = await demander("manifeste.json", MAX.manifeste, 2e4, "no-cache");
      let lu; try { lu = JSON.parse(new TextDecoder().decode(brut)); } catch { throw new Refus("invalide", "manifeste illisible"); }
      m = verifierManifeste(lu);
      if (m.version !== e.actif) {
        if (!force && e.refusee?.version === m.version && quand - e.refusee.quand < 24 * HEURE) return;   // déjà refusée aujourd'hui : ne pas la retélécharger
        await ranger(await ouvrirLot(await demander("lot.json.gz", m.taille, 18e4, "no-store"), m), { source: "atlas" });
      }
      await noter({ verifie: quand, erreur: null, refusee: null });
    } catch (x) {
      const code = x instanceof Refus ? x.code : "stockage"; console.warn("Données de l’Atlas :", code, x.message);
      await noter({ erreur: { code, quand }, ...(m && ["invalide", "incomplet"].includes(code) ? { refusee: { version: m.version, quand } } : {}) });
    }
  }
  // Une seule à la fois : la seconde demande attend la première.
  const actualiser = (force = false) => (ENCOURS ||= faire(force).catch(console.warn).finally(() => { ENCOURS = null; chrome.runtime.sendMessage({ quoi: "donnees" }).catch(() => {}); }));
  return { verifierManifeste, verifierLot, ouvrirLot, ranger, pret, actualiser };
})();
