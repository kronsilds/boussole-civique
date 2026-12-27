"""Garde des simulations : dans ce processus, ni réseau, ni sous-processus, ni lecture d'un secret, ni écriture hors du dossier prévu.

    with Garde(dossier): ...          # toute tentative lève `Interdit` et reste dans `garde.refus`

Ce que c'est : un crochet d'audit de Python (`sys.addaudithook`), qui voit passer les ouvertures, les renommages, les connexions, les bases
SQLite et les processus demandés par du code Python, et compare des chemins résolus (jonctions, liens, casse, noms courts, descripteurs).

Ce que ce n'est pas : une isolation du système. Il arrête une erreur de notre code, pas un code hostile.
- Une extension compilée (numpy, onnxruntime) peut ouvrir un fichier ou une connexion sans rien signaler ; SQLite aussi, par `ATTACH`.
- Le code du même processus peut désarmer la garde ; un crochet n'est pas une frontière de sécurité.
- Entre le contrôle d'un chemin et son ouverture, un autre programme peut remplacer un dossier par une jonction.
- Un fichier ouvert avant l'entrée dans la garde reste ouvert ; un descripteur déjà ouvert n'est vérifié qu'à sa réouverture par Python.
Pour une preuve d'isolation, lancer la simulation dans une machine sans réseau, sur une copie, les données d'origine montées en lecture
seule (par exemple le bac à sable de Windows, réseau coupé) : docs/notes/fiabilisation_renotation_2027.md, « Isolation ».
"""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path
from typing import Any

if os.name == "nt":
    import msvcrt
    _NOM_FINAL = ctypes.WinDLL("kernel32", use_last_error=True).GetFinalPathNameByHandleW
    _NOM_FINAL.argtypes, _NOM_FINAL.restype = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32), ctypes.c_uint32

# Refusés quels que soient leurs arguments : tout événement qui commence ainsi.
INTERDITS = ("socket.", "http.client.", "urllib.", "ftplib.", "smtplib.", "poplib.", "imaplib.", "ssl.", "subprocess.", "pty.", "os.system", "os.exec",
             "os.spawn", "os.posix_spawn", "os.fork", "os.startfile", "os.kill", "_winapi.CreateProcess", "_winapi.CreateFile",
             "_winapi.CreateNamedPipe", "_winapi.CreateJunction", "_winapi.OpenProcess", "msvcrt.open_osfhandle", "ctypes.dlopen", "ctypes.call_function",
             "sqlite3.enable_load_extension", "sqlite3.load_extension", "winreg.CreateKey", "winreg.DeleteKey", "winreg.DeleteValue", "winreg.SetValue",
             "winreg.SaveKey", "winreg.LoadKey", "winreg.ConnectRegistry")
PERMIS = ("socket.gethostname",)
# Événement -> rang des arguments qui désignent ce qui est écrit, déplacé ou effacé.
ECRITURES = {"os.remove": (0,), "os.rename": (0, 1), "os.mkdir": (0,), "os.rmdir": (0,), "os.link": (0, 1), "os.symlink": (0, 1), "os.truncate": (0,),
             "os.chmod": (0,), "os.chown": (0,), "os.utime": (0,), "os.chflags": (0,), "os.setxattr": (0,), "os.removexattr": (0,), "shutil.rmtree": (0,),
             "shutil.move": (0, 1), "shutil.copyfile": (1,), "shutil.copymode": (1,), "shutil.copystat": (1,), "shutil.copytree": (1,), "shutil.chown": (0,),
             "shutil.make_archive": (0,), "shutil.unpack_archive": (1,), "_winapi.CopyFile2": (1,)}
# Jamais ouverts, même en lecture : secrets, et données d'essai dont l'aveugle ou le sceau tient encore.
DOSSIERS_RESERVES = frozenset(os.path.normcase(x) for x in (
    "prive_ne_pas_ouvrir", "prive_organisateur", "dimensions_q3_2027", "pilote_revenus_2027", "referentiel_q2_v8", "referentiel_q2_v8_a15", "banc_q2_v8_a15",
    "dialogue_decision_q2", "essai_dialogue_q2", "relecture_q2_2027", "dimensions-v02-controle-humain"))


class Interdit(RuntimeError):
    """Accès refusé pendant une simulation."""


def canonique(chemin: Any) -> str:
    """Chemin réel, jonctions et liens suivis, dans la casse de comparaison du système. Ce qui n'existe pas encore est rattaché à son plus
    proche dossier existant, lui aussi résolu."""
    return os.path.normcase(os.path.realpath(os.fsdecode(chemin)))


def chemin_du_descripteur(fd: int) -> str | None:
    """Fichier derrière un descripteur, ou None : tube, console, descripteur fermé, système qui ne le dit pas."""
    try:
        if os.name != "nt":
            nom = os.readlink(f"/proc/self/fd/{fd}")
            return canonique(nom) if nom.startswith("/") and not nom.startswith("/dev/") else None
        tampon = ctypes.create_unicode_buffer(32768)
        n = _NOM_FINAL(msvcrt.get_osfhandle(fd), tampon, len(tampon), 0)
    except OSError:
        return None
    nom = tampon.value.removeprefix("\\\\?\\")
    return canonique("\\\\" + nom[4:] if nom.startswith("UNC\\") else nom) if 0 < n < len(tampon) else None


def dedans(chemin: str, dossier: str) -> bool:
    return chemin == dossier or chemin.startswith(dossier.rstrip(os.sep) + os.sep)


def sortie_isolee(chemin: Path, zone: Path) -> Path:
    """Dossier de sortie, créé au besoin : obligatoirement dans `zone`, sans jonction ni lien qui en sorte."""
    zone.mkdir(parents=True, exist_ok=True)
    reel, permis = canonique(chemin), canonique(zone)
    if not dedans(reel, permis):
        raise Interdit(f"dossier de sortie hors de {zone} : {chemin}")
    chemin.mkdir(parents=True, exist_ok=True)
    if not dedans(canonique(chemin), permis):
        raise Interdit(f"dossier de sortie hors de {zone} après création : {chemin}")
    return chemin


class Garde:
    """Le crochet est posé une fois pour toutes et n'agit qu'entre `with Garde(...)` ; les gardes s'emboîtent."""
    _pose = False
    active: "Garde | None" = None

    def __init__(self, *sorties: Path):
        self.sorties = [canonique(s) for s in sorties]
        self.refus: list[str] = []

    def permis(self, chemin: Any) -> bool:
        """Peut-on y écrire ? Un descripteur vaut par le fichier qu'il désigne : inconnu, il est refusé (sauf les trois flux standard)."""
        if isinstance(chemin, int):
            if chemin in (0, 1, 2):
                return True
            reel = chemin_du_descripteur(chemin)
        else:
            reel = canonique(chemin)
        return reel is not None and any(dedans(reel, s) for s in self.sorties)

    def reserve(self, chemin: Any) -> bool:
        """Secret ou donnée sous aveugle : ni le nom demandé, ni le fichier réel derrière un lien ne doivent en être un."""
        noms = [chemin_du_descripteur(chemin) or ""] if isinstance(chemin, int) else [os.path.normcase(os.path.abspath(os.fsdecode(chemin))), canonique(chemin)]
        for nom in noms:
            *dossiers, fichier = nom.split(os.sep)
            if (fichier.startswith(".env") and not fichier.endswith(".example")) or DOSSIERS_RESERVES & set(dossiers):
                return True
        return False

    def refuser(self, quoi: str) -> None:
        self.refus.append(quoi)
        raise Interdit(quoi)

    def voir(self, evenement: str, args: tuple[Any, ...]) -> None:
        if evenement == "open":
            chemin, mode, drapeaux = args
            if not isinstance(chemin, (str, bytes, os.PathLike, int)):
                return
            if self.reserve(chemin):
                self.refuser("ouverture d'un secret ou d'une donnée réservée")
            ecrit = any(c in mode for c in "wax+") if isinstance(mode, str) else \
                bool((drapeaux or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            if ecrit and not self.permis(chemin):
                self.refuser(f"écriture hors du dossier de sortie : {chemin}")
        elif evenement == "sqlite3.connect":   # SQLite ouvre ses fichiers lui-même : aucun autre événement ne suivra
            nom = os.fsdecode(args[0]) if isinstance(args[0], (str, bytes, os.PathLike)) else ""
            if nom not in (":memory:", "") and (nom.startswith("file:") or self.reserve(nom) or not self.permis(nom)):
                self.refuser(f"base SQLite hors du dossier de sortie : {nom}")
        elif evenement in ECRITURES:
            for i in ECRITURES[evenement]:
                if i < len(args) and isinstance(args[i], (str, bytes, os.PathLike, int)) and not self.permis(args[i]):
                    self.refuser(f"{evenement} hors du dossier de sortie : {args[i]}")
        elif evenement.startswith(INTERDITS) and evenement not in PERMIS:
            self.refuser(f"{evenement} : interdit pendant une simulation")

    def __enter__(self) -> "Garde":
        if not Garde._pose:
            sys.addaudithook(lambda e, a: Garde.active.voir(e, a) if Garde.active else None)
            Garde._pose = True
        self.avant, Garde.active = Garde.active, self
        self.pyc, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        return self

    def __exit__(self, *exc: Any) -> None:
        Garde.active, sys.dont_write_bytecode = self.avant, self.pyc
