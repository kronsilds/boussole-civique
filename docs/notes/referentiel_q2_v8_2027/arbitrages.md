# Points à trancher et devis

Écrit le 25 décembre 2026, avant toute annotation. Rien n'est lancé. Une proposition vaut par défaut si personne ne la change avant la publication du premier lot de développement ; tout changement s'écrit au journal du [protocole](../referentiel_q2_v8_2027.md).

## Points de méthode

| | Question | Proposition | Pourquoi |
|---|---|---|---|
| 1 | Terra (OpenAI) est un arbitre à évaluer, et Dot vient aussi d'OpenAI. Garder ce juge ? | Oui, avec un contrôle : chaque système est aussi mesuré contre les réponses scellées de chaque juge seul. | Si l'avance de Terra n'existe que face à Dot, elle n'est pas retenue. Aucun modèle d'Anthropic n'est candidat. |
| 2 | Lire en trois appels, comme la production, ou en un appel, comme les essais ? | Trois appels pour décider. | Le format change des réponses. On décide sur ce qui tournera vraiment. |
| 3 | Faire répondre à `eco_destination` (A12) ? | Oui. | Sans elle, la note économique de la v8 ne peut pas être refaite. Elle se pose rarement. |
| 4 | Rediscuter 10 % des accords, tirés au sort ? | Oui. | Deux IA peuvent se tromper ensemble. C'est le seul contrôle qui le montre. Coût : quelques points de plus par lot. |
| 5 | Seuils : gain d'au moins 3 points, perte d'au plus 5, accord initial d'au moins 60 %, 30 réponses et 15 fiches par famille. | Les garder. | Ils doivent être fixés avant de voir un résultat. Avec 60 fiches, un gain de 3 points ne sera prouvé que s'il est très régulier : l'issue la plus probable est « pas de preuve suffisante ». |
| 6 | Après le pilote, peut-on changer les consignes des juges ? | Le mode d'emploi, oui. Le sens des questions, non. | Une question mal rédigée se note dans `remarque`, et la v8 reste figée pour ce test. |
| 7 | Clore les 180 références avant le premier appel payant ? | Oui. | Aucun juge ne pourra être influencé par une réponse de modèle. Contrepartie : tout le travail des juges passe avant le premier résultat. |
| 8 | Où ouvrir la session du juge Claude ? | Dans un dossier hors du dépôt, avec une copie de `partage/` seulement. | Dans le dépôt, la session charge `CLAUDE.md` et la mémoire du projet, où figurent des résultats de modèles. |

Limite à garder en tête : les deux juges sont des IA, et les lecteurs aussi. Un référentiel de ce type mesure l'accord avec deux lectures argumentées, pas la vérité. Une relecture humaine de quelques désaccords restés ouverts serait un complément utile, dans une colonne à part.

## Devis

Aucun appel n'est autorisé à ce jour. Phase A recalculée le 25 décembre au soir sur les vraies requêtes et les anciennes factures : [conduite et devis du banc](banc.md), commande gratuite `python referentiel_banc_2027.py plan --racine DOSSIER`. Prix relevés le même jour, relus par le programme à chaque lancement. Le travail des deux juges n'est pas compté : il ne passe pas par une API facturée au projet.

| Phase | Contenu | Attendu | Plafond proposé |
|---|---|---:|---:|
| A. Lecteurs, développement | 4 lecteurs × 132 fiches (120 et 12 difficiles), et `eco_destination` | 0,27 $ | 0,50 $ |
| B. Arbitres, développement | Terra et Muse Ember × 3 paires de lecteurs au plus | 0,80 $ | 1,30 $ |
| C. Confirmation | 60 fiches, témoin et 2 systèmes au plus | 0,53 $ | 0,80 $ |
| **Total** | | **1,60 $** | **2,60 $** |

- Chaque phase demande son propre accord écrit. La phase C ne part qu'une fois les systèmes à confirmer écrits et scellés.
- Avant chaque appel, son coût maximal est réservé ; un appel qui dépasserait le plafond n'est pas lancé. Chaque requête aux arbitres fixe le fournisseur et un prix maximal (`referentiel_prix_2027.py`), sans quoi cette réservation ne serait pas un maximum. Réserve d'un appel à Terra : 0,11 $ au plus, au lieu de 0,07 $.
- Simulation gratuite sur les vrais textes, avec des lectures inventées (`python referentiel_prix_2027.py simuler --racine DOSSIER`), pour Terra et une paire de lecteurs : 0,24 $ sur les 132 fiches et 0,11 $ sur la confirmation ; 0,48 $ et 0,22 $ si toutes les fiches étaient en litige. Les montants du tableau ne changent pas.
- L'arbitrage fait les trois quarts du total, presque tout pour Terra. Se limiter à deux paires ramènerait B à environ 0,54 $.
- Lire aussi en un seul appel, pour mesurer l'effet du format, coûterait 0,25 $ de plus sur le développement. Pas proposé.
