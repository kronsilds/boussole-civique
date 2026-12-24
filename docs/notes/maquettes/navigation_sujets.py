"""Maquette : candidat > catégorie > sujet > proposition, avec les données de l'export local. Aucun appel, rien d'autre n'est écrit.
    python -B docs/notes/maquettes/navigation_sujets.py      -> docs/notes/maquettes/navigation_sujets.html"""
import json, re
from pathlib import Path

ICI = Path(__file__).resolve().parent
R = ICI.parents[2]
b = json.loads((R / "donnees/donnees_interface_2027.json").read_text(encoding="utf-8"))
page = (R / "web/constellation_2027.html").read_text(encoding="utf-8")
moy = lambda *v: (lambda w: round(sum(w) / len(w)) if w else None)([x for x in v if x is not None])
P = [p for p in b["proposals"] if not p.get("ro")]
data = {
    "C": [[c["id"], c["name"], c.get("color"), c.get("color_sombre")] for c in b["candidates"] if any(p["c"] == c["id"] for p in P)],
    "T": [[t["id"], t["label"]] for t in b["themes"]],
    "S": [[s["id"], s["t"], s["label"]] for s in b["sous_themes"]],
    "P": [[p["id"], p["c"], p["t"], p["st"], p["title"], p["v"].get("eco"), moy(p["v"].get("soc"), p["v"].get("ouverture")), p.get("imp") or 0] for p in P],
}
html = (ICI / "navigation_sujets.modele.html").read_text(encoding="utf-8")
html = html.replace("<!--PICTOS-->", "".join(re.findall(r'<symbol id="pi-.*?</symbol>', page, re.S)))
html = html.replace("/*DONNEES*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
(ICI / "navigation_sujets.html").write_text(html, encoding="utf-8")
print(len(P), "propositions,", round(len(html) / 1e6, 1), "Mo")
