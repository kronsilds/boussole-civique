"use strict";
// ---------- Recherche par le sens ----------
// « Mots » filtre pendant la frappe ; « Sens » envoie la phrase au serveur sur Entrée seulement, qui rend les propositions
// les plus proches (identifiant et score). La carte et la liste se filtrent ensuite comme avec les mots. Le choix n'est
// proposé que si le serveur sait répondre (clé, index) ; sinon la page reste celle de la recherche par mots.
let SENS = null;          // { q, scores: Map(id → score), rang: Map(id → 1, 2…), retraits, faible }
let SENS_ATTENTE = null;  // phrase envoyée, réponse pas encore reçue
let SENS_MESSAGE = "";
let SENS_OUVERTE = false;
const sensActif = () => state.sens && !!SENS && SENS.q === state.search;

// Appelé à chaque rendu : commandes à jour, et recherche lancée si la vue demande une phrase pas encore cherchée (lien partagé).
function syncSens() {
  $("modeRecherche").classList.toggle("hidden", !SENS_OUVERTE && !state.sens);
  $("modeMots").setAttribute("aria-pressed", String(!state.sens));
  $("modeSens").setAttribute("aria-pressed", String(state.sens));
  $("sensBtn").classList.toggle("hidden", !state.sens);
  $("chercherBtn").classList.toggle("choisi", !!state.search);
  $("sensNote").classList.toggle("hidden", !state.sens || sensActif());  // avant l'envoi ; ensuite le bandeau reste bas
  $("search").placeholder = state.sens ? "Une idée, une question…" : "Titre ou citation";
  $("search").setAttribute("aria-label", state.sens ? "Recherche par le sens, validez avec Entrée" : "Chercher des mots dans les titres ou les citations");
  if (!state.sens || !state.search || sensActif()) SENS_ATTENTE = null;
  if (state.sens && state.search && !sensActif() && SENS_ATTENTE !== state.search) chercherSens(state.search);
}
async function chercherSens(q) {
  SENS_ATTENTE = q; SENS_MESSAGE = "";
  mesurerGeste("recherche", "sens");  // pas la recherche relancée par un lien au chargement
  let reponse = null, erreur = "";
  try {
    const r = await fetch("/api/recherche", { method: "POST", headers: { "Content-Type": "application/json", "X-Boussole": "1" }, body: JSON.stringify({ q }) });
    reponse = await r.json().catch(() => null);
    if (!r.ok) { erreur = (reponse && reponse.erreur) || "Recherche par le sens indisponible."; reponse = null; }
  } catch { erreur = "Recherche par le sens injoignable."; }
  if (SENS_ATTENTE !== q) return;  // une autre phrase a été envoyée depuis
  SENS_ATTENTE = null;
  if (!state.sens || state.search !== q) return;
  if (!Array.isArray(reponse?.resultats)) {  // repli : la même phrase, cherchée par les mots
    state.sens = false; SENS = null; SENS_MESSAGE = (erreur || "Réponse indisponible.") + " Recherche par les mots.";
  } else {
    // petit avantage aux propositions qui contiennent aussi les mots tapés (comme au tableau de bord)
    const mots = foldText(q).split(/\s+/).filter(Boolean), par = new Map(D.proposals.map(p => [p.id, p]));
    const trouvees = new Map();  // une reprise compte pour sa fiche de référence, avec le meilleur score
    for (const [id, s] of reponse.resultats) { const p = propositionDe(id); if (p && !(trouvees.get(p.id) >= s)) trouvees.set(p.id, s); }
    const liste = [...trouvees]
      .map(([id, s]) => [id, s + (matchesWords(par.get(id), mots) ? 0.05 : 0)]).sort((a, b) => b[1] - a[1]);
    const retraits = new Set(liste.map(([id]) => par.get(id).c).filter(estRetire));
    SENS = { q, scores: new Map(liste), rang: new Map(liste.map(([id], i) => [id, i + 1])), retraits, faible: reponse.faible };
    state.rows = 200;
    // Le choix de l’onglet et du tri se fait à l’envoi. Une réponse tardive respecte les changements intervenus depuis.
  }
  render();
}
// La réponse porte sur tout le corpus. Les filtres de la vue peuvent en masquer une partie, voire la totalité.
function compteurSens(compteur, visibles) {
  const total = SENS.scores.size, pluriel = total > 1 ? "s" : "";
  if (!total) { compteur.textContent = "Aucune proposition assez proche de ce sujet."; return; }
  if (!visibles) {
    compteur.textContent = `${nbProps(total)} masquée${pluriel} par les filtres · `;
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
  const libelle = SENS.faible ? `trouvée${pluriel}` : `proche${pluriel} du sujet`;
  compteur.textContent = `${nbProps(total)} ${libelle}`
    + (visibles < total ? ` · ${visibles} affichée${visibles > 1 ? "s" : ""}` : "")
    + (SENS.faible ? " · Le lien avec votre recherche peut être indirect." : "");
}
function lancerRecherche() {
  state.search = $("search").value.trim().slice(0, 200); state.rows = 200;
  SENS_MESSAGE = "";
  if (state.list) { state.tab = "props"; state.sort = { key: "prox", dir: 1 }; }
  if (UNE_COLONNE.matches && state.search) feuilleReglages(false);
  render();
}
function choisirModeRecherche(sens) {
  if (state.sens === sens) return;
  state.sens = sens; SENS_MESSAGE = ""; SENS_ATTENTE = null;
  // vers « Sens » : rien ne part avant Entrée ; vers « Mots » : la phrase du champ filtre aussitôt
  state.search = sens ? "" : $("search").value.trim().slice(0, 200);
  render();
  $("search").focus();
}
function initSens() {
  icone($("sensBtn"), "chercher");
  $("sensBtn").setAttribute("aria-label", "Chercher");
  $("sensBtn").title = "Chercher par le sens (Entrée)";
  $("modeMots").addEventListener("click", () => choisirModeRecherche(false));
  $("modeSens").addEventListener("click", () => choisirModeRecherche(true));
  $("sensBtn").addEventListener("click", lancerRecherche);
  $("search").addEventListener("keydown", e => { if (e.key === "Enter" && state.sens) { e.preventDefault(); lancerRecherche(); } });
  fetch("/api/contributions", { cache: "no-store" }).then(r => r.ok ? r.json() : null)
    .then(j => { SENS_OUVERTE = !!(j && j.recherche); if (D) syncSens(); if (j?.programmes) ouvrirProgrammes(); }).catch(() => {});
}
