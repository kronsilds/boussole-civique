"use strict";
// ---------- Vue en liste ----------
function renderList(stars, props) {
  $("tabStars").setAttribute("aria-pressed", String(state.tab === "stars"));
  $("tabProps").setAttribute("aria-pressed", String(state.tab === "props"));
  const table = $("table"); table.replaceChildren(); table.dataset.lot = "c t e";
  let cols, rows;
  if (state.tab === "stars") {
    cols = [["cand", "Candidat"], ["theme", "Thème"], ["n", "Propositions", 1], ["mx", uiOf(state.x).title, 1], ["my", uiOf(state.y).title, 1], ["halo", uiOf(state.halo).title, 1]];
    rows = stars.map(s => ({ c: s.c, t: s.t, item: "e:" + s.key, key: s.key, cand: candName(s.c), theme: themeFull(s.t), n: s.n, mx: s.sx && s.sx.c,
      my: s.sy && s.sy.c, halo: s.halo, open: () => montrerFiche({ star: s.key }) }));
  } else {
    cols = [["cand", "Candidat"], ["theme", "Thème"], ["title", "Proposition"], ["vx", uiOf(state.x).title, 1], ["vy", uiOf(state.y).title, 1], ["imp", "Importance", 1], ["prec", "Précision"]];
    // rang de proximité parmi les propositions affichées (candidats ou thèmes masqués : pas de numéros sautés)
    const rangs = new Map(sensActif() ? props.map(p => p.id).sort((a, b) => SENS.rang.get(a) - SENS.rang.get(b)).map((id, i) => [id, i + 1]) : []);
    rows = props.map(p => ({ c: p.c, t: p.t, st: p.st, item: "p:" + p.id, key: p.id, cand: candName(p.c), theme: themeFull(p.t), title: maskText(p.title), vx: AXES[state.x].get(p), vy: AXES[state.y].get(p),
      imp: importance(p), prec: lab(p.prec), prox: rangs.get(p.id), open: () => goToProp({ key: p.c + "|" + p.t }, p) }));
  }
  if (state.tab === "props" && sensActif()) cols.unshift(["prox", "Proximité", 1]);  // rang : 1 = le plus proche du sujet
  const [key, dir] = cols.some(c => c[0] === state.sort.key) ? [state.sort.key, state.sort.dir] : [cols.some(c => c[0] === "imp") ? "imp" : "n", -1];
  if (key !== state.sort.key && !(state.sens && SENS_ATTENTE)) state.sort = { key, dir };
  rows.sort((a, b) => { const va = a[key], vb = b[key]; if (va == null) return 1; if (vb == null) return -1; return (va > vb ? 1 : va < vb ? -1 : 0) * dir; });
  const thead = document.createElement("thead"), tr = document.createElement("tr");
  for (const [k, label] of cols) {
    const th = document.createElement("th"); th.scope = "col";
    if (k === key) th.setAttribute("aria-sort", dir > 0 ? "ascending" : "descending");
    const b = document.createElement("button"); b.textContent = label + (k === key ? (dir > 0 ? " ▲" : " ▼") : "");
    b.addEventListener("click", () => { state.sort = { key: k, dir: k === key ? -dir : k === "prox" ? 1 : -1 }; render(); });
    th.append(b); tr.append(th);
  }
  thead.append(tr); table.append(thead);
  const axisOfCol = { mx: state.x, vx: state.x, my: state.y, vy: state.y, halo: state.halo, imp: "importance" };
  const tbody = document.createElement("tbody");
  const cible = state.tab === "props" ? state.selected?.prop : state.selected?.star;
  const index = cible ? rows.findIndex(r => r.key === cible) : -1;
  const visibles = rows.slice(0, state.rows);
  // Rappeler la sélection hors page avec son vrai rang, sans décaler la tranche triée.
  if (index >= state.rows) visibles.unshift(rows[index]);
  for (const r of visibles) {
    const row = document.createElement("tr"); row.className = "clickable"; row.tabIndex = 0; row.dataset.key = r.key;
    designe(row, r.item, "c:" + r.c, "t:" + r.t, `e:${r.c}|${r.t}`, r.st && "s:" + r.st);
    for (const [k, label, num] of cols) {
      const td = document.createElement("td"); const v = r[k];
      if (num) {
        td.className = "num";
        const ak = axisOfCol[k];
        td.textContent = v == null ? "—" : k === "n" || k === "prox" || (k === "halo" && state.halo === "n") ? String(v) : `${qual(ak, v)} · ${fmtAxis(ak, v)}`;
      } else td.textContent = v == null ? "—" : v;
      td.dataset.label = label; td.dataset.col = k;
      if (k === "cand") {
        td.prepend(etoileEl(r.c)); designe(td, "c:" + r.c);
        if (index >= state.rows && r.key === cible) td.prepend(creer("small", "rang-selection", `Sélection · rang ${nbFr(index + 1)}`));
      }
      if (k === "theme") { td.prepend(pictoEl(r.t)); designe(td, "t:" + r.t); }
      row.append(td);
    }
    row.addEventListener("click", r.open);
    row.addEventListener("keydown", e => { if (e.key === "Enter") r.open(); });
    tbody.append(row);
  }
  table.append(tbody);
  const cap = document.createElement("caption"); cap.className = "sr"; cap.textContent = state.tab === "stars" ? "Pastilles candidat × thème" : "Propositions"; table.prepend(cap);
  $("more").classList.toggle("hidden", rows.length <= state.rows);
  $("more").textContent = rows.length > state.rows ? `Afficher la suite (${nbFr(rows.length - state.rows)} restantes)` : "Afficher la suite";
}
function marquerListe() {
  const cle = state.tab === "stars" ? state.selected?.star : state.selected?.prop;
  const table = $("table");
  let lignes = [...table.querySelectorAll("tr[data-key]")];
  const rappel = table.querySelector(".rang-selection")?.closest("tr");
  if ((rappel && rappel.dataset.key !== cle) || (cle && !lignes.some(l => l.dataset.key === cle))) {
    renderList(LAST_STARS, visibleProps());
    lignes = table.querySelectorAll("tr[data-key]");
  }
  for (const ligne of lignes) ligne.classList.toggle("sel", ligne.dataset.key === cle);
}
function syncView() {
  const b = $("viewToggle"); b.setAttribute("aria-pressed", String(state.list));
  icone(b, state.list ? "constellation" : "liste"); b.title = state.list ? "Vue en liste (active) : cliquer pour revenir à la constellation" : "Vue en liste";
}
// ---------- Pages : avertissement, méthode, sources, contribuer (adresse #page) ----------
const PAGES = ["avertissement", "methode", "coulisses", "journal", "sources", "contribuer", "mentions"];
const TYPES_DOC = { programme: "Programme", thematic: "Document thématique", entretien: "Entretien", discours: "Discours",
  communique: "Communiqué", tribune: "Tribune", video_transcription: "Transcription vidéo", autre: "Autre" };
const ETATS_DOC = { error: "inaccessible", unsupported: "non lisible (vidéo sans transcription)", pending: "en attente" };
const escHtml = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nbFr = n => Number(n).toLocaleString("fr-FR");
// une date partielle (« 2026-10 », « 2026 ») reste partielle : aucun jour inventé
const dateFr = s => {
  if (/^\d{4}$/.test(s || "")) return s;
  const mois = /^\d{4}-\d\d$/.test(s || ""), d = s ? new Date(mois ? s + "-01T12:00:00" : s.length === 10 ? s + "T12:00:00" : s) : null;
  return d && !isNaN(d) ? d.toLocaleDateString("fr-FR", { ...(mois ? {} : { day: "numeric" }), month: "long", year: "numeric" }) : "";
};
const cleNom = c => foldText((c.last_name || c.name || c.id).replace(/^(de|d’|d')\s+/i, ""));  // tri par nom de famille
const TITRE_SITE = document.title;
let DEFILEMENT_VUE = 0;
const ancrePage = () => location.hash.slice(1).split("?")[0];
function pageCourante() {
  const h = ancrePage();
  if (PAGES.includes(h)) return h;
  return $(h)?.closest("article.page")?.id.slice(5) || null;
}
// Chaque chapitre garde son adresse, notamment les annexes et la méthode des rapprochements.
function initPages() {
  const plus = document.querySelector(".nav-plus");
  plus.addEventListener("click", () => plus.setAttribute("aria-expanded", String(plus.getAttribute("aria-expanded") !== "true")));
  document.querySelector(".pagenav").addEventListener("click", e => {
    if (e.target.closest("a")) plus.setAttribute("aria-expanded", "false");
  });
  for (const page of PAGES) {
    const article = $("page-" + page), titre = $("h-" + page);
    const tete = creer("div", "page-tete"), retour = creer("a", "page-retour");
    retour.href = "#"; retour.title = "Revenir à la constellation"; retour.setAttribute("aria-label", retour.title);
    icone(retour, "constellation"); retour.append(creer("span", "", "Constellation"));
    titre.before(tete); tete.append(retour, titre);
    const rubriques = article.querySelectorAll(":scope > h3");
    if (rubriques.length < 5) continue;
    const choix = creer("select");
    choix.setAttribute("aria-label", "Aller à une rubrique de la page"); choix.append(new Option("Sommaire", ""));
    rubriques.forEach((h, i) => {
      if (!h.id) h.id = `${page}-${i + 1}`;
      h.tabIndex = -1;
      choix.append(new Option(h.textContent, h.id));
    });
    // Le sommaire indique la rubrique en cours, y compris après un défilement manuel.
    let attente = 0;
    window.addEventListener("scroll", () => {
      if (article.classList.contains("hidden") || attente) return;
      attente = requestAnimationFrame(() => {
        attente = 0;
        const haut = tete.getBoundingClientRect().bottom + 16;
        const ici = [...rubriques].filter(h => h.getBoundingClientRect().top <= haut).at(-1);
        choix.value = ici?.id || ""; choix.title = ici?.textContent || "Sommaire";
      });
    }, { passive: true });
    choix.addEventListener("change", () => {
      if (!choix.value) { location.hash = page; window.scrollTo(0, 0); return; }
      const id = choix.value;
      if (ancrePage() === id) montrerRubrique();
      else location.hash = id;
    });
    tete.append(choix);
  }
}
function montrerRubrique() {
  const cible = $(ancrePage());
  if (!cible?.matches("article.page > h3")) return;
  cible.scrollIntoView({ block: "start" }); cible.focus({ preventScroll: true });
}

function route() {
  const page = pageCourante(), avant = document.body.classList.contains("on-page");
  const changement = page && $("page-" + page).classList.contains("hidden");
  if (page && !avant) DEFILEMENT_VUE = window.scrollY;
  document.body.classList.toggle("on-page", !!page);
  for (const p of PAGES) $("page-" + p).classList.toggle("hidden", p !== page);
  document.title = page ? `${$("h-" + page).textContent} · ${TITRE_SITE}` : TITRE_SITE;
  document.querySelectorAll("header a[data-page]").forEach(a => {
    if ((a.dataset.page || null) === page) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  hideTip();
  if (page) {
    if (D) { feuilleReglages(false); fermerChoixAxe(false); if (CHOIX) fermerChoix(false); }
    if (changement) remplirPage(page);
    $("page-" + page).focus({ preventScroll: true });
    if (ancrePage() === page) window.scrollTo(0, 0);
    else montrerRubrique();
  } else if (avant && D) requestAnimationFrame(() => {
    render();  // le graphique était masqué : le redessiner à sa taille
    window.scrollTo(0, DEFILEMENT_VUE);
  });
}
function remplirPage(page) {
  statsPages();
  if (page === "methode") comparaisonChes();
  if (page === "coulisses") coulisses();
  if (page === "journal") renderJournal();
  if (page === "sources") renderSources();
  if (page === "contribuer") initContrib();
  for (const table of $("page-" + page).querySelectorAll(".tablewrap table:not(#srcTable)")) libellerCellules(table);
}
function libellerCellules(table) {
  const titres = [...table.querySelectorAll("thead th")].map(th => th.textContent);
  if (!titres.length) return;
  table.classList.add("adaptable");
  for (const ligne of table.querySelectorAll("tbody tr"))
    [...ligne.cells].forEach((td, i) => { if (td.colSpan === 1) td.dataset.label = titres[i] || ""; });
}

// Le badge et les validations sont comptés séparément. D’autres statuts existent.
function motValidees(props) {
  const v = props.filter(p => p.lec && p.lec.val).length, n = nbFr(props.length);
  const r = props.filter(p => resumeRelu(p) && !(p.lec && p.lec.val)).length;   // le texte du résumé seulement
  return (v ? `une validation humaine est enregistrée pour ${nbFr(v)} des ${n} propositions publiées` : `aucune validation humaine${r ? " des positions" : ""} n’est enregistrée pour les ${n} propositions publiées`)
    + ", dans leur version actuelle" + (r ? ` (le texte de ${nbFr(r)} résumé${r > 1 ? "s" : ""} a été validé par une personne)` : "");
}
// Résumés écrits par une campagne (p.ds) : ce que disent l'Avertissement, la Méthode et les Coulisses. Rien s'il n'y en a pas.
function motCampagne(props) {
  const n = props.filter(p => p.ds === "campagne").length;
  return n ? `Pour ${nbFr(n)} proposition${n > 1 ? "s" : ""}, le résumé est celui de la campagne, écrit pour sa page consacrée à la mesure : la fiche le signale.` : "";
}
function statsPages() {
  if (!D) return;
  const props = D.proposals, n = props.length;
  const nonRelues = props.filter(ditNonRelue).length;
  const pct = x => Math.round(100 * x / Math.max(n, 1)) + " %";
  const parCand = new Map();
  for (const p of props) parCand.set(p.c, (parCand.get(p.c) || 0) + 1);
  const volumes = [...parCand.values()];
  const modeles = k => Object.keys((D.meta.modeles || {})[k] || {}).join(", ");
  const docs = D.sources ? new Set(D.sources.filter(s => s.ext > 0).map(s => s.id)).size
    : new Set(props.map(p => (p.url || p.src || "").split("#")[0])).size;
  const textes = {
    relecture: `Aujourd’hui, ${motValidees(props)} ; ${nbFr(nonRelues)} (${pct(nonRelues)}) portent la mention « ${STATUTS.non_relue[0]} ».`,
    relecture2: `${motValidees(props)} ; ${pct(nonRelues)} portent la mention « ${STATUTS.non_relue[0]} ».`,
    campagne: motCampagne(props),
    maj: D.meta.genere_le ? `données mises à jour le ${dateFr(D.meta.genere_le)}.` : "la date de mise à jour n’est pas connue.",
    volumes: volumes.length ? `selon le candidat, de ${nbFr(Math.min(...volumes))} à ${nbFr(Math.max(...volumes))} propositions publiées.` : "",
    "modele-extraction": modeles("extraction") || "non renseigné",
    "modele-notation": modeles("notation") || "non renseigné",
    lecteurs: (D.meta.lecture || {}).m ? enListe(D.meta.lecture.m) : "non renseignés",
    arbitre: (D.meta.lecture || {}).arb || "non renseigné",
  };
  document.querySelectorAll("[data-stat]").forEach(el => { if (textes[el.dataset.stat]) el.textContent = textes[el.dataset.stat]; });
  $("methodFigs").innerHTML = [[nbFr(n), "propositions publiées"], [nbFr(parCand.size), "candidats, retraits inclus"],
    [nbFr(docs), "documents sources"], [pct(nonRelues), `avec le badge « ${STATUTS.non_relue[0]} »`]]
    .map(([v, l]) => `<div class="fig"><b>${escHtml(v)}</b><span>${escHtml(l)}</span></div>`).join("");
}

// Référence extérieure : Chapel Hill Expert Survey 2024 (CHES_2024_final_v2.csv, partis français, moyennes des experts).
// lrgen, lrecon, galtan, immigrate_policy, environment : de 0 à 10 ; eu_position : de 1 à 7. Parti du candidat à la date
// de l'enquête ; les candidats sans parti dans l'enquête n'y figurent pas.
const CHES = {
  roussel: ["PCF", 1.7, 1.3, 3.5, 3.1, 3.1, 4.3], melenchon: ["FI", 0.8, 0.9, 1.8, 1.5, 3.0, 3.3],
  tondelier: ["LE/EELV", 2.3, 2.3, 1.7, 1.6, 6.2, 2.0], glucksmann: ["PS", 3.5, 3.4, 2.7, 3.2, 6.3, 3.3],
  attal: ["RE", 6.3, 6.2, 4.1, 5.7, 6.3, 5.7], philippe: ["Horizons", 6.6, 6.8, 5.3, 6.0, 6.4, 6.3],
  retailleau: ["LR", 7.7, 7.8, 7.2, 8.4, 5.3, 7.3], "le-pen": ["RN", 8.8, 6.0, 8.4, 9.5, 2.2, 8.0],
  zemmour: ["REC", 9.7, 8.3, 9.1, 9.7, 1.6, 7.8],
};
// [axe d'ici, colonne de CHES, libellé de l'enquête, sens : -1 si l'échelle de l'enquête va dans l'autre sens]
const CHES_AXES = [["ideologie", 1, "gauche – droite général (0 à 10)", 1], ["eco", 2, "gauche – droite économique (0 à 10)", 1],
  ["culturel", 3, "libertaire – autoritaire, « GAL-TAN » (0 à 10)", 1], ["ouverture", 4, "politique d’immigration (0 ouverte, 10 restrictive)", 1],
  ["sov", 5, "intégration européenne (1 contre, 7 pour)", -1], ["ecolo", 6, "environnement (0 protection, 10 croissance)", -1]];
function rangsDe(v) { const o = v.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]), r = []; o.forEach(([, i], k) => { r[i] = k; }); return r; }
function correlation(x, y) {
  const n = x.length, mx = x.reduce((a, b) => a + b, 0) / n, my = y.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0, syy = 0;
  for (let i = 0; i < n; i++) { sxy += (x[i] - mx) * (y[i] - my); sxx += (x[i] - mx) ** 2; syy += (y[i] - my) ** 2; }
  return sxx && syy ? sxy / Math.sqrt(sxx * syy) : null;
}
function chesLignes() {
  const parCand = new Map();
  for (const s of buildStars(D.proposals)) { if (!parCand.has(s.c)) parCand.set(s.c, []); parCand.get(s.c).push(s); }
  const lignes = CHES_AXES.map(([key, col, lib, sens]) => {
    const pts = [];
    for (const [c, ref] of Object.entries(CHES)) {
      const ss = parCand.get(c);
      if (!ss || fiabilite(ss, key) < SEUIL_FRAGILE) continue;   // position fragile : pas comparée
      const v = centreOf(ss, key);
      if (v != null) pts.push({ c, v, ref: ref[col] });
    }
    const r = pts.length >= 5 ? correlation(rangsDe(pts.map(p => p.v)), rangsDe(pts.map(p => sens * p.ref))) : null;
    return { key, lib, pts: pts.sort((a, b) => a.v - b.v), r };
  });
  return lignes;
}
function comparaisonChes() {
  const box = $("chesBox");
  if (!box || !D) return;
  const lignes = chesLignes();
  const fr = x => x.toFixed(2).replace(".", ",").replace("-", "−");
  const signe = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(Math.round(v));
  let html = `<table class="data"><thead><tr><th style="padding:6px 8px">Axe d’ici</th><th style="padding:6px 8px">Dimension de l’enquête</th>`
    + `<th style="padding:6px 8px">Candidats comparés</th><th style="padding:6px 8px">Accord des classements (de −1 à 1)</th></tr></thead><tbody>`;
  for (const l of lignes) html += `<tr><td>${escHtml(uiOf(l.key).title)}</td><td>${escHtml(l.lib)}</td><td class="num">${l.pts.length}</td>`
    + `<td class="num">${l.r == null ? "trop peu de candidats" : fr(l.r)}</td></tr>`;
  html += "</tbody></table>";
  if (state.masked) html += `<p class="muted">Le détail par candidat est masqué en mode noms masqués.</p>`;
  else {
    html += `<details><summary>Détail par candidat</summary>`;
    for (const l of lignes) if (l.pts.length) html += `<p><b>${escHtml(uiOf(l.key).title)}</b> (centre ici ; position du parti dans l’enquête) : `
      + l.pts.map(p => `${escHtml(candShort(p.c))} ${signe(p.v)} ; ${escHtml(CHES[p.c][0])} ${String(p.ref).replace(".", ",")}`).join(" · ") + `</p>`;
    html += `</details>`;
  }
  box.className = ""; box.innerHTML = html;
}

// ---------- Page « Coulisses » : chiffres recalculés depuis l'export, annexes (questionnaire et forces exportés) ----------
const LEVIER_COURT = { declaration_ou_symbole: "Déclaration ou symbole", information_ou_evaluation: "Information, évaluation",
  organisation_institutionnelle: "Organisation des institutions", incitation: "Incitation", depense_ou_service: "Dépense, service public",
  prelevement: "Impôt, taxe, cotisation", obligation_ou_interdiction: "Obligation, interdiction", controle_prix_ou_revenus: "Contrôle des prix ou des revenus",
  sanction_ou_controle: "Sanction, contrôle", suppression_ou_allegement: "Suppression, allègement", propriete_publique: "Propriété publique",
  transfert_au_prive: "Transfert au privé" };
const pctFr = (x, n) => n ? `${Math.round(100 * x / n)} %` : "—";
const decFr = x => String(x).replace(".", ",");
let COULISSES_ANNEXES = false;
function coulisses() {
  if (!D) return;
  const M = D.meta || {}, P = D.proposals, n = P.length, L = M.lecture || {}, F = M.formules_q2 || {};
  const cands = new Set(P.map(p => p.c)).size;
  const docs = D.sources ? new Set(D.sources.filter(x => x.ext > 0).map(x => x.id)).size : null;
  const deux = P.filter(p => { const m = lectureDe(p).m; return p.lec && m && m.length > 1; });
  const arb = deux.filter(p => p.lec.arb), accord = deux.length - arb.length, nVote = arb.filter(p => p.lec.vote).length;
  const sig = deux.filter(p => p.lec.sig && p.lec.sig.length);
  const destinations = deux.filter(p => p.lec.destination_arbitree != null);
  const destArbitrees = destinations.filter(p => p.lec.destination_arbitree).length;
  for (const el of document.querySelectorAll("[data-vote]")) el.hidden = !nVote;
  for (const el of document.querySelectorAll("[data-vote-mixte]")) el.hidden = !nVote || nVote === arb.length;
  const motifs = {}, sigQ = {};
  for (const p of arb) for (const k of p.lec.lit || []) motifs[k] = (motifs[k] || 0) + 1;
  for (const p of sig) for (const k of p.lec.sig) sigQ[k] = (sigQ[k] || 0) + 1;
  const nonRelues = P.filter(ditNonRelue).length;
  const meth = M.methodes || {}, v5 = meth["essai-q2-v5"] || 0;
  const recent = Object.entries(meth).filter(([k]) => k !== "essai-q2-v5").reduce((a, [, v]) => a + v, 0);
  for (const el of document.querySelectorAll("[data-grille-mixte]")) el.hidden = !recent || !v5;
  const Qn = M.questionnaire_q2 || {}, nCond = Object.keys(Qn.conditions || {}).length, nQ = Object.keys(Qn.questions || {}).length;
  const parCand = new Map(); for (const p of P) parCand.set(p.c, (parCand.get(p.c) || 0) + 1);
  const volumes = [...parCand.values()], ext = Object.keys((M.modeles || {}).extraction || {});
  const ches = chesLignes().find(l => l.key === "ideologie");
  const fr2 = x => x.toFixed(2).replace(".", ",").replace("-", "−");
  const pe = F.poids_eco || {}, dA = F.degre_ampleur || {}, dF = F.degre_force || {}, dec = F.declaration || {}, po = F.portee || {};
  // propositions sans axe, par thème (thèmes d'au moins 100 propositions), et écologie lue avec un effet sur les revenus
  const nSans = P.filter(sansAxe).length, parTheme = new Map();
  for (const p of P) { const t = parTheme.get(p.t) || [0, 0]; t[0]++; if (sansAxe(p)) t[1]++; parTheme.set(p.t, t); }
  const themesSans = [...parTheme].filter(([, [m]]) => m >= 100).sort((a, b) => b[1][1] / b[1][0] - a[1][1] / a[1][0]).slice(0, 4);
  const ecoProt = P.filter(p => p.v.ecolo != null && p.v.ecolo > 10), cov = [...couvertures().values()];
  const nEco = cov.reduce((a, f) => a + f.eco, 0), nProg = cov.reduce((a, f) => a + f.prog, 0), nCharge = cov.reduce((a, f) => a + f.charge, 0);
  // positions qui valent exactement 0 (réponse du milieu : aucun effet ou effets qui se compensent), par axe
  const zParAxe = new Map(); let nZero = 0, nPos = 0;
  for (const p of P) for (const k of AXES_POSITION) {
    const x = p.v[k]; if (x == null) continue;
    const t = zParAxe.get(k) || [0, 0]; t[0]++; nPos++; if (x === 0) { t[1]++; nZero++; } zParAxe.set(k, t);
  }
  const zAxes = [...zParAxe].filter(([, [m, z]]) => m >= 100 && z).sort((a, b) => b[1][1] / b[1][0] - a[1][1] / a[1][0]).slice(0, 2);
  // axe des libertés : positions côté ordre (> 10) venues de propositions hors du thème sécurité
  const socOrdre = P.filter(p => p.v.soc != null && p.v.soc > 10), socHors = socOrdre.filter(p => p.t !== "securite").length;
  // axes à sens unique : part des positions dans le sens dominant et dans l'autre (hors zone neutre −10 à +10)
  const sensUnique = Object.entries(SENS_UNIQUE).filter(([k]) => AXES[k]).map(([k, s]) => {
    const v = P.map(p => p.v[k]).filter(x => x != null);
    return { k, n: v.length, dom: v.filter(x => s * x > 10).length, opp: v.filter(x => s * x < -10).length, pole: uiOf(k).poles[s > 0 ? 1 : 0] };
  }).filter(x => x.n);
  const textes = {
    maj: M.genere_le ? `données du ${dateFr(M.genere_le)}` : "date de mise à jour inconnue",
    resume1: `La constellation place ${nbFr(n)} propositions de ${cands} candidats à l’élection présidentielle de 2027${docs ? `, tirées de ${nbFr(docs)} documents publics,` : ""} sur des axes politiques.`,
    resume2: deux.length ? `Sur la lecture principale, les deux modèles donnent les mêmes réponses décisives pour ${pctFr(accord, deux.length)} des propositions ; l’arbitre tranche les autres.` : "",
    corpus: docs ? `Le corpus compte ${nbFr(docs)} documents qui ont fourni au moins une proposition, pour ${cands} candidats (liste complète dans la page Sources).` : "",
    campagne: motCampagne(P),
    extraction: ext.length ? `Un modèle de langage (${ext.join(", ")})` : "",
    volumes: volumes.length ? `Selon le candidat, de ${nbFr(Math.min(...volumes))} à ${nbFr(Math.max(...volumes))} propositions sont publiées.` : "",
    questionnaire: nQ ? `Il compte ${nCond} conditions (oui ou non) et ${nQ} questions à choix.` : "",
    lecteurs: L.m ? `Deux « modèles de décision », ${enListe(L.m)}, lisent chaque proposition.` : "",
    arbitre: L.arb ? `L’arbitre (${L.arb})` : "",
    nvote: arb.length ? `${nbFr(nVote)} propositions, ${pctFr(nVote, arb.length)} des arbitrées` : "",
    nlitige: arb.length ? `${nbFr(arb.length - nVote)} propositions` : "",
    sens: pe.eco_depense != null ? `Économie = ${decFr(pe.eco_depense)} × budget public + ${decFr(pe.eco_marche)} × règles et propriété + ${decFr(pe.eco_transfert)} × qui gagne et qui paie, ramené entre −1 et +1, et laissé vide si les trois réponses sont au milieu : qui gagne pèse plus que la taille de l’État. Libertés et ordre = ${decFr(F.poids_soc)} × autorité + ${decFr(F.poids_soc)} × libertés ; quand la mesure protège contre une discrimination, seul son effet sur les libertés compte.` : "",
    force: dF.notable != null ? `Un changement notable la porte à ${decFr(dF.notable)} au moins, une rupture à ${decFr(dF.rupture)}. Une simple déclaration vaut ${decFr(dec.ajustement)}, ${decFr(dec.notable)} ou ${decFr(dec.rupture)} selon le degré, jamais 1.` : "",
    ampleur: dA.notable != null ? `${decFr(F.ampleur_min)} + ${decFr(Math.round((1 - F.ampleur_min) * 100) / 100)} × degré. Le degré vaut ${decFr(dA.ajustement)} pour un ajustement, ${decFr(dA.notable)} pour un changement notable, ${decFr(dA.rupture)} pour une rupture. En économie et en écologie, il est moyenné avec le public touché (${decFr(po.individuelle)} pour quelques acteurs, ${decFr(po.ciblee)} pour un groupe délimité, ${decFr(po.large)} pour une grande catégorie ou tout le monde). Une mesure, même minime, garde donc au moins ${decFr(F.ampleur_min)} de sa force.` : "",
    ches: ches && ches.r != null ? `Le classement des candidats est comparé à celui que des politistes donnent à leurs partis dans le Chapel Hill Expert Survey 2024. Sur le gauche – droite, l’accord des classements vaut aujourd’hui ${fr2(ches.r)} pour ${ches.pts.length} candidats (1 : même ordre ; 0 : aucun rapport ; avec si peu de candidats, un accord sous 0,7 environ pourrait être dû au hasard).` : "",
    methodes: v5 ? `${nbFr(v5)} propositions sur ${nbFr(n)} ont été lues avant la dernière réécriture de quatre groupes de questions (degré de changement, public touché, ménages et classes de revenu, libertés et autorité) ; ${nbFr(recent)} seulement l’ont été avec la nouvelle rédaction, qui fait mieux sur le degré de changement dans l’échantillon relu à la main.` : "",
    sansaxe: `${pctFr(nSans, n)} des propositions (${nbFr(nSans)} sur ${nbFr(n)}) n’ont de position sur aucun axe${themesSans.length ? `, surtout en ${themesSans.map(([t, [m, x]]) => `${themeName(t).toLowerCase()} (${pctFr(x, m)})`).join(", ")}` : ""}. La plupart sont des déclarations sans dispositif, ou portent sur l’organisation de l’administration et les procédures. D’autres touchent un sujet qu’aucun axe ne mesure (le territoire, les moyens de la police), ou ont été écartées à tort par une condition : sur 60 d’entre elles tirées au hasard et relues à la main, 5 auraient dû recevoir une position. La fiche d’un candidat donne sa part de propositions sans position.`,
    ecorev: sansRevenus() ? "Nous ne le disons pas pour l’instant : l’effet des mesures sur les revenus des ménages sera lu plus tard, avec une question plus simple." : ecoProt.length ? `${nbFr(nEco)} propositions seulement, sur ${nbFr(ecoProt.length)} qui protègent l’environnement, ont un effet lu sur les revenus des ménages : ${nbFr(nProg)} vont plutôt vers les ménages modestes, ${nbFr(nCharge)} sont à la charge des ménages sans épargner les modestes. C’est trop peu pour comparer les candidats ; la fiche d’un candidat l’indique à partir de ${ECO_REV_MIN} cas, avec un avertissement.` : "",
    zeros: nPos ? `${pctFr(nZero, nPos)} des positions calculées (${nbFr(nZero)} sur ${nbFr(nPos)}) valent exactement 0${zAxes.length ? `, davantage sur ${zAxes.map(([k, [m, z]]) => `l’axe ${uiOf(k).title.toLowerCase()} (${pctFr(z, m)})`).join(" et ")}` : ""}. Sur l’axe économie, une proposition dont les trois aspects sont au milieu n’a pas de position du tout.` : "",
    socmix: socOrdre.length ? `${pctFr(socHors, socOrdre.length)} des positions côté ordre (${nbFr(socHors)} sur ${nbFr(socOrdre.length)}) viennent de propositions hors du thème sécurité.` : "",
    sensunique: sensUnique.length ? `En chiffres : ${sensUnique.map(x => `${uiOf(x.k).title.toLowerCase()}, ${pctFr(x.dom, x.n)} des positions dans le sens « ${x.pole.toLowerCase()} » et ${pctFr(x.opp, x.n)} dans l’autre`).join(" ; ")} (le reste est neutre).` : "",
    relecture: `${motValidees(P).replace(/^./, c => c.toUpperCase())} ; ${nbFr(nonRelues)} portent la mention « ${STATUTS.non_relue[0]} ».`,
    modeles: [ext.length ? `extraction : ${ext.join(", ")}` : "", L.m ? `lecture : ${enListe(L.m)}` : "", L.arb ? `arbitrage : ${L.arb}` : ""].filter(Boolean).join(" ; "),
  };
  document.querySelectorAll("#page-coulisses [data-cl]").forEach(el => { if (textes[el.dataset.cl]) el.textContent = textes[el.dataset.cl]; });
  $("clFigs").innerHTML = [[nbFr(n), "propositions publiées"], [nbFr(cands), "candidats"], ...(docs ? [[nbFr(docs), "documents sources"]] : []),
    [pctFr(accord, deux.length), "d’accord sur la lecture principale"], [pctFr(arb.length, deux.length), "tranchées par l’arbitre"]]
    .map(([v, l]) => `<div class="fig"><b>${escHtml(v)}</b><span>${escHtml(l)}</span></div>`).join("");
  $("clMotifs").innerHTML = Object.keys(F.motifs_arbitrage || {}).map(k =>
    `<li><b>${escHtml(nomQuestion(k))}</b> : ${escHtml(F.motifs_arbitrage[k])}.</li>`).join("");
  // 3.4 : lecture du corpus actuel
  const ligne = (lib, x, tot) => `<tr><td>${lib}</td><td class="num">${nbFr(x)}</td><td class="num">${tot ? pctFr(x, tot) : ""}</td></tr>`;
  let h = `<table class="data"><thead><tr><th>Propositions</th><th class="num">Nombre</th><th class="num">Part</th></tr></thead><tbody>`
    + ligne("lues par les deux modèles", deux.length, 0)
    + ligne("mêmes réponses décisives : publiées sans arbitrage", accord, deux.length)
    + ligne("réponses différentes : tranchées par l’arbitre", arb.length, deux.length)
    + ligne(`<span class="cl-retrait">dont relues en entier par l’arbitre, puis vote</span>`, nVote, deux.length)
    + ligne(`<span class="cl-retrait">dont seuls litiges tranchés par l’arbitre</span>`, arb.length - nVote, deux.length)
    + Object.entries(motifs).sort((a, b) => b[1] - a[1]).map(([k, v]) => ligne(`<span class="cl-retrait">dont une différence sur ${escHtml(nomQuestion(k))}</span>`, v, deux.length)).join("")
    + ligne("avec au moins une question signalée après arbitrage", sig.length, deux.length)
    + (destinations.length ? ligne("lecture complémentaire de la destination de l’argent", destinations.length, deux.length)
      + ligne("dont arbitrées séparément", destArbitrees, destinations.length) : "")
    + `</tbody></table>`;
  const top = Object.entries(sigQ).sort((a, b) => b[1] - a[1]).slice(0, 5);
  h += `<p class="muted">Une proposition peut être arbitrée pour plusieurs raisons à la fois.${top.length ? ` Questions le plus souvent signalées : ${top.map(([k, v]) => `${escHtml(nomQuestion(k))} (${nbFr(v)})`).join(", ")}.` : ""}</p>`;
  const box = $("clLecture"); box.className = ""; box.innerHTML = h;
  // § 5 : rangs sur le gauche – droite selon les poids (candidats en lice, toutes les propositions publiées)
  if (AXES.ideologie) {
    const sensi = sensibiliteIdeo(buildStars(P.filter(p => !estRetire(p.c))));
    const lignes = [...sensi].filter(([, v]) => v.defaut).sort((a, b) => a[1].defaut.rang - b[1].defaut.rang);
    const ecarts = lignes.map(([, v]) => { const r = Object.values(v).filter(x => !x.fragile).map(x => x.rang); return r.length > 1 ? Math.max(...r) - Math.min(...r) : 0; });
    let t = `<div class="tablewrap"><table class="data"><thead><tr><th>Candidat</th>${LECTURES_IDEO.map(([, nom]) => `<th class="num">${escHtml(nom)}</th>`).join("")}</tr></thead><tbody>`;
    for (const [c, v] of lignes)
      t += `<tr><td>${escHtml(candName(c))}</td>${LECTURES_IDEO.map(([k]) => `<td class="num">${v[k] ? `${v[k].fragile ? `<i class="muted" title="Repose sur peu de propositions">${v[k].rang}*</i>` : v[k].rang} <span class="muted">(${escHtml(fmt(v[k].x))})</span>` : "—"}</td>`).join("")}</tr>`;
    t += `</tbody></table></div>`;
    if (ecarts.length) t += `<p class="muted">Selon la lecture, le rang d’un candidat change de ${(ecarts.reduce((a, b) => a + b, 0) / ecarts.length).toFixed(1).replace(".", ",")} places en moyenne, ${Math.max(...ecarts)} au plus. Entre parenthèses : la position, de −100 à +100. Astérisque : la lecture repose sur peu de propositions (fiabilité sous ${Math.round(100 * SEUIL_FRAGILE)} %) et n’est pas comptée dans ces écarts.</p>`;
    const sb = $("clSensibilite"); sb.className = ""; sb.innerHTML = t;
  }
  relectureAleatoire(M.relecture_aleatoire);
  profilCorpus();
  if (COULISSES_ANNEXES) return;
  COULISSES_ANNEXES = true;
  // Annexe A : questionnaire complet
  const cond = c => (Array.isArray(c) ? c : c ? [c] : []).join(" ou ");
  let a = `<details class="cl-q"><summary>Conditions (${nCond})</summary>`;
  for (const [k, c] of Object.entries(Qn.conditions || {}))
    a += `<div class="cl-item"><p><code>${escHtml(k)}</code> ${escHtml(c.question)}</p><ul><li><b>Oui</b> : ${escHtml(c.oui)}</li><li><b>Non</b> : ${escHtml(c.non)}</li></ul></div>`;
  a += `</details>`;
  for (const [k, q] of Object.entries({ ...Qn.questions, ...Qn.complements })) {
    a += `<details class="cl-q"><summary>${escHtml(q.libelle)} <span class="muted">· <code>${escHtml(k)}</code>${q.condition ? ` · condition : ${escHtml(cond(q.condition))}` : ""}</span></summary>`
      + `<p>${escHtml(q.question)}</p><ul>${Object.entries(q.options || {}).map(([o, t]) => `<li><code>${escHtml(o)}</code> ${escHtml(t)}</li>`).join("")}</ul></details>`;
  }
  const qa = $("clQuestionnaire"); qa.className = ""; qa.innerHTML = nQ ? a : "Questionnaire absent des données.";
  // Annexe B : forces
  const axes = Object.keys(F.forces || {}), leviers = axes.length ? Object.keys(F.forces[axes[0]]) : [];
  let b = `<div class="tablewrap"><table class="data"><thead><tr><th>Moyen d’action</th>${axes.map(x => `<th class="num">${escHtml(uiOf(x).title || x)}</th>`).join("")}</tr></thead><tbody>`;
  for (const l of leviers) b += `<tr><td>${escHtml(LEVIER_COURT[l] || l)}</td>${axes.map(x => `<td class="num">${decFr(F.forces[x][l])}</td>`).join("")}</tr>`;
  b += `</tbody></table></div>`;
  const fb = $("clForces"); fb.className = ""; fb.innerHTML = axes.length ? b : "Forces absentes des données.";
}

// § 3.5 : réponses descriptives de la v8, sur tout le corpus. Rien tant qu’aucune proposition n’en a.
function profilCorpus() {
  const box = $("clProfil"), P = profils();
  box.hidden = !P.lus;
  if (!P.lus) return;
  const table = (titre, lignes) => lignes.length ? `<div class="tablewrap"><table class="data"><thead><tr><th>${escHtml(titre)}</th><th class="num">Propositions</th></tr></thead><tbody>`
    + lignes.map(([lib, v]) => `<tr><td>${escHtml(lib)}</td><td class="num">${escHtml(v)}</td></tr>`).join("") + `</tbody></table></div>` : "";
  const simple = (titre, libelles, compte) => table(titre, Object.entries(libelles).filter(([k]) => compte[k]).map(([k, lib]) => [lib, nbFr(compte[k])]));
  let h = Object.entries(PROFILS).map(([k, [titre, libelles]]) =>
    table(titre, Object.entries(libelles).filter(([c]) => P.tous[k][c]).map(([c, lib]) => [lib, detailProfil(k, c, P.tous[k][c])]))).join("");
  h += simple("Âge visé", AGES_V8, P.tous.age) + simple("Étendue géographique", ETENDUES_V8, P.tous.geo);
  $("clProfilTables").innerHTML = h;
}

// § 6.3 et § 7 : relecture humaine à l'aveugle d'un échantillon tiré au hasard (meta.relecture_aleatoire, écrit par
// « relecture_q2_2027.py bilan-aleatoire »). Rien n'est affiché tant que toutes les fiches ne sont pas relues
// (publiable) : le texte d'attente de la page reste en place, aucun chiffre n'est supposé.
function relectureAleatoire(R) {
  const box = $("clAleatoire");
  if (!R || !R.publiable || !R.global || !R.global.lues) { box.hidden = true; return; }
  const taux = t => t && t.lues ? `${nbFr(t.justes)} sur ${nbFr(t.lues)} (${pctFr(t.justes, t.lues)})` : "—";
  const g = R.global, f = R.fidelite || {}, S = R.par_sorte || {}, A = R.accord_lecteurs || {};
  const pond = g.taux_pondere != null ? ` ; ${Math.round(100 * g.taux_pondere)} % une fois chaque fiche pondérée par le nombre de propositions qu’elle représente` : "";
  const date = R.genere_le ? ` du ${new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeZone: "UTC" }).format(new Date(R.genere_le))}` : "";
  const textes = {
    aleatoire: `Contrôle historique de Q2${date} : ${nbFr(R.relues)} propositions tirées au hasard parmi les ${nbFr(R.population)} alors publiées (tirage par candidat et par thème, graine ${R.graine}) ont été relues à l’aveugle, sans voir les réponses des modèles. Les réponses de Q2 sur le degré de changement, le public touché, le sens des mesures et l’effet sur les revenus étaient justes ${taux(g)}${pond}.${f.lues ? ` Le résumé rendait fidèlement la citation pour ${taux({ justes: f.fideles, lues: f.lues })} d’entre elles.` : ""} Ce résultat ne mesure pas la fiabilité des notations Q3.`,
    relecture_alea: `Lors du contrôle historique de Q2${date} (§ 6.3), ${taux(g)} des réponses vérifiées sur ${nbFr(R.relues)} propositions étaient justes. Ce résultat porte sur l’ancienne grille Q2, pas sur les notations Q3. Aucun taux de fiabilité global de Q3 n’est établi.`,
  };
  document.querySelectorAll("#page-coulisses [data-cl=aleatoire], #page-coulisses [data-cl=relecture_alea]").forEach(el => { el.textContent = textes[el.dataset.cl]; });
  const familles = [["degre", "Degré de changement"], ["portee", "Public touché"], ["sens", "Sens (questions des axes)"], ["revenus", "Effet sur les classes de revenu"],
    ["dispositif", "La mesure nomme un acte"], ["bloc_oui", "Blocs que la mesure touche"], ["bloc_non", "Blocs qu’elle ne touche pas"]];
  let h = `<div class="tablewrap"><table class="data"><thead><tr><th>Réponses justes</th><th class="num">Premier lecteur seul</th><th class="num">Publiées (après arbitrage)</th><th class="num">Lecteurs d’accord</th><th class="num">Lecteurs en désaccord</th></tr></thead><tbody>`;
  for (const [k, lib] of familles) {
    const s = S[k] || {};
    if (!s.publiee && !s.lecteur1) continue;
    h += `<tr><td>${escHtml(lib)}</td><td class="num">${taux(s.lecteur1)}</td><td class="num">${taux(s.publiee)}</td><td class="num">${taux(A[k + "|accord"])}</td><td class="num">${taux(A[k + "|desaccord"])}</td></tr>`;
  }
  h += `</tbody></table></div><p class="muted">« Lecteurs d’accord » : les deux modèles donnaient la même réponse, publiée sans arbitrage ; leurs erreurs communes n’apparaissent que dans cette colonne. Échantillon historique Q2 de ${nbFr(R.relues)} propositions : chaque taux porte sur cette ancienne grille, pas sur Q3, et reste une estimation d’autant moins sûre que le nombre de réponses jugées est petit.</p>`;
  box.innerHTML = h; box.hidden = false;
}

// Récapitulatif des sources : celui de l'export (documents du corpus) ou, pour un export plus ancien, les liens des propositions.
function sourcesData() {
  if (D.sources) return { docs: D.sources, attente: D.sources_en_attente || [], complet: true };
  const m = new Map();
  for (const p of D.proposals) {
    const url = p.url ? p.url.split("#")[0] : null, k = p.c + "|" + (url || p.src);
    if (!m.has(k)) m.set(k, { c: p.c, titre: p.src, url, type: null, date: p.date, statut: "ready", n: 0, ext: null });
    m.get(k).n++;
  }
  return { docs: [...m.values()].sort((a, b) => a.c.localeCompare(b.c) || b.n - a.n), attente: [], complet: false };
}
let SRC_PRET = false;
function renderSources() {
  if (!D) { $("srcFigs").textContent = "Chargement des données…"; return; }
  const S = sourcesData(), nomCand = c => (CANDS.get(c) || {}).name || c || "—";
  if (!SRC_PRET) {
    const cle = c => CANDS.has(c) ? cleNom(CANDS.get(c)) : foldText(c);
    const cands = [...new Set(S.docs.map(d => d.c).filter(Boolean))].sort((a, b) => cle(a).localeCompare(cle(b), "fr"));
    $("srcCand").insertAdjacentHTML("beforeend", cands.map(c => `<option value="${escHtml(c)}">${escHtml(nomCand(c))}</option>`).join(""));
    for (const id of ["srcCand", "srcQ", "srcEmpty"]) $(id).addEventListener("input", renderSources);
    if (!S.complet) $("srcEmpty").closest("label").classList.add("hidden");
    SRC_PRET = true;
  }
  $("srcMasked").classList.toggle("hidden", !state.masked);
  const cand = $("srcCand").value, q = foldText($("srcQ").value.trim()), vides = $("srcEmpty").checked;
  const docs = S.docs.filter(d => (!cand || d.c === cand) && (!S.complet || vides || d.ext > 0)
    && (!q || foldText(`${d.titre || ""} ${d.url || ""}`).includes(q)));
  const lus = new Set(S.docs.filter(d => d.statut === "ready").map(d => d.id || d.url)).size;
  const utiles = new Set(S.docs.filter(d => (S.complet ? d.ext : d.n) > 0).map(d => d.id || d.url)).size;
  const illisibles = new Set(S.docs.filter(d => d.statut && d.statut !== "ready").map(d => d.id)).size;
  $("srcFigs").innerHTML = [[nbFr(lus), "documents lus"], [nbFr(utiles), "documents qui ont fourni des propositions"],
    [nbFr(D.proposals.length), "propositions publiées"], ...(illisibles ? [[nbFr(illisibles), "documents inaccessibles ou illisibles"]] : [])]
    .map(([v, l]) => `<div class="fig"><b>${escHtml(v)}</b><span>${escHtml(l)}</span></div>`).join("");
  const tete = `<thead><tr><th>Candidat</th><th>Document</th><th>Type</th><th>Date</th><th class="num" title="Propositions affichées dans la constellation">Publiées</th>${S.complet ? `<th class="num" title="Propositions tirées du document, y compris celles en attente de relecture">Extraites</th>` : ""}</tr></thead>`;
  const lignes = docs.map(d => {
    const c = CANDS.get(d.c), titre = escHtml(d.titre || d.url || "Document sans titre");
    const lien = d.url ? `<a href="${escHtml(d.url)}" target="_blank" rel="noopener noreferrer">${titre}</a>` : `${titre} <span class="muted">(document déposé, sans lien public)</span>`;
    const etat = d.statut && d.statut !== "ready" ? `<span class="etat">${escHtml(ETATS_DOC[d.statut] || d.statut)}</span>` : "";
    return `<tr><td class="nowrap">${c ? `<span class="sw" style="background:${escHtml(teinte(c))}"></span>` : ""}${escHtml(nomCand(d.c))}</td>
      <td>${lien}${etat}</td><td>${escHtml(TYPES_DOC[d.type] || d.type || "")}</td><td class="nowrap">${escHtml(dateFr(d.date))}</td>
      <td class="num">${nbFr(d.n)}</td>${S.complet ? `<td class="num">${nbFr(d.ext)}</td>` : ""}</tr>`;
  }).join("");
  $("srcTable").innerHTML = tete + `<tbody>${lignes || `<tr><td colspan="6" class="muted">Aucun document ne correspond.</td></tr>`}</tbody>`;
  libellerCellules($("srcTable"));
  $("srcNote").textContent = (S.complet
    ? "Publiées : propositions affichées dans la constellation. Extraites : toutes celles tirées du document, y compris celles en attente d’une décision. Une proposition reprise dans plusieurs documents compte pour chacun."
    : "Récapitulatif établi à partir des propositions publiées ; la liste complète des documents apparaîtra à la prochaine mise à jour des données.")
    + ` ${docs.length} ligne${docs.length > 1 ? "s" : ""} affichée${docs.length > 1 ? "s" : ""}.`;
  $("srcPending").innerHTML = S.attente.length ? `<h3>Sources ajoutées, en cours de traitement</h3><ul>${S.attente.map(a =>
    `<li>${escHtml(nomCand(a.c))} : ${a.url ? `<a href="${escHtml(a.url)}" target="_blank" rel="noopener noreferrer">${escHtml(a.titre || a.url)}</a>` : escHtml(a.titre || "document déposé")}${a.date ? ` <span class="muted">(${escHtml(dateFr(a.date))})</span>` : ""}</li>`).join("")}</ul>` : "";
}

// ---------- Journal : ce qui est entré depuis l'ouverture (meta calculée à l'export, champ `journal`) ----------
const JOURNAL_VU = "constellation-journal-vu";   // jour le plus récent du journal déjà vu dans ce navigateur
let JOURNAL_PRET = false, JOURNAL_AVANT = null;  // JOURNAL_AVANT : ce qui avait été vu au chargement de la page
const retraits = () => [...CANDS.values()].filter(c => c.retrait && c.retrait.date);
const dernierJour = () => [...((D.journal || {}).jours || []).map(j => j.date), ...retraits().map(c => c.retrait.date)].sort().pop() || "";

function signalerJournal() {   // point sur l'onglet quand quelque chose est entré depuis la dernière visite
  const dernier = dernierJour();
  try {
    JOURNAL_AVANT = localStorage.getItem(JOURNAL_VU);
    if (!JOURNAL_AVANT) localStorage.setItem(JOURNAL_VU, dernier);  // première visite : rien n'est « nouveau »
  } catch { return; }
  if (JOURNAL_AVANT && dernier > JOURNAL_AVANT) {
    const a = document.querySelector('.pagenav a[data-page="journal"]');
    a.classList.add("a-du-neuf"); a.title = "Du nouveau depuis votre dernière visite";
  }
}

function renderJournal() {
  if (!D) { $("jnlListe").textContent = "Chargement des données…"; return; }
  const J = D.journal, nomCand = c => (CANDS.get(c) || {}).name || c;
  $("jnlMasked").classList.toggle("hidden", !state.masked);
  if (!J) { $("jnlListe").innerHTML = `<p class="muted">Le journal apparaîtra à la prochaine mise à jour des données.</p>`; return; }
  if (!JOURNAL_PRET) {
    $("jnlCand").insertAdjacentHTML("beforeend", [...CANDS.values()].sort((a, b) => cleNom(a).localeCompare(cleNom(b), "fr"))
      .map(c => `<option value="${escHtml(c.id)}">${escHtml(c.name)}</option>`).join(""));
    $("jnlCand").addEventListener("input", renderJournal);
    JOURNAL_PRET = true;
  }
  const choisi = $("jnlCand").value, garde = c => !choisi || c === choisi;
  const docs = new Map((D.sources || []).map(s => [s.id + "|" + s.c, s]));
  const puce = c => CANDS.has(c) ? `<span class="sw" style="background:${escHtml(teinte(CANDS.get(c)))}"></span>` : "";
  const plus = n => `${nbFr(n)} proposition${n > 1 ? "s" : ""}`;
  const lienSur = u => /^https?:\/\//i.test(u || "") ? u : "";
  const parJour = new Map(J.jours.map(j => [j.date, j]));
  for (const c of retraits()) if (!parJour.has(c.retrait.date)) parJour.set(c.retrait.date, { date: c.retrait.date, nouveaux: [], docs: [], relus: {} });
  const blocs = [...parJour.keys()].sort().reverse().map(date => {
    const j = parJour.get(date), lignes = [];
    for (const c of retraits().filter(c => c.retrait.date === date && garde(c.id))) {
      const soutien = c.retrait.soutien ? `, en soutien à ${escHtml(nomCand(c.retrait.soutien))}` : "";
      const source = lienSur(c.retrait.source_url) ? ` (<a href="${escHtml(c.retrait.source_url)}" target="_blank" rel="noopener noreferrer">source</a>)` : "";
      lignes.push(`<li>${puce(c.id)}<b>${escHtml(c.name)}</b> : candidature retirée${soutien}${source}</li>`);
    }
    for (const c of j.nouveaux.filter(garde)) lignes.push(`<li>${puce(c)}<b>${escHtml(nomCand(c))}</b> entre dans la constellation</li>`);
    const groupes = new Map();   // pages d'un même document (chapitres d'un livre, même titre) : une seule ligne
    for (const d of j.docs.filter(d => garde(d.c))) {
      const s = docs.get(d.id + "|" + d.c) || {}, cle = d.c + "|" + (s.titre || s.url || d.id);
      const g = groupes.get(cle) || { c: d.c, s, n: 0, pages: 0 };
      g.n += d.n; g.pages += 1;  // le premier de la liste (le plus fourni) donne le lien
      groupes.set(cle, g);
    }
    for (const g of groupes.values()) {
      const s = g.s, titre = escHtml(s.titre || s.url || "document sans titre");
      const lien = lienSur(s.url) ? `<a href="${escHtml(s.url)}" target="_blank" rel="noopener noreferrer">${titre}</a>` : titre;
      const detail = (g.pages > 1 ? `, ${g.pages} pages` : "") + (s.date ? `, publié ${s.date.length === 10 ? "le" : "en"} ${escHtml(dateFr(s.date))}` : "");
      lignes.push(`<li>${puce(g.c)}<b>${escHtml(nomCand(g.c))}</b> : ${plus(g.n)}, nouveau document ${lien}<span class="muted">${detail}</span></li>`);
    }
    const relus = Object.entries(j.relus).filter(([c]) => garde(c)).sort((a, b) => b[1] - a[1]);
    if (relus.length) lignes.push(`<li class="muted">Depuis des documents déjà suivis : ${relus.map(([c, n]) => `${escHtml(nomCand(c))} (${nbFr(n)})`).join(", ")}</li>`);
    if (!lignes.length) return "";
    const neuf = JOURNAL_AVANT && date > JOURNAL_AVANT ? ` <span class="jnl-neuf">nouveau</span>` : "";
    return `<section class="jnl-jour"><h3>${escHtml(dateFr(date))}${neuf}</h3><ul class="jnl">${lignes.join("")}</ul></section>`;
  }).join("");
  const o = J.ouverture;
  const ouverture = o && !choisi ? `<h3>${escHtml(dateFr(o.date))}</h3><p>Ouverture : ${plus(o.propositions)} de ${nbFr(o.candidats)} candidats.</p>` : "";
  $("jnlListe").innerHTML = blocs + ouverture || `<p class="muted">Aucun changement depuis l’ouverture pour ce candidat.</p>`;
  const a = document.querySelector('.pagenav a[data-page="journal"]');
  a.classList.remove("a-du-neuf"); a.removeAttribute("title");
  try { localStorage.setItem(JOURNAL_VU, dernierJour()); } catch {}
}

// Seul un accusé de réception valide autorise à effacer le formulaire.
async function envoyerContribution(route, corps) {
  const r = await fetch(route, { method: "POST", headers: { "Content-Type": "application/json", "X-Boussole": "1" }, body: JSON.stringify(corps) });
  const j = await r.json().catch(() => null);
  if (!r.ok || j?.ok !== true) {
    if (j?.erreur) throw new Error(j.erreur);
    throw new Error("Envoi non confirmé (HTTP " + r.status + "). Votre saisie est conservée. Réessayez dans un instant.");
  }
  return j;
}
let CONTRIB_PRET = false;
function initContrib() {
  const f = $("contribForm"), sel = f.elements.candidate_id;
  if (D && sel.options.length === 1)
    sel.insertAdjacentHTML("beforeend", [...CANDS.values()].sort((a, b) => cleNom(a).localeCompare(cleNom(b), "fr"))
      .map(c => `<option value="${escHtml(c.id)}">${escHtml(c.name)}</option>`).join(""));
  if (CONTRIB_PRET) return;
  CONTRIB_PRET = true;
  const msg = (texte, genre = "") => { const m = $("contribMsg"); m.textContent = texte; m.className = "msg " + genre; };
  fetch("/api/contributions", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null).then(j => {
    if (j && j.ouvertes) return;
    f.querySelectorAll("input, select, textarea, button").forEach(e => { e.disabled = true; });
    msg("Le dépôt de liens n’est pas ouvert ici : la page est consultée hors du serveur de la constellation, ou les contributions sont fermées.", "warn");
  });
  f.addEventListener("submit", async ev => {
    ev.preventDefault();
    const corps = Object.fromEntries([...new FormData(f).entries()].filter(([, v]) => String(v).trim() !== ""));
    if (!/^https?:\/\/[^\s/]+\.[^\s]+$/i.test(corps.url || "")) {
      msg("Indiquez un lien complet, qui commence par https://", "err"); f.elements.url.focus(); return;
    }
    $("contribBtn").disabled = true; msg("Envoi…");
    try {
      const j = await envoyerContribution("/api/contribution", corps);
      f.reset();
      msg(`Merci ! Votre proposition est enregistrée${j.id ? ` (${j.id})` : ""}. Elle sera vérifiée avant d’être ajoutée.`, "ok");
    } catch (e) {
      msg(e.message === "Failed to fetch" ? "Envoi impossible : le serveur ne répond pas." : e.message, "err");
    } finally { $("contribBtn").disabled = false; }
  });
}
