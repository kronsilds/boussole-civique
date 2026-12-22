"""Date affichée d'un document (export seulement, aucun appel).

L'inventaire du corpus donne à un document sans date propre celle du programme principal du candidat
(programme_corpus_2027, `published_date`). Cette date recopiée est remplacée ici par celle que porte le titre du document,
sinon par le mois de son adresse (/2026/09/, ou horodatage de mise en ligne de NationBuilder), sinon par rien : une date sans
preuve n'est pas affichée. Les pages du programme lui-même (même titre, ou adresse placée sous la sienne) gardent sa date. La base et les rattachements ne changent pas : ils entrent dans des clés de cache.
Une date peut être partielle (« 2026-10 ») : aucun jour n'est inventé. Rien n'est ajouté à un document sans date."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

MOIS = {m: i for i, noms in enumerate((
    "janvier janv", "février févr", "mars", "avril avr", "mai", "juin", "juillet juil", "août", "septembre sept",
    "octobre oct", "novembre nov", "décembre déc"), 1) for m in noms.split()}
RE_MOIS = re.compile(r"(?:\b(\d{1,2})(?:er)?\s+)?\b(" + "|".join(sorted(MOIS, key=len, reverse=True)) + r")\.?\s+(20[12]\d)\b", re.I)
RE_ELECTIONS_2024 = re.compile(r"(?:européennes|législatives) (?:de )?2024|Front populaire \(2024", re.I)
RE_ADRESSE = re.compile(r"/(20[12]\d)/(0[1-9]|1[0-2])/")
RE_HORODATAGE = re.compile(r"nationbuilder\.com/.*/original/(\d{10})/")


def du_titre(titre: str | None) -> str:
    m = RE_MOIS.search(titre or "")
    if m:
        return f"{m[3]}-{MOIS[m[2].lower()]:02d}" + (f"-{int(m[1]):02d}" if m[1] else "")
    return "2024-06" if RE_ELECTIONS_2024.search(titre or "") else ""


def de_l_adresse(url: str | None) -> str:
    m = RE_ADRESSE.search(url or "")
    if m:
        return f"{m[1]}-{m[2]}"
    m = RE_HORODATAGE.search(url or "")
    return datetime.fromtimestamp(int(m[1]), timezone.utc).strftime("%Y-%m") if m else ""


def sans_ancre(url: str | None) -> str:
    return (url or "").split("#")[0]


def corriger(date: str | None, titre: str | None, url: str | None, programme: dict[str, Any] | None) -> str | None:
    """`programme` : `program` du candidat dans le registre. Le programme principal garde la date du registre."""
    programme = programme or {}
    if not date or (url and sans_ancre(url) == sans_ancre(programme.get("main_url"))):
        return date
    vue = du_titre(titre)
    if date == programme.get("published_date"):
        if vue:
            return vue   # date recopiee : meme quand le mois concorde, son jour est celui d'un autre document
        vue = de_l_adresse(url)
        racine = sans_ancre(programme.get("main_url")).rstrip("/") + "/"
        if not vue and titre != programme.get("title") and not (len(racine) > 1 and sans_ancre(url).startswith(racine)):
            return None   # recopiee, sans rien qui la confirme
    # date deja compatible (le jour en plus, ou le mois seul) : gardee
    return vue if vue and not date.startswith(vue) else date


def corriger_export(export: dict[str, Any], registre: dict[str, Any] | None, titres: dict[str, str] | None = None) -> None:
    """Dates des propositions et des sources. `titres` : titre entier par adresse, celui d'une ligne etant coupe."""
    programmes = {str(c.get("id")): c.get("program") or {} for c in (registre or {}).get("candidates", [])}
    for r in export.get("proposals", []):
        titre = (titres or {}).get(sans_ancre(r.get("url"))) or r.get("src")
        r["date"] = corriger(r.get("date"), titre, r.get("url"), programmes.get(str(r.get("c"))))
    for s in export.get("sources", []):
        s["date"] = corriger(s.get("date"), s.get("titre"), s.get("url"), programmes.get(str(s.get("c"))))
