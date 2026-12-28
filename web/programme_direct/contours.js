"use strict";
// ---------- Finition des contours (essai « en direct ») ----------
// Le contour part des mêmes lignes que programme_formes.js : il ne déplace aucun passage et ne coupe jamais un mot. Il devient une
// seule forme, aux coins arrondis : les lignes d'un passage se rejoignent, et leurs petits décalages s'effacent là où il n'y a que du
// blanc, c'est-à-dire aux bouts de lignes que la citation occupe en entier. Le début et la fin restent au mot près.
// `?finition=brute` rend le tracé d'origine ; `?finition=voile` est la seconde variante, sans filet au repos (contours.css).
(() => {
  const LUI = typeof CHEZ_LUI !== "undefined";   // dans l'extension, la page est celle d'un candidat : ni son adresse ni ses balises ne sont à nous
  const FINITION = (!LUI && new URLSearchParams(location.search).get("finition")) || "";
  if (!LUI) document.documentElement.dataset.finition = ["voile", "brute"].includes(FINITION) ? FINITION : "filet";
  if (FINITION === "brute") return;
  const { lignes, polygones } = Formes, BLANC_D = 2, BLANC_G = .6, BAIE = 8;   // en hauteurs de ligne

  // Les groupes de lignes qui se suivent dans une même colonne : `suite[i]`, la ligne i prolonge la précédente.
  function suites(ls, saut) {
    return ls.map((b, i) => {
      const a = ls[i - 1]; if (!a) return false;
      const h = Math.min(a[3] - a[1], b[3] - b[1]), vide = b[1] - a[3];
      return vide > -.6 * h && vide <= saut * h && b[1] > a[1];
    });
  }
  // Plusieurs lignes courtes de suite : comblées seulement si le creux est petit. Une seule : toujours, c'est une fin de paragraphe.
  const entre = (g, i, max) => { const v = Math.min(g[i - 1][2], Math.max(...g.slice(i + 1).map(l => l[2]))); return v - g[i][2] <= max ? v : 0; };
  function unir(ls, coule) {
    const suite = suites(ls, coule ? 1.9 : .9), air = coule ? 1.3 : 0, r = ls.map(l => [...l]), liens = [];
    for (let d = 0; d < r.length;) {
      let f = d + 1; while (f < r.length && suite[f]) f++;
      const g = r.slice(d, f), h = g.reduce((s, l) => s + l[3] - l[1], 0) / g.length;
      if (g.length > 1) {
        const droite = Math.max(...g.map(l => l[2])), gauche = Math.min(...g.map(l => l[0]));
        g.forEach((l, i) => {
          const dernier = i === g.length - 1, premier = !i;   // seuls bords où un mot voisin peut suivre ou précéder
          if (droite > l[2] && droite - l[2] <= (dernier ? .15 : BLANC_D) * h) l[2] = droite;
          if (gauche < l[0] && l[0] - gauche <= (premier ? .15 : BLANC_G) * h) l[0] = gauche;
        });
        for (let i = 1; i < g.length - 1; i++) {   // une ligne plus courte que ses deux voisines : une encoche dans le blanc, comblée
          const bord = Math.max(Math.min(g[i - 1][2], g[i + 1][2]), entre(g, i, BAIE * h));
          if (bord > g[i][2]) g[i][2] = bord;
        }
      }
      for (let i = 1; i < g.length; i++) {
        const [a, b] = [g[i - 1], g[i]], y = a[3] = b[1] = (a[3] + b[1]) / 2;
        if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) <= 0) liens.push([Math.min(a[2], b[2]), Math.max(a[0], b[0]), y]);   // fin de ligne, puis début de la suivante
      }
      g[0][1] -= air; g.at(-1)[3] += air;
      d = f;
    }
    return { r, liens, h: r.length ? r.reduce((s, l) => s + l[3] - l[1], 0) / r.length : 0 };
  }
  const n2 = v => Math.round(v * 100) / 100;
  // Chaque coin, saillant ou rentrant, avec un rayon qui tient dans la moitié du plus petit de ses deux côtés.
  function arrondi(p, rayon) {
    const n = p.length, vers = (a, b, r) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [n2(a[0] + (b[0] - a[0]) * r / l), n2(a[1] + (b[1] - a[1]) * r / l)].join(" "); };
    const long = i => Math.hypot(p[(i + 1) % n][0] - p[i % n][0], p[(i + 1) % n][1] - p[i % n][1]), r = p.map((_, i) => Math.min(rayon, long((i + n - 1) % n) / 2, long(i) / 2));
    let d = "M" + vers(p[0], p[1], r[0]);
    for (let i = 1; i <= n; i++) { const k = i % n, v = p[k]; d += "L" + vers(v, p[i - 1], r[k]) + "Q" + v.map(n2).join(" ") + " " + vers(v, p[(k + 1) % n], r[k]); }
    return d + "Z";
  }
  // `coule` : page web ou texte, où une citation se suit sans rien d'autre au milieu. Ses paragraphes se rejoignent alors par-dessus leur
  // espace, et la forme prend un peu plus de place dans l'interligne. Dans un PDF, un intertitre peut être posé là : on ne comble rien.
  Formes.contour = (passages, marge = 1.5, coule = false) => passages.map(p => {
    const { r, liens, h } = unir(lignes(p).map(([a, b, c, d]) => [a - marge, b - marge * .4, c + marge, d + marge * .4]), coule);
    return polygones(r).map(q => arrondi(q, Math.max(2.5, Math.min(9, h * .34)))).join("") + liens.map(([a, b, y]) => `M${n2(a)} ${n2(y)}L${n2(b)} ${n2(y)}`).join("");
  }).join("");
  // Le coin où se pose l'étoile : celui du début, que l'arrondi ne touche plus.
  Formes.coin = d => (d.split("Z", 1)[0].match(/Q([\d.-]+) ([\d.-]+) [^Q]*$/) || [0, 0, 0]).slice(1, 3).map(Number);
})();
