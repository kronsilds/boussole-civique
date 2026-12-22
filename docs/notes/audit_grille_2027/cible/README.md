# Grille cible et classement complet : 22 décembre 2026

Ce dossier réunit les décisions validées. **Rien n'est en production** : `donnees/`, la base, l'export, les notes et le site ne changent pas.

| Résultat | Nombre |
| --- | ---: |
| Sujets de la grille | 213 (180 inchangés, 22 nouveaux, 11 au libellé élargi) |
| Propositions qui comptent | 13 743 |
| dont la catégorie diffère de l'ancien thème | 3 046 |
| dont sans sujet adapté | 0 |
| Propositions sans mesure, hors carte et positions, gardées dans la base | 172 |
| Reprises d'une autre fiche | 680 |
| Incluses dans une fiche plus large | 245 |

## Propositions déjà classées : 154 reclassements validés

Les sujets nouveaux n'existaient pas quand ces propositions ont été classées. 797 ont été repérées par mots clés puis lues une à une par Claude, sans appel payant. 148 changent de sujet. S'y ajoutent 6 groupes de répétitions, dont le sujet avait été validé avant la création du sujet nouveau. 92 des 154 changent de catégorie. Les 6 reprises de ces groupes suivent leur fiche de référence.

**Validés par l'utilisateur le même jour** : [reclassements_valides.csv](reclassements_valides.csv). `classement.csv` et les chiffres ci-dessus les contiennent.

Principes suivis :

- les équipements, clubs et événements sportifs rejoignent le sport ; l'éducation physique reste dans les programmes scolaires ;
- les menus et les achats des cantines rejoignent l'alimentation, leur tarif la gratuité de l'école ;
- l'interdiction d'une publicité rejoint la consommation, le Nutri-Score reste en santé publique ;
- les signes religieux et les lieux de culte rejoignent la laïcité, la lutte contre l'islamisme reste avec le terrorisme et la radicalisation ;
- le cumul emploi-retraite reste avec la réforme des retraites, sujet déjà validé pour le groupe correspondant.

## Limites

- Le repérage dépend des mots clés : une proposition formulée autrement n'a pas été relue.
- Les 245 fiches incluses n'ont pas été relues : elles ne comptent pas seules.
- Première lecture sur des descriptions coupées à 150 caractères ; seules celles à déplacer ont été relues en entier.
- Un seul lecteur. Les notes et les positions n'ont pas été consultées.

## Fichiers

[cinq_sans_sujet.txt](cinq_sans_sujet.txt) : avis validés sur les cinq mesures sans sujet. [passage_en_production.md](passage_en_production.md) : coût, pièges et ordre, calculés par `chiffrer.py`. `preparer_production.py` écrit à part les fichiers que la production lira.

`construire.py` écrit `grille.json` et `classement.csv`. `reperer.py` écrit `a_revoir.csv`, à ne pas relancer sans raison : les choix suivent ses numéros. `controler_choix.py` a contrôlé `choix_a_revoir.txt` et écrit la liste des reclassements, que `construire.py` reprend.
