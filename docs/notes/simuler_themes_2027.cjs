// Depuis la racine du dépôt : node docs/notes/simuler_themes_2027.cjs
// Actualise seulement les données de l'étude, jamais l'export ni le classement.
const fs = require("node:fs"), vm = require("node:vm");
const data = JSON.parse(fs.readFileSync("donnees/donnees_interface_2027.json", "utf8"));
// Utiliser directement le calcul de la constellation, avec ses réglages initiaux.
const contexte = vm.createContext({
  document: { addEventListener() {} }, location: { search: "" }, URLSearchParams,
  matchMedia: () => ({ matches: false }), data
});
for (const f of ["etat", "donnees", "rendu"]) {
  vm.runInContext(fs.readFileSync("web/constellation/" + f + ".js", "utf8"), contexte, {filename: f});
}
const resultat = vm.runInContext(`
  D = data;
  CANDS = new Map(D.candidates.map(c => [c.id, c]));
  for (const c of CANDS.values()) if (estRetire(c.id)) state.hiddenCands.add(c.id);
  buildAxes(D.schema);
  if (state.x !== "eco" || state.y !== "culturel" || !state.weighted || state.stat !== "robust")
    throw Error("Les paramètres par défaut ont changé. Revoir la méthode de l’étude.");
  const sujets = new Map(D.sous_themes.map(s => [s.id, s]));
  const destination = p => sujets.get(p.st)?.t ?? p.t;
  const calcul = ps => {
    const groupes = buildStars(ps);
    return {
      bulles: Object.fromEntries(groupes.map(s => [s.key, [s.n, s.sx?.c, s.sy?.c, s.sx?.n, s.sy?.n]])),
      etoiles: Object.fromEntries(centres(groupes).map(e => [e.c, [null, e.x, e.y]]))
    };
  };
  const ps = visibleProps();
  const candidats = new Set(ps.map(p => p.c));
  const compter = liste => [liste.length, liste.filter(p => p.t !== destination(p)).length, liste.filter(p => !p.st).length];
  ({
    date: D.meta.genere_le, total: compter(D.proposals), visible: compter(ps),
    candidats: Object.fromEntries(D.candidates.filter(c => candidats.has(c.id)).map(c => [c.id, c.name])),
    themes: Object.fromEntries(D.themes.map(t => [t.id, t.label])),
    sujets: Object.fromEntries(D.sous_themes.map(s => [s.id, [s.label, s.t, s.page]])),
    avant: calcul(ps), apres: calcul(ps.map(p => ({...p, t:destination(p)}))),
    lignes: ps.map(p => [p.c, p.t, p.st, destination(p), p.id, p.t !== destination(p) || !p.st ? p.title : null])
  })
`, contexte);
const fichier = __dirname + "/etude_themes_sujets_2027.html";
const page = fs.readFileSync(fichier, "utf8");
const source = /(<script id="donnees" type="application\/json">)[\s\S]*?(<\/script>)/;
if (!source.test(page)) throw Error("Bloc de données absent");
const json = JSON.stringify(resultat).replaceAll("<", "\\u003c");
fs.writeFileSync(fichier, page.replace(source, (_, debut, fin) => debut + json + fin));
