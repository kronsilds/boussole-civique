"use strict";
(() => {
  const form = document.querySelector("form.chercher");
  if (!form) return;
  const champ = form.querySelector("#chercher"), panneau = form.closest("details");
  const candidat = form.elements.candidats?.value || "";
  const theme = form.elements.themes?.value || "", sujet = form.elements.sujet?.value || "";
  const main = document.querySelector("main");
  const creer = (balise, attributs = {}, texte = "") => {
    const e = document.createElement(balise);
    for (const [k, v] of Object.entries(attributs)) e.setAttribute(k, v);
    e.textContent = texte;
    return e;
  };
  const effacer = creer("button", { type: "button", class: "effacer" }, "Effacer");
  const note = creer("p"), etat = creer("p", { class: "etat", "aria-live": "polite" });
  const resultats = creer("div", { class: "resultats" });
  effacer.hidden = true;
  note.textContent = "Après validation, un service externe peut recevoir votre recherche pour trouver des formulations proches. Évitez les données personnelles.";
  champ.placeholder = "Un mot, une question…";
  form.dataset.complement = "oui";
  form.append(effacer, note, etat);
  panneau.after(resultats);
  let demande;
  function annuler() {
    demande?.abort();
    demande = null;
    etat.textContent = "";
    montrer(false);
  }
  const montrer = actif => { main.classList.toggle("en-recherche", actif); effacer.hidden = !actif; if (!actif) resultats.replaceChildren(); };
  const vider = () => { annuler(); champ.value = ""; };
  effacer.addEventListener("click", () => { vider(); champ.focus(); });
  champ.addEventListener("input", annuler);
  form.addEventListener("submit", async e => {
    e.preventDefault();
    annuler();
    const q = champ.value.trim();
    if (!q) return vider();
    const requete = demande = new AbortController();
    etat.textContent = "Recherche…";
    let r = null, erreur = "Recherche injoignable.";
    try {
      const reponse = await fetch("/api/recherche", { method: "POST", signal: requete.signal, headers: { "Content-Type": "application/json", "X-Boussole": "1" },
        body: JSON.stringify({ q, pages: true, candidat, theme, sujet }) });
      const corps = await reponse.json();
      if (reponse.ok && typeof corps?.html === "string") r = corps;
    } catch {}
    if (demande !== requete) return;
    demande = null;
    if (!r) { etat.textContent = erreur; return; }
    if (e.isTrusted && typeof mesurer === "function") mesurer("recherche", r.elargie ? "sens" : "mots");
    etat.textContent = r.message;
    resultats.innerHTML = r.html;  // HTML fabriqué et échappé par le serveur, comme le reste de la page
    montrer(true);
  });
})();
