"""Grille candidate (2026-12-29) : textes et formules a essayer contre Q3, jamais lus par la production.

Choix A a F d'Olivier (docs/notes/fiche_choix_grille_suivante_2027.md), acceptes comme version a tester seulement, et G (1er janvier 2027) :
une regle creee ou allegee pour les entreprises compte en Economie. `eco_marche` le disait deja, `a_eco` l'ecartait. Ce module
ne modifie ni la grille Q3, ni la base, ni un cache, et n'appelle aucun modele. Les textes partent de ceux de Q3 : chaque
changement est un remplacement exact, donc une retouche de Q3 fait echouer le module au lieu de se perdre.

    python grille_candidate_2027.py controler            # coherence des textes, des formules et des cas inventes
    python grille_candidate_2027.py ecrire               # docs/notes/grille_candidate_2027/textes.md et textes.json
    python grille_candidate_2027.py mesurer --racine .   # effets de D et du double compte F, calcules en memoire
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import essai_q2_2027 as E
import questionnaire_q2_2027 as Q2

NOM = "candidate-2"
DOSSIER = Path("docs/notes/grille_candidate_2027")

REGLE_COMMUNE = (
    " Une condition est remplie dès que la mesure change elle-même un mécanisme cité au « oui », même si elle contient aussi "
    "un élément cité au « non » : le « non » dit ce qui ne suffit pas à lui seul. Exception : ce qui est marqué « jamais ici » "
    "est lu par une autre question. Juge séparément chaque effet énoncé ; un effet qu'il faut supposer ne compte pas.")

# (condition, champ) -> texte complet
CONDITIONS = {
    ("a_soc", "question"): "La mesure change-t-elle ce que les particuliers ont le droit de faire, ou la façon dont une autorité publique "
        "les contrôle et les sanctionne ?",
    ("a_soc", "oui"): "Elle change une liberté ou une obligation des particuliers, ou un pouvoir de contrôle, de surveillance ou de sanction "
        "exercé sur eux : libertés individuelles et publiques, expression et création, mœurs, vie privée, laïcité ; discriminations, "
        "même quand l'obligation ou la sanction vise un employeur ou un bailleur ; ordre public, pouvoirs et méthodes de la police et du "
        "maintien de l'ordre (armes portées ou non et règles de leur usage, techniques d'interpellation, contrôle de la police, unité "
        "créée ou supprimée pour ses méthodes) ; peines et leur exécution (aménagements, remises, libération conditionnelle, juge de "
        "l'application des peines) ; contrôles et sanctions d'une administration (fisc, organismes sociaux) envers des particuliers ; "
        "possibilité pour les citoyens ou les associations de contester une décision publique (droit d'agir, délai pour saisir) ; "
        "règles qui décident de ce que les personnes peuvent publier, voir ou garder privé en ligne (contenus, âge minimal, anonymat, "
        "données personnelles), même quand elles s'imposent aux plateformes.",
    ("a_soc", "non"): "Ne suffit pas à lui seul : créer ou financer un service, une aide ou un accès (logement, vacances, formation, soins, "
        "culture) ; changer les effectifs, le budget, le matériel courant ou l'organisation de la police, de la justice ou de "
        "l'administration ; imposer une règle à une entreprise, une association, une collectivité ou un métier sans changer directement "
        "une liberté ou la vie privée d'un particulier ; accélérer le traitement d'un dossier ou d'un procès sans changer la possibilité "
        "de contester ; annoncer une intention, un contrôle ou une lutte contre la fraude sans dire quelle liberté change ni que des "
        "particuliers sont visés. Jamais ici : l'entrée, le séjour, l'asile, la nationalité, la rétention et l'expulsion des étrangers ; "
        "le contrôle des élus et des institutions ; le référendum, la pétition et la participation aux décisions.",
    ("a_immigration", "non"): "Elle ne change pas ces règles : elle concerne l'intégration, l'hébergement, l'aide au développement, l'emploi ou "
        "les conditions de travail, même de personnes décrites comme sans papiers, ou ne concerne pas les étrangers.",
    ("a_droits", "question"): "La mesure fait-elle dépendre l'accès d'une personne à un droit, une prestation, un emploi ou un service de sa "
        "nationalité, de son titre de séjour ou de son ancienneté de résidence ?",
    ("a_droits", "non"): "Elle s'applique à tous de la même façon. L'expression « les Français », « chaque enfant » ou « les familles » ne "
        "suffit pas sans condition explicite de nationalité ou de séjour ; si la mesure réserve vraiment l'accès aux nationaux, c'est "
        "oui. Ou elle vise des entreprises, des capitaux, des produits ou des marchés publics, et non des personnes.",
    ("a_sov", "oui"): "Elle change qui décide, ou refuse d'appliquer une décision commune : compétence transférée, partagée ou reprise ; traité "
        "ou accord commercial conclu, refusé ou quitté ; primauté du droit, dérogation ou refus d'appliquer une règle européenne ou "
        "internationale en vigueur ; façon de décider dans l'Union ; budget, emprunt, monnaie ou défense communs créés, étendus ou "
        "quittés ; droit de douane fixé par la France seule.",
    ("a_sov", "non"): "Elle se décide et s'applique en France sans toucher aux règles européennes ou internationales. Mentionner l'Europe ou une "
        "« souveraineté » (industrielle, numérique, alimentaire) ne suffit pas. Ne suffit pas non plus : appliquer une politique "
        "européenne ou demander à l'Union d'en changer le contenu sans changer qui décide (critères de la PAC, interdiction d'un "
        "produit) ; préférer des produits français ou européens dans les achats publics, sans dérogation énoncée ; rejoindre ou quitter "
        "une coopération industrielle ou scientifique entre États.",
    ("a_ecolo", "oui"): "Elle change des émissions, une pollution, l'usage des sols, de l'eau ou des ressources, la production ou la consommation "
        "d'énergie, la protection d'espèces ou de milieux. Une règle, une aide ou une procédure qui vise nommément une énergie, une "
        "pollution ou une protection compte.",
    ("a_ecolo", "non"): "Son effet sur l'environnement est nul, incertain ou très indirect. Ne suffit pas à lui seul : une procédure générale "
        "(délais, recours, simplification) dont l'effet dépend des décisions prises ensuite ; une consommation d'énergie ou de "
        "ressources qui n'est qu'une conséquence de la mesure (climatisation, centres de données) ; le bien-être animal, sans effet "
        "énoncé sur des espèces sauvages ou des milieux.",
}
# (condition, champ) -> [(texte de Q3, texte candidat)]. `a_eco` a ete calibree a part (A15) : on n'y touche que par morceaux.
RETOUCHES_CONDITIONS = {
    ("a_eco", "oui"): [
        ("impôts ou cotisations ; revenus,", "impôts, cotisations ou autre contribution obligatoire (une amende n'en est pas une) ; revenus,"),
        ("droit du travail, prix ou règles d'un marché ;",
         "droit du travail, prix ou règles d'un marché ; normes, interdictions ou autorisations imposées aux entreprises (exploitations agricoles et "
         "indépendants compris) ou allégées pour elles, même quand elles protègent l'environnement ou la santé ; contrôles et sanctions qui font "
         "respecter ces règles ;")],
    ("a_eco", "non"): [
        ("un contrôle, une peine, un organisme,",
         "un contrôle, une peine ou une amende qui vise des particuliers ou punit une discrimination, un organisme,"),
        ("une norme ou une interdiction qui protège l'environnement ou les personnes (contenus en ligne, algorithmes, encadrement des enfants), sans "
         "changer le droit du travail, un impôt, un prix, une aide ni la propriété d'une activité.",
         "une règle pour les particuliers, une école, une association ou une administration ; une règle sur ce que des particuliers peuvent faire, "
         "publier ou voir, même si une entreprise doit l'appliquer (âge minimal en ligne, contenus, données personnelles) ; un délai ou une "
         "procédure raccourcis pour tous, sans règle allégée pour les entreprises.")],
}
# (question, option ou None pour la question) -> [(texte de Q3 ou None pour tout remplacer, texte candidat)]
RETOUCHES_QUESTIONS = {
    ("soc_autorite", "inchange"): [("ou ouvre un droit sans contrôle nouveau",
        "ouvre un droit sans contrôle nouveau, ou ne contrôle et ne sanctionne que des organisations ou des professionnels")],
    ("soc_libertes", "etend"): [("droit nouveau reconnu à une minorité",
        "droit nouveau reconnu à une minorité, droit existant rendu utilisable (preuve, recours)")],
    ("soc_libertes", "inchange"): [("ou change l'organisation d'un service",
        "ou change l'organisation d'un service ; ou elle sanctionne une discrimination sans changer ce que les personnes peuvent faire, "
        "refuser, prouver ou contester ; ou deux effets énoncés de sens contraire")],
    ("soc_libertes", "restreint"): [("droit retiré à une minorité", "droit retiré à une minorité, recours fermé ou délai pour le former raccourci")],
    ("sov_niveau", "vers_europe_international"): [("intégration, ouverture commerciale", "intégration, accord commercial conclu")],
    ("sov_niveau", "equilibre"): [("Équilibre entre décision nationale et coopération",
        "Équilibre entre décision nationale et coopération, ou deux effets énoncés de sens contraire")],
    ("sov_niveau", "vers_national"): [("dérogation ou refus de règles européennes ou d'accords",
        "dérogation ou refus de règles européennes ou d'accords, droit de douane fixé par la France seule")],
    ("sov_objet", "commerce"): [("accords de libre-échange, droits de douane, préférence européenne ou nationale, marché unique",
        "accords de libre-échange, droits de douane, marché unique, dérogation aux règles communes pour une préférence nationale")],
    ("env_sens", "allege"): [(None, "Allège ou reporte des contraintes environnementales, favorise les énergies fossiles ou freine une énergie renouvelable")],
    ("env_sens", "neutre"): [(None, "Deux effets énoncés de sens contraire (freiner une énergie renouvelable pour protéger une espèce ou un milieu), "
        "ou nucléaire construit, prolongé ou fermé sans effet énoncé sur l'environnement (énergie fossile remplacée, émissions, déchets, "
        "milieu naturel)")],
    ("env_sens", "protege"): [(None, "Renforce la protection (normes, investissements, incitations, interdictions), freine les énergies fossiles ou "
        "développe une énergie renouvelable")],
    ("ecolo_voie", "nature_agriculture"): [("Nature, eau, animaux et agriculture", "Nature, eau, espèces et agriculture")],
    ("eco_marche", "encadre"): [("normes et autorisations imposées aux entreprises ;",
        "normes et autorisations imposées aux entreprises, contrôles ou sanctions renforcés pour faire respecter ces règles ;")],
    ("eco_marche", "liberalise"): [("normes et autorisations allégées pour les entreprises,",
        "normes et autorisations allégées pour les entreprises, contrôles ou sanctions allégés sur ces règles,")],
    ("eco_transfert", None): [(None, "La mesure met-elle une charge directe sur un groupe, ou lui donne-t-elle un avantage direct, entre d'un côté "
        "les ménages modestes et les salariés, de l'autre les ménages aisés, les détenteurs de capital et les entreprises ? Juge qui paie ou "
        "reçoit d'après le texte, pas qui gagne au bout du compte. Si le texte énonce un transfert d'un groupe à l'autre, il l'emporte.")],
    ("eco_transfert", "vers_modestes_ou_salaries"): [(None, "Charge directe accrue sur les entreprises, le capital ou les ménages aisés (impôt, "
        "contribution obligatoire, fin d'une exonération, salaire minimum relevé), ou avantage direct réservé aux ménages modestes ou aux "
        "salariés ; aide retirée aux seconds pour les premiers, ou plafonnée pour les plus gros bénéficiaires au profit des petits")],
    ("eco_transfert", "neutre"): [(None, "Ni l'un ni l'autre : service, investissement ou prestation ouverts à tous sans condition de ressources ; "
        "soutien réservé à une filière, un projet ou un investissement ; aide redirigée entre bénéficiaires du même groupe ; amende ; règle "
        "qui s'applique à tous, payeurs et bénéficiaires non désignés ; ou effets énoncés de sens contraire")],
    ("eco_transfert", "vers_aises_ou_entreprises"): [(None, "Charge directe accrue sur les ménages modestes ou les salariés (hausse de TVA, "
        "franchise, prestation réduite), ou avantage direct accordé aux entreprises, au capital ou aux ménages aisés (baisse d'impôt ou de "
        "cotisations, aide générale non réservée à une filière, un projet ou un investissement) ; aide retirée aux premiers pour les seconds, "
        "ou plafond supprimé au profit des plus gros bénéficiaires")],
}
LIBELLES = {"eco_transfert": "Qui paie, qui reçoit"}
# Societe : le niveau du milieu veut dire « ne touche pas cet aspect », comme en economie (choix D).
ASPECTS = (*Q2.QUESTIONS_ASPECT, "soc_autorite", "soc_libertes")
RAPPEL_ENV = (" Juge ce que la mesure vise, même si les moyens ne sont pas précisés ; le niveau du milieu est réservé aux effets "
              "énoncés de sens contraire et au nucléaire sans effet énoncé sur l'environnement.")
NUCLEAIRE = ("nucleaire_developper", "nucleaire_reduire")


def _remplacer(texte: str, morceaux: list[tuple[str | None, str]], lieu: Any) -> str:
    for avant, apres in morceaux:
        if avant is None:
            texte = apres
            continue
        if texte.count(avant) != 1:
            raise ValueError(f"Texte de Q3 introuvable ou répété dans {lieu} : {avant!r}")
        texte = texte.replace(avant, apres)
    return texte


def textes() -> tuple[dict[str, Any], dict[str, Any]]:
    """Conditions et questions candidates, construites sur des copies de celles de Q3."""
    c, q = copy.deepcopy(Q2.CONDITIONS), copy.deepcopy(Q2.QUESTIONS)
    for (nom, champ), texte in CONDITIONS.items():
        c[nom][champ] = texte
    for (nom, champ), morceaux in RETOUCHES_CONDITIONS.items():
        c[nom][champ] = _remplacer(c[nom][champ], morceaux, (nom, champ))
    for (nom, option), morceaux in RETOUCHES_QUESTIONS.items():
        if option is None:
            q[nom]["question"] = _remplacer(q[nom]["question"], morceaux, nom)
        else:
            q[nom]["options"][option] = _remplacer(q[nom]["options"][option], morceaux, (nom, option))
    for nom, libelle in LIBELLES.items():
        q[nom]["libelle"] = libelle
    return c, q


@contextmanager
def installee():
    """Le temps d'un controle ou d'un essai, dans ce processus seulement : le questionnaire candidat a la place de Q3."""
    c, q = textes()
    avant = Q2.CONDITIONS, Q2.QUESTIONS, Q2.QUESTIONS_ASPECT, E.REGLES
    Q2.CONDITIONS, Q2.QUESTIONS, Q2.QUESTIONS_ASPECT, E.REGLES = c, q, ASPECTS, E.REGLES + REGLE_COMMUNE
    try:
        yield
    finally:
        Q2.CONDITIONS, Q2.QUESTIONS, Q2.QUESTIONS_ASPECT, E.REGLES = avant


def questions_decision() -> dict[str, dict[str, Any]]:
    """Questions telles qu'un lecteur les recevrait."""
    with installee():
        out = E.questions_decision()
        out["env_sens"]["instructions"] = E.PREFIXE + Q2.QUESTIONS["env_sens"]["question"] + RAPPEL_ENV
    return out


def calculer(r: dict[str, Any], societe: bool = True, nucleaire: bool = True) -> tuple[dict[str, Any], dict[str, str]]:
    """Formules de Q3, sauf deux absences de position : Societe sans aucun sens (D), nucleaire sans effet enonce (A)."""
    v, expl = Q2.calculer(r)
    if societe and r.get("soc_autorite") == r.get("soc_libertes") == "inchange":
        v["soc"] = None
        expl.pop("soc", None)
    if nucleaire and r.get("env_sens") == "neutre" and r.get("ecolo_voie") in NUCLEAIRE:
        v["ecolo"] = None   # la voie reste : on sait que la mesure porte sur le nucleaire
        expl.pop("ecolo", None)
    return v, expl


def cas() -> list[dict[str, Any]]:
    return json.loads((Path(__file__).parent / DOSSIER / "cas_inventes.json").read_text(encoding="utf-8"))["cas"]


# --- controles --------------------------------------------------------------------------------------------------------
def signe(x: Any) -> str:
    return "." if x is None else "0" if x == 0 else "+" if x > 0 else "-"


def controler() -> list[str]:
    """Problemes trouves ; liste vide = coherent. Aucun modele n'est interroge."""
    pb, (c, q) = [], textes()
    if list(c) != list(Q2.CONDITIONS) or list(q) != list(Q2.QUESTIONS):
        pb.append("noms ou ordre des questions changés")
    pb += [f"clés d'options changées : {k}" for k in q if list(q[k]["options"]) != list(Q2.QUESTIONS[k]["options"])]
    pb += [f"champ inattendu changé : {k}.{f}" for k in q for f in q[k]
           if f not in ("options", "question", "libelle") and q[k][f] != Q2.QUESTIONS[k][f]]
    avant = json.dumps([Q2.CONDITIONS, Q2.QUESTIONS, E.REGLES], ensure_ascii=False)
    qd = questions_decision()
    if json.dumps([Q2.CONDITIONS, Q2.QUESTIONS, E.REGLES], ensure_ascii=False) != avant:
        pb.append("la grille Q3 a été modifiée en mémoire")
    if set(qd) != {k for lot in E.LOTS for k in lot} or any(len(lot) > 16 for lot in E.LOTS):
        pb.append("les trois appels ne couvrent plus toutes les questions")
    vus = set()
    for x in cas():
        r = {k: None for k in Q2.QUESTIONS} | {"degre": "notable", "levier": "obligation_ou_interdiction"} | x["reponses"]
        for k, val in x["reponses"].items():
            if val not in Q2.QUESTIONS.get(k, Q2.COMPLEMENTS.get(k, {})).get("options", {}):
                pb.append(f"{x['id']} : option inconnue {k}={val}")
        v, _ = calculer(r)
        obtenu = {a: signe(v[a]) for a in Q2.AXES if v[a] is not None}
        if obtenu != x["axes"]:
            pb.append(f"{x['id']} : attendu {x['axes']}, calculé {obtenu}")
        if x["id"] in vus:
            pb.append(f"identifiant répété : {x['id']}")
        vus.add(x["id"])
    pb += [f"{x['id']} : paire {x['paire']} absente" for x in cas() if x.get("paire") and x["paire"] not in vus]
    return pb


# --- mesures sur copie --------------------------------------------------------------------------------------------------
def _lignes(racine: Path) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """(ligne de l'export, reponses retenues, corrections humaines comprises) des propositions qui comptent. Lecture seule."""
    import base_2027 as B
    base = json.loads((racine / "donnees/base_2027.json").read_text(encoding="utf-8"))
    export = json.loads((racine / "donnees/donnees_interface_2027.json").read_text(encoding="utf-8"))
    f = racine / "donnees/decisions_2027.json"
    brut = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    par = B.decisions_par_mesure(brut["decisions"] if isinstance(brut, dict) else brut)
    mesures = {m["uid"]: m for m in base["mesures"]}
    out = []
    for p in export["proposals"]:
        if not p.get("ro"):
            m = mesures[p["id"]]
            out.append((p, Q2.reponses_retenues(m["annotation"], B.vue(m, par.get(p["id"], []))[1]["corrections"])))
    return out


def _robuste(valeurs: list[tuple[float, float]]) -> float:
    """`stats(...).trimmed` de web/constellation/rendu.js : moyenne entre les 20e et 80e centiles ponderes."""
    tri, sw = sorted(valeurs, key=lambda x: x[0]), sum(w for _, w in valeurs)

    def quantile(f: float) -> float:
        acc = 0.0
        for v, w in tri:
            acc += w
            if acc >= f * sw - 1e-9:
                return v
        return tri[-1][0]
    bas, haut = quantile(.2), quantile(.8)
    garde = [(v, w) for v, w in tri if bas <= v <= haut]
    return sum(v * w for v, w in garde) / sum(w for _, w in garde)


def _poids(p: dict[str, Any]) -> float:
    s = p.get("imp_src") or {}
    parts = [(s.get(k), w) for k, w in (("programme", .5), ("media", .25), ("votes", .25)) if s.get(k) is not None]
    return max(sum(v * w for v, w in parts) / sum(w for _, w in parts), 1) / 50 if parts else .5


def positions(lignes: list[tuple[dict[str, Any], dict[str, Any]]], notes: list[Any]) -> dict[str, tuple[float, int]]:
    """Place de chaque candidat sur un axe, comme la carte au depart : par theme, puis entre themes."""
    themes: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)
    tous: dict[tuple[str, str], list[float]] = defaultdict(list)
    for (p, _), x in zip(lignes, notes):
        k = (p["c"], p["t"])
        tous[k].append(_poids(p))
        if x is not None:
            themes[k].append((x, _poids(p)))
    par: dict[str, list[tuple[float, float]]] = defaultdict(list)
    n: Counter = Counter()
    for (c, t), vals in themes.items():
        par[c].append((_robuste(vals), sum(tous[c, t]) / len(tous[c, t]) * len(vals) ** .5))
        n[c] += len(vals)
    return {c: (_robuste(v), n[c]) for c, v in par.items()}


def double_compte(r: dict[str, Any]) -> str | None:
    """Budget public et « qui paie » dans le meme sens : un seul acte peut compter deux fois."""
    r = Q2.regle_destination(r)
    if not (r.get("eco_depense") and r.get("eco_transfert")):
        return None
    a, b = Q2.sens("eco_depense", r["eco_depense"]), Q2.sens("eco_transfert", r["eco_transfert"])
    if not a or not b:
        return None
    if a != b:
        return "sens contraires"
    return "prélèvement" if r.get("eco_destination") == "prelevement" else "dépense ou prestation"


def mesurer(racine: Path) -> dict[str, Any]:
    lignes = _lignes(racine)
    q3 = [Q2.calculer(r)[0] for _, r in lignes]
    # une fiche « en_revision » montre son ancienne ligne jusqu'a validation : l'export n'a pas encore ses notes Q3
    ecarts = sum(v[a] != p["v"].get(a) for (p, _), v in zip(lignes, q3) if p.get("badge") != "en_revision" for a in Q2.AXES)
    if ecarts:
        raise SystemExit(f"Recalcul de Q3 différent de l'export pour {ecarts} notes : mesure arrêtée.")

    def compare(axe: str, notes: list[Any]) -> dict[str, Any]:
        avant, apres = positions(lignes, [v[axe] for v in q3]), positions(lignes, notes)
        d = {c: {"avant": round(avant[c][0], 1), "apres": round(apres[c][0], 1) if c in apres else None, "n_avant": avant[c][1],
                 "n_apres": apres[c][1] if c in apres else 0} for c in avant}
        bouge = [abs(x["apres"] - x["avant"]) for x in d.values() if x["apres"] is not None]
        return {"notes_avant": sum(v[axe] is not None for v in q3), "notes_apres": sum(x is not None for x in notes),
                "notes_changees": sum(v[axe] != x for v, x in zip(q3, notes)), "mouvement_max": round(max(bouge), 1),
                "mouvement_moyen": round(sum(bouge) / len(bouge), 1), "candidats": d}

    genres = [double_compte(r) for _, r in lignes]

    def sans(question: str, choisis: tuple[str, ...]) -> list[Any]:
        milieu = {"eco_depense": "inchange", "eco_transfert": "neutre"}[question]
        return [Q2.calculer({**r, question: milieu})[0]["eco"] if g in choisis else v["eco"] for (_, r), g, v in zip(lignes, genres, q3)]
    memes = ("prélèvement", "dépense ou prestation")
    return {
        "propositions": len(lignes),
        "fiches_en_revision": sum(p.get("badge") == "en_revision" for p, _ in lignes),
        "D_societe_sans_sens": compare("soc", [calculer(r, nucleaire=False)[0]["soc"] for _, r in lignes]),
        "A_nucleaire_neutre": compare("ecolo", [calculer(r, societe=False)[0]["ecolo"] for _, r in lignes]),
        # les modeles n'ont pas relu : au plus, toutes les mesures nucleaires perdraient leur position
        "A_nucleaire_borne_haute": compare("ecolo", [None if r.get("ecolo_voie") in NUCLEAIRE else v["ecolo"] for (_, r), v in zip(lignes, q3)]),
        "F_effectifs": {"notes_eco": sum(v["eco"] is not None for v in q3), **Counter(g for g in genres if g)},
        "F_prelevements_comptes_une_fois": compare("eco", sans("eco_depense", memes[:1])),
        "F_tout_compte_une_fois": compare("eco", sans("eco_depense", memes)),
    }


# --- ecriture ----------------------------------------------------------------------------------------------------------
def empreinte() -> str:
    return hashlib.sha256(json.dumps([questions_decision(), E.REGLES + REGLE_COMMUNE], ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def ecrire(racine: Path) -> None:
    c, q = textes()
    L = ["# Grille candidate : textes complets", "", f"Écrit par `python grille_candidate_2027.py ecrire`, ne pas modifier à la main. Version `{NOM}`, empreinte "
         f"`{empreinte()[:16]}`. **À tester, pas en production** : seuls les textes différents de Q3 sont donnés ici, en entier.", "",
         "## Règle commune, ajoutée à la consigne", "", REGLE_COMMUNE.strip(), "", "## Conditions", ""]
    for k in c:
        if c[k] != Q2.CONDITIONS[k]:
            L += [f"### `{k}`", ""] + [f"- **{t}**{'' if c[k][f] != Q2.CONDITIONS[k][f] else ' (inchangé)'} : {c[k][f]}"
                                       for f, t in (("question", "Question"), ("oui", "Oui"), ("non", "Non"))] + [""]
    L += ["## Questions", ""]
    for k in q:
        a, b = q[k], Q2.QUESTIONS[k]
        if a != b:
            L += [f"### `{k}`", "", f"- **Question**{'' if a['question'] != b['question'] else ' (inchangée)'} : {a['question']}"]
            L += [f"- `{o}`{'' if t != b['options'][o] else ' (inchangé)'} : {t}" for o, t in a["options"].items()] + [""]
    L += ["## Rappels et formules", "", "- `soc_autorite` et `soc_libertes` reçoivent le rappel des questions d'aspect : le niveau du milieu est la bonne réponse si la "
          "mesure ne touche pas cet aspect.", f"- `env_sens` reçoit ce rappel :{RAPPEL_ENV}",
          "- Société : aucune position si `soc_autorite` et `soc_libertes` valent « inchange ». Deux effets opposés donnent toujours 0.",
          "- Écologie : aucune position si le sens est « neutre » et la voie nucléaire ; la voie reste affichée. Limite : un projet nucléaire aux effets énoncés "
          "opposés n'a pas non plus de position.", "- Tout le reste, poids compris, est celui de Q3.", ""]
    d = racine / DOSSIER
    d.mkdir(parents=True, exist_ok=True)
    (d / "textes.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    (d / "textes.json").write_text(json.dumps({"nom": NOM, "empreinte": empreinte(), "regle_commune": REGLE_COMMUNE.strip(), "questions": questions_decision()},
                                              ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("commande", choices=("controler", "ecrire", "mesurer"))
    a.add_argument("--racine", type=Path, default=Path("."))
    o = a.parse_args()
    if o.commande == "controler":
        pb = controler()
        print("\n".join(pb) or f"Cohérent : {len(cas())} cas inventés, 48 questions, clés inchangées.")
        return 1 if pb else 0
    if o.commande == "ecrire":
        ecrire(o.racine)
        return 0
    r = mesurer(o.racine)
    f = o.racine / "runs/grille_candidate_2027/mesures.json"   # places par candidat, non publiees : hors de git
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: {x: y for x, y in v.items() if x != "candidats"} if isinstance(v, dict) else v for k, v in r.items()}, ensure_ascii=True, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
