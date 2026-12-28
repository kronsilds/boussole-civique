# Garder le gel de la v8, ou geler une version corrigée ?

> **Dépassé le 25 décembre, l'après-midi.** Olivier préfère préciser `a_eco` avant les 180 annotations. Le lot 01 a été retiré sans avoir été ouvert. Suite : [amendement A15](a15/amendement.md), testé puis gelé le soir même (commit `7382a96`). Le texte ci-dessous est gardé tel quel.

Écrit le 25 décembre 2026, après le pilote et avant l'ouverture du lot 01. **Conclusion : le gel est maintenu.** Aucune des deux questions n'impose une version corrigée avant les 180 annotations.

## Olivier a-t-il décidé un changement de sens ?

Non. Rien depuis A14 (24 décembre), déjà comprise dans le gel. La spécification dit encore, à la section A12, que la place des investissements publics dans `a_eco` « reste ouverte ». `pipeline-unifie` n'a pas bougé depuis le commit gelé (`25bfb49`), et aucune autre branche ne porte de rédaction nouvelle.

## La fuite d'anonymat

**Sans effet sur le référentiel.** Les 9 propositions où le nom reste lisible ont été écartées avant le tirage. Vérifié : refaire le masquage après le nettoyage, c'est-à-dire le corriger, ne change aucun des 204 textes tirés, et aucun nom suivi n'y reste.

La correction touche le code de lecture, pas le questionnaire. Elle se fait dans la chaîne, après le test et avant la renotation.

## La définition de `a_eco`

Deux flous distincts, à ne pas confondre :

1. **Investissements publics** : la définition compte « le volume de la dépense publique », puis dit que coûter de l'argent ne suffit pas, sans parler des investissements hors environnement. Connu depuis le tri du 20 décembre.
2. **Résultat visé d'un service public** : « le niveau d'un service public » peut désigner le résultat ou l'offre. Vu au pilote.

**Ampleur.** Des mots d'investissement apparaissent dans environ 1 000 propositions sur 13 694 (7 %), et dans 10 fiches principales sur 180. C'est une borne large : beaucoup se tranchent sans difficulté.

**Pourquoi garder le gel.**

- Le test compare des lecteurs devant **le même texte**. Une définition floue gêne tous les systèmes et les deux juges. Là où elle ne permet pas de trancher, la référence devient `indéterminé`, et la réponse sort du calcul au lieu de compter comme une faute.
- Une nouvelle rédaction demande une décision d'Olivier, des étalons et un essai, comme A12 à A14. Sans eux, on remplacerait un flou connu par un texte jamais vérifié.
- Le test sert aussi à mesurer ce flou. Le corriger d'abord sur trois exemples priverait la décision de 180 fiches d'indices.
- Attendre ne coûte rien, à condition de décider **avant la première lecture payante**. Une condition corrigée ne rouvre que `a_eco` et les quatre questions qui en dépendent, pas les 44 autres réponses.
- Dans le cas du pilote, le choix ne change pas l'axe économique : les deux juges donnaient les mêmes réponses neutres si le bloc était ouvert.

**Ce que cela coûte.** Quelques références d'ouverture en moins, et une conclusion qui ne vaut que pour la rédaction actuelle. Si `a_eco` est réécrite plus tard, la mesure de cette condition est à refaire.

## Règle d'arrêt, écrite avant le lot 01

À partir de 36 fiches de développement closes, si une même condition reste `indéterminée` sur **plus d'une fiche sur dix**, aucun lot nouveau ne s'ouvre avant une décision d'Olivier. L'outil l'applique seul (`referentiel_organisation_2027.py`). Elle ne regarde que l'accord des juges, jamais un résultat de modèle.

Dans tous les cas, `a_eco` est à revoir une fois les références closes et avant la phase payante A. Deux issues possibles, au choix d'Olivier :

- **garder la rédaction** : l'ouverture de l'économie est mesurée telle quelle ;
- **la préciser** : la nouvelle version a son propre nom, ses étalons et ses empreintes, dans un dossier à part. Les deux juges relisent à l'aveugle `a_eco` et ses questions. Les références d'origine restent intactes, et les deux versions ne sont jamais mélangées.
