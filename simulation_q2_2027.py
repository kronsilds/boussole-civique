"""Simulation d'une renotation par la vraie commande : fournisseur inventé, pannes au choix, sur une copie isolée. Aucun appel, aucun débit.

    python simulation_q2_2027.py repeter --racine R --dossier D [--echantillon N]  # tout d'un coup : référence, incidents, reprise, retour arrière

ou pas à pas :

    python simulation_q2_2027.py copier --racine R --copie D [--echantillon N]     # copie de travail, marquée SIMULATION.json
    python boussole_2027.py --racine D mise-a-jour                                # la copie à jour, comme la vraie base
    python boussole_2027.py --racine D annoter --q2 --simuler [SCENARIO.json] --max-cost 200 --plafond-total 400

Tout le code est celui de la production (lecture, registre, application, export) ; seule la connexion est remplacée. « --simuler » refuse un
dossier sans SIMULATION.json, ne lit pas le .env, et tourne sous `garde_2027` : ni réseau, ni processus, ni écriture hors de la copie.

Les réponses n'ont aucun sens politique : elles suivent le format, et sont toujours les mêmes pour un même envoi. Les contrats sont fictifs.
Le fournisseur inventé tient son propre relevé (fournisseur.jsonl) : c'est à lui qu'on compare le registre.

Scénario (JSON, tout est facultatif) :
    {"appels": {"12": "delai", "40": "tuer"}, "ecritures": {"base_2027.json": "tuer_avant"}, "registre": {"conclure": [7, "tuer_avant"]}, "durable": false}
  appels : numéro d'appel de ce programme -> delai, coupe, 500, 429, 402, non_parti, illisible, pas_json, cher, sans_facture, negatif, nan, nul,
           autre_hebergeur, tuer (arrêt brutal après facturation) ;
  ecritures : fichier -> tuer_avant, tuer_apres, disque_plein ; registre : méthode -> [numéro, tuer_avant ou tuer_apres].
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any

import appels_2027 as AP
import base_2027 as B
import decisions_2027 as DX
import garde_2027 as G
import lecture_q2_2027 as L

TEMOIN, RELEVE = "SIMULATION.json", "fournisseur.jsonl"
CODE_TUE = 9
# Ce que lisent les étapes gratuites et la lecture q2. Ni .env, ni jeton, ni contribution, ni relecture en cours.
DONNEES = ("base_2027.json", "donnees_interface_2027.json", "nouveautes_2027.json", "decisions_2027.json", "candidats_2027.json", "themes_2027.json", "sources_2027.json",
           "sources_surcharges.json", "lexique_2027.json", "tableaux_2027.json", "index_recherche_2027.json", "index_recherche_2027.npy", "sous_themes_2027.json",
           "classement_sous_themes_2027.json", "roles_propositions_2027.json", "questions_sujets_2027.json", "reponses_sujets_2027.json", "cache_reponses_sujets_2027.json",
           "pages_visibles_2027.json", "suites_citations_2027.json", "scrutins_2027.json", "votants_2027.json", "liens_votes_2027.json", "relecture_aleatoire_q2_2027.json",
           "controle_base_2027.json")
CORPUS = ("manifest.json", "texts", "tableaux")


# --- Copie -------------------------------------------------------------------------------------------------------------------------------------

def copier(racine: Path, copie: Path, echantillon: int = 0, graine: int = 20261227) -> dict[str, Any]:
    """Copie de travail. `echantillon` : autant de mesures tirées au hasard, plus toutes celles en attente, en révision, votées ou corrigées
    d'un tirage dix fois plus petit : les cas rares y sont."""
    if copie.exists():
        raise ValueError(f"{copie} existe déjà : une copie se fait dans un dossier neuf.")
    (copie / "donnees").mkdir(parents=True)
    faits = [x for x in DONNEES if (racine / "donnees" / x).exists()]
    for x in faits:
        shutil.copyfile(racine / "donnees" / x, copie / "donnees" / x)
    for x in CORPUS:
        src = racine / "corpus_programmes" / x
        if src.is_dir():
            shutil.copytree(src, copie / "corpus_programmes" / x)
        elif src.exists():
            (copie / "corpus_programmes").mkdir(exist_ok=True)
            shutil.copyfile(src, copie / "corpus_programmes" / x)
    base = B.lire_json(copie / "donnees" / "base_2027.json")
    if echantillon:
        export, rng = B.lire_json(copie / "donnees" / "donnees_interface_2027.json"), random.Random(graine)
        lignes = {r["id"]: r for r in export["proposals"]}
        decidees = {d["uid"] for d in B.lire_json(copie / "donnees" / "decisions_2027.json", [])}
        rares = [m["uid"] for m in base["mesures"] if any(f["motif"] in ("rapprochement_incertain", "mesure_modifiee") for f in m.get("file") or []) or m["uid"] in decidees
                 or (lignes.get(m["uid"]) or {}).get("votes") or (lignes.get(m["uid"]) or {}).get("badge") == "en_revision"]
        pris = set(rng.sample(rares, min(len(rares), echantillon // 4))) | set(rng.sample([m["uid"] for m in base["mesures"]], min(len(base["mesures"]), echantillon)))
        base["mesures"] = [m for m in base["mesures"] if m["uid"] in pris]
        export["proposals"] = [r for r in export["proposals"] if r["id"] in pris]
        B.ecrire_json(copie / "donnees" / "base_2027.json", base)
        B.ecrire_json(copie / "donnees" / "donnees_interface_2027.json", export, compact=True)
    x = {"faite_le": B.maintenant(), "mesures": len(base["mesures"]), "fichiers": faits}
    B.ecrire_json(copie / TEMOIN, x)
    return x


# --- Fournisseur ------------------------------------------------------------------------------------------------------------------------------------

def contrats() -> dict[str, dict[str, Any]]:
    """Limites inventées, assez larges pour que tout parte. Elles ne disent rien des vrais prix."""
    commun = {"par_appel": 0, "palier": "aucun", "jetons_hors_texte": 100, "preuve": "simulation", "verifie_par": "simulation", "valable_jusqu_au": "9999-12-31"}
    out = {}
    for m in L.LECTEURS:
        adresse = DX.corps_fournisseur({"model": m, "state": {}, "questions": {}})[0]
        out[m] = {**commun, "adresse": adresse, "entree": .04, "sortie": 0, "ecriture_cache": 1, "contexte": 64000, "sortie_max": 0}
    texte = {**commun, "adresse": "https://openrouter.ai/api/v1/chat/completions", "entree": 1, "sortie": 5, "ecriture_cache": 1.25, "contexte": 200000, "sortie_max": 64000,
             "max_tokens_borne_tout": True, "hebergeurs_rendus": ["Simulé"], "imposer": {"provider": {"only": ["simule"], "require_parameters": True, "max_price": {"prompt": 1, "completion": 5}}}}
    demi = {**texte, "entree": .5, "sortie": 2.5, "imposer": {"provider": {"only": ["simule"], "require_parameters": True, "max_price": {"prompt": .5, "completion": 2.5}}}}
    return {**out, L.ARBITRE: texte, L.ARBITRE + " (batch)": demi}


def _tuer() -> None:
    sys.stdout.flush()
    os._exit(CODE_TUE)   # ni `finally`, ni vidage : comme un programme tué


def _douter_ailleurs(chemin: Path) -> None:
    """Une facture au-dessus de sa réserve, inscrite par une autre connexion, comme le ferait un autre programme sur le même registre."""
    r = AP.Registre(chemin, simulation=True, durable=False)
    e = AP.Envoi("autre", "https://exemple.invalid", b"{}", 1, "autre programme", ("autre",), (), None, None)
    (i,) = r.reserver([e], r.ouvrir_passage(AP.pico(1)))
    r.conclure(i, "recu", 2, b"{}", douteux="facturé plus que son maximum (simulé, autre programme)")
    r.fermer()


class Fournisseur:
    """Répond au bon format et tient son relevé, une ligne par appel reçu, écrite avant toute panne : ce qu'il facturerait vraiment."""
    ECART = .03   # part des réponses propres au modèle : ce qui crée des désaccords

    def __init__(self, releve: Path, pannes: dict[str, str]):
        self.releve, self.pannes, self.n, self._verrou = releve, pannes, 0, threading.Lock()

    def __call__(self, adresse: str, brut: bytes | None, modele: str) -> tuple[int, bytes]:
        if brut is None:
            return self._batch_rendu(adresse)
        corps = json.loads(brut)
        with self._verrou:
            self.n += 1
            panne = self.pannes.get(str(self.n))
            if panne == "non_parti":
                raise AP.NonParti("simulé")
            if "requests" in corps:
                ident = f"batch-{AP.empreinte(adresse, brut)[:12]}"
                (self.releve.parent / f"{ident}.json").write_bytes(brut)
                return 200, json.dumps({"id": ident}).encode()
            chat = "messages" in corps
            contenu = self._texte(corps) if chat else self._decision(corps)
            jetons = len(brut) // 4
            cout = 0.0 if panne in ("429", "402") else (jetons * 1.0 + 60 * len(contenu["_ids"]) * 5) / 1e6 if chat else jetons * .03 / 1e6
            if panne == "cher":
                cout = 1.0
            with self.releve.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"e": AP.empreinte(adresse, brut), "modele": modele, "cout": cout, "panne": panne}) + "\n")
        contenu.pop("_ids", None)
        return self._rendre(contenu, modele, cout, panne)

    def _rendre(self, contenu: dict[str, Any], modele: str, cout: float, panne: str | None) -> tuple[int, bytes]:
        if panne == "tuer":
            _tuer()
        if panne == "delai":
            raise TimeoutError("délai simulé")
        if panne == "coupe":
            raise ConnectionResetError("coupure simulée")
        if panne in ("500", "429", "402"):
            return int(panne), b'{"error": "simul\\u00e9"}'
        if panne == "pas_json":
            return 200, b"<html>"
        if panne == "illisible":
            contenu = {"answers": {}} if "answers" in contenu else {"choices": [{"finish_reason": "length", "message": {"content": ""}}]}
        facture: Any = {"sans_facture": None, "negatif": -cout, "nan": "NaN", "nul": 0}.get(panne or "", cout)
        bloc = {"billing": {"billed_cost_usd": facture}} if DX.chez_ci(modele) else {"usage": {"cost": facture}}
        return 200, json.dumps({**contenu, **bloc, "provider": "Autre" if panne == "autre_hebergeur" else "Simulé"}, ensure_ascii=False).encode()

    def _batch_rendu(self, adresse: str) -> tuple[int, bytes]:
        f = self.releve.parent / f"{adresse.rsplit('/', 1)[-1]}.json"
        demandes = json.loads(f.read_bytes())["requests"]
        rendus = []
        for x in demandes:
            contenu = self._texte(x["body"])
            contenu.pop("_ids")
            rendus.append({"custom_id": x["custom_id"], "response": {"body": contenu}})
        return 200, json.dumps({"status": "completed", "usage": {"cost": .0005 * len(demandes)}, "results": rendus}, ensure_ascii=False).encode()

    def _decision(self, corps: dict[str, Any]) -> dict[str, Any]:
        ci = isinstance(corps["questions"], list)
        etat = corps.get("input") or json.dumps(corps["state"], ensure_ascii=False)
        out: Any = {}
        for q in corps["questions"] if ci else [{"name": k, **q} for k, q in corps["questions"].items()]:
            commun, propre = random.Random(f"{etat}/{q['name']}"), random.Random(f"{etat}/{q['name']}/{corps['model']}")
            rng = propre if propre.random() < self.ECART else commun
            if q["type"] in ("predicate", "noul"):
                out[q["name"]] = {"type": q["type"], "probability" if ci else "noul": rng.choice((.05, .1, .2, .9))}
                continue
            valeurs = [x["value"] for x in q["choices"]] if "choices" in q else list(range(len(q["levels"]))) if "levels" in q else \
                list(q["criteria"]) if isinstance(q["criteria"], dict) else list(range(len(q["criteria"])))
            v = rng.choice(valeurs)
            out[q["name"]] = {"type": q["type"], "score" if q["type"] == "score" else "choice": v, "confidence": .8, "probabilities": [{"value": v, "probability": .8}] if ci else {str(v): .8}}
        return {"answers": [{"name": k, **x} for k, x in out.items()] if ci else out, "_ids": []}

    def _texte(self, corps: dict[str, Any]) -> dict[str, Any]:
        contenu = corps["messages"][0]["content"]
        x = json.loads(contenu[contenu.index("\n{") + 1:])
        if "options" in x:   # destination
            rendu = {"reviews": [{"id": m["id"], "value": m["A"], "confidence": .7} for m in x["mesures"]]}
        else:
            rendu = {"arbitrages": [{"id": m["id"], "litiges": [{"litige": y["litige"], "confiance": .7, "raison": "Réponse inventée.", "reponses": [
                {"question": k, "reponse": y["A"][k]["reponse"]} for k in y["questions"]]} for y in m["litiges"]]} for m in x["mesures"]]}
        return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(rendu, ensure_ascii=False)}}], "_ids": [m["id"] for m in x["mesures"]]}


# --- Branchement ------------------------------------------------------------------------------------------------------------------------------------------

def _copie(c: dict[str, Path]) -> Path:
    racine = c["donnees"].resolve().parent
    if not (racine / TEMOIN).exists():
        raise ValueError(f"--simuler refuse {racine} : ce n'est pas une copie faite par « simulation_q2_2027.py copier ».")
    return racine


def garde(c: dict[str, Path]) -> G.Garde:
    """Garde de toute la commande. Les modules compilés facultatifs sont chargés avant : leur chargement est refusé ensuite."""
    racine = _copie(c)
    try:
        import numpy  # noqa: F401
    except ImportError:
        pass
    return G.Garde(racine)


class ouvrir:
    """Ce que `renotation_q2_2027.Session` prend à la place de la production : contrats, connexion, réglages. Arme les pannes demandées."""

    def __init__(self, c: dict[str, Path], scenario: str):
        racine = _copie(c)
        self.scenario = json.loads(Path(scenario).read_text(encoding="utf-8")) if scenario else {}
        if inconnus := self.scenario.keys() - {"appels", "ecritures", "registre", "durable"}:
            raise ValueError(f"Scénario : {sorted(inconnus)} inconnus.")
        self.contrats, self.durable = contrats(), bool(self.scenario.get("durable"))
        self.envoyer = Fournisseur(racine / RELEVE, self.scenario.get("appels") or {})
        self.reglages = {"dormir": lambda s: time.sleep(min(s, .002))}
        self._armer_ecritures(self.scenario.get("ecritures") or {})
        self._armer_registre(self.scenario.get("registre") or {})

    @staticmethod
    def _armer_ecritures(pannes: dict[str, str]) -> None:
        vraie = getattr(B.ecrire_json, "vraie", B.ecrire_json)

        def ecrire(path: Path, *a: Any, **k: Any) -> None:
            panne = pannes.get(Path(path).name)
            if panne == "tuer_avant":
                _tuer()
            if panne == "disque_plein":
                raise OSError(errno.ENOSPC, "disque plein (simulé)", str(path))
            vraie(path, *a, **k)
            if panne == "tuer_apres":
                _tuer()
        ecrire.vraie = vraie   # type: ignore[attr-defined]
        B.ecrire_json = ecrire if pannes else vraie

    @staticmethod
    def _armer_registre(pannes: dict[str, list[Any]]) -> None:
        for nom in ("reserver", "verifier", "annuler", "conclure", "ouvrir_passage", "fermer_passage", "clore_campagne"):
            vraie = getattr(getattr(AP.Registre, nom), "vraie", getattr(AP.Registre, nom))
            numero, panne = pannes.get(nom) or (0, "")
            vus = Counter()

            def methode(self: Any, *a: Any, vraie: Any = vraie, numero: int = numero, panne: str = panne, vus: Counter = vus, **k: Any) -> Any:
                vus["n"] += 1
                if panne == "tuer_avant" and vus["n"] == numero:
                    _tuer()
                if panne == "doute" and vus["n"] == numero:
                    _douter_ailleurs(self.chemin)
                r = vraie(self, *a, **k)
                if panne == "tuer_apres" and vus["n"] == numero:
                    _tuer()
                return r
            methode.vraie = vraie   # type: ignore[attr-defined]
            setattr(AP.Registre, nom, methode if panne else vraie)


# --- Contrôles après coup -------------------------------------------------------------------------------------------------------------------------------------

def controler(copie: Path) -> dict[str, Any]:
    """Registre contre relevé du fournisseur : rien de facturé qui ne soit compté, aucun envoi reçu deux fois sans raison."""
    releve = [json.loads(x) for x in (copie / RELEVE).read_text(encoding="utf-8").splitlines()] if (copie / RELEVE).exists() else []
    r = AP.Registre(copie / "donnees" / "appels_2027.sqlite", simulation=True, durable=False)
    try:
        lignes, rang = {}, Counter()   # n-ième envoi réellement parti de cette requête : un envoi annulé n'est jamais chez le fournisseur
        for x in r.lignes("SELECT empreinte, etat, reserve, cout, passage FROM appels WHERE etat <> 'annule' ORDER BY empreinte, essai"):
            rang[x["empreinte"]] += 1
            lignes[(x["empreinte"], rang[x["empreinte"]])] = x
        etat, vus, sans = r.etat(), Counter(), []
        for x in releve:
            vus[x["e"]] += 1
            if (x["e"], vus[x["e"]]) not in lignes:
                sans.append(x["e"][:12])
        doubles = [e[:12] for e, n in vus.items() if n > 1 and not any(lignes[(e, k)]["etat"] in ("illisible", "refuse", "abandonne") for k in range(1, n) if (e, k) in lignes)]
        passages = r.lignes("SELECT id, plafond, compte FROM passages")
        facture = sum(AP.pico(x["cout"]) for x in releve)
        repayes = sum(n > 1 for n in Counter(x["e"] for x in releve if x["cout"]).values())
        return {"appels_recus_par_le_fournisseur": len(releve), "envois_payes_deux_fois_apres_decision_ou_second_essai": repayes, "facture_reelle": AP.dollars(facture), "compte_par_le_registre": etat["compte"], "etats": etat["appels"],
                "controles": {"aucun appel reçu sans réservation": not sans, "aucun envoi répété sans raison enregistrée": not doubles,
                              "registre au moins égal à la facture": r.compte() >= facture - AP.pico(1e-9) * len(releve),
                              "aucun passage au-dessus de son plafond": all(p["compte"] <= p["plafond"] for p in passages),
                              "comptes et base du registre intègres": etat["comptes_justes"] and etat["integrite"] == "ok"}}
    finally:
        r.fermer()


# --- Répétition ---------------------------------------------------------------------------------------------------------------------------------------------------

def lancer(copie: Path, *args: str, scenario: dict[str, Any] | None = None) -> tuple[int, str]:
    """La commande telle qu'on la lance, dans son propre programme, sans réglage de modèle hérité et avec des clés
    inventées, que le `.env` ne remplace pas : rien ne peut être payé. « @ » : le scénario. Rend (code, sortie)."""
    if scenario is not None:
        f = copie / "scenario.json"
        f.write_text(json.dumps(scenario), encoding="utf-8")
        args = tuple(str(f) if a == "@" else a for a in args)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BOUSSOLE_", "OPENROUTER_", "CHEAPER_"))}
    r = subprocess.run([sys.executable, "-X", "utf8", "boussole_2027.py", "--racine", str(copie), *args], cwd=Path(__file__).resolve().parent,
                       env={**env, "PYTHONDONTWRITEBYTECODE": "1", "OPENROUTER_API_KEY": "cle-inventee", "CHEAPER_API_KEY": "cle-inventee"},
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def comparable(copie: Path) -> str:
    """Base et export, sans les dates ni le nom de campagne : égal si et seulement si le résultat est le même."""
    texte = json.dumps([B.lire_json(copie / "donnees" / x) for x in ("base_2027.json", "donnees_interface_2027.json")], ensure_ascii=False, sort_keys=True)
    texte = re.sub(r"\d{4}-\d\d-\d\dT[\d:.+]+(?:\+00:00|Z)?", "DATE", texte)
    return re.sub(r'"campagne": "[^"]*"', '"campagne": "C"', texte)


def trancher(copie: Path, sans_reponse: bool = True) -> int:
    """Ce qu'une personne ferait : relever une facture chez le fournisseur, constater qu'une réponse est perdue. Rend les appels redemandés."""
    n = 0
    for x in json.loads(lancer(copie, "appels", "etat")[1])["a_trancher"]:
        if x["etat"] != "incertain":
            lancer(copie, "appels", "rapprocher", "--id", str(x["id"]), "--cout", str(x["cout"] or x["reserve"]), "--preuve", "relevé (simulation)")
        elif sans_reponse:
            lancer(copie, "appels", "redemander", "--id", str(x["id"]), "--preuve", "réponse perdue (simulation)")
            n += 1
    return n


def finir(copie: Path, *options: str) -> tuple[int, list[str]]:
    """Relance jusqu'au bout. Rend (appels perdus, sorties)."""
    perdus, sorties = 0, []
    for i in range(12):
        force = ["--force-verrou"] if (copie / ".boussole.lock").exists() else []   # laissé par un programme tué
        code, s = lancer(copie, *force, "annoter", "--q2", "--simuler", *options)
        sorties.append(s)
        if code == 0:
            return perdus, sorties
        perdus += trancher(copie)
    raise RuntimeError("Pas terminé après douze relances :\n" + sorties[-1])


def repeter(racine: Path, dossier: Path, echantillon: int, simultanes: int = 8) -> dict[str, Any]:
    """Un passage sans incident, puis le même avec pannes et arrêts brutaux ; reprise ; comparaison ; retour arrière. Rien hors de `dossier`."""
    options = ("--max-cost", "500", "--plafond-total", "900", "--simultanes", str(simultanes))
    reference, coupee, t = dossier / "reference", dossier / "incidents", time.monotonic()
    x: dict[str, Any] = {"copie": copier(racine, reference, echantillon)["mesures"]}
    for _ in range(2):   # la copie à jour avec le code d'aujourd'hui : après, seules les lectures peuvent la changer
        code, s = lancer(reference, "mise-a-jour")
        if code:
            raise RuntimeError(s)
    shutil.copytree(reference, coupee)
    avant = {f: (coupee / "donnees" / f).read_bytes() for f in ("base_2027.json", "donnees_interface_2027.json", "decisions_2027.json")}
    code, s = lancer(reference, "annoter", "--q2", "--simuler", *options)
    if code:
        raise RuntimeError(s)
    x["reference"], n = controler(reference), len((reference / RELEVE).read_text(encoding="utf-8").splitlines())
    pannes = {str(n // 9): "delai", str(n // 8): "500", str(n // 7): "429", str(n // 6): "illisible", str(n // 5): "coupe"}
    scenarios = [{"appels": {**pannes, str(n // 3): "tuer"}}, {"appels": {str(n // 6): "sans_facture"}}, {"registre": {"conclure": [n // 5, "tuer_avant"]}},
                 {"ecritures": {"donnees_interface_2027.json": "tuer_apres"}}]
    codes, perdus = [], 0
    for sc in scenarios:
        for _ in range(6):   # le dernier arrêt tombe pendant l'application : il faut d'abord que tout soit lu
            force = ["--force-verrou"] if (coupee / ".boussole.lock").exists() else []
            code, s = lancer(coupee, *force, "annoter", "--q2", "--simuler", "@", *options, scenario=sc)
            perdus += trancher(coupee, sans_reponse=sc is scenarios[-1])
            if code != 3:
                break
        codes.append(code)
    p, _ = finir(coupee, *options)
    x["incidents"] = {"codes": codes, "appels_perdus": perdus + p, **controler(coupee)}
    memes = comparable(reference) == comparable(coupee)
    code, s = lancer(coupee, "annoter", "--q2", "--simuler", *options)
    encore = len((coupee / RELEVE).read_text(encoding="utf-8").splitlines()) == x["incidents"]["appels_recus_par_le_fournisseur"]
    lancer(coupee, "annoter", "--q2", "--retour-arriere")
    x["controles"] = {"les arrêts prévus ont eu lieu": codes == [CODE_TUE, 2, CODE_TUE, CODE_TUE], "même base et même export qu'un passage sans incident": memes,
                      "registre et relevé d'accord, référence": all(x["reference"]["controles"].values()), "registre et relevé d'accord, incidents": all(x["incidents"]["controles"].values()),
                      "relance après la fin : aucun appel": code == 0 and encore,
                      "retour arrière à l'octet près": avant == {f: (coupee / "donnees" / f).read_bytes() for f in avant}}
    x["secondes"] = round(time.monotonic() - t)
    return x


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("copier")
    s.add_argument("--racine", type=Path, required=True)
    s.add_argument("--copie", type=Path, required=True)
    s.add_argument("--echantillon", type=int, default=0)
    s = sub.add_parser("controler")
    s.add_argument("--copie", type=Path, required=True)
    s = sub.add_parser("repeter")
    s.add_argument("--racine", type=Path, required=True)
    s.add_argument("--dossier", type=Path, required=True)
    s.add_argument("--echantillon", type=int, default=0)
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    x = copier(a.racine, a.copie, a.echantillon) if a.action == "copier" else controler(a.copie) if a.action == "controler" else repeter(a.racine, a.dossier, a.echantillon)
    print(json.dumps(x, ensure_ascii=False, indent=1))
    return 0 if all(x.get("controles", {}).values()) else 1


if __name__ == "__main__":
    sys.exit(main())
