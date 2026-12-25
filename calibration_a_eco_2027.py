#!/usr/bin/env python3
"""A15 : calibration du nouveau texte de `a_eco` par les deux juges, sur des fiches neuves hors du tirage. Gratuit, aucun appel
de modele, rien d'ecrit hors de `runs/referentiel_q2_v8/calibration_a15/` et des dossiers des juges.
Regle ecrite avant le tirage : docs/notes/referentiel_q2_v8_2027/a15/calibration.md.

    python calibration_a_eco_2027.py tirer     --racine DOSSIER            # une seule fois : serie 1 et serie de reserve
    python calibration_a_eco_2027.py controler --racine DOSSIER            # refait le tirage, cherche fuites et recoupements
    python calibration_a_eco_2027.py ouvrir    --racine DOSSIER [--serie 1]  # fige les deux textes, cree deux dossiers par juge
    python calibration_a_eco_2027.py comparer  --racine DOSSIER [--serie 1]  # apres les quatre sceaux

Aucune commande n'affiche une fiche ni une reponse : elles comptent seulement.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import secrets
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import essai_q2_2027 as E
import etalons_a_eco_2027 as A15
import questionnaire_q2_2027 as Q2
import referentiel_organisation_2027 as O
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR

DOSSIER = R.ORIGINE / "calibration_a15"
PRIVE = DOSSIER / "prive_ne_pas_ouvrir"
GRAINE, SERIES, PAR_FAMILLE = 20261226, ("1", "2"), 4
VERSIONS, PASSES = ("ancien", "nouveau"), ("a", "b")
# Criteres ecrits le 25 decembre, avant le tirage (a15/amendement.md)
ACCORDS_MIN, INDETERMINEES_MAX, ECARTS_NOTE_MAX = 21, 1, 2


# --- Familles : mots du titre et de la description. Elles enrichissent le tirage en cas frontiere, elles ne disent pas la reponse.
def _m(motif: str) -> re.Pattern[str]:
    return re.compile(motif, re.I)


ARGENT = _m(r"\d[\d  .,]*\s?(?:€|euros?\b|milliards?\b|Md|M€|millions? d['’]euros)|\bbudgets?\b|\bbudgétaires?\b|\bcrédits\b(?! d['’]impôt)|\brecrut|"
            r"\bcré(?:er|ation) (?:de |d['’]|des )?(?:\d[\d  ]* )?(?:nouveaux |nouvelles )?(?:postes?|places?|emplois publics)|\beffectifs\b|"
            r"\binvesti(?:r|ssements?)\b|\bfinance(?:r|ments?)\b|\bfonds (?:de|d['’]|national|pour|public)|"
            r"\bmoyens (?:humains|financiers|supplémentaires|dédiés|budgétaires|accrus|matériels|de|du|des|alloués|consacrés)\b|\bsubvention")
GESTION = _m(r"\b(?:re)?nationalis(?:er|ations?|é|ée|és|ées)\b|\bprivatis|\bpôles? publics?\b|\brégies? publiques?|\bmonopole|\bconcessions?\b|"
             r"délégations? de service public|partenariats? public|\bouverture à la concurrence|\bpropriété publique|\bgestion publique|"
             r"\b(?:créer|instaurer|bâtir|construire|mettre en place|recréer) un (?:grand |véritable |nouveau )?service public|\bsous contrôle public|"
             r"\bremunicipalis|\bsocialis(?:er|ation)\b|\bcapital public|\bparticipations? de l['’]État")
COUT = _m(r"\bcontrôles\b|\bcontrôler\b|\bcontrôle (?:annuel|renforcé|régulier|systématique|technique)|\bform(?:er|ations?)\b|\bsensibilis|"
          r"\bcampagnes? (?:de|d['’]|nationale)|\bobservatoires?\b|\bautorité (?:indépendante|nationale|administrative|de (?:contrôle|régulation|sûreté))|"
          r"\bagences?\b|\bplateformes? (?:unique|nationale|publique|numérique)|\bguichets? uniques?|\brapports? annuels?|\bévalu(?:er|ation)|\baudits?\b|"
          r"\brendre obligatoire|\bcoordination\b|\bréférents?\b|\bcomités?\b|\bcommissions? (?:d['’]enquête|nationale|indépendante)|\bregistres?\b|\bcartographi")
ACTE = _m(r"\b(?:créer|création|instaurer|instauration|mettre en place|interdire|interdiction|supprimer|suppression|abroger|abrogation|imposer|taxer|"
          r"revaloris\w+|index(?:er|ation)|plafonn\w+|rembours\w+|exonér\w+|expropri\w+|pénalis\w+|sanctionn\w+|obliger|fixer|rétabli\w+|construire|installer|"
          r"adopter une loi|compenser|réforme[rs]?|conditionner|moratoire|abaisser|doubler|tripler|généraliser)\b")
TRANCHE = _m(r"\bdépenses? publiques?\b|\bdette\b|\bdéficits?\b|\bdésendett|\btout[- ]marché|\blois? du marché|"
             r"\blogiques? (?:de |du )?(?:marché|marchande|profit|rentabilité)|\bservices? publics?\b|\btransports? (?:publics?|collectifs?|en commun)|"
             r"\bhôpital public|\bécole publique|\bprotection sociale|\bsécurité sociale\b|\bdroit (?:au|à la|à l['’]|opposable|fondamental)|\bbiens? communs?|"
             r"\bpouvoir d['’]achat|\bpartage des richesses|\bredistribu|\bcompétitivité|\bliberté d['’]entreprendre|\bassistanat|\bbureaucratie|\bnormes\b|"
             r"\bÉtat[- ]providence|\bprotectionnis")
RESULTAT = _m(r"\bobjectifs?\b|\batteindre\b|\ben finir avec|\bmettre fin (?:à|aux?)\b|\bfaire de la France|\bfaire reculer|\béradiqu|\bzéro\b|\brésorber|"
              r"\brelever le niveau|\brehausser|\baméliorer\b|\breconquérir|\bretrouver\b|\bredevenir|\bplein[- ]emploi|\blutter contre|\bgarantir\b|"
              r"\bréduire (?:les inégalités|la pauvreté|le chômage|les délais|la fracture|l['’]échec|les écarts)|\d+ ?% (?:de|d['’]|des)")
HORS_SOCIAL = {"securite", "defense", "ecologie", "culture", "institutions", "international", "europe", "immigration", "energie", "numerique",
               "agriculture", "outre_mer"}
FAMILLES = ("resultat", "tranche", "argent", "cout", "gestion", "temoin")


def famille(theme: str | None, texte: dict[str, Any]) -> str | None:
    """Premiere famille remplie. None : argent annonce dans un domaine social, que le texte actuel ouvre deja sans doute."""
    t = " \n".join(str(texte.get(k) or "") for k in ("title", "description"))
    if GESTION.search(t):
        return "gestion"
    if ARGENT.search(t):
        return "argent" if theme in HORS_SOCIAL else None
    if COUT.search(t):
        return "cout"
    if not ACTE.search(t):
        if TRANCHE.search(t):
            return "tranche"
        if RESULTAT.search(t):
            return "resultat"
    return "temoin"


# --- Tirage -----------------------------------------------------------------------------------------------------------------
def tirer(lignes: dict[str, dict[str, Any]], textes: dict[str, dict[str, Any]], pris: set[str]) -> dict[str, Any]:
    """Quatre fiches par famille et par serie, toutes d'auteurs differents dans une famille ; ni du tirage, ni de ses passages, ni de ses
    grappes, ni deja vues. La reserve est tiree en meme temps : elle ne pourra pas etre choisie d'apres les premiers resultats."""
    grappes = {lignes[u].get("grappe") for u in pris}
    libres = sorted(u for u, x in lignes.items() if x["exclue"] is None and u not in pris and x.get("grappe") not in grappes and u in textes)
    fam = {u: famille(lignes[u]["theme"], textes[u]) for u in libres}
    lieux, series = [lignes[u]["lieu"] for u in pris], {s: {} for s in SERIES}
    for f in FAMILLES:
        vivier = [u for u in libres if fam[u] == f]
        random.Random(f"{GRAINE}/{f}").shuffle(vivier)
        choisis: list[str] = []
        for u in vivier:
            if len(choisis) == PAR_FAMILLE * len(SERIES):
                break
            if lignes[u]["candidat"] not in {lignes[v]["candidat"] for v in choisis} and not any(R.meme_passage(lignes[u]["lieu"], x) for x in lieux):
                choisis.append(u)
                lieux.append(lignes[u]["lieu"])
        if len(choisis) < PAR_FAMILLE * len(SERIES):
            raise SystemExit(f"Famille {f} : {len(choisis)} fiches seulement.")
        for i, u in enumerate(choisis):
            series[SERIES[i // PAR_FAMILLE]][u] = f
    return {"graine": GRAINE, "vivier": dict(Counter(str(x) for x in fam.values())), "series": series}


def preparer(racine: Path) -> dict[str, Any]:
    if (racine / PRIVE / "tirage.json").exists():
        raise SystemExit("Tirage déjà fait : il ne se refait pas. `controler` le vérifie.")
    d = R.charger(racine)
    lignes, pris = _sondage(racine)
    tirage = tirer(lignes, _textes(d, lignes), pris)
    uids = [u for s in tirage["series"].values() for u in s]
    R.ecrire_json(racine / PRIVE / "items.json", {u: d["mesures"][u]["item"] for u in uids})
    R.ecrire_json(racine / PRIVE / "noms.json", sorted(d["noms"]))
    R.ecrire_json(racine / PRIVE / "tirage.json", tirage)
    return tirage


def _sondage(racine: Path) -> tuple[dict[str, Any], set[str]]:
    prive = racine / R.ORIGINE / "prive_ne_pas_ouvrir"
    return R.lire_json(prive / "base_de_sondage.json")["lignes"], set(R.lire_json(prive / "tirage.json")["fiches"])


def dossier_juge(base: Path, j: str, lot: str) -> Path:
    return base / f"juge-{j}-q2-v8" / lot


def _textes(d: dict[str, Any], lignes: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Textes identiques a ceux de la base de sondage ; une mesure modifiee depuis n'entre pas."""
    out = {}
    for u, m in d["mesures"].items():
        t = R.texte_lu(m["item"])
        if u in lignes and RR.empreinte(t)[:16] == lignes[u]["texte"]:
            out[u] = t
    return out


def controler(racine: Path) -> dict[str, Any]:
    d, (lignes, pris) = R.charger(racine), _sondage(racine)
    tirage, items, textes = R.lire_json(racine / PRIVE / "tirage.json"), R.lire_json(racine / PRIVE / "items.json"), _textes(d, lignes)
    ecarts = [] if json.loads(json.dumps(tirer(lignes, textes, pris))) == tirage else ["le tirage ne se refait pas"]
    uids = [u for s in tirage["series"].values() for u in s]
    ecarts += [f"{len(pris & set(uids))} fiche(s) du tirage principal"] if pris & set(uids) else []
    ecarts += ["fiche en double"] if len(uids) != len(set(uids)) else []
    ecarts += ["texte différent de la base"] if any(d["mesures"][u]["item"] != items[u] for u in uids) else []
    tous = [*pris, *uids]
    ecarts += ["même passage qu'une autre fiche"] if any(R.meme_passage(lignes[a]["lieu"], lignes[b]["lieu"]) for a in uids for b in tous if a != b) else []
    lot = R.fabriquer_lot("controle", uids, items, "00" * 16, "")
    f = R.fuites(lot, set(R.lire_json(racine / PRIVE / "noms.json")))
    ecarts += f["bloquantes"]
    if ecarts:
        raise SystemExit("\n".join(ecarts))
    return {"fiches": len(uids), "auteurs": len({lignes[u]["candidat"] for u in uids}), "themes": len({lignes[u]["theme"] for u in uids}),
            "vivier": tirage["vivier"], "mentions_residuelles": len(f["residuelles"])}


# --- Les deux textes --------------------------------------------------------------------------------------------------------
def questionnaire(version: str, proposition: dict[str, Any]) -> dict[str, Any]:
    """Le questionnaire des juges, reduit a `a_eco` et aux quatre questions qu'elle ouvre. Rien n'y dit de quelle version il s'agit."""
    q = R.questionnaire()
    cles = [k for k, x in q["questions"].items() if x["si"] == ["a_eco"]]
    if set(cles) != set(A15.QUESTIONS):
        raise SystemExit(f"Questions ouvertes par a_eco : {cles}")
    g, questions = E.gel_v8(), {k: json.loads(json.dumps(q["questions"][k])) for k in cles}   # ancien texte : v8 d'origine, figee
    condition = {"question": g["questions_decision"]["a_eco"]["instructions"], "oui": g["conditions"]["a_eco"]["oui"], "non": g["conditions"]["a_eco"]["non"]}
    for k in Q2.POIDS_ECO:
        questions[k]["options"] = dict(g["questions"][k]["options"])
    if version == "nouveau":
        t = proposition["textes"]["a_eco"]
        condition = {"question": E.PREFIXE + t["question"] + (E.RAPPEL_CONDITION if t["rappel_general"] else ""), "oui": t["oui"], "non": t["non"]}
        for k, x in proposition["textes"].items():
            if k != "a_eco":
                if not set(x["options"]) <= set(questions[k]["options"]):
                    raise SystemExit(f"{k} : clé d'option nouvelle")
                questions[k]["options"].update(x["options"])
    out = {"format": q["format"], "methode": "a_eco", "regles": q["regles"], "conditions": {"a_eco": condition}, "questions": questions}
    return {**out, "empreinte": RR.empreinte(out)}


def consignes() -> str:
    t = (O.NOTES / "CONSIGNES_LOTS.md").read_text(encoding="utf-8")
    for avant, apres in (("13 conditions, 36 questions, leurs options", "une condition, quatre questions, leurs options"),
                         ("Réponds `oui` ou `non` aux 13 conditions.", "Réponds `oui` ou `non` à la condition."),
                         ("Mets-y les 13 conditions de chaque fiche", "Mets-y la condition de chaque fiche")):
        if t.count(avant) != 1:
            raise SystemExit(f"CONSIGNES_LOTS.md : « {avant} » introuvable")
        t = t.replace(avant, apres)
    return t


# --- Envoi aux juges ----------------------------------------------------------------------------------------------------------
def nom_lot(serie: str, passe: str) -> str:
    return f"calibration-{serie}{passe}"


def ouvrir(racine: Path, base: Path, serie: str) -> list[Path]:
    """Deux dossiers par juge, un par texte, dans un ordre inverse d'un juge a l'autre. Les textes sont figes ici."""
    x, tirage, items = A15.lire(), R.lire_json(racine / PRIVE / "tirage.json"), R.lire_json(racine / PRIVE / "items.json")
    if not x.get("sens_valide") or not x.get("redaction_arretee"):
        raise SystemExit("Le sens (D1 à D4) et la rédaction doivent être arrêtés avant d'ouvrir (a15/proposition.json).")
    if (racine / PRIVE / f"envoi-{serie}.json").exists():
        raise SystemExit(f"Série {serie} déjà ouverte.")
    if serie != SERIES[0] and not (racine / DOSSIER / f"comparaison-{SERIES[0]}.json").exists():
        raise SystemExit("La série de réserve ne s'ouvre qu'après la comparaison de la première.")
    qs, noms = {v: questionnaire(v, x) for v in VERSIONS}, set(R.lire_json(racine / PRIVE / "noms.json"))
    premier = secrets.choice(VERSIONS)
    ordre = {j: (premier, *(v for v in VERSIONS if v != premier))[:: 1 if i == 0 else -1] for i, j in enumerate(RR.JUGES)}
    envoi: dict[str, Any] = {"serie": serie, "questionnaires": qs, "ordre": {j: list(o) for j, o in ordre.items()}, "sels": {}, "envois": {}}
    dossiers = {(j, p): R.isole(dossier_juge(base, j, nom_lot(serie, p))) for j in RR.JUGES for p in PASSES}
    if f := R.fuites(R.fabriquer_lot("controle", list(tirage["series"][serie]), items, "00" * 16, ""), noms)["bloquantes"]:
        raise SystemExit(f"Fuite d'identité : {f}")
    for (j, p), d in dossiers.items():
        version, lot, sel = ordre[j][PASSES.index(p)], nom_lot(serie, p), secrets.token_hex(16)
        contenu = R.fabriquer_lot(lot, list(tirage["series"][serie]), items, sel, qs[version]["empreinte"])
        R.ecrire_json(d / "questionnaire.json", qs[version])
        R.ecrire_json(d / "lots" / f"{lot}.json", contenu)
        shutil.copyfile(R.ICI / "referentiel_retour_2027.py", d / "verifier.py")
        (d / "CONSIGNES.md").write_text(consignes(), encoding="utf-8")
        (d / "A_COLLER.md").write_text(O.coller(j, lot), encoding="utf-8")
        for n in ("retour", "sceaux"):
            (d / n).mkdir()
        envoi["sels"][lot + "." + j] = sel
        envoi["envois"][lot + "." + j] = {str(f.relative_to(d)).replace("\\", "/"): R.sha(f) for f in sorted(d.rglob("*")) if f.is_file()}
    R.ecrire_json(racine / PRIVE / f"envoi-{serie}.json", envoi)
    return list(dossiers.values())


# --- Comparaison ----------------------------------------------------------------------------------------------------------------
def direction(rep: dict[str, str | None]) -> int:
    """-1, 0 (aucune note) ou +1 sur l'axe economique. Une sous-reponse indeterminee compte comme celle du milieu."""
    milieu = {"eco_depense": "inchange", "eco_marche": "inchange", "eco_transfert": "neutre", "eco_destination": "autre"}
    s = A15.part({"a_eco": rep["a_eco"], **{k: v if rep.get(k) in (None, RR.INDETERMINE) else rep[k] for k, v in milieu.items()}})
    return 0 if not s else (1 if s > 0 else -1)


def mesurer(reponses: dict[str, dict[str, dict[str, Any]]]) -> dict[str, Any]:
    """reponses[juge][uid] -> comptes d'une version. Indeterminee : au moins un juge s'abstient sur `a_eco`."""
    a, b = (reponses[j] for j in RR.JUGES)
    return {"fiches": len(a), "accords": sum(a[u]["a_eco"] == b[u]["a_eco"] != RR.INDETERMINE for u in a),
            "indeterminees": sum(RR.INDETERMINE in (a[u]["a_eco"], b[u]["a_eco"]) for u in a),
            "ecarts_de_note": sum(direction(a[u]) != direction(b[u]) for u in a),
            "ouvertes": {j: sum(x["a_eco"] == RR.OUI for x in reponses[j].values()) for j in RR.JUGES}}


def verdict(m: dict[str, dict[str, Any]]) -> dict[str, bool]:
    n, a = m["nouveau"], m["ancien"]
    return {f"au moins {ACCORDS_MIN} accords": n["accords"] >= ACCORDS_MIN, "pas moins qu'avec l'ancien texte": n["accords"] >= a["accords"],
            f"{INDETERMINEES_MAX} fiche indéterminée au plus": n["indeterminees"] <= INDETERMINEES_MAX,
            f"{ECARTS_NOTE_MAX} écarts de note au plus": n["ecarts_de_note"] <= ECARTS_NOTE_MAX}


def comparer(racine: Path, base: Path, serie: str) -> dict[str, Any]:
    """Refuse de lire une seule reponse avant les quatre sceaux."""
    envoi, tirage = R.lire_json(racine / PRIVE / f"envoi-{serie}.json"), R.lire_json(racine / PRIVE / "tirage.json")
    if not envoi:
        raise SystemExit(f"Série {serie} pas encore ouverte.")
    ou = {(j, p): dossier_juge(base, j, nom_lot(serie, p)) for j in RR.JUGES for p in PASSES}
    manque = [f"{nom_lot(serie, p)} ({j})" for (j, p), d in ou.items() if not (d / "sceaux" / f"{nom_lot(serie, p)}.{j}.json").exists()]
    if manque:
        raise SystemExit(f"Sceaux attendus : {', '.join(manque)}. Rien n'est lu.")
    lus: dict[str, dict[str, Any]] = {v: {} for v in VERSIONS}
    for (j, p), d in ou.items():
        lot, version = nom_lot(serie, p), envoi["ordre"][j][PASSES.index(p)]
        if any(R.sha(d / f) != s for f, s in envoi["envois"][f"{lot}.{j}"].items()):
            raise SystemExit(f"{lot} ({j}) : un fichier envoyé a changé.")
        f, contenu = d / "retour" / f"{lot}.json", RR.lire(d / "lots" / f"{lot}.json")
        retour = RR.lire(f)
        if not RR.conforme(f, RR.lire(d / "sceaux" / f"{lot}.{j}.json")) or retour["juge"] != j or RR.verifier(retour, contenu, envoi["questionnaires"][version]):
            raise SystemExit(f"{lot} ({j}) : retour invalide ou différent de son sceau.")
        uids = {R.identifiant(envoi["sels"][f"{lot}.{j}"], u): u for u in tirage["series"][serie]}
        lus[version][j] = {uids[x["id"]]: {"a_eco": x["conditions"]["a_eco"]["reponse"], **{k: RR._rep(x["reponses"], k) for k in A15.QUESTIONS}} for x in retour["fiches"]}
    m = {v: mesurer(lus[v]) for v in VERSIONS}
    par_famille = {f: {v: mesurer({j: {u: r for u, r in x.items() if tirage["series"][serie][u] == f} for j, x in lus[v].items()})["accords"]
                       for v in VERSIONS} for f in FAMILLES}
    change = {j: sum(lus["ancien"][j][u]["a_eco"] != lus["nouveau"][j][u]["a_eco"] for u in tirage["series"][serie]) for j in RR.JUGES}
    v = verdict(m)
    out = {"serie": serie, "versions": m, "accords_par_famille": par_famille, "a_eco_change_entre_les_textes": change, "criteres": v, "reussi": all(v.values())}
    R.ecrire_json(racine / DOSSIER / f"comparaison-{serie}.json", out)
    R.ecrire_json(racine / PRIVE / f"reponses-{serie}.json", lus)
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("tirer", "controler", "ouvrir", "comparer"))
    p.add_argument("--racine", required=True, type=Path)
    p.add_argument("--juges", type=Path, help="dossier qui recoit ceux des juges (defaut : deux niveaux au-dessus de la racine)")
    p.add_argument("--serie", choices=SERIES, default=SERIES[0])
    a = p.parse_args()
    racine = a.racine.resolve()
    base = (a.juges or racine.parents[1]).resolve()
    if a.action == "tirer":
        print(json.dumps(preparer(racine)["vivier"], ensure_ascii=False))
    elif a.action == "controler":
        print(json.dumps(controler(racine), ensure_ascii=False, indent=1))
    elif a.action == "ouvrir":
        print("\n".join(map(str, ouvrir(racine, base, a.serie))))
    else:
        print(json.dumps(comparer(racine, base, a.serie), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
