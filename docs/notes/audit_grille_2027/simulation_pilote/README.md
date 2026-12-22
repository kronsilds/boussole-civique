# Constellation 2027 · Simulation des 300 propositions

[Ouvrir le comparatif interactif](comparatif.html) · [Grille révisée](grille.csv) · [Détail des 300 propositions](propositions.csv) · [Flux](flux.csv) · [Coordonnées](coordonnees.csv)

**Version pilote-2027-v1 · Étude locale.** Le troisième choix de [l’étude](../../etude_themes_sujets_2027.html) est simulé après la [double lecture](../contrelecture/README.md). Le sujet principal fixe le thème public. Sans principal, on conserve le thème publié. Aucun lien secondaire ne crée un point, un poids, une réponse ou un droit à une page. Aucun appel payant, reclassement appliqué ou déploiement.

## Ce que change la grille

| Indicateur | Publié | Parent des anciens sujets | Grille révisée |
|---|---:|---:|---:|
| Propositions ayant un sujet sur 300 | 240 | 240 | 260 |
| Sans sujet | 60 | 60 | 40 |
| Déplacements par rapport au publié | 0 | 142 | 163 |
| Liens secondaires | 0 | 0 | 125 |
| Bulles sur les 10 796 propositions visibles | 356 | 351 | 348 |
| Bulles avec au moins 10 points d’écart sur un axe comparable | 0 | 28 | 25 |
| Dont au moins 5 notes de chaque côté sur cet axe | 0 | 9 | 7 |
| Plus grand écart d’une étoile sur un axe | 0 | 4,66 | 4,54 |

La couverture passe de 80 % à 86,7 %. **34 textes gagnent un sujet et 14 en perdent un.** Les 40 replis comprennent 19 textes sans sujet assez précis, 15 cas composites ou mixtes, 4 questions de périmètre et 2 contextes insuffisants. Aucun texte supprimé ou découpé. Les six écarts signalés par la première lecture sont conservés dans le tableau et les filtres. Les fiches 79, 91 et 300 sont analysées dans leur version publiée.

La révision évite 21 déplacements mécaniques mais en ajoute 42, dont 17 vers Sport. Parmi les 121 textes qui bougent sous les deux hypothèses, 19 changent aussi de destination. Les 163 déplacements (54,3 %) reflètent la composition volontairement difficile du pilote. Ne pas appliquer ce pourcentage au corpus. Les 134 modifications de clé de sujet comprennent les changements dus aux scissions. Inversement, 79 textes se déplacent tout en conservant la même clé.

## Grille et règles retenues

La [grille JSON de travail](grille.json) possède 195 sujets et 20 parents. La [table de correspondance](correspondance.csv) reprend les 191 anciennes clés. Elle indique les descendants des sujets et ne prétend pas résoudre la destination individuelle des textes hors pilote. Les anciens chemins scindés devront mener à un choix. Les nouvelles clés sont expérimentales.

| Ancien ensemble | Principaux observés dans la grille révisée, sur tout le pilote |
|---|---|
| Accords commerciaux et sanctions | Accords commerciaux 12, sanctions internationales 2 |
| Recherche et universités | Politique de recherche 9, enseignement supérieur 6 |
| Service civique et national | Engagement et service civique 12, service militaire 2 |
| Création | Sport et vie sportive 20, chez 5 candidats |

Seuls Sport et Nationalisations, privatisations et entreprises publiques (19 textes, 10 candidats) atteignent les deux seuils **dans cet échantillon**. Les pages existantes restent intactes. Le véritable seuil devra être recalculé sur le corpus complet. Vérifier la proximité des fiches 27 et 46 avant de publier une page Sport.

Les [frontières](frontieres.json) précisent notamment la priorité au secteur sur l’outil IA, à la prestation sur le public concerné et au socle obligatoire sur l’option militaire. Les 42 divergences de principal sont résolues dans le simulateur. Pour les deux arbitrages conditionnels, la fiche 30 relève des équipements mutualisés et la 185 de la planification, car il s’agit d’une commande explicite de scénarios.

**Liens secondaires.** 188 textes sans lien, 99 avec un lien, 13 avec deux justifications distinctes. Les [motifs individuels](liens.txt) renvoient au rang du pilote et au [numéro de la grille de lecture](../contrelecture/aveugle/grille.txt). Le tableau des propositions donne les libellés correspondants. Les frais d’inscription seuls restent dans le supérieur, le métier ne crée pas automatiquement un lien vers le salaire général, le chiffrage budgétaire n’ajoute pas de lien. Pour les cas conditionnels, les règles de décision européennes, les plans de rattrapage et les transferts de contrôle sont retenus lorsque la description les étaye. Le statut de l’enseignant prime sur le lieu universitaire. La pertinence de 90 % des liens n’est pas établie par le fait de les avoir sélectionnés.

## Effet sur la carte

Le calcul reprend les fonctions de la carte, les axes Économie et Société et la moyenne robuste pondérée. Seul le champ thématique des 300 fiches est remplacé en mémoire pour ces calculs. Les 10 496 autres fiches visibles sont fixes. Les coordonnées précèdent l’écartement graphique. Les axes non comparables sont laissés vides. Les valeurs d’effectif vides dans le CSV des coordonnées correspondent à une bulle absente ou à une étoile.

- **Glucksmann, Culture** passe de 14 à 12, contre 11 mécaniquement sur le pilote. La fiche 1 reste dans Culture et retrouve les accords commerciaux par un lien. La fiche 33 d’Asselineau est classée en Sanctions internationales, liée au terrorisme.
- **Branco, Santé** passe de 74 à 73. Société évolue de +37,8 (4 notes) à +24,5 (2 notes), contre −43 (3 notes) dans la bascule mécanique. Les effectifs notés rendent cette position fragile.
- **Markovic, International** passe de 10 à 0. Six textes sont retrouvés en Économie, trois en Écologie et un en Agriculture. Préserver une page d’orientation et les ancres de proposition.
- **Sept autres bulles** d’une seule proposition disparaîtraient chez Arthaud (Fiscalité), Kazib (Écologie, Énergie, Famille et International) et Zemmour (Écologie et Numérique). Aucune nouvelle bulle. Les 19 étoiles positionnables restent sous dix points de variation sur chaque axe.

Les effectifs du comparatif initial peuvent différer car il simulait le déplacement de toute la vue. Ici les trois colonnes sont calculées sur le même périmètre d’intervention limité aux 300 textes.

## Questions et traçabilité

Parmi les 20 fiches avec réponse existante, écarter les anciennes réponses des fiches 174 et 230 dans tout futur export expérimental, leur sujet change. Neuf autres nécessitent une relecture (sept minima sociaux et les deux arbitrages 277 et 290), neuf un contrôle de signature. Six entrées dans un sujet à question permettraient une nouvelle lecture. Aucun code de réponse n’a été généré, copié ou supprimé.

L’export de travail a été réécrit pendant la préparation avec la même date interne du 20 décembre 2026 à 23 h 14 UTC. Son empreinte diffère de la première étude. Les 300 titres, citations et descriptions coïncident avec ceux des lectures. Les identifiants, thèmes et sujets des 10 796 textes visibles et l’ensemble du bloc calculé du comparatif initial sont vérifiés à l’identique avant génération. Les [empreintes de cette simulation](reference.sha256) distinguent les entrées réellement utilisées. Ces contrôles ne signifient pas que chaque octet de l’ancien export a été restauré.

## Reproduction

À la racine du dépôt avec Node 24, la première commande régénère uniquement les sorties de ce dossier. Le simulateur ne lit pas le code Python de publication. La seconde commande vérifie les chiffres, les trois cas, les filtres et la déduplication sur un modèle de document en mémoire.

~~~text
node docs/notes/audit_grille_2027/simulation_pilote/simuler.cjs
node docs/notes/audit_grille_2027/simulation_pilote/verifier.cjs
~~~

La génération répétée donne des tableaux et un HTML identiques. Les tests hors navigateur sont passés. La vérification visuelle sur ordinateur et mobile reste à faire, le navigateur intégré ayant refusé l’ouverture directe du fichier local.
