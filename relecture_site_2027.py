"""Seconde lecture humaine sur le site public : les 30 fiches de `--tirage double`, un lien personnel par volontaire.

  python .\\relecture_site_2027.py preparer [--liens 40]   # page, fiches et liens ; complete les liens sans changer les anciens
  python .\\relecture_site_2027.py liens [--complets]      # avancement de chaque volontaire (apres synchroniser.ps1)
  python .\\relecture_site_2027.py fermer                  # la page remercie et n'accepte plus rien (« preparer » rouvre)

Pourquoi : la page publiee sur claude.ai demande un compte, et une personne exterieure n'y enregistre ses reponses que si
elle peut aussi modifier la page. Ici, ni compte ni fichier a envoyer.

- **Lien** : `https://<site>/relecture#<jeton>`. Le jeton (128 bits) est dans le fragment : il n'est ni dans l'adresse
  demandee au serveur, ni transmis a un autre site ; la page l'envoie dans l'en-tete `X-Relecture`. Le serveur ne connait que
  son empreinte SHA-256. Les liens restent sur le PC (`donnees/relecture_liens_2027.json`, ignore par git).
- **A l'aveugle** : sans lien valide, le serveur ne donne aucune fiche ; avec un lien, les fiches et les seules reponses de ce
  volontaire. Les fiches s'appellent f01 a f30 : l'identifiant d'une mesure contient le nom du candidat. La correspondance
  reste sur le PC (`runs/relecture_q2_2027/double/site.json`).
- **Reponses** : un fichier par volontaire, `donnees/relectures/v07.json`, une entree par fiche (la derniere enregistree).
  Ni nom, ni adresse, ni adresse IP. `deploiement/synchroniser.ps1` les rapporte dans `double/lectures/`, dans ce seul sens.
  `lire_lectures` les rend par identifiant de mesure. Elles n'entrent jamais dans le bilan du tirage au hasard.

La partie serveur n'utilise que la bibliotheque standard et contributions_2027 (elle part dans le paquet de mise en ligne).
Aucun appel payant ; la preparation ne fait aucun acces au reseau.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any

import contributions_2027 as CT

PAGE_SITE = "web/relecture_2027.html"                  # publiee a /relecture
FICHES = "donnees/relecture_2027.json"                 # lu par le serveur, jamais publie tel quel
LECTURES = "donnees/relectures"                        # sur le serveur : un fichier par volontaire
LIENS = "donnees/relecture_liens_2027.json"            # sur le PC seulement
DOUBLE = "runs/relecture_q2_2027/double"
NOMBRE_LIENS = 40
COMMENTAIRE_MAX = 1500
DEBIT = (3600, 150)                                    # (secondes, enregistrements au plus) par volontaire
DATE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z")


class LienInconnu(Exception):
    """Jeton absent ou inconnu (403)."""


class RelectureFermee(Exception):
    """Relecture terminee (410)."""


# --- Serveur -----------------------------------------------------------------------------------------------------------
def empreinte(jeton: str) -> str:
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


def valeurs_permises(donnees: dict[str, Any]) -> dict[str, set[str]]:
    """Question -> reponses acceptees (cles d'options, « je ne sais pas », « pas concernee ») ; `blocs` : blocs a cocher."""
    out: dict[str, set[str]] = {}
    for k, q in donnees["questions"].items():
        if k == "blocs":
            out[k] = {b["k"] for b in q["blocs"]}
            continue
        permises = {o[0] for o in q["options"]} | {donnees["nsp"], donnees["sans_objet"]}
        for cle in [c["k"] for c in q["classes"]] if k == "revenus" else [k]:
            out[cle] = permises
    return out


def valider(corps: dict[str, Any], fiches: set[str], permises: dict[str, set[str]]) -> dict[str, Any]:
    """Entree propre a enregistrer, ou ValueError. Rien n'est garde hors des cles connues."""
    fiche, reponses = corps.get("fiche"), corps.get("reponses")
    if not isinstance(fiche, str) or fiche not in fiches:
        raise ValueError("Fiche inconnue : rechargez la page.")
    if not isinstance(reponses, dict) or not reponses:
        raise ValueError("Aucune réponse à enregistrer.")
    for k, v in reponses.items():
        if k not in permises:
            raise ValueError("Question inconnue : rechargez la page.")
        lus = v if k == "blocs" else [v]
        if not isinstance(lus, list) or any(not isinstance(x, str) or x not in permises[k] for x in lus) or len(set(lus)) != len(lus):
            raise ValueError("Réponse inconnue : rechargez la page.")
    note = (corps.get("commentaires") or {}).get("fiche") if isinstance(corps.get("commentaires") or {}, dict) else 0
    if note is not None and not isinstance(note, str):
        raise ValueError("Commentaire invalide.")
    note = (note or "").strip()
    if len(note) > COMMENTAIRE_MAX:
        raise ValueError(f"Commentaire trop long ({COMMENTAIRE_MAX} caractères au plus).")
    date = corps.get("date")
    if not isinstance(date, str) or not DATE.fullmatch(date):
        raise ValueError("Date invalide.")
    return {"fiche": fiche, "reponses": reponses, "commentaires": {"fiche": note} if note else {}, "date": date}


class Relectures:
    """Ouverture d'un lien et enregistrement des reponses ; fiches et empreintes relues quand leur fichier change."""

    def __init__(self, racine: Path):
        self.racine = racine
        self.verrou = threading.Lock()
        self.envois: dict[str, deque[float]] = {}
        self._cache: tuple[Any, ...] | None = None

    def _charger(self) -> tuple[Any, ...]:
        f = self.racine / FICHES
        try:
            etat = f.stat()
        except FileNotFoundError:
            raise RelectureFermee("Aucune relecture n'est ouverte en ce moment.") from None
        cle = (etat.st_mtime_ns, etat.st_size)
        with self.verrou:
            if not self._cache or self._cache[0] != cle:
                d = json.loads(f.read_text(encoding="utf-8"))
                self._cache = (cle, d["ouverte"], {v["empreinte"]: v["id"] for v in d["volontaires"]}, d["donnees"],
                               {x["id"] for x in d["donnees"]["fiches"]}, valeurs_permises(d["donnees"]))
            return self._cache

    def _volontaire(self, jeton: str | None) -> tuple[str, tuple[Any, ...]]:
        c = self._charger()
        vid = c[2].get(empreinte(jeton)) if jeton and len(jeton) <= 100 else None
        if vid is None:
            raise LienInconnu("Ce lien n'est pas reconnu. Vérifiez qu'il est complet, ou demandez-en un autre.")
        if not c[1]:
            raise RelectureFermee("La relecture est terminée. Merci pour votre aide !")
        return vid, c

    def _fichier(self, vid: str) -> Path:
        return self.racine / LECTURES / f"{vid}.json"

    def ouvrir(self, jeton: str | None) -> dict[str, Any]:
        vid, c = self._volontaire(jeton)
        return {"volontaire": vid, "donnees": c[3], "reponses": CT.lire(self._fichier(vid), "reponses")["reponses"] or {}}

    def enregistrer(self, jeton: str | None, corps: dict[str, Any]) -> dict[str, Any]:
        vid, c = self._volontaire(jeton)
        entree = valider(corps, c[4], c[5])
        maintenant = time.monotonic()
        with self.verrou:
            file = self.envois.setdefault(vid, deque())
            while file and maintenant - file[0] > DEBIT[0]:
                file.popleft()
            if len(file) >= DEBIT[1]:
                raise PermissionError("Trop d'enregistrements en une heure : réessayez plus tard.")
            file.append(maintenant)
        f = self._fichier(vid)
        with CT.Verrou(f):
            data = CT.lire_json(f, None) or {"volontaire": vid, "reponses": {}}
            data["reponses"][entree["fiche"]] = {**entree, "recue_le": CT.maintenant()}
            CT.ecrire_json(f, data)
        return {"ok": True, "relues": len(data["reponses"])}


# --- PC : page, fiches, liens --------------------------------------------------------------------------------------------
def _remplacer(html: str, motif: str, par: str) -> str:
    """Remplacement qui doit avoir lieu exactement une fois : le gabarit est commun a plusieurs pages et peut changer."""
    html, n = re.subn(motif, lambda _m: par, html, flags=re.S)
    if n != 1:
        raise ValueError(f"Gabarit de relecture inattendu : {n} occurrence(s) de {motif}")
    return html


STYLE = """
/* Version du site : couleurs et police de la constellation (encre et papier), aucun service tiers. */
:root { --bg: #f2eee4; --paper: #fbf9f3; --ink: #1d1b17; --muted: #625d53; --rule: #d6cebd; --pen: #1d1b17; --pen-soft: #ebe6d9;
  --ok: #2c6a3c; --ok-soft: #e0ead9; --warn: #5a4510; --warn-soft: #ece3cf;
  --f-text: "Segoe UI Variable Text", "Segoe UI", -apple-system, "SF Pro Text", system-ui, Roboto, sans-serif;
  --f-quote: "Spectral", "Iowan Old Style", Charter, Georgia, serif; --f-data: var(--f-text); }
:root[data-theme="dark"] {
  --bg: #161412; --paper: #1e1b18; --ink: #efe9dd; --muted: #a89f90; --rule: #3b3630; --pen: #efe9dd; --pen-soft: #332e27;
  --ok: #8fcf9d; --ok-soft: #22301f; --warn: #e8d7b0; --warn-soft: #3a3226; color-scheme: dark }
.bar .theme-btn { color:var(--ink); background:var(--paper); border:1px solid var(--rule); border-radius:9px; width:34px; min-height:34px; cursor:pointer }
.bar h1, .sheet-head h2, .accueil h2 { font-family: var(--f-quote); font-weight: 600; }
.bar h1 { font-size: 20px; } .bar h1 a { color: inherit; text-decoration: none; }
blockquote { font-weight: 500; font-size: 16px; }
details.point p, details.passage pre { font-family: var(--f-text); }   /* Spectral n'est integree qu'en demi-gras et en italique */
main a { color: inherit; } .filters input { accent-color: var(--pen); }
[hidden] { display: none !important; }
"""


def page_site(gabarit: str, constellation: str, feuille_polices: str) -> str:
    """Page du site, sans aucune fiche (le serveur les donne a qui a un lien) : gabarit commun des relectures, habillage et
    icone de la constellation, polices integrees. La CSP du serveur interdit toute ressource exterieure."""
    contact = re.search(r'href="mailto:([^"]+)"', constellation)
    icone = re.search(r'<link rel="icon"[^>]*>', constellation)
    polices = re.findall(r"@font-face \{ font-family: \"Spectral\".*?\}", feuille_polices, flags=re.S)
    if not contact or not icone or not polices:
        raise ValueError("Constellation inattendue : adresse de contact, icone ou police introuvable.")
    html = _remplacer(gabarit, r'<html lang="fr">', f'<html lang="fr" data-site="1" data-contact="{contact.group(1)}">')
    html = _remplacer(html, r"<title>.*?</title>", "<title>Relire des fiches : Atlas des programmes</title>\n"
                      '<meta name="robots" content="noindex">\n' + icone.group(0))
    html = _remplacer(html, r'<meta name="claude:[^>]*>\n', "")
    html = _remplacer(html, r'<link rel="preconnect"[^>]*>\n', "")
    html = _remplacer(html, r'<link rel="stylesheet"[^>]*>\n', "")
    html = _remplacer(html, r"</style>", "\n".join(polices) + STYLE + "</style>")
    html = _remplacer(html, r"<h1>.*?</h1>", '<h1><a href="/">Atlas des programmes</a> : relecture</h1>')
    html = _remplacer(html, "</head>", """<script>
const paletteSite = matchMedia("(prefers-color-scheme: dark)");
function themeSite(){
  let t;
  try { t = localStorage.getItem("atlas-theme"); } catch {}
  document.documentElement.dataset.theme = t === "light" || t === "dark" ? t : paletteSite.matches ? "dark" : "light";
}
paletteSite.addEventListener("change", themeSite);
themeSite();addEventListener("pageshow",themeSite);addEventListener("storage",themeSite);
</script></head>""")
    html = _remplacer(html, "</h1>", """</h1>
    <button class="theme-btn" type="button" aria-label="Clair / sombre" onclick="
    const d=document.documentElement.dataset,t=(d.theme?d.theme==='dark':matchMedia('(prefers-color-scheme: dark)').matches)?'light':'dark';
    d.theme=t;try{localStorage.setItem('atlas-theme',t)}catch{}">◐</button>""")
    if re.search(r'(?:src|href)="https?://', html):
        raise ValueError("La page du site appelle une ressource exterieure.")
    return html


def anonymiser(d: dict[str, Any], uids: list[str], numerotation: list[str] | None = None) -> dict[str, Any]:
    """Fiches du tirage sous les identifiants f01, f02... Le reste est repris a l'identique.

    `numerotation` : liste des mesures dans l'ordre de leurs identifiants, retirees comprises (site.json) : une fiche
    retiree garde son numero, que la remplacante ne reprend pas.
    """
    ids = {u: f"f{i:02d}" for i, u in enumerate(numerotation or uids, 1)}
    return {"version": 1, "sorte": "double", "nsp": d["nsp"], "sans_objet": d["sans_objet"], "questions": d["questions"],
            "mesures": {ids[u]: d["mesures"][u] for u in uids}, "fiches": [{"id": ids[u], "uid": ids[u]} for u in uids]}


def completer_liens(racine: Path, nombre: int) -> list[dict[str, str]]:
    """Au moins `nombre` liens ; les liens existants, peut-etre deja envoyes, ne changent jamais."""
    f = racine / LIENS
    liens = (CT.lire_json(f, None) or {"volontaires": []})["volontaires"]
    if len(liens) < nombre:
        liens = liens + [{"id": f"v{i:02d}", "jeton": secrets.token_urlsafe(16), "cree_le": CT.maintenant()}
                         for i in range(len(liens) + 1, nombre + 1)]
        CT.ecrire_json(f, {"volontaires": liens})
    return liens


def preparer(racine: Path, nombre: int = NOMBRE_LIENS) -> dict[str, Any]:
    dossier = racine / DOUBLE
    d = CT.lire_json(dossier / "donnees.json", None)
    if not d or d.get("sorte") != "double":
        raise ValueError("Tirage absent : lancer d'abord « relecture_q2_2027.py aleatoire --tirage double ».")
    uids = [f["uid"] for f in d["fiches"]]
    connue = CT.lire_json(dossier / "site.json", None)
    retirees = list((connue or {}).get("retirees", []))
    numerotation = list(connue["uids"]) if connue else uids
    if connue and [u for u in numerotation if u not in retirees] != uids:
        raise ValueError("Les fiches du tirage ont change depuis la premiere preparation : les reponses deja recues (f01, f02...) "
                         "ne designeraient plus les memes mesures. Mettre de cote site.json et les lectures avant de recommencer.")
    page = page_site((racine / "web/relecture_aleatoire_q2_2027.html").read_text(encoding="utf-8"),
                     (racine / "web/constellation_2027.html").read_text(encoding="utf-8"),
                     (racine / "web/constellation/polices.css").read_text(encoding="utf-8"))
    liens = completer_liens(racine, nombre)
    CT.ecrire_json(dossier / "site.json", {"uids": numerotation, **({"retirees": retirees} if retirees else {})})
    CT.ecrire_json(racine / FICHES, {"ouverte": True, "volontaires": [{"id": v["id"], "empreinte": empreinte(v["jeton"])} for v in liens],
                                     "donnees": anonymiser(d, uids, numerotation)})
    (racine / PAGE_SITE).write_text(page, encoding="utf-8", newline="\n")
    return {"fiches": len(uids), "liens": len(liens)}


def fermer(racine: Path) -> None:
    d = CT.lire_json(racine / FICHES, None)
    if not d:
        raise ValueError("Aucune relecture preparee.")
    CT.ecrire_json(racine / FICHES, {**d, "ouverte": False})


def lire_lectures(racine: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Lectures rapportees du site : volontaire -> uid de la mesure -> {reponses, commentaires, date, recue_le}."""
    dossier = racine / DOUBLE
    uids = (CT.lire_json(dossier / "site.json", None) or {"uids": []})["uids"]
    par_id = {f"f{i:02d}": u for i, u in enumerate(uids, 1)}
    out = {}
    for f in sorted((dossier / "lectures").glob("v*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        out[data["volontaire"]] = {par_id[i]: r for i, r in data["reponses"].items() if i in par_id}
    return out


def adresse(racine: Path) -> str:
    from paquet_constellation_2027 import adresse_canonique
    return (adresse_canonique((racine / "web/constellation_2027.html").read_text(encoding="utf-8")) or "http://127.0.0.1:8000/") + "relecture"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", type=Path, default=Path("."))
    sous = parser.add_subparsers(dest="commande", required=True)
    p = sous.add_parser("preparer")
    p.add_argument("--liens", type=int, default=NOMBRE_LIENS)
    li = sous.add_parser("liens")
    li.add_argument("--complets", action="store_true", help="Affiche les liens a envoyer, un par volontaire")
    sous.add_parser("fermer")
    args = parser.parse_args()
    try:
        if args.commande == "preparer":
            j = preparer(args.racine, args.liens)
            print(f"Relecture prete : {j['fiches']} fiches, {j['liens']} liens ({LIENS}). Elle part avec le prochain paquet.")
        elif args.commande == "fermer":
            fermer(args.racine)
            print("Relecture fermee : effective sur le site a la prochaine publication.")
        else:
            lues, base = lire_lectures(args.racine), adresse(args.racine)
            liens = (CT.lire_json(args.racine / LIENS, None) or {"volontaires": []})["volontaires"]
            if not liens:
                raise ValueError("Aucun lien : lancer d'abord « preparer ».")
            for v in liens:
                print(f"{v['id']}  {len(lues.get(v['id'], {})):>2} fiche(s)" + (f"  {base}#{v['jeton']}" if args.complets else ""))
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Erreur : {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
