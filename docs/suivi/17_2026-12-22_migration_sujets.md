# Suivi : un seul classement, par sujet, et les sujets dans l'interface (2026-12-22)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [16](16_2026-12-18_trois_affichages.md).

**Appliqué aux données locales et commité le 2026-12-22. Pas publié.** Aucun appel payant, aucune note changée.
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

## Ouvert

- Publier. Relire 324 réponses aux questions des sujets (0,15 $) et indexer 37 textes pour la recherche « Sens » (moins de
  0,01 $) : d'ici là, ces réponses manquent et ces 37 propositions n'apparaissent pas dans cette recherche.
- Renotation complète, environ 26 $, à chiffrer de nouveau avec la v8.
- Repérage des doublons dans les nouvelles fiches, à intégrer à la chaîne ; ne plus payer la notation des fiches qui ne pèsent pas.
- `m-dupont-aignan-0433` : version à valider dans le tableau de bord.
- Restent hors de ce commit, dans l'arbre de travail : le nettoyage des citations et de la pagination, la comparaison des
  réponses question par question, les ajouts au registre (Ruffin, Roussel) et les audits du questionnaire v8.
