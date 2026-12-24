# Niveau C · Vérification et arbitrages validés

22 décembre 2026. [Arbitrages proposés](arbitrages.txt) · [Sort des 44 groupes et des 7 réserves](groupes.csv) · [Texte noté et texte publié des 99 fiches](fiches.csv) · [Synthèse des scénarios](synthese.csv) · [Centres](candidats.csv) · [Bulles](bulles.csv)

**Validé par l'utilisateur le 22 décembre 2026, comme hypothèse de simulation.** Rien n'est appliqué à la base, à l'export ni au site.

## Scénario figé

`C_valide` dans [simuler.cjs](simuler.cjs) : les 25 groupes recommandés, G030 suspendu, six réserves rouvertes (C068, C075, C095, C104, C128, C131). Restent hors calcul C151 et les cinq conditions. C151 a ensuite été inscrit au [registre](../../registre/README.md), sans toucher à cette simulation. Les quatre changements de thème (C001, G087, C071, C123) sont refusés ici et renvoyés à la révision de la grille.

| Depuis le consolidé | Consolidé | Validé |
|---|---:|---:|
| Groupes plafonnés | 35 | 62 |
| Unités, export complet | 14 804 | 14 772 |
| Unités, 20 candidatures visibles | | 10 747 |
| Alertes de dix points depuis le pilote | 3 | 2 |
| Plus grand écart d'une étoile depuis le pilote | 2,69 | 1,35 |

33 bulles changent depuis le consolidé. Étoiles en Économie : Philippe +3,95 → +7,63 (G030 suspendu), Retailleau +11,82 → +9,93, Le Pen +3,84 → +3,05, Ruffin −30,52 → −30,99, Attal −0,30, Dupont-Aignan −0,26, les quatre autres touchées à 0,10 au plus. En Société, 0,09 au plus. Les deux alertes restantes sont anciennes : Institutions chez Le Pen (+5,78 → +20,00, quatre puis trois notes) et Europe chez Retailleau (−3,55 → +6,47, onze puis dix notes).

## Place dans la migration des thèmes et sujets

La [passation](../../../../passation_migration_themes_sujets_2027.md) demande de séparer l'effet de la nomenclature de celui du calcul, et de garder le calcul actuel pour le pilote. Précision de l'utilisateur, le 22 décembre : le double classement thème et sujet disparaît, la catégorie du sujet principal devient le thème affiché, et l'audit des doublons est un **préalable** à cette migration. Une renotation complète suivra. Ce qui compte ici est donc de savoir quelles fiches portent la même décision. Les notes tranchées, les notes en condition et les positions ci-dessous sont provisoires. Mesure sur les 20 candidatures visibles, grille du pilote limitée à ses 300 textes ([détail](migration.csv)) :

| Effet | Bulles perdues | Bulles à 10 points ou plus | Dont 5 notes de chaque côté | Plus grand écart d'une étoile |
|---|---:|---:|---:|---:|
| Grille du pilote seule | 8 | 25 | 7 | 4,54 |
| Plafonnement seul | 0 | 3 | 2 | 2,34 |
| Plafonnement ajouté à la grille | 0 | 2 | 1 | 1,35 |
| Les deux ensemble | 8 | 28 | 9 | 4,54 |

Les groupes servent aussi à contrôler la grille : une même décision devrait avoir un seul sujet principal. Sur les 62 groupes, sept ont aujourd'hui des sujets différents, deux ont un membre sans sujet et sept des thèmes publiés différents ([détail](sujets_des_groupes.csv)). 60 groupes n'ont aucun membre dans les 300 textes du pilote.

| Groupe | Sujets actuels | À trancher dans la grille |
|---|---|---|
| G011 Dupont-Aignan | privatisations / prix de l'électricité | Changement de contrôle ou secteur |
| G017 Tondelier | allocations familiales / exonérations et crédits | Prestation ou impôt |
| G034 Retailleau | TPE, PME et artisans / règles du marché européen | Bénéficiaire ou niveau de décision |
| G055 Ruffin | accords commerciaux / traités européens | Frontière déjà à revoir dans la grille |
| G122 Roussel | logement social / loyers | Parc ou prix |
| G207 Tondelier | économie circulaire / économie sociale | Secteur ou statut |
| C048 Mélenchon | mobilités du quotidien / mobilité sociale | Secteur ou public |
| G090 Dupont-Aignan, C064 Roussel | un membre sans sujet | Compléter |

## Ce qui survit à la renotation

- **Durable** : l'appartenance d'une fiche à un groupe, la fiche de référence, le poids compté une fois et un seul sujet principal par groupe, dont découle le thème.
- **Provisoire** : les notes retenues, les écarts de positions et les suspensions dues à une note absente ou douteuse. 60 groupes des niveaux A à C sont exclus du plafonnement pour ce seul motif (sans note initiale ou absence de note proposée). Leurs doublons restent à enregistrer, car la renotation peut leur donner une note.
- **À revoir sur l'identité seulement** : les groupes classés « condition », « version » ou « ouvert », et G030.

## Niveau D, tri à refaire sans les notes

**Fait le 22 décembre** : résultats dans le [registre des niveaux A à D](../../registre/README.md).

Astra a repéré les paires avec les embeddings `qwen/qwen3-embedding-8b` de l'index local de recherche, calculés sur titre et description, complétés par les égalités de titre, de citation et de description. Le niveau D demande un cosinus de 0,69 à 0,85, la même adresse et un mot rare commun. La décision « même mesure ou non » vient d'une lecture, pas du score.

Un premier tri isolait 87 paires selon leur effet sur les positions actuelles. **Il est abandonné** : ces positions vont changer, et il écartait des doublons encore sans note. Les 668 paires sont à lire, soit 1 135 fiches. Avec le thème tiré du sujet actuel, 561 paires réunissent deux fiches dans la même catégorie, contre 517 avec les thèmes publiés. 441 ont déjà le même sujet.

## Proposition initiale soumise à validation

La suite conserve la note telle qu'elle a été présentée. Le scénario « recommandé » y maintenait encore G030 et laissait les réserves fermées. Je propose d'intégrer 25 des 43 groupes nouveaux ou étendus : 22 nouveaux et 3 extensions. Le total passerait de 35 à 57 groupes plafonnés et de 14 804 à 14 777 unités, sans nouvelle alerte de dix points. Cinq décisions sont attendues.

## Ce que la vérification confirme et corrige

- **Registre reproductible.** Le contrôle d'Astra, rejoué sans écriture, redonne les trois CSV à l'identique. Les décomptes 14, 17, 4, 8 et 1 sont exacts.
- **Versions.** Les 99 fiches des groupes sont actives, avec un titre et une description identiques dans la base et l'export. Trois citations ne diffèrent que par une césure. Une seule note diverge : `m-lisnard-0304` (C108), vide dans l'export et à +28 dans la base.
- **`a_annoter`.** Dans ces groupes, le marqueur signifie exactement que le texte a changé depuis la note. C'est le cas de 58 fiches sur 99. Il touche aussi 10 787 mesures sur 15 401 dans toute la base, surtout depuis la réextraction du 9 décembre : il ne distingue donc pas les groupes à risque.

| Relecture des 58 fiches | Nombre | Fiches |
|---|---:|---|
| Simple reformulation | 50 | |
| Périmètre changé, sans effet notable sur les deux axes | 5 | `lisnard-0051`, `cazeneuve-0099`, `cazeneuve-0011`, `ruffin-0561`, `villepin-0571` |
| Note périmée, lue sur une autre mesure | 3 | `tondelier-0649` (C026), `philippe-0067` (C083), `attal-0507` (C061) |

- **« Compatible » ne veut pas dire sans décision.** Pour C001, G087, C071 et C123, le registre propose aussi un autre thème. Voir la décision 5.

## Sort proposé des 44 groupes

| Sort | Nombre | Groupes |
|---|---:|---|
| Retenus sans changer les notes | 18 | Les 14 compatibles, plus C048, C064, C084 et C113 |
| Retenus avec une note tranchée | 7 | C003, C006, C026, C028, C042, C077, C083 |
| Sous condition | 5 | C017, C029, C054, C117, G198 |
| Absence de note proposée, poids maintenus | 4 | G043, C022, G101, C108 |
| Laissé ouvert | 1 | C061 |
| Sans note initiale, poids maintenus | 8 | C018, C041, C044, C050, C069, C088, C111, C165 |
| Déjà inclus | 1 | G079 |

Les conventions des niveaux A et B sont reprises : poids maximal du groupe, aucune moyenne entre formulations, thème conservé s'il est déjà commun, absence de note jamais convertie en zéro.

## Les cinq décisions

### 1. Valider les sept notes tranchées

| Groupe | Notes actuelles | Proposition | Preuve |
|---|---|---:|---|
| C003 Le Pen, pointage mensuel | 28 / 56 | +28 | Économie chiffrée (0,150) dans la citation, mais aucun transfert vers les entreprises |
| C006 Philippe, allocation unique | −48 / −64 | −48 | « À coût constant » exclut une dépense nouvelle |
| C026 Tondelier, repas à un euro | −56 / −6 | −6 | Le −56 porte aussi sur des cantines à un euro, absentes du texte publié |
| C028 Tondelier, 26 000 postes de justice | −25 / vide | −25 | Créer des postes augmente la dépense |
| C042 Roussel, aide à la pierre | −29 / −6 | −29 | Dépense explicite, levier oublié dans la seconde lecture |
| C077 Attal, heures supplémentaires | 32 / 64 | +32 | Lecture arbitrée sur la fiche complète, sans transfert identifié |
| C083 Philippe, heures au-delà de 35 | 17 / 68 | +68 | Le +17 omettait la part patronale. Le contexte des deux pages mentionne la fin des cotisations d'entreprise au-delà de 37 heures |

C083 passe d'Emploi à Fiscalité. Retenir +17 donnerait les mêmes effectifs et les mêmes alertes.

### 2. Lever ou non les cinq conditions

| Groupe | Question | Proposition | Sinon |
|---|---|---:|---|
| C017 Attal, regroupement familial | Passer de 18 à 24 mois est-il un changement notable ? | +62 | +48 |
| C029 Philippe, peines des trafiquants | Le régime des terroristes restreint-il les libertés au sens de Q2 ? | +66 | +52 |
| C054 Retailleau, transfert de prêt | Accepter une note calculée, absente des deux fiches ? | −28 | sans note |
| G198 Le Pen, AME | Les 1,100 Md€ inscrits au contre-budget suffisent-ils à établir l'économie ? | +28 / +29 | rester suspendu |
| C117 Le Pen, priorité nationale | Même périmètre de prestations ? Quel thème ? | +32 / +57, Économie | rester suspendu |

Pour C117, le registre propose Services publics. La frontière validée réserve ce sujet aux démarches et place les conditions d'accès aux prestations dans « Minima sociaux », sous Économie. Le classer en Services publics créerait une position Société à +57 fondée sur une seule note.

Ensemble, ces cinq groupes ajoutent une alerte : Immigration chez Marine Le Pen passe de +17,40 à +0,92 en Économie, de cinq à trois notes. G198 en explique l'essentiel. Son centre varierait de −1,76 en Économie et +2,51 en Société par rapport au scénario consolidé.

### 3. Revoir G030, déjà retenu au niveau B

G030 réunit `philippe-0534` et `0535` (+30 et +34), sur l'exonération d'impôt des jeunes parents. Deux autres fiches semblent décrire la même mesure, `philippe-0122` et `0321`, notées **−15**. La paire qui les relie est C019, classée variante. Aucune paire du repérage ne reliait les deux duos.

| Traitement | Centre Économie de Philippe | Bulle Famille |
|---|---:|---|
| Pilote | +6,64 | référence |
| G030 maintenu | +3,92 | alerte, 19,39 points d'écart |
| Quatre fiches réunies en Fiscalité, à −15 ou à +34 | +3,92 | alerte, 22,79 points d'écart |
| G030 suspendu | +7,63 | aucune alerte, 8,19 points d'écart |

Le déplacement vient donc surtout du changement de thème, pas du plafond. Je recommande de suspendre G030 jusqu'à la lecture commune des quatre fiches : le plafond de 3 000 euros, présent dans 0122, est-il une précision ou une autre mesure ? Les scénarios de cette note le maintiennent, puisqu'il était validé.

### 4. Rouvrir ou non sept réserves

J'ai relu les 118 paires non retenues. Sept me semblent être des reprises, avec des notes identiques dans chaque paire.

| Paire | Mesure | Pourquoi la rouvrir |
|---|---|---|
| C068 Roussel | Contribution sur les revenus financiers | Même cahier, extinction progressive dans les deux textes |
| C075 Roussel | Dix milliards par an pour le rail | La montée en charge est une précision, comme pour G087 |
| C095 Retailleau | Aides plafonnées à 70 % du SMIC | Même brochure, même plafond |
| C104 Retailleau | Sur-amortissement de 100 % pour l'IA | Même document. Bénéficiaires à confirmer |
| C128 Ruffin | CEE transformés en contribution à l'Anah | Même transformation, chiffrée dans un seul texte |
| C131 Ruffin | Trimestres pour pénibilité | Même livret, principe puis mécanisme |
| C151 Le Pen | Réparation du système de retraites | Même ligne du même document. C094, tout aussi vague, est pourtant classé reprise |

Les rouvrir donnerait 64 groupes et 14 770 unités, avec une alerte de plus : Retraites chez Marine Le Pen passe de −2,20 à −16,28, de cinq à quatre notes, à cause de C151 seul. À l'inverse, C069 mérite un doute : une des fiches ajoute l'extension des libertés et l'exclusion des statuts d'exception. Sans note, il ne change rien au calcul.

### 5. Garder ou non les thèmes déjà communs

Le registre propose de déplacer C001 vers Fiscalité, G087 vers Énergie, C071 vers Numérique et C123 vers Services publics. Je recommande de **ne pas le faire ici** : seules les fiches répétées changeraient de thème, pas les fiches voisines du même sujet. Ce choix relève du reclassement général. Pour C071, la frontière validée fait en plus primer le secteur, donc Santé.

L'effet serait marqué : deux alertes supplémentaires, dont Santé chez Bruno Retailleau, de −3,23 à +28,00 avec deux notes restantes.

## Effet sur les bulles et les étoiles

| Scénario | Groupes | Unités | Bulles touchées depuis le consolidé | Nouvelles alertes | Plus grand écart d'une étoile |
|---|---:|---:|---:|---:|---:|
| Consolidé A et B | 35 | 14 804 | référence | référence | référence |
| 18 groupes sans changement de note | 50 | 14 784 | 19 | 0 | 1,54 |
| **Recommandé, 25 groupes** | **57** | **14 777** | **27** | **0** | **1,54** |
| Avec les cinq conditions | 62 | 14 769 | 31 | 1 | 2,51 |
| Avec les sept réserves, sans les conditions | 64 | 14 770 | 34 | 1 | 1,89 |
| Conditions et réserves | 69 | 14 762 | 38 | 2 | 2,51 |
| Recommandé, sans fiche `a_annoter` dans les ajouts C | 39 | 14 799 | 5 | 0 | 0,30 |

Le scénario recommandé compte 10 750 unités pour les 20 candidatures visibles. Depuis le pilote, il touche 50 bulles et garde les trois alertes déjà connues (Philippe, Le Pen, Retailleau). Aucun axe de bulle n'apparaît ni ne disparaît. Parmi ces 50 bulles, 28 ont moins de cinq notes sur un axe et restent fragiles.

| Étoile | Économie, consolidé → recommandé | Écart | Cause principale |
|---|---:|---:|---|
| Retailleau | +11,82 → +10,28 | −1,54 | C001, quatre fiches à +68 comptées une fois |
| Le Pen | +3,84 → +3,05 | −0,79 | C084 et C003 |
| Attal | −11,61 → −11,91 | −0,30 | C077 |
| Dupont-Aignan | −14,33 → −14,59 | −0,26 | C113 |
| Ruffin | −30,52 → −30,65 | −0,13 | G087 |

Cinq autres étoiles bougent de 0,10 point au plus : Tondelier, Mélenchon, Cazeneuve, Philippe et Roussel. Sur l'axe Société, aucune ne dépasse 0,09. Les deux bulles les plus déplacées sont celles de Bruno Retailleau : Santé, de −3,23 à +4,74 avec trois notes restantes, et Emploi, de +35,32 à +27,55.

## Limites

- Relecture sur les textes locaux, sans consultation des sites ni validation humaine nouvelle.
- Les notes tranchées sont des hypothèses de simulation. Les vraies notes périmées restent à relire dans la chaîne, ce qui est payant.
- J'ai comparé texte noté et texte publié pour les groupes C seulement, pas pour les 35 groupes A et B déjà retenus.
- Le niveau D a été lu ensuite : voir le [registre des niveaux A à D](../../registre/README.md).

## Reproduction

Depuis la racine, sans réseau ni appel payant. Les deux scripts n'écrivent que les CSV de ce dossier.

~~~text
python -B docs/notes/audit_grille_2027/repetitions/niveau_C/validation/controle_notes.py
node docs/notes/audit_grille_2027/repetitions/niveau_C/validation/simuler.cjs
~~~

Le simulateur vérifie l'empreinte de l'export, l'absence de doublon entre groupes, les unités et les masses de chaque scénario, et retrouve le scénario consolidé validé (unités, centres, bulles, alertes) avant tout ajout.
