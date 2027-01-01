# Audit du contexte de lecture (protocole écrit avant les réponses, 29 décembre 2026)

Question : une condition, un financement ou un moyen écrit ailleurs dans la section manque-t-il aux modèles, au point de changer leur réponse ? Gratuit, sans modèle, sans changement de la base. Ne toucher aucun axe est un résultat normal.

Code : `audit_contexte_2027.py` (`tirer`, `diagnostic`, `depouiller`), page `web/audit_contexte_2027.html`. Sorties dans `runs/audit_contexte_2027/`, ignoré par git.

## Populations et tirage

14 068 propositions qui comptent, lues avec Q3. Graine 20261229.

| Population | Effectif | Tirés |
|---|---|---|
| Aucun bloc ouvert | 1 914 | 60 |
| Un bloc ouvert, aucune position | 1 986 | 30 |
| Un seul axe | 7 545 | 30 |
| Passages de documents extraits, sans aucune citation | 1 269 | 20 |

- Tirage systématique après tri par format (PDF, web), type de source et thème. Les 2 623 propositions à plusieurs axes ne sont pas tirées.
- Le « 2 040 » annoncé auparavant ne regardait que les questions de sens. Un bloc ouvert sur la probité ou les discriminations n'est pas un bloc fermé : le bon nombre est 1 914.
- Passages : 5 220 dans 258 documents extraits. 3 718 portent une citation, 190 sont trop courts, 43 sont répétés. 220 documents, jamais envoyés à l'extraction (fiches détaillées ou pages de liste, lues autrement), sont hors de cette population.
- **Chaque population garde son dénominateur. Aucun total général**, puisque les taux de tirage diffèrent.
- Empreintes SHA-256 (début) : tirage `bdc52b4c96307a18`, clé `49391438dffcd650`, cas `2c50b3a6d7a5d2a5`.

## Première étape, à l'aveugle

Page `runs/audit_contexte_2027/relecture.html`. Elle ne montre ni candidat, ni adresse, ni population, ni réponse de Q3.

1. Titre, description, citation et contexte réellement envoyé : sujets touchés et côté.
2. Ensuite seulement, la section (jusqu'à 3 000 caractères de chaque côté) : change-t-elle la réponse **pour cette mesure** ? Si oui, laquelle, par quel lien, avec la phrase recopiée.
3. Passages sans fiche : contiennent-ils une mesure ?

140 cas en cinq tranches de 28, chacune aux mêmes proportions : on peut s'arrêter après l'une d'elles. Un second lecteur (Dot, un autre modèle ou une personne) reçoit la même page et répond sans voir les autres réponses. `cle.json` reste fermé jusque-là.

## Seconde étape

`depouiller` compare avec Q3 et liste les cas à expliquer. Une personne donne une seule cause : hors sujet, texte muet, extraction manquante, découpage ou contexte, porte fermée à tort, règle de la grille, erreur de lecture ou d'arbitrage, affichage ou version. Désaccord entre lecteurs humains : gardé et compté à part.

Mesures données séparément, avec intervalle à 95 % : axe ajouté par la section, axe manqué par Q3, axe de trop dans Q3, passages contenant une mesure.

**Lecture du seuil.** 6 cas sur 60 est un signal exploratoire, ni une preuve ni un motif suffisant pour abandonner : l'intervalle va de 5 à 20 %. Dans une population de 30, il est encore plus large.

## Premier diagnostic, mécanique

| | Pages web | PDF |
|---|---|---|
| Propositions | 5 715 | 8 353 |
| Contexte médian autour de la citation | environ 330 caractères | 2 400 caractères |
| Moins de 300 caractères de contexte | 45 % | 0 % |

- **Le contexte des pages web est bien plus court que prévu.** Le code ne prend que le segment de la citation et ses deux voisins ; sur le web, un segment est un seul paragraphe. La fenêtre de 1 200 caractères n'y est presque jamais remplie.
- **Rien n'indique pour l'instant que cela ferme des blocs.** Sur le web, 14,2 % des propositions à contexte court n'ont aucun bloc, contre 14,4 % des autres ; à thème égal, l'écart est de -0,1 point. C'est une association, pas une preuve : un second axe ou un mauvais sens peuvent encore manquer.
- 14 à 17 % des propositions sans bloc ont vu un bloc fermé après un désaccord entre lecteurs, contre 5 à 7 % de celles à plusieurs axes. Ces cas désignent la règle ou l'arbitrage autant que le contexte.
- Des mots comme « financement » ou « sauf » se trouvent hors du contexte dans 68 à 86 % des cas, même pour les propositions à plusieurs axes : cet indice ne trie rien et n'est pas retenu.

## Résultat de la première tranche (1er janvier 2027)

28 cas, dont 24 mesures et 4 passages, lus à l'aveugle par Olivier et par Dot, comparés à Q3 après la fin des deux lectures. Les réponses de Q3 des 112 autres cas n'ont pas été affichées.

| | Olivier | Dot | Q3 |
|---|---|---|---|
| Mesures avec au moins une position | 23 / 24 | 10 / 24 | 6 / 24 |
| Mesures avec une position en Économie | 20 | 7 | 4 |
| Même réponse que Q3 | 3 | 20 | |
| La section change la réponse | 3 | 4 | |

- **Contexte.** Un seul cas est signalé par les deux lecteurs : il touche les libertés, et le chapeau de la section en donne le sens. Sur 24 mesures, c'est un signal faible, pas une preuve que le contexte suffit.
- **Aucun sens opposé** entre Olivier et Q3 sur un même axe. L'écart porte sur la question « cette mesure touche-t-elle l'axe ? ». Les deux lecteurs humains donnent la même réponse finale sur 5 mesures seulement : ces réponses ne mesurent donc pas un taux d'erreur de Q3.
- **Les deux lecteurs contre Q3** : 4 mesures. Deux viennent de la section (libertés, emploi des jeunes) ; les deux autres portent sur des règles imposées ou retirées à des professionnels.
- **Règle de la grille.** `a_eco` écarte une norme qui protège les personnes ou l'environnement et ne cite pas l'allègement des normes. Dans tout le corpus, 516 des 1 183 règles créées pour des professionnels et 345 des 698 règles retirées ou allégées n'ont pas de note en Économie ; 318 de ces 861 mesures n'ont aucun axe. C'est un choix de définition, pas une erreur de lecture.
- **La grille se contredit sur ce point.** La question `eco_marche` compte les « normes et autorisations imposées aux entreprises » et celles qui sont « allégées », mais la condition `a_eco`, lue avant elle, ne les cite pas et en écarte une partie. La question n'est alors pas posée.
- **Libellé trompeur de la page de relecture.** L'axe Économie y était résumé par « plus / moins de public ou de règles », sans dire qu'il s'agit des règles des entreprises et des marchés. Olivier a précisé après coup avoir compté toute règle ajoutée ou retirée par l'État. Ses 20 positions en Économie sont donc gonflées par ce libellé ; les réponses sont gardées telles quelles.
- **Passages sans fiche** : aucun des 4 ne contient de mesure, pour les deux lecteurs.
- **Tableaux** (remarque d'Olivier) : le modèle reçoit un tableau aplati en une seule ligne. 103 propositions sur 14 068 ont un tableau sûr dans leur contexte. À joindre à l'essai du contexte, après celui de la grille.

Effectifs trop petits pour un taux par population. Réponses et comptes dans `runs/audit_contexte_2027/` (`*_tranche1_*`).

## Limites

- Masquage de production : des indices faibles peuvent rester (titre d'un programme, style).
- La section est une fenêtre plus large, pas la structure du document ; une condition placée plus loin reste invisible.
- Olivier connaît une partie des propositions et des 82 cas déjà relus.
- Aucune comparaison de la grille et du contexte dans le même essai : la grille d'abord, à contexte identique, puis le contexte.
