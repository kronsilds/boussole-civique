# Suivi : phrases coupées par un changement de page (2026-12-24)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 22](22_2026-12-24_espace_presse_video.md) · [Suivant · 24](24_2026-12-25_mise_a_jour_programmes.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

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

## Résumés qui parlaient de l'outil (publié à 17 h 45, `794831a`)

- **Douze résumés et deux titres réécrits**, validés par l'utilisateur ([textes et script](../notes/resumes_reecrits_2027/)) : une version « precisee » par fiche ;
  l'ancienne version et les sources restent dans la base. Le tableau de bord ne corrige que les réponses, pas les résumés : d'où le script.
- **Cause chez Villepin** : la page du sommaire coupe ses intitulés, et chaque proposition existe en entier dans la page de son chapitre, déjà extraite. La même mesure
  comptait deux fois, trois pour le dialogue social technologique. Sept fiches deviennent des reprises de leur fiche complète (Villepin 6, Roussel 1).
- **Effet**, mesuré dans la page sur une copie avec témoin : Villepin passe de 1 017 à 1 012 propositions comptées, ses positions bougent de 0,13 point au plus, aucune autre
  position ni aucun rang gauche – droite ne change. L'adresse d'une fiche rattachée ouvre sa fiche complète. 717 tests passés.
- **« avec Israël »** (`m-roussel-0150`) vient de la phrase d'avant, qui demande de suspendre l'accord d'association entre l'Union européenne et Israël.
- **Publication** : hors des douze fiches, seuls des rapprochements (« même sujet ») changent par rapport à l'export en ligne. Contrôlé sur le site : textes validés en place, plus
  aucune trace de l'outil dans les pages de Villepin, recherche « Sens » et mesure d'audience ouvertes, réponses des relecteurs intactes.

## Sommaire et chapitres de Villepin (publié à 22 h 24, `067f304`)

- **67 fiches rattachées**, validées par l'utilisateur ([note, tableau et script](../notes/sommaire_villepin_2027/)) : 65 des 76 fiches du sommaire et deux cas inverses, où la fiche
  du chapitre est contenue dans celle du sommaire. Onze restent comptées : le chapitre publié n'en reprend qu'une partie. Aucun numéro mal apparié.
- **Décision** : un titre général du sommaire (27 fiches) est rattaché à la fiche du chapitre qui le détaille. La règle « cadre et application, les deux comptent » du 22 décembre
  ne s'applique pas à l'en-tête d'une même proposition.
- **Effet**, mesuré dans la page : Villepin passe de 1 012 à 945 propositions comptées, l'accueil des étrangers de +10 à +20, les contre-pouvoirs de −53 à −58, les alliances de
  −30 à −38, le gauche – droite de −16 à −14 (toujours 8e sur 22). Des titres coupés avaient reçu une note proche de zéro. Aucun autre candidat ne bouge. 717 tests passés.
- **7 autres fiches rattachées** à 19 h 17, même situation mais absentes de la liste, validées aussi : 938 propositions comptées, positions déplacées de 0,3 point au plus.
- **24 fiches de chapitre** contenues dans une autre du même numéro, rattachées à 19 h 21, validées aussi : 914 propositions comptées. Libertés et ordre passe de −2 à +3,5,
  l'accueil des étrangers de +20 à +18, l'axe société de la carte de +9 à +10, le reste bouge de 0,4 point au plus ; toujours 8e sur 22.
- **Titre corrigé** : `m-villepin-1144` disait « confié aux communes », le programme dit « aux régions » (`resumes_reecrits_2027/appliquer.py --textes`, validé).
- **Publication** : `q2-v8` venait d'être fusionnée dans `pipeline-unifie` et une collecte tournait ; le paquet a donc été fait dans une copie figée (`git archive 067f304`, export et
  index de 19 h 33), sans le code v8. Par rapport à l'export en ligne, seuls changent les 98 rattachements, le titre, et ce qui en découle (sujets, 56 rapprochements, totaux).
  Code identique. Contrôlé sur le site : 914 propositions, titre juste, recherche « Sens » et mesure d'audience ouvertes, réponses des relecteurs intactes.

## Index de la recherche « Sens » complété (22 h 30)

- **Index** : 12 textes nouveaux calculés (6 millionièmes de dollar, plafond de 0,05 $), soit 13 fiches revenues dans la recherche. Aucune proposition comptée n'en est absente.
- **Publication** depuis une copie de `067f304`, sans le code v8 : par rapport au site de 22 h 24, seuls changent l'index et les liens « même sujet » de 7 fiches. Les 717 tests passent.
  Contrôlé sur le site : fichiers identiques au paquet, 914 propositions pour Villepin, aucune erreur dans le navigateur, « Sens » proposée (pas de recherche réelle lancée), réponses des
  relecteurs intactes.
- **GitHub** : seuls les trois commits de Villepin (`067f304`) sont poussés. La v8 et les commits de suivi écrits par-dessus restent en local.

## Reste à faire

- La page modifiée par `q2-v8` (`fiche.js`, `pages.js`, Méthode) n'est pas en ligne : publier depuis le dossier principal l'enverrait.
- `m-villepin-0163` : sa version en attente répète `m-villepin-0832`, à trancher dans la file de validation.
