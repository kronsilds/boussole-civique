"use strict";
// La fenêtre du bouton : les pages que l'Atlas sait annoter, rangées par candidat. Un lien mène au vrai site.
// ATLAS vient d'adresse.js, écrit à l'assemblage ; les données, du coffre (coffre.js).
(async () => {
  if (!(await Activation.verifier())) return;
  document.body.append(Activation.desactiver());
  document.getElementById("confidentialite").href = `${ATLAS}/extension/confidentialite`;
  document.getElementById("confidentialite").classList.add("px-lien-atlas");
  const PEU = 3;   // pages montrées d'abord par candidat
  const coffre = await Coffre.pret(), { pages: toutes, candidats, date, sans_contour: absentes = [] } = await coffre.part("index"), pages = toutes.filter(Coffre.connue), hors = toutes.length - pages.length;
  // ---------- l'état des données ----------
  const etat = document.getElementById("etat"), neuf = document.getElementById("actualiser");
  const RAISONS = { hors_ligne: "l’Atlas ne répond pas, ou vous êtes hors ligne", indisponible: "l’Atlas ne donne pas de données pour l’instant", incomplet: "le téléchargement est arrivé incomplet", invalide: "les données reçues n’ont pas passé les contrôles", incompatible: "elles demandent une version plus récente de l’extension", stockage: "le navigateur n’a pas pu les ranger" };
  const heure = ms => new Date(ms).toLocaleString("fr-FR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
  async function direEtat() {
    const a = await Coffre.acces(), s = a.etat, change = a.version !== coffre.version;
    const l = [`Données du ${Coffre.jour(date)}.`];
    if (change) l.push("De nouvelles données sont prêtes."); else if (s?.erreur) l.push(`Mise à jour impossible le ${heure(s.erreur.quand)} : ${RAISONS[s.erreur.code] || "erreur"}. Ces données restent utilisables.`);
    else if (s?.verifie) l.push(`Vérifiées le ${heure(s.verifie)}.`); else l.push("Livrées avec l’extension, pas encore vérifiées auprès de l’Atlas.");
    if (hors) l.push(`${hors} page${hors > 1 ? "s" : ""} d’un site que cette version de l’extension ne connaît pas : il faut la mettre à jour.`);
    etat.textContent = l.join(" "); neuf.textContent = change ? "Afficher les nouvelles données" : "Actualiser"; neuf.dataset.change = change ? "1" : "";
  }
  neuf.onclick = async () => {
    if (neuf.dataset.change) return location.reload();
    neuf.disabled = true; etat.textContent = "Recherche de nouvelles données…";
    await chrome.runtime.sendMessage({ quoi: "actualiser" }).catch(() => {}); await direEtat(); neuf.disabled = false; neuf.focus();
  };
  chrome.runtime.onMessage.addListener(m => { if (m?.quoi === "donnees" && !neuf.disabled) direEtat(); });
  await direEtat();
  const box = document.getElementById("liste"), q = document.querySelector("input"), rien = document.getElementById("rien");
  const e = (nom, cls, texte) => { const x = document.createElement(nom); if (cls) x.className = cls; if (texte) x.textContent = texte; return x; }, plat = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  for (const c of candidats) {
    const l = pages.filter(p => p.c === c.id).sort((a, b) => (a.pdf || 0) - (b.pdf || 0) || b.n - a.n), s = e("section"), ul = e("ul"), h = e("h2", "", c.name);
    const web = l.filter(p => !p.pdf).length, pdf = l.length - web, manquantes = absentes.filter(x => x.c === c.id);
    h.append(e("span", "", " " + [web && `${web} page${web > 1 ? "s" : ""}`, pdf && `${pdf} PDF`].filter(Boolean).join(", ")));
    for (const p of l) { const li = e("li"), a = e("a", "", p.titre); a.href = Coffre.adresseDe(p); a.target = "_blank"; a.rel = "noopener"; li.append(a, e("span", "", ` ${p.n}`)); if (p.ou || p.pdf) li.append(e("small", "", p.pdf ? "PDF d’origine" : p.ou)); li.dataset.mots = plat(`${c.name} ${p.titre} ${p.ou || ""}`); ul.append(li); }
    s.append(h, ul);
    if (ul.children.length > PEU) { const b = e("button", "", `Tout voir (${l.length})`); b.type = "button"; b.onclick = () => { s.dataset.tout = "1"; filtrer(); ul.children[PEU].querySelector("a").focus(); }; s.append(b); }
    if (manquantes.length) {
      const d = e("details", "sans-contour"), m = e("ul");
      d.append(e("summary", "", manquantes.length + " sans contour préparé — fiches sur l’Atlas"), m);
      for (const x of manquantes) {
        const li = e("li"), a = e("a", "", x.titre);
        a.href = ATLAS + "/#carte?" + new URLSearchParams({ proposition: x.id }); a.classList.add("px-lien-atlas"); a.target = "_blank"; a.rel = "noopener";
        li.dataset.mots = plat(c.name + " " + x.titre + " " + Coffre.raisonContour(x.raison));
        li.append(a, e("small", "", Coffre.raisonContour(x.raison))); m.append(li);
      }
      s.append(d);
    }
    box.append(s);
  }
  const filtrer = () => {
    const mots = plat(q.value).split(/\s+/).filter(Boolean); let n = 0;
    for (const s of box.children) {
      let ici = 0, non = 0;
      for (const li of s.querySelectorAll(":scope > ul > li")) { const oui = mots.every(m => li.dataset.mots.includes(m)) && (mots.length || s.dataset.tout || ici < PEU); li.hidden = !oui; ici += oui; }
      const b = s.querySelector(":scope > button"); if (b) b.hidden = !!(mots.length || s.dataset.tout);
      const d = s.querySelector(".sans-contour");
      if (d) { for (const li of d.querySelectorAll("li")) { li.hidden = !mots.every(m => li.dataset.mots.includes(m)); non += !li.hidden; } d.hidden = !non; if (mots.length) d.open = !!non; }
      s.hidden = !ici && !non; n += ici + non;
    }
    rien.hidden = !!n;
  };
  q.addEventListener("input", filtrer); filtrer();
})();
