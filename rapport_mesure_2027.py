"""Tableau de bord prive de la mesure d'audience : une page HTML autonome, sur le PC, jamais publiee.

  python .\\rapport_mesure_2027.py                       # donnees/mesure_2027.json (rapporte du VPS par synchroniser.ps1)
  python .\\rapport_mesure_2027.py --jours 7              # periode plus courte (28 jours par defaut)
  python .\\rapport_mesure_2027.py --demo                 # meme page sur des donnees FICTIVES, pour voir le tableau de bord

Ecrit runs/mesure_audience_<date>.html (runs/ est ignore par git) et imprime un resume. La meme page s'ouvre dans l'onglet
« Audience » du tableau de bord general (tableau_de_bord_2027.py, adresse /audience). Nombres exacts (decision du
2026-12-24 : pas d'arrondi a la dizaine, la page reste privee). Ces nombres comptent des chargements de pages et des
gestes, jamais des personnes : ni visiteurs uniques, ni sessions, ni parcours
(docs/notes/mesure_audience_2027.md, « Ce que les chiffres ne disent pas »). Aucun appel reseau.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import random
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import mesure_2027 as MS

APPAREILS = {"mobile": "Téléphone", "tablette": "Tablette", "ordinateur": "Ordinateur"}
# Titre et libelle de chaque valeur, dans l'ordre d'affichage.
SECTIONS = {
    "vue": ("Pages d’entrée (chargements)", {
        "accueil": "Accueil de la carte", "vue_precise": "Carte avec réglages (lien, favori, rechargement)", "rubrique": "Rubrique (Méthode, Sources…)",
        "candidats": "Liste des candidats", "candidat": "Page d’un candidat", "candidat_theme": "Candidat sur un thème",
        "themes": "Liste des thèmes", "theme": "Page d’un thème", "sujet": "Page d’un sujet", "presse": "Espace presse", "autre": "Autre"}),
    "provenance": ("Provenance (famille du site d’origine)", {
        "direct": "Accès direct ou inconnu", "moteur": "Moteur de recherche", "assistant": "Assistant conversationnel", "linkedin": "LinkedIn",
        "facebook": "Facebook", "x": "X", "autre_reseau": "Autre réseau ou messagerie", "presse": "Site de presse", "autre": "Autre site",
        "interne": "Le site lui-même"}),
    "affichage": ("Affichage choisi dans le sélecteur", {"sujet": "Sujet", "rangees": "Rangées", "carte": "Carte", "liste": "Liste"}),
    "fiche": ("Fiches ouvertes", {"proposition": "Proposition", "pastille": "Pastille (candidat sur un thème)", "candidat": "Candidat",
                                  "theme": "Thème (tous les candidats)"}),
    "source": ("Retour au texte", {"document": "Document source ouvert", "passage": "Passage complet déplié"}),
    "recherche": ("Recherches lancées (sans leur texte)", {"mots": "Par les mots", "sens": "Par le sens"}),
    "filtre": ("Filtres et réglages utilisés (sans leur valeur)", {
        "candidats": "Choix des candidats", "comparaison": "Comparaison de 2 ou 3 candidats", "themes": "Choix des thèmes",
        "sujets": "Choix des sujets", "axes": "Axes", "halo": "Halo", "propositions": "Nombre de propositions", "options": "Options d’affichage",
        "poids": "Poids des axes", "tri": "Tri de la liste"}),
    "partage": ("Partage", {"lien": "Lien de la vue copié"}),
    "noms_masques": ("Noms masqués", {"active": "Activés", "desactive": "Désactivés"}),
    "rubrique": ("Rubriques ouvertes depuis la carte", {
        "avertissement": "Avertissement", "methode": "Méthode", "coulisses": "Coulisses", "journal": "Journal", "sources": "Sources",
        "contribuer": "Contribuer", "mentions": "Mentions légales"}),
    "outil": ("Aides et vues", {"visite": "Visite guidée lancée", "aide": "Aide « Qu’est-ce que c’est ? »", "vue_prete": "Vue prête choisie",
                                "vue_mienne": "Vue enregistrée reprise", "vue_enregistree": "Vue enregistrée"}),
    "accueil": ("Portes de l’accueil", {
        "chercher": "Sujet", "rangees": "Rangées", "carte": "Carte", "lire": "Lire un programme", "comparer": "Comparer", "visite": "Visite guidée"}),
}
assert {e: set(v[1]) for e, v in SECTIONS.items()} == {e: set(v) for e, v in MS.EVENEMENTS.items()}, "libelles a mettre a jour"
CARTE = ("accueil", "vue_precise", "rubrique")  # chargements de la constellation : base des taux d'usage
MOIS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")
JOURS = ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim.")


SEUIL_TAUX = 100  # en dessous, une proportion ne veut rien dire : « — »


def montrer(n: int, espace: str = "\u202f") -> str:
    """Nombre exact, milliers separes ; la console Windows (cp1252) veut une espace ordinaire."""
    return f"{max(0, int(n)):,}".replace(",", espace)


def court(j: str) -> str:
    d = date.fromisoformat(j)
    return f"{d.day} {MOIS[d.month - 1]}"


def long(j: str) -> str:
    d = date.fromisoformat(j)
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]} {d.year}"


def periode(data: dict, jours: int, fin: str | None = None) -> list[str]:
    connus = sorted(data["jours"])
    fin = fin or (connus[-1] if connus else date.today().isoformat())
    f = date.fromisoformat(fin)
    return [(f - timedelta(days=i)).isoformat() for i in range(jours - 1, -1, -1)]


def totaux(data: dict, jours: list[str]) -> Counter:
    t: Counter = Counter()
    for j in jours:
        t.update({k: int(n) for k, n in data["jours"].get(j, {}).items()})
    return t


def somme(t: Counter, evenement: str, valeur: str | None = None, appareil: str | None = None) -> int:
    total = 0
    for cle, n in t.items():
        e, v, a = cle.split(".")
        if e == evenement and (valeur is None or v == valeur) and (appareil is None or a == appareil):
            total += n
    return total


def demo(fin: date | None = None, jours: int = 70, graine: int = 2027) -> dict:
    """Totaux FICTIFS, pour voir le tableau de bord avant toute collecte (jamais ecrits dans donnees/)."""
    hasard, fin = random.Random(graine), fin or date.today()
    poids = {
        "vue": {"accueil": 50, "vue_precise": 22, "rubrique": 3, "candidats": 4, "candidat": 9, "candidat_theme": 4, "themes": 2,
                "theme": 2, "sujet": 4, "presse": .5, "autre": .1},
        "provenance": {"direct": 46, "moteur": 24, "assistant": 2, "linkedin": 9, "facebook": 6, "x": 3, "autre_reseau": 4, "presse": 5,
                       "autre": 1},
        "affichage": {"sujet": 22, "rangees": 14, "carte": 9, "liste": 5}, "fiche": {"proposition": 60, "pastille": 18, "candidat": 25, "theme": 9},
        "source": {"document": 9, "passage": 14}, "recherche": {"mots": 16, "sens": 5},
        "filtre": {"candidats": 20, "comparaison": 7, "themes": 9, "sujets": 15, "axes": 8, "halo": .5, "propositions": 1, "options": 2,
                   "poids": .3, "tri": 3},
        "partage": {"lien": 2}, "noms_masques": {"active": 1.5, "desactive": .6},
        "rubrique": {"avertissement": 2, "methode": 4, "coulisses": 1, "journal": 1.2, "sources": 1.5, "contribuer": .5, "mentions": .4},
        "outil": {"visite": 3, "aide": 2, "vue_prete": 4, "vue_mienne": .3, "vue_enregistree": .2},
        "accueil": {"chercher": 8, "rangees": 3, "carte": 7, "lire": 5, "comparer": 3, "visite": 2},
    }
    appareils = {"mobile": .55, "tablette": .07, "ordinateur": .38}
    data = {**MS.vide(), "fictif": True, "jours": {}}
    for i in range(jours):
        j = fin - timedelta(days=jours - 1 - i)
        base = (40 + 3.2 * i) * (0.72 if j.weekday() >= 5 else 1) * hasard.uniform(.8, 1.2) * (2.4 if i == jours - 12 else 1)
        jour: Counter = Counter()
        for evenement, valeurs in poids.items():
            echelle = base / 100
            for v, p in valeurs.items():
                for a, part in appareils.items():
                    n = round(hasard.gauss(1, .15) * echelle * p * part)
                    if n > 0:
                        jour[f"{evenement}.{v}.{a}"] = n
        data["jours"][j.isoformat()] = dict(jour)
    return data


def liste(titre: str, valeurs: list[tuple[str, int]], base: int | None = None, suite: str = "") -> str:
    """Une barre par valeur, la plus grande d'abord ; « pour 100 » si `base` est donnee."""
    maxi = max([n for _, n in valeurs] + [1])
    lignes = []
    for libelle, n in sorted(valeurs, key=lambda x: -x[1]):
        taux = f"{100 * n / base:.0f}" if base and base >= SEUIL_TAUX and n else "—"
        info = f"{libelle} : {montrer(n)}" + (f", {taux} pour 100 chargements de la carte" if taux != "—" else "")
        lignes.append(f'<li title="{html.escape(info)}"><span class="lib">{html.escape(libelle)}</span>'
                      f'<span class="piste"><span class="barre" style="width:{100 * n / maxi:.1f}%"></span></span>'
                      f'<span class="val">{montrer(n)}</span>' + (f'<span class="taux">{taux}</span>' if base is not None else "") + "</li>")
    entete = '<li class="tete"><span></span><span></span><span class="val">nombre</span><span class="taux">pour 100</span></li>' if base is not None else ""
    return f'<section class="carte"><h2>{html.escape(titre)}</h2><ol class="barres">{entete}{"".join(lignes)}</ol>{suite}</section>'


def barres(t: Counter, evenement: str, base: int | None) -> str:
    titre, libelles = SECTIONS[evenement]
    detail = "".join(f"<tr><th>{html.escape(libelles[v])}</th>" + "".join(f"<td>{montrer(somme(t, evenement, v, a))}</td>" for a in APPAREILS)
                     + "</tr>" for v in libelles)
    tableau = (f'<details><summary>Par appareil</summary><table><tr><th></th>{"".join(f"<th>{n}</th>" for n in APPAREILS.values())}</tr>'
               f"{detail}</table></details>")
    return liste(titre, [(libelles[v], somme(t, evenement, v)) for v in libelles], base, tableau)


def evolution(data: dict, jours: list[str]) -> str:
    """Chargements de pages par jour : une barre par jour, une infobulle, et le tableau des jours dans un repli."""
    valeurs = [(j, somme(totaux(data, [j]), "vue")) for j in jours]
    larg, haut, gauche, bas = 760, 190, 44, 24
    maxi = max([n for _, n in valeurs] + [4])
    ordre = 10 ** math.floor(math.log10(maxi / 3))
    pas = next(m * ordre for m in (1, 2, 5, 10) if maxi / (m * ordre) <= 4)  # graduations rondes, quatre au plus
    haut_axe = math.ceil(maxi / pas) * pas
    w = (larg - gauche) / len(valeurs)
    y = lambda n: haut - bas - (haut - bas - 8) * n / haut_axe  # noqa: E731
    svg = [f'<svg viewBox="0 0 {larg} {haut}" role="img" aria-label="Chargements de pages par jour">']
    for k in range(0, round(haut_axe / pas) + 1):
        v = pas * k
        svg.append(f'<line class="grille" x1="{gauche}" x2="{larg}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text class="axe" x="{gauche - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{montrer(int(v)) if v else 0}</text>')
    for i, (j, n) in enumerate(valeurs):
        x, h = gauche + i * w + 1, max(0.0, y(0) - y(n))
        parts = ", ".join(f"{nom.lower()} {montrer(somme(totaux(data, [j]), 'vue', None, a))}" for a, nom in APPAREILS.items())
        info = f"{long(j)} : {montrer(n)} chargements ({parts})"
        svg.append(f'<g class="jour" data-info="{html.escape(info)}"><rect class="cible" x="{x - 1:.1f}" y="0" width="{w:.1f}" height="{haut - bas}"/>'
                   f'<rect class="colonne" x="{x:.1f}" y="{y(n):.1f}" width="{max(1.0, w - 2):.1f}" height="{h:.1f}" rx="1.5"/></g>')
        if date.fromisoformat(j).weekday() == 0 or i == 0:
            svg.append(f'<text class="axe" x="{x:.1f}" y="{haut - 6}">{court(j)}</text>')
    svg.append("</svg>")
    lignes = "".join(f"<tr><th>{long(j)}</th><td>{montrer(n)}</td></tr>" for j, n in reversed(valeurs))
    return ('<section class="carte large"><h2>Chargements de pages par jour</h2><div class="graphe">' + "".join(svg)
            + '<div class="bulle" hidden></div></div>'
            f'<details><summary>Tableau des jours</summary><table><tr><th>Jour</th><th>Chargements</th></tr>{lignes}</table></details></section>')


def tuile(titre: str, valeur: str, note: str = "") -> str:
    return f'<div class="tuile"><span class="t">{html.escape(titre)}</span><b>{valeur}</b><span class="n">{html.escape(note)}</span></div>'


def page(data: dict, jours: int, genere: datetime, theme: str | None = None, integre: bool = False) -> str:
    """Page complete. `theme` (light, dark) force le theme ; `integre` : sans titre ni marges, pour l'onglet du tableau de bord."""
    ici = periode(data, jours)
    avant = periode(data, jours, (date.fromisoformat(ici[0]) - timedelta(days=1)).isoformat())
    t, t0 = totaux(data, ici), totaux(data, avant)
    vues, vues0 = somme(t, "vue"), somme(t0, "vue")
    carte = sum(somme(t, "vue", v) for v in CARTE)
    mobile = somme(t, "vue", None, "mobile")
    part_mobile = f"{100 * mobile / vues:.0f} %" if vues >= SEUIL_TAUX else "—"
    tuiles = [
        tuile("Chargements de pages", montrer(vues), f"période précédente : {montrer(vues0)}" if vues0 else "pas de période précédente"),
        tuile("Par jour, en moyenne", montrer(round(vues / jours)), f"sur {jours} jours"),
        tuile("Sur téléphone", part_mobile, "des chargements"),
        tuile("Fiches ouvertes", montrer(somme(t, "fiche")), f"recherches : {montrer(somme(t, 'recherche'))}"),
        tuile("Documents sources ouverts", montrer(somme(t, "source", "document")), f"passages dépliés : {montrer(somme(t, 'source', 'passage'))}"),
    ]
    blocs = [barres(t, e, None) for e in ("vue", "provenance")]
    blocs += [barres(t, e, carte) for e in ("affichage", "fiche", "source", "recherche", "filtre", "partage", "noms_masques",
                                            "rubrique", "outil", "accueil")]
    appareils = liste("Appareils (chargements)", [(nom, somme(t, "vue", None, a)) for a, nom in APPAREILS.items()],
                      suite='<p class="sous" style="margin:8px 0 0">D’après la largeur de la fenêtre et le type de pointeur.</p>')
    fictif = ('<p class="fictif">DONNÉES FICTIVES : page de démonstration (rapport_mesure_2027.py --demo), aucun visiteur réel.</p>'
              if data.get("fictif") else "")
    jours_connus = sorted(data["jours"])
    etendue = f"{long(jours_connus[0])} au {long(jours_connus[-1])}" if jours_connus else "aucune donnée"
    attr = f' data-theme="{theme}"' if theme in ("light", "dark") else ""
    titre = "" if integre else "<h1>Mesure d’audience · Atlas des programmes</h1>\n"
    return f"""<!doctype html>
<html lang="fr"{attr}{' class="integre"' if integre else ""}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Mesure d’audience · Atlas des programmes (privé)</title>
<style>
:root {{ color-scheme: light; --fond:#f2eee4; --carte:#fbf9f3; --piste:#ebe6d9; --ligne:#d6cebd; --encre:#1d1b17; --encre2:#4f4b43;
  --pale:#6b655a; --barre:#4f4b43; --alerte:#7a3b12; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ color-scheme: dark; --fond:#161412; --carte:#1e1b18; --piste:#29251f;
  --ligne:#3b3630; --encre:#efe9dd; --encre2:#c5bdae; --pale:#978f81; --barre:#c5bdae; --alerte:#e8b38c; }} }}
:root[data-theme="dark"] {{ color-scheme: dark; --fond:#161412; --carte:#1e1b18; --piste:#29251f; --ligne:#3b3630; --encre:#efe9dd;
  --encre2:#c5bdae; --pale:#978f81; --barre:#c5bdae; --alerte:#e8b38c; }}
.integre body {{ background:transparent; }} .integre main {{ padding:0 0 8px; max-width:none; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--fond); color:var(--encre); font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }}
main {{ max-width:1180px; margin:0 auto; padding:24px 20px 48px; }}
h1 {{ font:600 24px/1.2 Georgia,serif; margin:0 0 4px; }} h2 {{ font:600 16px/1.3 Georgia,serif; margin:0 0 10px; }}
.sous {{ color:var(--encre2); margin:0 0 16px; }} .fictif {{ border:2px solid var(--alerte); color:var(--alerte); padding:8px 12px; border-radius:10px; font-weight:600; }}
.tuiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:10px; margin:16px 0; }}
.tuile {{ background:var(--carte); border:1px solid var(--ligne); border-radius:12px; padding:10px 12px; display:flex; flex-direction:column; gap:2px; }}
.tuile .t {{ color:var(--encre2); font-size:12.5px; }} .tuile b {{ font:600 26px/1.15 Georgia,serif; font-variant-numeric:tabular-nums; }}
.tuile .n {{ color:var(--pale); font-size:12px; }}
.grille-cartes {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:12px; }}
.carte {{ background:var(--carte); border:1px solid var(--ligne); border-radius:12px; padding:14px 16px; }} .large {{ grid-column:1/-1; }}
ol.barres {{ list-style:none; margin:0; padding:0; }}
ol.barres li {{ display:grid; grid-template-columns:minmax(120px,46%) 1fr 54px 52px; align-items:center; gap:8px; padding:3px 0; }}
ol.barres li.tete {{ color:var(--pale); font-size:11.5px; }} .lib {{ color:var(--encre); }}
.piste {{ height:12px; background:var(--piste); border-radius:4px; overflow:hidden; }}
.barre {{ display:block; height:100%; background:var(--barre); border-radius:0 4px 4px 0; }}
.val, .taux {{ text-align:right; font-variant-numeric:tabular-nums; }} .taux {{ color:var(--encre2); }}
details {{ margin-top:8px; color:var(--encre2); }} summary {{ cursor:pointer; font-size:12.5px; }}
table {{ border-collapse:collapse; margin-top:6px; font-size:12.5px; }} th, td {{ padding:3px 10px 3px 0; text-align:left; }}
td {{ text-align:right; font-variant-numeric:tabular-nums; }} tr + tr th, tr + tr td {{ border-top:1px solid var(--ligne); }}
.graphe {{ position:relative; overflow-x:auto; }} svg {{ width:100%; min-width:560px; height:auto; display:block; }}
svg .grille {{ stroke:var(--ligne); stroke-width:1; }} svg .axe {{ fill:var(--pale); font-size:11px; }}
svg .colonne {{ fill:var(--barre); }} svg .cible {{ fill:transparent; }} svg .jour:hover .colonne, svg .jour:focus .colonne {{ fill:var(--encre); }}
.bulle {{ position:absolute; pointer-events:none; background:var(--encre); color:var(--carte); padding:6px 9px; border-radius:8px; font-size:12.5px;
  max-width:300px; transform:translate(-50%,-110%); }}
.limites {{ color:var(--encre2); }} .limites li {{ margin:4px 0; }}
</style></head><body><main>
{titre}<p class="sous">Privé, sur ce PC. Période : {long(ici[0])} au {long(ici[-1])} ({jours} jours). Données conservées : {etendue}.
Généré le {genere:%d/%m/%Y à %H h %M}.</p>
{fictif}
<div class="tuiles">{"".join(tuiles)}</div>
<div class="grille-cartes">
{evolution(data, ici)}
{"".join(blocs[:2])}
{appareils}
{"".join(blocs[2:])}
<section class="carte large limites"><h2>Ce que ces chiffres ne disent pas</h2><ul>
<li>Ce sont des <b>chargements de pages</b> et des <b>gestes</b>, pas des personnes : sans identifiant, ni visiteurs uniques, ni sessions, ni parcours, ni taux de retour.</li>
<li>« Pour 100 » rapporte un usage aux chargements de la carte (accueil, carte avec réglages, rubrique), pas à des visiteurs ; il n’est donné qu’à partir d’une centaine de chargements.</li>
<li>Ne sont pas comptés : les navigateurs qui demandent à ne pas être suivis (DNT, GPC), ceux qui ont refusé, sans JavaScript, ou qui bloquent la mesure, les robots qui n’exécutent pas la page, et les envois au-delà de 60 par minute depuis une même adresse (réseau d’entreprise ou d’école).</li>
<li>La navigation d’une page du site à une autre apparaît en « accès direct » (le site n’envoie pas de référent) ; une recherche par les mots compte une fois, jusqu’à ce que le champ soit vidé.</li>
<li>Un filtre ou un affichage ne compte que s’il vient de sa commande, au plus une fois toutes les deux secondes ; ce qu’une vue prête ou un lien change n’est pas compté comme un filtre.</li>
</ul></section>
</div></main>
<script>
(() => {{
  const g = document.querySelector(".graphe"), bulle = g && g.querySelector(".bulle");
  if (!g) return;
  for (const j of g.querySelectorAll(".jour")) {{
    j.setAttribute("tabindex", "0");
    const montrer = () => {{ const r = j.getBoundingClientRect(), o = g.getBoundingClientRect();
      bulle.textContent = j.dataset.info; bulle.hidden = false; bulle.style.left = (r.left + r.width / 2 - o.left) + "px"; bulle.style.top = "40px"; }};
    j.addEventListener("pointerenter", montrer); j.addEventListener("focus", montrer);
    j.addEventListener("pointerleave", () => bulle.hidden = true); j.addEventListener("blur", () => bulle.hidden = true);
  }}
}})();
</script></body></html>
"""


def absent(fichier: Path, integre: bool = False) -> str:
    """Page affichee quand aucun total n'a encore ete rapporte du VPS."""
    return ('<!doctype html><html lang="fr"' + (' class="integre"' if integre else "") + '><head><meta charset="utf-8">'
            '<meta name="robots" content="noindex, nofollow"><title>Mesure d’audience (privé)</title>'
            '<style>body{margin:0;font:14px/1.5 system-ui,sans-serif;color:#4f4b43}p{margin:12px 0}'
            '@media (prefers-color-scheme: dark){body{color:#c5bdae}}.integre body{background:transparent}</style></head><body>'
            f'<p>Aucun total dans <code>{html.escape(str(fichier))}</code> : la mesure n’a encore rien compté, '
            'ou <code>deploiement\\synchroniser.ps1</code> ne l’a pas rapporté sur ce PC. '
            'Cocher « Données fictives » pour voir le tableau de bord.</p></body></html>')


def resume(data: dict, jours: int) -> list[str]:
    t = totaux(data, periode(data, jours))
    lignes = [f"Mesure d'audience, {jours} derniers jours{' (DONNEES FICTIVES)' if data.get('fictif') else ''} : "
              f"{montrer(somme(t, 'vue'), ' ')} chargements de pages."]
    for e in ("provenance", "affichage", "fiche", "recherche"):
        meilleurs = sorted(MS.EVENEMENTS[e], key=lambda v: -somme(t, e, v))[:3]
        lignes.append(f"  {e} : " + ", ".join(f"{v} {montrer(somme(t, e, v), ' ')}" for v in meilleurs))
    return lignes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", type=Path, default=Path("."))
    parser.add_argument("--fichier", type=Path, help=f"Totaux a lire (defaut : {MS.FICHIER})")
    parser.add_argument("--jours", type=int, default=28)
    parser.add_argument("--sortie", type=Path, help="Page a ecrire (defaut : runs/mesure_audience_<date>.html)")
    parser.add_argument("--demo", action="store_true", help="Donnees FICTIVES, pour voir le tableau de bord")
    args = parser.parse_args()
    if args.jours < 1:
        parser.error("--jours doit etre positif.")
    if args.demo:
        data = demo()
    else:
        fichier = args.fichier or args.racine / MS.FICHIER
        if not fichier.is_file():
            print(f"Aucun total dans {fichier} : la mesure n'a encore rien compte, ou synchroniser.ps1 ne l'a pas rapporte.")
            return 1
        data = MS.lire(fichier)
    sortie = args.sortie or args.racine / "runs" / f"mesure_audience_{'demo' if args.demo else date.today().isoformat()}.html"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(page(data, args.jours, datetime.now()), encoding="utf-8")
    print("\n".join(resume(data, args.jours)))
    print(f"Tableau de bord : {sortie}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
