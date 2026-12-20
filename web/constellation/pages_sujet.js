"use strict";
// Page d'un sujet : revenir à la carte d'où l'on vient, et croiser des candidats. Sans ce script, la page reste entière
// (schéma, ancres et liens compris).
(() => {
  const ciel = document.querySelector(".ciel[data-sujet]");
  if (!ciel) return;
  const sujet = ciel.dataset.sujet;
  let retour = null;  // adresse de la carte quittée par « Page du sujet »
  try { retour = sessionStorage.getItem("atlas-retour"); } catch {}
  if (retour?.startsWith("/?") && !retour.includes("#")) retour = "/#carte?" + retour.slice(2);
  if (!retour || !/^\/(?:\?data=[^#]*)?#carte\?/.test(retour)) retour = null;
  let carte = new URLSearchParams(retour ? retour.split("#carte?")[1] : "");
  if (!(carte.get("sujet") || "").split(",").includes(sujet)) { retour = null; carte = new URLSearchParams(); }
  const rangees = [...ciel.querySelectorAll(".rangees li")];
  const ids = rangees.map(li => li.dataset.c);
  const venus = (new URLSearchParams(location.search).get("candidats") ?? carte.get("comparer") ?? carte.get("candidats") ?? "").split(",").filter(c => ids.includes(c));
  const choisis = new Set(venus);

  const barre = document.createElement("div"); barre.className = "retour-carte";
  if (retour) {
    const a = document.createElement("a"); a.className = "bouton"; a.href = retour; a.textContent = "← Revenir à ma sélection";
    barre.append(a);
  }
  const note = document.createElement("span"); note.className = "muted"; note.setAttribute("aria-live", "polite"); barre.append(note);
  ciel.before(barre);

  const croiser = document.createElement("div"); croiser.className = "croiser";
  const titre = document.createElement("div"); titre.className = "titre"; titre.textContent = "Croiser des candidats"; croiser.append(titre);
  const boutons = new Map();
  for (const li of rangees) {
    const c = li.dataset.c, b = document.createElement("button"); b.type = "button"; b.className = "coul"; b.style.cssText = li.style.cssText;
    b.append(li.querySelector("svg").cloneNode(true), document.createTextNode(li.querySelector("a span").textContent));
    b.addEventListener("click", () => { if (!choisis.delete(c)) choisis.add(c); appliquer(); });
    boutons.set(c, b); croiser.append(b);
  }
  ciel.after(croiser);

  // les liens vers la carte reprennent ses réglages (axes, affichage, noms masqués), le sujet et les candidats croisés
  function versCarte(prop) {
    const q = new URLSearchParams();
    // les axes ne suivent que si la carte quittée montrait ce même sujet : ils sont choisis sujet par sujet
    for (const k of carte.get("sujet") === sujet ? ["x", "y", "halo", "noms"] : ["halo", "noms"]) if (carte.get(k)) q.set(k, carte.get(k));
    q.set("sujet", sujet);
    q.set("affichage", "carte");
    if (choisis.size) q.set("candidats", [...choisis].join(","));
    if (prop) q.set("proposition", prop);
    return "/#carte?" + q.toString();
  }
  function appliquer() {
    const url = new URL(location.href);
    if (choisis.size) url.searchParams.set("candidats", [...choisis].join(","));
    else if (carte.has("candidats") || carte.has("comparer")) url.searchParams.set("candidats", "tous");
    else url.searchParams.delete("candidats");
    history.replaceState(history.state, "", url);
    const tous = !choisis.size;
    for (const [c, b] of boutons) b.setAttribute("aria-pressed", String(choisis.has(c)));
    for (const s of document.querySelectorAll("section[data-c]")) s.hidden = !tous && !choisis.has(s.dataset.c);
    for (const x of ciel.querySelectorAll("[data-c]")) x.classList.toggle("eteint", !tous && !choisis.has(x.dataset.c));
    // un seul choisi : on le compare à tous
    for (const li of document.querySelectorAll(".rep li[data-c]")) li.classList.toggle("eteint", choisis.size > 1 && !choisis.has(li.dataset.c));
    note.textContent = tous ? "" : choisis.size > 1 ? `${choisis.size} candidats croisés` : "1 candidat affiché";
    for (const a of document.querySelectorAll(".haut a.bouton")) if (a.textContent === "Sur la carte") a.href = versCarte();
    for (const a of document.querySelectorAll("a[data-prop]")) a.href = versCarte(a.dataset.prop);
  }
  // Un lien qui vise une proposition ou un candidat masqué le fait réapparaître.
  function viser() {
    const cible = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!cible) return;
    const section = cible.closest("section[data-c]");
    if (section && section.hidden) { choisis.add(section.dataset.c); appliquer(); }
    const repli = cible.closest("details"); if (repli) repli.open = true;
    cible.scrollIntoView();
  }
  appliquer();
  addEventListener("hashchange", viser);
  viser();
})();
