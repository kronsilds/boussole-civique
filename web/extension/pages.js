"use strict";
// La fenêtre du bouton : les pages que l'Atlas sait annoter, rangées par candidat. Un lien mène au vrai site.
// ATLAS, LECTURE (l'Atlas a la page qui montre un PDF annoté) et DONNEES (date) viennent d'adresse.js, écrit à l'assemblage.
(async () => {
  document.getElementById("pdf").textContent = LECTURE ? "Un programme en PDF s’ouvre dans l’Atlas." : "Un programme en PDF s’ouvre tel quel, sans contours.";
  document.getElementById("date").textContent = DONNEES ? `Données du ${DONNEES}. ` : "";
  document.getElementById("confidentialite").href = `${ATLAS}/extension/confidentialite`;
  const PEU = 3;   // pages montrées d'abord par candidat
  const { pages, candidats } = await (await fetch("donnees/pages.json")).json(), box = document.getElementById("liste"), q = document.querySelector("input"), rien = document.getElementById("rien");
  const e = (nom, cls, texte) => { const x = document.createElement(nom); if (cls) x.className = cls; if (texte) x.textContent = texte; return x; }, plat = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  for (const c of candidats) {
    const l = pages.filter(p => p.c === c.id).sort((a, b) => (a.pdf || 0) - (b.pdf || 0) || b.n - a.n), s = e("section"), ul = e("ul"), h = e("h2", "", c.name);
    const web = l.filter(p => !p.pdf).length, pdf = l.length - web;
    h.append(e("span", "", " " + [web && `${web} page${web > 1 ? "s" : ""}`, pdf && `${pdf} PDF`].filter(Boolean).join(", ")));
    if (!web && !LECTURE) { const li = e("li"), a = e("a", "", "Ses propositions, dans l’Atlas"); a.href = `${ATLAS}/candidats/${c.id}`; a.target = "_blank"; a.rel = "noopener"; li.append(a); li.dataset.mots = plat(c.name); ul.append(li); }
    for (const p of l) { const li = e("li"), a = e("a", "", p.titre); a.href = p.url; a.target = "_blank"; a.rel = "noopener"; li.append(a, e("span", "", ` ${p.n}`)); if (p.ou || p.pdf) li.append(e("small", "", p.pdf ? (LECTURE ? "PDF, à lire dans l’Atlas" : "PDF d’origine") : p.ou)); li.dataset.mots = plat(`${c.name} ${p.titre} ${p.ou || ""}`); ul.append(li); }
    s.append(h, ul);
    if (ul.children.length > PEU) { const b = e("button", "", `Tout voir (${l.length})`); b.type = "button"; b.onclick = () => { s.dataset.tout = "1"; filtrer(); ul.children[PEU].querySelector("a").focus(); }; s.append(b); }
    box.append(s);
  }
  const filtrer = () => {
    const mots = plat(q.value).split(/\s+/).filter(Boolean); let n = 0;
    for (const s of box.children) { let ici = 0; for (const li of s.querySelectorAll("li")) { const oui = mots.every(m => li.dataset.mots.includes(m)) && (mots.length || s.dataset.tout || ici < PEU); li.hidden = !oui; ici += oui; } const b = s.querySelector("button"); if (b) b.hidden = !!(mots.length || s.dataset.tout); s.hidden = !ici; n += ici; }
    rien.hidden = !!n;
  };
  q.addEventListener("input", filtrer); filtrer();
})();
