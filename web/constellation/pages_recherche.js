"use strict";
// Recherche par le sens sur les pages /candidats/... : ajoutée par le serveur quand elle est possible. La page reste
// entière sans ce script (et pour les moteurs) ; les résultats, mis en forme par le serveur, remplacent le contenu à
// l'écran jusqu'à « Effacer ». La phrase part sur Entrée, jamais pendant la frappe.
(() => {
  const main = document.querySelector("main"), barre = document.querySelector(".haut .cadre");
  if (!main || !barre) return;
  const candidat = location.pathname.split("/")[2] || "";
  const nom = candidat && document.querySelector(".qui .noms > *, .qui span:not(.noms)");
  const creer = (balise, attributs = {}, texte = "") => {
    const e = document.createElement(balise);
    for (const [k, v] of Object.entries(attributs)) e.setAttribute(k, v);
    e.textContent = texte;
    return e;
  };
  const form = creer("form", { class: "chercher", role: "search" });
  const champ = creer("input", { type: "search", id: "chercher", maxlength: "200", autocomplete: "off",
    placeholder: candidat ? "Un sujet : les loyers, l’école…" : "Que proposent-ils sur… les loyers, l’école ?" });
  const libelle = creer("label", { for: "chercher", class: "sr" },
    candidat ? `Chercher dans les propositions${nom ? " de " + nom.textContent : ""}` : "Chercher chez tous les candidats");
  const effacer = creer("button", { type: "button", class: "effacer" }, "Effacer");
  const note = creer("p", { class: "muted" }, "Recherche par le sens : votre texte est envoyé à OpenRouter, n’écrivez rien de personnel. Elle retrouve un sujet, pas un avis.");
  const etat = creer("p", { class: "muted etat", "aria-live": "polite" });
  const resultats = creer("div", { class: "resultats" });
  effacer.hidden = true;
  form.append(libelle, champ, creer("button", { type: "submit" }, "Chercher"), effacer, note, etat);
  main.prepend(form, resultats);
  const raccourci = creer("button", { type: "button", class: "bouton loupe" }, "Chercher");
  barre.insertBefore(raccourci, barre.lastElementChild);
  raccourci.addEventListener("click", () => { window.scrollTo(0, 0); champ.focus({ preventScroll: true }); });

  let demande = 0;
  const montrer = actif => { main.classList.toggle("en-recherche", actif); effacer.hidden = !actif; if (!actif) resultats.replaceChildren(); };
  const vider = () => { demande++; champ.value = ""; etat.textContent = ""; montrer(false); };
  effacer.addEventListener("click", () => { vider(); champ.focus(); });
  champ.addEventListener("input", () => { if (!champ.value) vider(); });
  form.addEventListener("submit", async e => {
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
