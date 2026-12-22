# Registre des doublons, niveaux A à D et lecture complémentaire

22 décembre 2026. Rien n'est appliqué à la base, à l'export ou au site. Aucun appel payant.

**Le registre réunit 568 groupes et 1 248 fiches, soit 680 fiches de trop si une décision compte une fois.** Avant la lecture des 716 paires restantes, il en comptait 260, 538 et 278. S'y ajoutent 245 propositions rattachées à une fiche plus large. L'export passerait ainsi de 14 840 fiches à 13 915 propositions qui pèsent (de 10 796 à 10 110 pour les candidats visibles). Le registre contient aussi les doublons sans note. Les notes n'ont servi ni à lire le niveau D et les 716 paires, ni à construire le registre.

Toutes les paires d'un même candidat dont la similarité atteint 0,75 ont maintenant été lues. En dessous, seules l'ont été celles que le repérage initial avait retenues.

## Fichiers

| Fichier | Contenu |
|---|---|
| [groupes.csv](groupes.csv) | Un groupe par ligne : membres, fiche de référence, origine, sujets actuels, empreinte des textes |
| [relations.csv](relations.csv) | Paires liées sans être des doublons : inclusions, cadres, chevauchements |
| [rattachements.csv](rattachements.csv) | Une ligne par proposition incluse : ses fiches, la fiche large, celle qui porte le poids, les catégories |
| [verifications.txt](../complement/verifications.txt) | Désaccords entre relectures, tranchés dans les sources |
| [avis_49.txt](../complement/avis_49.txt) | Versions et cas ambigus, tranchés dans les sources |
| [Niveau D : décisions](../niveau_D/decisions.txt) et [paires](../niveau_D/paires_relues.csv) | 668 paires |
| [Complément : décisions](../complement/decisions.txt) et [paires](../complement/paires.csv) | 716 paires, et 22 liens (S) relevés en lisant ou en vérifiant |
| [suspendus.txt](../complement/suspendus.txt) | 15 reprises un temps suspendues, aujourd'hui appliquées |

Les numéros R001 à R568 changent à chaque reconstruction. Citer les fiches, pas ces numéros.

## Lectures

| Décision | Niveau D | Complément | Effet |
|---|---:|---:|---|
| Reprise ou reformulation | 125 | 423 | Même décision, un seul groupe |
| Inclusion | 132 | 119 | Une fiche est contenue dans une autre, plus large. Elle lui est rattachée |
| Cadre et application | 77 | 82 | Orientation et une de ses mesures, les deux comptent |
| Chevauchement | 13 | 56 | Un élément commun, les deux comptent |
| Distincte | 321 | 36 | Aucun |

La part de reprises est bien plus forte dans le complément. Ces paires sont plus proches par le sens et opposent presque toujours deux documents du même candidat, qui reformulent la même mesure.

J'ai fait ces lectures seul, en une passe, sur les titres, descriptions et citations, sans rouvrir les documents sources, sauf pour les 74 cas vérifiés ensuite (voir plus bas). J'ai ensuite contrôlé les reprises dont les chiffres diffèrent, celles dont la référence est hors de la paire et les inclusions dont le texte inclus est le plus long.

D476 oppose deux fiches de Philippe (0002 et 0169) qui annoncent une priorité sans aucune mesure. Elles sont distinctes, mais leur place parmi les propositions est à revoir.

## Origine des groupes

291 groupes viennent du seul complément, 101 du seul niveau D, 90 des niveaux A et B, 34 du niveau C. 52 réunissent plusieurs niveaux.

- **Groupes sans note, sous condition, « version » et G030** : tous inscrits. Leur mise à l'écart tenait au calcul des notes. Les dix groupes sous condition (G036, G067, G096, G198, G213, G250, C017, C029, C054, C117) ont été relus dans leurs sources le 22 décembre : chacun décrit une seule mesure.
- **C151 (Le Pen, 0059 et 0107)** : inscrit le 22 décembre sur votre décision. Les deux fiches reprennent la même ligne du même document, à deux pages différentes. Référence : 0059, choisie par vous, car elle précise la nature de la mesure. Le document le confirme : la ligne figure sous « Dépenses sociales », pour 3 milliards sur 20,2 milliards d'économies (p. 4), et l'annexe reprend le même montant (p. 11). **À la renotation, lire cette mesure avec ce contexte** : la citation seule ne dit pas qu'il s'agit d'une économie.

## Un seul sujet par groupe

Dans le classement en production, 135 groupes n'ont pas un sujet unique : 84 en ont plusieurs, 26 ont un sujet et un membre sans sujet, 25 n'en ont aucun. Dans 80 groupes, les fiches iraient aujourd'hui dans des catégories différentes.

**Vous avez validé un avis pour chacun des 135 le 22 décembre** : [avis](sujets_proposes.txt) et [tableau](sujets_groupes.csv). [sujets_registre.csv](sujets_registre.csv) donne le sujet principal retenu pour les 568 groupes, écrit par `sujets_groupes.py`. Le classement en production n'est pas modifié. 66 avis sont de certitude forte, 66 moyenne, 3 faible.

- **Sujets à créer**, pour 8 groupes : impôt sur le revenu et réforme fiscale (3), emploi des seniors (2), sport, loisirs et vacances (2), gratuité de l'école (1).
- **Aucun sujet** pour 2 groupes (cazeneuve-0156, roussel-0320) : ce sont des principes généraux, sans mesure.
- **Frontière « rénovation »** : `renovation-energetique` (Énergie) et `renovation-logement` (Logement) se recouvrent. Décision : tout logement va dans `renovation-logement`. Les bâtiments publics ou tertiaires, la filière et les textes sur les bâtiments en général restent dans `renovation-energetique`. 34 fiches changent.
- **Frontière « carbone »** : taxes, prix et marchés du carbone vont dans `fiscalite-ecologique` (Fiscalité). 5 fiches changent. `taxe-carbone` (Écologie) est conservé : malgré son identifiant, il porte surtout sur la neutralité climatique. Liste des deux frontières : [frontieres.txt](frontieres.txt).
- **Inclusions** : [sujets_inclusions.csv](sujets_inclusions.csv) liste les 38 fiches incluses dont la catégorie diffère de celle de la fiche large après ces propositions, ou dont l'une des deux n'a pas de sujet. 14 donnent un sujet secondaire, 14 un sujet principal à une fiche large qui n'en a pas, 10 rien.

## Inclusions, règle adoptée le 22 décembre

**La fiche incluse est rattachée à la fiche large. Elle reste consultable avec sa source, mais ne pèse plus seule.** La fiche large garde son poids. Exemple chez Ruffin : 0193 contient le seuil carbone du bonus et le leasing public, 0836 ne contient que le leasing.

Les 257 inclusions donnent 245 propositions rattachées, soit 262 fiches.

- **Groupes** : si une fiche incluse appartient à un groupe, tout le groupe est rattaché. C'est le cas de 12 groupes, relus un à un.
- **Chaînes** : si la fiche large est elle-même incluse dans une autre, le poids va à la dernière (colonne `porteuses`).
- **Plusieurs fiches larges** : 3 propositions en ont deux. Cela ne change rien au calcul, puisqu'elles ne pèsent pas.
- **Autre catégorie** : 22 propositions sont aujourd'hui dans une autre catégorie que leur fiche large, et ne pèseront donc plus dans la leur. Leur sujet peut devenir un sujet secondaire de la fiche large (voir plus haut).

## Désaccords avec les relectures antérieures, tranchés le 22 décembre

25 liens contredisaient une relecture des niveaux A à C. Vérifiés dans les documents collectés, ils désignent tous une même mesure. **Vous avez validé leur regroupement et il est appliqué.** Preuves, pages et fiches de référence : [verifications.txt](../complement/verifications.txt).

- **Quatre avis moins certains** : C090, C138 et 102 (Tondelier), C023 (Retailleau). À relire en premier en cas de doute.
- **C103, D305 et D614** (Villepin, niches fiscales) sont réglés par la même vérification.
- **E668** n'est plus une inclusion, mais un cadre et son application : 1305 (Tondelier, panier de biens essentiels) ne contient pas le blocage des prix.
- **102** : le groupe formé par 0746 et 0805 est rattaché à 0118, qui contient l'interdiction à l'école avant six ans. La prévention dans les familles, propre à 0805, ne pèse donc plus.

## Versions et cas ambigus, tranchés le 22 décembre

Les 25 paires de versions et les 24 cas ambigus ont été relus dans les documents collectés. **Vous avez validé les avis et ils sont appliqués** : 31 reprises, 6 inclusions, 6 chevauchements, 3 cadres et applications, 3 paires distinctes. Preuves et fiches de référence : [avis_49.txt](../complement/avis_49.txt).

- **Quatre avis fragiles, tous chez Dupont-Aignan** : E600 (loi NOTRe), D520 (regroupement familial), E337 (TASCOM), E104 (AAH). Les pages ne sont pas datées ou se contredisent. À revoir si une source plus récente paraît.
- **S21** (Branco) : 0006 et 0335 s'additionnent et sont rattachées à leur total, 0852.
- **Paire 136** (Dupont-Aignan, congé parental) : jugée distincte aux niveaux A et B, rouverte. La version de novembre 2026 (1046) remplace celle de 2024 (0327).

## Règles de date et de précision

Vos trois règles (la source récente l'emporte si le contenu change, la précision est conservée, une même source donne une seule proposition) sont confrontées au registre par `regles_dates.py` : [dates des documents](dates_documents.csv) et [cas par groupe](regles_groupes.csv).

Sur 568 groupes, 278 ont une source commune, 104 avaient déjà la référence la plus récente (107 aujourd'hui), 66 une référence plus ancienne (63 aujourd'hui) et 120 n'ont pas toutes leurs dates. Les 66 ont été lus : le texte récent est presque toujours seulement plus vague, donc la règle 2 garde la référence. **Six semblaient changer le contenu**. Relus dans les sources, puis **avis validés par vous et appliqués au registre** ([six_cas.txt](six_cas.txt)) :

- **Dupont-Aignan** : loi NOTRe, 0340 remplace 0048 ; TASCOM, 1031 remplace 0524. Fragiles : ce sont des dates de modification de page. Congé parental : 1046 est gardée.
- **Le Pen** : prestations familiales, 0137 est gardée. Contribution à l'UE : 0108 (contre-budget d'octobre 2026), jamais rapprochée jusque-là, rejoint le groupe et en devient la référence.
- **Philippe** : liste noire, 0105 est gardée et gagne une précision.

88 groupes avaient un chiffre absent de leur fiche de référence (colonne `chiffres_absents_de_la_reference`). Tous sont lus : [avis validés](chiffres_88.txt). 36 références gagnent une précision, 6 l'emportent déjà, 1 est un des six cas, 45 ne demandent rien.

[precisions_a_appliquer.csv](precisions_a_appliquer.csv), écrit par `precisions.py`, réunit les 38 ajouts avec leur citation et leur document : ces 36, celui de Philippe, et celui de 0108 (financement de la TVA, PAC), qui découle de la règle 2 et reste à relire. Aucun texte de la base n'est modifié.

## Reproduction

Depuis la racine, sans réseau. `construire.py` s'arrête si l'export a changé, ou si une décision vise une paire ou une fiche inconnue. Il signale les contradictions entre lectures : aucune aujourd'hui. `hors_niveaux.py` demande numpy et cherche les paires jamais lues au-dessus de 0,75 : aucune aujourd'hui.

~~~text
python -B docs/notes/audit_grille_2027/repetitions/registre/construire.py
python -B docs/notes/audit_grille_2027/repetitions/registre/hors_niveaux.py
~~~
