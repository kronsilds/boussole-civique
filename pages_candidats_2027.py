"""Pages fixes par candidat de la constellation, construites depuis l'export (aucun script, lisibles par les moteurs).

    /candidats/                  liste des candidats
    /candidats/<id>              un candidat : documents lus, propositions les plus importantes par theme
    /candidats/<id>/<theme>      toutes ses propositions sur un theme
    /themes/                     liste des themes
    /themes/<theme>              un theme chez tous les candidats (citations, ordre alphabetique)
    /themes/<theme>/<sous-theme> un sujet precis chez tous les candidats (seulement avec assez de candidats et de propositions)

Le serveur les fabrique en memoire a chaque nouvel export ; le paquet les inscrit dans le plan du site. Bibliotheque standard
seulement (le module part sur le VPS). Aucune position sur les axes n'est recalculee ici : la carte reste la seule a le faire.
"""
from __future__ import annotations

import html
import math
import re
import unicodedata

RACINE = "/candidats/"
THEMES = "/themes/"
PAR_CANDIDAT = 3  # propositions montrees par candidat sur la page d'un theme
PAR_THEME = 5  # propositions montrees par theme sur la page d'un candidat
BADGES = {"non_relue": "non relue", "en_revision": "en révision", "non_reprise": "non reprise dans la dernière lecture"}
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")

# Habillage « encre et papier » de la constellation : l'interface n'a pas de couleur a elle, seules les donnees (les
# candidats : etoile, filet des citations, barres) en ont. Aucun script : l'ancrage en haut est fait en CSS (sticky).
STYLE = """
:root{--fond:#f2eee4;--carte:#fbf9f3;--creux:#ebe6d9;--encre:#1d1b17;--texte:#4f4b43;--gris:#6f6a5f;--trait:#d6cebd;
--ombre:0 6px 20px rgb(40 30 10/.08);--titre:"Spectral",Georgia,serif;--haut:54px}
@media (prefers-color-scheme:dark){:root{--fond:#161412;--carte:#1e1b18;--creux:#29251f;--encre:#efe9dd;--texte:#c5bdae;
--gris:#978f81;--trait:#3a352d;--ombre:0 8px 24px rgb(0 0 0/.3)}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--fond);color:var(--encre);font:16px/1.6 "Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,sans-serif}
.coul{--cc:var(--c,#8a8376)}@media (prefers-color-scheme:dark){.coul{--cc:var(--cs,var(--c,#8a8376))}}
main,.cadre{max-width:820px;margin:0 auto;padding:0 18px}main{padding-bottom:48px}
a{color:inherit;text-underline-offset:3px;text-decoration-color:var(--trait)}a:hover{text-decoration-color:currentColor}
a:focus-visible,summary:focus-visible{outline:2px solid var(--encre);outline-offset:2px;border-radius:4px}
h1,h2,h3{font-family:var(--titre);font-weight:600;line-height:1.25;text-wrap:balance}
.muted{color:var(--gris);font-size:14px}
.etoile{width:1em;height:1em;flex:none;fill:var(--cc);vertical-align:-.12em}
.pi{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.haut{position:sticky;top:0;z-index:5;height:var(--haut);background:var(--carte);border-bottom:1px solid var(--trait)}
.haut .cadre{display:flex;align-items:center;gap:12px;height:100%}
.haut a{font-size:14px;text-decoration:none;white-space:nowrap}
.qui{flex:1;min-width:0;display:flex;align-items:center;justify-content:center;gap:8px;font-family:var(--titre);font-weight:600;font-size:18px;white-space:nowrap}
.qui .noms{display:flex;flex-direction:column;min-width:0;line-height:1.2}.qui .noms>*{overflow:hidden;text-overflow:ellipsis}
.qui small{font:400 12px/1.3 system-ui,sans-serif;color:var(--gris)}.haut .qui a{font-size:inherit}
.bouton{border:1px solid var(--trait);border-radius:999px;padding:3px 13px}.bouton:hover{background:var(--creux)}
.tete{padding:30px 0 6px;text-align:center}.tete h1{font-size:clamp(30px,6vw,44px);margin:6px 0 0}
.tete>.etoile,.tete>.pi{font-size:52px}.tete>.pi{width:44px;height:44px}.tete p{margin:4px 0;color:var(--texte)}
.chiffres{display:flex;justify-content:center;flex-wrap:wrap;gap:8px 34px;margin:18px 0 4px;padding:0;list-style:none}
.chiffres b{display:block;font:600 28px/1.1 var(--titre)}.chiffres span{font-size:13px;color:var(--gris)}
.retrait{border:1px solid var(--trait);border-radius:12px;padding:8px 14px;background:var(--creux);font-size:14px}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:22px 0;padding:0;list-style:none;scroll-margin-top:70px}
.grille a{display:grid;grid-template-columns:20px 1fr auto;gap:6px 10px;align-items:center;height:100%;padding:11px 14px;background:var(--carte);
border:1px solid var(--trait);border-radius:12px;text-decoration:none;font-size:14px;line-height:1.35;transition:box-shadow .15s,transform .15s}
.grille a:hover{box-shadow:var(--ombre);transform:translateY(-2px)}
.grille .n{font-family:var(--titre);font-weight:600;font-size:17px}
.jauge{grid-column:1/-1;height:4px;border-radius:2px;background:var(--creux);overflow:hidden}.jauge i{display:block;height:100%;background:var(--cc)}
.candidats a{grid-template-columns:auto 1fr auto;font-size:15px}.candidats .etoile{font-size:24px}
.candidats b{display:block;font-family:var(--titre);font-size:17px}
.declares{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:14px 0 22px;padding:0;list-style:none}
.declares li{display:flex;flex-direction:column;padding:11px 14px;border:1px dashed var(--trait);border-radius:12px;font-size:14px;line-height:1.4}
.declares b{font-family:var(--titre);font-size:17px}.declares .liens{margin-top:4px;font-size:13px}
h2{font-size:21px;display:flex;align-items:center;gap:10px;margin:34px 0 10px}
section>h2{position:sticky;top:var(--haut);z-index:3;background:var(--fond);margin:26px 0 0;padding:12px 0 10px;border-bottom:1px solid var(--trait)}
section>h2 .retour{margin-left:auto;font:13px/1.4 system-ui,sans-serif;color:var(--gris);text-decoration:none;white-space:nowrap}
section{scroll-margin-top:var(--haut)}
.themes{display:flex;flex-wrap:wrap;gap:8px;padding:0;list-style:none}
.themes a{display:flex;align-items:center;gap:7px;border:1px solid var(--trait);background:var(--carte);border-radius:999px;padding:4px 13px;font-size:14px;text-decoration:none}
.themes a:hover{background:var(--creux)}.themes .pi{width:16px;height:16px}
article{background:var(--carte);border:1px solid var(--trait);border-radius:16px;padding:18px 22px;margin:14px 0;scroll-margin-top:126px}
article:target{border-color:var(--cc);box-shadow:0 0 0 2px var(--cc)}
article h3{font-size:19px;margin:0}
blockquote{margin:12px 0;padding:2px 0 2px 16px;border-left:3px solid var(--cc);font-family:var(--titre);font-style:italic;font-size:17px;color:var(--texte)}
blockquote::before{content:"« "}blockquote::after{content:" »"}
.pied{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 16px;margin:8px 0 0;font-size:13px;color:var(--gris)}
.pied .source{flex:1;min-width:220px}.pied .bouton{color:var(--encre);text-decoration:none}
.badge{display:inline-block;border:1px solid var(--trait);border-radius:6px;padding:0 7px;font-size:12px;margin-left:6px}
details{margin-top:12px;border-top:1px solid var(--trait);padding-top:10px;font-size:14px}
summary{cursor:pointer;color:var(--texte)}
details ul{list-style:none;margin:8px 0;padding:0;display:grid;gap:6px}
details li{display:flex;gap:8px;align-items:baseline;background:var(--creux);border-radius:10px;padding:7px 12px}
details li span{color:var(--gris);font-size:12px;display:block}
.docs{list-style:none;padding:0}.docs li{padding:9px 0;border-bottom:1px solid var(--trait)}
.note{margin-top:36px;color:var(--gris);font-size:13px;border-top:1px solid var(--trait);padding-top:14px}
@media (max-width:560px){.haut .cadre{padding:0 12px;gap:8px}.qui{font-size:16px}.acc{display:none}
article{padding:15px 16px}blockquote{font-size:16px}.grille{grid-template-columns:1fr 1fr}.candidats{grid-template-columns:1fr}
.grille:not(.candidats) a{padding:9px 10px;font-size:13px;gap:5px 7px}section>h2{font-size:18px}section>h2 .pi{display:none}}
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


# Etoile a cinq branches de la constellation (rayons des pointes et des creux).
ETOILE = "M" + "L".join(f"{(10 if i % 2 == 0 else 4.4) * math.cos(-math.pi / 2 + i * math.pi / 5):.2f} "
                        f"{(10 if i % 2 == 0 else 4.4) * math.sin(-math.pi / 2 + i * math.pi / 5):.2f}" for i in range(10)) + "Z"


def pictos(page: str) -> dict[str, str]:
    """Pictos des themes (symboles #pi-<theme>) lus dans la page de la constellation : theme -> contenu du symbole."""
    return dict(re.findall(r'<symbol id="pi-([a-z_]+)" viewBox="0 0 24 24">(.*?)</symbol>', page, re.S))


def etoile() -> str:
    return f'<svg class="etoile" viewBox="-10.5 -10.5 21 21" aria-hidden="true"><path d="{ETOILE}"/></svg>'


def teinte(c: dict) -> str:
    """Attributs qui donnent a un element la couleur d'un candidat (claire et sombre) ; rien d'autre qu'un code #rrggbb."""
    css = "".join(f"{nom}:{c[k]};" for nom, k in (("--c", "color"), ("--cs", "color_sombre"))
                  if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c.get(k) or "")))
    return f'class="coul" style="{css}"' if css else 'class="coul"'


def picto(corpus: "Corpus", t: str) -> str:
    if t not in corpus.pictos:
        return '<svg class="pi" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/></svg>'
    return f'<svg class="pi" viewBox="0 0 24 24" aria-hidden="true">{corpus.pictos[t]}</svg>'


class Corpus:
    """L'export range par candidat et par theme."""

    def __init__(self, export: dict, dessins: dict[str, str] | None = None):
        self.pictos = dessins or {}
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
        # sous-themes publiables (seuils appliques a l'export) ; leurs propositions peuvent venir d'un autre theme
        self.sous = {s["id"]: s for s in export.get("sous_themes") or [] if s.get("page") and s.get("t") in self.themes}
        self.par_sous: dict[str, dict[str, list[dict]]] = {}
        for p in self.par_id.values():
            if p.get("st") in self.sous:
                self.par_sous.setdefault(p["st"], {}).setdefault(p["c"], []).append(p)
        for groupes in self.par_sous.values():
            for liste in groupes.values():
                liste.sort(key=lambda p: (-importance(p), str(p.get("id"))))
        # declares dont aucune proposition n'est publiee : listes sur la page Candidats, sans page propre ni place sur la carte
        self.sans = sorted((d for d in export.get("declares") or [] if d.get("id") not in self.candidats and d.get("name")),
                           key=lambda d: cle_nom({**d, "id": d["name"]}))

    def total(self, cid: str) -> int:
        return sum(len(x) for x in self.props[cid].values())

    def themes_de(self, cid: str) -> list[str]:
        return [t for t in self.themes if t in self.props[cid]]

    def themes_traites(self) -> list[str]:
        """Themes sur lesquels au moins un candidat a une proposition."""
        return [t for t in self.themes if any(t in self.props[c] for c in self.candidats)]

    def sous_de(self, t: str) -> list[str]:
        return [s for s, x in self.sous.items() if x["t"] == t and s in self.par_sous]

    def adresse_sous(self, s: str) -> str:
        return f"{THEMES}{self.sous[s]['t']}/{s}"

    def chemins(self) -> list[str]:
        return ([RACINE] + [x for cid in self.candidats
                            for x in (RACINE + cid, *(f"{RACINE}{cid}/{t}" for t in self.themes_de(cid)))]
                + [THEMES] + [THEMES + t for t in self.themes_traites()]
                + [self.adresse_sous(s) for t in self.themes_traites() for s in self.sous_de(t)])


def est_page(chemin: str) -> bool:
    """Chemin d'une page fixe construite ici (candidats ou themes)."""
    return chemin.startswith((RACINE, THEMES))


def gabarit(titre: str, description: str, chemin: str, adresse: str | None, barre: str, corps: str, genere: str,
            couleur: str = 'class="coul"') -> str:
    canonique = ""
    if adresse:
        url = e(adresse.rstrip("/") + chemin)
        canonique = f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n' \
                    f'<meta property="og:image" content="{e(adresse)}web/partage_2027.png">\n' \
                    '<meta name="twitter:card" content="summary_large_image">\n'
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
<body {couleur}>
<header class="haut"><nav class="cadre">{barre}</nav></header>
<main>
{corps}
<p class="note">Propositions tirées automatiquement des documents publiés, résumées par des modèles, en grande partie sans relecture humaine : la citation et le document font foi. <a href="/#avertissement">Avertissement</a> · <a href="/#methode">Méthode</a> · <a href="/#mentions">Mentions légales</a>.{maj} Ce site n’est pas une consigne de vote.</p>
</main>
</body>
</html>
"""


def barre(corpus: Corpus, cid: str, t: str | None = None) -> str:
    """Bandeau fixe en haut : le nom du candidat (et le theme) reste sous les yeux pendant la lecture."""
    nom = e(corpus.candidats[cid]["name"])
    retour = (f'<a href="{RACINE}">‹ <span class="acc">Candidats</span></a>' if t is None else
              f'<a href="{RACINE}{e(cid)}">‹ <span class="acc">Tous ses thèmes</span></a>')
    qui = f'<span>{nom}</span>' if t is None else (f'<a href="{RACINE}{e(cid)}">{nom}</a>'
                                                   f'<small>{e(corpus.themes[t])}</small>')
    carte = f"/?fiche={e(cid)}"
    return f'{retour}<span class="qui">{etoile()}<span class="noms">{qui}</span></span><a class="bouton" href="{carte}">Sur la carte</a>'


def voisins(corpus: Corpus, p: dict) -> str:
    """Le meme sujet chez d'autres candidats (`px` de l'export), replie : liens vers leur page de theme."""
    lignes = []
    for q in filter(None, map(corpus.par_id.get, p.get("px") or [])):
        c = corpus.candidats.get(q["c"]) or {}
        if c.get("name"):
            lignes.append(f'<li {teinte(c)}>{etoile()}<div><span>{e(c["name"])}</span>'
                          f'<a href="{RACINE}{e(q["c"])}/{e(q["t"])}#{e(q["id"])}">{e(q.get("title"))}</a></div></li>')
    if not lignes:
        return ""
    return ('<details><summary>Le même sujet chez d’autres candidats</summary>'
            f'<ul>{"".join(lignes)}</ul><p class="muted">Rapprochement automatique par le sens : le même sujet, pas forcément '
            'le même avis.</p></details>')


def fiche(corpus: Corpus, p: dict, sujet: bool = True) -> str:
    badge = BADGES.get(p.get("badge"))
    source = lien(p.get("url"), e(p.get("src") or "Source"))
    page = f", p. {e(p['page'])}" if p.get("page") else ""
    jour = date_fr(p.get("date"))
    marque = f'<span class="badge">{e(badge)}</span>' if badge else ""
    details = f"{source}{page}{f', {e(jour)}' if jour else ''}{marque}"
    s = p.get("st")
    if sujet and s in corpus.par_sous:
        details += f' · Sujet : <a href="{e(corpus.adresse_sous(s))}">{e(corpus.sous[s]["label"])}</a>'
    citation = f"<blockquote>{e(p['quote'])}</blockquote>" if p.get("quote") else ""
    return (f"<article id=\"{e(p.get('id'))}\"><h3>{e(p.get('title'))}</h3>{citation}<p class=\"pied\">"
            f'<span class="source">{details}</span><a class="bouton" href="/?proposition={e(p.get("id"))}">Voir sur la carte</a>'
            f"</p>{voisins(corpus, p)}</article>")


def retrait(corpus: Corpus, cid: str) -> str:
    c = corpus.candidats[cid]
    if c.get("status") != "retire":
        return ""
    r = c.get("retrait") or {}
    jour = date_fr(r.get("date"))
    soutien = corpus.candidats.get(r.get("soutien"), {}).get("name")
    texte = "Candidature retirée" + (f" le {jour}" if jour else "") + (f", en soutien à {soutien}" if soutien else "")
    return f'<p class="retrait">{lien(r.get("source_url"), e(texte))}. Ses propositions restent consultables.</p>'


def entete(corpus: Corpus, cid: str, chiffres: list[tuple[int, str]]) -> str:
    c = corpus.candidats[cid]
    parti = c.get("movement") or c.get("party_short") or ""
    out = f'<div class="tete">{etoile()}<h1>{e(c["name"])}</h1>'
    if parti:
        out += f"<p>{e(parti)}</p>"
    out += '<ul class="chiffres">' + "".join(
        f'<li><b>{nb(n)}</b><span>{mot}{"s" if n > 1 else ""}</span></li>' for n, mot in chiffres) + "</ul></div>"
    return out + retrait(corpus, cid)


def carte_declare(d: dict) -> str:
    """Candidat declare sans proposition publiee : nom, parti, texte repere et source de la declaration. Ni etoile ni
    couleur : l'etoile designe un candidat place sur la carte."""
    liens = []
    if d.get("programme"):
        texte = (f"Programme de {d['ancien']}" if d.get("ancien")
                 else "Communiqué de candidature" if d.get("nature") == "communique" else "Programme")
        liens.append(lien(d["programme"], e(texte)))
    r = d.get("retrait")
    if r:
        jour = date_fr(r.get("date"))
        liens.append(lien(r.get("source_url"), e("Candidature retirée" + (f" le {jour}" if jour else ""))))
    elif d.get("source"):
        liens.append(lien(d["source"], "Source de la candidature"))
    return (f'<li><b>{e(d["name"])}</b><span class="muted">{e(d.get("party"))}</span>'
            f'<span class="liens">{" · ".join(liens)}</span></li>')


def sans_proposition(declares: list[dict]) -> str:
    """Deux listes : texte repere mais pas encore lu, et aucun programme trouve."""
    out = ""
    reperes = [d for d in declares if d.get("programme")]
    rien = [d for d in declares if not d.get("programme")]
    if reperes:
        out += (f'<h2>Programme repéré, pas encore lu ({len(reperes)})</h2><p class="muted">Ces candidats déclarés ont publié '
                'un programme ou un texte de campagne que nous n’avons pas encore lu : ils ne sont pas sur la carte.</p>'
                f'<ul class="declares">{"".join(map(carte_declare, reperes))}</ul>')
    if rien:
        jour = date_fr(max((d.get("verifie_le") or "" for d in rien), default=""))
        out += (f'<h2>Aucun programme trouvé ({len(rien)})</h2><p class="muted">Candidats déclarés pour lesquels nous n’avons '
                f'trouvé aucun texte de programme{f" (recherche du {e(jour)})" if jour else ""}. Vous en connaissez un ? '
                '<a href="/#contribuer">Signalez-le-nous</a>.</p>'
                f'<ul class="declares">{"".join(map(carte_declare, rien))}</ul>')
    return out


def page_liste(corpus: Corpus, adresse: str | None) -> str:
    def ligne(cid: str) -> str:
        c = corpus.candidats[cid]
        jauge = "" if cid in retires else f'<span class="jauge"><i style="width:{100 * corpus.total(cid) / plus:.0f}%"></i></span>'
        return (f'<li {teinte(c)}><a href="{RACINE}{e(cid)}">{etoile()}<span><b>{e(c["name"])}</b>'
                f'<span class="muted">{e(c.get("party_short"))}</span></span><span class="muted">{nb(corpus.total(cid))}</span>'
                f'{jauge}</a></li>')
    en_lice = [i for i, c in corpus.candidats.items() if c.get("status") != "retire"]
    retires = [i for i in corpus.candidats if i not in en_lice]
    # jauge a l'echelle des candidats en lice : une candidature retiree tres fournie ecraserait toutes les autres
    plus = max(map(corpus.total, en_lice), default=1)
    corps = ('<div class="tete"><h1>Les programmes des candidats à la présidentielle 2027</h1>'
             '<p>Candidats par ordre alphabétique, avec le nombre de propositions tirées de leurs documents. Chacune est citée '
             'mot pour mot.</p></div>'
             f'<ul class="grille candidats">{"".join(map(ligne, en_lice))}</ul>')
    corps += f'<p><a class="bouton" href="{THEMES}">Voir les propositions thème par thème →</a></p>'
    corps += sans_proposition([d for d in corpus.sans if not d.get("retrait")])
    partis = [d for d in corpus.sans if d.get("retrait")]
    if retires or partis:
        corps += '<h2>Candidatures retirées</h2>'
        if retires:
            corps += f'<ul class="grille candidats">{"".join(map(ligne, retires))}</ul>'
        if partis:
            corps += f'<ul class="declares">{"".join(map(carte_declare, partis))}</ul>'
    haut = ('<a href="/">‹ <span class="acc">Constellation</span></a><span class="qui"><span>Candidats</span></span>'
            '<a class="bouton" href="/#methode">Méthode</a>')
    return gabarit("Programmes des candidats à la présidentielle 2027, candidat par candidat",
                   f"Les propositions de {len(corpus.candidats)} candidats à la présidentielle 2027, citées depuis leurs programmes "
                   "avec le lien vers la source.", RACINE, adresse, haut, corps, corpus.genere)


def page_candidat(corpus: Corpus, cid: str, adresse: str | None) -> str:
    c, themes, total = corpus.candidats[cid], corpus.themes_de(cid), corpus.total(cid)
    docs = sorted((s for s in corpus.sources if s.get("c") == cid and s.get("n")), key=lambda s: -s["n"])
    chiffres = [(total, "proposition"), (len(themes), "thème")] + ([(len(docs), "document")] if docs else [])
    plus = max(len(corpus.props[cid][t]) for t in themes)
    corps = entete(corpus, cid, chiffres)
    corps += '<ul class="grille" id="themes">' + "".join(
        f'<li><a href="#{e(t)}">{picto(corpus, t)}<span>{e(corpus.themes[t])}</span>'
        f'<span class="n">{nb(len(corpus.props[cid][t]))}</span>'
        f'<span class="jauge"><i style="width:{100 * len(corpus.props[cid][t]) / plus:.0f}%"></i></span></a></li>'
        for t in themes) + "</ul>"
    for t in themes:
        liste = corpus.props[cid][t]
        corps += (f'<section id="{e(t)}"><h2>{picto(corpus, t)}{e(corpus.themes[t])}<a class="retour" href="#themes">↑ Thèmes</a></h2>'
                  + "".join(fiche(corpus, p) for p in liste[:PAR_THEME]))
        tout = f"Les {nb(len(liste))} propositions" if len(liste) > PAR_THEME else "La page du thème"
        corps += f'<p><a class="bouton" href="{RACINE}{e(cid)}/{e(t)}">{tout} : {e(corpus.themes[t])} →</a></p></section>'
    if docs:
        corps += f'<h2>Documents lus ({nb(len(docs))})</h2><ul class="docs">' + "".join(
            f'<li>{lien(s.get("url"), e(s.get("titre") or s.get("url") or "Document sans titre"))} <span class="muted">'
            f'{e(date_fr(s.get("date")))}{" · " if date_fr(s.get("date")) else ""}{pluriel(s["n"])}</span></li>'
            for s in docs) + "</ul>"
    return gabarit(f"Programme de {c['name']} pour la présidentielle 2027",
                   f"{pluriel(total)} de {c['name']}, citées mot pour mot avec le lien vers la source, sur {pluriel(len(themes), 'thème')}.",
                   RACINE + cid, adresse, barre(corpus, cid), corps, corpus.genere, teinte(c))


def page_theme(corpus: Corpus, cid: str, t: str, adresse: str | None) -> str:
    c, liste, theme = corpus.candidats[cid], corpus.props[cid][t], corpus.themes[t]
    corps = (f'<div class="tete">{picto(corpus, t)}<h1>{e(theme)}</h1><p>{e(c["name"])} · {pluriel(len(liste))}</p>'
             '<p class="muted">Rangées d’après leur place dans le programme : titre de mise en avant (« priorités », « mesure phare »…), répétitions, précision. Poids à valider, <a href="/#methode">voir la méthode</a>.</p></div>'
             + retrait(corpus, cid))
    corps += "".join(fiche(corpus, p) for p in liste)
    corps += f'<p><a class="bouton" href="{THEMES}{e(t)}">{e(theme)} : ce que proposent les autres candidats →</a></p>'
    autres = [x for x in corpus.themes_de(cid) if x != t]
    if autres:
        corps += '<h2>Autres thèmes</h2><ul class="themes">' + "".join(
            f'<li><a href="{RACINE}{e(cid)}/{e(x)}">{picto(corpus, x)}{e(corpus.themes[x])}</a></li>' for x in autres) + "</ul>"
    return gabarit(f"{theme} : les propositions de {c['name']} (présidentielle 2027)",
                   f"{pluriel(len(liste))} de {c['name']} sur le thème « {theme} », citées mot pour mot avec leur source.",
                   f"{RACINE}{cid}/{t}", adresse, barre(corpus, cid, t), corps, corpus.genere, teinte(c))


def barre_theme(corpus: Corpus, t: str | None = None) -> str:
    retour = '<a href="/">‹ <span class="acc">Constellation</span></a>' if t is None else \
        f'<a href="{THEMES}">‹ <span class="acc">Tous les thèmes</span></a>'
    qui = "<span>Thèmes</span>" if t is None else f"<span>{e(corpus.themes[t])}</span>"
    carte = "/" if t is None else f"/?themes={e(t)}"
    return (f'{retour}<span class="qui"><span class="noms">{qui}</span></span>'
            f'<a class="bouton" href="{carte}">Sur la carte</a>')


def page_themes(corpus: Corpus, adresse: str | None) -> str:
    lignes = []
    for t in corpus.themes_traites():
        qui = [c for c in corpus.candidats if t in corpus.props[c]]
        n = sum(len(corpus.props[c][t]) for c in qui)
        lignes.append(f'<li><a href="{THEMES}{e(t)}">{picto(corpus, t)}<span>{e(corpus.themes[t])}</span>'
                      f'<span class="n">{nb(n)}</span></a></li>')
    corps = ('<div class="tete"><h1>Les thèmes de la présidentielle 2027</h1><p>Chaque thème rassemble ce que proposent les '
             'candidats, cité mot pour mot depuis leurs programmes.</p></div>'
             f'<ul class="grille">{"".join(lignes)}</ul>')
    return gabarit("Les thèmes de la présidentielle 2027 : que proposent les candidats ?",
                   f"{len(lignes)} thèmes (économie, retraites, immigration, écologie…) : ce que proposent les candidats à la "
                   "présidentielle 2027, cité depuis leurs programmes avec le lien vers la source.",
                   THEMES, adresse, barre_theme(corpus), corps, corpus.genere)


def page_theme_commun(corpus: Corpus, t: str, adresse: str | None) -> str:
    """Un theme chez tous les candidats : ordre alphabetique, les candidatures retirees a la fin. Aucune position."""
    theme = corpus.themes[t]
    qui = [c for c in corpus.candidats if t in corpus.props[c]]
    en_lice = [c for c in qui if corpus.candidats[c].get("status") != "retire"]
    retires = [c for c in qui if c not in en_lice]

    def bloc(cid: str) -> str:
        c, liste = corpus.candidats[cid], corpus.props[cid][t]
        reste = len(liste) - PAR_CANDIDAT
        plus = (f'<p><a class="bouton" href="{RACINE}{e(cid)}/{e(t)}">Les {nb(len(liste))} propositions de {e(c["name"])} sur ce thème →</a></p>'
                if reste > 0 else f'<p><a href="{RACINE}{e(cid)}/{e(t)}">La page de {e(c["name"])} sur ce thème →</a></p>')
        return (f'<section {teinte(c)}><h2>{etoile()}<a href="{RACINE}{e(cid)}">{e(c["name"])}</a>'
                f'<span class="muted">{pluriel(len(liste))}</span></h2>'
                + "".join(fiche(corpus, p) for p in liste[:PAR_CANDIDAT]) + plus + "</section>")
    total = sum(len(corpus.props[c][t]) for c in qui)
    corps = (f'<div class="tete">{picto(corpus, t)}<h1>{e(theme)}</h1>'
             f'<p>{pluriel(total)} de {pluriel(len(qui), "candidat")}, citées mot pour mot</p>'
             f'<p class="muted">Candidats par ordre alphabétique. Pour chacun, seules les {PAR_CANDIDAT} propositions les mieux '
             'placées sont montrées ici (le total est indiqué, un lien mène à la liste complète). Rangées d’après leur place dans le programme : titre de mise en avant (« priorités », « mesure phare »…), répétitions, précision. Poids à valider, <a href="/#methode">voir la méthode</a>. Une absence ne veut pas '
             'dire que le candidat n’a rien proposé : seuls les documents lus sont pris en compte.</p></div>')
    sujets = corpus.sous_de(t)
    if sujets:
        corps += f'<h2>Sujets précis</h2><ul class="themes">{liens_sujets(corpus, sujets)}</ul>'
    corps += "".join(map(bloc, en_lice))
    if retires:
        corps += '<h2>Candidatures retirées</h2>' + "".join(map(bloc, retires))
    autres = [x for x in corpus.themes_traites() if x != t]
    if autres:
        corps += '<h2>Autres thèmes</h2><ul class="themes">' + "".join(
            f'<li><a href="{THEMES}{e(x)}">{picto(corpus, x)}{e(corpus.themes[x])}</a></li>' for x in autres) + "</ul>"
    return gabarit(f"{theme} : que proposent les candidats à la présidentielle 2027 ?",
                   f"{pluriel(total)} sur le thème « {theme} » de {pluriel(len(qui), 'candidat')} à la présidentielle 2027, "
                   "citées mot pour mot avec le lien vers la source.",
                   THEMES + t, adresse, barre_theme(corpus, t), corps, corpus.genere)


def liens_sujets(corpus: Corpus, sujets: list[str]) -> str:
    return "".join(f'<li><a href="{e(corpus.adresse_sous(s))}">{e(corpus.sous[s]["label"])} '
                   f'<span class="muted">{nb(sum(map(len, corpus.par_sous[s].values())))}</span></a></li>' for s in sujets)


def page_sous_theme(corpus: Corpus, s: str, adresse: str | None) -> str:
    """Un sujet chez tous les candidats : memes regles que la page d'un theme ; le reste des propositions est replie."""
    t, nom, groupes = corpus.sous[s]["t"], corpus.sous[s]["label"], corpus.par_sous[s]
    qui = [c for c in corpus.candidats if c in groupes]
    en_lice = [c for c in qui if corpus.candidats[c].get("status") != "retire"]
    retires = [c for c in qui if c not in en_lice]

    def bloc(cid: str) -> str:
        c, liste = corpus.candidats[cid], groupes[cid]
        reste = liste[PAR_CANDIDAT:]
        plus = (f'<details><summary>{"L’autre proposition" if len(reste) == 1 else f"Les {nb(len(reste))} autres propositions"} '
                f'de {e(c["name"])}</summary>{"".join(fiche(corpus, p, False) for p in reste)}</details>' if reste else "")
        return (f'<section {teinte(c)}><h2>{etoile()}<a href="{RACINE}{e(cid)}">{e(c["name"])}</a>'
                f'<span class="muted">{pluriel(len(liste))}</span></h2>'
                + "".join(fiche(corpus, p, False) for p in liste[:PAR_CANDIDAT]) + plus + "</section>")
    total = sum(map(len, groupes.values()))
    theme = corpus.themes[t]
    corps = (f'<div class="tete">{picto(corpus, t)}<h1>{e(nom)}</h1>'
             f'<p>{pluriel(total)} de {pluriel(len(qui), "candidat")}, citées mot pour mot · thème '
             f'<a href="{THEMES}{e(t)}">{e(theme)}</a></p>'
             '<p class="muted">Candidats par ordre alphabétique ; les propositions de chacun sont rangées d’après leur place dans '
             'le programme (<a href="/#methode">voir la méthode</a>). Le classement par sujet est automatique et peut se tromper. '
             'Un même sujet ne veut pas dire un même avis. Une absence ne veut pas dire que le candidat n’a rien proposé : '
             'seuls les documents lus sont pris en compte.</p></div>')
    corps += "".join(map(bloc, en_lice))
    if retires:
        corps += '<h2>Candidatures retirées</h2>' + "".join(map(bloc, retires))
    autres = [x for x in corpus.sous_de(t) if x != s]
    if autres:
        corps += f'<h2>Autres sujets du thème</h2><ul class="themes">{liens_sujets(corpus, autres)}</ul>'
    barre_haut = (f'<a href="{THEMES}{e(t)}">‹ <span class="acc">{e(theme)}</span></a>'
                  f'<span class="qui"><span class="noms"><span>{e(nom)}</span></span></span>'
                  f'<a class="bouton" href="/?themes={e(t)}">Sur la carte</a>')
    return gabarit(f"{nom} : que proposent les candidats à la présidentielle 2027 ?",
                   f"{pluriel(total)} sur « {nom} » de {pluriel(len(qui), 'candidat')} à la présidentielle 2027, "
                   "citées mot pour mot avec le lien vers la source.",
                   corpus.adresse_sous(s), adresse, barre_haut, corps, corpus.genere)


def pages(export: dict, adresse: str | None = None, dessins: dict[str, str] | None = None) -> dict[str, str]:
    """Toutes les pages : chemin publie -> HTML. `adresse` : adresse canonique du site, terminee par /.
    `dessins` : pictos des themes (`pictos(page)`)."""
    corpus = Corpus(export, dessins)
    if not corpus.candidats:
        return {}
    out = {RACINE: page_liste(corpus, adresse)}
    for cid in corpus.candidats:
        out[RACINE + cid] = page_candidat(corpus, cid, adresse)
        for t in corpus.themes_de(cid):
            out[f"{RACINE}{cid}/{t}"] = page_theme(corpus, cid, t, adresse)
    out[THEMES] = page_themes(corpus, adresse)
    for t in corpus.themes_traites():
        out[THEMES + t] = page_theme_commun(corpus, t, adresse)
        for s in corpus.sous_de(t):
            out[corpus.adresse_sous(s)] = page_sous_theme(corpus, s, adresse)
    return out


def chemins(export: dict) -> list[str]:
    corpus = Corpus(export)
    return corpus.chemins() if corpus.candidats else []
