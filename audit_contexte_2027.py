"""Audit du contexte de lecture (2026-12-29) : gratuit, en lecture seule, aucun modele.

    python audit_contexte_2027.py tirer --racine .        # populations, tirage reproductible, page de relecture a l'aveugle
    python audit_contexte_2027.py diagnostic --racine .   # indices mecaniques sur les populations entieres
    python audit_contexte_2027.py depouiller --racine . --reponses FICHIER   # apres la relecture : comptes et liste de la seconde etape

Protocole : docs/notes/audit_contexte_2027.md. Ne pas avoir d'axe n'est pas une erreur en soi. Les sorties vont dans
runs/audit_contexte_2027/ (ignore par git : textes de tiers) ; `cle.json` contient les reponses de Q3, a ne pas ouvrir avant la relecture."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import contexte_2027 as CX
import grille_candidate_2027 as G
import masquage_2027 as MQ
import questionnaire_q2_2027 as Q2

GRAINE = 20261229
QUOTAS = {"sans_bloc": 60, "bloc_sans_position": 30, "un_axe": 30, "source_sans_fiche": 20}
TRANCHES = 5            # chaque tranche garde les proportions : on peut s'arreter apres n'importe laquelle
SECTION = 3000          # caracteres montres de chaque cote de la citation a la seconde question
BLOC = 600              # taille minimale d'un passage de source sans fiche
SORTIE = Path("runs/audit_contexte_2027")
INDICES = re.compile(r"financ|à condition|sous réserve|\bsauf\b|exception|en contrepartie|grâce à|compens|millions? d|milliards?", re.I)
QUESTIONS_AXES = tuple(k for k, q in Q2.QUESTIONS.items() if set(Q2.conditions_de(q)) & {
    "a_eco", "a_soc", "a_ecolo", "a_sov", "a_immigration", "a_droits", "a_institutions", "a_alliances", "a_defense"})


def lire(f: Path) -> Any:
    return json.loads(f.read_text(encoding="utf-8"))


def ecrire(f: Path, x: Any) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def population(notes: dict[str, Any], brutes: dict[str, Any]) -> str:
    n = sum(notes[a] is not None for a in Q2.AXES)
    if n:
        return "un_axe" if n == 1 else "plusieurs_axes"
    return "bloc_sans_position" if any(brutes.get(k) for k in QUESTIONS_AXES) else "sans_bloc"


def systematique(xs: list[Any], n: int, cle, rng: random.Random) -> list[Any]:
    """Tirage systematique apres tri par strates : chaque strate a sa part, a un cas pres."""
    xs = sorted(xs, key=lambda x: (*map(str, cle(x)), hashlib.sha256(f"{GRAINE}:{x['uid']}".encode()).hexdigest()))
    pas, depart = len(xs) / n, rng.random()
    return [xs[int((i + depart) * pas)] for i in range(n)]


def norme(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t).lower() if c.isalnum())


def section(segs: list[dict[str, Any]], sid: str, citation: str, debut: int) -> str:
    """La citation avec jusqu'a SECTION caracteres de chaque cote, quel que soit le decoupage en segments."""
    i = next((n for n, s in enumerate(segs) if s["id"] == sid), None)
    if i is None:
        return ""
    textes = [s["text"] for s in segs]
    pos = textes[i].find(citation[:60])
    p = len("\n".join(textes[:i])) + (1 if i else 0) + (pos if pos >= 0 else debut)
    tout = "\n".join(textes)
    return tout[max(0, p - SECTION):p + len(citation) + SECTION].strip()


class Donnees:
    def __init__(self, racine: Path):
        self.racine, self.textes = racine, racine / "corpus_programmes/texts"
        self.lignes = G._lignes(racine)
        base = lire(racine / "donnees/base_2027.json")
        self.base = {m["uid"]: m for m in base["mesures"]}
        from commun_2027 import blind_names
        self.noms = blind_names(base.get("candidates") or [])
        f = racine / "donnees/lexique_2027.json"
        self.lexique = lire(f) if f.exists() else {}
        self.docs = {k: d for k, d in lire(racine / "corpus_programmes/manifest.json")["documents"].items() if d.get("status") == "ready"}
        self.format = {d["content_hash"]: d["format"] for d in self.docs.values()}
        self.mesures = []
        for p, r in self.lignes:
            m = self.base[p["id"]]
            s = (m["versions"][-1].get("sources") or [{}])[0] or {}
            fmt = self.format.get(s.get("content_hash")) or ("pdf" if s.get("page") else "html")
            notes = Q2.calculer(r)[0]
            self.mesures.append({"uid": p["id"], "theme": p["t"], "genre": s.get("source_kind"), "format": fmt, "source": s, "notes": notes,
                                 "reponses": r, "brutes": m["annotation"]["reponses"], "population": population(notes, m["annotation"]["reponses"])})

    def segments(self, content_hash: str) -> list[dict[str, Any]]:
        f = self.textes / f"{content_hash}.json"
        return CX._segments(f) if f.exists() else []

    def masque(self, t: str) -> str:
        return MQ.item_envoye({"passage": t}, self.noms)["passage"] if t else ""

    def sans_fiche(self) -> tuple[list[dict[str, Any]], dict[str, int]]:
        """Passages des documents extraits qu'aucune citation (toutes versions, tous documents du candidat) ne touche."""
        citations: dict[str, set[str]] = defaultdict(set)
        for m in self.base.values():
            for v in m["versions"]:
                citations[m["candidate_id"]] |= {n for s in v.get("sources") or [] if len(n := norme(s.get("quote") or "")) >= 25}
        presents, comptes, vus, out = {p["c"] for p, _ in self.lignes}, Counter(), set(), []
        for did, d in sorted(self.docs.items()):
            cands = {b["candidate_id"] for b in d["bindings"]} & presents
            if not cands:
                comptes["documents hors candidats publiés"] += 1
                continue
            if not d.get("extraction"):
                comptes["documents jamais envoyés à l'extraction"] += 1   # fiches detaillees et pages de liste : lues autrement
                continue
            comptes["documents extraits"] += 1
            unites = [(s["id"], s.get("page"), x) for s in self.segments(d["content_hash"])
                      for x in (s["text"].split("\n") if d["format"] == "pdf" else [s["text"]]) if x.strip()]
            blocs, courant = [], []
            for u in unites:
                courant.append(u)
                if sum(len(x[2]) for x in courant) >= BLOC:
                    blocs.append(courant)
                    courant = []
            if courant:
                blocs.append(courant)
            plat, bornes = "", []
            for b in blocs:
                a = len(plat)
                plat += norme(" ".join(x[2] for x in b))
                bornes.append((a, len(plat)))
            touches = bytearray(len(plat) + 1)
            for c in cands:
                for q in citations[c]:
                    i = plat.find(q)
                    while i >= 0:
                        touches[i:i + len(q)] = b"\x01" * len(q)
                        i = plat.find(q, i + 1)
            for n, (b, (a, z)) in enumerate(zip(blocs, bornes)):
                comptes["passages"] += 1
                texte = "\n".join(x[2] for x in b)
                if any(touches[a:z]):
                    comptes["passages avec une citation"] += 1
                elif len(re.findall(r"\w+", texte)) < 60 or len(re.findall(r"[.!?;:]", texte)) < 2:
                    comptes["passages trop courts ou sans phrases (menus, titres)"] += 1
                elif (h := hashlib.sha256((sorted(cands)[0] + plat[a:z]).encode()).hexdigest()) in vus:
                    comptes["passages répétés"] += 1
                else:
                    vus.add(h)
                    comptes["passages sans fiche"] += 1
                    out.append({"uid": f"{did}:{n}", "document": did, "content_hash": d["content_hash"], "segments": [b[0][0], b[-1][0]], "page": b[0][1],
                                "url": d["url"], "format": d["format"], "genre": d["bindings"][0]["role"], "texte": texte})
        return out, dict(comptes)


def tirer(racine: Path) -> None:
    d, rng = Donnees(racine), random.Random(GRAINE)
    passages, comptes = d.sans_fiche()
    pops = {k: [m for m in d.mesures if m["population"] == k] for k in QUOTAS if k != "source_sans_fiche"} | {"source_sans_fiche": passages}
    dossier, cas, cle = racine / SORTIE, [], []
    if (dossier / "cle.json").exists():
        raise SystemExit("Un tirage existe déjà : il ne se refait pas.")
    for k, n in QUOTAS.items():
        choisis = systematique(pops[k], n, (lambda x: (x["format"], x["genre"])) if k == "source_sans_fiche" else
                               (lambda x: (x["format"], x["genre"], x["theme"])), rng)
        rng.shuffle(choisis)
        for i, x in enumerate(choisis):
            cas.append((i * TRANCHES // n, rng.random(), k, x))
    page = []
    for num, (tranche, _, k, x) in enumerate(sorted(cas, key=lambda c: c[:2]), 1):
        c = {"n": num, "tranche": tranche + 1, "type": "passage" if k == "source_sans_fiche" else "mesure", "format": x["format"]}
        if c["type"] == "passage":
            c["texte"] = d.masque(x["texte"])
            cle.append({"n": num, "population": k, **{f: x[f] for f in ("document", "content_hash", "segments", "page", "url", "format", "genre")}})
        else:
            m, s = d.base[x["uid"]], x["source"]
            it = MQ.item_envoye(CX.item(m, set(), d.textes, d.lexique, lambda t: t), d.noms)
            c.update(titre=it["title"], description=it.get("description"), citation=it.get("quote"), passage=it.get("passage"),
                     section=d.masque(section(d.segments(s.get("content_hash") or ""), s.get("segment_id"), s.get("quote") or "", int(s.get("start") or 0))))
            cle.append({"n": num, "population": k, "uid": x["uid"], "version": len(m["versions"]), "theme": x["theme"], "genre": x["genre"], "format": x["format"],
                        "url": s.get("source_url"), "content_hash": s.get("content_hash"), "segment_id": s.get("segment_id"), "page": s.get("page"),
                        "axes_q3": {a: v for a in Q2.AXES if (v := x["notes"][a]) is not None},
                        "reponses_q3": {q: x["brutes"].get(q) for q in QUESTIONS_AXES if x["brutes"].get(q)},
                        "un_lecteur": m["annotation"].get("axes_un_lecteur")})
        if f := MQ.fuites({t: c.get(t) for t in ("titre", "description", "citation", "passage", "section", "texte") if c.get(t)}, d.noms):
            raise SystemExit(f"Cas {num} : un indice sûr reste visible ({', '.join(f)}).")
        page.append(c)
    tirage = {"graine": GRAINE, "quotas": QUOTAS, "populations": {k: len(v) for k, v in pops.items()}, "propositions_comptees": len(d.mesures),
              "plusieurs_axes": sum(m["population"] == "plusieurs_axes" for m in d.mesures), "sources": comptes,
              "tirage": [{f: c[f] for f in ("n", "population", "uid", "document", "segments", "content_hash", "version") if f in c} for c in cle]}
    ecrire(dossier / "tirage.json", tirage)
    ecrire(dossier / "cle.json", {"attention": "Contient les réponses de Q3 : ne pas ouvrir avant la relecture.", "cas": cle})
    ecrire(dossier / "cas_aveugles.json", page)
    ecrire(dossier / "relecture.html", html(racine, page))
    print(json.dumps({k: v for k, v in tirage.items() if k != "tirage"}, ensure_ascii=True, indent=1))


def html(racine: Path, page: list[dict[str, Any]]) -> str:
    conds = {"eco": ("a_eco",), "soc": ("a_soc",), "sov": ("a_sov",), "ouverture": ("a_immigration", "a_droits"), "ecolo": ("a_ecolo",),
             "inst": ("a_institutions",), "inter": ("a_alliances",), "defense": ("a_defense",)}
    axes = [{"k": a, "nom": Q2.AXES[a][0], "bas": Q2.AXES[a][1], "haut": Q2.AXES[a][2],
             "regles": [[Q2.CONDITIONS[c]["question"], Q2.CONDITIONS[c]["oui"], Q2.CONDITIONS[c]["non"]] for c in conds[a]]} for a in Q2.AXES]
    axes[0].update(bas="Plus de public ou de règles, ou en faveur des ménages modestes et des salariés",   # sans « gauche » ni « droite »
                   haut="Moins de public ou de règles, ou en faveur des entreprises et des ménages aisés")
    js = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
    return (Path(__file__).parent / "web/audit_contexte_2027.html").read_text(encoding="utf-8").replace("__CAS__", js(page)).replace("__AXES__", js(axes))


# --- diagnostic mecanique ------------------------------------------------------------------------------------------------
def _mediane(xs: list[float]) -> float | None:
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def diagnostic(racine: Path) -> None:
    d = Donnees(racine)
    lignes = []
    for x in d.mesures:
        m, s = d.base[x["uid"]], x["source"]
        segs = d.segments(s.get("content_hash") or "")
        passage = CX.passage(m, d.textes, lambda t: t)
        citation = s.get("quote") or ""
        sec = section(segs, s.get("segment_id"), citation, int(s.get("start") or 0)) if segs else ""
        arb = m["annotation"].get("arbitrages") or {}
        dehors = sec.replace(passage, " ") if passage and passage in sec else ""
        lignes.append({"pop": x["population"], "fmt": x["format"], "theme": x["theme"], "autour": max(0, len(passage) - len(citation)), "passage": bool(passage),
                       "ajout": max(0, len(sec) - len(passage)), "indice": bool(INDICES.search(dehors)),
                       "sources": len(m["versions"][-1].get("sources") or []),
                       "ferme_apres_litige": any(k in QUESTIONS_AXES and x["brutes"].get(k) is None for k in arb)})
    pops = (*[k for k in QUOTAS if k != "source_sans_fiche"], "plusieurs_axes")
    out: dict[str, Any] = {"propositions": len(lignes), "par_population_et_format": {}}
    for p in pops:
        for f in ("html", "pdf"):
            xs = [r for r in lignes if r["pop"] == p and r["fmt"] == f]
            part = lambda t: round(100 * sum(map(t, xs)) / len(xs), 1) if xs else None
            out["par_population_et_format"][f"{p}/{f}"] = {
                "n": len(xs), "contexte_median_autour_de_la_citation": _mediane([r["autour"] for r in xs]), "pct_moins_de_300": part(lambda r: r["autour"] < 300),
                "pct_sans_passage": part(lambda r: not r["passage"]), "pct_plusieurs_sources": part(lambda r: r["sources"] > 1),
                "pct_bloc_ferme_apres_desaccord": part(lambda r: r["ferme_apres_litige"]), "pct_indice_hors_contexte": part(lambda r: r["indice"])}
    # a theme et format egaux : un contexte court va-t-il avec moins d'axes ? (association, pas une cause)
    for f in ("html", "pdf"):
        num = den = 0.0
        brut = {}
        for court in (True, False):
            xs = [r for r in lignes if r["fmt"] == f and (r["autour"] < 300) == court]
            brut["court" if court else "long"] = {"n": len(xs), "pct_sans_bloc": round(100 * sum(r["pop"] == "sans_bloc" for r in xs) / len(xs), 1) if xs else None}
        for t in {r["theme"] for r in lignes}:
            a = [r["pop"] == "sans_bloc" for r in lignes if r["fmt"] == f and r["theme"] == t and r["autour"] < 300]
            b = [r["pop"] == "sans_bloc" for r in lignes if r["fmt"] == f and r["theme"] == t and r["autour"] >= 300]
            if len(a) >= 5 and len(b) >= 5:
                w = len(a) * len(b) / (len(a) + len(b))
                num, den = num + w * (sum(a) / len(a) - sum(b) / len(b)), den + w
        out[f"contexte_court_{f}"] = brut | {"ecart_a_theme_egal_en_points": round(100 * num / den, 1) if den else None}
    ecrire(racine / SORTIE / "diagnostic.json", out)
    print(json.dumps(out, ensure_ascii=True, indent=1))


# --- depouillement ---------------------------------------------------------------------------------------------------------
def intervalle(k: int, n: int, z: float = 1.96) -> list[float]:
    """Intervalle de Wilson, en pour cent."""
    if not n:
        return [0.0, 100.0]
    p, q = k / n, 1 + z * z / n
    c, e = (p + z * z / (2 * n)) / q, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5 / q
    return [round(100 * max(0, c - e), 1), round(100 * min(1, c + e), 1)]


def comparer(cle: list[dict[str, Any]], reponses: dict[str, Any], populations: dict[str, int]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Comptes par population, chacun avec son denominateur, et cas a expliquer a la seconde etape. Aucun total general."""
    par: dict[str, Counter] = defaultdict(Counter)
    suite = []
    for c in cle:
        r, p = reponses.get(str(c["n"])), par[c["population"]]
        if not r:
            continue
        p["lus"] += 1
        if c["population"] == "source_sans_fiche":
            p[f"mesure : {r['mesure']}"] += 1
            if r["mesure"] != "non":
                suite.append({"n": c["n"], "population": c["population"], "humain": r})
            continue
        avant, apres = r["axes"], r["axes2"] if r.get("change") == "oui" else r["axes"]
        q3 = {a: G.signe(v) for a, v in c["axes_q3"].items()}
        avec = {a: s for a, s in avant.items() if s != "?"}
        final = {a: s for a, s in apres.items() if s != "?"}
        p["identique à Q3 avec le contexte actuel"] += avec == q3
        p["la section change la réponse"] += r.get("change") == "oui"
        p["la section ajoute un axe"] += bool(set(apres) - set(avant))
        p["axe manqué par Q3"] += bool(set(final) - set(q3))
        p["axe de trop dans Q3"] += bool(set(q3) - set(apres))
        if final != q3 or r.get("change") == "oui":
            suite.append({"n": c["n"], "population": c["population"], "uid": c["uid"], "humain_contexte_actuel": avant, "humain_section": apres, "q3": q3,
                          "lien": r.get("lien"), "raison": r.get("raison"), "cause": None})
    out = {k: {"population": populations[k], "lus": v["lus"],
               **{x: {"n": n, "pct": round(100 * n / v["lus"], 1), "intervalle_95": intervalle(n, v["lus"])} for x, n in v.items() if x != "lus"}}
           for k, v in par.items() if v["lus"]}
    return out, suite


def depouiller(racine: Path, fichier: Path) -> None:
    d = racine / SORTIE
    brut = fichier.read_text(encoding="utf-8")
    rep = json.loads(brut[brut.index("{"):brut.rindex("}") + 1])["reponses"]
    comptes, suite = comparer(lire(d / "cle.json")["cas"], rep, lire(d / "tirage.json")["populations"])
    ecrire(d / "resultats.json", comptes)
    ecrire(d / "seconde_etape.json", suite)
    print(json.dumps(comptes, ensure_ascii=True, indent=1), f"\n{len(suite)} cas à expliquer : {d / 'seconde_etape.json'}")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("commande", choices=("tirer", "diagnostic", "depouiller"))
    a.add_argument("--racine", type=Path, default=Path("."))
    a.add_argument("--reponses", type=Path)
    o = a.parse_args()
    if o.commande == "tirer":
        tirer(o.racine)
    elif o.commande == "diagnostic":
        diagnostic(o.racine)
    else:
        if not o.reponses:
            a.error("--reponses FICHIER est requis")
        depouiller(o.racine, o.reponses)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
