# 30. Prévol de la renotation (2026-12-27)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 26](26_2026-12-28_mise_a_jour_avant_q3.md) · [Suivant · 31](31_2026-12-27_fiabilisation_renotation.md)

> Les garanties demand’es ici sont reprises dans le suivi 31. La renotation est appliquée dans le suivi 32.

Branche `prevol-renotation`, depuis `pipeline-unifie` `1cb0c4d`. Simulation à blanc, 0 $, aucun appel, aucune écriture en production.

- **Verdict : NO-GO.** La grille q3 et les lecteurs ne sont pas arrêtés, et le code de lecture ne tient que 2 des 16 garanties demandées. Rapport, devis, lots, reprise et checklist : [prevol_renotation_2027.md](../notes/prevol_renotation_2027.md).
- **15 628 mesures à lire**, dont 14 014 comptent dans les positions. 10 761 notes actuelles portent sur un texte qui a changé depuis.
- **Coût, grille v8** : 13 $ avec le système scellé (12 à 23), 22 $ avec les modèles en service et Terra en batch (19 à 33), 34 $ en direct (28 à 51). Les revenus de q3 ne sont pas compris : 16 à 260 $ selon le modèle, à mesurer au pilote.
- **Outil** : `prevol_renotation_2027.py` (inventaire, constats, répétition, comparaison d'exports), sous une garde qui bloque réseau, sous-processus, `.env` et écritures. 27 tests.
- **Répétition** : 400 vraies mesures, deux systèmes, arrêts brutaux, délais et plafond atteint ; résultat identique au passage sans incident, plafond tenu, retour arrière à l'octet près.
- **À faire sans attendre la grille** : porter dans le code de lecture la réserve avant chaque appel, l'écriture immédiate des réponses, l'application en une fois, la copie de la base hors rotation, la clé sur les octets envoyés, les appels simultanés et le masquage.
- **Contrôle indépendant** : [demande à Dot](../notes/prevol_renotation_2027/demande_controle_dot.md), à faire avant toute décision.
