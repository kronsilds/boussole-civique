# Calibration de A15, série 2 : réussie

25 décembre 2026. Rédaction 2, figée au commit `3e40201` avant l'ouverture. 24 fiches de réserve, jamais lues avant. Quatre lectures scellées, comparées une fois les quatre sceaux déposés. Mêmes critères que pour la [série 1](resultats_serie_1.md). Aucun appel payant.

## Verdict

| Critère | Seuil | Résultat | |
|---|---|---|---|
| Accords sur `a_eco`, nouveau texte | au moins 21 sur 24 | 24 | rempli |
| Pas moins d'accords qu'avec l'ancien texte | 23 | 24 | rempli |
| Fiches où un juge répond « indéterminé » | 1 au plus | 0 | rempli |
| Fiches où la direction en économie diffère | 2 au plus | 2 (2 avec l'ancien) | rempli, à la limite |

La nouvelle version peut être gelée. Elle l'a été le jour même, avec l'accord d'Olivier (commit `7382a96`).

## Ce que A15 change, sur les deux séries

- **Pas d'accord en plus** : 46 fiches sur 48 avec le nouveau texte, dont la rédaction a changé entre les séries, et 47 sur 48 avec l'ancien. La question n'est pas devenue plus facile pour deux IA.
- **Une autre règle, celle d'Olivier** : les deux juges changent d'avis ensemble sur 9 fiches, 5 dans la série 1 et 4 dans la série 2. Sur 8 d'entre elles, c'est l'effet attendu de D1, D2 ou D3. La neuvième est le premier point ci-dessous.

Dans la série 2, les deux juges ferment l'économie pour l'agriculture vivrière dans les outre-mer (D1), l'évolution des paramédicaux par la formation et le dossier médical partagé obligatoire (D2). Les moyens de la police et de la justice contre la pédocriminalité s'ouvrent pour les deux juges, sans note (D3) ; avec l'ancien texte, ils étaient en désaccord.

## À surveiller, sans retoucher le texte

1. **Garder une règle qui existe déjà.** Les deux juges ferment « règles communes comme ligne rouge » (politique agricole) parce que rien ne change, l'un d'eux sans certitude. D1 à D4 ne parlent pas de ce cas, alors que l'étalon R4, un moratoire sur des fermetures, compte.
2. **Les deux écarts de direction viennent des sous-questions, pas de `a_eco`.**
   - « Zéro cotisation » au-delà d'un seuil : `eco_transfert` vaut « vers les modestes ou les salariés » pour Dot (gauche) et « neutre » pour Claude (droite). Le désaccord existe avec les deux textes.
   - Fonds souverain pour l'IA : `eco_marche` vaut « encadre » pour Dot et « inchangé » pour Claude.

Ces sous-questions n'étaient pas l'objet de A15. Les lots de développement diront si ces écarts sont fréquents.

## Limites

- 24 fiches par série, choisies pour être difficiles : ces taux ne valent pas pour l'ensemble des propositions.
- Les deux juges ont participé à la rédaction. Leur accord montre que le texte s'applique de la même façon, pas que la règle est la bonne.
- Auteurs reconnus : 4 fiches sur 24 à chaque lecture pour Claude, 2 pour Dot.
- Le modèle exact de Dot n'est pas exposé.
