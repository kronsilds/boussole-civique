# Calibration du nouveau texte de `a_eco`

> Série 1 lue et comparée le 25 décembre : [résultat](resultats_serie_1.md), non réussie. Le texte a été réécrit une fois, puis la réserve lue avec les mêmes critères : [réussie](resultats_serie_2.md).

Règle écrite le 25 décembre 2026, avant le tirage. Tout est gratuit. Outil : `calibration_a_eco_2027.py`.

## Ce qu'on teste

Le nouveau texte fait-il mieux s'accorder deux juges que l'ancien, sur des cas frontière ? Le test ne dit pas si la règle est la bonne : Olivier l'a tranché (D1 à D4).

## Les fiches

- **Deux séries de 24**, tirées en même temps. La seconde est une réserve : elle ne sert que si la première échoue et que le texte est réécrit une fois.
- **D'où elles viennent** : de la base de sondage du 25 décembre, parmi les fiches jamais vues, sans défaut de texte ni nom visible. Sont exclus les 204 fiches du tirage principal, leurs passages et leurs quasi-doublons. Aucune ne pourra donc servir à la confirmation.
- **Quatre par famille et par série**, d'auteurs tous différents dans une famille : résultat, objectif qui tranche, argent annoncé hors du social, coût accessoire, gestion et propriété, et des témoins qu'aucune famille ne retient.
- Les familles sont repérées par des mots du titre et de la description. Elles enrichissent le tirage en cas difficiles ; elles ne disent pas la bonne réponse. Elles ont été réglées sur des fiches déjà vues, sans afficher une seule fiche neuve.
- Graine 20261226, écrite dans le code.

## Le déroulement

1. Quand la rédaction est arrêtée, `ouvrir` fige les deux textes et crée deux dossiers par juge, hors du dépôt.
2. Chaque dossier contient les 24 fiches, la condition `a_eco`, ses quatre sous-questions, les consignes et le vérificateur. Rien n'y dit s'il s'agit de l'ancien texte ou du nouveau.
3. Chaque dossier se lit dans une conversation neuve, sans mémoire des échanges précédents. L'ordre des deux textes est tiré au sort et inversé d'un juge à l'autre. Les identifiants des fiches changent d'un dossier à l'autre.
4. `comparer` refuse de lire une réponse avant les quatre sceaux.

## Les critères

Le nouveau texte passe si les quatre sont remplis :

| Critère | Seuil |
|---|---|
| Accords des deux juges sur `a_eco` | au moins 21 sur 24 |
| Par rapport à l'ancien texte | pas moins d'accords |
| Fiches où un juge au moins répond « indéterminé » à `a_eco` | 1 au plus |
| Fiches où les deux juges ne donnent pas la même direction en économie (gauche, aucune note, droite) | 2 au plus |

La direction suit la formule du code, règle A12 comprise. Une sous-réponse indéterminée y compte comme la réponse du milieu. Une abstention commune sur `a_eco` ne compte pas comme un accord.

## Limites

- 24 fiches montrent un gros défaut, pas une petite amélioration.
- Dot et Claude ont participé à la rédaction. Leurs conversations d'annotation sont neuves, mais un juge peut reconnaître le texte qu'il a aidé à écrire.
- Les fiches sont choisies pour être difficiles : le taux d'accord ne vaut pas pour l'ensemble des propositions.
