"""Lecture q2 par le registre des appels : des mesures à lire à leurs réponses, sans rien écrire dans la base.

Une `Passe` pose un questionnaire (la grille, ou la question « destination » seule) à deux lecteurs, puis à l'arbitre sur leurs désaccords.
L'état vient du registre (appels_2027) : relancer reprend où on en était, et un envoi identique n'est jamais payé deux fois. La base n'est
modifiée qu'ensuite, en une fois (application_q2_2027).

Le texte envoyé passe par masquage_2027 : nettoyé, masqué, puis relu ; une mesure où un nom resterait arrête tout avant le premier appel.
Les questions, les options, la consigne de l'arbitre et la règle de combinaison restent celles de lecture_q2, arbitrage_q2 et destination_q2.

Commandes : « annoter --q2 » (boussole_2027.py). Rapport : docs/notes/fiabilisation_renotation_2027.md.
"""
from __future__ import annotations

import json
import types
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import annotation_2027 as A
import appels_2027 as AP
import arbitrage_q2_2027 as ARB
import base_2027 as B
import contexte_2027 as CX
import decisions_2027 as DX
import destination_q2_2027 as DE
import essai_destination_2027 as ED
import essai_q2_2027 as E
import lecture_q2_2027 as L
import masquage_2027 as MQ
import questionnaire_q2_2027 as Q2
from commun_2027 import BATCH_URL, blind_names
from scoring_context_2027 import digest

URL_CHAT = "https://openrouter.ai/api/v1/chat/completions"
SIMULTANES = 4       # appels en même temps (--simultanes)
VAINES_MAX = 4       # réponses payées sans la mesure demandée, puis décision humaine
BATCH = " (batch)"   # contrat de l'arbitre en batch : autre prix


def items_envoyes(c: dict[str, Path], base: dict[str, Any], decisions: list[dict[str, Any]], mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ce qui partira pour chaque mesure, masqué et vérifié."""
    noms, lexique = blind_names(base.get("candidates") or []), B.lire_json(c["lexique"], {})
    par: dict[str, list[dict[str, Any]]] = {}
    for d in decisions:
        if d["type"] == "retraiter":
            par.setdefault(d["uid"], []).append(d)
    out, fuites = [], []
    for m in mesures:
        it = MQ.item_envoye(CX.item(m, set(), c["corpus"] / "texts", lexique, lambda t: t, A.reprises(m, par.get(m["uid"], []))), noms)
        if f := MQ.fuites(E.etat(it), noms):
            fuites.append(f"{m['uid']} ({', '.join(f)})")
        out.append(it)
    if fuites:
        raise ValueError(f"{len(fuites)} mesures laissent encore voir leur auteur, aucun envoi : {' ; '.join(fuites[:5])}. Compléter donnees/masquage_2027.json.")
    if len({i["id"] for i in out}) != len(out):
        raise ValueError("Identifiants courts en collision.")
    return out


# --- Les deux questionnaires -----------------------------------------------------------------------------------------------------------

def _reponse_lue(modele: str, r: dict[str, Any]) -> dict[str, Any]:
    return DX._answers(DX.reponse_ci(r) if DX.chez_ci(modele) else r)


def _controle_lot(questions: Any) -> Any:
    """Une réponse n'est utilisable que si chaque question de son appel l'est (les conditions d'une question sont dans le même appel)."""
    textes = {"conditions": {k: Q2.CONDITIONS[k] for k in questions if k in Q2.CONDITIONS}, "questions": {k: Q2.QUESTIONS[k] for k in questions if k in Q2.QUESTIONS}}
    return lambda reponses: E.lire_decision({"answers": reponses}, textes=textes)


def grille() -> types.SimpleNamespace:
    dec = L.decision()

    def litige(it: dict[str, Any], l1: Any, l2: Any) -> dict[str, Any] | None:
        lits = ARB.litiges(l1, l2, it["id"])
        return ARB.item(it, lits) if lits else None
    return types.SimpleNamespace(
        nom="grille", requetes=dec.requetes, lire=lambda reponses: E.lire_decision({"answers": reponses}), controles=[_controle_lot(q) for q in E.LOTS],
        litige=litige, requete_arbitre=ARB.requete, lire_arbitre=ARB.lire, lot=L.TAILLE_LOT, part=L.PART_ARBITRAGE,
        conclure=lambda l1, l2, ia, a: L.combiner(l1, l2, ia and ia["litiges"], a))


def destination() -> types.SimpleNamespace:
    q = DE.question()
    lecteur, juge = ED.methode_lecteur(q), ED.methode_arbitre(q)

    def conclure(l1: Any, l2: Any, ia: Any, a: Any) -> dict[str, Any]:
        if ia is None:
            return {"valeur": l1["value"], "confiance": round((l1["confidence"] + l2["confidence"]) / 2, 2), "arbitre": False}
        return {"valeur": a["value"], "confiance": round(float(a["confidence"]), 2), "arbitre": True}
    return types.SimpleNamespace(
        nom="destination", requetes=lecteur.requetes, lire=lambda reponses: lecteur.lire({"answers": reponses}), controles=[lambda r: lecteur.lire({"answers": r})],
        litige=lambda it, l1, l2: None if l1["value"] == l2["value"] else ED.item_arbitre(it, l1["value"], l2["value"]),
        requete_arbitre=juge.requete, lire_arbitre=juge.lire, lot=ED.TAILLE_LOT, part=ED.PART_DESACCORD, conclure=conclure)


def systeme(contrats: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Qui lit, avec quels textes et quelles limites : ce qui ne change pas pendant une campagne."""
    qs = {k: ARB._question(k) for k in Q2.QUESTIONS}
    return {"lecteurs": list(L.LECTEURS), "arbitre": L.ARBITRE, "effort": L.EFFORT_ARBITRE, "methode": L.METHODE,
            "textes": digest([E.REGLES, E.questions_decision("score"), [list(x) for x in E.LOTS], ARB.CONSIGNE, ARB.schema(), qs, DE.question(), ED.CONSIGNE]),
            "limites": digest({m: (contrats.get(m) or {}).get("imposer") for m in (*L.LECTEURS, L.ARBITRE)})}


# --- Une passe --------------------------------------------------------------------------------------------------------------------------------

class Passe:
    """Deux lecteurs puis l'arbitre, sur ces items. `resultats` : id -> réponse retenue ; `attend` : id -> ce qui manque encore."""

    def __init__(self, methode: types.SimpleNamespace, items: list[dict[str, Any]], registre: AP.Registre | None, contrats: dict[str, dict[str, Any]]):
        self.m, self.R, self.contrats = methode, registre, contrats
        self.items = {it["id"]: it for it in items}
        self.lecteurs, self.arbitre, self.effort = L.LECTEURS, L.ARBITRE, L.EFFORT_ARBITRE
        self.resultats: dict[str, Any] = {}
        self.attend: dict[str, str] = {}
        self.file: dict[str, dict[str, Any]] = {}   # à arbitrer
        self._cles: dict[tuple[str, str], list[tuple[str, int]]] = {}
        self._vaines: dict[str, int] = {}
        self.actualiser()

    def _requetes(self, modele: str, it: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        return [DX.corps_fournisseur(r) for r in self.m.requetes(modele, it)]

    def cles(self, modele: str, it: dict[str, Any]) -> list[tuple[str, int]]:
        """(empreinte, octets) de chaque appel de ce lecteur pour cette mesure."""
        k = (modele, it["id"])
        if k not in self._cles:
            octets = [(a, AP.en_octets(AP.avec_limites(self.contrats.get(modele), c))) for a, c in self._requetes(modele, it)]
            self._cles[k] = [(AP.empreinte(a, o), len(o)) for a, o in octets]
        return self._cles[k]

    def cle_fiche(self, ia: dict[str, Any]) -> str:
        """Même mesure, mêmes désaccords, même arbitre : même clé, quel que soit le lot où elle part et son prix."""
        return AP.empreinte(URL_CHAT, AP.en_octets(self.m.requete_arbitre(self.arbitre, [ia], self.effort)))

    def _lecture(self, modele: str, it: dict[str, Any], recues: set[str]) -> Any:
        cles = [k for k, _ in self.cles(modele, it)]
        if not recues.issuperset(cles):
            return None
        reponses: dict[str, Any] = {}
        for k in cles:
            reponses.update(_reponse_lue(modele, self.R.reponse(k)))
        return self.m.lire(reponses)

    def _arbitrage(self, ia: dict[str, Any]) -> tuple[Any, str]:
        """(arbitrage, ce qui manque). Une réponse payée où la mesure n'est pas est comptée comme vaine."""
        vaines, manque = 0, "arbitre"
        for etat, r in self.R.de_fiche(self.cle_fiche(ia)):
            if etat == "recu":
                try:
                    x = self.m.lire_arbitre(r, [ia]).get(ia["id"])
                except ValueError:
                    x = None
                if x is not None:
                    return x, ""
            if etat in ("recu", "illisible"):
                vaines += 1
            elif etat in ("parti", "depose", "incertain"):
                manque = {"depose": "batch en cours", "parti": "en route", "incertain": "sans réponse, à rapprocher"}[etat]
        self._vaines[ia["id"]] = vaines
        return None, "réponses inutilisables, à trancher" if vaines >= VAINES_MAX else manque

    def actualiser(self) -> None:
        """Relit le registre pour les mesures pas encore conclues. Une mesure à la fois : les lectures complètes ne restent pas en mémoire."""
        self.file, self.attend = {}, {}
        recues = self.R.recues() if self.R else set()
        for i, it in self.items.items():
            if i in self.resultats:
                continue
            ls = [self._lecture(x, it, recues) for x in self.lecteurs] if recues else [None]
            if any(x is None for x in ls):
                self.attend[i] = "lecteurs"
                continue
            ia, a = self.m.litige(it, *ls), None
            if ia is not None:
                a, manque = self._arbitrage(ia)
                if a is None:
                    self.attend[i] = manque
                    if manque == "arbitre":
                        self.file[i] = ia
                    continue
            self.resultats[i] = self.m.conclure(*ls, ia, a)

    def _envois_lecteurs(self, moteur: AP.Moteur) -> Iterator[AP.Envoi]:
        recues = self.R.recues()
        for modele in self.lecteurs:
            for i, it in self.items.items():
                if i in self.resultats:
                    continue
                for (cle, _), controle, (adresse, corps) in zip(self.cles(modele, it), self.m.controles, self._requetes(modele, it), strict=True):
                    if cle not in recues:
                        yield moteur.preparer(modele, adresse, corps, self.m.nom, [i], controler=lambda r, c=controle, x=modele: c(_reponse_lue(x, r)))

    def _envois_arbitre(self, moteur: AP.Moteur, batch: bool = False) -> Iterator[AP.Envoi]:
        """Lots de mesures jamais arbitrées ; une mesure déjà revenue sans réponse utilisable part seule."""
        neuves = [x for i, x in self.file.items() if not self._vaines.get(i)]
        lots = [neuves[i:i + self.m.lot] for i in range(0, len(neuves), self.m.lot)] + [[x] for i, x in self.file.items() if self._vaines.get(i)]
        for lot in lots:
            yield moteur.preparer(self.arbitre, URL_CHAT, self.m.requete_arbitre(self.arbitre, lot, self.effort), f"{self.m.nom}_arbitre", [x["id"] for x in lot],
                                  [self.cle_fiche(x) for x in lot], lambda r, lot=lot: self.m.lire_arbitre(r, lot), self.arbitre + BATCH if batch else None)

    def lire(self, moteur: AP.Moteur, simultanes: int = SIMULTANES, arbitre: bool = True) -> None:
        """Lecteurs, puis arbitre. Lève `AP.Arret` au premier motif d'arrêt ; ce qui est reçu est déjà rangé."""
        if "lecteurs" in self.attend.values():
            moteur.demander_tous(self._envois_lecteurs(moteur), simultanes)
            self.actualiser()
        for _ in range(VAINES_MAX):
            if not (arbitre and self.file):
                break
            moteur.demander_tous(self._envois_arbitre(moteur), simultanes)
            self.actualiser()

    def deposer(self, moteur: AP.Moteur) -> tuple[str, int]:
        envois = list(self._envois_arbitre(moteur, batch=True))
        return moteur.deposer_batch(envois, BATCH_URL, self.arbitre), len(envois)

    def reste(self) -> dict[str, Any]:
        """Appels à faire et leur maximum prouvé ; `maximum` à None, avec la raison, si un contrat manque."""
        recues = self.R.recues() if self.R else set()
        out: dict[str, Any] = {"mesures": len(self.items), "conclues": len(self.resultats), "attend": dict(Counter(self.attend.values())), "appels_lecteurs": {}}
        maximum, pourquoi = 0, []
        for modele in self.lecteurs:
            restants = [o for i, it in self.items.items() if self.attend.get(i) == "lecteurs" for k, o in self.cles(modele, it) if k not in recues]
            out["appels_lecteurs"][modele] = len(restants)
            try:
                c = AP.Contrat(modele, self.contrats.get(modele))
                maximum += sum(c.maximum({}, o) for o in restants)
            except AP.MaximumInconnu as exc:
                pourquoi.append(str(exc))
        out["a_arbitrer"], out["a_arbitrer_estime"] = len(self.file), len(self.file) + round(self.m.part * out["attend"].get("lecteurs", 0))
        return {**out, "maximum_lecteurs": None if pourquoi else AP.dollars(maximum), "pourquoi": pourquoi}


# --- Renotation : la grille, puis la destination ------------------------------------------------------------------------------------------------------

class Renotation:
    def __init__(self, base: dict[str, Any], decisions: list[dict[str, Any]], mesures: list[dict[str, Any]], items: list[dict[str, Any]],
                 registre: AP.Registre | None, contrats: dict[str, dict[str, Any]]):
        self.mesures = {it["id"]: m for m, it in zip(mesures, items, strict=True)}
        self.items, self.R, self.contrats = {it["id"]: it for it in items}, registre, contrats
        self.par = B.decisions_par_mesure(decisions)
        self.grille = Passe(grille(), items, registre, contrats)
        self.dest: Passe | None = None
        self._suivre()

    def manifeste(self) -> dict[str, Any]:
        """Mesures visées et empreinte de leurs appels aux lecteurs : version, texte masqué, questions et modèles y sont."""
        return {"mesures": {m["uid"]: [len(m["versions"]), digest([self.grille.cles(x, self.items[i]) for x in L.LECTEURS])] for i, m in self.mesures.items()}}

    def _a_une_destination(self, i: str) -> bool:
        """Même règle que destination_q2_2027.a_lire, sur les réponses qui viennent d'être retenues et les corrections humaines."""
        m, d = self.mesures[i], self.par.get(self.mesures[i]["uid"], [])
        r = {**self.grille.resultats[i]["reponses"], **(B.vue(m, d)[1]["corrections"] if d else {})}
        return m["statut"] == "active" and bool(r.get("degre")) and r.get("eco_depense") in DE.CONCERNEES

    def _suivre(self) -> None:
        self.dest = Passe(destination(), [self.items[i] for i in self.grille.resultats if self._a_une_destination(i)], self.R, self.contrats)

    def lire(self, moteur: AP.Moteur, simultanes: int = SIMULTANES, arbitre: bool = True) -> None:
        self.grille.lire(moteur, simultanes, arbitre)
        self._suivre()
        if arbitre:
            self.dest.lire(moteur, simultanes)

    def resultats(self) -> dict[str, tuple[dict[str, Any], dict[str, Any] | None]]:
        """uid -> (grille, destination ou None si la question ne se pose pas), mesures entièrement lues seulement."""
        return {self.mesures[i]["uid"]: (r, self.dest.resultats.get(i)) for i, r in self.grille.resultats.items() if i not in self.dest.attend}

    def attend(self) -> Counter:
        return Counter(self.grille.attend.values()) + Counter(f"destination : {x}" for x in self.dest.attend.values())


# --- Commandes ----------------------------------------------------------------------------------------------------------------------------------------------

def _dire(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False)


def _choisies(args: Any) -> set[str]:
    uids = set(args.uid or [])
    if getattr(args, "uids", None):   # fichier : un uid par ligne
        uids |= {x.strip() for x in Path(args.uids).read_text(encoding="utf-8").splitlines() if x.strip()}
    return uids


class Session:
    """Contrats, registre et connexion d'une commande : ceux de la production, ou ceux d'une simulation. Rien n'est créé par un plan."""

    def __init__(self, c: dict[str, Path], args: Any):
        self.c, self.args, self.sim = c, args, None
        if getattr(args, "simuler", None) is not None:
            import simulation_q2_2027 as SIM
            self.sim = SIM.ouvrir(c, args.simuler)
        elif (args.max_cost > 0 or getattr(args, "batch_collect", False)) and (c["donnees"].parent / "SIMULATION.json").exists():
            raise ValueError("Copie de simulation : ajouter --simuler. Rien n'est payé sur une copie.")
        self.contrats = self.sim.contrats if self.sim else AP.lire_contrats(c["contrats"])
        self.agit = args.max_cost > 0 or any(getattr(args, x, False) for x in ("batch_collect", "appliquer"))
        self.registre = self._registre() if self.agit or c["appels"].exists() else None

    def verifier_contrats(self) -> None:
        """Contrats de tous les modèles, pas seulement celui du premier appel. Lève `AP.MaximumInconnu`."""
        for x in (*L.LECTEURS, L.ARBITRE):
            AP.Contrat(x, self.contrats.get(x))

    def _registre(self) -> AP.Registre:
        return AP.Registre(self.c["appels"], simulation=bool(self.sim), durable=not self.sim or self.sim.durable)

    def envoyer(self) -> Any:
        """Connexion aux fournisseurs. Les clés viennent du .env ; il en manque une : rien ne part."""
        if self.sim:
            return self.sim.envoyer
        import modeles_2027 as M
        M.charger_env()
        self.cles = {x: M.cle(x) for x in (*L.LECTEURS, L.ARBITRE)}
        return lambda adresse, corps, modele: AP.envoyer_http(adresse, corps, self.cles[modele])

    def lire(self, quoi: Any, campagne: str | None) -> str | None:
        """Un passage payant sous --max-cost ; rend la raison d'un arrêt, ou None s'il est allé au bout."""
        from llm_logging_2027 import LLMJournal
        args, arret = self.args, None
        self.verifier_contrats()
        envoyer = self.envoyer()
        passage = self.registre.ouvrir_passage(AP.pico(args.max_cost), campagne)
        self.c["logs"].mkdir(parents=True, exist_ok=True)
        journal = LLMJournal(self.c["logs"] / f"llm_{B.maintenant()[:19].replace(':', '')}_q2_{passage}.jsonl", secrets=tuple(getattr(self, "cles", {}).values()))
        moteur = AP.Moteur(self.registre, self.contrats, passage, envoyer, journal, pauses=E.PAUSE, **(self.sim.reglages if self.sim else {}))
        try:
            if getattr(args, "batch_submit", False):
                passe = quoi.grille if quoi.grille.file else quoi.dest
                if not passe.file or "lecteurs" in passe.attend.values():
                    raise ValueError("--batch-submit : les deux lecteurs d'abord (--lecteurs-seuls), puis l'arbitre en batch.")
                ident, n = passe.deposer(moteur)
                print(f"Batch déposé : {ident}, {n} requêtes. Récupérer avec --batch-collect.")
            else:
                quoi.lire(moteur, max(1, getattr(args, "simultanes", None) or SIMULTANES), not getattr(args, "lecteurs_seuls", False))
        except (AP.Arret, AP.Bloque) as exc:
            arret = str(exc)
        finally:
            self.registre.fermer_passage(passage, arret)
            journal.close()
        print(f"  Passage {passage} : {moteur.envoyes} appels, {AP.dollars(self.registre.compte(passage)):.4f} $ comptés (maximum des appels sans facture compris).")
        return arret

    def recueillir(self) -> None:
        envoyer = self.envoyer()
        for (b,) in self.registre.lignes("SELECT DISTINCT batch FROM appels WHERE etat = 'depose'"):
            print(f"  Batch : {_dire(AP.recueillir_batch(self.registre, b, envoyer, BATCH_URL))}")

    def fermer(self) -> None:
        if self.registre:
            self.registre.fermer()


def commande(c: dict[str, Path], args: Any, executer: Any) -> int:
    """annoter --q2. Codes : 0 fini ou plan ; 2 arrêt (plafond, facture, refus) ; 3 lecture incomplète, rien d'appliqué."""
    import application_q2_2027 as APP
    if getattr(args, "retour_arriere", None) is not None:
        print(f"Retour arrière : {_dire(APP.retour(c, args.retour_arriere or None))}. Les décisions prises depuis restent ; « mise-a-jour » les réapplique.")
        return 0
    base, decisions, s = B.lire_json(c["base"]), B.lire_json(c["decisions"], []), Session(c, args)
    try:
        return _lecture(c, args, executer, APP, base, decisions, s)
    except (AP.Arret, APP.Ecarts) as exc:
        print(f"Arrêt : {exc}")
        return 2
    finally:
        s.fermer()


def _lecture(c: dict[str, Path], args: Any, executer: Any, APP: Any, base: dict[str, Any], decisions: list[dict[str, Any]], s: Session) -> int:
    paye = args.max_cost > 0
    a_lire = {m["uid"] for m in L.a_lire(base, decisions)}
    mesures = L.a_lire(base, decisions, _choisies(args) or None, relues=getattr(args, "appliquer", False) and not paye)[:args.limit or None]
    hors = len(a_lire - {m["uid"] for m in mesures})
    # des mesures déjà notées par un autre système : la base ne doit jamais mélanger les deux, tout s'applique ensemble
    renotation = any((m.get("annotation") or {}).get("reponses") and not L.meme_systeme(m["annotation"]) for m in base["mesures"] if m["statut"] in ("active", "non_reprise"))
    ouverte = s.registre.campagne_ouverte() if s.registre else None
    if not mesures:
        if ouverte and s.agit and not a_lire:   # coupure après l'écriture de la base : il ne restait qu'à clore
            s.registre.clore_campagne(ouverte["id"], "appliquee")
        print("Lecture q2 : rien à lire.")
        return 0
    items = items_envoyes(c, base, decisions, mesures)
    if getattr(args, "batch_collect", False):
        s.recueillir()
    ren = Renotation(base, decisions, mesures, items, s.registre, s.contrats)
    reste = ren.grille.reste()
    print(f"Plan lecture q2 ({L.METHODE}{', simulation' if s.sim else ''}) : {_dire({**reste, 'hors_selection': hors, 'renotation': renotation})}")
    print(f"  lecteurs : {', '.join(L.LECTEURS)} ; arbitre : {L.ARBITRE} ({L.EFFORT_ARBITRE}) sur les désaccords, puis destination de l'argent.")
    print(f"  masquage : aucun nom visible ; {sum(bool(MQ.residuels(it)) for it in items)} mesures gardent un indice faible, laissé exprès (masquage_2027).")
    if not s.agit:
        print("Aucun appel lancé. --max-cost <dollars> pour lire" + (" ; renotation : --plafond-total <dollars> fixe celui de toute la campagne." if renotation else "."))
        return 0
    arret = None
    if paye:
        total = getattr(args, "plafond_total", None)
        if renotation and total is None and not (ouverte and ouverte["plafond"]):
            print(f"La base est notée par un autre système : ceci est une renotation ({len(mesures)} mesures). Elle se lance à part, avec --plafond-total. Aucun appel.")
            return 3
        s.verifier_contrats()   # avant d'ouvrir la campagne : les remplir ensuite changerait un système déjà figé
        libre = ouverte is not None and ouverte["plafond"] is None and not renotation   # lecture courante : les nouveautés du jour s'ajoutent
        campagne = s.registre.ouvrir_campagne({**ren.manifeste(), "textes": {m["uid"]: it for m, it in zip(mesures, items)}}, systeme(s.contrats),
                                              AP.pico(total) if total else None, getattr(args, "nouvelle_campagne", False) or libre)
        arret = s.lire(ren, campagne)
        if arret:
            print(f"  Arrêt : {arret}")
    attend, res = ren.attend(), ren.resultats()
    if getattr(args, "appliquer", False) and not paye:
        attend = Counter({k: v for k, v in attend.items() if any(ren.mesures[i]["uid"] in a_lire for i in ren.grille.attend)}) if not renotation else attend
    if attend or hors:
        print(f"  Reste : {_dire({**attend, **({'hors sélection' : hors} if hors else {})})}")
    if renotation and (attend or hors) and not getattr(args, "partiel", False):
        print(f"Rien n'est appliqué : {len(res)} mesures sont entièrement lues, et la base ne mélange pas deux systèmes. Relancer reprend où on en est.")
        return 2 if arret else 3
    if not res:
        return 2 if arret else 0
    ouverte = s.registre.campagne_ouverte()
    nom = ouverte["id"] if ouverte else f"recombinaison-{B.maintenant()[:10]}"
    resume = APP.appliquer(c, executer, res, nom, {"lecture_q2": len(res), "cout": AP.dollars(s.registre.compte())})
    if ouverte and not attend and not hors:
        s.registre.clore_campagne(ouverte["id"], "appliquee")
    print(f"Lectures q2 appliquées : {len(res)} ; base : {_dire(L.resume(B.lire_json(c['base'])))}")
    print(json.dumps(resume, ensure_ascii=False, indent=1))
    return 2 if arret else 0


class _Destination:
    """La question « destination » seule, avec la forme attendue par `Session.lire`."""

    def __init__(self, items: list[dict[str, Any]], s: Session):
        self.dest = self.grille = Passe(destination(), items, s.registre, s.contrats)

    def lire(self, moteur: AP.Moteur, simultanes: int, arbitre: bool) -> None:
        self.dest.lire(moteur, simultanes, arbitre)


def commande_destination(c: dict[str, Path], args: Any, executer: Any) -> int:
    """annoter --q2 --destination : la question seule, sur les mesures déjà notées. Les lectures payées pendant l'essai servent toujours."""
    import application_q2_2027 as APP
    base, decisions, s = B.lire_json(c["base"]), B.lire_json(c["decisions"], []), Session(c, args)
    try:
        mesures = DE.a_lire(base, decisions, _choisies(args) or None)[:args.limit or None]
        essai = DE.etat(DE.items(c, base, decisions, mesures), [B.lire_json(c[x], {}) for x in ("cache_destination_q2", "cache_essai_destination")], L.LECTEURS, L.ARBITRE, L.EFFORT_ARBITRE)["finales"]
        items = items_envoyes(c, base, decisions, mesures)
        quoi = _Destination([it for it in items if it["id"] not in essai], s)
        print(f"Plan destination A12 ({DE.METHODE}) : {_dire({**quoi.dest.reste(), 'deja_lues_pendant_l_essai': len(essai)})}")
        if not s.agit:
            print("Aucun appel lancé. --max-cost <dollars> pour lire, --appliquer pour ranger les lectures déjà faites.")
            return 0
        arret = s.lire(quoi, None) if args.max_cost > 0 and quoi.dest.attend else None
        if arret:
            print(f"  Arrêt : {arret}")
        res = {m["uid"]: (None, x) for m, it in zip(mesures, items) if (x := quoi.dest.resultats.get(it["id"]) or essai.get(it["id"]))}
        if res:
            resume = APP.appliquer(c, executer, res, f"destination-{B.maintenant()[:10]}", {"destination_q2": len(res)}, destination_seule=True)
            print(f"Destinations appliquées : {len(res)} (en attente : {len(items) - len(res)}) ; base : {_dire(DE.resume(B.lire_json(c['base'])))}")
            print(json.dumps(resume, ensure_ascii=False, indent=1))
        return 2 if arret else 0
    except (AP.Arret, APP.Ecarts) as exc:
        print(f"Arrêt : {exc}")
        return 2
    finally:
        s.fermer()


def commande_appels(c: dict[str, Path], args: Any) -> int:
    """appels etat | rapprocher | redemander : aucun appel, aucun effet sur la base."""
    if not c["appels"].exists():
        print("Aucun appel enregistré.")
        return 0
    r = AP.Registre(c["appels"], simulation=(c["donnees"].parent / "SIMULATION.json").exists())
    try:
        if args.action == "rapprocher":
            r.rapprocher(args.id, args.cout, args.preuve)
        elif args.action == "redemander":
            r.redemander(args.id, args.preuve)
        print(json.dumps(r.etat(), ensure_ascii=False, indent=1))
    finally:
        r.fermer()
    return 0
