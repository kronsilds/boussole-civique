"use strict";
// ---------- Ancrage en direct : retrouver une citation dans le texte affiché, sans place préparée ----------
// Le texte affiché est une suite de morceaux (nœuds de texte d'une page, lignes d'un PDF). On en tire une chaîne sans espaces ni
// signes invisibles, où chaque lettre garde l'endroit d'où elle vient. La citation y est cherchée telle quelle : une seule fois, ou
// départagée par ce qui l'entoure. Sinon, pas de contour et la raison. Aucune ressemblance n'est mesurée, rien n'est approché.
const Ancrage = (() => {
  // Écritures différentes des mêmes mots : la liste de pages_visibles_2027.SIGNES. NFKC défait les ligatures (« ﬁ » devient « fi »).
  const SIGNES = { "’": "'", "‘": "'", "‐": "-", "‑": "-", "–": "-", "—": "-", "\u00ad": "", "\u200b": "", "\u2060": "", "\ufeff": "" };
  const GRAPPE = /\P{M}\p{M}*|\p{M}+/gsu, BLANC = /\s/, LETTRE = /\p{L}/u, MINUSCULE = /\p{Ll}/u;
  const CONTEXTE = 40;   // lettres comparées de chaque côté
  const PARLANT = 8;     // en dessous, un côté ne départage rien
  const COURTE = 12;     // une citation plus courte n'est crue qu'avec son entourage

  // `de[i]`, `a[i]` : début et fin, dans le texte de départ, du signe d'où vient la lettre i.
  function normaliser(brut) {
    const lettres = [], de = [], a = [], cesures = [];
    let trait = -1;
    const poser = (c, d, f) => {
      if (trait >= 0) { if (BLANC.test(brut[a[trait]] || "") && MINUSCULE.test(c)) cesures.push(trait); trait = -1; }
      if (c === "-" && lettres.length && LETTRE.test(lettres.at(-1))) trait = lettres.length;
      lettres.push(c); de.push(d); a.push(f);
    };
    for (const m of brut.matchAll(GRAPPE)) {
      const g = m[0], d = m.index, f = d + g.length, n = g.length === 1 ? g.charCodeAt(0) : 999;
      if ((n > 32 && n < 127) || (n >= 192 && n < 256)) { poser(g, d, f); continue; }
      for (const c of g.normalize("NFKC")) { const s = SIGNES[c] ?? c; if (s && !BLANC.test(s)) for (let i = 0; i < s.length; i++) poser(s[i], d, f); }
    }
    return { texte: lettres.join(""), de, a, cesures };
  }
  // Un mot coupé en bout de ligne s'écrit « poli-⏎tique » ou « politique » selon qui l'a lu : la même chaîne sans ces traits.
  function sansCesures(n) {
    if (n.sans) return n.sans;
    if (!n.cesures.length) return (n.sans = n);
    const ote = new Set(n.cesures), garde = [...n.de.keys()].filter(i => !ote.has(i));
    return (n.sans = { texte: garde.map(i => n.texte[i]).join(""), de: garde.map(i => n.de[i]), a: garde.map(i => n.a[i]) });
  }

  function indexer(morceaux) {
    const debuts = []; let brut = "";
    for (const t of morceaux) { debuts.push(brut.length); brut += t; }
    return { brut, debuts, norme: normaliser(brut) };
  }
  function occurrences(foin, aiguille, max = 200) {
    const out = [];
    for (let i = foin.indexOf(aiguille); i >= 0 && out.length < max; i = foin.indexOf(aiguille, i + 1)) out.push(i);
    return out;
  }

  // { etat: "unique" | "contexte", voie, de, a } ou { etat: "ambigu" | "modifie" | "absent", n }.
  function chercher(index, { q, av = "", ap = "" }) {
    const cote = { q: normaliser(q), av: normaliser(av), ap: normaliser(ap) };
    let voisinage = false;
    for (const [voie, lire] of [["exacte", n => n], ["cesure", sansCesures]]) {
      const foin = lire(index.norme), mots = lire(cote.q).texte, avant = lire(cote.av).texte.slice(-CONTEXTE), apres = lire(cote.ap).texte.slice(0, CONTEXTE);
      if (!mots) return { etat: "absent", n: 0 };
      const places = occurrences(foin.texte, mots);
      const dit = i => [avant.length >= PARLANT && foin.texte.endsWith(avant, i), apres.length >= PARLANT && foin.texte.startsWith(apres, i + mots.length)];
      const trouve = (i, etat) => ({ etat, voie, n: places.length, de: foin.de[i], a: foin.a[i + mots.length - 1] });
      const cotes = (avant.length >= PARLANT) + (apres.length >= PARLANT);
      if (places.length === 1) {
        if (mots.length >= COURTE || dit(places[0]).includes(true)) return trouve(places[0], "unique");
        return { etat: "ambigu", n: 1, court: true };
      }
      if (places.length) {
        // Les deux côtés d'abord ; à défaut un seul, si aucune autre place n'en a.
        const notes = places.map(i => dit(i).filter(Boolean).length), pleines = places.filter((_, k) => cotes && notes[k] === cotes), une = places.filter((_, k) => notes[k]);
        const choix = pleines.length === 1 ? pleines : une.length === 1 ? une : null;
        return choix ? trouve(choix[0], "contexte") : { etat: "ambigu", n: places.length };
      }
      voisinage ||= [avant, apres].some(c => c.length >= 20 && occurrences(foin.texte, c, 2).length === 1);
    }
    return { etat: voisinage ? "modifie" : "absent", n: 0 };
  }

  // Les morceaux que couvre [de, a[ : rang, et début et fin dans le morceau, sans les blancs des bouts.
  function morceaux({ brut, debuts }, de, a) {
    let i = 0, j = debuts.length;
    while (j - i > 1) { const m = (i + j) >> 1; if (debuts[m] <= de) i = m; else j = m; }
    const out = [];
    for (; i < debuts.length && debuts[i] < a; i++) {
      let d = Math.max(de, debuts[i]), f = Math.min(a, debuts[i + 1] ?? brut.length);
      while (d < f && BLANC.test(brut[d])) d++;
      while (f > d && BLANC.test(brut[f - 1])) f--;
      if (d < f) out.push({ i, de: d - debuts[i], a: f - debuts[i] });
    }
    return out;
  }

  // ---------- page web et texte ----------
  function noeuds(racine, garder) {
    const doc = racine.ownerDocument, marche = doc.createTreeWalker(racine, NodeFilter.SHOW_TEXT), out = [], vus = new Map();
    while (marche.nextNode()) {
      const n = marche.currentNode, e = n.parentElement;
      if (!n.data || /^(script|style|title|noscript|template)$/i.test(e.localName)) continue;
      if (garder && !vus.has(e)) vus.set(e, garder(e));
      if (!garder || vus.get(e)) out.push(n);
    }
    return out;
  }
  const indexNoeuds = l => Object.assign(indexer(l.map(n => n.data)), { noeuds: l });
  // Un intervalle par nœud : un intervalle qui traverse des balises rendrait aussi le cadre entier des éléments qu'il contient.
  function intervalles(index, r) {
    return morceaux(index, r.de, r.a).map(({ i, de, a }) => {
      const n = index.noeuds[i], x = n.ownerDocument.createRange(); x.setStart(n, de); x.setEnd(n, a);
      return x;
    });
  }
  return { normaliser, indexer, chercher, morceaux, noeuds, indexNoeuds, intervalles };
})();
