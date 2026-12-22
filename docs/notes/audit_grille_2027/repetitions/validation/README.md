# Relecture des 308 paires prioritaires · 21 décembre 2026

[308 avis et extraits](paires_relues.csv) · [108 groupes](groupes.csv) · [218 textes et sources](membres.csv) · [Centres avant et après](candidats.csv) · [Détail des bulles touchées](bulles.csv) · [Règle validée et étude Kazib](../README.md)

**Je recommande de retenir 36 groupes pour la simulation prudente et de suspendre le calcul pour les 72 autres groupes confirmés.** Les 14 840 fiches restent intactes. La simulation prudente les représente par 14 803 unités. Les autres répétitions possibles, notamment les niveaux C et D, restent comptées séparément.

## Lecture sur les extraits publiés

| Priorité | Reprises | Réserves | Décisions distinctes | Total |
|---|---:|---:|---:|---:|
| A | 23 | 3 | 2 | 28 |
| B | 88 | 136 | 56 | 280 |
| Ensemble | 111 | 139 | 58 | 308 |

Les numéros suivent les lignes de données du [repérage initial](../paires.csv). Le registre [lecture.json](lecture.json) fixe les avis et les références par paire avant calcul des notes. Chaque confirmation porte sur les extraits locaux, sous réserve de validité chronologique des documents d’origine. Aucune consultation externe ni validation humaine nouvelle. Une précision compatible peut expliciter le même instrument. Un changement de cible, de montant ou d’instrument empêche le regroupement. Une réserve signale surtout un recouvrement partiel, une mesure composite ou une condition à vérifier. Les 197 paires sans confirmation ne déclenchent aucun regroupement.

- **87** — les 600 000 rénovations annuelles en moyenne et le pic à 800 000 sont explicitement compatibles. **96** — les deux citations visent le parc électrique français malgré le titre plus étroit de la seconde fiche.
- **20** — l’extension aux bénévoles et à la garde d’enfants justifie de séparer cette ancienne réserve du niveau A. **5, 74, 105, 136 et 164** — écarts de tarifs, budgets, seuils ou bases de calcul.
- **188, 259 et 277** — une fiche commune réunit pompes à chaleur et dividende climatique. Les deux instruments restent autonomes. Aucun regroupement par chaîne.
- **G079** — Marine Le Pen, suppression totale de la CVAE. Les paires 79 et 186 ont 0346 en commun. Vérification complémentaire de 0300 et 0555, qui explicitent bien la même suppression. Référence 0555, note Économie +60 pour les trois, poids cumulé 5,04 ramené à 1,74.
- **G198** — Marine Le Pen, remplacement de l’AME par l’AMU. Les paires 198, 210 et 234 décrivent un seul triplet. Référence 0057, calcul suspendu. Les références du tableau des groupes prévalent sur les choix locaux de chaque paire.

Au total, 106 groupes de deux et deux de trois réunissent 218 des 575 textes signalés. Les groupes sont disjoints. Un regroupement intégral retirerait 110 contributions redondantes. Aucun texte, lien ou historique ne serait supprimé.

## Trois simulations à grille constante

Les 300 destinations du pilote sont reprises en mémoire dans tous les scénarios, les autres thèmes restent ceux de l’export. La comparaison isole la pondération. La référence est choisie sur le texte. Le groupe conserve ses notes et le maximum des poids individuels. Le moteur local recalcule les moyennes robustes et le poids des thèmes sur les unités restantes. Les poids du tableau sont les sommes de weightOf avant filtrage des notes et quantiles.

| Scénario | Groupes simulés | Unités | Poids cumulé | Candidats touchés | Bulles touchées |
|---|---:|---:|---:|---:|---:|
| Avant | 0 | 14 840 | 12 144,56 | 0 | 0 |
| Strict | 1 | 14 839 | 12 143,88 | 1 | 1 |
| Prudent | 36 | 14 803 | 12 106,68 | 11 | 27 |
| Exploratoire | 108 | 14 730 | 12 037,22 | 13 | 81 |

Le scénario **prudent** exige le même thème, au moins un axe noté pour tous et aucune note partiellement manquante. Un axe absent chez tous reste vide. J’ai pris un écart maximal de **10 points ou plus** entre membres comme seuil de suspension sur chaque axe. Ce seuil de travail reste à arbitrer. Les 72 suspensions se décomposent par ordre de priorité en 19 divergences de thème, puis, à thème identique, 27 groupes sans aucune note, 17 avec couverture inégale et 9 avec notes divergentes. Le scénario **strict** exige en plus deux axes complets, ce qui ne conserve que G218. Le scénario **exploratoire** force chaque groupe sur sa référence, même si une coordonnée manque ou si le thème diverge. Il mesure le risque de cette hypothèse.

Parmi les 20 candidats visibles, 25 groupes prudents touchent 9 candidats et 17 bulles, de 10 796 à 10 770 unités. Les deux candidatures retirées sont incluses dans le total complet. Delphine Batho est répertoriée sans fiche. Anasse Kazib a 23 textes, aucune paire A ou B et aucun centre à deux axes. L’expérience Total et 28 heures reste séparée.

## Résultats par candidature

Les variations sont exprimées en points Économie / Société au centre du candidat, arrondies au centième. Un tiret indique un centre indisponible. Les colonnes de groupes distinguent les reprises confirmées et le sous-ensemble prudent. Le nombre d’unités suit le scénario prudent.

| Candidature | Paires | Groupes | Retenus | Textes → unités | Δ prudent | Δ exploratoire |
|---|---:|---:|---:|---:|---:|---:|
| Nathalie Arthaud | 4 | 0 | 0 | 49 → 49 | 0 / 0 | 0 / 0 |
| François Asselineau | 0 | 0 | 0 | 255 → 255 | 0 / 0 | 0 / 0 |
| Gabriel Attal | 6 | 3 | 1 | 864 → 863 | +0,17 / 0 | +0,17 / 0 |
| Delphine Batho | 0 | 0 | 0 | 0 → 0 | — / — | — / — |
| Juan Branco | 7 | 1 | 1 | 881 → 880 | +0,02 / +0,01 | +0,02 / +0,01 |
| Bernard Cazeneuve | 2 | 0 | 0 | 174 → 174 | 0 / 0 | 0 / 0 |
| Nicolas Dupont-Aignan | 28 | 8 | 3 | 1018 → 1015 | 0 / -0,47 | -0,96 / -0,48 |
| Clara Egger | 0 | 0 | 0 | 82 → 82 | 0 / 0 | 0 / 0 |
| Raphaël Glucksmann | 4 | 0 | 0 | 441 → 441 | 0 / 0 | 0 / 0 |
| Anasse Kazib | 0 | 0 | 0 | 23 → 23 | — / — | — / — |
| Marine Le Pen | 17 | 8 | 3 | 554 → 550 | -0,62 / 0 | -1,25 / +1,83 |
| David Lisnard | 9 | 3 | 0 | 580 → 580 | 0 / 0 | +0,63 / +4,80 |
| Mira Markovic | 3 | 0 | 0 | 266 → 266 | 0 / 0 | 0 / 0 |
| Jean-Luc Mélenchon | 32 | 9 | 4 | 1729 → 1725 | -0,14 / 0 | -0,11 / 0 |
| Édouard Philippe | 28 | 19 | 7 | 465 → 458 | 0 / -0,17 | +0,78 / -0,13 |
| Florian Philippot | 2 | 1 | 0 | 200 → 200 | 0 / 0 | 0 / 0 |
| Bruno Retailleau | 27 | 10 | 3 | 994 → 991 | 0 / -0,77 | +0,38 / -1,23 |
| Erwan Rohou | 0 | 0 | 0 | 68 → 68 | 0 / 0 | 0 / 0 |
| Fabien Roussel | 15 | 1 | 1 | 956 → 955 | +0,01 / 0 | +0,01 / 0 |
| François Ruffin | 27 | 12 | 6 | 830 → 824 | +0,52 / -0,01 | +0,61 / -0,01 |
| Marine Tondelier | 54 | 23 | 5 | 3214 → 3209 | -0,06 / 0 | -0,36 / -0,01 |
| Dominique de Villepin | 40 | 10 | 2 | 1124 → 1122 | -0,20 / 0 | -0,19 / +0,02 |
| Éric Zemmour | 3 | 0 | 0 | 73 → 73 | 0 / 0 | 0 / 0 |

## Arbitrages avant généralisation

**Dans le scénario prudent**, le plus grand écart par axe au centre est de −0,77 en Société chez Bruno Retailleau. La bulle Logement de Dominique de Villepin varie de −41,62 à −35,48 en Économie. Les deux notes de la banque publique du logement sont identiques (−68). Le passage de 21 à 20 unités notées déplace les bornes de la moyenne robuste. La moyenne pondérée ordinaire varie de −33,64 à −31,82. Aucune variation de bulle n’atteint dix points et aucun axe ne disparaît. Quinze des 27 bulles touchées ont moins de cinq observations sur au moins un axe renseigné après calcul.

**En forçant les regroupements**, quatre variations dépassent dix points et une coordonnée disparaît. Je recommande de vérifier ces cinq groupes en premier.

| Groupe | Bulle et axe | Avant → après | Décision nécessaire |
|---|---|---:|---|
| G215 Lisnard | Éducation · Société | +1,33 → +64,00 | La référence 0563 sur la carte scolaire est vide sur cet axe. Vérifier le −100 de 0088 avant de passer de trois à deux notes. |
| G287 Philippot | Europe · Économie | +38,30 → +24,00 | La sortie de l’UE vaut +50 sur 0100 et reste sans note sur 0191. Il ne resterait qu’une observation dans la bulle. |
| G008 Le Pen | Institutions · Économie | +5,78 → +20,00 | Réconcilier le sujet principal de la niche fiscale entre Institutions et Fiscalité. Les deux notes sont de −30. |
| G034 Retailleau | Europe · Économie | −3,55 → +6,47 | Vérifier le sujet de l’interface IA pour les appels d’offres puis les notes de −28 et +42 entre Europe et Économie. |
| G198 Le Pen | Santé · Société | +29 → indisponible | Les deux seules notes passent dans le groupe référencé en Immigration. Arbitrer le sujet principal puis la note Économie absente de 0057. |

## Reproduction et contrôles

Depuis la racine, exécuter `node docs/notes/audit_grille_2027/repetitions/validation/simulation.cjs`. Le script vérifie l’empreinte SHA-256 de l’export, les 308 avis, les appartenances, les effectifs et les masses par candidat, ainsi que les valeurs de départ des bulles du pilote. Il réécrit uniquement les cinq CSV voisins. Les cases vides représentent les données indisponibles. L’étude ne modifie ni la base, ni l’export, ni le site. Aucun appel payant.
