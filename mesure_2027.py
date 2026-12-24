"""Mesure d'audience agregee du site, sans cookie ni identifiant (docs/notes/mesure_audience_2027.md).

Desactivee par defaut : le serveur ne compte rien et la page n'envoie rien tant qu'il n'est pas lance avec --mesure.

La page (web/constellation/mesure.js) envoie a POST /api/mesure des compteurs deja reduits a une liste fermee : une page
d'entree en categorie generique, une provenance en categorie, une famille d'appareil, et l'usage de quelques fonctions
(affichage choisi, fiche ouverte, recherche faite, filtre utilise...), jamais une valeur : ni candidat, ni theme, ni sujet,
ni proposition, ni texte tape, ni adresse de page, ni referent. Le serveur refuse tout envoi qui sort de cette liste.

Ici, chaque envoi est aussitot ajoute a des totaux par jour, en memoire, puis ecrit toutes les INTERVALLE secondes dans
donnees/mesure_2027.json (jour -> « evenement.valeur.appareil » -> nombre). Aucune donnee brute n'est gardee : ni l'envoi,
ni l'heure, ni l'adresse IP (elle ne sert qu'a limiter le debit, en memoire, comme pour les formulaires). Les jours plus
vieux que CONSERVATION_JOURS sont effaces a chaque ecriture.

Bibliotheque standard seulement : ce module part dans le paquet du site.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

FICHIER = "donnees/mesure_2027.json"
VERSION = 1
CONSERVATION_JOURS = 395      # 13 mois ; la CNIL recommande 25 mois au plus pour les donnees de mesure d'audience
INTERVALLE = 60               # secondes entre deux ecritures ; un arret brutal perd au plus ce qui n'est pas ecrit
TAILLE_MAX = 2048             # octets d'un envoi
MAX_PAR_CLE = 20              # un meme compteur dans un envoi
MAX_PAR_ENVOI = 100           # tous compteurs confondus
MAX_CLES = 40

APPAREILS = ("mobile", "tablette", "ordinateur")
# Evenement -> valeurs permises. Ajouter une valeur ici et dans mesure.js ; ne jamais y mettre un identifiant de candidat,
# de theme, de sujet ou de proposition, ni une valeur ouverte.
EVENEMENTS: dict[str, tuple[str, ...]] = {
    "vue": ("accueil", "vue_precise", "rubrique", "candidats", "candidat", "candidat_theme", "themes", "theme", "sujet",
            "presse", "autre"),
    "provenance": ("direct", "interne", "moteur", "assistant", "linkedin", "facebook", "x", "autre_reseau", "presse", "autre"),
    "affichage": ("sujet", "rangees", "carte", "liste"),
    "fiche": ("proposition", "pastille", "candidat", "theme"),
    "source": ("document", "passage"),
    "recherche": ("mots", "sens"),
    "filtre": ("candidats", "comparaison", "themes", "sujets", "axes", "halo", "propositions", "options", "poids", "tri"),
    "partage": ("lien",),
    "noms_masques": ("active", "desactive"),
    "rubrique": ("avertissement", "methode", "coulisses", "journal", "sources", "contribuer", "mentions"),
    "outil": ("visite", "aide", "vue_prete", "vue_mienne", "vue_enregistree"),
    "accueil": ("chercher", "rangees", "carte", "lire", "comparer", "visite"),
}
CLES = frozenset(f"{e}.{v}" for e, valeurs in EVENEMENTS.items() for v in valeurs)


@dataclass(frozen=True)
class Reglage:
    """Comptage actif. `hotes` : noms d'hote acceptes par la page en plus de celui de l'adresse canonique (apercu, essais).
    `automates` : la page compte aussi un navigateur pilote (tests seulement, jamais en ligne)."""
    hotes: tuple[str, ...] = ()
    automates: bool = False
    intervalle: float = INTERVALLE


try:  # jour civil de Paris ; a defaut de base des fuseaux (Windows sans tzdata), jour UTC
    from zoneinfo import ZoneInfo
    FUSEAU: Any = ZoneInfo("Europe/Paris")
    NOM_FUSEAU = "Europe/Paris"
except Exception:  # pragma: no cover - depend du systeme
    FUSEAU, NOM_FUSEAU = timezone.utc, "UTC"


def jour(t: float) -> str:
    return datetime.fromtimestamp(t, FUSEAU).date().isoformat()


def valider(corps: Any) -> tuple[str, dict[str, int]]:
    """(appareil, {« evenement.valeur »: nombre}) d'un envoi conforme ; ValueError sinon, sans rien garder de l'envoi."""
    if not isinstance(corps, dict) or set(corps) != {"v", "a", "e"}:
        raise ValueError("Envoi invalide.")
    if corps["v"] != VERSION or corps["a"] not in APPAREILS:
        raise ValueError("Envoi invalide.")
    items = corps["e"]
    if not isinstance(items, dict) or not 0 < len(items) <= MAX_CLES:
        raise ValueError("Envoi invalide.")
    propres: dict[str, int] = {}
    for cle, n in items.items():
        if cle not in CLES or type(n) is not int or not 0 < n <= MAX_PAR_CLE:
            raise ValueError("Envoi invalide.")
        propres[cle] = n
    if sum(propres.values()) > MAX_PAR_ENVOI:
        raise ValueError("Envoi invalide.")
    return corps["a"], propres


def vide() -> dict:
    return {"version": VERSION, "fuseau": NOM_FUSEAU, "conservation_jours": CONSERVATION_JOURS, "jours": {}}


def lire(fichier: Path) -> dict:
    """Totaux ecrits ; un fichier illisible leve une erreur plutot que d'etre remplace par des totaux vides."""
    if not fichier.is_file():
        return vide()
    data = json.loads(fichier.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("jours"), dict):
        raise ValueError(f"{fichier.name} : structure inattendue")
    return data


def purger(data: dict, aujourd_hui: str, conservation: int = CONSERVATION_JOURS) -> int:
    """Efface les jours plus vieux que la duree de conservation ; rend le nombre de jours effaces."""
    limite = (date.fromisoformat(aujourd_hui) - timedelta(days=conservation)).isoformat()
    vieux = [j for j in data["jours"] if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", j) or j < limite]
    for j in vieux:
        del data["jours"][j]
    return len(vieux)


def ecrire(fichier: Path, data: dict) -> None:
    """Ecriture atomique : fichier temporaire puis renommage."""
    fichier.parent.mkdir(parents=True, exist_ok=True)
    tmp = fichier.with_name(fichier.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, fichier)


class Compteur:
    """Totaux du jour en memoire, ajoutes au fichier toutes les `intervalle` secondes (et a l'arret du serveur).
    Le serveur appelle `demarrer` : un fil ecrit a intervalle regulier, meme sans nouvel envoi (un arret brutal ne perd au
    plus que la derniere minute). Sans lui, l'ecriture n'a lieu qu'au premier envoi qui suit l'intervalle."""

    def __init__(self, racine: Path, intervalle: float = INTERVALLE, horloge: Callable[[], float] = time.time,
                 conservation: int = CONSERVATION_JOURS):
        self.fichier = Path(racine) / FICHIER
        self.intervalle, self.horloge, self.conservation = intervalle, horloge, conservation
        self.memoire: Counter[tuple[str, str]] = Counter()
        self.verrou = threading.Lock()
        self.ecrit = horloge()
        self.arret = threading.Event()

    def demarrer(self) -> threading.Thread:
        def boucle() -> None:
            while not self.arret.wait(self.intervalle):
                self.vider()
        fil = threading.Thread(target=boucle, name="mesure-ecriture", daemon=True)
        fil.start()
        return fil

    def arreter(self) -> None:
        self.arret.set()
        self.vider()

    def ajouter(self, corps: Any) -> int:
        appareil, items = valider(corps)
        j = jour(self.horloge())
        with self.verrou:
            for cle, n in items.items():
                self.memoire[(j, f"{cle}.{appareil}")] += n
            if self.horloge() - self.ecrit >= self.intervalle:
                self._vider()
        return sum(items.values())

    def vider(self) -> None:
        with self.verrou:
            self._vider()

    def _vider(self) -> None:
        self.ecrit = self.horloge()
        if not self.memoire:
            return
        try:
            data = lire(self.fichier)
            for (j, cle), n in self.memoire.items():
                totaux = data["jours"].setdefault(j, {})
                totaux[cle] = int(totaux.get(cle, 0)) + n
            purger(data, jour(self.ecrit), self.conservation)
            data.update(version=VERSION, fuseau=NOM_FUSEAU, conservation_jours=self.conservation)
            ecrire(self.fichier, data)
        except (OSError, ValueError) as exc:
            # Les totaux restent en memoire (bornes par la liste fermee) et seront ajoutes a la prochaine ecriture.
            logging.error("Mesure d'audience : ecriture impossible (%s)", type(exc).__name__)
            return
        self.memoire.clear()


def meta(hotes: list[str] | tuple[str, ...], automates: bool = False) -> str:
    """Balise qui active la mesure dans la page : sans elle, mesure.js ne fait rien."""
    propres = sorted({h.strip().lower() for h in hotes if re.fullmatch(r"[A-Za-z0-9.:\[\]-]{1,100}", h.strip())})
    contenu = "hotes=" + ",".join(propres) + (";automates=1" if automates else "")
    return f'<meta name="atlas-mesure" content="{contenu}">'


SANS = re.compile(r'<span data-mesure="sans">.*?</span>', re.S)
AVEC_SPAN = re.compile(r'<span data-mesure="avec" hidden>.*?</span>', re.S)
AVEC_DIV = re.compile(r'<div[^>]* data-mesure="avec" hidden>.*?</div>', re.S)  # sans <div> imbrique


def notice(page: str, actif: bool) -> str:
    """Textes de la page sur la confidentialite : « ne mesure pas l'audience » sans comptage, la notice et le bouton
    d'opposition avec. Les deux versions sont dans web/constellation_2027.html ; une seule est servie."""
    if not actif:
        return AVEC_DIV.sub("", AVEC_SPAN.sub("", page))
    return SANS.sub("", page).replace('data-mesure="avec" hidden', 'data-mesure="avec"')


def ajouter_meta(page: str, balise: str) -> str:
    return page.replace("</head>", balise + "\n</head>", 1)
