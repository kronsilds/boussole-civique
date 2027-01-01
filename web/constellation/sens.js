
"use strict";
// Une validation fixe la requête. Seule cette action peut autoriser un complément externe.
let SENS = null, SENS_ATTENTE = null, SENS_MESSAGE = "";
let SENS_OUVERTE = null;
const sensActif = () => state.sens && !!SENS && SENS.q === state.search;

function annulerComplement() {
  SENS_ATTENTE?.abort();
  SENS_ATTENTE = null;
  state.sens = false;
  SENS = null;
  SENS_MESSAGE = "";
}

function syncSens() {
  $("chercherBtn").classList.toggle("choisi", !!state.search);
  $("sensNote").classList.toggle("hidden", SENS_OUVERTE === false || !!state.search || !document.activeElement?.closest(".recherche-ligne"));
  if (!state.sens || !sensActif()) annulerComplement();
  else if (SENS.masque !== state.masked) classerRecherche();
}

// Les résultats contenant tous les mots passent devant les rapprochements, même hors index.
// Le masquage change le texte visible : recalculer la partie locale sans renvoyer la phrase.
function classerRecherche() {
  const mots = searchWords(), scores = new Map(), retraits = new Set();
  let ajouts = 0;
  for (const p of D.proposals) {
    if (matchesWords(p, mots)) scores.set(p.id, 1 + (SENS.proches.get(p.id) || 0));
    else if (SENS.proches.has(p.id)) { scores.set(p.id, SENS.proches.get(p.id)); ajouts++; }
    if (scores.has(p.id) && estRetire(p.c)) retraits.add(p.c);
  }
  const liste = [...scores].sort((a, b) => b[1] - a[1]);
  Object.assign(SENS, { scores, retraits, ajouts, masque: state.masked, rang: new Map(liste.map(([id], i) => [id, i + 1])) });
}

function validerRecherche(texte) {
  annulerComplement();
  const q = texte.trim().slice(0, 200);
  state.search = $("search").value = q;
  state.rows = 200;
  if (!q) return;
  const mots = searchWords();
  // Un mot bien représenté suffit. Compter dans le périmètre actuellement consulté.
  const completer = SENS_OUVERTE !== false && q.length >= 3 && (mots.length > 1 || visibleProps().length < 5);
  mesurerGeste("recherche", completer ? "sens" : "mots");
  if (!completer) return;
  state.sens = true;
  SENS = { q, proches: new Map(), faible: false };
  classerRecherche();
  chercherSens(q);
}

async function chercherSens(q) {
  const demande = new AbortController();
  SENS_ATTENTE = demande;
  try {
    await DISPONIBILITE;
    if (demande.signal.aborted) return;
    if (SENS_OUVERTE) {
      const r = await fetch("/api/recherche", { method: "POST", signal: demande.signal,
        headers: { "Content-Type": "application/json", "X-Boussole": "1" }, body: JSON.stringify({ q }) });
      const reponse = await r.json();
      if (!r.ok || !Array.isArray(reponse?.resultats)) throw new Error();
      if (demande.signal.aborted) return;
      const proches = new Map();
      for (const [id, score] of reponse.resultats) {
        const p = propositionDe(id);
        if (p && Number.isFinite(score) && !(proches.get(p.id) >= score)) proches.set(p.id, score);
      }
      SENS.proches = proches;
      SENS.faible = !!reponse.faible && proches.size > 0;
      classerRecherche();
    }
  } catch {
    if (demande.signal.aborted) return;
    SENS_MESSAGE = "Recherche élargie indisponible. Résultats par mots uniquement.";
  }
  if (demande !== SENS_ATTENTE) return;
  SENS_ATTENTE = null;
  render();
}

// La réponse porte sur tout le corpus. Les filtres de la vue peuvent en masquer une partie, voire la totalité.
function compteurSens(compteur, visibles) {
  const note = SENS_MESSAGE ? SENS_MESSAGE + " " : "";
  const total = SENS.scores.size, pluriel = total > 1 ? "s" : "";
  if (!total) { compteur.textContent = note + "Aucune proposition trouvée."; return; }
  if (!visibles) {
    compteur.textContent = note + `${nbProps(total)} masquée${pluriel} par les filtres · `;
    compteur.append(bouton(SENS.retraits.size ? "Tout afficher, retraits compris" : "Tout afficher", () => {
      poserCands([]);
      for (const id of SENS.retraits) state.hiddenCands.delete(id);
      poserThemes([]);
      state.scope = $("scope").value = "all";
      choisirSujets([]);  // redessine la vue avec la même réponse, sans nouvel appel au serveur
    }));
    return;
  }
  // Le meilleur score mesure la proximité avec la formulation, pas la présence du sujet dans les programmes.
  const libelle = SENS.faible || SENS.ajouts < total ? `trouvée${pluriel}` : `proche${pluriel} du sujet`;
  compteur.textContent = note + `${nbProps(total)} ${libelle}`
    + (visibles < total ? ` · ${visibles} affichée${visibles > 1 ? "s" : ""}` : "")
    + (SENS.faible && SENS.ajouts ? " · Le lien avec votre recherche peut être indirect." : "");
}
function lancerRecherche() {
  validerRecherche($("search").value);
  if (state.list) { state.tab = "props"; state.sort = sensActif() ? { key: "prox", dir: 1 } : { key: "imp", dir: -1 }; }
  if (UNE_COLONNE.matches && state.search) feuilleReglages(false);
  render();
}
let DISPONIBILITE;
function initSens() {
  icone($("sensBtn"), "chercher");
  $("sensBtn").setAttribute("aria-label", "Chercher");
  $("sensBtn").title = "Chercher (Entrée)";
  $("sensBtn").addEventListener("click", lancerRecherche);
  $("search").addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.isComposing && !e.repeat) { e.preventDefault(); lancerRecherche(); }
  });
  const ligne = $("search").closest(".recherche-ligne");
  ligne.addEventListener("focusin", () => {
    if (SENS_OUVERTE !== false) $("sensNote").classList.remove("hidden");
  });
  ligne.addEventListener("focusout", e => {
    if (!ligne.contains(e.relatedTarget)) $("sensNote").classList.add("hidden");
  });
  $("search").addEventListener("input", e => {
    if (state.search && e.target.value.trim() !== state.search) {
      annulerComplement();
      state.search = "";
      render();
    }
  });
  DISPONIBILITE = fetch("/api/contributions", { cache: "no-store" }).then(r => r.ok ? r.json() : null)
    .catch(() => null).then(j => {
      SENS_OUVERTE = !!j?.recherche;
      if (D) syncSens();
      if (j?.programmes) ouvrirProgrammes();
    });
}