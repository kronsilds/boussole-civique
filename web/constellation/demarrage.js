"use strict";
// Chargé en dernier : tous les scripts de la page sont là avant la lecture des données et l'ouverture d'une page.
fetch(DATA_URL).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(init).catch(err => {
  $("loading").textContent = "Impossible de charger " + DATA_URL + " (" + err.message + "). Lancez le serveur : python serveur_constellation_2027.py, puis ouvrez http://localhost:8000/";
});
initPages();
window.addEventListener("hashchange", route);
route();
