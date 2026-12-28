#!/usr/bin/env python3
"""Conduite des lots du referentiel Q2 v8 : dossiers isoles, sceaux, tours, cloture. Gratuit, sans modele, sans reseau.

    python referentiel_organisation_2027.py etat    --racine DOSSIER            # ou en est chaque lot, qui doit faire quoi
    python referentiel_organisation_2027.py avancer --racine DOSSIER            # tout ce qui peut l'etre : rapprocher, ouvrir un tour, clore, ouvrir le lot suivant
    python referentiel_organisation_2027.py avancer --racine DOSSIER --sans-ouvrir   # la meme chose, sans ouvrir de nouveau lot
    python referentiel_organisation_2027.py ouvrir  --racine DOSSIER lot-01     # un lot precis, dans l'ordre
    python referentiel_organisation_2027.py clore   --racine DOSSIER            # fin du developpement : la confirmation peut s'ouvrir
    python referentiel_organisation_2027.py suspendre --racine DOSSIER --motif "..."   # retire les lots que personne n'a commences, n'en ouvre plus
    python referentiel_organisation_2027.py reprendre --racine DOSSIER

Chaque juge a, pour chaque lot, un dossier neuf hors du depot (`juge-<nom>-q2-v8-a15/<lot>/`) : les fiches de ce lot, le
questionnaire, les consignes, le verificateur, et rien d'autre. Aucune commande n'affiche une reponse : elles comptent seulement.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import questionnaire_q2_2027 as Q2
import referentiel_confrontation_2027 as CF
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR

NOTES = R.ICI / "docs/notes/referentiel_q2_v8_2027"
OUVERTS_MAX = 2                              # lots ouverts et pas encore clos
PAUSE_APRES, PAUSE_PART = 36, .10            # fiches de developpement closes ; part de fiches ou une meme condition reste indeterminee


# --- Lieux et ordre ---------------------------------------------------------------------------------------------------------
def ordre(racine: Path) -> list[str]:
    j = R.lire_json(racine / R.PARTAGE / "manifeste.json")["jeux"]
    return [*j["developpement"], *j["difficulte"], *j["confirmation_scellee"]]


def dossier_juge(base: Path, j: str, lot: str) -> Path:
    return base / f"juge-{j}-q2-v8-a15" / lot


def coller(j: str, lot: str) -> str:
    return (f"Tu es le juge « {j} ». Lis CONSIGNES.md dans ce dossier et applique-le : annote les fiches de lots/{lot}.json, contrôle ton retour, "
            "scelle-le, puis arrête-toi. N'ouvre rien hors de ce dossier, n'utilise ni autre modèle, ni sous-agent, ni web, ni appel facturé. "
            "Dans ton message de fin, donne seulement l'empreinte du sceau.\n")


def coller_tour(j: str, lot: str, n: int) -> str:
    return (f"Tu es le juge « {j} ». Les deux retours du lot {lot} sont scellés. Lis tour-{n}/CONSIGNES_TOUR.md et réponds à chaque point de "
            f"tour-{n}/a_discuter.json dans tour-{n}/avis.json, contrôle le fichier, puis arrête-toi. N'ouvre rien hors de ce dossier et ne modifie "
            "ni ton retour ni ton sceau. Dans ton message de fin, dis seulement que le tour est terminé.\n")


# --- Etat ---------------------------------------------------------------------------------------------------------------------
def situation(racine: Path, base: Path, lot: str) -> dict[str, Any]:
    conf, dossiers = racine / CF.DOSSIER / lot, {j: dossier_juge(base, j, lot) for j in RR.JUGES}
    s: dict[str, Any] = {"lot": lot, "tour": 0, "attend": []}
    if (conf / "reference.json").exists():
        return {**s, "etape": "clos"}
    if not any(d.exists() for d in dossiers.values()):
        return {**s, "etape": "pas ouvert"}
    if not (conf / "etat-00.json").exists():
        s["attend"] = [j for j, d in dossiers.items() if not (d / "sceaux" / f"{lot}.{j}.json").exists()]
        return {**s, "etape": "annotation" if s["attend"] else "à rapprocher"}
    s["tour"] = len(list(conf.glob("a_discuter-*.json")))
    s["attend"] = [j for j, d in dossiers.items() if not (d / f"tour-{s['tour']}" / "avis.json").exists()]
    return {**s, "etape": "discussion" if s["attend"] else "tour à rapprocher"}


def alerte(racine: Path) -> str | None:
    """Regle d'arret ecrite avant le lot 01 : une condition que les juges ne savent pas trancher sur plus d'une fiche sur dix."""
    noms = R.lire_json(racine / R.PARTAGE / "manifeste.json")["jeux"]["developpement"]
    refs = [x for n in noms if (x := R.lire_json(racine / CF.DOSSIER / n / "reference.json"))]
    fiches = [f for x in refs for f in x["fiches"].values()]
    if len(fiches) < PAUSE_APRES:
        return None
    flou = Counter(c for f in fiches for c in Q2.CONDITIONS if f["reponses"][c]["statut"] == CF.INDETERMINE)
    trop = [f"{c} ({n} fiches sur {len(fiches)})" for c, n in flou.most_common() if n > PAUSE_PART * len(fiches)]
    return f"PAUSE : condition trop souvent indéterminée, {', '.join(trop)}. À trancher par Olivier avant d'ouvrir un autre lot." if trop else None


# --- Actions ------------------------------------------------------------------------------------------------------------------
def suspendre(racine: Path, base: Path, motif: str) -> list[str]:
    """Retire les lots ouverts dont aucun fichier n'a bouge depuis l'envoi (dossiers des juges et copie partagee ; l'original prive
    reste) et bloque toute ouverture. Un lot commence par un juge arrete tout : rien n'est retire."""
    marque = racine / R.SORTIE / "suspension.json"
    if marque.exists():
        raise SystemExit("Déjà suspendu.")
    retires = [n for n in ordre(racine) if situation(racine, base, n)["etape"] not in ("pas ouvert", "clos")]
    for lot in retires:
        envoi = R.lire_json(racine / R.SORTIE / "envois" / f"{lot}.json")
        for j in RR.JUGES:
            d = dossier_juge(base, j, lot)
            if {str(p.relative_to(d)).replace("\\", "/"): R.sha(p) for p in d.rglob("*") if p.is_file()} != envoi[j]:
                raise SystemExit(f"{lot} : le dossier de {j} a changé depuis l'envoi, rien n'est retiré.")
    for lot in retires:
        for j in RR.JUGES:
            shutil.rmtree(dossier_juge(base, j, lot))
        for p in (racine / R.PARTAGE / "lots" / f"{lot}.json", racine / R.PARTAGE / "gabarits" / f"{lot}.vide.json"):
            p.unlink(missing_ok=True)
        envoi = racine / R.SORTIE / "envois" / f"{lot}.json"
        envoi.replace(envoi.with_name(f"{lot}.retire-{len(list(envoi.parent.glob(f'{lot}.retire-*.json'))) + 1}.json"))
    R.ecrire_json(marque, {"motif": motif, "lots_retires": retires})
    return retires


def ouvrir(racine: Path, base: Path, lot: str, malgre_pause: bool = False) -> dict[str, Path]:
    tous = ordre(racine)
    if s := R.lire_json(racine / R.SORTIE / "suspension.json"):
        raise SystemExit(f"SUSPENDU : {s['motif']}. Aucun lot ne s'ouvre avant `reprendre`.")
    if lot not in tous:
        raise SystemExit(f"Lot inconnu : {lot}. Dans l'ordre : {', '.join(tous)}")
    etapes = {n: situation(racine, base, n)["etape"] for n in tous}
    if etapes[lot] != "pas ouvert":
        raise SystemExit(f"{lot} : déjà ouvert ({etapes[lot]}).")
    avant = tous[:tous.index(lot)]
    if any(etapes[n] in ("pas ouvert", "annotation", "à rapprocher") for n in avant):
        raise SystemExit(f"{lot} : un lot précédent n'est pas encore scellé par les deux juges et rapproché.")
    if sum(etapes[n] != "clos" for n in avant) >= OUVERTS_MAX:
        raise SystemExit(f"{lot} : déjà {OUVERTS_MAX} lots en cours, en clore un d'abord.")
    if (a := alerte(racine)) and not malgre_pause:
        raise SystemExit(a)
    dossiers = {j: R.isole(dossier_juge(base, j, lot)) for j in RR.JUGES}
    R.publier(racine, [lot])
    partage, envois = racine / R.PARTAGE, {}
    for j, d in dossiers.items():
        for source, nom in ((partage / "questionnaire.json", "questionnaire.json"), (partage / "lots" / f"{lot}.json", f"lots/{lot}.json"),
                            (R.ICI / "referentiel_retour_2027.py", "verifier.py"), (NOTES / "CONSIGNES_LOTS.md", "CONSIGNES.md")):
            (d / nom).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, d / nom)
        (d / "A_COLLER.md").write_text(coller(j, lot), encoding="utf-8")
        for n in ("retour", "sceaux"):
            (d / n).mkdir()
        envois[j] = {str(p.relative_to(d)).replace("\\", "/"): R.sha(p) for p in sorted(d.rglob("*")) if p.is_file()}
    R.ecrire_json(racine / R.SORTIE / "envois" / f"{lot}.json", envois)   # ce que chaque juge a recu, au fichier pres
    return dossiers


def preparer_tour(racine: Path, base: Path, lot: str) -> int:
    """Depose le tour en cours chez chaque juge. 0 si le lot est clos."""
    conf = racine / CF.DOSSIER / lot
    points = sorted(conf.glob("a_discuter-*.json"))
    if (conf / "reference.json").exists():
        return 0
    n = len(points)
    for j in RR.JUGES:
        d = dossier_juge(base, j, lot) / f"tour-{n}"
        d.mkdir()
        shutil.copyfile(points[-1], d / "a_discuter.json")
        shutil.copyfile(NOTES / "CONSIGNES_TOUR.md", d / "CONSIGNES_TOUR.md")
        (d / "A_COLLER.md").write_text(coller_tour(j, lot, n), encoding="utf-8")
    return n


def rapprocher(racine: Path, base: Path, lot: str) -> str:
    """Les deux sceaux sont la : ils sont deposes dans le partage, puis les retours sont verifies et compares."""
    retours = {}
    for j in RR.JUGES:
        d, cible = dossier_juge(base, j, lot), racine / R.PARTAGE / "sceaux" / f"{lot}.{j}.json"
        source = d / "sceaux" / f"{lot}.{j}.json"
        if cible.exists() and cible.read_bytes() != source.read_bytes():
            raise SystemExit(f"{lot} : le sceau de {j} a changé depuis son dépôt.")
        retours[j] = d / "retour" / f"{lot}.json"
        if not retours[j].exists() or not RR.conforme(retours[j], RR.lire(source)):
            raise SystemExit(f"{lot} : le retour de {j} manque ou ne correspond pas à son sceau.")
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, cible)
    message = CF.ouvrir_lot(racine, lot, retours)
    preparer_tour(racine, base, lot)
    return message


def tour_suivant(racine: Path, base: Path, lot: str, n: int) -> str:
    avis = {j: dossier_juge(base, j, lot) / f"tour-{n}" / "avis.json" for j in RR.JUGES}
    try:
        message = CF.avancer_lot(racine, lot, avis)
    except ValueError as exc:
        raise SystemExit(f"{lot}, tour {n} : avis incomplets.\n{exc}") from None
    for j, f in avis.items():
        shutil.copyfile(f, racine / CF.DOSSIER / lot / f"avis-{j}-{n:02d}.json")
    preparer_tour(racine, base, lot)
    return message


def avancer(racine: Path, base: Path, sans_ouvrir: bool = False) -> list[str]:
    """`sans_ouvrir` : rapproche, prepare les tours et clot, mais le lot suivant reste ferme."""
    out = []
    for lot in ordre(racine):
        s = situation(racine, base, lot)
        if s["etape"] == "à rapprocher":
            out.append(f"{lot} : {rapprocher(racine, base, lot)}")
        elif s["etape"] == "tour à rapprocher":
            out.append(f"{lot} : {tour_suivant(racine, base, lot, s['tour'])}")
    suivant = next((n for n in ordre(racine) if situation(racine, base, n)["etape"] == "pas ouvert"), None)
    if suivant and sans_ouvrir:
        out.append(f"{suivant} : laissé fermé.")
    elif suivant:
        try:
            ouvrir(racine, base, suivant)
            out.append(f"{suivant} : ouvert.")
        except SystemExit as exc:   # pas encore le moment : la raison est dite, rien n'est force
            out.append(str(exc))
    return out


def tableau(racine: Path, base: Path) -> list[str]:
    s = R.lire_json(racine / R.SORTIE / "suspension.json")
    out = [f"SUSPENDU : {s['motif']}"] if s else []
    for lot in ordre(racine):
        s = situation(racine, base, lot)
        quoi = {"annotation": "à annoter et sceller par", "discussion": f"tour {s['tour']}, avis attendu de"}.get(s["etape"])
        out.append(f"{lot:14} {s['etape'] if not quoi else quoi + ' ' + ' et '.join(s['attend'])}")
        out += [f"{'':14}   {dossier_juge(base, j, lot)}" for j in s["attend"]]
    if a := alerte(racine):
        out.append(a)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("etat", "ouvrir", "avancer", "clore", "suspendre", "reprendre"))
    p.add_argument("lot", nargs="?")
    p.add_argument("--racine", required=True, type=Path)
    p.add_argument("--juges", type=Path, help="dossier qui recoit ceux des juges (defaut : deux niveaux au-dessus de la racine)")
    p.add_argument("--motif", help="raison de la suspension")
    p.add_argument("--sans-ouvrir", action="store_true", help="avancer sans ouvrir le lot suivant")
    p.add_argument("--malgre-pause", action="store_true", help="ouvrir malgre la regle d'arret, apres decision d'Olivier")
    a = p.parse_args()
    racine = a.racine.resolve()
    base = (a.juges or racine.parents[1]).resolve()
    if a.action == "ouvrir":
        if not a.lot:
            p.error("lot a ouvrir")
        for j, d in ouvrir(racine, base, a.lot, a.malgre_pause).items():
            print(f"{j} : {d}")
    elif a.action == "suspendre":
        if not a.motif:
            p.error("--motif")
        print(f"Suspendu. Lots retirés : {', '.join(suspendre(racine, base, a.motif)) or 'aucun'}.")
    elif a.action == "reprendre":
        (racine / R.SORTIE / "suspension.json").unlink()
        print("Reprise : `ouvrir` ou `avancer` ouvre le lot suivant.")
    elif a.action == "clore":
        CF.clore_developpement(racine)
        print("Développement clos : la confirmation peut s'ouvrir.")
    else:
        if a.action == "avancer":
            print("\n".join(avancer(racine, base, a.sans_ouvrir)) + "\n")
        print("\n".join(tableau(racine, base)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
