"""Application des lectures q2 à la base, en une fois : instantané, calcul en mémoire, vérification, puis écriture.

1. `instantane` : copie de la base, de l'export, des nouveautés et des décisions dans sauvegardes/renotations/<campagne>/, avec leurs
   empreintes, en lecture seule, jamais réécrite ni effacée par la rotation ;
2. la nouvelle base et le nouvel export sont calculés en mémoire ;
3. `invariants` et `invariants_export` les comparent à l'état d'avant : seuls les champs prévus des mesures relues peuvent changer. Un seul
   écart : rien n'est écrit ;
4. l'export est écrit, puis la base en dernier. Une coupure entre les deux se reprend (`reprendre`) : la base d'avant fait foi.

`retour` remet l'instantané, octet pour octet. Les décisions humaines ne sont jamais réécrites.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
from collections import Counter
from pathlib import Path
from typing import Any

import base_2027 as B
import destination_q2_2027 as DE
import export_interface_2027 as ei
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2

FICHIERS = ("base", "export", "nouveautes", "decisions")
# Champs d'une mesure relue qui peuvent changer ; tous les autres, et toutes les mesures non relues, restent égaux.
CHAMPS_BASE = frozenset({"annotation", "calculs", "file", "a_annoter", "historique"})
MOTIFS_STABLES = frozenset({"non_reprise", "decision_a_revoir", "nouvelle_mesure", "mesure_modifiee", "rapprochement_incertain"})   # ne viennent pas de la lecture
CHAMPS_EXPORT = frozenset({"v", "cat", "conf", "meth", "tags", "expl", "d", "imp", "imp_src", "prec", "prec_llm", "ind", "lec", "badge"})
# Une fiche en révision qui passe à son texte courant (`passe_au_texte_courant`) change aussi de texte et de source, et de rien d'autre :
# ni sujet, ni thème, ni rôle, ni votes.
CHAMPS_TEXTE = frozenset({"title", "desc", "quote", "cx", "ctx", "original", "url", "src", "page", "date", "ds", "dv", "qs", "qd", "tb", "tbv", "tbs", "rp", "px",
                          "citation_presente", "revision"})
META_BASE = frozenset({"questionnaire", "calcule_le"})
META_EXPORT = frozenset({"genere_le", "modeles", "questionnaires", "lecture", "methodes", "questionnaire_q2", "formules_q2"})


class Ecarts(RuntimeError):
    """La vérification a refusé l'application ; rien n'a été écrit."""

    def __init__(self, ecarts: list[str]):
        self.ecarts = ecarts
        genres = Counter(re.sub(r"^m-[\w-]+", "mesure", e.split(" (")[0] if e.startswith("m-") else e) + (" : " + e.split(" : ", 1)[1] if e.startswith("m-") else "") for e in ecarts)
        super().__init__(f"{len(ecarts)} écarts, rien n'est écrit. Par nature : {'; '.join(f'{n} × {g}' for g, n in genres.most_common(8))}. Premiers : {' ; '.join(ecarts[:4])}")


# --- Vérifications -------------------------------------------------------------------------------------------------------------------------

def _unicite(quoi: str, avant: list[str], apres: list[str]) -> list[str]:
    out = [f"{quoi} : identifiant en double {quand} ({u}, {n} fois)" for quand, xs in (("avant", avant), ("après", apres)) for u, n in Counter(xs).items() if n > 1]
    if avant != apres:
        a, b = set(avant), set(apres)
        out.append(f"{quoi} : {len(avant)} lignes avant, {len(apres)} après ; perdues {sorted(a - b)[:3]}, ajoutées {sorted(b - a)[:3]}"
                   + (", ordre changé" if a == b and len(avant) == len(apres) else ""))
    return out


def _cles(quoi: str, x: dict[str, Any], y: dict[str, Any], permis: frozenset[str] = frozenset()) -> list[str]:
    return [f"{quoi} : {k} a changé" for k in sorted(x.keys() | y.keys(), key=str) if k not in permis and x.get(k, _ABSENT) != y.get(k, _ABSENT)]


_ABSENT = object()


def invariants(avant: dict[str, Any], apres: dict[str, Any], relues: set[str]) -> list[str]:
    """Écarts entre la base d'avant et celle d'après (vide : tout est conforme). `relues` : uid des mesures dont la lecture est appliquée."""
    ma, mb = avant["mesures"], apres["mesures"]
    out = _unicite("base", [m["uid"] for m in ma], [m["uid"] for m in mb])
    out += _cles("base", {k: v for k, v in avant.items() if k not in ("mesures", "meta")}, {k: v for k, v in apres.items() if k not in ("mesures", "meta")})
    out += _cles("base, meta", avant["meta"], apres["meta"], META_BASE)
    if inconnues := relues - {m["uid"] for m in ma}:
        out.append(f"base : mesures relues inconnues {sorted(inconnues)[:3]}")
    if out:
        return out   # lignes pas alignées : comparer une à une ne voudrait rien dire
    for x, y in zip(ma, mb, strict=True):
        u = x["uid"]
        if u not in relues:
            out += _cles(f"{u} (non relue)", x, y)
            continue
        out += _cles(u, x, y, CHAMPS_BASE)
        hx, hy = dict(x["historique"]), dict(y["historique"])
        px, py = hx.pop("annotations_precedentes", []), hy.pop("annotations_precedentes", [])
        out += _cles(f"{u}, historique", hx, hy)
        ancienne = x.get("annotation") or {}
        if py != px and not (ancienne and py == [*px, ancienne]):
            out.append(f"{u} : l'annotation précédente n'est pas gardée entière")
        if py == px and ancienne.get("reponses") and not L.meme_systeme(ancienne):
            out.append(f"{u} : l'annotation d'un autre système a disparu")
        stables = [[f for f in m.get("file") or [] if f["motif"] in MOTIFS_STABLES] for m in (x, y)]
        if stables[0] != stables[1]:
            out.append(f"{u} : motifs de validation changés ({[f['motif'] for f in stables[0]]} -> {[f['motif'] for f in stables[1]]})")
        a = y.get("annotation") or {}
        attendues = set(Q2.QUESTIONS) | ({DE.K} if "destination" in a else set())
        if y.get("a_annoter") or not L.meme_systeme(a) or a.get("version_mesure") != len(y["versions"]) or set(a.get("reponses") or {}) != attendues:
            out.append(f"{u} : lecture incomplète ou d'un autre système")
    return out


def _lignes(export: dict[str, Any]) -> list[dict[str, Any]]:
    """Lignes de l'export, lecteurs et arbitre écrits en toutes lettres (1 = « comme meta.lecture »)."""
    commun = (export.get("meta") or {}).get("lecture") or {}
    return [r if not r.get("lec") else {**r, "lec": {k: commun.get(k, v) if v == 1 and k in ("m", "arb") else v for k, v in r["lec"].items()}} for r in export.get("proposals") or []]


def passe_au_texte_courant(x: dict[str, Any], y: dict[str, Any], m: dict[str, Any] | None) -> bool:
    """La ligne montrait l'ancien texte (« en_revision ») et montre maintenant celui de la dernière version de la base, toujours à valider
    (règle d'export du 31 décembre 2026 : dès que la lecture porte sur ce texte). Titre, résumé et citation sont comparés à la base."""
    if m is None or x.get("badge") != "en_revision" or y.get("badge") == "en_revision" or y.get("revision") is not True or (y.get("lec") or {}).get("val"):
        return False
    motifs, v = {f["motif"] for f in m.get("file") or []}, m["versions"][-1]
    return ("mesure_modifiee" in motifs and "rapprochement_incertain" not in motifs and (y.get("badge") == "non_reprise") == (m["statut"] == "non_reprise")
            and B.original(y, "title") == ei.short(v.get("title"), 160) and B.original(y, "desc") == ei.short(v.get("description"), 800)
            and B.original(y, "quote") in [ei.short(s.get("quote"), 500) for s in v.get("sources") or []])


def _voisins_retires(x: dict[str, Any], y: dict[str, Any], parties: set[str]) -> bool:
    """`px` d'une autre ligne : seuls des voisins devenus « non repris » ont été retirés, les autres sont gardés dans leur ordre."""
    px, py = x.get("px") or [], y.get("px") or []
    reste, suite = [u for u in px if u not in parties], iter(py)
    return len(reste) < len(px) and not parties & set(py) and all(u in suite for u in reste)


def invariants_export(avant: dict[str, Any], apres: dict[str, Any], relues: set[str], base: dict[str, Any] | None = None) -> list[str]:
    """`base` : celle d'après, pour reconnaître une fiche en révision passée à son texte courant ; sans elle, ce passage est refusé."""
    la, lb = _lignes(avant), _lignes(apres)
    out = _unicite("export", [r["id"] for r in la], [r["id"] for r in lb])
    if out:
        return out
    out += _cles("export", {k: v for k, v in avant.items() if k not in ("proposals", "meta")}, {k: v for k, v in apres.items() if k not in ("proposals", "meta")})
    out += _cles("export, meta", avant["meta"], apres["meta"], META_EXPORT)
    mesures = {m["uid"]: m for m in (base or {}).get("mesures") or []}
    passees = {x["id"] for x, y in zip(la, lb, strict=True) if x["id"] in relues and passe_au_texte_courant(x, y, mesures.get(x["id"]))}
    parties = {y["id"] for y in lb if y["id"] in passees and y.get("badge") == "non_reprise"}
    for x, y in zip(la, lb, strict=True):
        u = x["id"]
        if u in passees:
            out += _cles(f"{u} (export, texte courant)", x, y, CHAMPS_EXPORT | CHAMPS_TEXTE)
            continue
        if x.get("px") != y.get("px") and _voisins_retires(x, y, parties):
            x, y = ({k: v for k, v in r.items() if k != "px"} for r in (x, y))
        gardee = "en_revision" in (x.get("badge"), y.get("badge"))   # la version publiée reste jusqu'à validation, lecture comprise
        out += _cles(f"{u} (export)", x, y, frozenset() if gardee or u not in relues else CHAMPS_EXPORT)
        if {x.get("badge"), y.get("badge")} & {"non_reprise"} and x.get("badge") != y.get("badge"):
            out.append(f"{u} (export) : badge {x.get('badge')} -> {y.get('badge')}")
        if (x.get("lec") or {}).get("val") != (y.get("lec") or {}).get("val"):
            out.append(f"{u} (export) : date de validation changée")
    return out


def compte(base: dict[str, Any], export: dict[str, Any]) -> dict[str, int]:
    """Nombres à retrouver égaux avant et après. En révision : ancien texte gardé, ou texte courant pas encore validé."""
    lignes = export.get("proposals") or []
    revision = lambda r: r.get("badge") == "en_revision" or r.get("revision") is True   # noqa: E731
    return {"mesures": len(base["mesures"]), "lignes": len(lignes), "en_revision": sum(map(revision, lignes)),
            "en_attente": sum(any(f["motif"] == "rapprochement_incertain" for f in m.get("file") or []) for m in base["mesures"]),
            "votes": sum(len(r.get("votes") or []) for r in lignes), "validees": sum(bool((r.get("lec") or {}).get("val")) and not revision(r) for r in lignes)}


# --- Instantané ------------------------------------------------------------------------------------------------------------------------------------

def empreinte(f: Path) -> str:
    with f.open("rb") as flux:
        return hashlib.file_digest(flux, "sha256").hexdigest()


def dossier(c: dict[str, Path]) -> Path:
    return c["sauvegardes"] / "renotations"


def _lire(d: Path) -> dict[str, Any]:
    """Manifeste d'un instantané, ses fichiers contrôlés."""
    man = json.loads((d / "manifeste.json").read_text(encoding="utf-8"))
    for nom, x in man["fichiers"].items():
        if empreinte(d / x["fichier"]) != x["sha256"]:
            raise RuntimeError(f"Instantané {d.name} : {x['fichier']} ne correspond plus à son empreinte.")
    return man


def instantane(c: dict[str, Path], nom: str) -> Path:
    """Copie datée et contrôlée. Rejouée après une coupure, elle retrouve celle déjà faite si la base n'a pas bougé depuis."""
    racine = dossier(c)
    for n in range(1, 100):
        d = racine / (nom if n == 1 else f"{nom}-{n}")
        if not d.exists():
            break
        if _lire(d)["fichiers"]["base"]["sha256"] == empreinte(c["base"]):
            return d
    tmp = racine / f"{d.name}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)   # reste d'une copie interrompue
    tmp.mkdir(parents=True)
    fichiers = {}
    for x in FICHIERS:
        if c[x].exists():
            sha = empreinte(c[x])
            shutil.copy2(c[x], tmp / c[x].name)
            with (tmp / c[x].name).open("r+b") as f:
                os.fsync(f.fileno())
            if empreinte(tmp / c[x].name) != sha:
                raise RuntimeError(f"Copie de {c[x].name} différente de l'original.")
            fichiers[x] = {"fichier": c[x].name, "sha256": sha, "octets": c[x].stat().st_size}
    (tmp / "manifeste.json").write_text(json.dumps({"nom": d.name, "fait_le": B.maintenant(), "fichiers": fichiers}, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in tmp.iterdir():
        f.chmod(stat.S_IREAD)
    os.replace(tmp, d)
    return d


def _remettre(d: Path, c: dict[str, Path], noms: tuple[str, ...]) -> None:
    """Fichiers de l'instantané remis en place, octet pour octet, chacun d'un coup."""
    man = _lire(d)
    for x in noms:
        if x in man["fichiers"]:
            tmp = c[x].with_name(c[x].name + ".tmp")
            shutil.copyfile(d / man["fichiers"][x]["fichier"], tmp)
            with tmp.open("r+b") as f:
                os.fsync(f.fileno())
            B._patienter(lambda t=tmp, cible=c[x]: os.replace(t, cible))
            if empreinte(c[x]) != man["fichiers"][x]["sha256"]:
                raise RuntimeError(f"{c[x].name} : remise en place non conforme.")


def reprendre(c: dict[str, Path], d: Path) -> bool:
    """Coupure entre l'export et la base : la base est encore celle d'avant, l'export doit l'être aussi avant de recalculer."""
    man = _lire(d)["fichiers"]
    if "export" not in man or empreinte(c["export"]) == man["export"]["sha256"]:
        return False
    _remettre(d, c, ("export", "nouveautes"))
    return True


# --- Application -----------------------------------------------------------------------------------------------------------------------------------------

def poser(m: dict[str, Any], grille: dict[str, Any] | None, destination: dict[str, Any] | None, date: str, campagne: str | None = None) -> None:
    """Lecture retenue -> annotation. `grille` à None : la destination seule, sur l'annotation en place."""
    if grille is not None:
        L.appliquer(m, grille, date, campagne)
    if destination is not None:
        DE.appliquer(m, destination, L.LECTEURS, L.ARBITRE, date)


def appliquer(c: dict[str, Path], executer: Any, resultats: dict[str, tuple[dict[str, Any] | None, dict[str, Any] | None]], campagne: str,
              rapport: dict[str, Any], destination_seule: bool = False) -> dict[str, Any]:
    """`executer` : boussole_2027.executer. Rend le résumé des étapes gratuites, les nombres et l'instantané. Lève `Ecarts` sans rien écrire."""
    d = instantane(c, campagne)
    if reprendre(c, d):
        print(f"Application interrompue retrouvée : export remis dans l'état de {d.name}, puis recalculé.")
    avant, export_avant = B.lire_json(c["base"]), B.lire_json(c["export"])
    base, date, relues = B.lire_json(c["base"]), B.maintenant(), set(resultats)
    for m in base["mesures"]:
        if m["uid"] in relues:
            poser(m, *resultats[m["uid"]], date, campagne)
    if not destination_seule:
        base["meta"]["questionnaire"] = "q2"
    nombres: dict[str, Any] = {}

    def verifier(neuve: dict[str, Any], export: dict[str, Any]) -> None:
        # comparés tels qu'ils seront relus : un tuple ou une clé entière deviennent une liste et un texte
        neuve, export = json.loads(json.dumps(neuve, ensure_ascii=False)), json.loads(json.dumps(export, ensure_ascii=False))
        ecarts = invariants(avant, neuve, relues)
        if export_avant is not None:
            ecarts += invariants_export(export_avant, export, relues, neuve)
            nombres.update(avant=compte(avant, export_avant), apres=compte(neuve, export))
            if nombres["avant"] != nombres["apres"]:
                ecarts.append(f"nombres : {nombres['avant']} -> {nombres['apres']}")
        if ecarts:
            raise Ecarts(ecarts)
    resume = executer(c, ["calculs", "file", "export", "controle", "bilan"], rapport, changement_methode=relues, base=base, verifier=verifier)
    return {**resume, "nombres": nombres.get("apres"), "instantane": str(d)}


def retour(c: dict[str, Path], nom: str | None = None) -> dict[str, Any]:
    """Revient à l'instantané `nom` (le dernier par défaut). Refusé si des mesures sont arrivées ou ont changé de texte depuis : elles seraient
    perdues. L'état quitté est lui aussi gardé ; les décisions prises depuis restent."""
    faits = sorted((x for x in dossier(c).glob("*") if (x / "manifeste.json").exists() and not x.name.startswith("avant-retour")),
                   key=lambda x: _lire(x)["fait_le"]) if dossier(c).exists() else []
    d = dossier(c) / nom if nom else (faits[-1] if faits else None)
    if d is None or not d.exists():
        raise ValueError("Aucun instantané de renotation" + (f" nommé {nom}" if nom else "") + ".")
    man = _lire(d)
    textes = lambda f: {m["uid"]: [v.get("empreinte") for v in m["versions"]] for m in B.lire_json(f)["mesures"]}   # noqa: E731
    a, b = textes(d / man["fichiers"]["base"]["fichier"]), textes(c["base"])
    if changees := [u for u in b if a.get(u) != b[u]]:
        raise ValueError(f"{len(changees)} mesures ajoutées ou modifiées depuis {d.name} ({', '.join(changees[:3])}) : un retour les perdrait.")
    garde = instantane(c, f"avant-retour-{d.name}")
    _remettre(d, c, ("export", "nouveautes", "base"))
    return {"instantane": d.name, "etat_quitte": garde.name, "decisions_prises_depuis": "decisions" in man["fichiers"] and empreinte(c["decisions"]) != man["fichiers"]["decisions"]["sha256"]}
