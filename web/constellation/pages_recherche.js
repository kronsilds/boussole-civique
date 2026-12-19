"use strict";
// Les mots ouvrent la constellation filtrée. La recherche par le sens est proposée
// uniquement si le serveur dispose de l’index. Sur les pages candidats, elle peut
// aussi rendre directement les citations classées par proximité.
(() => {
  const form = document.querySelector("form.chercher");
  if (!form) return;
  const champ = form.querySelector("#chercher"), panneau = form.closest("details");
  const candidat = form.elements.candidats?.value || "";
  const dansPage = location.pathname.startsWith("/candidats/") && !form.elements.themes;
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
  const modes = creer("div", { class: "modes", role: "group", "aria-label": "Recherche" });
  const mots = creer("button", { type: "button" }, "Mots"), sens = creer("button", { type: "button" }, "Sens");
  const param = creer("input", { type: "hidden", name: "sens", value: "1" });
  effacer.hidden = true;
  modes.append(mots, sens);
  form.prepend(modes, param); form.append(effacer, note, etat);
  panneau.after(resultats);
  function mode(actif) {
    demande++; etat.textContent = ""; montrer(false);
    mots.setAttribute("aria-pressed", String(!actif)); sens.setAttribute("aria-pressed", String(actif));
    param.disabled = !actif;
    champ.placeholder = actif ? "Une idée, une question…" : "Titre ou citation";
    champ.setAttribute("aria-label", actif ? "Chercher par le sens" : "Mots à rechercher");
    note.textContent = actif ? "OpenRouter recevra votre phrase. Évitez les informations personnelles." : "Les résultats s’ouvrent dans la constellation.";
  }
  mots.addEventListener("click", () => { mode(false); champ.focus(); });
  sens.addEventListener("click", () => { mode(true); champ.focus(); });
  let demande = 0;
  const montrer = actif => { main.classList.toggle("en-recherche", actif); effacer.hidden = !actif; if (!actif) resultats.replaceChildren(); };
  const vider = () => { demande++; champ.value = ""; etat.textContent = ""; montrer(false); };
  mode(false);
  effacer.addEventListener("click", () => { vider(); champ.focus(); });
  champ.addEventListener("input", () => { demande++; etat.textContent = ""; montrer(false); });
  form.addEventListener("submit", async e => {
    if (!dansPage || param.disabled) return;
    e.preventDefault();
    const q = champ.value.trim(), n = ++demande;
    if (!q) return vider();
    etat.textContent = "Recherche…";
    let r = null, erreur = "Recherche injoignable.";
    try {
      const reponse = await fetch("/api/recherche", { method: "POST", headers: { "Content-Type": "application/json", "X-Boussole": "1" },
        body: JSON.stringify({ q, pages: true, candidat }) });
      const corps = await reponse.json();
      if (reponse.ok) r = corps; else erreur = corps.erreur || erreur;
    } catch {}
    if (n !== demande) return;
    if (!r) { etat.textContent = erreur; return; }
    etat.textContent = r.message;
    resultats.innerHTML = r.html;  // HTML fabriqué et échappé par le serveur, comme le reste de la page
    montrer(true);
  });
})();
