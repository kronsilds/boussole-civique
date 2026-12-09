"""Point du programme autour d'une citation (aucun appel, aucune dependance du projet).

Une proposition est une phrase isolee d'un point plus large (« 5. Rendre obligatoire... Appliquer des sanctions...
Etendre l'obligation... ») : titre, resume et citation, lus seuls, perdent l'intention du point. `point` rend le texte
du point qui entoure la citation : de son numero (ou puce, ou saut de ligne) au suivant. Affichage seulement : rien
de ce module n'entre dans la notation, les cles de cache ni les uid.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

AVANT_MAX = 700          # caracteres gardes avant la citation (point tres long : on coupe au debut d'une phrase)
AVANT_MAX_SANS_REPERE = 400   # sans numero ni puce : plus prudent, le debut du point est inconnu
APRES_MAX = 300
FENETRE = 1200           # meme fenetre que le passage des lecteurs (contexte_2027.FENETRE)

MAJUSCULE = "A-ZÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ«\"“("
# « 5. », « 12) », « Proposition 3 », « Mesure 7 : » ; un nombre de plus de trois chiffres (annee) n'en est pas un.
MARQUEUR = re.compile(r"(?:(?<=\s)|^)(?:\d{1,3}\s?[.)]|(?:Proposition|Mesure|Priorité|Engagement)\s+\d{1,3}\s*[.:)]?)"
                      r"\s+(?=[" + MAJUSCULE + r"])")
PUCE = re.compile(r"\n|[•▪■◦●]")
FIN_PHRASE = re.compile(r"[.!?;:]\s+(?=[" + MAJUSCULE + r"])")


def _lettres(texte: str) -> int:
    return len(re.sub(r"[\d\W_]+", "", texte))


def _debut_phrase(texte: str, maximum: int) -> tuple[str, bool]:
    """Les `maximum` derniers caracteres, coupes au debut d'une phrase ; vrai si le texte a ete coupe."""
    if len(texte) <= maximum:
        return texte, False
    reste = texte[-maximum:]
    m = FIN_PHRASE.search(reste, 0, maximum // 2)
    return (reste[m.end():] if m else reste), True


def _fin_phrase(texte: str, maximum: int) -> tuple[str, bool]:
    """Les `maximum` premiers caracteres, coupes a la fin d'une phrase ; vide s'il n'y en a pas."""
    if len(texte) <= maximum:
        return texte, False
    morceau = texte[:maximum]
    fins = [m.start() + 1 for m in FIN_PHRASE.finditer(morceau)]
    return (morceau[:fins[-1]] if fins else ""), True


def point(texte: str, citation: str, avant_max: int = AVANT_MAX, apres_max: int = APRES_MAX) -> dict[str, str] | None:
    """{"avant", "apres", "repere"} : le point qui contient `citation` dans `texte`, sans la citation ; None si on ne le
    sait pas ou s'il se reduit a la citation. Un « … » en tete ou en queue dit que le point continue au-dela.
    `repere` : vrai si le debut du point est connu (numero, puce, saut de ligne, ou citation qui commence en milieu de
    phrase) ; faux, ce sont seulement les phrases voisines, dont rien ne dit qu'elles sont du meme point."""
    if not texte or not citation:
        return None
    debut = -1
    for n in (60, 40, 25):
        debut = texte.find(citation[:n])
        if debut >= 0:
            break
    if debut < 0:
        return None
    fin = min(len(texte), debut + len(citation))
    zone = texte[:debut]
    # le numero colle a la citation (« 2. Supprimer... ») n'est reconnu qu'avec la majuscule qui le suit : on la compte
    bornes = [m.start() for m in MARQUEUR.finditer(texte[:debut + 1])] + [m.end() for m in PUCE.finditer(zone)]
    repere = bool(bornes)
    if bornes:
        avant, coupe = _debut_phrase(zone[max(bornes):].strip(), avant_max)
    else:   # point sans numero ni puce (prose, page web) : son debut n'est pas connu
        avant, coupe = _debut_phrase(zone.strip(), AVANT_MAX_SANS_REPERE)
        coupe = coupe or len(zone) >= FENETRE
        if citation[:1].islower():   # fragment de phrase : le debut de la phrase en fait partie
            fins = list(FIN_PHRASE.finditer(avant))
            avant, repere = (avant[fins[-1].end():] if fins else avant), True
    if _lettres(avant) < 3:   # la citation ouvre le point : rien avant
        avant, coupe = "", False
    suite = texte[fin:]
    bornes = [m.start() for m in MARQUEUR.finditer(suite)] + [m.start() for m in PUCE.finditer(suite)]
    if bornes:
        apres, plus = _fin_phrase(suite[:min(bornes)].strip(), apres_max)
    else:
        apres, plus = _fin_phrase(suite.strip(), apres_max)
        plus = plus or bool(apres)   # pas de limite vue : le point peut continuer
    apres = apres.strip()
    if not avant and not apres:
        return None
    return {"avant": ("… " if coupe and avant else "") + avant, "apres": apres + (" …" if plus and apres else ""),
            "repere": repere}


@lru_cache(maxsize=6)
def _segments(chemin: str) -> tuple[dict[str, Any], ...]:
    return tuple(json.loads(Path(chemin).read_text(encoding="utf-8"))["segments"])


def point_de_mesure(m: dict[str, Any], textes: Path, avant_max: int = AVANT_MAX,
                    apres_max: int = APRES_MAX) -> dict[str, str] | None:
    """Point de la premiere source d'une mesure de la base, lu dans le texte collecte (`corpus_programmes/texts`),
    avec les segments voisins comme le passage des lecteurs. Brut, jamais masque : l'export public masque a l'affichage."""
    src = (m["versions"][-1].get("sources") or [{}])[0] or {}
    f = textes / f"{src.get('content_hash')}.json"
    citation = src.get("quote") or ""
    if not citation or not f.exists():
        return None
    segs = _segments(str(f))
    i = next((n for n, s in enumerate(segs) if s["id"] == src.get("segment_id")), None)
    if i is None:
        return None
    avant = "\n".join(s["text"] for s in segs[max(0, i - 1):i])
    bloc = avant + "\n" + segs[i]["text"] + "\n" + "\n".join(s["text"] for s in segs[i + 1:i + 2])
    pos = segs[i]["text"].find(citation[:60])
    pos = pos if pos >= 0 else int(src.get("start") or 0)
    place = len(avant) + 1 + pos
    # meme fenetre que le passage : on ne cherche pas le debut du point plus loin que ce que lisent les lecteurs
    debut = max(0, place - FENETRE)
    return point(bloc[debut:place + len(citation) + FENETRE], citation, avant_max, apres_max)
