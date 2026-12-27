"use strict";
// ---------- Ancrage en direct : retrouver une citation dans le texte affiché, sans place préparée ----------
// Le texte affiché est une suite de morceaux (nœuds de texte d'une page, lignes d'un PDF). On en tire une chaîne sans espaces ni
// signes invisibles, où chaque lettre garde l'endroit d'où elle vient. La citation y est cherchée, puis ses mots sont comparés un à
// un : « pas sage » n'est pas « passage », « 3 5 » n'est pas « 35 ». Elle doit n'y figurer qu'une fois, ou être départagée par ce qui
// l'entoure. Sinon, pas de contour et la raison. Aucune ressemblance n'est mesurée, rien n'est approché.
// `egalite` dit ce qui a été vérifié : « identique » (mêmes signes, aux blancs près) ou « typographie » (mêmes lettres et mêmes mots,
// mais une apostrophe, une ligature, un tiret, une coupure de ligne ou une espace posée par une balise s'écrit autrement).
const Ancrage = (() => {
  // Écritures différentes des mêmes mots : la liste de pages_visibles_2027.SIGNES.
  const SIGNES = { "’": "'", "‘": "'", "‐": "-", "‑": "-", "–": "-", "—": "-", "\u00ad": "", "\u200b": "", "\u2060": "", "\ufeff": "" };
  // NFKC défait les ligatures (« ﬁ » devient « fi »), mais ferait aussi de « 10² » un « 102 » : exposants, indices et fractions restent.
  const GARDES = /[\u00aa\u00b2\u00b3\u00b9\u00ba\u00bc-\u00be\u02b0-\u02b8\u02e0-\u02e4\u1d2c-\u1d6a\u1d78\u1d9b-\u1dbf\u2070-\u209c\u2150-\u215f\u2189]/;
  const GRAPPE = /\P{M}\p{M}*|\p{M}+/gsu, BLANC = /\s/, LETTRE = /\p{L}/u, MINUSCULE = /\p{Ll}/u, MOT = /[\p{L}\p{N}\p{M}]/u, CHIFFRE = /\p{N}/u;
  const CONTEXTE = 40;   // lettres comparées de chaque côté
  const PARLANT = 8;     // en dessous, un côté ne départage rien
  const COURTE = 12;     // une citation plus courte n'est crue qu'avec son entourage

  // `de[i]`, `a[i]` : début et fin, dans le texte de départ, du signe d'où vient la lettre i. `blanc[i]` : une espace la précède.
  function normaliser(brut) {
    const lettres = [], de = [], a = [], blanc = [], cesures = [];
    let trait = -1, vide = false;
    const poser = (c, d, f) => {
      if (trait >= 0) { if (vide && MINUSCULE.test(c)) cesures.push(trait); trait = -1; }
      if (c === "-" && !vide && lettres.length && LETTRE.test(lettres.at(-1))) trait = lettres.length;
      lettres.push(c); de.push(d); a.push(f); blanc.push(vide); vide = false;
    };
    for (const m of brut.matchAll(GRAPPE)) {
      const g = m[0], d = m.index, f = d + g.length, n = g.length === 1 ? g.charCodeAt(0) : 999;
      if ((n > 32 && n < 127) || (n >= 192 && n < 256)) { poser(g, d, f); continue; }
      for (const c of g.normalize(GARDES.test(g) ? "NFC" : "NFKC")) {
        const s = SIGNES[c] ?? c;
        if (BLANC.test(s)) vide = true; else for (let i = 0; i < s.length; i++) poser(s[i], d, f);
      }
    }
    return { texte: lettres.join(""), de, a, blanc, cesures };
  }
  // Un mot coupé en bout de ligne s'écrit « poli-⏎tique » ou « politique » selon qui l'a lu : la même chaîne sans ces traits. `libre` :
  // la jointure où il y en avait un, qui ne dit rien de la séparation des mots.
  function sansCesures(n) {
    if (n.sans) return n.sans;
    if (!n.cesures.length) return (n.sans = n);
    const ote = new Set(n.cesures), garde = [...n.de.keys()].filter(i => !ote.has(i));
    return (n.sans = { texte: garde.map(i => n.texte[i]).join(""), de: garde.map(i => n.de[i]), a: garde.map(i => n.a[i]), blanc: garde.map(i => n.blanc[i]),
      libre: new Set(garde.flatMap((i, k) => (ote.has(i - 1) ? [k] : []))) });
  }

  // `coupures[i]` : le morceau i commence un autre bloc que le précédent (autre paragraphe, autre case) ; les mots ne s'y touchent pas.
  function indexer(morceaux, coupures = []) {
    const debuts = []; let brut = "";
    morceaux.forEach((t, i) => { if (coupures[i]) brut += "\n"; debuts.push(brut.length); brut += t; });
    return { brut, debuts, bords: new Set(debuts), norme: normaliser(brut) };
  }
  // Toutes les places, sans plafond : en taire une ferait passer un doublon pour un passage unique.
  function occurrences(foin, aiguille) {
    const out = [];
    for (let i = foin.indexOf(aiguille); i >= 0; i = foin.indexOf(aiguille, i + 1)) out.push(i);
    return out;
  }
  // Entre deux lettres de `n`, la séparation compte-t-elle ? Entre deux lettres ou deux chiffres, et dans « 3,5 » ou « 3-5 ».
  const compte = (t, i) => (MOT.test(t[i - 1]) && MOT.test(t[i])) || (CHIFFRE.test(t[i - 1]) && CHIFFRE.test(t[i + 1] || "")) || (CHIFFRE.test(t[i]) && CHIFFRE.test(t[i - 2] || ""));
  // Les mêmes lettres forment-elles les mêmes mots ? Une seule différence s'explique : la collecte met une espace à chaque balise
  // (« im<b>pôts</b> » est lu « im pôts »), et la page n'en a pas.
  function memesMots(index, foin, place, q) {
    for (let i = 1; i < q.texte.length; i++) {
      const k = place + i;
      if (q.blanc[i] === foin.blanc[k] || !compte(q.texte, i) || q.libre?.has(i) || foin.libre?.has(k)) continue;
      if (!(q.blanc[i] && index.bords.has(foin.de[k]))) return false;
    }
    return true;
  }
  // La citation commence et finit sur un mot entier, sauf si elle coupait déjà un mot dans le texte collecté.
  function bouts(index, foin, place, q, av, ap) {
    const fin = place + q.texte.length, touche = i => i > 0 && i < foin.texte.length && !foin.blanc[i] && !foin.libre?.has(i) && !index.bords.has(foin.de[i]) && compte(foin.texte, i);
    const collee = (texte, i, c) => !!texte && MOT.test(texte.at(i)) && MOT.test(c);
    return (!touche(place) || collee(av, -1, q.texte[0])) && (!touche(fin) || collee(ap, 0, q.texte.at(-1)));
  }
  const uni = t => t.replace(/\s+/g, " ").trim();

  // { etat: "unique" | "contexte", egalite, entourage, de, a, n } ou { etat: "ambigu" | "decoupe" | "modifie" | "absent", n }.
  function chercher(index, { q, av = "", ap = "" }) {
    const cote = { q: normaliser(q), av: normaliser(av), ap: normaliser(ap) }, places = new Map();
    let voisinage = false, decoupe = false, cotes = 0;
    for (const lire of [n => n, sansCesures]) {   // les deux écritures comptent : un doublon coupé en bout de ligne reste un doublon
      const foin = lire(index.norme), mots = lire(cote.q), avant = extrait(lire(cote.av), -CONTEXTE), apres = extrait(lire(cote.ap), CONTEXTE);
      if (!mots.texte) return { etat: "absent", n: 0 };
      cotes = (avant.texte.length >= PARLANT) + (apres.texte.length >= PARLANT);
      for (const i of occurrences(foin.texte, mots.texte)) {
        const de = foin.de[i], a = foin.a[i + mots.texte.length - 1];
        if (places.has(de)) continue;
        if (!memesMots(index, foin, i, mots) || !bouts(index, foin, i, mots, av, ap)) { decoupe = true; continue; }
        const la = i - avant.texte.length, ici = i + mots.texte.length;
        const dit = (avant.texte.length >= PARLANT && la >= 0 && foin.texte.startsWith(avant.texte, la) && memesMots(index, foin, la, avant))
          + (apres.texte.length >= PARLANT && foin.texte.startsWith(apres.texte, ici) && memesMots(index, foin, ici, apres));
        places.set(de, { de, a, dit, egalite: uni(index.brut.slice(de, a)) === uni(q) ? "identique" : "typographie" });
      }
      voisinage ||= [avant, apres].some(c => c.texte.length >= 20 && occurrences(foin.texte, c.texte).length === 1);
    }
    const l = [...places.values()], n = l.length, trouve = (x, etat) => ({ etat, egalite: x.egalite, entourage: !cotes || x.dit > 0, n, de: x.de, a: x.a });
    if (n === 1) return cote.q.texte.length >= COURTE || l[0].dit ? trouve(l[0], "unique") : { etat: "ambigu", n, court: true };
    if (n) {   // les deux côtés d'abord ; à défaut un seul, si aucune autre place n'en a
      const pleines = l.filter(x => cotes && x.dit === cotes), une = l.filter(x => x.dit), choix = pleines.length === 1 ? pleines : une.length === 1 ? une : null;
      return choix ? trouve(choix[0], "contexte") : { etat: "ambigu", n };
    }
    return { etat: decoupe ? "decoupe" : voisinage ? "modifie" : "absent", n: 0 };
  }
  function extrait(n, k) {
    const d = k < 0 ? Math.max(0, n.texte.length + k) : 0, f = k < 0 ? n.texte.length : k;
    return { texte: n.texte.slice(d, f), blanc: n.blanc.slice(d, f), libre: n.libre && new Set([...n.libre].map(i => i - d)) };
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
  // Deux nœuds de blocs différents, ou séparés par un retour à la ligne, ne forment pas un seul mot, même sans espace entre eux.
  function indexNoeuds(l) {
    const blocs = new Map(), bloc = e => {
      if (!blocs.has(e)) { const d = e.ownerDocument.defaultView.getComputedStyle(e).display; blocs.set(e, e.parentElement && /^(inline|contents)$/.test(d) ? bloc(e.parentElement) : e); }
      return blocs.get(e);
    };
    const saut = (a, b) => { const r = a.ownerDocument.createRange(); r.setStartAfter(a); r.setEndBefore(b); return !!r.cloneContents().querySelector("br,hr"); };
    return Object.assign(indexer(l.map(n => n.data), l.map((n, i) => i > 0 && (bloc(n.parentElement) !== bloc(l[i - 1].parentElement) || saut(l[i - 1], n)))), { noeuds: l });
  }
  // Un intervalle par nœud : un intervalle qui traverse des balises rendrait aussi le cadre entier des éléments qu'il contient.
  function intervalles(index, r) {
    return morceaux(index, r.de, r.a).map(({ i, de, a }) => {
      const n = index.noeuds[i], x = n.ownerDocument.createRange(); x.setStart(n, de); x.setEnd(n, a);
      return x;
    });
  }
  return { normaliser, indexer, chercher, morceaux, noeuds, indexNoeuds, intervalles };
})();
