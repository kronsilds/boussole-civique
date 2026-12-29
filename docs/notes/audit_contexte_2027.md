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

## Limites

- Masquage de production : des indices faibles peuvent rester (titre d'un programme, style).
- La section est une fenêtre plus large, pas la structure du document ; une condition placée plus loin reste invisible.
- Olivier connaît une partie des propositions et des 82 cas déjà relus.
- Aucune comparaison de la grille et du contexte dans le même essai : la grille d'abord, à contexte identique, puis le contexte.
