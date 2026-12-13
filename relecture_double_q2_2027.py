"""Double lecture humaine (decision du 2026-12-13, apres l'analyse de ChatGPT) : 30 fiches du tirage au hasard, deja
relues par le premier relecteur, proposees a l'aveugle a d'autres personnes (volontaires).
Commande : python .\\relecture_q2_2027.py aleatoire --tirage double [--graine N] [--forcer]

Pourquoi : aucune fiche n'avait deux lectures humaines. Sans elles, on ne sait pas si un ecart entre la relecture et un
modele est une erreur du modele ou une question sur laquelle deux personnes hesiteraient aussi.

- **Vivier** (`vivier`) : fiches relues, et completees s'il y a lieu, par le seul premier relecteur (celui qui a le plus
  de fiches) ; sont exclues celles d'un autre relecteur, qui les reconnaitrait, les fiches saisies avant
  l'identification des relecteurs, et `A_REPRENDRE`, dont la premiere lecture doit etre refaite.
- **Tirage** (`tirer`) : au hasard simple, graine journalisee, ordre melange.
- **Fiches** : textes et questions v8 repris a l'identique de la page au hasard (`donnees.json`), sans aucune reponse.
- **Premieres lectures** figees au moment du tirage dans `premieres_lectures.json` : une fiche modifiee ensuite sur la
  page au hasard ne change pas la comparaison.

Page publiee : https://claude.ai/artifact/AkjcU4q7ZSP9J3sqiF3ZgV (privee ; memes capacites que les autres : `db`, `downloads`,
`user`). Les reponses de ces
personnes n'entrent jamais dans le bilan du tirage au hasard. Dossier `runs/relecture_q2_2027/double/`, identifiants
`double:<uid>`. Aucun appel, base non modifiee.

Chaque personne relit les 30 fiches de son cote (depuis le 2026-12-13) : ses reponses vont dans `lectures/<id>/fiches/<fiche>`
de la base de l'artifact, annoncees par le document `lectures/<id>`. Regles declarees avec `db`, a garder a toute
republication : `lectures` lu et ecrit par le seul proprietaire (`owner`), `lectures/{self}` par chaque personne.
**Droit a donner** : une personne hors de l'organisation n'ecrit dans la base que si elle est invitee comme editrice, ce qui
lui permet aussi de modifier la page. Avec un simple droit de lecture, la page le dit, garde les reponses dans le
navigateur et les fait telecharger a la fin (`reponses-<id>.json`), a envoyer a la main.

Entree : les reponses de la page au hasard, recopiees dans
`aleatoire/export/reponses/` ou `aleatoire/reponses.json`.
"""
from __future__ import annotations

import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GRAINE = 20271214
TAILLE = 30
# Premiere lecture a refaire : le domaine « Egalite et discriminations » a ete ajoute apres elle (suivi 11, 2026-12-13).
A_REPRENDRE = frozenset({"m-roussel-0639", "m-tondelier-1902"})


def vivier(reponses: dict[str, dict[str, Any]]) -> tuple[list[str], dict[str, int]]:
    """uid des fiches relues par le seul premier relecteur, et compte des fiches ecartees par motif."""
    compte = Counter(r.get("relecteur") for r in reponses.values() if r.get("relecteur"))
    if not compte:
        return [], {"sans_relecteur": len(reponses)}
    premier = min(compte, key=lambda k: (-compte[k], k))
    garde, ecarts = [], Counter()
    for r in reponses.values():
        if r["uid"] in A_REPRENDRE:
            ecarts["a_reprendre"] += 1
        elif not r.get("relecteur"):
            ecarts["sans_relecteur"] += 1
        elif r["relecteur"] != premier or r.get("complete_par") not in (None, premier):
            ecarts["autre_relecteur"] += 1
        else:
            garde.append(r["uid"])
    return sorted(garde), dict(sorted(ecarts.items()))


def tirer(uids: list[str], n: int = TAILLE, graine: int = GRAINE) -> list[str]:
    return random.Random(graine).sample(sorted(uids), min(n, len(uids)))


def preparer(racine: Path, n: int = TAILLE, graine: int = GRAINE) -> dict[str, Any]:
    """Tirage, fiches sans reponse, premieres lectures figees et page. Rend le journal (sans identifiant de relecteur)."""
    import relecture_aleatoire_q2_2027 as RA
    source = racine / RA.DOSSIER
    d = json.loads((source / "donnees.json").read_text(encoding="utf-8"))
    if d.get("questionnaire") != "v8":
        raise ValueError("La page au hasard n'est pas en v8 : lancer d'abord « aleatoire --v8 ».")
    reponses = {i: r for i, r in RA.lire_reponses(source).items() if r.get("uid") in d["mesures"]}
    uids, ecarts = vivier(reponses)
    tires = tirer(uids, n, graine)
    if not tires:
        raise ValueError("Aucune fiche relue par un relecteur identifie : recopier d'abord les reponses de la page au hasard.")
    par_uid = {r["uid"]: r for r in reponses.values()}
    donnees = {"version": 1, "sorte": "double", "graine": graine, "nsp": d["nsp"], "sans_objet": d["sans_objet"],
               "questionnaire": "v8", "questions": d["questions"], "mesures": {u: d["mesures"][u] for u in tires},
               "fiches": [{"id": f"double:{u}", "uid": u} for u in tires]}
    journal = {"graine": graine, "taille": len(tires), "relues": len(reponses), "vivier": len(uids), "ecartees": ecarts,
               "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    dossier = racine / RA.DOSSIER_DOUBLE
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "donnees.json").write_text(json.dumps(donnees, ensure_ascii=False), encoding="utf-8")
    (dossier / "premieres_lectures.json").write_text(json.dumps({u: par_uid[u] for u in tires}, ensure_ascii=False, indent=1),
                                                     encoding="utf-8")
    (dossier / "tirage.json").write_text(json.dumps({**journal, "fiches": tires}, ensure_ascii=False, indent=1), encoding="utf-8")
    RA.reconstruire_page(racine, "double")
    return journal
