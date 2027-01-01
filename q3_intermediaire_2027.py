#!/usr/bin/env python3
"""Version intermédiaire de Q3 (1er janvier 2027), gratuite : les axes de revenu reviennent, les règles hors de l'Économie sont signalées.
Aucun appel, aucune réponse redemandée, base et export en service jamais modifiés. Note : docs/notes/q3_intermediaire_2027.md.

    python q3_intermediaire_2027.py preparer --racine .                    # extrait + export à part, dans runs/q3_intermediaire/
    python q3_intermediaire_2027.py tirer    --racine .                    # page de contrôle à l'aveugle (40 cas), une seule fois
    python q3_intermediaire_2027.py bilan    --racine . --reponses TEXTE   # applique REGLE
    python q3_intermediaire_2027.py activer  --racine . --reponses TEXTE   # range l'extrait dans donnees/, avec les seuls axes retenus : ACCORD SÉPARÉ

Revenus : les deux lecteurs de Q3 ont répondu aux cinq classes de revenu, sans arbitre. Une note n'existe que si les deux voient un effet
et s'accordent sur son sens ; elle vaut la moyenne des deux. Économie : une règle qui protège l'environnement ou les personnes n'y entre
pas, même imposée à des entreprises (condition `a_eco`) ; la fiche le dit (`he`).

`completer_export` n'agit que si l'extrait est dans `donnees/` : c'est l'activation, sur accord séparé."""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
import zlib
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2

NOM, SORTIE, MODE = "q3_intermediaire_2027.json", Path("runs") / "q3_intermediaire", "deux_lecteurs"
ECART_POSITION = 25   # « ménages visés » : au plus une demi-classe d'écart entre les deux lecteurs
REGLES = {"obligation_ou_interdiction": "encadre", "suppression_ou_allegement": "liberalise"}
GRAINE, QUOTAS = 20270102, {"deux": 28, "un": 6, "aucun": 6}
REGLE = """Une réponse « je ne sais pas » n'est pas un oui.
1. Contrôles : au plus 2 oui sur les 6 cas où aucun lecteur ne voit d'effet. Sinon la question manque trop de mesures : les axes restent masqués.
2. Les trois axes reviennent, marqués « expérimental », si au moins 20 des 28 cas vus par les deux lecteurs sont des oui. Sinon ils restent masqués.
3. « Gain ou perte » et « Redistribution » : au plus 2 sens opposés chacun parmi ces oui. Au-delà, cet axe reste masqué.
4. Les 6 cas vus par un seul lecteur sont comptés, sans décision : ils ne sont pas affichés.
La position d'un candidat n'entre jamais dans la décision."""


def signe(v: float | None) -> int:
    return 0 if not v else 1 if v > 0 else -1


# --- calcul -------------------------------------------------------------------------------------------------------------
def croiser(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any] | None:
    """Deux lectures des classes de revenu -> valeurs des axes, None pour un axe sans accord ; None si un lecteur ne voit aucun effet."""
    x, y = Q1.profil_revenu(a), Q1.profil_revenu(b)
    if x is None or y is None:
        return None
    v: dict[str, Any] = {k: round((x[c] + y[c]) / 2) if signe(x[c]) == signe(y[c]) else None
                         for k, c in (("revenu_effet", "effet"), ("revenu_redistrib", "redistribution"))}
    v["revenu_position"] = round((x["position"] + y["position"]) / 2) if abs(x["position"] - y["position"]) <= ECART_POSITION else None
    return v if any(z is not None for z in v.values()) else None


def regle_hors_eco(r: dict[str, Any]) -> bool:
    """Règle créée ou allégée qui touche des professionnels, alors que la condition de l'axe Économie est fermée."""
    return r.get("levier") in REGLES and bool(r.get("taille_professionnels")) and not any(r.get(k) for k in Q2.POIDS_ECO)


def _repere(m: dict[str, Any]) -> list[Any]:
    """Ce qui rend un extrait périmé : autre version du texte, autre lecture."""
    a = m.get("annotation") or {}
    return [len(m["versions"]), a.get("methode"), a.get("campagne"), a.get("date")]


def retenir(extrait: dict[str, Any], decision: dict[str, bool]) -> dict[str, Any]:
    """Extrait sans les axes que le contrôle écarte ; sans aucun axe, les revenus restent masqués."""
    axes = [k for k, ok in decision.items() if ok]
    revenus = {u: {**x, "v": {k: v if k in axes else None for k, v in x["v"].items()}} for u, x in extrait["revenus"].items()}
    return {**extrait, "axes": axes, "revenus": {u: x for u, x in revenus.items() if any(v is not None for v in x["v"].values())}}


def poser(export: dict[str, Any], base: dict[str, Any], extrait: dict[str, Any]) -> dict[str, int]:
    """Pose les axes de revenu et `he` sur les lignes de l'export. Aucun autre champ de proposition ne change."""
    mesures, n = {m["uid"]: m for m in base["mesures"]}, Counter()
    for p in export["proposals"]:
        m = mesures.get(p["id"])
        if not m or p.get("badge") == "en_revision":   # ligne d'une ancienne version
            continue
        p.pop("he", None)
        if p["v"].get("eco") is None and regle_hors_eco(Q2.reponses_retenues(m["annotation"], {})):
            p["he"] = 1
            n["regles_hors_eco"] += not p.get("ro")
        x = extrait["revenus"].get(p["id"])
        if not x or x["lu"] != _repere(m):
            n["perimes"] += bool(x)
            continue
        p["v"].update(x["v"], income_direction=x["v"]["revenu_effet"])
        for k, v in x["v"].items():
            n[k] += v is not None and not p.get("ro")
    if extrait.get("axes") != []:
        export["meta"]["formules_q2"]["revenus"] = MODE
    export["meta"]["q3_intermediaire"] = {"hors_eco": {**extrait["hors_eco"], "n": n["regles_hors_eco"]}}
    return dict(n)


def completer_export(export: dict[str, Any], base: dict[str, Any], donnees: Path) -> dict[str, int] | None:
    f = Path(donnees) / NOM
    return poser(export, base, json.loads(f.read_text(encoding="utf-8"))) if f.exists() else None


# --- extraction ---------------------------------------------------------------------------------------------------------
def classes(rep: dict[str, Any]) -> dict[str, Any]:
    """Réponse du premier appel (le seul qui pose les classes de revenu) -> valeurs, décodées comme en production."""
    import decisions_2027 as DX
    import essai_q2_2027 as E
    brut = DX._answers(DX.reponse_ci(rep))   # sans `reponse_ci`, une échelle serait lue par sa moyenne
    ouvert = E._proba(brut.get("a_menages"), "a_menages") >= E.SEUIL
    return {k: E._option(brut.get(k), k, Q2.QUESTIONS[k])[0] if ouvert else None for k in Q1.CLASSES_REVENU}


def _lot(x: tuple[str, int, int]) -> list[tuple[int, str, str, dict[str, Any]]]:
    registre, k, n = x
    out = []
    with sqlite3.connect(f"file:{registre}?mode=ro", uri=True) as c:
        for i, modele, ids, rep in c.execute("SELECT id, modele, ids, reponse FROM appels WHERE etape = 'grille' AND etat = 'recu' AND id % ? = ?", (n, k)):
            rep = rep if rep[:1] == b"{" else zlib.decompress(rep)
            if b'"rev_modestes"' in rep:
                out.append((i, json.loads(ids)[0], "jev" if "jev" in modele else "pplx", classes(json.loads(rep))))
    return out


def lectures(registre: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Identifiant envoyé -> lecteur -> ses réponses sur les classes de revenu ; la dernière réponse reçue l'emporte."""
    with Pool(4) as pool:
        recus = [y for lot in pool.imap_unordered(_lot, [(registre.as_posix(), k, 8) for k in range(8)]) for y in lot]
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for _, f, lecteur, r in sorted(recus, key=lambda y: y[0]):
        out.setdefault(f, {})[lecteur] = r
    return out


def sensibilite(racine: Path) -> dict[str, Any]:
    """Si toutes les règles signalées comptaient en Économie, dans le sens de leur levier : mouvement de la place des candidats (borne haute)."""
    import grille_candidate_2027 as G
    lignes = G._lignes(racine)
    avant, apres, n = [], [], Counter()
    for p, r in lignes:
        e = Q2.calculer(r)[0]["eco"]
        avant.append(e)
        if e is None and regle_hors_eco(r):
            n[REGLES[r["levier"]]] += 1
            e = Q2.calculer({**r, "eco_marche": REGLES[r["levier"]], "eco_depense": "inchange", "eco_transfert": "neutre"})[0]["eco"]
        apres.append(e)
    a, b = G.positions(lignes, avant), G.positions(lignes, apres)
    d = [abs(b[c][0] - a[c][0]) for c in a]
    return {"creees": n["encadre"], "allegees": n["liberalise"], "max": round(max(d), 1), "moyen": round(sum(d) / len(d), 1)}


def extraire(racine: Path, base: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """(extrait, uid -> strate du contrôle). Les réponses de PPLX relues au registre doivent être celles de la base."""
    import commun_2027 as CO
    lus, revenus, strates, ecarts = lectures(racine / "donnees" / "appels_2027.sqlite"), {}, {}, 0
    for m in base["mesures"]:
        a, x = m.get("annotation") or {}, lus.get(CO.short_id(m["historique"].get("corpus_id") or "")) or {}
        if not str(a.get("methode")).startswith("q3") or len(x) != 2:
            continue
        if any(x["pplx"].get(k) != a["reponses"].get(k) for k in Q1.CLASSES_REVENU):
            ecarts += 1
            continue
        vus = sum(Q1.profil_revenu(y) is not None for y in x.values())
        strates[m["uid"]] = ("aucun", "un", "deux")[vus]
        if v := croiser(x["pplx"], x["jev"]):
            revenus[m["uid"]] = {"lu": _repere(m), "v": v}
    if ecarts:
        raise SystemExit(f"{ecarts} mesures : le registre et la base ne donnent pas la même lecture. Rien n'est écrit.")
    return {"version": 1, "revenus": revenus, "hors_eco": sensibilite(racine)}, strates


def verifier(avant: dict[str, Any], apres: dict[str, Any]) -> list[str]:
    """Tout ce qui a changé hors des trois axes de revenu, de `he` et des deux champs de `meta`."""
    permis, out = {"revenu_position", "revenu_effet", "revenu_redistrib", "income_direction"}, []
    for x, y in zip(avant["proposals"], apres["proposals"], strict=True):
        if {k: v for k, v in x.items() if k not in ("v", "he")} != {k: v for k, v in y.items() if k not in ("v", "he")} \
                or any(x["v"].get(k) != y["v"].get(k) for k in {*x["v"], *y["v"]} - permis):
            out.append(x["id"])
    meta = lambda e: {**{k: v for k, v in e["meta"].items() if k not in ("formules_q2", "q3_intermediaire")},   # noqa: E731
                      "f": {k: v for k, v in e["meta"]["formules_q2"].items() if k != "revenus"}}
    if meta(avant) != meta(apres) or {k: v for k, v in avant.items() if k not in ("proposals", "meta")} != {k: v for k, v in apres.items() if k not in ("proposals", "meta")}:
        out.append("hors des propositions")
    return out


def preparer(racine: Path) -> dict[str, Any]:
    lire = lambda n: json.loads((racine / "donnees" / n).read_text(encoding="utf-8"))   # noqa: E731
    base, avant, export = lire("base_2027.json"), lire("donnees_interface_2027.json"), lire("donnees_interface_2027.json")
    extrait, strates = extraire(racine, base)
    n = poser(export, base, extrait)
    if ecarts := verifier(avant, export):
        raise SystemExit(f"{len(ecarts)} changements imprévus : {ecarts[:5]}. Rien n'est écrit.")
    d = racine / SORTIE
    d.mkdir(parents=True, exist_ok=True)
    for nom, x in ((NOM, extrait), ("donnees_interface_2027.json", export), ("strates.json", strates)):
        (d / nom).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {**n, "hors_eco": extrait["hors_eco"]}


# --- controle a l'aveugle -----------------------------------------------------------------------------------------------
def tirer(racine: Path) -> dict[str, int]:
    import commun_2027 as C
    import masquage_2027 as MQ
    d = racine / SORTIE
    if (d / "cle.json").exists():
        raise SystemExit("Tirage déjà fait : il ne se refait pas.")
    lire = lambda f: json.loads(f.read_text(encoding="utf-8"))   # noqa: E731
    strates, reg = lire(d / "strates.json"), lire(racine / "donnees" / "candidats_2027.json")
    noms, exclus = C.blind_names(reg.get("candidates") or reg["candidats"]), set()
    for f in (Path("runs/essai_drex_q3_2027/exclus.txt"), Path("runs/essai_drex_q3_2027/tirage.json"), Path("runs/audit_contexte_2027/tirage.json"), Path("runs/essai_candidate_2027/tirage.json")):
        exclus |= set(re.findall(r"m-[\w-]+-\d{4}", (racine / f).read_text(encoding="utf-8")))
    lignes = {p["id"]: p for p in lire(d / "donnees_interface_2027.json")["proposals"] if not p.get("ro") and not p.get("revision") and p["id"] not in exclus}
    rnd, tires = random.Random(GRAINE), []
    for k, n in QUOTAS.items():
        choix = sorted(u for u in lignes if strates.get(u) == k and (k != "deux" or lignes[u]["v"].get("revenu_effet") is not None))
        tires += [(k, u) for u in rnd.sample(choix, n)]
    rnd.shuffle(tires)
    fiches = []
    for i, (_, u) in enumerate(tires, 1):
        p = lignes[u]
        cx = p.get("cx") or ""
        f = {"n": i, **{k: MQ.masquer_texte(v, frozenset(noms)) for k, v in (("t", p["title"]), ("d", p.get("desc") or ""), ("q", p.get("quote") or ""), ("p", cx if isinstance(cx, str) else ""))}}
        if MQ.fuites({k: f[k] for k in "tdqp"}, noms):
            raise SystemExit(f"Un nom reste visible dans le cas {i}.")
        fiches.append(f)
    page = (Path(__file__).parent / "web" / "controle_revenus_2027.html").read_text(encoding="utf-8")
    (d / "controle_revenus.html").write_text(page.replace("__DATA__", json.dumps(fiches, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
    (d / "cle.json").write_text(json.dumps([{"strate": k, "uid": u, "effet": lignes[u]["v"].get("revenu_effet"), "redistrib": lignes[u]["v"].get("revenu_redistrib")} for k, u in tires], indent=1), encoding="utf-8")
    return Counter(k for k, _ in tires)


def lire_reponses(texte: str) -> dict[int, str]:
    """« 1:ogm 2:n 3:? » : oui, gagnent (g), perdent (p) ou les deux (d), puis modestes (m), tous (t) ou aisés (a)."""
    texte = re.split(r"^Commentaires\s*$", texte, maxsplit=1, flags=re.M)[0]
    return {int(n): r for n, r in re.findall(r"\b(\d+):(o[gpd][mta]|n|\?)(?=\s|$)", texte)}


def decider(cle: list[dict[str, Any]], rep: dict[int, str]) -> dict[str, Any]:
    if manque := [i for i in range(1, len(cle) + 1) if i not in rep]:
        return {"decision": None, "manque": manque}
    oui, opposes = Counter(), Counter()
    for i, x in enumerate(cle, 1):
        r = rep[i]
        oui[x["strate"]] += r[0] == "o"
        if x["strate"] != "deux" or r[0] != "o" or r[1] == "d":
            continue
        effet = 1 if r[1] == "g" else -1
        opposes["revenu_effet"] += signe(x["effet"]) * effet < 0
        # gain des aisés ou perte des modestes : vers les aisés (+) ; l'inverse : vers les modestes (-)
        opposes["revenu_redistrib"] += signe(x["redistrib"]) * effet * {"m": -1, "t": 0, "a": 1}[r[2]] < 0
    ok = oui["aucun"] <= 2 and oui["deux"] >= 20
    return {"oui": {k: oui[k] for k in QUOTAS}, "sens_opposes": {k: opposes[k] for k in ("revenu_effet", "revenu_redistrib")},
            "decision": {"revenu_position": ok, **{k: ok and opposes[k] <= 2 for k in ("revenu_effet", "revenu_redistrib")}}}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("preparer", "tirer", "bilan", "activer"))
    ap.add_argument("--racine", type=Path, required=True)
    ap.add_argument("--reponses", type=Path)
    a = ap.parse_args(argv)
    racine = a.racine.resolve()
    if a.action in ("bilan", "activer"):
        d = racine / SORTIE
        b = decider(json.loads((d / "cle.json").read_text(encoding="utf-8")), lire_reponses(a.reponses.read_text(encoding="utf-8")))
        print(json.dumps(b, ensure_ascii=False, indent=1))
        if a.action == "activer":
            if not b["decision"]:
                raise SystemExit("Réponses incomplètes : rien n'est activé.")
            x = retenir(json.loads((d / NOM).read_text(encoding="utf-8")), b["decision"])
            (racine / "donnees" / NOM).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print("Extrait rangé ; le prochain export l'utilise. Axes de revenu : " + (", ".join(x["axes"]) or "aucun"))
        return 0
    print(json.dumps(preparer(racine) if a.action == "preparer" else tirer(racine), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
