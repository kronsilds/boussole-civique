# Clôture du référentiel A15

Écrit le 25 décembre 2026, avant tout appel payant. Empreintes et comptes complets : [cloture.json](cloture.json). Rien ici ne dit une réponse ; pour la confirmation, seuls l'accord, le nombre de points indéterminés et le droit de décider sont donnés.

## Ce qui a été vérifié

- Les 16 références ont été **refaites à l'identique** : retours bruts conformes à leurs sceaux, chaque tour rejoué depuis les avis des deux juges, référence recalculée.
- Les 11 références du développement (10 lots et le lot difficile) sont celles engagées par `clore` avant l'ouverture de la confirmation.
- Lots, questionnaire et 19 fichiers gelés : inchangés depuis le gel A15.
- 192 fiches : 120 de développement (72 P, 48 E), 12 difficiles, 60 de confirmation (36 P, 24 E).

## Bilan

| Famille | Accord initial, développement | Peut décider | Accord initial, confirmation | Peut décider | Lot difficile |
|---|---:|---|---:|---|---:|
| Ouverture | 87 % | oui | 83 % | oui | 73 % |
| Sens | 80 % | oui | 78 % | oui | 59 % |
| Portée | 79 % | oui | 74 % | oui | 40 % |
| Degré | 82 % | oui | 90 % | oui | 92 % |
| Revenus | 59 % | **non** | 55 % | **non** | – |
| Dispositif | 87 % | oui | 83 % | oui | 86 % |
| Descriptif | 89 % | oui | 88 % | oui | 87 % |

- **Revenus : sous 60 % d'accord initial dans les deux jeux.** La famille est décrite, elle ne choisit et ne décide rien.
- Lot difficile : décrit à part, jamais mêlé aux 120 fiches.
- Contrôles d'accords tirés au sort : 397 au total, **aucun changé**. Soit les accords sont solides, soit les deux juges se trompent ensemble : ce contrôle ne sépare pas les deux cas.
- Points restés indéterminés, exclus des mesures : 96 au développement, 22 au lot difficile, 67 à la confirmation.
- Fiches où un juge dit reconnaître l'auteur : 37 sur 120, 6 sur 12, 17 sur 60. C'est beaucoup ; une analyse de sensibilité les retire. Fiches à l'extraction douteuse : 33, 4 et 13, retirées de même.

## Refaire le contrôle

`python referentiel_cloture_2027.py verifier --racine DOSSIER` (gratuit, quelques secondes). Le banc refait le contrôle rapide des empreintes avant chaque lancement et chaque mesure.
