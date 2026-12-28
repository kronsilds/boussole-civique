"""Texte envoyé aux lecteurs q2 : la mesure nettoyée, puis sans ce qui désigne son auteur. La base et les citations publiées ne changent pas.

Le masquage de production (`contexte_2027.masqueur`, `commun_2027.masquer_alias`) passe avant le recollage des mots coupés et cherche les noms
à la lettre : 924 propositions sur 15 252 laissaient voir leur candidat ou son parti (audit du 26 décembre 2026). Ici, l'ordre est inversé et
la recherche ignore accents, casse, ponctuation et fins de ligne :

1. `texte_lecture_2027.lecture` : folios, en-têtes, césures ;
2. adresses, courriels et comptes ;
3. noms des candidats et de leurs partis, sous toutes leurs graphies. Un nom de parti qui est aussi un mot courant (« renaissance »,
   « debout », « la convention ») n'est masqué qu'avec sa majuscule : la production le masquait partout et abîmait « la convention collective » ;
4. sigles, adjectifs et proches (`masquer_alias`) ;
5. formes de donnees/masquage_2027.json marquées `sur` : équipes, élus, titres de programme, « les communistes » quand le parti se nomme.

`fuites` relit le texte prêt à partir : une forme sûre encore visible interdit l'envoi. `residuels` compte les indices laissés volontairement
(adjectif d'un courant, slogan, lieu, fonction) : ils disent aussi le contenu politique de la mesure. Leur effet sur les réponses n'est pas mesuré.

`masquer_alias` et `lecture_q2_2027.item_lu` ne bougent pas : ils retrouvent les lectures déjà payées et servent aux pages de relecture.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterator, NamedTuple

from commun_2027 import masquer_alias
from texte_lecture_2027 import lecture

FORMES = Path(__file__).with_name("donnees") / "masquage_2027.json"
INTACTS = ("id", "theme", "reprise")   # identifiants opaques, jamais du texte
ADRESSE = re.compile(r"(?:https?\s?:\s?//\s?|\bwww\s?\.\s?)[^\s()\[\]<>«»\"]+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?<!\w)@\w{3,}|"
                     r"(?<![\w@.-])[\w-]+(?:\.[\w-]+)*\.(?:fr|com|org|eu|net|info)\b(?:/[^\s()\[\]<>«»\"]*)?", re.I)


_PEUT_ETRE = re.compile(r"@|https?\s?:|www|\.(?:fr|com|org|eu|net|info)\b", re.I)   # préfiltre : le motif complet coûte cher sur un long passage


class _Table(dict):
    """Un caractère pour un caractère : sans accent ni majuscule ; tout autre signe devient un blanc. Les positions restent celles du texte."""

    def __missing__(self, o: int) -> str:
        b = unicodedata.normalize("NFKD", chr(o))[0].lower()
        self[o] = v = b if b.isascii() and b.isalnum() else " "
        return v


_PLAT, _ARTICLE = _Table(), re.compile(r"(?:l[ae]s?\s+)?")


def plat(texte: str) -> str:
    return texte.translate(_PLAT)


class Forme(NamedTuple):
    type: str
    par: str
    graine: str            # mot littéral sans lequel la forme ne peut pas être là ; vide : toujours chercher
    motif: re.Pattern[str]
    casse: bool = False     # cherchée dans le texte lui-même, sinon dans le texte à plat
    majuscule: bool = False   # mot courant : seulement si son premier mot, article mis à part, porte sa majuscule


def _forme(type_: str, par: str, f: str, majuscule: bool = False) -> Forme:
    """Mots nus séparés par un blanc -> motif, n'importe quel signe entre les mots. `<...>` : seule cette partie est masquée (« les <communistes> »)."""
    litteral = re.sub(r"\(\?.*?\)\??|\[.*?\]\*?|[a-z ]\?|[<>]", "\0", f)
    f = f if "<" in f else f"<{f}>"
    return Forme(type_, par, max(re.findall(r"[a-z0-9]+", litteral), key=len, default=""),
                 re.compile(r"(?<![a-z0-9])(?:" + f.replace(" ", r"\s+").replace(r"\s+?", r"\s*").replace("<", "(", 1).replace(">", ")", 1) + r")(?![a-z0-9])"),
                 majuscule=majuscule)


@lru_cache(maxsize=1)
def _donnees() -> dict[str, Any]:
    return json.loads(FORMES.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def formes() -> dict[str, list[Forme]]:
    out: dict[str, list[Forme]] = {"sur": [], "faible": []}
    for x in _donnees()["formes"]:
        for f in sorted(x["formes"], key=len, reverse=True):
            out[x["degre"]].append(Forme(x["type"], x["remplace"], "", re.compile(f), True) if x.get("casse") else _forme(x["type"], x["remplace"], f))
    return out


@lru_cache(maxsize=8)
def formes_noms(noms: frozenset[str]) -> list[Forme]:
    """Noms des candidats et de leurs partis, du plus long au plus court : un nom contenu dans un autre ne le coupe pas."""
    plats, communs = {" ".join(plat(n).split()) for n in noms}, _donnees()["mots_courants"]
    return [_forme("nom", "[le candidat]", f"<{p}>(?!\\s+(?:{'|'.join(communs[p])})(?![a-z0-9]))" if communs.get(p) else p, p in communs) for p in sorted(plats, key=lambda p: (-len(p), p)) if len(p) >= 3]


def _places(f: Forme, texte: str, a_plat: str) -> list[tuple[int, int]]:
    if f.graine and f.graine not in a_plat:
        return []
    places = [m.span(m.lastindex or 0) for m in f.motif.finditer(texte if f.casse else a_plat)]
    return [(a, b) for a, b in places if texte[a + _ARTICLE.match(a_plat[a:b]).end()].isupper()] if f.majuscule else places


def _remplacer(texte: str, places: list[tuple[int, int]], par: str) -> str:
    for a, b in reversed(places):
        texte = texte[:a] + par + texte[b:]
    return texte


def _masquer(texte: str, fs: list[Forme]) -> str:
    a_plat = plat(texte)
    for f in [f for f in fs if f.graine in a_plat]:   # masquer n'ajoute que des repères entre crochets : aucune forme nouvelle n'apparaît
        places = _places(f, texte, a_plat)
        if places:
            texte = _remplacer(texte, places, f.par)
            a_plat = plat(texte)
    return texte


def masquer_texte(texte: str, noms: frozenset[str]) -> str:
    if _PEUT_ETRE.search(texte):
        texte = ADRESSE.sub(lambda x: "[adresse]" + x[0][len(x[0].rstrip(".,;:")):], texte)
    return _masquer(masquer_alias(_masquer(texte, formes_noms(noms))), formes()["sur"])


def _partout(x: Any, f: Callable[[str], str]) -> Any:
    if isinstance(x, dict):
        return {k: v if k in INTACTS else _partout(v, f) for k, v in x.items()}
    if isinstance(x, list):
        return [_partout(v, f) for v in x]
    return f(x) if isinstance(x, str) else x


def item_envoye(brut: dict[str, Any], noms: set[str]) -> dict[str, Any]:
    """Item sans masquage (contexte_2027.item avec un masque neutre) -> item prêt à partir. Répété jusqu'à ce que nettoyer ne change plus
    rien : le texte vérifié est alors exactement celui que `essai_q2_2027.etat` enverra."""
    noms_ = frozenset(noms)
    it = _partout(lecture(brut), lambda t: masquer_texte(t, noms_))
    for _ in range(5):
        suite = _partout(lecture(it), lambda t: masquer_texte(t, noms_))
        if suite == it:
            return it
        it = suite
    raise ValueError(f"Mesure {brut.get('id')} : le nettoyage et le masquage ne se stabilisent pas.")


def _textes(x: Any) -> Iterator[str]:
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in INTACTS:
                yield from _textes(v)
    elif isinstance(x, list):
        for v in x:
            yield from _textes(v)
    elif isinstance(x, str):
        yield x


def fuites(it: dict[str, Any], noms: set[str]) -> list[str]:
    """Types d'indices sûrs encore visibles (vide : rien). Jamais le texte lui-même : ces listes s'affichent."""
    fs, out = [*formes_noms(frozenset(noms)), *formes()["sur"]], set()
    for t in _textes(it):
        p = plat(t)
        out |= {f.type for f in fs if f.graine in p and _places(f, t, p)} | ({"adresse"} if _PEUT_ETRE.search(t) and ADRESSE.search(t) else set())
    return sorted(out)


def residuels(it: dict[str, Any]) -> set[str]:
    """Types d'indices laissés volontairement."""
    return {f.type for t in _textes(it) for p in [plat(t)] for f in formes()["faible"] if _places(f, t, p)}
