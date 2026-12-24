"""Tableau de bord local du pipeline unifie (spec_pipeline_unifie_2027.md, section 7).

  python .\\tableau_de_bord_2027.py            # http://127.0.0.1:8765
  python .\\boussole_2027.py tableau-de-bord   # equivalent
  python .\\tableau_de_bord_2027.py --reseau   # aussi depuis le telephone (reseau local, lien avec jeton)

Ecoute par defaut sur 127.0.0.1. Avec --reseau, ecoute sur le reseau local : une autre machine n'entre qu'avec le lien
d'acces (jeton secret, garde dans .boussole_jeton), qui depose un cookie ; l'ordinateur lui-meme n'en a pas besoin.
Ecrit seulement decisions_2027.json, sources_2027.json, liens_votes_2027.json (liens vote-mesure, onglet Votes),
contributions_2027.json et signalements_2027.json (statut des sources proposees et des erreurs signalees par le
public) et les fichiers deposes (corpus_programmes/depots/). Ne lit jamais .env. Le seul run lancable depuis la page est la mise a jour gratuite
(calculs, file, export, bilan). Seul appel payant possible d'ici : la recherche par le sens (onglet Mesures), avec la
cle dediee de .env.recherche et son plafond mensuel (recherche_semantique_2027.py), modele local en secours.
"""
from __future__ import annotations

from texte_lecture_2027 import nettoyer
import argparse
import base64
import difflib
import hashlib
import hmac
import json
import re
import secrets
import socket
import threading
import traceback
from collections import Counter
from datetime import datetime
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import base_2027 as B
import boussole_2027 as BO
import contributions_2027 as CT
import mesure_2027 as MS
import rapport_mesure_2027 as RM
import veille_2027 as VE
import descripteurs_2027 as D
import questionnaire_2027 as Q
import questionnaire_q2_2027 as Q2
import votes_2027 as V
from programme_corpus_2027 import PARCOURS_DEFAUT, normaliser_parcours

PAGE = Path(__file__).parent / "web" / "tableau_de_bord_2027.html"
TYPES_SOURCE = CT.TYPES_SOURCE
MOTIFS_ECART = ("pas d'erreur", "deja corrige", "incomprehensible", "hors sujet", "doublon", "autre")
MOTIFS_REFUS = ("deja dans le corpus", "pas du candidat ou de sa campagne", "lien inaccessible ou payant",
                "hors sujet", "doublon", "autre")
MOTIFS_REJET = ("pas une mesure", "hors programme", "doublon", "mauvaise attribution", "citation introuvable", "autre")
EXTENSIONS = {".pdf": "application/pdf", ".html": "text/html", ".htm": "text/html", ".txt": "text/plain",
              ".md": "text/markdown", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
TAILLE_MAX = 50 * 1024 * 1024
COOKIE = "boussole_jeton"
FICHIER_JETON = ".boussole_jeton"
LIBELLES_MOTIFS = {
    "mesure_modifiee": "Mesure modifiée", "decision_a_revoir": "Décision à revoir",
    "rapprochement_incertain": "Rapprochement incertain", "deplacement_fort": "Déplacement fort",
    "axe_perdu_ou_gagne": "Axe perdu ou gagné", "nouvelle_mesure": "Nouvelle mesure", "confiance_basse": "Confiance basse",
    "divergence_lectures": "Lectures divergentes", "aide_sans_effet": "Aide sans effet", "non_reprise": "Non reprise"}


def normal(texte: Any) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", str(texte or "").casefold()).split())



def questions_q2() -> dict[str, Any]:
    """Questions q2 au format de la fiche (libelle, consigne, choix expliques) ; une question a condition peut valoir
    « non concerne » (null). Les motifs d'arbitrage sont expliques dans la fiche."""
    oui_non = {Q2.OUI: "Oui", Q2.NON: "Non"}
    questions = {k: {"libelle": q["libelle"], "instructions": q["question"],
                     "criteria": {v: (f"{oui_non[v]} : {t}" if q["type"] == "oui_non" else t) for v, t in q["options"].items()}}
                 for k, q in Q2.QUESTIONS.items()}
    return {"questions": questions, "conditionnelles": [k for k, q in Q2.QUESTIONS.items() if q["condition"]],
            "mots": {k: {v: (oui_non[v] if q["type"] == "oui_non" else t.split(" : ")[0] if " : " in t[:60] else v.replace("_", " "))
                         for v, t in q["options"].items()} for k, q in Q2.QUESTIONS.items()},
            "motifs_arbitrage": Q2.MOTIFS_ARBITRAGE}

class Etat:
    """Base, decisions et export precedent en memoire ; rechargement si les fichiers changent sur le disque."""

    def __init__(self, racine: Path):
        self.racine = racine
        self.c = BO.chemins(argparse.Namespace(racine=str(racine)))
        for k, f in (("roles", "roles_propositions_2027"), ("classement", "classement_sous_themes_2027"), ("sujets", "sous_themes_2027")):
            self.c[k] = self.c["donnees"] / f"{f}.json"
        self.c["manifeste"] = self.c["corpus"] / "manifest.json"
        self.c["depots"] = self.c["corpus"] / "depots"
        self.verrou = threading.Lock()
        self.job: dict[str, Any] = {"etat": "aucun"}
        self._mtimes: dict[str, float] = {}
        self.base: dict[str, Any] = {}
        self.decisions: list[dict[str, Any]] = []
        self.precedent: dict[str, dict[str, Any]] = {}
        self.recharger(force=True)
        self.votes = V.Donnees(self.c)
        self.sens = None  # recherche par le sens (moteurs API puis local), prepares a la premiere recherche

    def recharger(self, force: bool = False) -> None:
        mt = {k: self.c[k].stat().st_mtime if self.c[k].exists() else 0 for k in ("base", "decisions", "export", "roles", "classement", "sujets")}
        if not force and mt == self._mtimes:
            return
        self.base = BO.charger_base(self.c)
        self.decisions = B.lire_json(self.c["decisions"], [])
        self.precedent = BO.export_precedent(self.c, self.base)
        self.par_uid = {m["uid"]: m for m in self.base["mesures"]}
        self.noms = {c["id"]: c.get("name") or c["id"] for c in self.base.get("candidates", [])}
        self.themes = {t["id"]: t.get("label") or t["id"] for t in self.base.get("themes", [])}
        import roles_2027 as RO
        self.sujets = RO.pour_tableau_de_bord(self.base, self.c["donnees"])   # None avant la migration vers les sujets
        # la recherche par le sens filtre sur theme_id : une vue de la base ou il vaut la categorie du sujet
        self.base_par_sujet = self.base if self.sujets is None else {
            **self.base, "mesures": [{**m, "theme_id": self.theme_de(m)} for m in self.base["mesures"]]}
        self._mtimes = mt

    def theme_de(self, m: dict[str, Any]) -> str | None:
        """Categorie du sujet principal ; l'ancien theme seulement avant la migration."""
        return m["theme_id"] if self.sujets is None else self.sujets[m["uid"]]["t"]

    def theme_affiche(self, m: dict[str, Any]) -> str:
        t, s = self.theme_de(m), (self.sujets or {}).get(m["uid"]) or {}
        nom = self.themes.get(t, t) or "sans sujet"
        roles = {"reprise": f"répète {s.get('vers')}", "incluse": f"incluse dans {s.get('vers')}", "sans_mesure": "sans mesure précise"}
        return f"{nom} · {roles[s['role']]}" if s.get("role") else nom

    # --- lecture ---------------------------------------------------------------------------------------------------
    def resume(self, m: dict[str, Any]) -> dict[str, Any]:
        v = m["versions"][-1]
        return {"uid": m["uid"], "c": m["candidate_id"], "candidat": self.noms.get(m["candidate_id"], m["candidate_id"]),
                "t": self.theme_de(m), "theme": self.theme_affiche(m), "title": v["title"],
                "statut": m["statut"], "version": v["n"], "file": m.get("file") or [],
                "eco": (m.get("calculs") or {}).get("axes", {}).get("eco"), "annotee": bool(m.get("annotation"))}

    def etat(self) -> dict[str, Any]:
        runs = sorted(self.c["runs"].glob("*.json")) if self.c["runs"].exists() else []
        dernier = B.lire_json(runs[-1]) if runs else None
        md = runs[-1].with_suffix(".md").read_text(encoding="utf-8") if runs and runs[-1].with_suffix(".md").exists() else ""
        # Dernier batch envoye (annotation ou complement), lu localement : pas d'appel.
        etats = [f for f in [self.c["batch_annotation"], *self.c["donnees"].glob("complement_*_batch_2027.json")] if f.exists()]
        dernier_batch = max(etats, key=lambda f: f.stat().st_mtime) if etats else None
        batch = {**(B.lire_json(dernier_batch) or {}), "fichier": dernier_batch.name} if dernier_batch else {}
        batch.pop("lots", None)  # volumineux, inutile a la page
        sources = B.lire_json(self.c["sources"], {"ajouts": []})
        return {
            "mesures": dict(Counter(m["statut"] for m in self.base["mesures"])),
            "file": dict(Counter(f["motif"] for m in self.base["mesures"] for f in m.get("file") or [])),
            "libelles_motifs": LIBELLES_MOTIFS, "decisions": len(self.decisions),
            "decisions_non_appliquees": sum(d["date"] >= (self.base["meta"].get("calcule_le") or "") for d in self.decisions),
            "base_mise_a_jour": self.base["meta"].get("calcule_le") or self.base["meta"].get("mis_a_jour_le"), "dernier_run": dernier, "dernier_run_md": md,
            "nouveautes": B.lire_json(self.c["nouveautes"]),
            "batch": {k: batch.get(k) for k in ("batch_id", "status", "submitted_at", "collected_at", "estimate", "cost", "fichier")} if batch else None,
            "sources_en_attente": sum(s.get("statut") == "en_attente" for s in sources.get("ajouts", [])),
            "contributions_en_attente": sum(c.get("statut") == "en_attente"
                                            for c in CT.lire(self.c["contributions"])["contributions"]),
            "veille_en_attente": len(VE.en_attente(self.c)),
            "signalements_en_attente": sum(x.get("statut") == "en_attente"
                                           for x in CT.lire(self.c["signalements"], "signalements")["signalements"]),
            "run_en_cours": self.c["verrou"].exists(), "job": self.job,
            "candidats": self.noms, "themes": self.themes, "votes": self.votes_resume(),
        }

    # --- votes (phase 2) -------------------------------------------------------------------------------------------
    def votes_resume(self) -> dict[str, Any]:
        self.votes.recharger()
        liens = self.votes.liens(self.par_uid)
        return {"votants": len(self.votes.votants), "scrutins": len(self.votes.scrutins), "liens": len(liens),
                "a_revoir": sum(x["etat"] == "a_revoir" for x in liens)}

    def votes_etat(self) -> dict[str, Any]:
        self.votes.recharger()
        r = self.votes_resume()
        return {**self.votes.etat(self.noms), "nb_scrutins": r["scrutins"], "nb_liens": r["liens"], "a_revoir": r["a_revoir"],
                "relations": V.RELATIONS, "portees": V.PORTEES}

    def votes_scrutins(self, q: dict[str, str]) -> dict[str, Any]:
        self.votes.recharger()
        if q.get("candidat") not in self.votes.votants:
            raise ValueError("Ce candidat n'a pas de votes importés.")
        return self.votes.chercher(q["candidat"], q.get("q", ""), q.get("legislature") or None, q.get("portee") or None,
                                   q.get("position") or None, max(int(q.get("offset", 0)), 0), min(int(q.get("limit", 50)), 200))

    def votes_scrutin(self, sid: str, candidat: str | None) -> dict[str, Any]:
        self.votes.recharger()
        return self.votes.detail(sid, candidat or "")

    def votes_liens(self, q: dict[str, str]) -> dict[str, Any]:
        self.votes.recharger()
        items = self.votes.liens(self.par_uid, q.get("candidat") or None, q.get("etat") or None, q.get("uid") or None,
                                 q.get("scrutin") or None)
        return {"total": len(items), "items": items[:int(q.get("limit", 200))]}

    def lier_vote(self, corps: dict[str, Any]) -> dict[str, Any]:
        with self.verrou:
            self._pas_de_run()
            self.recharger()
            m = self.par_uid.get(corps.get("uid"))
            if not m:
                raise KeyError(corps.get("uid"))
            e = self.votes.ajouter_lien(m, corps.get("scrutin"), corps.get("relation"), corps.get("portee"),
                                        corps.get("note"), corps.get("preuve"))
            return {"lien": self.votes.enrichir(e, self.par_uid), "liens": self.votes.liens(self.par_uid, uid=m["uid"])}

    def retirer_lien_vote(self, corps: dict[str, Any]) -> dict[str, Any]:
        with self.verrou:
            self._pas_de_run()
            self.recharger()
            r = self.votes.retirer_lien(corps.get("lien") or "")
            return {"retrait": r, "liens": self.votes.liens(self.par_uid, uid=r["uid"])}

    def file(self, motif: str | None, candidat: str | None, theme: str | None, offset: int, limit: int) -> dict[str, Any]:
        lignes = []
        for m in self.base["mesures"]:
            entrees = [f for f in m.get("file") or [] if not motif or f["motif"] == motif]
            if not entrees or (candidat and m["candidate_id"] != candidat) or (theme and self.theme_de(m) != theme):
                continue
            lignes.append((min(f["priorite"] for f in entrees), min(f["depuis"] for f in entrees), m))
        lignes.sort(key=lambda x: (x[0], x[1], x[2]["uid"]))
        return {"total": len(lignes), "items": [self.resume(m) for _, _, m in lignes[offset:offset + limit]]}

    def recherche(self, q: str, candidat: str | None, theme: str | None, statut: str | None, limit: int) -> dict[str, Any]:
        mots = normal(q).split()
        out = []
        for m in self.base["mesures"]:
            if (candidat and m["candidate_id"] != candidat) or (theme and self.theme_de(m) != theme) or (statut and m["statut"] != statut):
                continue
            v = m["versions"][-1]
            if mots:
                texte = normal(f"{v['title']} {v['description']} {m['uid']}")
                if not all(w in texte for w in mots):
                    continue
            out.append(m)
        return {"total": len(out), "items": [self.resume(m) for m in out[:limit]]}

    def recherche_sens(self, q: str, candidat: str | None, theme: str | None, limit: int) -> dict[str, Any]:
        """Recherche par le sens (recherche_semantique_2027 : API avec la cle de .env.recherche, modele local en
        secours), resultats ranges par direction sur l'axe le plus present. Sans moteur disponible, message explicite."""
        try:
            import recherche_semantique_2027 as RS
        except ImportError as exc:
            raise RuntimeError(f"Recherche par le sens indisponible : {exc}.") from exc
        if self.sens is None:
            self.sens = RS.moteurs(self.racine, self.c["donnees"])
        try:
            r = RS.chercher_avec_secours(self.sens, self.base_par_sujet, q, candidat=candidat, theme=theme, limite=limit)
        except RS.Indisponible as exc:
            raise RuntimeError(str(exc)) from exc
        for g in r["groupes"]:
            for x in g["items"]:
                x["candidat"], x["theme"] = self.noms.get(x["c"], x["c"]), self.theme_affiche(self.par_uid[x["uid"]])
                x["file"] = self.par_uid[x["uid"]].get("file") or []
        return r

    def voisins(self, m: dict[str, Any], n: int = 5) -> list[dict[str, Any]]:
        ref = normal(f"{m['versions'][-1]['title']} {m['versions'][-1]['description']}")
        scores = []
        for o in self.base["mesures"]:
            if o is m or o["candidate_id"] != m["candidate_id"] or o["statut"] in ("rejetee", "remplacee"):
                continue
            texte = normal(f"{o['versions'][-1]['title']} {o['versions'][-1]['description']}")
            scores.append((difflib.SequenceMatcher(None, ref, texte).quick_ratio(), o))
        scores.sort(key=lambda x: -x[0])
        precis = [(difflib.SequenceMatcher(None, ref, normal(f"{o['versions'][-1]['title']} {o['versions'][-1]['description']}")).ratio(), o)
                  for _, o in scores[:30]]
        precis.sort(key=lambda x: -x[0])
        return [{**self.resume(o), "similarite": round(s, 2)} for s, o in precis[:n]]

    def fiche(self, uid: str) -> dict[str, Any]:
        m = self.par_uid.get(uid)
        if not m:
            raise KeyError(uid)
        decisions = [d for d in self.decisions if d["uid"] == uid]
        p, etat = B.vue(m, sorted(decisions, key=lambda d: d["date"]))
        details = p.get("score_details") or {}
        a = m.get("annotation")
        reponses = {**(a or {}).get("reponses", {}), **etat["corrections"]} if a else None
        eco = details.get("eco") or {}
        return {
            **self.resume(m), "versions": m["versions"], "affichage": m.get("affichage"),
            "description": m["versions"][-1]["description"],
            "sources": [{"quote": nettoyer(s.get("quote")), "page": s.get("page"), "url": s.get("source_url") or p.get("source_url"),
                         "titre": s.get("source_title") or p.get("source_title"), "date": s.get("source_date")}
                        for s in m["versions"][-1]["sources"]] or [{"url": p.get("source_url"), "titre": p.get("source_title")}],
            "annotation": {"reponses": reponses, "confiances": a.get("confiances"), "note": a.get("note"),
                           "modele": a.get("modele"), "version": a.get("version") or "descripteurs",
                           "arbitrage": a.get("arbitrage") or [], "arbitrages": a.get("arbitrages") or {}, "divergences": B.divergences_ouvertes(a, etat["corrections"])
                           if a.get("version") == "q2" else [],
                           "corrigees": sorted(etat["corrections"])} if a else None,
            "explications": (m.get("calculs") or {}).get("explications") or {},
            "axes": {k: (p.get("axes") or {}).get(k) for k in ("eco", "soc", "sov", "ouverture", "ecolo", "inst", "inter", "defense", "rupture")},
            "confiances_axes": {k: (details.get(k) or {}).get("confidence") for k in ("eco", "soc", "sov", "ouverture", "ecolo")},
            "methodes_axes": {k: (details.get(k) or {}).get("method") for k in ("eco", "soc", "sov", "ouverture", "ecolo")},
            "eco_avant": eco.get("previous_value"), "explication_eco": eco.get("rationale") if eco.get("method") == "descripteurs-formule" else None,
            "ideologie": p.get("ideology"), "importance": p.get("importance"),
            "categories": {k: (p.get("axes") or {}).get(k) for k in ("legal_instrument", "cost_estimate")},
            "faisabilite": p.get("feasibility"), "precision": (m.get("affichage") or {}).get("precision"),
            "publie": self.precedent.get(uid), "etat_relecture": etat, "decisions": decisions,
            "voisins": self.voisins(m), "a_annoter": bool(m.get("a_annoter")),
            "rapprochement": {**m["rapprochement"], "cible_resume": self.resume(self.par_uid[m["rapprochement"]["cible"]])
                              if m["rapprochement"].get("cible") in self.par_uid else None} if m.get("rapprochement") else None,
            "rapprochements": m.get("rapprochements") or [],
            "votes": self.votes_de_la_fiche(m),
            "signalements": [self._signalement(x) for x in CT.lire(self.c["signalements"], "signalements")["signalements"]
                             if x["uid"] == uid],
        }

    def _signalement(self, x: dict[str, Any]) -> dict[str, Any]:
        """Signalement avec l'etat actuel de la mesure : version publiee depuis (date « maj ») ou mesure disparue."""
        m = self.par_uid.get(x["uid"])
        maj = m["versions"][-1]["date"][:10] if m else None
        return {**x, "libelle_detail": CT.LIBELLES_DETAILS.get(x.get("detail"), x.get("detail")),
                "candidat": self.noms.get(x.get("candidate_id"), x.get("candidate_id")),
                "mesure_existe": bool(m), "statut_mesure": m["statut"] if m else None,
                "modifiee_depuis": bool(m and x.get("maj") and maj and maj > x["maj"])}

    def signalements(self) -> dict[str, Any]:
        items = CT.lire(self.c["signalements"], "signalements")["signalements"]
        return {"signalements": [self._signalement(x) for x in reversed(items)], "motifs_ecart": MOTIFS_ECART}

    def traiter_signalement(self, corps: dict[str, Any]) -> dict[str, Any]:
        statut, reponse = corps.get("statut"), " ".join(str(corps.get("reponse") or "").split())[:500] or None
        if statut == "ecarte" and corps.get("motif") not in MOTIFS_ECART:
            raise ValueError("Motif requis pour ecarter un signalement.")
        champs = {"reponse": reponse, **({"motif_ecart": corps["motif"]} if statut == "ecarte" else {})}
        return CT.traiter(self.c["signalements"], str(corps.get("id") or ""), str(statut), cle="signalements",
                          statuts=CT.STATUTS_SIGNALEMENT, **champs)

    def votes_de_la_fiche(self, m: dict[str, Any]) -> dict[str, Any]:
        self.votes.recharger()
        return {"votant": m["candidate_id"] in self.votes.votants, "liens": self.votes.liens(self.par_uid, uid=m["uid"])}

    def sources(self) -> dict[str, Any]:
        manifeste = B.lire_json(self.c["manifeste"], {"documents": {}})
        nb = Counter()
        for m in self.base["mesures"]:
            for s in m["versions"][-1]["sources"]:
                nb[s.get("document_id")] += 1
        docs = []
        for d in (manifeste.get("documents") or {}).values():
            b = (d.get("bindings") or [{}])[0]
            docs.append({"id": d["id"], "url": d.get("url"), "statut": d.get("status"), "candidate_id": b.get("candidate_id"),
                         "titre": b.get("title"), "type": b.get("role"), "date": b.get("published_date"),
                         "format": d.get("format"), "mesures": nb.get(d["id"], 0), "origine": "corpus"})
        ajouts = B.lire_json(self.c["sources"], {"ajouts": []}).get("ajouts", [])
        veille = VE.lire_etat(self.c["veille"])
        return {"documents": sorted(docs, key=lambda x: (x["candidate_id"] or "", x["date"] or "")), "ajouts": ajouts,
                "types": TYPES_SOURCE, "contributions": CT.lire(self.c["contributions"])["contributions"],
                "motifs_refus": MOTIFS_REFUS, "veille": veille["elements"][-400:], "motifs_ignorer": VE.MOTIFS_IGNORER,
                "veille_releve": veille.get("dernier_releve")}

    # --- ecriture --------------------------------------------------------------------------------------------------
    def _pas_de_run(self) -> None:
        if self.c["verrou"].exists():
            raise RuntimeError("Un run est en cours : reessayer dans un instant.")

    def decider(self, corps: dict[str, Any]) -> dict[str, Any]:
        with self.verrou:
            self._pas_de_run()
            self.recharger()
            valeur = corps.get("valeur")
            d = B.nouvelle_decision(self.decisions, self.base, corps.get("uid"), corps.get("type"), corps.get("champ"),
                                    valeur, corps.get("cible"), corps.get("motif"))
            B.ecrire_json(self.c["decisions"], self.decisions)
            self._mtimes["decisions"] = self.c["decisions"].stat().st_mtime
            # Effet immediat sur la fiche et sa file ; la base et l'export sont recalcules par « Appliquer ».
            m = self.par_uid[d["uid"]]
            mini = {"mesures": [m]}
            vues = B.calculer(mini, [x for x in self.decisions if x["uid"] == m["uid"]])
            B.construire_file(mini, vues, self.precedent)
            return {"decision": d, "fiche": self.fiche(d["uid"])}

    def ajouter_source(self, corps: dict[str, Any]) -> dict[str, Any]:
        """Ajoute un document ; avec `contribution_id`, la contribution du public reprise passe a « acceptee » ;
        avec `veille_id`, l'element de la file de veille repris passe a « ajoutee »."""
        cid = corps.get("contribution_id") or None
        vid = corps.get("veille_id") or None
        if cid and not any(c["id"] == cid and c.get("statut") == "en_attente"
                           for c in CT.lire(self.c["contributions"])["contributions"]):
            raise ValueError("Contribution inconnue ou deja traitee.")
        if vid and vid not in VE.en_attente(self.c):
            raise ValueError("Element de veille inconnu ou deja traite.")
        cand = corps.get("candidate_id")
        if cand not in self.noms:
            raise ValueError("Candidat inconnu.")
        if corps.get("type") not in TYPES_SOURCE:
            raise ValueError("Type de source inconnu.")
        url, fichier = (corps.get("url") or "").strip(), corps.get("fichier")
        if bool(url) == bool(fichier):
            raise ValueError("Donner soit une URL, soit un fichier.")
        if url and not re.match(r"^https?://", url):
            raise ValueError("URL http(s) attendue.")
        if corps.get("date") and not re.match(r"^\d{4}-\d{2}-\d{2}$", corps["date"]):
            raise ValueError("Date au format AAAA-MM-JJ.")
        parcours = None
        if corps.get("parcours_portee"):
            if not url:
                raise ValueError("Le parcours demande une URL, pas un fichier.")
            def entier(cle: str, defaut: int) -> int:
                try:
                    return int(corps.get(cle) or defaut)
                except (TypeError, ValueError):
                    raise ValueError(f"Parcours : {cle} doit etre un entier.") from None
            parcours = normaliser_parcours({"portee": corps["parcours_portee"],
                                            "profondeur": entier("parcours_profondeur", PARCOURS_DEFAUT["profondeur"]),
                                            "max_pages": entier("parcours_max_pages", PARCOURS_DEFAUT["max_pages"])})
        lien = (corps.get("lien_url") or "").strip()
        if lien and not re.match(r"^https?://", lien):
            raise ValueError("Lien d'origine : URL http(s) attendue.")
        if lien and corps.get("lien_relation") not in ("accompagne", "remplace"):
            raise ValueError("Relation avec le lien : accompagne ou remplace.")
        entree = {"candidate_id": cand, "type": corps["type"], "titre": (corps.get("titre") or "").strip()[:200] or None,
                  "date": corps.get("date") or None, "note": (corps.get("note") or "").strip()[:500] or None,
                  "ajoutee_le": B.maintenant(), "ajoutee_par": "local", "statut": "en_attente"}
        if lien:
            entree["lien_associe"] = {"url": lien, "relation": corps["lien_relation"]}
        with self.verrou:
            if fichier:
                nom = Path(str(fichier.get("nom") or "document")).name
                ext = Path(nom).suffix.lower()
                if ext not in EXTENSIONS:
                    raise ValueError(f"Format accepte : {', '.join(EXTENSIONS)}.")
                contenu = base64.b64decode(fichier.get("base64") or "", validate=True)
                if not contenu or len(contenu) > TAILLE_MAX:
                    raise ValueError("Fichier vide ou trop gros (50 Mo maximum).")
                empreinte = hashlib.sha256(contenu).hexdigest()
                self.c["depots"].mkdir(parents=True, exist_ok=True)
                chemin = self.c["depots"] / f"{empreinte[:24]}{ext}"
                chemin.write_bytes(contenu)
                entree.update(fichier=str(chemin.relative_to(self.racine)).replace("\\", "/"), nom_fichier=nom,
                              empreinte=empreinte, taille=len(contenu))
            else:
                entree["url"] = url
                if parcours:
                    entree["parcours"] = parcours
            sources = B.lire_json(self.c["sources"], {"ajouts": []})
            cle = entree.get("url") or entree.get("empreinte")
            if any((s.get("url") or s.get("empreinte")) == cle and s["candidate_id"] == cand for s in sources["ajouts"]):
                raise ValueError("Source deja ajoutee pour ce candidat.")
            entree["id"] = f"s-{len(sources['ajouts']) + 1:04d}"
            if cid:
                entree["contribution"] = cid
            if vid:
                entree["veille"] = vid
            sources["ajouts"].append(entree)
            B.ecrire_json(self.c["sources"], sources)
            if cid:
                CT.traiter(self.c["contributions"], cid, "acceptee", source_id=entree["id"])
            if vid:
                VE.traiter(self.c, vid, "ajoutee", source_id=entree["id"])
        return entree

    def refuser_contribution(self, corps: dict[str, Any]) -> dict[str, Any]:
        if corps.get("motif") not in MOTIFS_REFUS:
            raise ValueError("Motif de refus requis.")
        return CT.traiter(self.c["contributions"], str(corps.get("id") or ""), "refusee", motif=corps["motif"])

    def ignorer_veille(self, corps: dict[str, Any]) -> dict[str, Any]:
        return VE.traiter(self.c, str(corps.get("id") or ""), "ignoree", motif=corps.get("motif"))

    def lancer_mise_a_jour(self) -> dict[str, Any]:
        with self.verrou:
            if self.job.get("etat") == "en_cours":
                raise RuntimeError("Une mise a jour est deja en cours.")
            self._pas_de_run()
            self.job = {"etat": "en_cours", "debut": B.maintenant()}

        def tache():
            try:
                with BO.Verrou(self.c["verrou"]):
                    resume = BO.executer(self.c, list(BO.ETAPES_GRATUITES))
                self.recharger(force=True)
                self.job = {"etat": "termine", "fin": B.maintenant(), "resume": resume}
            except Exception as exc:  # signale a la page, sans arreter le serveur
                self.job = {"etat": "erreur", "fin": B.maintenant(), "erreur": str(exc)}
        threading.Thread(target=tache, daemon=True).start()
        return self.job


def jeton_acces(racine: Path, nouveau: bool = False) -> str:
    """Jeton du mode reseau, garde d'un lancement a l'autre (le telephone reste connecte) ; --nouveau-jeton le change."""
    f = racine / FICHIER_JETON
    if not nouveau and f.exists() and len(f.read_text(encoding="utf-8").strip()) >= 20:
        return f.read_text(encoding="utf-8").strip()
    jeton = secrets.token_urlsafe(18)
    f.write_text(jeton, encoding="utf-8")
    return jeton


def adresses_reseau() -> list[str]:
    """Adresses IPv4 de la machine sur le reseau local (aucun paquet envoye)."""
    ips: set[str] = set()
    try:
        ips.update(i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 80))  # adresse de documentation : fixe seulement l'interface de sortie
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith("127.") and not ip.startswith("169.254."))


def fabriquer_handler(etat: Etat, page: Path, jeton: str | None = None):
    class Handler(BaseHTTPRequestHandler):
        server_version = "Boussole/1"

        def log_message(self, fmt, *args):  # journal discret
            pass

        def _hote_local(self) -> bool:
            hote = (self.headers.get("Host") or "").split(":")[0]
            return hote in ("127.0.0.1", "localhost")

        def _depuis_ordinateur(self) -> bool:
            # L'en-tete Host est choisi par le client : en mode reseau, l'adresse d'origine doit aussi etre locale.
            return self._hote_local() and self.client_address[0] in ("127.0.0.1", "::1")

        def _cookie(self) -> str:
            c = SimpleCookie()
            try:
                c.load(self.headers.get("Cookie") or "")
            except Exception:
                return ""
            return c[COOKIE].value if COOKIE in c else ""

        def _autorise(self) -> bool:
            if self._depuis_ordinateur():
                return True
            return bool(jeton) and hmac.compare_digest(self._cookie().encode(), jeton.encode())

        def _connexion(self, propose: str) -> None:
            if not hmac.compare_digest(propose.encode(), jeton.encode()):
                return self._refus("/")
            self.send_response(303)  # cookie depose, puis le jeton quitte l'adresse (historique du navigateur)
            self.send_header("Set-Cookie", f"{COOKIE}={jeton}; Max-Age=2592000; Path=/; HttpOnly; SameSite=Strict")
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _refus(self, chemin: str) -> None:
            if chemin.startswith("/api/"):
                return self._json({"erreur": "Acces refuse."}, 403)
            corps = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                     "<title>Boussole</title><p style='font:16px system-ui;margin:24px'>Acces refuse. Ouvrir le lien "
                     "d'acces (avec jeton) affiche sur l'ordinateur, dans le terminal ou sur l'accueil du tableau de bord.</p>")
            data = corps.encode("utf-8")
            self.send_response(403)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _json(self, data: Any, status: int = 200) -> None:
            corps = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def _audience(self, q: dict) -> None:
            """Onglet « Audience » : la page de rapport_mesure_2027, calculee a chaque ouverture depuis donnees/mesure_2027.json
            (rapporte du VPS par synchroniser.ps1) ; rien n'est ecrit, aucun appel reseau."""
            jours = min(max(int(q.get("jours") or 28), 1), MS.CONSERVATION_JOURS)
            theme, integre = q.get("theme"), q.get("integre") == "1"
            fichier = etat.racine / MS.FICHIER
            if q.get("demo") == "1":
                texte = RM.page(RM.demo(), jours, datetime.now(), theme, integre)
            elif fichier.is_file():
                texte = RM.page(MS.lire(fichier), jours, datetime.now(), theme, integre)
            else:
                texte = RM.absent(fichier.relative_to(etat.racine), integre)
            corps = texte.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.end_headers()
            self.wfile.write(corps)

        def _erreur(self, exc: Exception) -> None:
            status = 404 if isinstance(exc, KeyError) else 409 if isinstance(exc, RuntimeError) else 400
            self._json({"erreur": str(exc).strip("'")}, status)

        def do_GET(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            if jeton and url.path == "/" and "jeton" in q:
                return self._connexion(q["jeton"])
            if not self._autorise():
                return self._refus(url.path)
            try:
                if url.path in ("/", "/index.html"):
                    corps = page.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(corps)))
                    self.end_headers()
                    return self.wfile.write(corps)
                if url.path == "/audience":
                    return self._audience(q)
                etat.recharger()
                if url.path == "/api/etat":
                    e = etat.etat()
                    if jeton and self._depuis_ordinateur():  # lien a ouvrir sur le telephone, montre a l'ordinateur seul
                        port = self.server.server_address[1]
                        e["acces_reseau"] = [f"http://{ip}:{port}/?jeton={jeton}" for ip in adresses_reseau()]
                    return self._json(e)
                if url.path == "/api/questions":
                    # « indetermine » propose aux questions de sens (reponse possible depuis la relecture contextuelle)
                    questions = {k: ({**q, "criteria": {**q["criteria"], Q.INDETERMINE: Q.LIBELLE_INDETERMINE}}
                                     if k in Q.QUESTIONS_SENS else q) for k, q in Q.TOUTES.items()}
                    mots = {**D.MOTS, **Q.MOTS}
                    mots = {**mots, **{k: {**(mots.get(k) or {}), Q.INDETERMINE: "indéterminé"} for k in Q.QUESTIONS_SENS}}
                    return self._json({"questions": questions, "conditionnelles": list(Q.CONDITIONNELLES), "q2": questions_q2(),
                                       "mots": mots, "motifs_rejet": MOTIFS_REJET, "libelles_motifs": LIBELLES_MOTIFS})
                if url.path == "/api/file":
                    return self._json(etat.file(q.get("motif"), q.get("candidat"), q.get("theme"),
                                                int(q.get("offset", 0)), min(int(q.get("limit", 50)), 200)))
                if url.path == "/api/mesures":
                    return self._json(etat.recherche(q.get("q", ""), q.get("candidat"), q.get("theme"), q.get("statut"),
                                                     min(int(q.get("limit", 50)), 200)))
                if url.path == "/api/recherche-sens":
                    return self._json(etat.recherche_sens(q.get("q", ""), q.get("candidat"), q.get("theme"),
                                                          min(int(q.get("limit", 40)), 100)))
                if url.path.startswith("/api/mesure/"):
                    return self._json(etat.fiche(unquote(url.path.rsplit("/", 1)[1])))
                if url.path == "/api/sources":
                    return self._json(etat.sources())
                if url.path == "/api/signalements":
                    return self._json(etat.signalements())
                if url.path == "/api/votes":
                    return self._json(etat.votes_etat())
                if url.path == "/api/votes/scrutins":
                    return self._json(etat.votes_scrutins(q))
                if url.path.startswith("/api/votes/scrutin/"):
                    return self._json(etat.votes_scrutin(unquote(url.path.rsplit("/", 1)[1]), q.get("candidat")))
                if url.path == "/api/votes/liens":
                    return self._json(etat.votes_liens(q))
                if url.path == "/api/runs":
                    runs = sorted(etat.c["runs"].glob("*.json"), reverse=True)[:30] if etat.c["runs"].exists() else []
                    return self._json([{"nom": r.stem, **(B.lire_json(r) or {}),
                                        "md": r.with_suffix(".md").read_text(encoding="utf-8") if r.with_suffix(".md").exists() else ""}
                                       for r in runs])
                if url.path == "/api/job":
                    return self._json(etat.job)
                return self._json({"erreur": "Introuvable."}, 404)
            except Exception as exc:
                if not isinstance(exc, (ValueError, KeyError, RuntimeError)):
                    traceback.print_exc()
                return self._erreur(exc)

        def do_POST(self):
            # Protection contre les requetes d'un autre site : acces autorise et en-tete propre a la page.
            if not self._autorise() or self.headers.get("X-Boussole") != "1":
                return self._json({"erreur": "Requete refusee."}, 403)
            try:
                taille = int(self.headers.get("Content-Length") or 0)
                if taille > TAILLE_MAX * 1.4:
                    raise ValueError("Requete trop grosse.")
                corps = json.loads(self.rfile.read(taille) or b"{}")
                if self.path == "/api/decision":
                    return self._json(etat.decider(corps))
                if self.path == "/api/source":
                    return self._json(etat.ajouter_source(corps))
                if self.path == "/api/contribution/refus":
                    return self._json(etat.refuser_contribution(corps))
                if self.path == "/api/veille/ignorer":
                    return self._json(etat.ignorer_veille(corps))
                if self.path == "/api/signalement/traiter":
                    return self._json(etat.traiter_signalement(corps))
                if self.path == "/api/votes/lien":
                    return self._json(etat.lier_vote(corps))
                if self.path == "/api/votes/retrait":
                    return self._json(etat.retirer_lien_vote(corps))
                if self.path == "/api/mise-a-jour":
                    return self._json(etat.lancer_mise_a_jour())
                return self._json({"erreur": "Introuvable."}, 404)
            except Exception as exc:
                if not isinstance(exc, (ValueError, KeyError, RuntimeError)):
                    traceback.print_exc()
                return self._erreur(exc)
    return Handler


def servir(racine: Path, port: int, reseau: bool = False, nouveau_jeton: bool = False) -> None:
    etat = Etat(racine)
    jeton = jeton_acces(racine, nouveau_jeton) if reseau else None
    serveur = ThreadingHTTPServer(("0.0.0.0" if reseau else "127.0.0.1", port), fabriquer_handler(etat, PAGE, jeton))
    print(f"Tableau de bord : http://127.0.0.1:{port}/  (Ctrl+C pour arreter)", flush=True)
    if reseau:
        print("Acces depuis le telephone (meme reseau) ; lien personnel, ne pas le diffuser :", flush=True)
        for ip in adresses_reseau():
            print(f"  http://{ip}:{port}/?jeton={jeton}", flush=True)
        print("Si la page ne s'ouvre pas : autoriser Python dans le pare-feu Windows (reseau prive).", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", default=".")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--reseau", action="store_true", help="Ecoute aussi sur le reseau local (lien avec jeton)")
    parser.add_argument("--nouveau-jeton", action="store_true", help="Change le jeton (deconnecte les telephones)")
    args = parser.parse_args()
    try:
        servir(Path(args.racine), args.port, args.reseau, args.nouveau_jeton)
        return 0
    except (OSError, ValueError) as exc:
        print(f"Erreur tableau de bord: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
