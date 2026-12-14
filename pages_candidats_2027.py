"""Pages fixes par candidat de la constellation, construites depuis l'export (aucun script, lisibles par les moteurs).

    /candidats/                  liste des candidats
    /candidats/<id>              un candidat : documents lus, propositions les plus importantes par theme
    /candidats/<id>/<theme>      toutes ses propositions sur un theme

Le serveur les fabrique en memoire a chaque nouvel export ; le paquet les inscrit dans le plan du site. Bibliotheque standard
seulement (le module part sur le VPS). Aucune position sur les axes n'est recalculee ici : la carte reste la seule a le faire.
"""
from __future__ import annotations

import html
import unicodedata

RACINE = "/candidats/"
PAR_THEME = 5  # propositions montrees par theme sur la page d'un candidat
BADGES = {"non_relue": "non relue", "en_revision": "en révision", "non_reprise": "non reprise dans la dernière lecture"}
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")

STYLE = """
:root{--fond:#f7f4ec;--carte:#fffdf8;--encre:#1d1b16;--gris:#6b665a;--trait:#d9d3c3}
@media (prefers-color-scheme:dark){:root{--fond:#161513;--carte:#1f1d1a;--encre:#ece8de;--gris:#a49e90;--trait:#38352e}}
body{margin:0;background:var(--fond);color:var(--encre);font:16px/1.6 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:760px;margin:0 auto;padding:16px 18px 48px}
h1,h2{font-family:Spectral,Georgia,serif;line-height:1.25}h1{font-size:28px;margin:18px 0 6px}h2{font-size:20px;margin:30px 0 8px}
a{color:inherit;text-underline-offset:2px}nav{font-size:14px;color:var(--gris)}
.note,.muted{color:var(--gris);font-size:14px}.note{border:1px solid var(--trait);border-radius:12px;padding:8px 14px}
ul.liste{list-style:none;padding:0}ul.liste li{padding:6px 0;border-bottom:1px solid var(--trait)}
article{background:var(--carte);border:1px solid var(--trait);border-radius:12px;padding:10px 16px;margin:10px 0}
article h3{font-size:16px;margin:2px 0}blockquote{margin:8px 0;padding-left:12px;border-left:3px solid var(--trait)}
article p{margin:6px 0}article:target{border-color:var(--encre)}details{font-size:14px}summary{cursor:pointer;color:var(--gris)}.sw{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px}
.themes{display:flex;flex-wrap:wrap;gap:6px;padding:0;list-style:none}.themes a{border:1px solid var(--trait);border-radius:999px;padding:2px 11px;font-size:14px;text-decoration:none}
"""


def e(x) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def nb(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def pluriel(n: int, mot: str = "proposition") -> str:
    return f"{nb(n)} {mot}{'s' if n > 1 else ''}"


def date_fr(s) -> str:
    try:
        a, m, j = (int(x) for x in str(s)[:10].split("-"))
        return f"{'1er' if j == 1 else j} {MOIS[m - 1]} {a}"
    except (ValueError, IndexError):
        return ""


def lien(url, texte: str) -> str:
    """Lien si l'adresse est une page web ; sinon le texte seul."""
    if not str(url or "").lower().startswith(("http://", "https://")):
        return texte
    return f'<a href="{e(url)}" rel="noopener noreferrer">{texte}</a>'


def importance(p: dict) -> float:
    try:
        return float(p.get("imp") or 0)
    except (TypeError, ValueError):
        return 0.0


def cle_nom(c: dict) -> str:
    nom = str(c.get("last_name") or c.get("name") or c["id"])
    for debut in ("de ", "d'", "d’"):
        nom = nom.removeprefix(debut)
    return "".join(x for x in unicodedata.normalize("NFD", nom.casefold()) if not unicodedata.combining(x))


class Corpus:
    """L'export range par candidat et par theme."""

    def __init__(self, export: dict):
        self.genere = date_fr((export.get("meta") or {}).get("genere_le"))
        self.themes = {t["id"]: t.get("label") or t["id"] for t in export.get("themes") or []}
        self.sources = export.get("sources") or []
        par: dict[str, dict[str, list[dict]]] = {}
        for p in export.get("proposals") or []:
            if p.get("c") and p.get("t") in self.themes:
                par.setdefault(p["c"], {}).setdefault(p["t"], []).append(p)
        for themes in par.values():
            for liste in themes.values():
                liste.sort(key=lambda p: (-importance(p), str(p.get("id"))))
        self.props = par
        self.par_id = {p.get("id"): p for themes in par.values() for liste in themes.values() for p in liste}
        self.candidats = {c["id"]: c for c in sorted(export.get("candidates") or [], key=cle_nom) if c.get("id") in par}

    def total(self, cid: str) -> int:
        return sum(len(x) for x in self.props[cid].values())

    def themes_de(self, cid: str) -> list[str]:
        return [t for t in self.themes if t in self.props[cid]]

    def chemins(self) -> list[str]:
        return [RACINE] + [x for cid in self.candidats
                           for x in (RACINE + cid, *(f"{RACINE}{cid}/{t}" for t in self.themes_de(cid)))]


def gabarit(titre: str, description: str, chemin: str, adresse: str | None, fil: list[tuple[str, str]], corps: str,
            genere: str) -> str:
    canonique = ""
    if adresse:
        url = e(adresse.rstrip("/") + chemin)
        canonique = f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n' \
                    f'<meta property="og:image" content="{e(adresse)}web/partage_2027.png">\n' \
                    '<meta name="twitter:card" content="summary_large_image">\n'
    ariane = " › ".join(f'<a href="{e(u)}">{e(t)}</a>' if u else e(t) for t, u in fil)
    maj = f" Données du {e(genere)}." if genere else ""
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(description)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
{canonique}<link rel="stylesheet" href="/web/constellation/polices.css">
<style>{STYLE}</style>
</head>
<body>
<main>
<nav>{ariane}</nav>
{corps}
<p class="note">Propositions tirées automatiquement des documents publiés, résumées par des modèles, en grande partie sans relecture humaine : la citation et le document font foi. <a href="/#avertissement">Avertissement</a> · <a href="/#methode">Méthode</a> · <a href="/#mentions">Mentions légales</a>.{maj} Ce site n’est pas une consigne de vote.</p>
</main>
</body>
</html>
"""


def voisins(corpus: Corpus, p: dict) -> str:
    """Le meme sujet chez d'autres candidats (`px` de l'export), replie : liens vers leur page de theme."""
    lignes = []
    for q in filter(None, map(corpus.par_id.get, p.get("px") or [])):
        nom = (corpus.candidats.get(q["c"]) or {}).get("name")
        if nom:
            lignes.append(f'<li>{e(nom)} : <a href="{RACINE}{e(q["c"])}/{e(q["t"])}#{e(q["id"])}">{e(q.get("title"))}</a></li>')
    if not lignes:
        return ""
    return ('<details><summary>Le même sujet chez d’autres candidats</summary>'
            f'<ul>{"".join(lignes)}</ul><p class="muted">Rapprochement automatique par le sens : le même sujet, pas forcément '
            'le même avis.</p></details>')


def fiche(corpus: Corpus, p: dict) -> str:
    badge = BADGES.get(p.get("badge"))
    source = lien(p.get("url"), e(p.get("src") or "Source"))
    page = f", p. {e(p['page'])}" if p.get("page") else ""
    jour = date_fr(p.get("date"))
    details = f"{source}{page}{f', {e(jour)}' if jour else ''}{f' · {e(badge)}' if badge else ''}"
    citation = f"<blockquote>{e(p['quote'])}</blockquote>" if p.get("quote") else ""
    return (f"<article id=\"{e(p.get('id'))}\"><h3>{e(p.get('title'))}</h3>{citation}<p class=\"muted\">{details} · "
            f'<a href="/?proposition={e(p.get("id"))}">voir sur la carte</a></p>{voisins(corpus, p)}</article>')


def entete(corpus: Corpus, cid: str) -> str:
    c = corpus.candidats[cid]
    parti = c.get("movement") or c.get("party_short") or ""
    out = f'<h1><span class="sw" style="background:{e(c.get("color") or "#888888")}"></span>{e(c["name"])}</h1>'
    if parti:
        out += f'<p class="muted">{e(parti)}</p>'
    if c.get("status") == "retire":
        r = c.get("retrait") or {}
        jour = date_fr(r.get("date"))
        soutien = corpus.candidats.get(r.get("soutien"), {}).get("name")
        texte = "Candidature retirée" + (f" le {jour}" if jour else "") + (f", en soutien à {soutien}" if soutien else "")
        out += f'<p class="note">{lien(r.get("source_url"), e(texte))}. Ses propositions restent consultables.</p>'
    return out


def page_liste(corpus: Corpus, adresse: str | None) -> str:
    def ligne(cid: str) -> str:
        c = corpus.candidats[cid]
        return (f'<li><span class="sw" style="background:{e(c.get("color") or "#888888")}"></span>'
                f'<a href="{RACINE}{e(cid)}">{e(c["name"])}</a> <span class="muted">{e(c.get("party_short"))} · '
                f'{pluriel(corpus.total(cid))}</span></li>')
    en_lice = [i for i, c in corpus.candidats.items() if c.get("status") != "retire"]
    retires = [i for i in corpus.candidats if i not in en_lice]
    corps = ('<h1>Les programmes des candidats à la présidentielle 2027</h1>'
             '<p>Candidats par ordre alphabétique. Chaque page donne les propositions citées mot pour mot et leurs documents.</p>'
             f'<ul class="liste">{"".join(map(ligne, en_lice))}</ul>')
    if retires:
        corps += f'<h2>Candidatures retirées</h2><ul class="liste">{"".join(map(ligne, retires))}</ul>'
    return gabarit("Programmes des candidats à la présidentielle 2027, candidat par candidat",
                   f"Les propositions de {len(corpus.candidats)} candidats à la présidentielle 2027, citées depuis leurs programmes "
                   "avec le lien vers la source.", RACINE, adresse,
                   [("Constellation", "/"), ("Candidats", "")], corps, corpus.genere)


def page_candidat(corpus: Corpus, cid: str, adresse: str | None) -> str:
    c, themes, total = corpus.candidats[cid], corpus.themes_de(cid), corpus.total(cid)
    corps = entete(corpus, cid)
    corps += (f'<p>{pluriel(total)} sur {pluriel(len(themes), "thème")}. '
              f'<a href="/?fiche={e(cid)}">Voir sa place sur la carte</a>.</p>')
    corps += '<ul class="themes">' + "".join(
        f'<li><a href="#{e(t)}">{e(corpus.themes[t])} ({nb(len(corpus.props[cid][t]))})</a></li>' for t in themes) + "</ul>"
    for t in themes:
        liste = corpus.props[cid][t]
        corps += f'<h2 id="{e(t)}">{e(corpus.themes[t])}</h2>' + "".join(fiche(corpus, p) for p in liste[:PAR_THEME])
        tout = f"Les {nb(len(liste))} propositions" if len(liste) > PAR_THEME else "La page du thème"
        corps += f'<p><a href="{RACINE}{e(cid)}/{e(t)}">{tout} : {e(corpus.themes[t])}</a></p>'
    docs = sorted((s for s in corpus.sources if s.get("c") == cid and s.get("n")), key=lambda s: -s["n"])
    if docs:
        corps += f'<h2>Documents lus ({nb(len(docs))})</h2><ul class="liste">' + "".join(
            f'<li>{lien(s.get("url"), e(s.get("titre") or s.get("url") or "Document sans titre"))} <span class="muted">'
            f'{e(date_fr(s.get("date")))}{" · " if date_fr(s.get("date")) else ""}{pluriel(s["n"])}</span></li>'
            for s in docs) + "</ul>"
    return gabarit(f"Programme de {c['name']} pour la présidentielle 2027",
                   f"{pluriel(total)} de {c['name']}, citées mot pour mot avec le lien vers la source, sur {pluriel(len(themes), 'thème')}.",
                   RACINE + cid, adresse, [("Constellation", "/"), ("Candidats", RACINE), (c["name"], "")], corps, corpus.genere)


def page_theme(corpus: Corpus, cid: str, t: str, adresse: str | None) -> str:
    c, liste, theme = corpus.candidats[cid], corpus.props[cid][t], corpus.themes[t]
    corps = entete(corpus, cid) + (f"<h2>{e(theme)} : {pluriel(len(liste))}</h2>"
                                   '<p class="muted">Rangées par importance dans le programme (calculée, sans jugement de valeur).</p>')
    corps += "".join(fiche(corpus, p) for p in liste)
    autres = [x for x in corpus.themes_de(cid) if x != t]
    if autres:
        corps += '<h2>Autres thèmes</h2><ul class="themes">' + "".join(
            f'<li><a href="{RACINE}{e(cid)}/{e(x)}">{e(corpus.themes[x])}</a></li>' for x in autres) + "</ul>"
    return gabarit(f"{theme} : les propositions de {c['name']} (présidentielle 2027)",
                   f"{pluriel(len(liste))} de {c['name']} sur le thème « {theme} », citées mot pour mot avec leur source.",
                   f"{RACINE}{cid}/{t}", adresse,
                   [("Constellation", "/"), ("Candidats", RACINE), (c["name"], RACINE + cid), (theme, "")], corps, corpus.genere)


def pages(export: dict, adresse: str | None = None) -> dict[str, str]:
    """Toutes les pages : chemin publie -> HTML. `adresse` : adresse canonique du site, terminee par /."""
    corpus = Corpus(export)
    if not corpus.candidats:
        return {}
    out = {RACINE: page_liste(corpus, adresse)}
    for cid in corpus.candidats:
        out[RACINE + cid] = page_candidat(corpus, cid, adresse)
        for t in corpus.themes_de(cid):
            out[f"{RACINE}{cid}/{t}"] = page_theme(corpus, cid, t, adresse)
    return out


def chemins(export: dict) -> list[str]:
    corpus = Corpus(export)
    return corpus.chemins() if corpus.candidats else []
