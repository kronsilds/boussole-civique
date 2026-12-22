# Passage de la grille cible en production, 22 décembre 2026

**Appliqué aux données locales le 22 décembre à 16 h 13, avec l'accord de l'utilisateur. Commité le même jour, sans publication ni appel payant.**

- **Sauvegarde** : `boussole_sauvegarde_20261222_155844.zip`, vérifiée sur E: et sur OneDrive. Copie rapide des fichiers remplacés dans `sauvegardes/avant_migration_sujets_2026-12-22/`.
- **Résultat** : 13 743 propositions comptent, 680 reprises, 245 incluses, 172 sans mesure. 202 sujets ont leur page. Aucune note, aucun titre, aucune citation n'a changé.
- **Précisions** : 37 écrites par `appliquer_precisions.py` ([textes](textes_precises.txt)). `m-dupont-aignan-0433` contenait déjà la sienne, dans une version qui attend une validation. `m-le-pen-0108` a été écrite à 17 h 34, après relecture par l'utilisateur, avec le montant du contre-budget (8,9 milliards d'euros, p. 12) ; copie des fichiers d'avant dans `sauvegardes/avant_precision_0108_2026-12-22/`.
- **Une précision survit à la relecture de sa source** : la version garde l'empreinte du texte qu'elle complète (`complete`, `base_2027.texte_connu`). Si la source change vraiment, son nouveau texte entre et passe en file de validation.
- **Descriptions** : coupées à 800 caractères au lieu de 500 dans l'export. 19 étaient tronquées, elles sont entières.
- **Adresses** : les 15 qui disparaissent renvoient (302) au candidat ou au thème (`Corpus.redirection`).

Reste à faire, avec accord : relire 324 réponses (0,15 $) ; indexer 37 textes pour la recherche par le sens (moins de 0,01 $), sans quoi ces 37 propositions n'y apparaissent pas et n'ont pas de rapprochement ; publication ; renotation.

**Dates affichées, corrigées le 22 décembre** (`dates_2027.py`, à chaque export, sans toucher à la base) : un document sans date propre recevait celle du programme principal. Elle est remplacée par la date du titre, sinon par le mois de l'adresse ; un mois seul s'affiche sans jour. 1 890 propositions et 38 documents corrigés, aucun autre champ changé. Second passage, avec l'accord de l'utilisateur : les 565 propositions de six cahiers de Roussel prennent le mois de leur mise en ligne (horodatage de l'adresse, décembre 2025 à mai 2026, ce que confirme la note du registre) ; 43 n'ont plus de date, faute de preuve (37 du plan budget de Zemmour, 6 d'Arthaud). Le registre signale pour ce plan une infographie du 24 septembre 2026, non reprise. Copie d'avant : `sauvegardes/avant_dates_2026-12-22/` et `avant_dates_restantes_2026-12-22/`.

**Lien affiché, corrigé le 22 décembre** (`base_2027.aligner_source`, à chaque export) : lien, titre, page et date viennent de la source de la citation affichée. 17 propositions corrigées. Les autres cas repérés étaient justes : leur nouvelle version attend une validation, et le lien correspond à la version encore publiée. Copie d'avant : `sauvegardes/avant_liens_2026-12-22/`.

Pour toute autre fiche précisée ensuite : ajouter la ligne à `textes_precises.txt`, lancer `appliquer_precisions.py --ecrire`, puis `preparer_production.py`, et reprendre le classement et les rôles, dont les empreintes changent. **Ne plus relancer `preparer_production.py` une fois que la chaîne a classé des propositions nouvelles** : il ne connaît que les 14 840 fiches d'aujourd'hui.

**Revenir en arrière** : remettre les fichiers de la copie rapide, supprimer `donnees/roles_propositions_2027.json`, relancer `mise-a-jour`.

Ci-dessous, le chiffrage et la préparation, tels qu'ils étaient avant l'application. Calcul reproductible, sans appel : `python -B docs/notes/audit_grille_2027/cible/chiffrer.py`.

## Coût

| Étape | Coût estimé | Nécessaire ? |
| --- | ---: | --- |
| Reprendre `classement.csv` directement | 0 $ | Oui |
| Faire reclasser les 14 840 fiches par le modèle | 13,81 $ en direct, 6,90 $ en batch (borne haute) | Non : cela remplacerait les choix validés |
| Relire les réponses aux questions des sujets | 0,16 $ pour 350 fiches, dont 199 (0,08 $) attendent déjà | Pas pour basculer : une fiche non lue s'affiche sans réponse |
| Relire les notes des 38 textes précisés | moins de 0,10 $ | Non, si elle est faite avec la renotation |
| Renotation complète, 13 743 propositions | environ 26 $ (règle de trois) | Séparée |

La renotation part du coût réel de novembre : 20,91 $ pour 11 054 mesures. Le prix des lecteurs a changé depuis et le questionnaire v8 est plus long. À chiffrer de nouveau avec la version choisie.

## Pourquoi la reprise directe est gratuite

La production lit `donnees/classement_sous_themes_2027.json` : pour chaque fiche, un sujet et l'empreinte du texte classé. `completer_classement` ne fait lire que les fiches nouvelles ou dont l'empreinte a changé. Écrit depuis `classement.csv` avec les empreintes actuelles, ce fichier ne laisse aucune fiche à classer. 1 921 fiches changent de sujet ou en gagnent un.

## Pièges

1. **Ne pas lancer `sous_themes_2027.py --appliquer` après avoir changé la grille.** Il reconstruit le classement depuis le cache, dont la clé contient la grille : il écrirait 0 fiche sur 14 840. **Bloqué le 22 décembre** : la commande refuse d'effacer un classement valable, et le plan dit que ces fiches sont déjà classées.
2. **Ne pas changer `theme_id` dans la base.** Il fait partie du texte envoyé aux lecteurs, donc de la clé du cache des notes : le changer relancerait la notation. Le garder en historique, et décider à la renotation si les lecteurs reçoivent la catégorie, ou rien.
3. **Ne pas utiliser la décision « fusion » pour les reprises.** Elle retire la fiche de l'export, alors qu'elle doit rester consultable avec sa source.
4. **Écrire les 38 précisions avant les empreintes**, sinon ces fiches repassent au classement.
5. **La grille seule ne suffit pas.** Sans les rôles, l'export ferait encore compter les 680 reprises, les 245 incluses et les 172 sans mesure.

## Code préparé le 22 décembre

`roles_2027.py` lit `donnees/roles_propositions_2027.json`. **Ce fichier active la migration.** Sans lui, l'export ne change pas (vérifié : identique sur les 14 840 fiches).

- **`t` devient la catégorie du sujet** dans l'export. Les vues qui lisent `t` suivront donc sans être réécrites. L'ancien thème reste dans la base (`theme_id`).
- **`ro` et `rv`** : rôle d'une fiche qui ne pèse pas, et fiche vers laquelle elle renvoie. Une fiche sans sujet a `t` vide et le rôle `a_classer`.
- Ces fiches ne comptent plus pour ouvrir la page d'un sujet, ne sont plus proposées chez les autres candidats, et leurs réponses aux questions ne sont pas payées.
- **Texte changé ou fiche de référence absente** : la décision ne s'applique plus, la fiche pèse de nouveau et l'étape `controle` la signale.

`preparer_production.py` écrit la grille, le classement et les rôles dans un dossier à part. Il refuse `donnees/`. Essai en mémoire avec ces fichiers : 13 743 propositions comptent, 680 reprises, 245 incluses, 172 sans mesure, aucune à classer. 202 sujets auraient leur page, contre 187.

`classement_sous_themes_2027.json` n'est plus ignoré par git : il ne se refait plus depuis le cache. Commité avec les rôles.

Pas encore fait : dates vérifiées par document ; repérage des doublons dans les nouvelles fiches ; ne plus payer la notation des fiches qui ne pèsent pas.

## Interface adaptée le 22 décembre

Essayée sur une copie complète des données, avec la chaîne gratuite entière. Avec l'export actuel, l'affichage ne change pas.

- **Carte, listes et calculs** ne lisent que les 13 743 propositions qui comptent. Le journal et la page Sources suivent le même total.
- **Reprises et fiches incluses** : 923 se lisent dans la fiche de leur proposition, sous « Autres passages de ses documents », avec citation et source. Leur ancienne adresse ouvre cette proposition, et la recherche, par mots ou par le sens, y mène aussi.
- **Textes sans mesure** : 174 sur la page fixe du candidat, section repliée « Passages sans mesure précise », avec un lien depuis sa fiche sur la carte. Ce sont les 172, plus 2 reprises de ces textes.
- **Tableau de bord** : catégorie du sujet et rôle affichés, filtre par catégorie, y compris dans la recherche par le sens.
- **Pictogrammes** : les 20 catégories ont le leur, contrôlé par un test.
- **Pages fixes** : 631 au lieu de 626, aucun lien mort. 15 adresses disparaissent, car le candidat n'a plus de proposition dans cette catégorie (par exemple `/candidats/markovic/culture`) ou le sujet a été remplacé (`/themes/culture/publicite-audiovisuel-prive`). Redirigées à l'application.

Non vérifié : la recherche par le sens avec de vraies réponses de l'API (payante). Essayée avec des réponses simulées. Le test automatique de cette recherche demande Chromium et n'a pas tourné ici.

## Ordre proposé

1. Préparer le code, sans toucher aux données : fait, sauf les points ci-dessus.
2. Adapter la constellation, les pages fixes et le tableau de bord : fait.
3. Essayer le tout sur une copie des données et comparer avec l'export actuel : fait.
4. Sauvegarder, puis appliquer précisions, grille, classement et rôles en une fois : fait.
5. Relire les réponses aux questions, avec plafond. Publier. La renotation vient ensuite.

L'étape 5 demande un accord.
