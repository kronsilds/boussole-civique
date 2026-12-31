# Suivi : un seul classement, par sujet, les sujets dans l'interface, nettoyage des textes et réponses par sujet (2026-12-22)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 16](16_2026-12-18_trois_affichages.md) · [Suivant · 18](18_2026-12-23_ux_fiche_et_sujet.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Migration appliquée aux données locales et commitée (`55f3093`), puis publiée sur atlasdesprogrammes.fr le 2026-12-22 à
22 h 33.** Aucun appel payant, aucune note changée.
Détail, chiffres et retour en arrière : [note de passage](../notes/audit_grille_2027/cible/passage_en_production.md) ;
contexte et règles de l'utilisateur : [passation](../notes/passation_migration_themes_sujets_2027.md).

## Classement

- Le thème affiché d'une proposition est la catégorie de son sujet. L'ancien thème reste dans la base (`theme_id`, clé du
  cache de notation), en historique.
- Grille de 213 sujets (191 avant), dans les mêmes 20 catégories. 202 sujets ont leur page.
- 14 840 fiches publiées, dont 13 743 comptent : 680 reprises d'une autre fiche, 245 incluses dans une plus large et 172 sans
  mesure ne pèsent plus. Elles restent lisibles avec leur source (`roles_2027.py`, `donnees/roles_propositions_2027.json`).
- `donnees/classement_sous_themes_2027.json` est versionné : il contient des choix validés et ne se refait plus depuis le cache.
- 37 textes précisés d'après une autre source du même candidat ; la relecture de leur source ne les efface pas.

## Corrections à l'export

- **Dates** (`dates_2027.py`) : un document sans date ne reçoit plus celle du programme principal. Une date partielle reste
  partielle.
- **Liens** : lien, titre, page et date viennent de la source de la citation affichée (17 propositions corrigées).
- Descriptions coupées à 800 caractères au lieu de 500. Les adresses de page disparues sont redirigées.

## Interface

- « Rangées » : un thème ouvert montre ses sujets au bout de branches, puis leurs propositions ; survol, infobulles, animations
  d'un niveau à l'autre (`web/constellation/rangees_sujets.js`).
- Fiche d'un candidat sur un thème : propositions rangées par sujet. Fiche d'une proposition : son sujet dans le fil d'Ariane.
- Graisses allégées sur la carte et les pages fixes.

## Vérifié

- Tests passés sur le contenu exact du commit, extrait à part, et sur l'arbre de travail complet.
- Navigateur, à 1440 et 375 px, clair et sombre, noms masqués, aide et visite guidée. Pas encore essayé sur un vrai téléphone.

## Nettoyage des textes de lecture (travail des 20 et 21 décembre, commité à part le 22)

- Césures, ligatures, caractères invisibles, folios et en-têtes récurrents retirés de la copie lue par les modèles et de
  l'affichage : 2 099 fiches, dont 519 citations. Base, corpus, notes et clés de cache inchangés ; l'ancien texte reste dans
  `original` à l'export. Détail : [bilan](../notes/bilan_nettoyage_2027.md).
- La branche `q2-v8` a déjà sa version (`1cf4644`, `ad97e8b`). Même code, avec en plus le nettoyage de `point` pour ses essais.
- Corrigé avant le commit : `recherche_semantique_2027.py` chargeait le nettoyage dès le démarrage, or le paquet du site ne le
  contient pas. Le serveur n'aurait pas démarré à la prochaine publication. Un test lance désormais le serveur avec les seuls
  modules du paquet.

## Réponses par sujet (travail des 20 et 21 décembre, commité à part le 22)

- **Comparaison question par question** : deux propositions peuvent se rejoindre sur une question et diverger sur une autre.
  Dans ce cas la carte ne les relie plus. Une question sans camps opposés donne « même catégorie », ce qui n'est pas un accord.
- **Quatre sujets reformulés** : Schengen et frontières (4 questions au lieu de 2), remboursement des soins, appartenance à
  l'Union européenne (3 au lieu de 1), OTAN et dissuasion (4 au lieu de 2). Camps retirés sur la dette, la justice des mineurs
  et l'Ukraine. Ancien questionnaire figé dans `donnees/gel_questions_sujets_2026-12-18.json`.
- **Une réponse porte la signature de ce qui a été lu**, corrections comprises. Conséquence : 196 réponses des quatre sujets
  reformulés ont été masquées jusqu'à leur relecture.
- **Lecture du 2026-12-22 au soir** (plafond 0,30 $, dépensé 0,091 $) : 324 réponses lues par Terra, 1 803 affichées, aucune en
  attente ; 37 textes indexés pour la recherche « Sens ». Un lot de 17, refusé pour un identifiant mal recopié, a été relu.
  Réponses à vérifier dans `runs/reponses_sujets_2026-12-22_213713.md` et `_213956.md`. Deux corrigées avec l'accord
  de l'utilisateur, « ne tranche pas » : `m-roussel-0489` et `m-le-pen-0186`.
- **Recherche « Sens »** : quand les filtres cachent tous les résultats, la page le dit et propose de tout afficher. Une
  correspondance faible n'est plus présentée comme une absence du sujet dans les programmes.

## Publication du 2026-12-22 (22 h 33, export de 21 h 43)

- **Espace presse** : la construction du paquet échouait sur les passages sans mesure. CSV et JSON passent au schéma 2, avec
  `role` et `compte_avec` ; les chiffres ne portent que sur les 13 743 propositions qui comptent (`02992a6`).
- **Écarts avec le site du 18 décembre** : aucune fiche ajoutée ni retirée, aucune note changée, 3 436 thèmes et 2 498 dates
  modifiés. Ordre gauche-droite : deux paires voisines inversées. Écarts plus forts sur les petits axes (Le Pen, institutions,
  de −43 à −13 avec les mêmes 15 mesures). Egger n'a plus de position en économie, ni Arthaud sur les alliances : leur seule
  note venait d'un passage sans mesure. 91 notes de fiches rattachées ne comptent plus, leur fiche principale n'en ayant pas
  sur cet axe : à reprendre avec la renotation.
- **Coulisses** : le bilan de la relecture au hasard est en ligne (258 réponses justes sur 466, 116 résumés fidèles sur 120).
- **Contrôles en ligne** : 42 fichiers identiques au paquet, pages et redirections, « Rangées », « Sujet », téléphone, aucune
  erreur. Service à 424 Mo sur 734 après redémarrage ; il était à 511 Mo avant, après un jour de marche. Recherche « Sens »
  proposée, mais pas essayée avec une vraie requête.

## Ouvert

- Surveiller la mémoire du service pendant quelques jours.
- Renotation complète, environ 26 $, à chiffrer de nouveau avec la v8.
- Repérage des doublons dans les nouvelles fiches, à intégrer à la chaîne ; ne plus payer la notation des fiches qui ne pèsent pas.
- `m-dupont-aignan-0433` : version à valider dans le tableau de bord.
- Restent non commités, dans l'arbre de travail : les ajouts au registre et à la veille (Ruffin, Roussel, retraits de
  l'amont), les audits du questionnaire v8 et les fichiers de communication d'Atlas.
