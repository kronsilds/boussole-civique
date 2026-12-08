"""Modeles et fournisseurs de la chaine : fixes dans le .env, jamais par un parametre qu'on peut oublier.

  python .\\boussole_2027.py modeles          # modele de chaque role, fournisseur, cle presente ou non (gratuit)

Variables du .env (modele dans .env.example) :
  BOUSSOLE_MODELE_EXTRACTION  extraction des propositions des documents. Le cache d'extraction depend du modele : en
                              changer reextrait tout le corpus (payant, propositions reformulees prises pour nouvelles).
                              Sans valeur, la chaine garde le modele du corpus existant.
  BOUSSOLE_MODELE_NOTATION    arbitrage du rapprochement, questionnaire q1 et complements (defaut : GPT-6.1 Terra).
  BOUSSOLE_EFFORT_NOTATION    effort de raisonnement de ces appels (low, medium ou high ; defaut : low).
  BOUSSOLE_MODELE_LECTEUR1, BOUSSOLE_MODELE_LECTEUR2   lecteurs du questionnaire q2 (modeles de decision ; defauts :
                              nace-ai/drex-max et perplexity/pplx-decider-v1.2).
  BOUSSOLE_MODELE_ARBITRE, BOUSSOLE_EFFORT_ARBITRE     arbitre q2 des litiges (defauts : GPT-6.1 Terra, low).

Deux fournisseurs, reconnus au nom du modele (decisions_2027.PREFIXE_CI) :
  - OpenRouter : `fournisseur/modele`, cle OPENROUTER_API_KEY ;
  - cheaperinference : `ci/<modele>` (ex. ci/drex-max-v1.1), cle CHEAPER_API_KEY. Seuls les lecteurs q2 (modeles de
    decision) peuvent y etre ; l'extraction, la notation et l'arbitre sont des appels de chat OpenRouter.
Le nom du modele, prefixe compris, entre dans les cles de cache : un meme modele chez l'autre fournisseur, ou une autre
version, relit tout (un plan gratuit le chiffre avant tout appel). Les lecteurs lisent autrement d'un fournisseur a
l'autre (suivi 11, 2026-11-26).

Les options de ligne de commande (--modele, --effort, --model) servent aux essais ponctuels : leur ecart avec le .env est
signale a chaque fois. Changer de modele d'extraction sur un corpus deja extrait demande en plus --changer-modele
(update_corpus_2027.py) ou --modele-extraction (mise-a-jour --complet).
"""
from __future__ import annotations

import os
from collections import Counter
from pathlib import Path
from typing import Any

import decisions_2027 as DX

EFFORTS = ("low", "medium", "high")
# role : (variable du .env, valeur par defaut du code ; None = pas de defaut)
ROLES: dict[str, tuple[str, str | None]] = {
    "extraction": ("BOUSSOLE_MODELE_EXTRACTION", None),
    "notation": ("BOUSSOLE_MODELE_NOTATION", "openai/gpt-6.1-terra"),
    "effort_notation": ("BOUSSOLE_EFFORT_NOTATION", "low"),
    "lecteur1": ("BOUSSOLE_MODELE_LECTEUR1", "nace-ai/drex-max"),
    "lecteur2": ("BOUSSOLE_MODELE_LECTEUR2", "perplexity/pplx-decider-v1.2"),
    "arbitre": ("BOUSSOLE_MODELE_ARBITRE", "openai/gpt-6.1-terra"),
    "effort_arbitre": ("BOUSSOLE_EFFORT_ARBITRE", "low"),
}
VARIABLES = tuple(nom for nom, _ in ROLES.values())
EFFORTS_ROLES = ("effort_notation", "effort_arbitre")
CHEZ_CI_PERMIS = ("lecteur1", "lecteur2")   # modeles de decision seulement


def charger_env(dossier: Path | None = None) -> None:
    """Charge le .env dans l'environnement (sans remplacer ce qui y est deja), comme le font les commandes payantes."""
    from pipeline_scoring_2027 import load_env_file
    load_env_file((dossier or Path(__file__).resolve().parent) / ".env")


def chez_ci(modele: str) -> bool:
    return DX.chez_ci(modele)


def fournisseur(modele: str) -> str:
    return "cheaperinference" if chez_ci(modele) else "openrouter"


def variable_cle(modele: str) -> str:
    """Variable du .env qui porte la cle du fournisseur de ce modele."""
    return DX.variable_cle(modele)


def cle(modele: str) -> str:
    """Cle API du fournisseur de ce modele ; erreur nette si elle manque, avant tout appel."""
    nom = variable_cle(modele)
    valeur_cle = os.environ.get(nom, "").strip()
    if not valeur_cle:
        raise ValueError(f"{nom} manque (modele {modele}, {fournisseur(modele)}) ; aucun appel lance.")
    return valeur_cle


def valide(role: str, valeur: str) -> str:
    valeur = valeur.strip()
    nom = ROLES[role][0]
    if role in EFFORTS_ROLES:
        if valeur not in EFFORTS:
            raise ValueError(f"{nom} : {valeur!r} n'est pas un effort connu ({', '.join(EFFORTS)}).")
        return valeur
    if " " in valeur or valeur.endswith(":online") or "/" not in valeur or valeur.endswith("/"):
        raise ValueError(f"{nom} : {valeur!r} n'est pas un identifiant de modele (fournisseur/modele, ou ci/modele pour "
                         "cheaperinference), sans :online.")
    if chez_ci(valeur) and role not in CHEZ_CI_PERMIS:
        raise ValueError(f"{nom} : {valeur} ne peut pas etre chez cheaperinference : seuls les lecteurs q2 (modeles de "
                         "decision) y sont lus ; ce role est un appel de chat OpenRouter.")
    return valeur


def valeur(role: str) -> tuple[str | None, str]:
    """(valeur, origine) : origine = nom de la variable du .env, « defaut du code » ou « aucune »."""
    nom, defaut = ROLES[role]
    v = os.environ.get(nom, "").strip()
    if v:
        return valide(role, v), nom
    return (defaut, "defaut du code") if defaut is not None else (None, "aucune")


def modele(role: str) -> str | None:
    return valeur(role)[0]


def choisir(role: str, demande: str | None = None) -> str | None:
    """Valeur d'un essai en ligne de commande, sinon celle du .env. Un ecart avec le .env est toujours signale."""
    v, origine = valeur(role)
    if demande and demande != v:
        print(f"ATTENTION : {role} impose en ligne de commande ({demande}) ; le .env dit {v or 'rien'} ({origine}). "
              "Reserve aux essais ponctuels.")
        return demande
    return demande or v


def modele_du_corpus(manifeste: dict[str, Any]) -> str | None:
    """Modele qui a extrait le corpus existant (le plus frequent). Le cache d'extraction depend du modele : en changer
    reextrairait tout le corpus et produirait des propositions reformulees, prises pour nouvelles."""
    modeles = Counter((d.get("extraction") or {}).get("model") for d in manifeste["documents"].values())
    modeles.pop(None, None)
    return modeles.most_common(1)[0][0] if modeles else None


def modele_extraction(manifeste: dict[str, Any], demande: str | None = None) -> str | None:
    """Modele d'extraction : l'essai en ligne de commande, sinon le .env, sinon celui du corpus existant."""
    return choisir("extraction", demande) or modele_du_corpus(manifeste)


def verifier_extraction(modele_choisi: str, manifeste: dict[str, Any], changer: bool = False) -> None:
    """Refuse d'extraire avec un autre modele que celui du corpus sans demande explicite : ce serait tout refaire."""
    corpus = modele_du_corpus(manifeste)
    if corpus and modele_choisi != corpus and not changer:
        raise ValueError(
            f"Modele d'extraction {modele_choisi} ({valeur('extraction')[1]}) different de celui du corpus ({corpus}) : "
            "extraire avec lui reextrairait des documents deja traites (payant, propositions reformulees). "
            f"Corriger {ROLES['extraction'][0]} dans le .env, ou confirmer le changement par --changer-modele "
            "(update_corpus_2027.py) ou --modele-extraction (mise-a-jour --complet).")


def tableau(manifeste: dict[str, Any] | None = None) -> list[str]:
    """Lignes de la commande « modeles » : role, modele, fournisseur et cle, origine. Aucune cle n'est affichee."""
    lignes = []
    for role, (nom, _) in ROLES.items():
        v, origine = valeur(role)
        if role == "extraction" and v is None and manifeste is not None:
            v, origine = modele_du_corpus(manifeste), "modele du corpus (variable absente du .env)"
        if v and role not in EFFORTS_ROLES:
            cle_ok = "presente" if os.environ.get(variable_cle(v), "").strip() else "ABSENTE"
            four = f"{fournisseur(v)} ({variable_cle(v)} {cle_ok})"
        else:
            four = ""
        lignes.append(f"{role:<17}{v or '-':<34}{four:<52}{origine}" + ("" if v else f"  <- definir {nom}"))
    return lignes
