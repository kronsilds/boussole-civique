// Tableaux des documents dans la fiche d'une proposition (export : `tableaux`, et `tb` sur la proposition). Le document a des
// lignes, des colonnes et une unité ; le texte collecté les aplatissait en une suite de nombres. Tout est écrit en texte : aucune
// valeur n'est calculée, et rien du document n'est lu comme du HTML.
const REPERE_TABLEAU = "\ufffc";   // sa place dans le passage (p.ctx)
const tableauDe = ref => (ref && D.tableaux || {})[ref?.t];
const tableauxDe = (p, ...roles) => (p.tb || []).filter(x => roles.includes(x.r) && tableauDe(x));
const estValeur = t => t != null && t.length < 16 && /^[\s(+−–~≈-]*\d/.test(t);

// Le tableau, avec les lignes citées marquées. `partiel` : seules elles se voient tant que le passage est replié.
function tableauEl(ref, partiel = false) {
  const t = tableauDe(ref), cites = new Set(ref.l || []), fig = creer("figure", "tab" + (partiel ? " tab-partiel" : ""));
  const id = `tab-${ref.t}-${ref.r}`, titre = creer("figcaption");
  titre.id = id;
  titre.append(creer("b", "", t.titre ? maskText(t.titre) : "Tableau du document"));
  const mentions = [t.sous && maskText(t.sous), t.u !== t.h[0] && t.u, t.image && "titre lu sur l’image de la page", t.suite && "suite du tableau de la page précédente"].filter(Boolean);
  if (mentions.length) titre.append(creer("span", "", mentions.join(" · ")));
  const cadre = creer("div", "tab-cadre"), table = creer("table");
  table.setAttribute("aria-labelledby", id);
  const g = t.hg?.length || Math.max(0, ...t.r.map(x => x.g?.length || 0));
  if (t.h.length) {
    const tr = creer("tr");
    for (const h of [...(t.hg || Array(g).fill("")), ...t.h]) {
      const th = creer(h ? "th" : "td", "", maskText(h)); if (h) th.scope = "col"; tr.append(th);
    }
    const n = t.r[0]?.c.length || 0;
    [...tr.children].slice(-n).forEach((th, j) => { if (n && t.r.filter(x => estValeur(x.c[j])).length > t.r.length / 2) th.classList.add("val"); });
    const tete = creer("thead"); tete.append(tr); table.append(tete);
  }
  const corps = creer("tbody");
  for (const x of t.r) {
    const tr = creer("tr", [x.k === "total" || x.k === "sous_total" ? "total" : "", cites.has(x.i) ? "citee" : cites.size ? "autre" : ""].filter(Boolean).join(" "));
    for (let j = 0; j < g; j++) tr.append(creer("td", "", maskText(x.g?.[j] || "")));
    const th = creer("th", ""); th.scope = "row";
    if (x.n) { th.style.paddingLeft = `${8 + 12 * Math.min(x.n, 3)}px`; th.append(creer("span", "sr", "dont : ")); }
    if (cites.has(x.i)) th.append(creer("span", "sr", "Ligne citée : "));
    th.append(maskText(x.l) || (x.k === "sous_total" ? "Sous-total" : ""));
    tr.append(th);
    for (const c of x.c) {
      const td = creer("td", estValeur(c) ? "val" : "", c == null ? "" : maskText(c));
      if (c == null) td.setAttribute("aria-label", "même case que la précédente");
      tr.append(td);
    }
    corps.append(tr);
  }
  const suite = creer("p", "tab-note tab-suite", "Le tableau continue vers la droite."); suite.hidden = true;
  table.append(corps); cadre.append(table); fig.append(titre, suite, cadre);
  // Trop large pour la colonne : il défile seul, au clavier aussi, et le dit : une année cachée tromperait. Le cadre n'est un
  // arrêt de tabulation que dans ce cas.
  new ResizeObserver(() => {
    const deborde = cadre.scrollWidth > cadre.clientWidth + 1;
    if (deborde === cadre.hasAttribute("tabindex")) return;
    suite.hidden = !deborde;
    if (deborde) { cadre.tabIndex = 0; cadre.setAttribute("role", "region"); cadre.setAttribute("aria-labelledby", id); }
    else for (const a of ["tabindex", "role", "aria-labelledby"]) cadre.removeAttribute(a);
  }).observe(cadre);
  for (const n of t.notes || []) fig.append(creer("p", "tab-note", maskText(n)));
  return fig;
}

// Un côté du passage : le texte, et chaque tableau à sa place exacte. `refs` : ceux de ce côté, dans l'ordre.
function passageEls(texte, refs) {
  const suite = [...refs], sortie = [];
  texte.split(REPERE_TABLEAU).forEach((bout, i) => {
    if (i) { const ref = suite.shift(); if (ref) { const f = tableauEl(ref); f.classList.add("ctx"); sortie.push(f); } }
    if (bout.trim()) sortie.push(creer("span", "ctx", maskText(bout.trim())), " ");
  });
  return sortie;
}
const texteDesTableaux = p => (p.tb || []).map(x => (tableauDe(x)?.r || []).map(l => l.l).join(" ")).join(" ");

// Citation prise dans un tableau : ses lignes, à la place de la suite de nombres ; le texte brut reste à lire, déplié.
function citationTableau(p, ref) {
  const t = tableauDe(ref), n = (ref.l || []).length, f = tableauEl(ref, n > 0 && n < t.r.length);
  f.classList.add("cit");
  if (n && n < t.r.length) f.append(creer("p", "tab-note tab-replie", `${n} ligne${n > 1 ? "s" : ""} sur ${t.r.length}.`));
  const brut = creer("p", "tab-note tab-brut", "Texte brut du document : "); brut.append(creer("q", "", maskText(p.quote.trim())));
  f.append(brut);
  return f;
}
