# Suivi : phrases coupées par un changement de page (2026-12-24)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent :
> [22](22_2026-12-24_espace_presse_video.md).

**Fusionné dans `pipeline-unifie` (avance rapide), poussé et publié sur Atlas le 2026-12-24 à 17 h 14 (`6e44bff`), à la demande d'Olivier. Aucun appel payant.**

## Constat

Olivier, fiche 1 de la relecture de validation v8 (`m-roussel-0345`) : la citation s'arrête sur « placée sous ». Le texte d'un PDF est rangé page par page et une
citation doit tenir dans une page. La phrase finit en haut de la page 31 (« contrôle exclusif du Parlement et du peuple »), après le pied de page. Le nettoyage du
20 décembre retirait les pieds de page mais ne recollait pas les phrases (dit dans son [bilan](../notes/bilan_nettoyage_2027.md)).

## Fait

- **Contrôle** ([suites_citations_2027.py](../../suites_citations_2027.py)) sur les citations de 78 PDF : fin de phrase page suivante, début page précédente. Une suite
  n'est proposée que si la page s'arrête sans ponctuation et que la suivante reprend en minuscule, ou après un mot qui en appelle un autre. En-têtes répétés retirés.
- **Résultat** : 77 citations de la base, plus 2 ajoutées à la main (reprise par une majuscule, en-tête inconnu). Toutes relues une à une.
- **Export** : 59 fiches publiées complétées (38 fins, 21 débuts) sur 14 840 ; aucun autre champ ne change. La fiche montre la phrase entière et ses deux pages
  (« p. 30-31 »), les pages fixes aussi, et la recherche par mots trouve la suite.
- **Pages de relecture** : la suite s'affiche en gris après la citation, avec sa raison, sans entrer dans ce que lisent les modèles.
- `boussole_2027.py plan` signale les PDF à contrôler.

## Publication

- Export local comparé à celui en ligne avant l'envoi : 14 840 propositions, seuls `qs` (38) et `qd` (21) changent. 717 tests passés.
- En ligne : export identique à celui du PC, fiches et page fixe de Roussel contrôlées, recherche « Sens » et mesure d'audience toujours ouvertes, réponses des relecteurs intactes.

## Trouvé en route

- La validation v8 montre souvent un ancien texte : 23 de ses 42 fiches gardent le résumé d'avant la réextraction du 9 décembre, dont la fiche 1, où « (suite du texte non
  présente dans le segment) » n'est plus publié. Les modèles y lisent la même fiche que la personne ; la question « fidélité du résumé » y juge donc l'ancien résumé.
- Douze résumés publiés parlent de l'outil : « texte tronqué dans la source », « le segment ne contient pas de mesure précise » (Villepin 8, Philippe 3, `m-roussel-0150`).
  Pour Villepin, c'est le site du candidat qui coupe ses intitulés.

## Reste à faire

- Réécrire ces douze résumés (corrections à la main dans le tableau de bord).
