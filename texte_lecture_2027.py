"""Présentation des extraits. Les preuves, les offsets et les clés de lecture restent sur le texte source."""
from functools import lru_cache
from pathlib import Path
import re
from pagination_2027 import sans_pagination

# Une seule fin de ligne, jamais un changement de paragraphe, un nombre ou un tiret de liste.
_MOT = r"[a-zà-öø-ÿœæ]+"
COUPURE = re.compile(rf"\b({_MOT})(?:[-‐][ \t\u00a0\u202f]*\r?\n[ \t]*|[-‐][ \t\u00a0\u202f]+|\xad[ \t]*(?:\r?\n[ \t]*)?)({_MOT})\b", re.I)
_LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st",
                            "\ufeff": "", "\u200b": "", "\u2060": ""})


@lru_cache(maxsize=1)
def graphies():
    return frozenset(Path(__file__).with_name("donnees").joinpath("graphies_lecture_2027.txt")
                     .read_text(encoding="utf-8").split())


def raccorder(m):
    gauche, droite = m.groups()
    compose = gauche + "-" + droite
    if compose.lower() in graphies():
        return compose
    mot = gauche + droite
    if mot.lower() in graphies():
        return mot
    return m[0]


def nettoyer(texte):
    """Ne pas deviner un raccord inconnu, ni supprimer les traits d'union déjà en place."""
    if not isinstance(texte, str) or not texte:
        return texte
    return typographie(sans_pagination(texte))


def typographie(texte):
    if not texte.isascii():
        texte = texte.translate(_LIGATURES).replace("-\xad", "-")
        texte = re.sub(r"·e-[ \t]+soignant·e\b", "·e-soignant·e", texte)
    if any(c in texte for c in ("-", "‐", "\xad")):
        while True:
            suite = COUPURE.sub(raccorder, texte)
            if texte == suite:
                break
            texte = suite
    return texte


def lecture(obj):
    """Copie des seuls champs rédactionnels, juste avant envoi. Les identifiants restent opaques."""
    if isinstance(obj, list):
        return [lecture(v) for v in obj]
    if not isinstance(obj, dict):
        return obj
    resultat = dict(obj)
    for k in ("title", "titre", "description", "quote", "passage", "texte", "text", "heading", "context", "citation"):
        if k in obj:
            resultat[k] = nettoyer(obj[k])
    for k in ("existante", "nouvelle", "segments"):
        if k in obj:
            resultat[k] = lecture(obj[k])
    if isinstance(obj.get("point"), dict):
        resultat["point"] = {k: nettoyer(v) if k in ("avant", "apres") else v
                             for k, v in obj["point"].items()}
    if isinstance(obj.get("lexique"), dict):
        resultat["lexique"] = {k: [nettoyer(x) for x in v] if isinstance(v, list) else nettoyer(v)
                               for k, v in obj["lexique"].items()}
    return resultat


def presenter(row):
    """L'export reste exploitable par les lecteurs existants. Seuls les champs modifiés sont doublés."""
    for k in ("title", "quote", "desc", "cx"):
        avant = row.get(k)
        apres = nettoyer(avant)
        if avant != apres:
            row.setdefault("original", {}).setdefault(k, avant)
            row[k] = apres
    if row.get("ctx"):
        ctx = [nettoyer(t) for t in row["ctx"]]
        if ctx != row["ctx"]:
            row.setdefault("original", {}).setdefault("ctx", row["ctx"])
            row["ctx"] = ctx
    return row


def original(row, k):
    """Une modification éditoriale réelle doit toujours invalider les réponses liées à l'ancien texte."""
    brut = (row.get("original") or {}).get(k)
    return brut if isinstance(brut, str) and nettoyer(brut) == row.get(k) else row.get(k)
