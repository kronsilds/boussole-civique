"""Repères des pages PDF. Reconstruire hors ligne avec python pagination_2027.py depuis le projet."""
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

RACINE = Path(__file__).resolve().parent
INDEX = RACINE / "donnees/reperes_pagination_2027.json"
TAILLE = 40
# Bandeaux récurrents vérifiés. Ne pas étendre aux titres des sections qui suivent.
BANDEAUX = (
    "Produire plus", "Réarmer notre agriculture", "Une politique pour toutes les familles de France",
    "Loger les Français · Mieux et moins cher !", "L’IA au service des Français",
    "Notre électricité décarbonée, bon marché, pour tous les Français",
    "Sortie de crise : le plan des Écologistes", "Nouveau Front Populaire Contrat de législature",
    "Plan d’investissement productif BTP/LOGEMENT 01", "Plan d’investissement productif AUTOMOBILE 02",
)
AVANT_NUMERO = (
    "la-convention.fr BERNARD CAZENEUVE", "Discours de Gabriel Attal Reims / 17 septembre 2026",
    "Plan Clim’ I Présentation du dispositif", "//////// La France entreprend - Projet de Marine Le Pen",
)
CAHIER = "Les cahiersthématiquesdes Joursheureux"
TITRES = ("MOBILITÉ", "LOGEMENT", "PAIX & DÉFENSE NATIONALE", "SÉCURITÉ SOCIALE", "HANDICAP", "ESS")
DOUBLES = tuple(f"{CAHIER} {CAHIER}{t} {t}" for t in TITRES)
ENTETE = re.compile(r"(?:(?:\d{1,3} ~ ){0,2}(?:" + "|".join(map(re.escape, DOUBLES)) + r") *)+")
PIED = re.compile(r"CommunisteS spécial 40 e Congrès à Lille \(volume 2\) / \(1095\) • 15 juillet 2026p\. (\d+) 40e CONGRÈS$")


def signature(s):
    return hashlib.sha256(s.encode()).hexdigest()[:24]


def construire(pages):
    """Couple chaque folio à son bord de page exact. Un chiffre isolé ne constitue jamais une preuve."""
    index = {"debut": {}, "fin": {}}
    for segments in pages:
        candidats = []
        for s in segments:
            n, t = str(s["page"]), s["text"]
            if len(t) < TAILLE:
                continue
            if t.startswith(n + " "):
                candidats.append(("debut", t, len(n) + 1, "numéro"))
                for b in BANDEAUX:
                    if t.startswith(n + " " + b + " "):
                        candidats.append(("debut", t, len(n) + len(b) + 2, b))
            for b in AVANT_NUMERO:
                if t.startswith(b + " " + n + " "):
                    candidats.append(("debut", t, len(b) + len(n) + 2, b))
            if t.endswith(" " + n):
                candidats.append(("fin", t, len(n) + 1, "numéro"))
            m = PIED.search(t)
            if m and m[1] == n:
                candidats.append(("fin", t, len(t) - m.start(), "congrès"))
        frequences = Counter((c, genre) for c, _, _, genre in candidats)
        for cote, t, longueur, genre in candidats:
            if frequences[cote, genre] < 4:
                continue
            if genre == "numéro" and frequences[cote, genre] < len(segments) * .45:
                continue
            bord = t[:TAILLE] if cote == "debut" else t[-TAILLE:]
            # Si le bandeau dépasse le repère, vérifier également le bandeau entier à la lecture.
            index[cote][signature(bord)] = t[:longueur] if cote == "debut" else t[-longueur:]
            if cote == "debut":
                for nom, masque in (("BERNARD CAZENEUVE", "[le candidat]"), ("Gabriel Attal", "[le candidat]"),
                                    ("Nouveau Front Populaire", "[parti]")):
                    if nom in t[:longueur]:
                        variante = t.replace(nom, masque)
                        index[cote][signature(variante[:TAILLE])] = t[:longueur].replace(nom, masque)
    return index


@lru_cache(maxsize=1)
def reperes():
    return json.loads(INDEX.read_text(encoding="utf-8"))


def ligne(t):
    if len(t) >= TAILLE:
        debut = reperes()["debut"].get(signature(t[:TAILLE]))
        fin = reperes()["fin"].get(signature(t[-TAILLE:]))
        if debut and t.startswith(debut):
            t = t[len(debut):]
        if fin and t.endswith(fin):
            t = t[:-len(fin)].rstrip(" ")
    # En-tête doublé parfois collé au dernier mot de la page, parfois tronqué par la fenêtre de lecture.
    if "Joursheureux" in t:
        if t.startswith("~ ") and ENTETE.match(t, 2):
            t = t[2:]
        if t.startswith("… "):
            for d in DOUBLES:
                i = t.find("Joursheureux", 2)
                for j in (d.find("Joursheureux"), d.rfind("Joursheureux")):
                    fragment = d[j-i+2:] if j >= i-2 else ""
                    if fragment and t.startswith(fragment, 2):
                        return "… " + ENTETE.sub("", t[len(fragment)+2:].lstrip())
        t = ENTETE.sub("", t)
    return t


def sans_pagination(texte):
    if not texte or not ("Joursheureux" in texte or any(c.isdigit() for c in texte)):
        return texte
    return "\n".join(ligne(t) for t in texte.split("\n"))


if __name__ == "__main__":
    def documents():
        for p in sorted((RACINE / "corpus_programmes/texts").glob("*.json")):
            yield [s for s in json.loads(p.read_text(encoding="utf-8"))["segments"] if s.get("page") and s.get("text")]
    index = construire(documents())
    if not any(index.values()):
        raise SystemExit("Pas de pages vérifiables. Index conservé.")
    INDEX.write_text(json.dumps(index, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
