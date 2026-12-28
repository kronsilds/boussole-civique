"use strict";
// ---------- Le PDF d'origine, dessiné dans le navigateur ----------
// PDF.js (Mozilla, version figée, servi d'ici) lit les octets archivés par tranches et ne reçoit que les pages qu'on approche.
// Ni liens, ni formulaires, ni scripts du document : seulement l'image de la page et ses mots, à sélectionner et à lire à voix haute.
const LecteurPDF = (() => {
  // D'où viennent la bibliothèque et les documents : ce serveur, ou, dans l'extension (web/extension/lecteur.js), son dossier et l'adresse d'origine.
  const S = () => (typeof SOURCES_PDF !== "undefined" ? SOURCES_PDF : { lieu: "/programme/direct/pdfjs-6.5.438/", source: cle => ({ url: `/programme/direct/original/${cle}` }) });
  const GARDES = 3;   // documents tenus ouverts à la fois
  let LIB = null, FIL = null;
  const fil = () => (FIL ||= new Worker(S().lieu + "pdf.worker.min.mjs", { type: "module" }));   // un seul fil de travail pour tous les documents
  const lib = () => (LIB ||= import(S().lieu + "pdf.min.mjs").then(m => ({ ...m, ouvrier: new m.PDFWorker({ port: fil() }) })).catch(e => { LIB = null; throw e; }));
  const OUVERTS = new Map();
  function ouvrir(cle) {
    if (OUVERTS.has(cle)) { const o = OUVERTS.get(cle); OUVERTS.delete(cle); OUVERTS.set(cle, o); return o; }
    fil();   // en même temps que la bibliothèque, pas après
    const o = lib().then(async m => {
      const tache = m.getDocument({ worker: m.ouvrier, ...S().source(cle), rangeChunkSize: 1 << 17, disableStream: true, disableAutoFetch: true,
        wasmUrl: S().lieu + "wasm/", enableXfa: false, stopAtErrors: false, fontExtraProperties: true, verbosity: 0 });
      return { cle, m, pdf: await tache.promise, tache, pages: new Map() };
    });
    OUVERTS.set(cle, o); o.catch(() => OUVERTS.delete(cle));
    if (OUVERTS.size > GARDES) { const [vieux, x] = OUVERTS.entries().next().value; OUVERTS.delete(vieux); x.then(d => d.tache.destroy(), () => {}); }
    return o;
  }
  // Une page : sa taille, ses mots dans l'ordre du fichier, et de quoi la situer.
  async function page(cle, n) {
    const d = await ouvrir(cle);
    if (!d.pages.has(n)) d.pages.set(n, (async () => {
      const p = await d.pdf.getPage(n), contenu = await p.getTextContent(), lignes = contenu.items.filter(x => x.str !== undefined);
      return { n, p, m: d.m, contenu, lignes, vue: p.getViewport({ scale: 1 }), index: Ancrage.indexer(lignes.map(x => x.str + (x.hasEOL ? "\n" : ""))) };
    })());
    return d.pages.get(n);
  }

  // ---------- place des lettres ----------
  // PDF.js donne une place par ligne de mots. Pour couper au bon endroit dans la ligne : la largeur de chaque lettre dans la police du
  // document, puis ce qui reste réparti sur les espaces (texte justifié). La couche de texte, elle, n'a qu'une police de remplacement.
  const NOMS = new Map(("space= zero=0 one=1 two=2 three=3 four=4 five=5 six=6 seven=7 eight=8 nine=9 ellipsis=… quoteright=’ quoteleft=‘ quotesingle=' "
    + "quotedblleft=“ quotedblright=” endash=– emdash=— hyphen=- guillemotleft=« guillemotright=» guilsinglleft=‹ guilsinglright=› bullet=• Euro=€ degree=° oe=œ OE=Œ "
    + "ae=æ AE=Æ comma=, period=. colon=: semicolon=; parenleft=( parenright=) slash=/ percent=% exclam=! question=? ampersand=& plus=+").split(" ").map(x => [x.slice(0, x.indexOf("=")), x.slice(x.indexOf("=") + 1) || " "]));
  function largeurs(police) {
    if (!police) return () => null;
    if (police.lettres) return police.lettres;
    const { widths = [], differences = [], defaultEncoding = [], composite, defaultWidth } = police, par = new Map();
    if (!composite) for (let i = 0; i < 256; i++) {
      const nom = differences[i] || defaultEncoding[i], c = nom ? (nom.length === 1 ? nom : NOMS.get(nom)) || (i > 32 && i < 127 && nom === defaultEncoding[i] ? String.fromCharCode(i) : null) : i > 32 && i < 127 ? String.fromCharCode(i) : null;
      if (c && !par.has(c)) par.set(c, widths[i] ?? defaultWidth);
      if (i === 32 && widths[32]) par.set(" ", widths[32]);
    }
    const MARQUES = /\p{M}/gu;
    return (police.lettres = c => par.get(c) ?? par.get(c.normalize("NFD").replace(MARQUES, "")) ?? null);   // « é » a la largeur de « e »
  }
  const MESURE = document.createElement("canvas").getContext("2d");
  // Avance de chaque caractère d'une ligne, dont la somme est exactement sa largeur.
  function avances(pg, x) {
    if (x.avances) return x.avances;
    let police = null; try { police = pg.p.commonObjs.get(x.fontName); } catch {}
    const lire = largeurs(police), corps = Math.hypot(x.transform[0], x.transform[1]) || x.height, cs = [...x.str];
    MESURE.font = `1000px ${pg.contenu.styles[x.fontName]?.fontFamily || "sans-serif"}`;
    const l = cs.map(c => (lire(c) ?? MESURE.measureText(c).width) / 1000 * corps), somme = l.reduce((a, b) => a + b, 0);
    const reste = x.width - somme, blancs = cs.filter(c => /\s/.test(c)).length;
    const large = blancs && reste > -.5 * blancs * corps * .25 && Math.abs(reste) < blancs * corps * 2;   // sinon l'écart est dans toutes les lettres
    const out = [0]; let t = 0;
    cs.forEach((c, i) => { t += large ? l[i] + (/\s/.test(c) ? reste / blancs : 0) : l[i] * (somme ? x.width / somme : 1); for (let k = 0; k < c.length; k++) out.push(t); });
    return (x.avances = out);
  }
  // Boîtes d'un passage en centièmes de la page, comme celles que préparait programmes_2027.py : une par morceau de ligne.
  function boites(pg, r) {
    const out = [], { width: L, height: H, transform: T } = pg.vue;
    for (const { i, de, a } of Ancrage.morceaux(pg.index, r.de, r.a)) {
      const x = pg.lignes[i], t = pg.m.Util.transform(T, x.transform), s = pg.contenu.styles[x.fontName];
      if (Math.abs(t[1]) > .02 * Math.abs(t[0]) || t[0] <= 0 || s?.vertical) return null;   // texte incliné : pas de contour droit
      const av = avances(pg, x), h = Math.hypot(t[2], t[3]), bas = t[5] - (s?.descent || -.2) * h;
      out.push([(t[4] + av[de]) / L * 100, (bas - h) / H * 100, (t[4] + av[a]) / L * 100, bas / H * 100]);
    }
    return out;
  }

  // ---------- dessin ----------
  const PLAFOND = matchMedia("(max-width: 860px)").matches ? 6e6 : 16e6;   // pixels d'une page : au-delà, un téléphone refuse
  const largeur = (b, pg) => Math.round(Math.min(b.clientWidth * Math.min(devicePixelRatio || 1, 3), Math.sqrt(PLAFOND * pg.vue.width / pg.vue.height)));
  async function peindre(b, pg) {
    b.tache?.cancel();
    const l = largeur(b, pg), vue = pg.p.getViewport({ scale: l / pg.vue.width }), toile = document.createElement("canvas");
    toile.className = "pg-toile"; toile.width = l; toile.height = Math.round(vue.height); toile.setAttribute("aria-hidden", "true");
    const tache = b.tache = pg.p.render({ canvas: toile, viewport: vue, annotationMode: pg.m.AnnotationMode.ENABLE });
    try { await tache.promise; } finally { if (b.tache === tache) b.tache = null; }
    const avant = b.querySelector(".pg-toile");   // l'ancienne reste, étirée, jusqu'à ce que la nette soit prête
    if (avant) avant.replaceWith(toile); else b.prepend(toile);
  }
  function eteindre(b) { const t = b.querySelector(".pg-toile"); if (t) t.width = t.height = 0; b.pg.p.cleanup(); }
  const dessinee = b => !!b.querySelector(".pg-toile")?.width;
  const floue = b => { const t = b.querySelector(".pg-toile"); return !!t && Math.abs(t.width - largeur(b, b.pg)) > 2; };
  const ajuster = b => b.style.setProperty("--total-scale-factor", b.clientWidth / b.pg.vue.width);
  // Les mots, transparents, à leur place : à sélectionner, à chercher (Ctrl+F) et à lire à voix haute.
  async function mots(b, pg) {
    const hote = document.createElement("div"); hote.className = "textLayer pg-mots"; hote.setAttribute("role", "group"); hote.setAttribute("aria-label", `Texte de la page ${pg.n}`);
    ajuster(b);
    await new pg.m.TextLayer({ textContentSource: pg.contenu, container: hote, viewport: pg.vue }).render();
    return hote;
  }
  // Des mots présents dans le fichier mais que la page ne montre pas (masqués, blanc sur blanc) laissent leur place d'une seule couleur.
  function visibles(b) {
    const t = b.querySelector(".pg-toile"), l = 1000, h = Math.round(l * t.height / t.width) || 1, c = document.createElement("canvas"); c.width = l; c.height = h;
    const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(t, 0, 0, l, h);
    const { data } = x.getImageData(0, 0, l, h);
    return ([a, d, e, g]) => {
      let min = 999, max = -1;
      for (let j = Math.max(0, Math.floor(d * h / 100)); j < Math.min(h, g * h / 100); j++) for (let i = Math.max(0, Math.floor(a * l / 100)); i < Math.min(l, e * l / 100); i++) {
        const k = 4 * (j * l + i), v = data[k] + data[k + 1] + data[k + 2]; if (v < min) min = v; if (v > max) max = v;
        if (max - min > 90) return true;
      }
      return false;
    };
  }
  return { ouvrir, page, lib, boites, peindre, eteindre, dessinee, floue, ajuster, mots, visibles };
})();
