"use strict";
// ---------- Choisir des candidats, des thèmes, des sujets : une seule façon ----------
// Rien de choisi : tous. Un clic choisit, un second clic retire ; Ctrl + clic : lui seul. Deux ou trois candidats choisis,
// d'où qu'ils le soient (panneau, adresse, page de sujet, accueil), prennent les couleurs de comparaison.
let ORDRE = [];  // ordre des clics : les couleurs de comparaison ne changent pas quand on repasse de quatre à trois
const couleurPropre = id => teinte(CANDS.get(state.masked ? MASK[id].teinte : id));
const basculer = (ids, id, seul) => seul ? [id] : ids.includes(id) ? ids.filter(x => x !== id) : [...ids, id];
const seCompare = ids => ids.length === 2 || ids.length === 3;
const candsParDefaut = () => state.hiddenCands.size === DEPART.hiddenCands.size && [...DEPART.hiddenCands].every(id => state.hiddenCands.has(id));
function choisisCands() {
  const ids = state.colorMode === "compare" && state.compare.length ? state.compare
    : candsParDefaut() ? [] : [...CANDS.keys()].filter(id => !state.hiddenCands.has(id));
  return [...ORDRE.filter(id => ids.includes(id)), ...ids.filter(id => !ORDRE.includes(id))];
}
// gris : les autres candidats en lice restent visibles, en gris (seulement en comparaison).
function poserCands(ids, gris = state.colorMode === "compare" && autresEnGris()) {
  ORDRE = ids;
  const compare = seCompare(ids);
  state.colorMode = compare ? "compare" : "party";
  state.compare = compare ? [...ids] : [];
  state.hiddenCands = !ids.length ? new Set(DEPART.hiddenCands)
    : new Set((compare && gris ? [...DEPART.hiddenCands] : [...CANDS.keys()]).filter(id => !ids.includes(id)));
  if (state.selected?.cand && state.hiddenCands.has(state.selected.cand)) state.selected = null;
}
const choisisThemes = () => state.hiddenThemes.size ? [...THEMES.keys()].filter(id => !state.hiddenThemes.has(id)) : [];
function poserThemes(ids) { state.hiddenThemes = new Set(ids.length ? [...THEMES.keys()].filter(id => !ids.includes(id)) : []); }
// Avant chaque rendu : une adresse ou un geste peut laisser « personne » (donc tous), ou deux candidats sans leurs couleurs.
// Pas pendant la visite, qui montre et cache elle-même.
function normaliserChoix() {
  if (VISITE) return;
  if (state.hiddenThemes.size === THEMES.size) state.hiddenThemes = new Set();
  if (state.hiddenCands.size === CANDS.size) state.hiddenCands = new Set(DEPART.hiddenCands);
  const ids = choisisCands(), compare = state.colorMode === "compare";
  if (seCompare(ids) ? !compare || state.compare.length !== ids.length : compare) poserCands(ids, false);
  // un sujet dont le thème vient d'être masqué sort de la sélection
  const restes = state.sujets.filter(id => !state.hiddenThemes.has(sujets().get(id).t));
  if (restes.length !== state.sujets.length) { state.sujets = restes; if (!restes.length) reprendreAxes(); }
}

// ---------- les puces des listes ----------
// Nombres calculés avec les AUTRES filtres : on relâche celui de la liste qu'on compte.
function compterSans(filtre, cle, options) {
  const garde = state[filtre]; state[filtre] = new Set();
  const m = new Map();
  try { for (const p of visibleProps(options)) m.set(p[cle], (m.get(p[cle]) || 0) + 1); } finally { state[filtre] = garde; }
  return m;
}
function compte(chip, n) {
  const s = document.createElement("span"); s.className = "n"; s.textContent = (n || 0).toLocaleString("fr-FR"); chip.append(s);
}
const consigne = (n, tous, suite = "") => n ? `${n} choisi${n > 1 ? "s" : ""}. Un second clic retire.` : `Rien de choisi : ${tous}. Un clic choisit.${suite}`;

// Au-dessus de la carte et des rangées : qui est choisi, d'où qu'on l'ait choisi.
function bandeauChoix(c) {
  const ids = choisisCands();
  if (!ids.length) return null;
  const box = creer("span", "cmp-bandeau");
  box.append(creer("b", "", seCompare(ids) ? "Comparaison" : "Candidats choisis"));
  for (const id of ids) {
    const puce = creer("span", "chip"), sw = creer("span", "sw");
    const x = bouton("×", () => { poserCands(choisisCands().filter(k => k !== id)); render(); }, "cmp-retirer");
    sw.style.background = candColor(id);
    x.title = `Retirer ${candName(id)}`; x.setAttribute("aria-label", x.title);
    puce.append(sw, creer("span", "", candShort(id)), x); hoverable(puce, { c: id }); box.append(puce);
  }
  box.append(bouton("+ Ajouter", () => { if (CHOIX !== "cands") ouvrirChoix("cands"); }));
  if (state.colorMode === "compare") {
    const gris = autresEnGris(), g = bouton("Les autres en gris", () => { poserCands(choisisCands(), !gris); render(); }, "sj-chip");
    g.setAttribute("aria-pressed", String(gris)); box.append(g);
  }
  box.append(bouton("Tout afficher", () => { poserCands([]); render(); }));
  c.append(box);
  return box;
}
