"use strict";
// ---------- Contour d'une proposition dans un document ----------
// Une proposition, un seul contour : l'union exacte des lignes qui la portent, jamais le rectangle qui les engloberait. Deux
// lignes qui se suivent se rejoignent ; deux passages séparés (colonnes, pages) restent deux morceaux du même tracé.
const Formes = (() => {
  // Lignes d'un même passage : les boîtes voisines d'une même ligne (mots en gras, liens) se réunissent, sans trou.
  function lignes(boites) {
    const out = [];
    for (const [x0, y0, x1, y1] of boites) {
      if (x1 - x0 < .5 || y1 - y0 < .5) continue;
      const a = out.at(-1), h = a && Math.min(a[3] - a[1], y1 - y0);
      if (a && Math.min(a[3], y1) - Math.max(a[1], y0) > .5 * h && x0 >= a[0] - 1 && x0 - a[2] < 2 * h) {
        a[1] = Math.min(a[1], y0); a[2] = Math.max(a[2], x1); a[3] = Math.max(a[3], y1);
      } else out.push([x0, y0, x1, y1]);
    }
    return out;
  }
  // L'interligne entre deux lignes qui se suivent est partagé à mi-hauteur ; un paragraphe ou une colonne plus loin ne l'est pas.
  function rejointes(ls) {
    const r = ls.map(l => [...l]);
    for (let i = 1; i < r.length; i++) {
      const a = r[i - 1], b = r[i], h = Math.min(a[3] - a[1], b[3] - b[1]), vide = b[1] - a[3];
      if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) <= 0 || Math.abs(vide) > .9 * h) continue;
      a[3] = b[1] = (a[3] + b[1]) / 2;
    }
    return r;
  }
  const uniques = v => [...new Set(v.map(x => Math.round(x * 100) / 100))].sort((a, b) => a - b);
  // Bord de l'union : grille des coordonnées, cases pleines, arêtes entre plein et vide, puis chaînage. Aucune approximation.
  function polygones(rects) {
    if (!rects.length) return [];
    const xs = uniques(rects.flatMap(r => [r[0], r[2]])), ys = uniques(rects.flatMap(r => [r[1], r[3]]));
    const plein = (i, j) => i >= 0 && j >= 0 && i < xs.length - 1 && j < ys.length - 1 && cases[j * (xs.length - 1) + i];
    const cases = new Uint8Array((xs.length - 1) * (ys.length - 1));
    for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < xs.length - 1; i++) {
      const x = (xs[i] + xs[i + 1]) / 2, y = (ys[j] + ys[j + 1]) / 2;
      if (rects.some(r => x > r[0] && x < r[2] && y > r[1] && y < r[3])) cases[j * (xs.length - 1) + i] = 1;
    }
    const depuis = new Map(), arete = (a, b, c, d) => { const k = a + "," + b; (depuis.get(k) || depuis.set(k, []).get(k)).push([c, d]); };
    for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < xs.length - 1; i++) if (plein(i, j)) {   // sens horaire
      if (!plein(i, j - 1)) arete(i, j, i + 1, j);
      if (!plein(i + 1, j)) arete(i + 1, j, i + 1, j + 1);
      if (!plein(i, j + 1)) arete(i + 1, j + 1, i, j + 1);
      if (!plein(i - 1, j)) arete(i, j + 1, i, j);
    }
    const out = [];
    while (depuis.size) {
      const [k] = depuis.keys(), pts = [k.split(",").map(Number)];
      for (let ici = k, avant = null; ;) {
        const suites = depuis.get(ici), [a, b] = ici.split(",").map(Number);
        // deux cases qui ne se touchent que par un coin : tourner à droite garde deux contours séparés
        let n = 0;
        if (suites.length > 1 && avant) n = Math.max(0, suites.findIndex(([c, d]) => avant[0] * (d - b) - avant[1] * (c - a) > 0));
        const [suivant] = suites.splice(n, 1);
        if (!suites.length) depuis.delete(ici);
        avant = [Math.sign(suivant[0] - a), Math.sign(suivant[1] - b)];
        ici = suivant.join(",");
        if (ici === k) break;
        pts.push(suivant);
      }
      const n = pts.length;
      out.push(pts.filter(([a, b], i) => {   // un point au milieu d'un côté droit ne sert à rien
        const [c, d] = pts[(i + n - 1) % n], [e, f] = pts[(i + 1) % n];
        return !((a === c && a === e) || (b === d && b === f));
      }).map(([i, j]) => [xs[i], ys[j]]));
    }
    return out;
  }
  // Tracé SVG d'une proposition : `passages`, une liste de boîtes par passage ; `marge`, l'air autour des lettres.
  function contour(passages, marge = 1.5) {
    const rects = passages.flatMap(p => rejointes(lignes(p).map(([a, b, c, d]) => [a - marge, b - marge * .4, c + marge, d + marge * .4])));
    return polygones(rects).map(p => "M" + p.map(q => q.map(v => Math.round(v * 100) / 100).join(" ")).join("L") + "Z").join("");
  }
  return { lignes, rejointes, polygones, contour };
})();
