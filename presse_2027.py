"""Construit l'espace presse et les données ouvertes à partir du seul export public.
Exécution locale sans réseau : python presse_2027.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from string import Template

import pages_candidats_2027 as PC
from serveur_constellation_2027 import EXPORT, FICHIERS, PAGE, RESSOURCES_PRESSE

DOSSIER = "diffusion-atlas"
# Images, versions légères affichées dans la page, vidéo et son image d'attente : refaites par captures_presse_2027.py, avec leur
# date et le corpus qu'elles montrent.
MEDIAS = tuple(nom for nom, mime in RESSOURCES_PRESSE.items() if mime.startswith(("image/", "video/")))
MODELE = "web/presse_2027.html"
CAPTURES = "visuels-presse/captures.json"
ENTREES = (MODELE, CAPTURES, *(f"visuels-presse/{nom}" for nom in MEDIAS))
AXES_STABLES = ("eco", "soc", "sov", "ouverture", "ecolo", "inst", "inter", "defense")
AXES_REVENUS = ("revenu_position", "revenu_effet", "revenu_redistrib")
AXES = AXES_STABLES + AXES_REVENUS
# Schéma 3 : trois colonnes supplémentaires à la fin ; toutes les colonnes du schéma 2 sont conservées.
SCHEMA_DIFFUSION = 3
REVENU_PAR_DEUX_LECTEURS = "deux_lecteurs"
DESCRIPTION_REVENUS = {
    "revenu_position": "Ménages visés (axe expérimental Q3), de -100 (ménages modestes) à 100 (très hauts revenus). La position des deux lecteurs doit différer de 25 points au plus.",
    "revenu_effet": "Gain ou perte (axe expérimental Q3), de -100 (les ménages concernés perdent fortement) à 100 (ils gagnent fortement). Les deux lecteurs doivent s’accorder sur le sens.",
    "revenu_redistrib": "Redistribution (axe expérimental Q3), de -100 (effet vers les modestes) à 100 (effet vers les aisés). Les deux lecteurs doivent s’accorder sur le sens.",
}
RESERVE_REVENUS = " Dans Q3, les deux lecteurs doivent identifier un effet ; la valeur est la moyenne des deux notes. Valeur vide/null : aucun effet identifié, manque d’accord, ou grille non concernée ; ce n’est pas une preuve d’absence d’effet."

LICENCE = "https://www.etalab.gouv.fr/licence-ouverte-open-licence/"
CHAMPS = {
    "version": "Identifiant de l’instantané, commun aux deux fichiers.",
    "genere_le": "Horodatage ISO 8601 du corpus public.",
    "id": "Identifiant de la proposition, à utiliser pour comparer les versions.",
    "candidat_id": "Identifiant du candidat dans l’Atlas.",
    "candidat": "Nom public du candidat.",
    "mouvement": "Mouvement indiqué dans l’Atlas.",
    "statut_candidature": "declare ou retire à la date du corpus. Pour exclure les retraits, filtrer sur declare.",
    "date_retrait": "Date du retrait, si connue.",
    "theme_id": "Identifiant du thème, qui est la catégorie du sujet. Vide pour un passage sans mesure.",
    "theme": "Libellé du thème.",
    "sujet_id": "Identifiant du sujet précis, quand il existe.",
    "sujet": "Libellé du sujet.",
    "role": "principale, reprise, incluse, sans_mesure ou a_classer. Pour compter, filtrer sur principale. Voir ci-dessous.",
    "compte_avec": "Identifiant de la proposition principale, pour une reprise ou une fiche incluse.",
    "titre": "Titre synthétique de la proposition.",
    "resume": "Résumé de la proposition, à vérifier dans le document cité. Ce n’est pas une citation.",
    "origine_resume": "Auteur du résumé : modele (automatique) ou campagne (texte de la campagne, à lui attribuer). Vide si inconnu.",
    "date_validation_resume": "Date à laquelle une personne a validé un résumé revu à la main. Ne concerne ni le titre ni les axes.",
    "source": "Titre du document ou de la prise de parole.",
    "url_source": "Adresse publique de la source, quand elle est disponible.",
    "page_source": "Numéro de page, si connu.",
    "date_source": "Date associée à la source. Elle peut être partielle, par exemple 2026-10.",
    "url_fiche": "Lien vers la proposition et sa citation dans l’Atlas à la date du corpus.",
    "derniere_version_le": "Date de dernière version connue, y compris si une révision est en attente.",
    "etat_publication": "Badge de la fiche ou sans_badge. Voir les définitions ci-dessous.",
    "date_validation_humaine": "Date de validation humaine enregistrée pour la version publiée, si disponible.",
}
ETATS = {
    "non_relue": "Proposition publiée avant relecture.",
    "en_revision": "Version publique précédente conservée pendant la révision.",
    "non_reprise": "Proposition absente de la dernière extraction et conservée dans l’historique public.",
    "sans_badge": "Aucun badge de publication. Cela ne garantit aucune validation humaine.",
}
ROLES = {
    "principale": "Proposition affichée sur la carte et prise en compte dans les chiffres.",
    "reprise": "La même mesure, répétée ailleurs par le même candidat. Déjà comptée avec compte_avec.",
    "incluse": "Partie d’une mesure plus large. Déjà comptée avec compte_avec.",
    "sans_mesure": "Principe, constat ou objectif sans mesure précise. Jamais compté.",
    "a_classer": "Proposition récente, sans sujet pour l’instant. Pas encore comptée.",
}


def empreinte(fichier: Path) -> str:
    with fichier.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ecrire_json(fichier: Path, objet: dict) -> None:
    fichier.write_text(json.dumps(objet, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                       encoding="utf-8", newline="\n")


def cellule(x):
    if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + x
    return x


def lignes(d: dict, adresse: str, version: str):
    corpus = PC.Corpus(d)
    candidats = {c["id"]: c for c in d["candidates"]}
    themes = {t["id"]: t["label"] for t in d["themes"]}
    sujets = {s["id"]: s["label"] for s in d.get("sous_themes", [])}
    vus = set()
    revenus_q3 = (d.get("meta", {}).get("formules_q2") or {}).get("revenus") == REVENU_PAR_DEUX_LECTEURS
    for p in d["proposals"]:
        if not p["id"] or p["id"] in vus:
            raise ValueError(f"Identifiant absent ou dupliqué : {p['id']}")
        vus.add(p["id"])
        c = candidats[p["c"]]
        etat = p.get("badge") or "sans_badge"
        if etat not in ETATS or c["status"] not in ("declare", "retire"):
            raise ValueError(f"Statut à documenter pour {p['id']}")
        role, vers = p.get("ro") or "principale", corpus.porteuse(p["id"])
        if role not in ROLES:
            raise ValueError(f"Rôle à documenter pour {p['id']}")
        if role in ("reprise", "incluse") and not vers:
            role = "sans_mesure"   # répétition d'un passage sans mesure : rien à quoi la compter, comme sur la page du candidat
        # une fiche rattachée se lit sous sa proposition principale, un passage sans mesure sur la page du candidat
        page = f"{vers['c']}/{vers['t']}" if vers else p["c"]
        yield {
            "version": version, "genere_le": d["meta"]["genere_le"], "id": p["id"],
            "candidat_id": p["c"], "candidat": c["name"], "mouvement": c.get("movement"),
            "statut_candidature": c["status"], "date_retrait": (c.get("retrait") or {}).get("date"),
            "theme_id": p.get("t"), "theme": themes[p["t"]] if p.get("t") else None, "sujet_id": p.get("st"),
            "sujet": sujets.get(p.get("st")), "role": role, "compte_avec": vers["id"] if vers and role != "principale" else None,
            "titre": p["title"], "resume": p.get("desc"),
            "origine_resume": p.get("ds"), "date_validation_resume": p.get("dv"),
            "source": p.get("src"), "url_source": p.get("url"), "page_source": p.get("page"),
            "date_source": p.get("date"), "url_fiche": f"{adresse}candidats/{page}#{p['id']}",
            "derniere_version_le": p.get("maj"), "etat_publication": etat,
            "date_validation_humaine": (p.get("lec") or {}).get("val") or None,
            **{f"axe_{a}": (p.get("v") or {}).get(a) for a in AXES_STABLES},
            **{f"axe_{a}": (p.get("v") or {}).get(a) if revenus_q3 else None for a in AXES_REVENUS},
        }


def dictionnaire(schema: dict) -> dict:
    champs = CHAMPS.copy()
    for axe in AXES_STABLES:
        s = schema[axe]
        bas, haut = s["range"]
        champs["axe_" + axe] = f"{s['label']} de {bas} ({s['low_label']}) à {haut} ({s['high_label']})."
    for axe in AXES_REVENUS:
        champs["axe_" + axe] = DESCRIPTION_REVENUS[axe] + RESERVE_REVENUS
    return champs


def guide(meta: dict, champs: dict) -> str:
    def liste(obj):
        return "\n".join(f"  {k} — {v}" for k, v in obj.items())

    return f"""ATLAS DES PROGRAMMES  ·  PRÉSIDENTIELLE FRANÇAISE 2027
Corpus du {meta['genere_le']}  ·  Version {meta['version']}  ·  Schéma {meta['schema']}
{meta['propositions']} propositions, candidatures retirées incluses ({meta['lignes']} lignes)
{meta['site']}presse

Lecture
Une ligne par fiche publiée. Le champ role distingue les propositions principales, seules
comptées par l’Atlas, des répétitions, des parties d’une mesure plus large et des passages
sans mesure. Pour compter ou comparer, garder role = principale. Le CSV est en UTF-8 avec BOM, séparateur point-virgule,
guillemets doubles. Les textes pouvant être interprétés comme des formules sont préfixés
par une apostrophe dans le CSV. Le JSON conserve le texte d’origine dans propositions,
avec meta, champs, roles et etats à la racine. Une cellule vide ou null indique une valeur
inconnue ou sans objet. Zéro est une valeur. Les dates suivent le format ISO 8601.
Le fichier manifest.json fournit les empreintes SHA-256 des fichiers de cette version.
Le schéma 3 conserve toutes les colonnes du schéma 2, et ajoute en fin de ligne trois
champs expérimentaux Q3 : axe_revenu_position, axe_revenu_effet, axe_revenu_redistrib.
Les cinq classes de revenu ont le même poids, même si leurs effectifs diffèrent.
Ces indicateurs ne sont ni des prévisions de revenu ni intégrés aux axes économie ou gauche-droite.

Précautions
Les modèles d’IA résument et classent les textes. Les axes décrivent chaque mesure
avant agrégation. La carte applique des filtres et des calculs supplémentaires.
La quantité de texte disponible varie selon les candidatures. Compter les lignes
ne suffit donc pas à établir les priorités d’un candidat. Vérifier la source avant citation.
Certains textes sont antérieurs à la campagne ou sans date. Vérifier que la proposition
est toujours défendue pour 2027 avant de l’attribuer au programme actuel.
Les documents et extraits originaux restent soumis aux droits de leurs auteurs.

Une nouvelle analyse peut modifier les textes, les notes et les statuts. Comparer les
identifiants entre deux exports en conservant les deux fichiers. Une proposition peut
aussi disparaître, par exemple après fusion. Une nouvelle lecture automatique ne vaut
pas validation humaine. Seule date_validation_humaine indique une validation enregistrée.

Champs
{liste(champs)}

Rôles
{liste(ROLES)}

États de publication
{liste(ETATS)}

Réutilisation des données de l’Atlas sous Licence Ouverte 2.0
{LICENCE}
Crédit suggéré — {meta['credit']}
Méthode — {meta['site']}#methode
Journal — {meta['site']}#journal
Corrections — contact@atlasdesprogrammes.fr
"""


def minutes(secondes: float) -> str:
    m, s = divmod(round(secondes), 60)
    return " ".join([*([f"{m}\u00a0min"] if m else []), *([f"{s}\u00a0s"] if s or not m else [])])


def deroule(captures: dict) -> str:
    """Ce que montre la vidéo, en texte : ses légendes et leur instant (elle n'a pas de son)."""
    return "".join(f"<li><span>{int(t) // 60}:{int(t) % 60:02}</span> {PC.e(texte)}</li>"
                   for t, texte in (captures.get("video") or {}).get("legendes") or [])


def relecture_au_hasard(export: dict) -> str:
    """Résultat de la relecture d'un échantillon tiré au hasard, avec les chiffres et la réserve de la page Coulisses."""
    r = export["meta"].get("relecture_aleatoire") or {}
    if not r.get("publiable"):
        return ""
    g, f = r["global"], r["fidelite"]
    date = f" du {PC.date_fr(r['genere_le'])}" if r.get("genere_le") else ""
    historique = (f"<p><b>Contrôle historique Q2{date}.</b> Un échantillon de {PC.nb(r['relues'])} propositions tirées au hasard a été relu à l’aveugle. "
                  f"Le résumé était fidèle à la citation pour {f['fideles']} d’entre elles. Les réponses de Q2 vérifiées sur le sens, la portée et les effets des mesures "
                  f"étaient justes dans {g['justes']} cas sur {g['lues']} ({round(100 * g['justes'] / g['lues'])}\u00a0%). "
                  "Ce résultat concerne l’ancienne grille Q2, pas la fiabilité des notations Q3. "
                  '<a href="/#coulisses">Voir le détail de la relecture</a>.</p>')
    if (export["meta"].get("formules_q2") or {}).get("revenus") == REVENU_PAR_DEUX_LECTEURS:
        historique += ("<p><b>Contrôles Q3.</b> La nouvelle grille a fait l’objet de vérifications distinctes. Lors du contrôle ciblé des revenus du 1er janvier 2027, "
                       "l’effet sur les ménages a été confirmé par une personne dans 25 cas sur 28 où les deux lecteurs en voyaient un. "
                       "Ce contrôle ne mesure pas la justesse globale de Q3. Aucun taux de fiabilité général n’est établi pour Q3. "
                       '<a href="/#methode">Voir la méthode et les limites de Q3</a>.</p>')
    return historique


def generer(racine: Path, sortie: Path, export: dict, adresse: str) -> dict:
    """Le paquet et le dossier de travail utilisent le même générateur et les mêmes URLs."""
    dossier = sortie / DOSSIER
    ressources = dossier / "presse"
    ressources.mkdir(parents=True, exist_ok=True)
    date = export["meta"]["genere_le"]
    jour = datetime.fromisoformat(date).date().isoformat()
    champs = dictionnaire(export["schema"])
    # L'empreinte porte sur les valeurs diffusées et leur définition, indépendamment du format.
    corpus = PC.Corpus(export)
    donnees = list(lignes(export, adresse, ""))
    digest = hashlib.sha256()
    for objet in (champs, ROLES, ETATS, *donnees):
        digest.update(json.dumps(objet, sort_keys=True, ensure_ascii=False).encode())
    version = jour + "-" + digest.hexdigest()[:12]
    for ligne in donnees:
        ligne["version"] = version
    comptees = [l for l in donnees if l["role"] == "principale"]   # les chiffres publiés, comme sur la carte
    roles = Counter(l["role"] for l in donnees)
    retraits = sum(c["status"] == "retire" for c in corpus.candidats.values())
    compte = Counter(l["etat_publication"] for l in comptees)
    dates = [l["date_source"] for l in comptees if l["date_source"]]
    meta = {
        "schema": SCHEMA_DIFFUSION, "version": version, "genere_le": date, "site": adresse,
        "axes_experimentaux": ["axe_" + a for a in AXES_REVENUS],
        "revenus_mode": (export["meta"].get("formules_q2") or {}).get("revenus"),
        "licence": "Licence Ouverte 2.0", "url_licence": LICENCE,
        "credit": f"Atlas des programmes, {adresse.split('://')[1].strip('/')}, données du {PC.date_fr(date)}",
        "propositions": len(comptees), "lignes": len(donnees), "fiches_rattachees": roles["reprise"] + roles["incluse"],
        "fiches_sans_mesure": roles["sans_mesure"], "fiches_a_classer": roles["a_classer"], "candidatures_en_lice": len(corpus.candidats) - retraits,
        "candidatures_retirees": retraits, "themes": len(corpus.themes_traites()), "pages_sujet": len(corpus.par_sous),
        "documents": len({s["id"] for s in corpus.sources if (s.get("ext") or 0) > 0}),
        "etats_publication": {k: compte[k] for k in ETATS},
        "validations_humaines_datees": sum(bool(l["date_validation_humaine"]) for l in comptees),
        "sans_url_source": sum(not l["url_source"] for l in comptees),
        "sans_date_source": len(comptees) - len(dates),
        "premiere_date_source": min(dates, default=None), "derniere_date_source": max(dates, default=None),
    }
    with (ressources / "atlas-2027.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(champs), delimiter=";")
        writer.writeheader()
        writer.writerows({k: cellule(v) for k, v in ligne.items()} for ligne in donnees)
    ecrire_json(ressources / "atlas-2027.json", {"meta": meta, "champs": champs, "roles": ROLES, "etats": ETATS, "propositions": donnees})
    (ressources / "LISEZ-MOI.txt").write_text(guide(meta, champs), encoding="utf-8", newline="\n")
    for nom in MEDIAS:
        shutil.copyfile(racine / "visuels-presse" / nom, ressources / nom)
    fichiers = {nom: {"url": adresse + "presse/" + nom, "octets": (ressources / nom).stat().st_size,
                      "sha256": empreinte(ressources / nom)}
                for nom in RESSOURCES_PRESSE if nom != "manifest.json"}
    ecrire_json(ressources / "manifest.json", {"meta": meta, "fichiers": fichiers})
    # taille en Mo de chaque fichier : $atlas_2027_csv, $sujet_png…
    taille = {re.sub(r"\W", "_", nom): f"{v['octets']/1e6:.1f}".replace(".", ",") for nom, v in fichiers.items()}
    captures = json.loads((racine / CAPTURES).read_text(encoding="utf-8"))
    page = Template((racine / MODELE).read_text(encoding="utf-8")).substitute(
        adresse=PC.e(adresse), tete=PC.THEME_TETE, bandeau=PC.bandeau("/presse"), style=PC.STYLE,
        date=PC.date_fr(date), version=version, credit=PC.e(meta["credit"]), licence=LICENCE,
        **{k: PC.nb(v).replace(" ", "\u202f") for k, v in meta.items() if isinstance(v, int)},
        **{k: PC.nb(compte[k]).replace(" ", "\u202f") for k in ETATS}, **taille, relecture_hasard=relecture_au_hasard(export),
        captures_le=PC.date_fr(captures["captures_le"]), captures_corpus=PC.date_fr(captures["corpus"]),
        duree=minutes((captures.get("video") or {}).get("secondes") or 0), deroule=deroule(captures))
    (dossier / "presse.html").write_text(page, encoding="utf-8", newline="\n")
    return meta


def publics() -> list[str]:
    return [FICHIERS[url][0] for url in ("/presse", *("/presse/" + n for n in RESSOURCES_PRESSE))]


def preparer(racine: Path) -> Path:
    adresse = PC.adresse_canonique((racine / FICHIERS[PAGE][0]).read_text(encoding="utf-8"))
    if not adresse:
        raise ValueError("Adresse canonique absente")
    meta = generer(racine, racine, json.loads((racine / EXPORT).read_bytes()), adresse)
    dossier = racine / DOSSIER
    page = (dossier / "presse.html").read_text(encoding="utf-8")
    polices = (racine / "web/constellation/polices.css").read_text(encoding="utf-8")
    page = page.replace('<link rel="stylesheet" href="/web/constellation/polices.css">', f"<style>{polices}</style>")
    (dossier / "apercu.html").write_text(page.replace('href="/', f'href="{adresse}'), encoding="utf-8")
    archive = dossier / f"atlas-{meta['version']}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(dossier / "apercu.html", "apercu.html")
        for nom in RESSOURCES_PRESSE:
            z.write(dossier / "presse" / nom, "presse/" + nom)
        for nom in ("jeu-de-donnees.md", "reutilisation.md", "publication.md"):
            z.write(racine / "docs/data-gouv" / nom, "data-gouv/" + nom)
    return archive


if __name__ == "__main__":
    print(preparer(Path(__file__).resolve().parent))
