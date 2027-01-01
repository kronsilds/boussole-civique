# Essai de la grille candidate contre Q3 (protocole écrit avant tout appel, 1er janvier 2027)

Question : les choix A à G rendent-ils les positions plus justes que la grille Q3 ? Même texte envoyé, mêmes lecteurs (PPLX + Jev), même arbitre (Muse). Rien n'est appliqué à la base. **Rien n'est lancé : l'accord et le plafond d'Olivier manquent.**

## Choix G

La question `eco_marche` comptait déjà les normes et autorisations imposées aux entreprises ou allégées pour elles. La condition `a_eco`, lue avant, les écartait quand elles protègent l'environnement ou les personnes. Les cas inventés se contredisaient aussi : interdire les poules en cage comptait en Économie, interdire les rejets d'élevage non. La condition suit maintenant la question, dans les deux sens, **pour les entreprises seulement** : une règle pour les particuliers, une école, une association ou une administration reste dehors.

Effet à surveiller : une interdiction écologique ou sanitaire compte aussi comme « plus de règles » en Économie, y compris l'interdiction d'un parc éolien.

## Trois lots

| Lot | Nombre | À quoi il sert |
|---|---|---|
| Cas inventés, réponse attendue connue | 57 | Les modèles comprennent-ils les textes ? Lus avec les deux grilles |
| Propositions au hasard | 300 | Effet de l'ensemble |
| Règles pour des professionnels, sans note en Économie dans Q3 | 60 | Choix G seul |

Propositions tirées une fois (graine 20270101), hors de tout ce qui a servi aux relectures, aux essais et à l'audit du contexte. Réponses de Q3 : celles de la base.

Seules les positions qui changent sont à juger : au plus 24 du hasard et 16 du second lot, sans nom de candidat ni réponse des modèles, avec les définitions candidates sous les yeux. L'essai mesure donc la fidélité à ces définitions, pas leur bien-fondé.

## Décision, fixée d'avance

- **Grille retenue** si elle lit bien au moins 85 % des cas inventés et pas moins que Q3, et si, sur les changements tirés au hasard, elle est plus souvent juste que Q3 sans plus de sens opposés.
- **Choix G retenu** s'il est plus souvent juste que Q3 sur son lot, en Économie.
- **Un axe perdant d'au moins 3 cas** est réécrit ou laissé comme dans Q3.

Avec 40 cas, l'essai voit un écart net, pas un écart de quelques points.

## Coût et durée

2 844 lectures, environ une heure. Coût attendu 0,41 $, estimation haute 0,72 $ ; prix vérifiés le 1er janvier, inchangés. Les contrats du registre (`contrats_appels_2027.json`) ne servent pas ici ; ils sont périmés et restent à relire avant une renotation complète.

Répétition à blanc sur les vrais textes : complète, reprise après panne, aucune demande en double.

`python essai_candidate_2027.py plan | simuler | lancer --max-cost X | mesurer | page | bilan --reponses FICHIER`, avec `--racine .`. Sorties dans `runs/essai_candidate_2027/`, ignoré par git.
