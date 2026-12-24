# Propositions sans sujet : lecture du 22 décembre 2026

Les 1 731 propositions qui pèsent et n'avaient pas de sujet ont été lues une à une par Claude, sans appel payant. **Choix validés par l'utilisateur le même jour. Rien n'est encore appliqué au classement en production.** Suite : [grille cible](../cible/README.md).

| Résultat | Propositions |
| --- | ---: |
| Sujet existant | 991 |
| Sujet nouveau validé avec les groupes | 97 |
| Sujet nouveau validé avec cette lecture | 373 |
| Sujet existant au libellé élargi | 93 |
| Sans mesure (déclaration générale, vie interne d'un parti) : ni sur la carte, ni dans les positions, gardées dans la base | 172 |
| Mesure sans sujet adapté | 5 |

488 propositions changeraient de catégorie par rapport à leur ancien thème.

## Sujets nouveaux validés

Le nombre de candidats porte sur ces seules propositions. Des propositions déjà classées ailleurs rejoindraient aussi ces sujets.

| Sujet | Catégorie | Propositions | Candidats |
| --- | --- | ---: | ---: |
| Modèle économique et croissance | economie | 53 | 9 |
| Politique scolaire : priorités et moyens | education | 45 | 16 |
| Aménagement du territoire, ruralité et politique de la ville | services_publics | 35 | 9 |
| Politique migratoire d'ensemble | immigration | 31 | 12 |
| Laïcité, cultes et dérives sectaires | institutions | 28 | 10 |
| Collège, groupes de niveau et évaluation des élèves | education | 24 | 7 |
| Alimentation et restauration collective | agriculture | 21 | 6 |
| Lien social, isolement et deuil | famille | 20 | 3 |
| Place et sobriété du numérique | numerique | 19 | 4 |
| Tourisme | economie | 18 | 4 |
| Consommation et publicité | economie | 17 | 6 |
| Délinquance du quotidien et prévention | securite | 16 | 8 |
| Aides au logement | logement | 11 | 6 |
| Mémoire et commémorations | culture | 9 | 4 |
| Prostitution | securite | 7 | 4 |
| Sécurité routière et permis de conduire | securite | 7 | 4 |
| Conseil constitutionnel et contrôle des lois | institutions | 7 | 4 |
| Fin de vie | sante | 5 | 3 |

## Libellés élargis, validés

- `acces-services-publics` devient « Services publics : accès, moyens et organisation ».
- `financement-securite-sociale` devient « Sécurité sociale : financement et gouvernance ».
- `petites-pensions` devient « Niveau et indexation des pensions ».
- `arrets-maladie-fraude` devient « Arrêts maladie et fraude sociale ».
- `renovation-energetique` devient « Sobriété et rénovation énergétique ».
- `transparence-lobbying` devient « Vie politique : financement, transparence et lobbying ».
- `expulsions` devient « Expulsions, squats et occupations illicites ».
- `allocations-familiales` devient « Politique familiale, séparations et pensions alimentaires ».
- `ecole-privee-mixite` devient « École privée, instruction en famille et mixité ».
- `egalite-femmes-hommes` devient « Égalité femmes-hommes, droits LGBT et lutte contre les discriminations ».
- `presse-lecture` devient « Presse, lecture, jeux vidéo et industries culturelles ».

## Limites

- Lecture faite sur le titre et les 135 premiers caractères de la description, donc coupée pour 918 propositions. 60 de ces 918, tirées au sort, ont été relues avec la fin du texte : aucun choix à corriger. Le contrôle est fait par le même lecteur, il ne remplace pas une relecture humaine.
- La liste était rangée par ancien thème, qui a pu influencer la lecture. Les notes et les positions n'ont pas été consultées.
- La limite entre « déclaration générale » et « sans mesure » est fine : une déclaration rattachable à un seul sujet l'a reçu.
- Les 5 mesures sans sujet : détention et vente d'armes à feu (3), distinctions et emblème de la République (2).

## Fichiers

`liste.csv` (textes), `choix_*.txt` (choix par numéro de liste), `sujets_nouveaux.txt`, `sujets_proposes.csv` (résultat). `python lister.py` refait la liste, à ne pas relancer sans raison : les choix suivent ses numéros. `python controler.py` contrôle et réécrit le résultat, `python voir.py 71 85` affiche des textes complets.
