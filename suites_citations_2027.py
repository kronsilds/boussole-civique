"""Phrases coupees par un changement de page (aucun appel ; affichage seulement).

Le texte d'un PDF est range page par page, et une citation doit tenir dans une page : quand la phrase continue sur la page
suivante, la citation s'arrete au bas de la feuille (« ... independante, placee sous »), et le pied de page s'intercale
avant la suite. Ce script retrouve la fin de la phrase page suivante, ou son debut page precedente, sans les en-tetes ni
les pieds de page. Les suites vont dans donnees/suites_citations_2027.json (versionne, a relire avant de le valider :
une suite fausse preterait a un candidat des mots qu'il n'a pas ecrits). L'export les joint a la fiche, a part :
`qs` = [suite, page], `qd` = [debut, page]. La citation, la base, le corpus et les cles de cache ne changent pas.

    python suites_citations_2027.py             # controle et rapport dans runs/ (gratuit, rien d'autre n'est ecrit)
    python suites_citations_2027.py --ecrire    # enregistre les suites, lues par le prochain export

Une suite n'est proposee que si la page s'arrete sans ponctuation et que la suivante reprend en minuscule (ou apres un mot
qui ne peut pas finir une phrase). Deux listes du meme fichier s'ecrivent a la main et sont gardees par --ecrire : `refus`
(contenu, segment, citation, motif) pour une suite fausse, `ajouts` (contenu, segment, citation, fin ou debut) pour une
suite que la regle ne voit pas.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import pages_visibles_2027 as PV
from pagination_2027 import ligne
from texte_lecture_2027 import graphies, nettoyer, original

FICHIER = "suites_citations_2027.json"
FORMAT = 1
RESTE_MAX = 40       # entre la citation et le bord de la page : au-dela, c'est l'extraction qui a choisi de s'arreter la
LONGUEUR_MAX = 400   # phrase plus longue que cela sur l'autre page : la fin n'est pas reconnue, rien n'est propose
REPETE = 3           # pages qui commencent (ou finissent) par les memes mots : en-tete ou pied de page
BANDEAU_MAX = 30     # mots d'un en-tete, parfois ecrit deux fois par le PDF
BANDEAU_MIN = 10     # lettres d'un en-tete : « 1.3 Pour » revient aussi sur plusieurs pages, et ouvre un titre
PUCES = "•▪■●◦→µÆ\ufffd>"
DOUBLE = re.compile(r"\s(\S.{8,80}\S)\s\1$")   # titre de section ecrit deux fois au bas de la page
# « notre UNE SOCIETE DES LIENS », « 20 21 1 UNE SOCIETE » : un titre ou des numeros de page, pas une suite
TITRE = re.compile(r"\S+\s+[A-ZÀÂÉÈÊÎÔÛÇ’' ]{6,}|\d{1,3}\s+\d{1,3}\s")
FIN_PHRASE = re.compile(r"[.!?;…](?=[\s»”\"]|$)|[" + PUCES + r"]")
# « 2. Renover », « 14 Favoriser » : le point suivant d'une liste numerotee
NUMERO = re.compile(r"\s(?=\d{1,3}[.)]?\s+[A-ZÀÂÉÈÊÎÔÛÇ])")
# Un mot qui en appelle un autre : la page suivante continue la phrase meme si elle commence par une majuscule ou un nombre
LIANTS = frozenset("à au aux avec ce ces cette chez dans de des dont du en entre et la le les leur leurs ou où par pour que qui sans "
                   "ses son sa sous sur un une vers notre nos votre vos".split())
# Mots qui reprennent une phrase, en plus des precedents et des elisions (d', l', s', n', qu')
REPRISES = frozenset("afin ainsi car comme d donc dès l lors lorsque mais n ni puis qu quand s si tout toute toutes tous".split())


def _mots(t: str) -> list[str]:
    return re.sub(r"\d+", "#", t).split()


def _repetes(pages: list[list[str]], bas: bool = False) -> Counter:
    return Counter(tuple(m[-n:] if bas else m[:n]) for m in pages for n in range(2, min(BANDEAU_MAX, len(m)) + 1))


class Document:
    """Pages d'un PDF sans leurs en-tetes ni leurs pieds de page."""

    def __init__(self, segments: list[dict[str, Any]]):
        self.segments = segments
        self.rang = {s["id"]: i for i, s in enumerate(segments)}
        pages = [ligne(s["text"]) for s in segments]
        self.hauts, self.bas = _repetes([_mots(t) for t in pages]), _repetes([_mots(t) for t in pages], bas=True)
        # ni le premier mot d'une page ni la fin d'un mot coupe : ce sont justement ceux dont on doute
        self.vocabulaire = {m.lower() for t in pages for m in re.findall(r"(?<=[^-‐\w] )(?<![-‐] )[^\W\d_]+|(?<=\w )[^\W\d_]+", t)}

    def debut(self, i: int) -> str:
        """Texte de la page a partir de son premier mot, apres l'en-tete. Une page qui reprend en minuscule n'en a pas."""
        t, folio = ligne(self.segments[i]["text"]).strip(), str(self.segments[i].get("page"))
        if t[:1].islower():
            return t
        mots = _mots(t)
        n = next((n for n in range(min(BANDEAU_MAX, len(mots) - 1), 1, -1) if self.hauts[tuple(mots[:n])] >= REPETE), 0)
        if sum(c.isalpha() for m in mots[:n] for c in m) >= BANDEAU_MIN:
            t = t.split(None, n)[n]
        return t.removeprefix(folio + " ")

    def fin(self, i: int) -> str:
        """Texte de la page jusqu'a son dernier mot, avant le pied de page."""
        t, folio = ligne(self.segments[i]["text"]).strip(), str(self.segments[i].get("page"))
        mots = _mots(t)
        n = next((n for n in range(min(BANDEAU_MAX, len(mots) - 1), 1, -1) if self.bas[tuple(mots[-n:])] >= REPETE), 0)
        if sum(c.isalpha() for m in mots[len(mots) - n:] for c in m) >= BANDEAU_MIN:
            t = t.rsplit(None, n)[0]
        return DOUBLE.sub("", t).removesuffix(" " + folio)

    def connu(self, mot: str) -> bool:
        """Un vrai mot, pas la moitie d'un mot coupe (« sions », « te ») : il revient ailleurs dans le document."""
        return mot.lower() in graphies() or mot.lower() in self.vocabulaire


def partager_vocabulaire(docs: Any) -> None:
    """Un mot lu dans deux autres documents est connu aussi."""
    compte = Counter(m for d in docs for m in d.vocabulaire)
    communs = {m for m, n in compte.items() if n >= 2}
    for d in docs:
        d.vocabulaire |= communs


def continue_(avant: str, apres: str, connu: Any = lambda mot: mot.lower() in graphies()) -> bool:
    """La phrase qui finit `avant` se poursuit-elle au debut d'`apres` ?"""
    avant, apres = avant.rstrip(), apres.lstrip()
    if not avant or not apres or TITRE.match(apres) or not (avant[-1].isalpha() or avant[-1] in ",-‐’'"):
        return False
    premier = re.match(r"[^\W\d_]+", apres)
    if avant[-1] in "-‐" and premier:   # mot coupe : seulement s'il redonne un mot connu
        gauche = re.search(r"[^\W\d_]+(?=[-‐]$)", avant)
        return bool(gauche) and (gauche[0] + premier[0]).lower() in graphies()
    dernier = re.split(r"[\s’']", avant.rstrip("’'"))[-1].lower()
    if avant[-1] in "’'" or dernier in LIANTS:
        return apres[0].isalnum()
    return bool(premier) and apres[0].islower() and (premier[0] in LIANTS or premier[0] in REPRISES or connu(premier[0]))


def fin_de_phrase(t: str) -> str | None:
    """Jusqu'a la fin de la phrase (comprise) ou la puce suivante ; None si elle n'est pas reconnue."""
    zone = t[:LONGUEUR_MAX]
    fins = [m.start() if m[0] in PUCES else m.end() for m in [FIN_PHRASE.search(zone)] if m] + \
           [m.start() for m in [NUMERO.search(zone)] if m]
    if fins:
        return zone[:min(fins)].strip() or None
    return t.strip() if len(t) <= LONGUEUR_MAX else None


def debut_de_phrase(t: str) -> str | None:
    zone = t[-LONGUEUR_MAX:]
    debuts = [m.end() for m in FIN_PHRASE.finditer(zone)] + [m.end() for m in NUMERO.finditer(zone)]
    if debuts:
        return zone[max(debuts):].strip(" »”\"") or None
    return t.strip() if len(t) <= LONGUEUR_MAX else None


def _suite(reste: str, apres: str) -> str | None:
    fin = fin_de_phrase(apres)
    return nettoyer(f"{reste}\n{fin}".strip()).replace("\n", " ") if fin else None


def _tete(avant: str, reste: str) -> str | None:
    debut = debut_de_phrase(avant)
    return nettoyer(f"{debut}\n{reste}".strip()).replace("\n", " ") if debut else None


def chercher(doc: Document, segment: str, citation: str) -> dict[str, Any]:
    """{"fin": {"texte", "page"}, "debut": {...}} : ce qui manque a la citation sur les pages voisines ; {} sinon."""
    i = doc.rang.get(segment)
    if i is None or not citation:
        return {}
    segs, trouve = doc.segments, {}
    page = segs[i].get("page")
    if page is None:
        return {}
    if i + 1 < len(segs) and segs[i + 1].get("page") == page + 1:
        t = doc.fin(i)
        a = t.rfind(citation)
        reste = t[a + len(citation):] if a >= 0 else None
        # une citation coupee sur un tiret ne se raccorde pas sans changer son dernier mot
        if reste is not None and len(reste.strip()) <= RESTE_MAX and not FIN_PHRASE.search(citation[-1:] + reste) \
                and not (not reste.strip() and citation[-1] in "-‐") and continue_(t, doc.debut(i + 1), doc.connu):
            texte = _suite(reste.strip(), doc.debut(i + 1))
            if texte:
                trouve["fin"] = {"texte": texte, "page": page + 1}
    if i and segs[i - 1].get("page") == page - 1 and citation[0].islower():
        t = doc.debut(i)
        a = t.find(citation)
        reste = t[:a] if a >= 0 else None
        avant = doc.fin(i - 1)
        if reste is not None and len(reste.strip()) <= RESTE_MAX and not FIN_PHRASE.search(reste) \
                and not (not reste.strip() and avant[-1:] in "-‐") and continue_(avant, t, doc.connu):
            texte = _tete(avant, reste.strip())
            if texte:
                trouve["debut"] = {"texte": texte, "page": page - 1}
    return trouve


def dans_passage(passage: Any, citation: Any) -> str | None:
    """Fin de la phrase lue dans le passage d'une page de relecture, ou les pages sont separees par un saut de ligne.
    Seulement si un pied de page connu a ete retire a cet endroit : sinon rien ne dit que c'est un changement de page."""
    if not isinstance(passage, str) or not isinstance(citation, str) or not citation:
        return None
    lignes = passage.split("\n")
    for t, suivante in zip(lignes, lignes[1:]):
        net = ligne(t).rstrip()
        a = net.rfind(citation)
        if a >= 0 and net != t.rstrip():
            reste, apres = net[a + len(citation):], ligne(suivante)
            if len(reste.strip()) <= RESTE_MAX and not FIN_PHRASE.search(citation[-1] + reste) and citation[-1] not in "-‐" \
                    and continue_(net, apres):
                return _suite(reste.strip(), apres)
    return None


# --- Fichier et export ----------------------------------------------------------------------------------------------

def lire(donnees: Path) -> dict[str, Any]:
    fichier = donnees / FICHIER
    if not fichier.exists():
        return {"documents": {}}
    brut = json.loads(fichier.read_text(encoding="utf-8"))
    if brut.get("format") != FORMAT:
        raise ValueError(f"{FICHIER} : format inconnu.")
    return brut


def charger(donnees: Path) -> dict[tuple[str, str, str], dict[str, Any]]:
    """(contenu du PDF, segment, citation) -> suites. Vide sans fichier : l'export ne change pas."""
    brut = lire(donnees)
    return {**{(h, x["segment"], x["citation"]): x for h, d in brut["documents"].items() for x in d.get("suites") or []},
            **{_cle(x): x for x in brut.get("ajouts") or []}}


def _cle(x: dict[str, Any]) -> tuple[str, str, str]:
    return x["contenu"], x["segment"], x["citation"]


def completer_export(export: dict[str, Any], base: dict[str, Any], donnees: Path) -> int:
    """Joint a chaque fiche la fin ou le debut de sa phrase. Une ligne gardee d'un export precedent est refaite."""
    suites, n = charger(donnees), 0
    mesures = {m["uid"]: m for m in base["mesures"]}
    for row in export["proposals"]:
        row.pop("qs", None)
        row.pop("qd", None)
        if not suites or not row.get("page") or row["id"] not in mesures or row.get("tb"):
            continue
        x = next((suites[k] for s in PV.sources_de(mesures[row["id"]]) if s.get("quote") == original(row, "quote")
                  for k in [(s.get("content_hash"), s.get("segment_id"), PV.signature(s["quote"]))]
                  if k in suites and s.get("page") == row["page"]), None)
        if x:
            n += 1
            for cle, champ in (("qd", "debut"), ("qs", "fin")):
                if champ in x:
                    row[cle] = [x[champ]["texte"], x[champ]["page"]]
    return n


# --- Controle de la base --------------------------------------------------------------------------------------------

def _par_document(base: dict[str, Any]) -> dict[str, dict[tuple[str, str], str]]:
    """Citations de PDF des mesures publiables : contenu -> (segment, empreinte) -> texte cite."""
    par: dict[str, dict[tuple[str, str], str]] = {}
    for m in base["mesures"]:
        if m["statut"] not in ("rejetee", "remplacee"):
            for s in PV.sources_de(m):
                if s.get("page") and s.get("quote") and s.get("content_hash") and s.get("segment_id"):
                    par.setdefault(s["content_hash"], {})[(s["segment_id"], PV.signature(s["quote"]))] = s["quote"]
    return par


def _lues(citations: Any) -> str:
    return hashlib.sha256(json.dumps(sorted(citations)).encode("ascii")).hexdigest()[:16]


def controler(base: dict[str, Any], textes: Path, refus: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Suites de toutes les citations de PDF des mesures publiables, sans celles qu'une personne a refusees."""
    par = _par_document(base)
    non, documents = {_cle(x) for x in refus}, {}
    docs = {h: Document(json.loads((textes / f"{h}.json").read_text(encoding="utf-8"))["segments"])
            for h in sorted(par) if (textes / f"{h}.json").exists()}
    partager_vocabulaire(docs.values())
    for h, doc in docs.items():
        liste = [{"segment": seg, "citation": sig, "extrait": q[-60:] if "fin" in x else q[:60], **x}
                 for (seg, sig), q in sorted(par[h].items()) if (h, seg, sig) not in non for x in [chercher(doc, seg, q)] if x]
        documents[h] = {"lues": _lues(par[h]), **({"suites": liste} if liste else {})}
    return documents


def a_controler(base: dict[str, Any], donnees: Path) -> int:
    """PDF jamais controles, ou dont les citations ont change depuis (lecture de la base seule)."""
    connus = lire(donnees)["documents"]
    return sum((connus.get(h) or {}).get("lues") != _lues(citations) for h, citations in _par_document(base).items())


def nombre(documents: dict[str, dict[str, Any]]) -> int:
    return sum(len(d.get("suites") or []) for d in documents.values())


def rapport(documents: dict[str, dict[str, Any]], base: dict[str, Any]) -> str:
    fiches: dict[tuple[str, str, str], list[str]] = {}
    for m in base["mesures"]:
        for s in PV.sources_de(m):
            fiches.setdefault((s.get("content_hash"), s.get("segment_id"), PV.signature(s.get("quote"))), []).append(m["uid"])
    lignes = ["# Phrases coupées par un changement de page", "",
              f"{nombre(documents)} citations à compléter, dans {sum('suites' in d for d in documents.values())} PDF sur {len(documents)}.", "",
              "| Fiche | Début retrouvé | Extrait | Fin retrouvée |", "| --- | --- | --- | --- |"]
    for h, doc in documents.items():
        for x in doc.get("suites") or []:
            d, f = ((f"(p. {x[c]['page']}) {x[c]['texte']}" if c in x else "") for c in ("debut", "fin"))
            uids = ", ".join(sorted(set(fiches.get((h, x["segment"], x["citation"]), []))))
            lignes.append(f"| {uids} | " + " | ".join(z.replace("|", "/").replace("\n", " ") for z in (d, x["extrait"], f)) + " |")
    return "\n".join(lignes) + "\n"


def main(argv: list[str] | None = None) -> int:
    import base_2027 as B
    from boussole_2027 import charger_base, chemins
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--ecrire", action="store_true", help=f"enregistrer donnees/{FICHIER} (defaut : rapport seul)")
    args = ap.parse_args(argv)
    c = chemins(args)
    base, avant = charger_base(c), lire(c["donnees"])
    refus = avant.get("refus") or []
    documents = controler(base, c["corpus"] / "texts", refus)
    sortie = c["runs"] / f"suites_citations_{datetime.now():%Y-%m-%d}.md"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(rapport(documents, base), encoding="utf-8")
    print(f"{nombre(documents)} citations a completer, {len(refus)} refusee(s). Detail : {sortie}")
    if not args.ecrire:
        print(f"Rapport seul (--ecrire pour enregistrer donnees/{FICHIER}).")
        return 0
    B.ecrire_json(c["donnees"] / FICHIER, {
        "format": FORMAT, "note": "Ecrit par suites_citations_2027.py --ecrire, sauf `refus` et `ajouts` (ecrits a la main, gardes) ; lu "
                                  "a l'export seulement. `citation` : empreinte du texte cite.",
        **{k: avant[k] for k in ("refus", "ajouts") if avant.get(k)}, "documents": documents})
    print("Suites enregistrees : relire les nouvelles, puis python boussole_2027.py mise-a-jour (gratuit)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
