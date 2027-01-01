# Grille candidate (29 décembre 2026, choix G ajouté le 1er janvier 2027)

Choix A à F acceptés par Olivier **comme version à tester**, avec les nuances du troisième tour. Choix G ajouté à sa demande : une règle créée ou allégée pour les entreprises compte en Économie. La production lit toujours Q3.

- [textes.md](textes.md) : règle commune et textes complets qui changent ; `textes.json` : les 48 questions telles qu'un lecteur les recevrait.
- [cas_inventes.json](cas_inventes.json) : 57 cas contrastés, chacun avec sa situation de départ et la réponse attendue. Les modèles essayés ne reçoivent que `situation` et `mesure`.
- `python grille_candidate_2027.py controler | ecrire | mesurer` (gratuit, sans modèle).

## Contrôles passés

Clés d'options, ordre et nombre de questions inchangés ; trois appels de 16 questions ; Q3 intacte ; les 57 réponses attendues donnent bien la position attendue avec les formules. **Cela vérifie les règles, pas la compréhension des modèles.**

Effets contradictoires : opposés entre deux questions, ils se calculent et peuvent donner 0 ; opposés dans une seule question, ils prennent le niveau du milieu. Exception : le nucléaire au niveau du milieu n'a jamais de position, donc un projet nucléaire aux effets opposés n'est pas distingué d'un projet sans effet énoncé.

## Effets mesurés sur une copie

Recalcul sur 14 068 propositions, avec la formule de position de la carte. Recalcul de Q3 identique à l'export, sauf 11 fiches en attente de validation, qui y gardent leur ancienne ligne.

| Changement | Notes modifiées | Déplacement moyen d'un candidat | Maximum |
|---|---|---|---|
| D, Société sans sens | 131 sur 1 377 deviennent absentes | 2,7 points | 12,8 (32 notes seulement) |
| A, seulement les nucléaires déjà lus « neutre » | 23 sur 2 975 | 0,4 | 6,1 |
| A, borne haute : tout le nucléaire sans position | 121 sur 2 975 | 2,3 | 14,4 |
| F, prélèvements comptés une seule fois | 375 sur 6 025 | 0,4 | 1,4 |
| F, dépenses et prestations aussi | 797 sur 6 025 | 0,9 | 3,3 |

- **D** : l'estimation précédente (6 points au plus) utilisait une moyenne simple ; la carte donne jusqu'à 12,8.
- **A** : l'effet réel, entre ces deux lignes, ne se connaît qu'en faisant relire. C'est le choix qui peut le plus déplacer un candidat en Écologie.
- **F** : 949 propositions jouent dans le même sens sur le budget et sur « qui paie » (405 prélèvements, 544 dépenses ou prestations), 54 en sens contraires. Le double compte existe, mais il pèse peu : garder les poids de Q3.

## Avant un essai payant

Protocole et coût : [essai_candidate_2027.md](../essai_candidate_2027.md). Le choix G n'est pas mesuré ci-dessus : il faut faire relire.

Accord et plafond d'Olivier, contrats de prix relus, mesures inédites, règle de décision écrite avant lecture, contexte identique à celui de Q3. Les 82 cas déjà relus ont servi à écrire ces textes : ils ne les valident pas.
