"""Registre durable des appels payants : le maximum est réservé avant l'envoi, la réponse est gardée avant d'être lue, un envoi n'est jamais
acheté deux fois sans décision humaine.

Trois pièces :
- `Contrat` : ce qu'un appel peut coûter au plus chez ce fournisseur (prix le plus cher, écriture en cache, taille du contexte, sortie et
  raisonnement). Un champ inconnu, une vérification absente ou périmée : pas d'envoi (donnees/contrats_appels_2027.json).
- `Registre` : base SQLite (donnees/appels_2027.sqlite), une transaction par changement d'état, vidée sur le disque à chaque validation
  (`synchronous=FULL`). Les plafonds sont vérifiés dans la même transaction que la réservation : plusieurs fils ou programmes ne peuvent
  ni dépasser le plafond à eux tous, ni envoyer deux fois la même requête (index unique). Montants en picodollars, entiers.
- `Moteur` : le seul chemin d'un appel de la lecture q2. `envoyer` est la connexion ; une simulation la remplace, rien d'autre.

États d'un appel : `parti` (réservé, en route), `depose` (dans un batch), `recu`, `illisible` (payé, inutilisable), `refuse` (le fournisseur a
répondu par une erreur), `incertain` (parti sans réponse : peut-être facturé), `abandonne` (incertain, qu'une personne a permis de redemander),
`annule` (réservé, mais jamais sorti de cette machine : 0 $, c'est certain).
Tant que la facture n'est pas connue, c'est la réserve entière qui compte dans les plafonds, refus compris.

Ce qui arrête tout le registre, tous passages et tous programmes confondus : une facture douteuse que personne n'a rapprochée. Un passage fermé
ou arrêté et une campagne close ou remplacée n'achètent plus rien. C'est vérifié dans la transaction de chaque réservation, puis une dernière
fois juste avant la connexion (`Registre.verifier`). Relire une réponse déjà payée reste toujours permis.
- Pas encore engagé : attend son tour de débit (rien n'est réservé), ou réservé et refusé à la dernière vérification (`annule`). Ne part pas.
- Déjà engagé : a passé la dernière vérification. Rien ne peut le rappeler : il finit, sa réponse est gardée, et il compte pour sa facture, ou
  pour son maximum s'il ne répond pas. Au plus un appel par fil de chaque programme, plus un batch en cours de dépôt.

    python boussole_2027.py appels etat                                              # comptes, appels incertains, factures douteuses
    python boussole_2027.py appels rapprocher --id 12 --cout 0.0004 --preuve "relevé du 3 janvier"
    python boussole_2027.py appels redemander --id 12 --preuve "réponse perdue"      # accepte de payer cet envoi une seconde fois

Les clés d'API n'entrent jamais dans le registre. Rapport : docs/notes/fiabilisation_renotation_2027.md.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import socket
import sqlite3
import ssl
import threading
import time
import urllib.error
import urllib.request
import uuid
import zlib
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator

from decisions_2027 import chez_ci

PICO = 10 ** 12
ESSAIS_MAX = 2          # réponses illisibles pour un même envoi, puis décision humaine
REFUS_MAX = 4           # refus de débit de suite pour un même envoi, puis arrêt
ATTENTES = (10, 30, 60)   # secondes avant de redemander après un refus de débit
ATTENTE = "facture en attente chez le fournisseur, comptée au maximum"
SANS_COUT = "coût absent de la réponse"
INCERTAINS_MAX = 5      # par passage : au-delà, le fournisseur ne répond plus
DELAI = 180             # secondes d'attente d'une réponse
OUVERTS = ("recu", "parti", "depose", "incertain")
# Parties d'une requête dont le coût ne se borne pas ici.
NON_BORNES = {"tools", "plugins", "models", "web_search_options", "service_tier", "n", "route", "transforms"}


class Arret(RuntimeError):
    """Plus aucun envoi : la cause vaut pour tout le passage."""


class MaximumInconnu(Arret):
    pass


class PlafondAtteint(Arret):
    pass


class FactureDouteuse(Arret):
    pass


class Refus(Arret):
    """Refus permanent du fournisseur (clé, crédit, modèle, requête)."""


class Bloque(RuntimeError):
    """Cet envoi seul attend une décision humaine (`Incertain`, `Epuise`)."""


class Incertain(Bloque):
    pass


class Epuise(Bloque):
    pass


class EnCours(RuntimeError):
    """Le même envoi est en route ailleurs."""


class NonParti(OSError):
    """La connexion n'a pas pu s'ouvrir : la requête n'a pas quitté cette machine, rien ne peut être facturé."""


def maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def pico(x: Any) -> int:
    """Dollars -> picodollars, arrondis au-dessus. Refuse un booléen, un texte qui n'est pas un nombre, NaN, l'infini et le négatif."""
    if isinstance(x, bool) or not isinstance(x, (int, float, str, Decimal)):
        raise ValueError(f"montant illisible : {x!r}")
    try:
        d = Decimal(str(x).strip())
    except InvalidOperation:
        raise ValueError(f"montant illisible : {x!r}") from None
    if not d.is_finite() or d < 0:
        raise ValueError(f"montant impossible : {x!r}")
    return int((d * PICO).to_integral_value(ROUND_CEILING))


def dollars(n: int | None) -> float | None:
    return None if n is None else n / PICO


# --- Contrats ------------------------------------------------------------------------------------------------------------------

class Contrat:
    """Borne du coût d'un appel. Entrée : au plus le contexte du modèle (le fournisseur refuse au-delà) ; si `jetons_hors_texte` est
    documenté, au plus un jeton par octet envoyé, plus ce nombre. Sortie : `max_tokens` s'il borne aussi le raisonnement, sinon la sortie
    maximale du modèle. Au prix le plus cher, écriture en cache comprise. Rien n'est estimé : un champ absent interdit l'envoi."""
    NOMBRES = ("entree", "sortie", "par_appel", "ecriture_cache", "contexte", "sortie_max")

    def __init__(self, modele: str, brut: dict[str, Any] | None, aujourd_hui: str | None = None):
        self.modele, self.brut = modele, brut or {}
        b, manque = self.brut, []
        for k in self.NOMBRES:
            try:
                pico(b.get(k))
            except ValueError:
                manque.append(k)
        for k in ("contexte", "sortie_max"):
            if k not in manque and (not isinstance(b[k], int) or b[k] < 0 or (k == "contexte" and b[k] == 0)):
                manque.append(k)
        if "ecriture_cache" not in manque and b["ecriture_cache"] < 1:
            manque.append("ecriture_cache")
        if b.get("palier") != "aucun" and not (isinstance(b.get("palier"), int) and b["palier"] > 1):
            manque.append("palier")
        manque += [k for k in ("adresse", "verifie_par", "preuve") if not isinstance(b.get(k), str) or not b[k].strip()]
        limite = b.get("valable_jusqu_au")
        try:
            perime = date.fromisoformat(str(limite)) < date.fromisoformat(aujourd_hui or date.today().isoformat())
        except ValueError:
            manque.append("valable_jusqu_au")
            perime = False
        if manque:
            raise MaximumInconnu(f"{modele} : coût maximal non prouvé, aucun envoi. À documenter dans donnees/contrats_appels_2027.json : "
                                 + ", ".join(dict.fromkeys(manque)) + ".")
        if perime:
            raise MaximumInconnu(f"{modele} : contrat périmé depuis le {limite}. Revérifier prix et limites avant tout envoi.")
        self.adresse, self.gratuit = b["adresse"], not (b["entree"] or b["sortie"] or b["par_appel"])
        self.prix_entree = Decimal(str(b["entree"])) * Decimal(str(b["ecriture_cache"])) * PICO / 10 ** 6   # picodollars par jeton
        self.prix_sortie = Decimal(str(b["sortie"])) * PICO / 10 ** 6

    def maximum(self, corps: dict[str, Any], octets: int) -> int:
        """Picodollars que cet appel ne peut pas dépasser."""
        b = self.brut
        if autres := sorted(NON_BORNES & set(corps)):
            raise MaximumInconnu(f"{self.modele} : coût non borné par {', '.join(autres)}.")
        chat = "messages" in corps
        if chat and not chez_ci(self.modele):   # OpenRouter vend un même modèle à plusieurs prix : la requête doit porter sa limite
            prix = (corps.get("provider") or {}).get("max_price") or {}
            if not (corps.get("provider") or {}).get("only") or not prix or pico(prix.get("prompt", "?")) > pico(b["entree"]) \
                    or pico(prix.get("completion", "?")) > pico(b["sortie"]):
                raise MaximumInconnu(f"{self.modele} : ni hébergeur fixé ni prix maximal dans la requête (champ `imposer` du contrat).")
        entree = b["contexte"]
        if isinstance(b.get("jetons_hors_texte"), int) and b["jetons_hors_texte"] >= 0:
            entree = min(entree, octets + b["jetons_hors_texte"])
        if b["palier"] != "aucun" and entree >= b["palier"]:
            raise MaximumInconnu(f"{self.modele} : {entree} jetons possibles, au-delà du palier de prix ({b['palier']}).")
        sortie = b["sortie_max"]
        if chat:
            if not isinstance(corps.get("max_tokens"), int) or corps["max_tokens"] <= 0:
                raise MaximumInconnu(f"{self.modele} : requête sans limite de sortie.")
            if b.get("max_tokens_borne_tout") is True:
                sortie = min(sortie, corps["max_tokens"])
        return int((entree * self.prix_entree + sortie * self.prix_sortie).to_integral_value(ROUND_CEILING)) + pico(b["par_appel"])


def lire_contrats(chemin: Path) -> dict[str, dict[str, Any]]:
    return json.loads(chemin.read_text(encoding="utf-8"))["modeles"] if chemin.exists() else {}


def facture(modele: str, reponse: dict[str, Any], gratuit: bool = False) -> tuple[int | None, str | None]:
    """(picodollars facturés, ce qui cloche). Un coût nul pour un modèle payant est un coût inconnu, pas une remise."""
    bloc, champ = ("billing", "billed_cost_usd") if chez_ci(modele) else ("usage", "cost")
    brut = reponse[bloc].get(champ) if isinstance(reponse.get(bloc), dict) else None
    if brut is None:
        return None, SANS_COUT
    try:
        cout = pico(brut)
    except ValueError as exc:
        return None, str(exc)
    return (cout, None) if cout or gratuit else (None, "coût nul pour un modèle payant")


def en_attente(modele: str, reponse: dict[str, Any]) -> bool:
    """CheaperInference dit lui-même que la facture n'est pas encore établie. Tout autre prix absent reste un motif d'arrêt."""
    b = reponse.get("billing")
    return chez_ci(modele) and isinstance(b, dict) and b.get("status") == "pending" and "billed_cost_usd" in b and b["billed_cost_usd"] is None


# --- Envoi --------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Envoi:
    """Une requête telle qu'elle partira : `corps` est la suite d'octets exacte. `fiches` : clés des mesures d'un lot dont les réponses se
    retrouvent une à une ; `controler` lève ValueError si la réponse est inutilisable."""
    modele: str
    adresse: str
    corps: bytes
    maximum: int
    etape: str
    ids: tuple[str, ...] = ()
    fiches: tuple[str, ...] = ()
    contrat: Contrat | None = field(default=None, compare=False, repr=False)
    controler: Callable[[dict[str, Any]], Any] | None = field(default=None, compare=False, repr=False)

    @property
    def empreinte(self) -> str:
        """Fournisseur (adresse) et octets envoyés : modèle, version, consigne, questions, leur ordre, texte masqué, paramètres et limites."""
        return empreinte(self.adresse, self.corps)


def empreinte(adresse: str, corps: bytes) -> str:
    return hashlib.sha256(b"appel-v1\0" + adresse.encode("utf-8") + b"\0" + corps).hexdigest()


def avec_limites(contrat: dict[str, Any] | None, corps: dict[str, Any]) -> dict[str, Any]:
    """La requête avec les limites que le fournisseur doit faire respecter (hébergeur, prix maximal : champ `imposer` du contrat)."""
    return {**corps, **((contrat or {}).get("imposer") or {})}


def en_octets(corps: Any) -> bytes:
    return json.dumps(corps, ensure_ascii=False, allow_nan=False).encode("utf-8")


# --- Registre ---------------------------------------------------------------------------------------------------------------------------

VERSION = "2"   # format du registre ; aucun registre réel n'existe au format 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS reglages(nom TEXT PRIMARY KEY, valeur TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS campagnes(
  id TEXT PRIMARY KEY, empreinte TEXT NOT NULL, manifeste BLOB NOT NULL, systeme TEXT NOT NULL,
  plafond INTEGER CHECK(plafond IS NULL OR plafond > 0),
  etat TEXT NOT NULL CHECK(etat IN ('ouverte', 'remplacee', 'appliquee', 'annulee')), ouverte_le TEXT NOT NULL, close_le TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS une_campagne_ouverte ON campagnes(etat) WHERE etat = 'ouverte';
CREATE TABLE IF NOT EXISTS passages(
  id INTEGER PRIMARY KEY, campagne TEXT REFERENCES campagnes(id), plafond INTEGER NOT NULL CHECK(plafond > 0),
  compte INTEGER NOT NULL DEFAULT 0, arret TEXT, ouvert_le TEXT NOT NULL, ferme_le TEXT);
CREATE TABLE IF NOT EXISTS appels(
  id INTEGER PRIMARY KEY, empreinte TEXT NOT NULL, essai INTEGER NOT NULL, passage INTEGER NOT NULL REFERENCES passages(id),
  modele TEXT NOT NULL, adresse TEXT NOT NULL, etape TEXT NOT NULL, ids TEXT NOT NULL, octets INTEGER NOT NULL,
  etat TEXT NOT NULL CHECK(etat IN ('parti', 'depose', 'recu', 'illisible', 'refuse', 'incertain', 'abandonne', 'annule')),
  reserve INTEGER NOT NULL CHECK(reserve >= 0), cout INTEGER CHECK(cout IS NULL OR cout >= 0),
  reponse BLOB, detail TEXT, douteux TEXT, rapproche TEXT, proprietaire TEXT, batch TEXT, parti_le TEXT NOT NULL, fini_le TEXT,
  UNIQUE(empreinte, essai));
CREATE UNIQUE INDEX IF NOT EXISTS un_envoi_a_la_fois ON appels(empreinte) WHERE etat IN ('recu', 'parti', 'depose', 'incertain');
CREATE INDEX IF NOT EXISTS par_etat ON appels(etat) WHERE etat NOT IN ('recu');
CREATE INDEX IF NOT EXISTS a_rapprocher ON appels(id) WHERE douteux IS NOT NULL AND rapproche IS NULL;
CREATE TABLE IF NOT EXISTS contenu(appel INTEGER NOT NULL REFERENCES appels(id), fiche TEXT NOT NULL, PRIMARY KEY(appel, fiche)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS par_fiche ON contenu(fiche);
CREATE TABLE IF NOT EXISTS evenements(id INTEGER PRIMARY KEY, le TEXT NOT NULL, quoi TEXT NOT NULL, appel INTEGER, detail TEXT);
CREATE TRIGGER IF NOT EXISTS compte_ajout AFTER INSERT ON appels BEGIN
  UPDATE passages SET compte = compte + COALESCE(NEW.cout, NEW.reserve) WHERE id = NEW.passage; END;
CREATE TRIGGER IF NOT EXISTS compte_change AFTER UPDATE OF cout ON appels BEGIN
  UPDATE passages SET compte = compte + COALESCE(NEW.cout, NEW.reserve) - COALESCE(OLD.cout, OLD.reserve) WHERE id = NEW.passage; END;
CREATE TRIGGER IF NOT EXISTS appels_gardes BEFORE DELETE ON appels BEGIN SELECT RAISE(ABORT, 'un appel ne s''efface pas'); END;
CREATE TRIGGER IF NOT EXISTS reponses_gardees BEFORE UPDATE OF empreinte, essai, passage, reserve, modele, adresse, reponse ON appels
  WHEN OLD.reponse IS NOT NULL OR NEW.empreinte <> OLD.empreinte OR NEW.reserve <> OLD.reserve OR NEW.passage <> OLD.passage
  BEGIN SELECT RAISE(ABORT, 'une réponse reçue ne se réécrit pas'); END;
CREATE TRIGGER IF NOT EXISTS evenements_gardes BEFORE UPDATE ON evenements BEGIN SELECT RAISE(ABORT, 'historique en ajout seul'); END;
CREATE TRIGGER IF NOT EXISTS evenements_restent BEFORE DELETE ON evenements BEGIN SELECT RAISE(ABORT, 'historique en ajout seul'); END;
"""


class Presence:
    """Verrou de fichier tenu par le système pendant la vie du programme : libéré même s'il est tué, donc un appel « parti » dont le
    propriétaire n'est plus là se reconnaît sans deviner de délai."""

    def __init__(self, registre: Path):
        self.id = uuid.uuid4().hex[:12]
        self.chemin = self._fichier(registre, self.id)
        self.f = self.chemin.open("wb")
        self._verrouiller(self.f)

    @staticmethod
    def _fichier(registre: Path, ident: str) -> Path:
        return registre.with_name(f"{registre.stem}.{ident}.lock")

    @staticmethod
    def _verrouiller(f: Any) -> None:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)

    @classmethod
    def vivante(cls, registre: Path, ident: str) -> bool:
        chemin = cls._fichier(registre, ident)
        try:
            with chemin.open("r+b") as f:
                cls._verrouiller(f)
        except FileNotFoundError:
            return False
        except OSError:
            return True
        chemin.unlink(missing_ok=True)
        return False

    def lacher(self) -> None:
        self.f.close()


class Registre:
    """`simulation` : un registre d'essai ne sert jamais à un vrai passage, ni l'inverse. `durable=False` : sans vidage du disque à chaque
    validation (essais seulement ; un arrêt du programme ne perd rien, une coupure de courant si)."""

    def __init__(self, chemin: Path, simulation: bool = False, durable: bool = True):
        if not durable and not simulation:
            raise ValueError("Un vrai registre vide ses écritures sur le disque.")
        self.chemin, self.simulation = Path(chemin), simulation
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        self._verrou = threading.RLock()
        self._c = sqlite3.connect(self.chemin, isolation_level=None, check_same_thread=False, timeout=60)
        self._c.row_factory = sqlite3.Row
        self._c.execute("PRAGMA journal_mode=WAL")
        self._c.execute(f"PRAGMA synchronous={'FULL' if durable else 'OFF'}")
        self._c.execute("PRAGMA foreign_keys=ON")
        with self._transaction() as c:
            if c.execute("SELECT 1 FROM sqlite_master WHERE name = 'reglages'").fetchone() is None:
                for ordre in _ordres(SCHEMA):
                    c.execute(ordre)
                c.execute("INSERT INTO reglages VALUES ('schema', ?), ('simulation', ?)", (VERSION, str(int(simulation))))
            genre, version = (c.execute("SELECT valeur FROM reglages WHERE nom = ?", (x,)).fetchone()[0] for x in ("simulation", "schema"))
        if version != VERSION:
            self._c.close()
            raise Arret(f"{chemin} : registre de format {version}, ce programme écrit le format {VERSION}. Rien n'est converti sans décision.")
        if genre != str(int(simulation)):
            self._c.close()
            raise Arret(f"{chemin} est un registre {'simulé' if genre == '1' else 'réel'} : il ne sert pas à "
                        f"{'une simulation' if simulation else 'de vrais appels'}.")
        self.presence: Presence | None = None

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """BEGIN IMMEDIATE : un seul écrivain à la fois, tous programmes confondus ; ce qui est lu dedans ne peut plus changer avant la fin."""
        with self._verrou:
            self._c.execute("BEGIN IMMEDIATE")
            try:
                yield self._c
            except BaseException:
                self._c.execute("ROLLBACK")
                raise
            self._c.execute("COMMIT")

    def lignes(self, sql: str, *args: Any) -> list[sqlite3.Row]:
        with self._verrou:
            return self._c.execute(sql, args).fetchall()

    def _dire(self, c: sqlite3.Connection, quoi: str, appel: int | None = None, detail: str | None = None) -> None:
        c.execute("INSERT INTO evenements(le, quoi, appel, detail) VALUES (?, ?, ?, ?)", (maintenant(), quoi, appel, detail))

    def fermer(self) -> None:
        with self._verrou:
            self._c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self._c.close()
            if self.presence:
                self.presence.lacher()
                self.presence.chemin.unlink(missing_ok=True)

    # Passages et campagnes

    def ouvrir_passage(self, plafond: int, campagne: str | None = None) -> int:
        """Nouveau passage. Les appels partis d'un programme disparu deviennent incertains ; une facture douteuse pas encore rapprochée
        interdit tout nouveau passage."""
        with self._transaction() as c:
            for (p,) in c.execute("SELECT DISTINCT proprietaire FROM appels WHERE etat = 'parti'").fetchall():
                if not (self.presence and p == self.presence.id) and not Presence.vivante(self.chemin, p):
                    c.execute("UPDATE appels SET etat = 'incertain', detail = 'programme arrêté avant la réponse', fini_le = ? "
                              "WHERE etat = 'parti' AND proprietaire = ?", (maintenant(), p))
                    self._dire(c, "orphelins", detail=p)
        self.presence = self.presence or Presence(self.chemin)
        with self._transaction() as c:   # à part : si elle lève, les orphelins restent enregistrés
            self._sans_doute(c)
            x = campagne and c.execute("SELECT etat FROM campagnes WHERE id = ?", (campagne,)).fetchone()
            if campagne and (x is None or x["etat"] != "ouverte"):
                raise Arret(f"Campagne {campagne} {x['etat'] if x else 'inconnue'} : pas de nouveau passage.")
            return c.execute("INSERT INTO passages(campagne, plafond, ouvert_le) VALUES (?, ?, ?)", (campagne, plafond, maintenant())).lastrowid

    def fermer_passage(self, passage: int, arret: str | None = None) -> None:
        """Définitif : plus aucune réservation. Les appels déjà engagés finissent et comptent."""
        with self._transaction() as c:
            c.execute("UPDATE passages SET ferme_le = COALESCE(ferme_le, ?), arret = COALESCE(arret, ?) WHERE id = ?", (maintenant(), arret, passage))

    def campagne_ouverte(self) -> sqlite3.Row | None:
        return next(iter(self.lignes("SELECT * FROM campagnes WHERE etat = 'ouverte'")), None)

    def ouvrir_campagne(self, manifeste: dict[str, Any], systeme: dict[str, Any], plafond: int | None = None, remplacer: bool = False) -> str:
        """Fige ce qui sera lu (mesures, versions, empreintes des requêtes) et par qui. La campagne ouverte est reprise si rien n'a changé ;
        sinon il faut demander à la remplacer (les réponses déjà payées des requêtes identiques servent toujours)."""
        contenu = en_octets(manifeste)
        e = hashlib.sha256(contenu + en_octets(systeme)).hexdigest()
        with self._transaction() as c:
            x = c.execute("SELECT * FROM campagnes WHERE etat = 'ouverte'").fetchone()
            if x and x["empreinte"] == e:
                if plafond is not None and x["plafond"] != plafond:
                    raise Arret(f"Le plafond de la campagne {x['id']} est fixé à {dollars(x['plafond'])} $ ; il ne change pas en route.")
                return x["id"]
            if x and not remplacer:
                raise Arret(f"La campagne {x['id']} ne correspond plus : {ecarts(json.loads(zlib.decompress(x['manifeste'])), manifeste, json.loads(x['systeme']), systeme)}. "
                            "Revenir aux mêmes textes et modèles, ou --nouvelle-campagne.")
            if x:
                c.execute("UPDATE campagnes SET etat = 'remplacee', close_le = ? WHERE id = ?", (maintenant(), x["id"]))
                self._dire(c, "campagne remplacée", detail=x["id"])
            n = c.execute("SELECT COUNT(*) FROM campagnes").fetchone()[0] + 1
            ident = f"c{n:03d}-{e[:8]}"
            c.execute("INSERT INTO campagnes VALUES (?, ?, ?, ?, ?, 'ouverte', ?, NULL)",
                      (ident, e, zlib.compress(contenu), json.dumps(systeme, ensure_ascii=False), plafond, maintenant()))
            return ident

    def clore_campagne(self, ident: str, etat: str) -> None:
        with self._transaction() as c:
            if c.execute("UPDATE campagnes SET etat = ?, close_le = ? WHERE id = ? AND etat = 'ouverte'", (etat, maintenant(), ident)).rowcount != 1:
                raise Arret(f"Campagne {ident} : pas ouverte, son état ne change plus.")
            self._dire(c, f"campagne {etat}", detail=ident)

    # Appels

    def reserver(self, envois: list[Envoi], passage: int, batch: str | None = None) -> list[int] | dict[str, Any]:
        """Réserve le maximum de ces envois, tous ou aucun, et les marque partis. Rend leurs numéros, ou la réponse déjà reçue s'il n'y en
        a qu'un (hors batch). Lève sans rien écrire : facture douteuse n'importe où, passage fermé ou arrêté, campagne close, plafond, envoi
        déjà en route, incertain ou épuisé."""
        with self._transaction() as c:
            if batch is None and len(envois) == 1 and (r := self._deja(c, envois[0])) is not None:
                return r
            p = self._permis(c, passage)
            for e in envois:
                self._libre(c, e)
            besoin = sum(e.maximum for e in envois)
            if p["compte"] + besoin > p["plafond"]:
                raise PlafondAtteint(f"Plafond du passage : {dollars(p['compte']):.4f} $ comptés, {dollars(besoin):.4f} $ de plus au maximum, pour {dollars(p['plafond']):.4f} $.")
            if p["total"] is not None:
                deja = c.execute("SELECT SUM(compte) FROM passages WHERE campagne = ?", (p["camp"],)).fetchone()[0]
                if deja + besoin > p["total"]:
                    raise PlafondAtteint(f"Plafond de la campagne : {dollars(deja):.4f} $ comptés, {dollars(besoin):.4f} $ de plus au maximum, pour {dollars(p['total']):.4f} $.")
            ids = []
            for e in envois:
                essai = c.execute("SELECT COALESCE(MAX(essai), 0) + 1 FROM appels WHERE empreinte = ?", (e.empreinte,)).fetchone()[0]
                ids.append(c.execute(
                    "INSERT INTO appels(empreinte, essai, passage, modele, adresse, etape, ids, octets, etat, reserve, proprietaire, batch, parti_le) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'parti', ?, ?, ?, ?)",
                    (e.empreinte, essai, passage, e.modele, e.adresse, e.etape, json.dumps(e.ids), len(e.corps), e.maximum,
                     self.presence.id if self.presence else None, batch, maintenant())).lastrowid)
                c.executemany("INSERT INTO contenu VALUES (?, ?)", [(ids[-1], f) for f in e.fiches])
            return ids

    @staticmethod
    def _permis(c: sqlite3.Connection, passage: int) -> sqlite3.Row:
        """Ce passage peut-il encore acheter ? Le registre entier est regardé : l'anomalie vue par un autre programme compte autant."""
        p = c.execute("SELECT p.*, k.plafond AS total, k.id AS camp, k.etat AS etat_campagne FROM passages p LEFT JOIN campagnes k ON k.id = p.campagne WHERE p.id = ?", (passage,)).fetchone()
        if p is None:
            raise Arret(f"Passage {passage} inconnu.")
        if p["arret"]:
            raise Arret(p["arret"])
        if p["ferme_le"]:
            raise Arret(f"Passage {passage} fermé le {p['ferme_le']} : il n'achète plus rien.")
        if p["camp"] and p["etat_campagne"] != "ouverte":
            raise Arret(f"Campagne {p['camp']} {p['etat_campagne']} : elle n'achète plus rien.")
        Registre._sans_doute(c)
        return p

    @staticmethod
    def _sans_doute(c: sqlite3.Connection) -> None:
        douteux = c.execute("SELECT id, douteux FROM appels WHERE douteux IS NOT NULL AND rapproche IS NULL ORDER BY id LIMIT 5").fetchall()
        if douteux:
            raise FactureDouteuse("Facture à rapprocher avant tout nouvel envoi (« appels rapprocher ») : " + " ; ".join(f"appel {x['id']}, {x['douteux']}" for x in douteux) + ".")

    @staticmethod
    def _deja(c: sqlite3.Connection, e: Envoi) -> dict[str, Any] | None:
        x = c.execute("SELECT reponse FROM appels WHERE empreinte = ? AND etat = 'recu'", (e.empreinte,)).fetchone()
        return _ouvrir(x["reponse"]) if x else None

    def deja(self, e: Envoi) -> dict[str, Any] | None:
        """Réponse déjà payée, ou None si l'envoi peut être demandé ; lève s'il est en route ou attend une décision. N'écrit rien."""
        with self._verrou:
            r = self._deja(self._c, e)
            if r is None:
                self._libre(self._c, e)
            return r

    def verifier(self, passage: int) -> None:
        """Dernier contrôle avant la connexion, une simple lecture : lève si plus rien ne doit partir. Ce qui l'a passé est engagé."""
        with self._verrou:
            self._permis(self._c, passage)

    def annuler(self, appels: list[int], pourquoi: str) -> None:
        """Réservés mais jamais remis à la connexion : 0 $, et le même envoi reste libre. À n'appeler que si c'est certain."""
        with self._transaction() as c:
            for i in appels:
                if c.execute("UPDATE appels SET etat = 'annule', cout = 0, detail = ?, fini_le = ? WHERE id = ? AND etat = 'parti'", (pourquoi[:500], maintenant(), i)).rowcount != 1:
                    raise RuntimeError(f"appel {i} : déjà conclu, rien n'est annulé.")
            self._dire(c, "annulé avant l'envoi", appels[0] if len(appels) == 1 else None, f"{len(appels)} : {pourquoi}"[:500])

    def _libre(self, c: sqlite3.Connection, e: Envoi) -> None:
        """Lève si cet envoi, ou une des mesures qu'il contient, attend déjà une réponse ou une décision."""
        x = c.execute(f"SELECT * FROM appels WHERE empreinte = ? AND etat IN {OUVERTS}", (e.empreinte,)).fetchone()
        if x is None and e.fiches:   # la même mesure, dans un autre lot
            q = ",".join("?" * len(e.fiches))
            x = c.execute(f"SELECT a.* FROM contenu k JOIN appels a ON a.id = k.appel WHERE k.fiche IN ({q}) AND a.etat IN ('parti', 'depose', 'incertain')", e.fiches).fetchone()
        if x is not None:
            if x["etat"] == "incertain":
                raise Incertain(f"appel {x['id']} sans réponse ({x['detail']}) : à rapprocher, puis « appels redemander » si la réponse est perdue")
            raise EnCours(f"appel {x['id']} déjà {'reçu' if x['etat'] == 'recu' else 'en route'}")
        n = c.execute("SELECT SUM(etat = 'illisible') FROM appels WHERE empreinte = ?", (e.empreinte,)).fetchone()[0]
        if (n or 0) >= ESSAIS_MAX:
            raise Epuise(f"{n} réponses illisibles : décision humaine")

    def conclure(self, appel: int, etat: str, cout: int | None = None, reponse: bytes | None = None, detail: str | None = None,
                 douteux: str | None = None, arret: str | None = None, attente: bool = False) -> None:
        """Fin d'un appel : réponse, facture et arrêt éventuel dans la même transaction. `attente` : facture pas encore établie, la réserve
        compte et la lecture continue (décision d'Olivier, 28 décembre 2026) ; seul le plafond borne leur nombre."""
        with self._transaction() as c:
            if attente and not douteux:
                detail = f"{detail} ; {ATTENTE}" if detail else ATTENTE
            n = c.execute("UPDATE appels SET etat = ?, cout = ?, reponse = ?, detail = ?, douteux = ?, fini_le = ? WHERE id = ? AND etat IN ('parti', 'depose')",
                          (etat, cout, None if reponse is None else zlib.compress(reponse), detail, douteux, maintenant(), appel)).rowcount
            if n != 1:
                raise RuntimeError(f"appel {appel} : déjà conclu, rien n'est réécrit.")
            if arret:
                c.execute("UPDATE passages SET arret = COALESCE(arret, ?) WHERE id = (SELECT passage FROM appels WHERE id = ?)", (arret, appel))
            if etat != "recu" or douteux:
                self._dire(c, etat if not douteux else "facture douteuse", appel, douteux or detail)
            elif attente:
                self._dire(c, "facture en attente", appel, detail)

    def deposer(self, appels: list[int], batch: str) -> None:
        with self._transaction() as c:
            c.executemany("UPDATE appels SET etat = 'depose', batch = ?, proprietaire = NULL WHERE id = ? AND etat = 'parti'", [(batch, i) for i in appels])
            self._dire(c, "batch déposé", detail=f"{batch} : {len(appels)} requêtes")

    def rapprocher(self, appel: int, cout: float | str, preuve: str) -> None:
        """Écrit la facture relevée chez le fournisseur pour un appel incertain, refusé ou douteux. La réponse et la réserve ne changent pas.
        Chaque relevé reste dans l'historique, le dernier compte. Sans montant ou sans preuve : refusé, la réserve continue de compter."""
        montant, preuve = pico(cout), _preuve(preuve)
        with self._transaction() as c:
            x = c.execute("SELECT * FROM appels WHERE id = ?", (appel,)).fetchone()
            if x is None or not (x["etat"] in ("incertain", "refuse", "abandonne") or x["douteux"] or ATTENTE in (x["detail"] or "")):
                raise ValueError(f"Appel {appel} : rien à rapprocher.")
            c.execute("UPDATE appels SET cout = ?, rapproche = ? WHERE id = ?", (montant, preuve, appel))
            avant = "inconnue, comptée au maximum" if x["cout"] is None else f"{dollars(x['cout'])} $"
            self._dire(c, "rapproché", appel, f"facture {avant} -> {dollars(montant)} $ : {preuve}")

    def redemander(self, appel: int, preuve: str) -> None:
        """Permet un second achat d'un envoi dont la réponse est perdue ; le premier reste compté, pour sa facture ou pour son maximum."""
        preuve = _preuve(preuve)
        with self._transaction() as c:
            n = c.execute("UPDATE appels SET etat = 'abandonne' WHERE id = ? AND etat = 'incertain'", (appel,)).rowcount
            if n != 1:
                raise ValueError(f"Appel {appel} : pas incertain, rien à redemander.")
            self._dire(c, "à redemander", appel, preuve)

    # Lecture

    def reponse(self, cle: str) -> dict[str, Any] | None:
        x = self.lignes("SELECT reponse FROM appels WHERE empreinte = ? AND etat = 'recu'", cle)
        return _ouvrir(x[0]["reponse"]) if x else None

    def recues(self) -> set[str]:
        """Empreintes de tous les envois dont la réponse est là."""
        return {x[0] for x in self.lignes("SELECT empreinte FROM appels WHERE etat = 'recu'")}

    def de_fiche(self, fiche: str) -> list[tuple[str, dict[str, Any] | None]]:
        """Appels qui contiennent cette mesure, du plus ancien au plus récent : (état, réponse)."""
        return [(x["etat"], _ouvrir(x["reponse"]) if x["etat"] == "recu" else None) for x in self.lignes(
            "SELECT a.etat, a.reponse FROM contenu k JOIN appels a ON a.id = k.appel WHERE k.fiche = ? ORDER BY a.id", fiche)]

    def compte(self, passage: int | None = None) -> int:
        """Total compté, recalculé ligne à ligne (le total tenu par passage doit lui être égal)."""
        filtre, args = ("WHERE passage = ?", (passage,)) if passage is not None else ("", ())
        return self.lignes(f"SELECT COALESCE(SUM(COALESCE(cout, reserve)), 0) FROM appels {filtre}", *args)[0][0]

    def etat(self) -> dict[str, Any]:
        tenus = self.lignes("SELECT COALESCE(SUM(compte), 0) FROM passages")[0][0]
        camp = self.campagne_ouverte()
        return {"appels": {x[0]: x[1] for x in self.lignes("SELECT etat, COUNT(*) FROM appels GROUP BY etat")},
                "compte": dollars(self.compte()), "facture_connue": dollars(self.lignes("SELECT COALESCE(SUM(cout), 0) FROM appels")[0][0]),
                "comptes_justes": tenus == self.compte(), "integrite": self.lignes("PRAGMA integrity_check")[0][0],
                "campagne": camp and {"id": camp["id"], "plafond": dollars(camp["plafond"]), "ouverte_le": camp["ouverte_le"]},
                "factures_en_attente": self.lignes("SELECT COUNT(*) FROM appels WHERE detail LIKE ? AND rapproche IS NULL", f"%{ATTENTE}")[0][0],
                "a_trancher": [{"id": x["id"], "etat": x["etat"], "modele": x["modele"], "ids": json.loads(x["ids"])[:3], "reserve": dollars(x["reserve"]),
                                "cout": dollars(x["cout"]), "pourquoi": x["douteux"] or x["detail"], "parti_le": x["parti_le"]}
                               for x in self.lignes("SELECT * FROM appels WHERE etat = 'incertain' OR (douteux IS NOT NULL AND rapproche IS NULL) ORDER BY id")],
                "decisions": [dict(x) for x in self.lignes("SELECT le, quoi, appel, detail FROM evenements WHERE quoi IN ('rapproché', 'à redemander') ORDER BY id")]}


def _preuve(x: Any) -> str:
    if not isinstance(x, str) or not x.strip():
        raise ValueError("Preuve requise : d'où vient l'information (relevé, date).")
    return x.strip()


def _ordres(schema: str) -> Iterator[str]:
    ordre = ""
    for ligne in schema.splitlines():
        ordre += ligne + "\n"
        if sqlite3.complete_statement(ordre):
            yield ordre
            ordre = ""


def _ouvrir(b: bytes) -> dict[str, Any]:
    return json.loads(zlib.decompress(b))


def ecarts(avant: dict[str, Any], apres: dict[str, Any], sys_avant: Any, sys_apres: Any) -> str:
    """Ce qui a changé entre deux manifestes, en mots."""
    a, b = avant.get("mesures") or {}, apres.get("mesures") or {}
    changees = [u for u in a if u in b and a[u] != b[u]]
    mots = [f"{len(x)} {quoi} ({', '.join(sorted(x)[:3])})" for x, quoi in (
        (changees, "mesures au texte changé"), (a.keys() - b.keys(), "mesures en moins"), (b.keys() - a.keys(), "mesures en plus")) if x]
    return " ; ".join(mots + ([f"système {sys_avant} -> {sys_apres}"] if sys_avant != sys_apres else [])) or "autre contenu"


# --- Connexion ------------------------------------------------------------------------------------------------------------------------------

class _SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a: Any, **k: Any) -> None:   # une redirection emporterait la clé d'API ailleurs
        return None


_OUVREUR = urllib.request.build_opener(_SansRedirection)


def envoyer_http(adresse: str, corps: bytes | None, cle: str, delai: float = DELAI) -> tuple[int, bytes]:
    """(statut, octets reçus). Une erreur du fournisseur est rendue comme une réponse ; `NonParti` si la connexion n'a pas pu s'ouvrir."""
    req = urllib.request.Request(adresse, data=corps, headers={"Authorization": "Bearer " + cle, "Content-Type": "application/json", "Accept": "application/json",
                                                               "User-Agent": "Boussole2027/lecture-q2"})
    try:
        with _OUVREUR.open(req, timeout=delai) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.code, exc.read(65536)
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (ConnectionRefusedError, socket.gaierror, ssl.SSLCertVerificationError)):
            raise NonParti(str(exc.reason)) from exc
        raise


# --- Moteur -----------------------------------------------------------------------------------------------------------------------------------

class Moteur:
    """Envoie sous plafond. `envoyer(adresse, octets, modele)` rend (statut, octets) ; `journal` : LLMJournal, pour le suivi des dépenses."""

    def __init__(self, registre: Registre, contrats: dict[str, dict[str, Any]], passage: int, envoyer: Callable[[str, bytes | None, str], tuple[int, bytes]],
                 journal: Any = None, dormir: Callable[[float], None] = time.sleep, aujourd_hui: str | None = None,
                 pauses: dict[str, float] | None = None):
        self.registre, self.passage, self.envoyer, self.journal, self.dormir = registre, passage, envoyer, journal, dormir
        self._bruts, self._contrats, self._aujourd_hui = contrats, {}, aujourd_hui
        self.arret: BaseException | None = None
        self.envoyes, self._verrou = 0, threading.Lock()
        self.pauses, self._prochain = pauses or {}, {}   # secondes entre deux départs vers un modèle au débit limité

    def contrat(self, modele: str) -> Contrat:
        if modele not in self._contrats:
            self._contrats[modele] = Contrat(modele, self._bruts.get(modele), self._aujourd_hui)
        return self._contrats[modele]

    def preparer(self, modele: str, adresse: str, corps: dict[str, Any], etape: str, ids: Iterable[str], fiches: Iterable[str] = (),
                 controler: Callable[[dict[str, Any]], Any] | None = None, tarif: str | None = None) -> Envoi:
        """Requête -> envoi : limites imposées ajoutées, octets figés, maximum calculé sur ces octets. `tarif` : contrat d'un autre prix (batch)."""
        c = self.contrat(tarif or modele)
        if adresse != c.adresse:
            raise MaximumInconnu(f"{modele} : contrat établi pour {c.adresse}, pas pour {adresse}.")
        corps = avec_limites(c.brut, corps)
        octets = en_octets(corps)
        return Envoi(modele, adresse, octets, c.maximum(corps, len(octets)), etape, tuple(ids), tuple(fiches), c, controler)

    def demander(self, e: Envoi) -> dict[str, Any]:
        """Réponse gardée ou neuve. `Arret` : plus rien ne part ; `Bloque` : cet envoi seul attend une décision."""
        refus = attentes = 0
        while True:
            try:
                r = self.registre.deja(e)
                if r is None:
                    self._attendre_son_tour(e.modele)   # avant de réserver : ce qui attend n'est ni compté, ni engagé
                    r = self.registre.reserver([e], self.passage)
            except Arret as exc:   # plafond, passage arrêté : ce qui attend dans la file ne part pas non plus, même moins cher
                raise self._arreter(exc)
            except EnCours as exc:
                attentes += 1
                if attentes > 10 * DELAI:   # deux fois le délai d'une réponse
                    raise Incertain(f"{exc}, sans fin") from None
                self.dormir(.2)
                continue
            if isinstance(r, dict):
                return r
            try:
                return self._un_appel(e, r[0])
            except _Debit as exc:
                refus += 1
                if refus >= REFUS_MAX:
                    raise self._arreter(Arret(f"{e.modele} : {refus} refus de débit de suite ({exc}).")) from None
                self.dormir(ATTENTES[min(refus, len(ATTENTES)) - 1])
            except _Illisible:
                continue   # second essai ; au-delà, `reserver` lève `Epuise`

    def _arreter(self, exc: Arret) -> Arret:
        self.arret = self.arret or exc
        return exc

    def _attendre_son_tour(self, modele: str) -> None:
        self._continuer()
        with self._verrou:
            depart = max(time.monotonic(), self._prochain.get(modele, 0.0))
            self._prochain[modele] = depart + self.pauses.get(modele, 0.0)
        if (attente := depart - time.monotonic()) > 0:
            self.dormir(attente)
            self._continuer()

    def _continuer(self) -> None:
        if self.arret:
            raise Arret(str(self.arret))

    def _engager(self, appels: list[int]) -> None:
        """Dernière vérification, juste avant la connexion. Refusés : annulés pour 0 $. Passés : engagés, plus rien ne les rappelle."""
        try:
            self._continuer()
            self.registre.verifier(self.passage)
        except Arret as exc:
            self.registre.annuler(appels, f"annulé avant l'envoi : {exc}")
            raise self._arreter(exc)
        with self._verrou:
            self.envoyes += len(appels)

    def _un_appel(self, e: Envoi, appel: int) -> dict[str, Any]:
        R = self.registre
        self._noter("api_request", e, appel)
        self._engager([appel])
        try:
            statut, brut = self.envoyer(e.adresse, e.corps, e.modele)
        except NonParti as exc:
            R.annuler([appel], f"non parti : {exc}")
            raise self._arreter(Arret(f"Connexion impossible : {exc}")) from exc
        except (OSError, http.client.HTTPException) as exc:
            raise self._sans_reponse(e, appel, f"{type(exc).__name__} : {exc}") from exc
        except Exception as exc:   # défaut de notre code au milieu d'un envoi : on ne sait pas ce qui est parti
            self._sans_reponse(e, appel, f"{type(exc).__name__} : {exc}")
            raise self._arreter(Arret(f"{type(exc).__name__} pendant un envoi : {exc}")) from exc
        if not 200 <= statut < 300:
            message = brut[:500].decode("utf-8", "replace")
            if statut == 408 or statut >= 500:
                raise self._sans_reponse(e, appel, f"HTTP {statut} : {message}")
            permanent = None if statut == 429 else f"{e.modele} : HTTP {statut}, refus permanent : {message}"
            R.conclure(appel, "refuse", None, brut, f"HTTP {statut}", arret=permanent)
            self._noter("api_error", e, appel, http_status=statut, response_text=message, compte=e.maximum)
            raise self._arreter(Refus(permanent)) if permanent else _Debit(f"HTTP {statut}")
        try:
            reponse = json.loads(brut)
            if not isinstance(reponse, dict):
                raise ValueError("objet JSON attendu")
        except ValueError as exc:
            reponse, cout, doute, etat, attente = None, None, f"réponse sans facture lisible ({exc})", "illisible", False
        else:
            cout, doute = facture(e.modele, reponse, e.contrat is not None and e.contrat.gratuit)
            attente = doute == SANS_COUT and en_attente(e.modele, reponse)
            etat, doute = self._juger(e, reponse, cout, None if attente else doute)
        R.conclure(appel, etat, cout, brut, detail=None if etat == "recu" else "réponse inutilisable", douteux=doute,
                   arret=f"{e.modele}, appel {appel} : {doute}." if doute else None, attente=attente)
        self._noter("api_response", e, appel, http_status=statut, reponse=reponse, compte=e.maximum if cout is None else cout)
        if doute:
            raise self._arreter(FactureDouteuse(f"{e.modele}, appel {appel} : {doute}. Réponse et facture gardées, plus aucun envoi."))
        if etat == "illisible":
            raise _Illisible
        return reponse

    def _juger(self, e: Envoi, reponse: dict[str, Any], cout: int | None, doute: str | None) -> tuple[str, str | None]:
        """État de la réponse et motif d'arrêt : facture au-dessus de la réserve, autre modèle ou autre hébergeur que ceux du contrat."""
        etat = "recu"
        if cout is not None and cout > e.maximum:
            doute = f"facturé {dollars(cout):.6f} $ pour un maximum de {dollars(e.maximum):.6f} $"
        for champ, permis in (("model", "modeles_rendus"), ("provider", "hebergeurs_rendus")):
            attendus = (e.contrat.brut if e.contrat else {}).get(permis)
            if attendus and reponse.get(champ) not in attendus:
                etat, doute = "illisible", f"{champ} rendu : {reponse.get(champ)!r}, attendu : {attendus}"
        if etat == "recu" and e.controler:
            try:
                e.controler(reponse)
            except (ValueError, KeyError, TypeError, AttributeError, IndexError):
                etat = "illisible"
        return etat, doute

    def _sans_reponse(self, e: Envoi, appel: int, detail: str) -> Incertain:
        self.registre.conclure(appel, "incertain", detail=detail[:500])
        self._noter("api_error", e, appel, error=detail[:500], compte=e.maximum)
        n = self.registre.lignes("SELECT COUNT(*) FROM appels WHERE passage = ? AND etat = 'incertain'", self.passage)[0][0]
        if n >= INCERTAINS_MAX:
            self._arreter(Arret(f"{n} appels sans réponse dans ce passage : le fournisseur ne répond plus."))
        return Incertain(f"appel {appel} : {detail[:200]}")

    def _noter(self, evenement: str, e: Envoi, appel: int, compte: int | None = None, reponse: Any = None, **plus: Any) -> None:
        """Journal des appels. Le montant compté passe toujours par un seul événement `cout_compte`, lu par `journal_cost` : une réserve
        sans facture y entre pour son maximum. Le registre fait foi ; ce journal sert au suivi des dépenses de la chaîne."""
        if self.journal is None:
            return
        commun = {"stage": e.etape, "proposal_ids": list(e.ids), "appel": appel}
        if evenement == "api_request":
            plus = {"model": e.modele, "endpoint": e.adresse, "empreinte": e.empreinte, "octets": len(e.corps), "reserve": dollars(e.maximum)}
        self.journal.write(evenement, **commun, **plus, **({"corps": reponse} if reponse is not None else {}))
        if compte is not None:
            self.journal.write("cout_compte", **commun, model=e.modele, response={"usage": {"cost": dollars(compte)}})

    def demander_tous(self, envois: Iterable[Envoi], simultanes: int = 1) -> dict[str, Bloque]:
        """Envoie tout, `simultanes` à la fois. Rend les envois bloqués (empreinte -> cause) ; les réponses se lisent dans le registre.
        Au premier `Arret`, plus rien ne part, les appels en route finissent et sont gardés, puis l'arrêt est levé."""
        bloques: dict[str, Bloque] = {}
        suite, en_route = iter(envois), {}
        with ThreadPoolExecutor(max_workers=max(1, simultanes)) as pool:
            try:
                fini = False
                while True:
                    while not fini and not self.arret and len(en_route) < 2 * max(1, simultanes):
                        e = next(suite, None)
                        if e is None:
                            fini = True
                        else:
                            en_route[pool.submit(self.demander, e)] = e
                    if not en_route:
                        break
                    faits: set[Future] = wait(en_route, return_when=FIRST_COMPLETED)[0]
                    for f in faits:
                        e, exc = en_route.pop(f), f.exception()
                        if isinstance(exc, Bloque):
                            bloques[e.empreinte] = exc
                        elif isinstance(exc, Exception) and not isinstance(exc, Arret):
                            self.arret = self.arret or exc
                        elif exc is not None:
                            self.arret = self.arret or exc
                            if not isinstance(exc, Exception):
                                raise exc
            except BaseException as exc:   # interruption : ce qui attend ne part pas, ce qui est parti finit
                self.arret = self.arret or exc
                for f in en_route:
                    f.cancel()
                raise
        if self.arret:
            raise self.arret
        return bloques

    # Batch : un seul envoi pour toutes les requêtes, non annulable, facturé à la fin

    def deposer_batch(self, envois: list[Envoi], adresse: str, modele: str) -> str:
        """Dépose les requêtes en un batch si la somme de leurs maximums tient dans les plafonds ; sinon rien ne part."""
        self._continuer()
        ids = self.registre.reserver(envois, self.passage, batch="en cours de dépôt")
        corps = en_octets({"endpoint": "/v1/chat/completions", "model": modele,
                           "requests": [{"custom_id": f"appel-{i}", "body": json.loads(e.corps)} for i, e in zip(ids, envois)]})
        def tous(etat: str, detail: str, cout: int | None = None) -> None:
            for i in ids:
                self.registre.conclure(i, etat, cout, detail=detail)
        self._engager(ids)   # préparer le corps d'un gros batch prend du temps : on revérifie juste avant de le remettre
        try:
            statut, brut = self.envoyer(adresse, corps, modele)
        except NonParti as exc:
            self.registre.annuler(ids, f"non parti : {exc}")
            raise Arret(f"Connexion impossible : {exc}") from exc
        except (OSError, http.client.HTTPException) as exc:
            tous("incertain", f"dépôt du batch sans réponse : {exc}")
            raise Incertain("Dépôt du batch sans réponse : il est peut-être en cours. Vérifier chez le fournisseur avant tout nouvel envoi.") from exc
        message = brut[:500].decode("utf-8", "replace")
        if statut == 408 or statut >= 500:
            tous("incertain", f"dépôt du batch, HTTP {statut}")
            raise Incertain(f"Dépôt du batch, HTTP {statut} : il est peut-être en cours. Vérifier chez le fournisseur.")
        if not 200 <= statut < 300:
            tous("refuse", f"HTTP {statut} : {message}")
            raise Refus(f"Batch refusé, HTTP {statut} : {message}")
        try:
            ident = json.loads(brut)["id"]
            if not isinstance(ident, str) or not ident:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            tous("incertain", "batch accepté sans identifiant lisible")
            raise Incertain("Batch accepté sans identifiant lisible : le retrouver chez le fournisseur.") from None
        self.registre.deposer(ids, ident)
        return ident


def recueillir_batch(registre: Registre, batch: str, envoyer: Callable[[str, bytes | None, str], tuple[int, bytes]], adresse: str,
                     controler: Callable[[dict[str, Any]], Any] | None = None) -> dict[str, Any]:
    """Range les réponses d'un batch terminé (aucun coût). Facture : celle de chaque requête si elle est donnée, sinon le total du batch
    réparti ; absente ou au-dessus de la réserve, elle bloque tout nouveau passage. Relancer après une coupure reprend où il en était."""
    lignes = registre.lignes("SELECT id, modele, reserve FROM appels WHERE batch = ? AND etat = 'depose' ORDER BY id", batch)
    if not lignes:
        raise ValueError(f"Batch {batch} : aucune requête en attente.")
    statut, brut = envoyer(f"{adresse}/{batch}", None, lignes[0]["modele"])
    if not 200 <= statut < 300:
        raise OSError(f"Batch {batch}, HTTP {statut} : {brut[:300].decode('utf-8', 'replace')}")
    x = json.loads(brut)
    if x.get("status") not in ("completed", "expired", "failed", "cancelled"):
        return {"batch": batch, "status": x.get("status"), "request_counts": x.get("request_counts")}
    recus = {r.get("custom_id"): r for r in x.get("results") or []}
    corps = {i["id"]: ((recus.get(f"appel-{i['id']}") or {}).get("response") or {}).get("body") for i in lignes}
    corps = {i: c for i, c in corps.items() if isinstance(c, dict) and not recus[f"appel-{i}"].get("error")}
    toutes = registre.lignes("SELECT COUNT(*) FROM appels WHERE batch = ?", batch)[0][0]
    couts, doute = {i: facture("", c)[0] for i, c in corps.items()}, None
    if any(v is None for v in couts.values()) or not corps:
        total, doute = facture("", x)
        n = max(1, sum(1 for r in recus.values() if not r.get("error")) if recus else toutes)
        couts = dict.fromkeys(corps, None if total is None else -(-total // n))
    bilan = {"batch": batch, "status": x["status"], "recues": 0, "illisibles": 0, "sans_reponse": 0, "cout": dollars(sum(v or 0 for v in couts.values()))}
    for i in lignes:
        c = corps.get(i["id"])
        if c is None:   # requête échouée : sa part est dans le total du batch s'il est connu
            registre.conclure(i["id"], "refuse", 0 if corps and not doute else None, detail=f"batch {x['status']} sans réponse", douteux=None if corps and not doute else doute)
            bilan["sans_reponse"] += 1
            continue
        etat, cout = "recu", couts[i["id"]]
        try:
            controler and controler(c)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            etat = "illisible"
        trop = f"facturé {dollars(cout):.6f} $ pour un maximum de {dollars(i['reserve']):.6f} $" if cout is not None and cout > i["reserve"] else None
        registre.conclure(i["id"], etat, cout, en_octets(c), douteux=doute or trop)
        bilan["recues" if etat == "recu" else "illisibles"] += 1
    return bilan


class _Debit(Exception):
    pass


class _Illisible(Exception):
    pass
