"use strict";
// La fenêtre du bouton : les pages que l'Atlas sait annoter, rangées par candidat. Un lien mène au vrai site.
(async () => {
  const { pages, candidats } = await (await fetch("donnees/pages.json")).json(), box = document.getElementById("liste"), q = document.querySelector("input"), rien = document.getElementById("rien");
  const e = (nom, cls, texte) => { const x = document.createElement(nom); if (cls) x.className = cls; if (texte) x.textContent = texte; return x; }, plat = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  for (const c of candidats) {
    const l = pages.filter(p => p.c === c.id).sort((a, b) => b.n - a.n), s = e("section"), ul = e("ul"), h = e("h2", "", c.name);
    h.append(e("span", "", ` ${l.length} page${l.length > 1 ? "s" : ""}`));
    for (const p of l) { const li = e("li"), a = e("a", "", p.titre); a.href = p.url; a.target = "_blank"; a.rel = "noopener"; li.append(a, e("span", "", ` ${p.n}`)); if (p.ou) li.append(e("small", "", p.ou)); li.dataset.mots = plat(`${c.name} ${p.titre} ${p.ou || ""}`); ul.append(li); }
    s.append(h, ul); box.append(s);
  }
  const filtrer = () => {
    const mots = plat(q.value).split(/\s+/).filter(Boolean); let n = 0;
    for (const s of box.children) { let ici = 0; for (const li of s.querySelectorAll("li")) { const oui = mots.every(m => li.dataset.mots.includes(m)) && (mots.length || ici < 6); li.hidden = !oui; ici += oui; } s.hidden = !ici; n += ici; }
    rien.hidden = !!n;
  };
  q.addEventListener("input", filtrer); filtrer();
})();
