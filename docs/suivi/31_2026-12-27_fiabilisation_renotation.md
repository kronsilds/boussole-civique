# 31. Fiabilisation de la renotation (2026-12-27)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 30](30_2026-12-27_prevol_renotation.md) · [Suivant · 32](32_2026-12-28_grille_q3.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

Branche `prevol-renotation`, commits locaux seulement. 0 $, aucun appel, aucune écriture en production. Poursuite validée par Olivier après le contrôle indépendant du prévol par Dot. Rapport : [fiabilisation_renotation_2027.md](../notes/fiabilisation_renotation_2027.md).

- **Verdict : toujours NO-GO.** Le code tient les 16 garanties en simulation (2 au prévol). Il manque les contrats de prix, un premier essai réel, la grille et les lecteurs.
- **Argent** : maximum réservé avant chaque appel, facture douteuse ou appel sans réponse tranchés par une personne, jamais relancés seuls.
- **Second contrôle de Dot** (`681f58f`) : une facture douteuse n'arrêtait que le passage qui l'avait vue, et un passage fermé achetait encore. Corrigé pour tout le registre, avec un test entre deux programmes. Sceau donné le 27 décembre à 12 h 31 : delta validé en simulation, pas de GO en production.
- **Données** : une renotation s'applique en une fois ou pas du tout ; copie d'avant hors rotation. Simulée sur le corpus entier (99 508 appels inventés) : 541 propositions en révision et 376 mesures en attente intactes, retour arrière à l'octet près.
- **Masquage** : 1 039 mesures laissaient un indice sûr de leur auteur, 0 avec le nouveau masquage pour les noms connus ; 313 gardent un indice faible, à décider par Olivier.
- **Effet à la fusion** : la lecture quotidienne des nouveautés s'arrête elle aussi tant que `donnees/contrats_appels_2027.json` n'est pas rempli.
- **Défauts trouvés en route** : lecteurs mal attribués à l'export (`export_precedent`), rotation des sauvegardes qui comptait les copies mises de côté, vue de la base qui modifiait la mesure, envoi moins cher qui partait après un refus pour plafond. Tous corrigés et testés.
