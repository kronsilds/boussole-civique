#!/usr/bin/env python3
"""Retour d'un juge du referentiel Q2 v8 : gabarit, verification, sceau. Bibliotheque standard seule ; ce fichier est copie
tel quel dans le dossier partage sous le nom `verifier.py`, a cote de `questionnaire.json`.

    python verifier.py gabarit  lots/pilote-01.json mon-retour.json      # fichier vide a remplir (aucune reponse proposee)
    python verifier.py verifier lots/pilote-01.json mon-retour.json      # controle du format et des appuis ; n'ecrit rien
    python verifier.py sceller  lots/pilote-01.json mon-retour.json      # verifie, puis depose l'empreinte dans sceaux/
    python verifier.py avis     lots/pilote-01.json mes-avis.json --points a_discuter.json   # apres les deux sceaux

Le retour reste chez le juge. Seul le sceau est depose dans le dossier partage : il ne contient aucune reponse.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORMAT = "referentiel-q2-v8/retour/1"
JUGES = ("dot", "claude")
OUI, NON, INDETERMINE = "oui", "non", "indetermine"
CERTITUDES = ("sure", "probable", "incertaine")
CHAMPS = ("title", "description", "quote", "passage", "lexique")
EXTRACTIONS, SUFFISANCES = ("saine", "douteuse", "inexploitable"), ("oui", "en_partie", "non")
CASE = {"reponse": None, "certitude": None, "autre_possible": None, "appui": None, "motif": None}
MOTIF_MAX = 400


def lire(p: Path) -> Any:
    def uniques(paires: list[tuple[str, Any]]) -> dict[str, Any]:
        d = dict(paires)
        if len(d) != len(paires):
            raise ValueError(f"Cle repetee dans {p.name} : {sorted({k for k, _ in paires if [a for a, _ in paires].count(k) > 1})}")
        return d
    return json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=uniques)


def empreinte(x: Any) -> str:
    """Empreinte d'un contenu JSON, independante des espaces et de l'ordre des cles."""
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def empreinte_lot(lot: dict[str, Any]) -> str:
    return empreinte({k: v for k, v in lot.items() if k != "empreinte"})


# --- Quelles questions se posent ------------------------------------------------------------------------------------------
def posee(q: dict[str, Any], reponse_condition, reponse_question) -> bool:
    """La question se pose si l'une de ses conditions est remplie et, pour le complement, si la question dont il depend a une
    des reponses prevues."""
    si, et = q.get("si") or [], q.get("et")
    return (not si or any(reponse_condition(c) == OUI for c in si)) and (not et or reponse_question(et["question"]) in et["dans"])


def _rep(cases: Any, k: str) -> Any:
    x = (cases or {}).get(k)
    return x.get("reponse") if isinstance(x, dict) else None


def a_repondre(fiche: dict[str, Any], questionnaire: dict[str, Any]) -> set[str]:
    return {k for k, q in questionnaire["questions"].items()
            if posee(q, lambda c: _rep(fiche.get("conditions"), c), lambda k2: _rep(fiche.get("reponses"), k2))}


def a_repondre_si_ouvert(fiche: dict[str, Any], questionnaire: dict[str, Any]) -> set[str]:
    """Questions des blocs fermes sans certitude, ou laisses indetermines : elles sont lues comme si le bloc etait ouvert."""
    conds = fiche.get("conditions") or {}
    doute = {c for c, x in conds.items() if isinstance(x, dict) and (x.get("reponse") == INDETERMINE or (
        x.get("reponse") == NON and x.get("certitude") != "sure"))}
    ouvertes = a_repondre(fiche, questionnaire)
    return {k for k, q in questionnaire["questions"].items() if k not in ouvertes and set(q.get("si") or []) & doute
            and posee(q, lambda c: OUI if c in doute else _rep(conds, c), lambda k2: _rep(fiche.get("si_ouvert"), k2))}


# --- Appuis ---------------------------------------------------------------------------------------------------------------
_SIGNES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "“": '"', "”": '"', "\u00a0": " ", "\u202f": " ", "\u2009": " ", "–": "-", "—": "-", "‑": "-"})


def plat(t: str) -> str:
    return re.sub(r"\s+", " ", t.translate(_SIGNES)).strip()


def texte_du_champ(texte: dict[str, Any], champ: str) -> str:
    v = texte.get(champ)
    return plat(v) if isinstance(v, str) else plat(json.dumps(v, ensure_ascii=False)) if v else ""


def champ_appui(texte: dict[str, Any], appui: Any) -> str | None:
    """Premier champ qui contient l'extrait, a la typographie pres. Une coupe s'ecrit […] ou … ; ses morceaux doivent se
    suivre dans le meme champ."""
    if not isinstance(appui, str):
        return None
    morceaux = [plat(m) for m in re.split(r"\[…\]|\[\.\.\.\]|…|\.\.\.", appui)]
    morceaux = [m.strip(' "«»') for m in morceaux if len(m.strip(' "«»')) >= 3]
    if not morceaux:
        return None
    for champ in CHAMPS:
        t, debut = texte_du_champ(texte, champ), 0
        for m in morceaux:
            debut = t.find(m, debut)
            if debut < 0:
                break
            debut += len(m)
        else:
            return champ
    return None


# --- Gabarit et verification ----------------------------------------------------------------------------------------------
def gabarit(lot: dict[str, Any], questionnaire: dict[str, Any]) -> dict[str, Any]:
    return {"format": FORMAT, "lot": lot["lot"], "empreinte_lot": lot["empreinte"], "juge": None, "modele": None,
            "fiches": [{"id": f["id"], "conditions": {c: dict(CASE) for c in questionnaire["conditions"]},
                        "reponses": {k: dict(CASE) for k in questionnaire["questions"]}, "si_ouvert": {},
                        "extraction": {"etat": None, "motif": None}, "texte_suffisant": {"reponse": None, "manque": None},
                        "auteur_reconnu": None, "remarque": None} for f in lot["fiches"]]}


def _case(x: Any, options: set[str], defaut: set[str], texte: dict[str, Any], stricte: bool) -> list[str]:
    """`stricte` : appui et motif exiges (reponse scellee principale) ; sinon seulement s'ils sont donnes."""
    if not isinstance(x, dict):
        return ["reponse absente"]
    e, r, c = [], x.get("reponse"), x.get("certitude")
    if set(x) - set(CASE):
        e.append(f"champs inconnus {sorted(set(x) - set(CASE))}")
    if r not in options | {INDETERMINE}:
        return [*e, f"reponse hors options : {r!r}"]
    if c not in CERTITUDES:
        e.append(f"certitude inconnue : {c!r}")
    autre, appui, motif = x.get("autre_possible"), x.get("appui"), x.get("motif")
    if autre is not None and (autre not in options or autre == r):
        e.append(f"autre_possible hors options ou egale a la reponse : {autre!r}")
    if c == "incertaine" and autre is None and r != INDETERMINE and len(options) > 2:
        e.append("reponse incertaine sans autre_possible")
    if appui is not None and champ_appui(texte, appui) is None:
        e.append(f"appui introuvable dans la fiche : {str(appui)[:80]!r}")
    if motif is not None and (not isinstance(motif, str) or len(motif) > MOTIF_MAX):
        e.append(f"motif de plus de {MOTIF_MAX} caracteres")
    if stricte:
        if appui is None and r != INDETERMINE and r not in defaut:
            e.append("appui manquant")
        if not (isinstance(motif, str) and motif.strip()) and (r == INDETERMINE or r not in defaut or c != "sure"):
            e.append("motif manquant")
    return e


def verifier(retour: dict[str, Any], lot: dict[str, Any], questionnaire: dict[str, Any]) -> list[str]:
    """Liste des erreurs, vide si le retour est complet et bien forme."""
    e = []
    if empreinte_lot(lot) != lot.get("empreinte") or lot.get("questionnaire") != questionnaire.get("empreinte"):
        return ["Le lot ou le questionnaire a ete modifie depuis sa publication."]
    for k, v in (("format", FORMAT), ("lot", lot["lot"]), ("empreinte_lot", lot["empreinte"])):
        if retour.get(k) != v:
            e.append(f"{k} : {retour.get(k)!r} au lieu de {v!r}")
    if retour.get("juge") not in JUGES:
        e.append(f"juge : l'un de {', '.join(JUGES)}")
    if not (isinstance(retour.get("modele"), str) and retour["modele"].strip()):
        e.append("modele : nom du modele et effort attendus")
    textes = {f["id"]: f["texte"] for f in lot["fiches"]}
    recues = [f.get("id") for f in retour.get("fiches") or [] if isinstance(f, dict)]
    if sorted(map(str, recues)) != sorted(textes):
        e.append(f"fiches : manquent {sorted(set(textes) - set(recues))}, en trop ou repetees {sorted(str(i) for i in recues if i not in textes or recues.count(i) > 1)}")
    for f in retour.get("fiches") or []:
        if not isinstance(f, dict) or f.get("id") not in textes:
            continue
        t, dit = textes[f["id"]], lambda k, ms, i=f["id"]: e.extend(f"{i} · {k} : {m}" for m in ms)
        for c in questionnaire["conditions"]:
            dit(c, _case((f.get("conditions") or {}).get(c), {OUI, NON}, {NON}, t, True))
        posees, doutes = a_repondre(f, questionnaire), a_repondre_si_ouvert(f, questionnaire)
        for bloc, attendues, stricte in (("reponses", posees, True), ("si_ouvert", doutes, False)):
            donnees = f.get(bloc) or {}
            for k in sorted(set(donnees) - set(questionnaire["questions"])):
                dit(k, ["question inconnue"])
            for k, q in questionnaire["questions"].items():
                if k in attendues:
                    dit(f"{bloc}.{k}", _case(donnees.get(k), set(q["options"]), set(q["par_defaut"]), t, stricte))
                elif _rep(donnees, k) is not None:
                    dit(f"{bloc}.{k}", ["la question ne se pose pas : laisser null"])
        x = f.get("extraction") or {}
        if x.get("etat") not in EXTRACTIONS or (x.get("etat") != "saine" and not x.get("motif")):
            dit("extraction", [f"etat parmi {EXTRACTIONS}, avec un motif s'il n'est pas « saine »"])
        s = f.get("texte_suffisant") or {}
        if s.get("reponse") not in SUFFISANCES or (s.get("reponse") != "oui" and not s.get("manque")):
            dit("texte_suffisant", [f"reponse parmi {SUFFISANCES}, et ce qui manque si ce n'est pas « oui »"])
        if not isinstance(f.get("auteur_reconnu"), bool):
            dit("auteur_reconnu", ["true ou false"])
    return e


# --- Sceau ----------------------------------------------------------------------------------------------------------------
def verifier_avis(avis: Any, points: set[str], lot: dict[str, Any], questionnaire: dict[str, Any]) -> list[str]:
    """Avis d'un tour de discussion : point « fiche|question » -> case. Une reponse motivee a chaque point ouvert, meme maintenue ;
    un appui pour toute reponse qui n'est pas l'option par defaut."""
    if not isinstance(avis, dict):
        return ["avis : un objet point -> reponse est attendu"]
    textes, e = {f["id"]: f["texte"] for f in lot["fiches"]}, []
    if set(avis) != points:
        e.append(f"manquent {sorted(points - set(avis))[:5]}, en trop {sorted(set(avis) - points)[:5]}")
    for cle in sorted(points & set(avis)):
        i, k = cle.split("|")
        q, x = questionnaire["questions"].get(k), avis[cle]
        options, defaut = (set(q["options"]), set(q["par_defaut"])) if q else ({OUI, NON}, {NON})
        e += [f"{cle} : {m}" for m in _case(x, options, defaut, textes[i], True)]
        if isinstance(x, dict) and not str(x.get("motif") or "").strip() and f"{cle} : motif manquant" not in e:
            e.append(f"{cle} : motif manquant")
    return e


def sceau(chemin: Path, retour: dict[str, Any]) -> dict[str, Any]:
    octets = chemin.read_bytes()
    return {"lot": retour["lot"], "juge": retour["juge"], "modele": retour["modele"], "fiches": len(retour["fiches"]),
            "sha256": hashlib.sha256(octets).hexdigest(), "octets": len(octets), "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def conforme(chemin: Path, s: dict[str, Any]) -> bool:
    return hashlib.sha256(chemin.read_bytes()).hexdigest() == s["sha256"]


def main() -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    ici = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("gabarit", "verifier", "sceller", "avis"))
    p.add_argument("lot", type=Path)
    p.add_argument("retour", type=Path)
    p.add_argument("--questionnaire", type=Path, default=ici / "questionnaire.json")
    p.add_argument("--sceaux", type=Path, default=ici / "sceaux")
    p.add_argument("--points", type=Path, help="points a discuter (action avis)")
    a = p.parse_args()
    lot, questionnaire = lire(a.lot), lire(a.questionnaire)
    if a.action == "gabarit":
        if a.retour.exists():
            raise SystemExit(f"{a.retour} existe deja : rien n'est ecrase.")
        a.retour.write_text(json.dumps(gabarit(lot, questionnaire), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Gabarit vide : {a.retour}")
        return 0
    try:
        retour = lire(a.retour)
    except ValueError as exc:
        raise SystemExit(f"JSON illisible : {exc}") from None
    if a.action == "avis":
        if not a.points:
            p.error("--points a_discuter.json")
        erreurs = verifier_avis(retour, {x["point"] for x in lire(a.points)["points"]}, lot, questionnaire)
        print("\n".join(erreurs[:200]) if erreurs else f"{len(retour)} avis complets, format et appuis valables.")
        return 1 if erreurs else 0
    erreurs = verifier(retour, lot, questionnaire)
    if erreurs:
        print("\n".join(erreurs[:200]))
        print(f"{len(erreurs)} erreur(s). Rien n'est scelle.")
        return 1
    print(f"{len(retour['fiches'])} fiches completes, format et appuis valables.")
    if a.action == "sceller":
        cible = a.sceaux / f"{retour['lot']}.{retour['juge']}.json"
        if cible.exists():
            raise SystemExit(f"Sceau deja depose ({cible.name}) : un retour scelle ne se remplace pas.")
        a.sceaux.mkdir(parents=True, exist_ok=True)
        s = sceau(a.retour, retour)
        cible.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Sceau depose : {cible.name}, SHA-256 {s['sha256']}. Ne plus modifier le retour ; ne pas le montrer avant l'autre sceau.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
