"""Un petit dossier complet (base, export, corpus, liste) pour les tests des programmes annotes. Aucun texte reel, aucun reseau.

Ada Alpha a un PDF de trois pages ; Bob Bravo une page web pleine de pieges ; Dan Delta une page qui ne parle pas d'impots, alors
qu'un autre de ses textes le fait."""
import hashlib
import json
from pathlib import Path

import programme_corpus_2027 as P
import programmes_2027 as PR
from test_pages_visibles_2027 import pdf

TIERS = "tiers.invalid"
PAGES = [
    [(20, 170, "Programme de Ada Alpha pour cette election de 2027", False), (20, 140, "Creer un impot sur les grandes", False),
     (20, 126, "entreprises du pays", False), (20, 90, "Reduire la dette publique", False), (20, 70, "Reduire la dette publique", False),
     (20, 50, "Baisser le prix du service public", False), (20, 30, "Ouvrir une ecole par commune", False)],
    [(20, 170, "Construire deux reacteurs", False), (20, 156, "dans chaque region du pays", False), (20, 120, "Rendre la note courte a tous", False),
     (20, 40, "Une police placee sous", False)],
    [(20, 170, "le controle du maire elu.", False), (20, 140, "Financer ces reacteurs par un emprunt", False),
     (20, 100, "Note detaillee que personne ne voit", True), (20, 60, "Passage cache sous un masque", True)]]
PIEGES = f"""<!doctype html><html onload="alert(1)"><head><title>Titre jamais montre dans la page elle-meme</title><base href="https://{TIERS}/base/">
<meta http-equiv="refresh" content="0;url=https://{TIERS}/ailleurs"><link rel="stylesheet" href="https://{TIERS}/style.css">
<style>@import url(https://{TIERS}/import.css); .a{{background:url("https://{TIERS}/fond.png")}} .b{{background:\\75 rl(https://{TIERS}/code.png)}}
.c{{position:fixed;height:100vh}} .d{{background:url(https://{TIERS}/ouvert.png</style><script>window.parent.PIRATE=1</script></head>
<body onclick="alert(2)"><script src="https://{TIERS}/x.js"></script><h1>Le programme de Bob Bravo</h1>
<nav><a href="javascript:alert(3)" onclick="alert(4)">Menu du site</a> <a href="https://{TIERS}/suivi">Suivre</a></nav>
<form action="https://{TIERS}/envoi"><input name="courriel"><button onclick="alert(5)">Envoyer</button></form>
<iframe src="https://{TIERS}/cadre"></iframe><object data="https://{TIERS}/objet"></object><embed src="https://{TIERS}/objet">
<img src="https://{TIERS}/pixel.gif" alt="Logo &quot;du&quot; site" onerror="alert(6)" srcset="https://{TIERS}/2x.png 2x">
<svg onload="alert(7)"><use href="https://{TIERS}/s.svg#a"/><path d="M0 0h1" fill="url(https://{TIERS}/f)"/></svg>
<p style="background:url(https://{TIERS}/style.png);color:red">Supprimer tous les <strong>impots de <em>production</em></strong> des entreprises.</p>
<ul><li>Creer un impot sur les tres grandes fortunes.</li><li style="color:#fff">Garder les impots au niveau actuel.</li><li>Parler des impots avec les entreprises.</li></ul>
<div style="opacity:0"><p>Construire des barrages dans les vallees du pays.</p></div>
<p>Baisser le prix du service pour certains.</p><p>Ouvrir une ecole dans chaque village.</p>
<p>Texte avec &lt;script&gt;alert(8)&lt;/script&gt; ecrit en toutes lettres.</p>
<div style="position:absolute;top:1500px"><p>Supprimer les impots de production, encore une fois.</p></div>
<p style="clip-path:inset(100%)">Mots coupes par la mise en page du site.</p></body></html>"""
SUITE = "<p>" + "Une page de campagne dit aussi ce que son auteur pense du temps qui passe. " * 6 + "</p>"   # assez de texte pour la collecte
DELTA = "<!doctype html><html><head><title>Dan Delta</title></head><body><h1>Le programme de Dan Delta</h1><p>Isoler tous les logements du pays en dix ans.</p>" + SUITE + "</body></html>"
QUESTIONS = [{"cle": "impots", "court": "Impôts", "question": "Que prévoit la mesure pour les impôts des entreprises ?",
              "options": {"A": "Créer ou relever", "B": "Supprimer", "C": "Garder"}, "echelle": ["A", "C", "B"], "hors": [], "camps": [["A"], ["B"]]}]
DEUX = [{**QUESTIONS[0], "cle": c, "question": f"Que prévoit la mesure ({c}) ?", "options": {"A": "Oui", "B": "Non"}, "echelle": ["A", "B"]} for c in ("prix", "public")]
DESCRIPTIVE = [{**DEUX[0], "cle": "lieu", "camps": []}]
CANDIDATS = [{"id": "a", "name": "Ada Alpha", "last_name": "Alpha", "color": "#1f6fb2", "color_sombre": "#7db7e8"},
             {"id": "b", "name": "Bob Bravo", "last_name": "Bravo", "color": "#a3312a", "color_sombre": "#ee8a80"},
             {"id": "d", "name": "Dan Delta", "last_name": "Delta", "color": "#2f7d3b", "color_sombre": "#7fce8b"}]
# identifiant, document, sujet, reponse, titre, passages (page ou None, texte), champs de plus
PROPOSITIONS = [
    ("m-a-1", "pdf", "impots", "A", "Impôt sur les grandes entreprises", [(1, "Creer un impot sur les grandes entreprises du pays")], {}),
    ("m-a-2", "pdf", "energie", None, "Deux réacteurs par région",
     [(2, "Construire deux reacteurs dans chaque region du pays"), (3, "Financer ces reacteurs par un emprunt")], {}),
    ("m-a-3", "pdf", "impots", "A", "Passage caché", [(3, "Passage cache sous un masque")], {}),
    ("m-a-4", "pdf", "energie", None, "Note en partie visible", [(2, "Rendre la note courte a tous"), (3, "Note detaillee que personne ne voit")], {}),
    ("m-a-5", "pdf", "police", None, "Police municipale", [(2, "Une police placee sous")], {"qs": ["le controle du maire elu.", 3]}),
    ("m-a-6", "pdf", None, None, "Principe", [(1, "Programme de Ada Alpha")], {"ro": "sans_mesure"}),
    ("m-a-7", "pdf", "eau", "AA", "Prix du service", [(1, "Baisser le prix du service public")], {}),
    ("m-a-8", "pdf", "ecole", "A", "Écoles", [(1, "Ouvrir une ecole par commune")], {}),
    ("m-b-9", "web", "eau", "AB", "Prix pour certains", [(None, "Baisser le prix du service pour certains.")], {}),
    ("m-b-10", "web", "ecole", "A", "Écoles de village", [(None, "Ouvrir une ecole dans chaque village.")], {}),
    ("m-b-1", "web", "impots", "B", "Suppression des impôts de production", [(None, "Supprimer tous les impots de production des entreprises.")], {}),
    ("m-b-2", "web", "impots", "A", "Impôt sur la fortune", [(None, "Creer un impot sur les tres grandes fortunes.")], {}),
    ("m-b-3", "web", "impots", "C", "Impôts gardés", [(None, "Garder les impots au niveau actuel.")], {}),
    ("m-b-4", "web", "impots", "N", "Dialogue <img src=x onerror=PIRATE=1>", [(None, "Parler des impots avec les entreprises.")], {}),
    ("m-b-5", "web", "energie", None, "Barrages", [(None, "Construire des barrages dans les vallees du pays.")], {}),
    ("m-b-6", "web", "impots", "B", "Impôts de production, encore", [(None, "Supprimer les impots de production, encore une fois.")], {"ro": "reprise", "rv": "m-b-1"}),
    ("m-b-7", "web", "police", None, "Titre d’onglet", [(None, "Titre jamais montre dans la page")], {}),
    ("m-b-8", "web", "police", None, "Mots coupés", [(None, "Mots coupes par la mise en page du site.")], {}),
    ("m-d-1", "delta", "logement", None, "Isolation", [(None, "Isoler tous les logements du pays en dix ans.")], {}),
    ("m-d-2", "autre", "impots", "B", "Baisse d’impôts", [(None, "Baisser tous les impots.")], {})]


def ecrire(chemin: Path, valeur) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(valeur, ensure_ascii=False), encoding="utf-8")


def atelier(racine: Path) -> dict[str, str]:
    """Ecrit le dossier et rend la cle de chaque document (« pdf », « web », « delta »)."""
    contenus = {"pdf": pdf(*PAGES), "web": PIEGES.encode(), "delta": DELTA.encode(), "autre": f"<html><body><p>Baisser tous les impots.</p>{SUITE}</body></html>".encode()}
    empreintes, segments = {}, {}
    for nom, brut in contenus.items():
        h = empreintes[nom] = hashlib.sha256(brut).hexdigest()
        forme, lus = P.extract_text(brut, "text/html" if nom != "pdf" else "application/pdf", None)
        segments[nom] = [{**s, "id": f"s{i:05d}"} for i, s in enumerate(lus)]
        (racine / "corpus_programmes/documents").mkdir(parents=True, exist_ok=True)
        (racine / f"corpus_programmes/documents/{h}.bin").write_bytes(brut)
        ecrire(racine / f"corpus_programmes/texts/{h}.json", {"content_hash": h, "format": forme, "segments": segments[nom]})
    ecrire(racine / "corpus_programmes/manifest.json", {"documents": {f"{ord(n[0]):02x}{'0' * 22}": {"content_hash": h, "downloaded_at": "2026-12-01T10:00:00+00:00"}
                                                                      for n, h in empreintes.items()}})
    mesures, lignes = [], []
    for uid, nom, sujet, reponse, titre, passages, plus in PROPOSITIONS:
        sources = []
        for page, citation in passages:
            s = next(s for s in segments[nom] if s["page"] == page and citation in s["text"])
            debut = s["text"].index(citation)
            sources.append({"document_id": f"{ord(nom[0]):02x}{'0' * 22}", "content_hash": empreintes[nom], "segment_id": s["id"], "page": page,
                            "start": debut, "end": debut + len(citation), "quote": citation, "source_method": "local", "source_title": f"Document {nom}",
                            "source_url": f"https://exemple.invalid/{nom}" + (f"#page={page}" if page else ""), "source_date": "2026-11-02"})
        c = uid.split("-")[1]
        mesures.append({"uid": uid, "candidate_id": c, "versions": [{"title": titre, "sources": sources}]})
        lignes.append({"id": uid, "c": c, "t": "economie", "title": titre, "desc": f"En bref : {titre}.", "quote": passages[0][1], "src": f"Document {nom}",
                       "url": sources[0]["source_url"], "page": passages[0][0], "date": "2026-11-02", "badge": "non_relue", "imp": 40, "imp_src": {},
                       "v": {"eco": -40 if reponse == "A" else 50 if reponse == "B" else None}, "conf": {"eco": .8}, "cat": {}, "meth": {}, "lec": {"m": 1},
                       **({"st": sujet} if sujet else {}), **({"rp": list(reponse)} if reponse else {}), **plus})
    ecrire(racine / "donnees/base_2027.json", {"mesures": mesures})
    ecrire(racine / "donnees/donnees_interface_2027.json", {
        "meta": {}, "schema": {k: {"label": k, "range": [0, 100] if k == "feasibility" else [-100, 100]}
                               for k in ("eco", "soc", "ouverture", "sov", "ecolo", "rights_status", "feasibility")}, "candidates": CANDIDATS,
        "themes": [{"id": "economie", "label": "Économie", "short": "Économie"}],
        "sous_themes": [{"id": "impots", "t": "economie", "label": "Impôts", "page": False, "q": QUESTIONS},
                        {"id": "eau", "t": "economie", "label": "Eau", "page": False, "q": DEUX},
                        {"id": "ecole", "t": "economie", "label": "École", "page": False, "q": DESCRIPTIVE},
                        *({"id": s, "t": "economie", "label": s.capitalize(), "page": False} for s in ("energie", "police", "logement"))],
        "proposals": lignes})
    src = PR.Sources(racine)
    fiches = [PR.fiche_de(empreintes[n], src) for n in ("pdf", "web", "delta")]
    ecrire(racine / PR.LISTE, {"format": PR.FORMAT, "documents": fiches})
    return {n: f["cle"] for n, f in zip(("pdf", "web", "delta"), fiches)}


def generer(racine: Path):
    """Ce que fait « programmes_2027.py generer », sans la ligne de commande."""
    fiches, fichiers = PR.tout_construire(PR.lire(racine / PR.LISTE)["documents"], PR.Sources(racine))
    for nom, contenu in fichiers.items():
        (racine / PR.DOSSIER / nom).parent.mkdir(parents=True, exist_ok=True)
        (racine / PR.DOSSIER / nom).write_bytes(contenu)
    return {f["cle"]: f for f in fiches}, fichiers
