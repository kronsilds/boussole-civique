# Simulation consolidée des 108 groupes

[Comparatif des 23 candidatures](comparatif.md) · [Synthèse](synthese.csv) · [Centres avant et après](candidats.csv) · [Effets par étape](etapes.csv) · [Bulles](bulles.csv) · [Sort des 108 groupes](groupes.csv) · [Contrôle des 218 fiches](versions.csv)

**35 groupes retenus en simulation, 73 maintenus au calcul de départ.** Les 14 840 fiches de l’export représentent 14 804 unités après plafonnement, dont 10 771 pour les 20 candidatures visibles. La masse des poids individuels passe de 12 144,56 à 12 105,02 (−0,33 %). Le triplet CVAE explique la contribution supplémentaire retirée. Les 10 centres modifiés comprennent huit candidatures visibles et deux retirées.

## Comment les arbitrages se combinent

Le point de départ reste l’export avec les 300 destinations du pilote en mémoire. La base locale sert uniquement au contrôle de version. On ne remplace aucun texte par sa version plus récente. Les 108 groupes sont disjoints. Le sujet principal détermine le thème pour les arbitrages de sujet et les relectures retenues. Les groupes prudents déjà concordants conservent leur thème du pilote. Le poids du groupe vaut le maximum de ses membres. Le moteur de la constellation recalcule les moyennes robustes et la masse des thèmes sur les unités restantes.

| Lot exclusif | Groupes | Décision simulée |
|---|---:|---|
| Retenus | 35 | 26 des 36 prudents, 4 des 5 harmonisations de sujet et 5 lectures Q2 (G007, G034, G082, G089, G197). |
| Versions à revoir | 15 | G010, G041, G046, G049, G099, G135, G151, G155, G195 et G307 sortent du scénario prudent. G108, G026, G028, G196 et G212 sont également suspendus. |
| Conditions à confirmer | 6 | G036 droits individuels, G067 économies engagées, G096 tarif imposé, G198 panier de soins, G213 financement aidé, G250 participations publiques. |
| Absence de note proposée | 13 | Poids et notes publiés maintenus dans le calcul principal. Test séparé retirant seulement les notes de 12 groupes, hors G146 dont le texte a changé. |
| Sans note initiale sur les deux axes | 37 | Conservation des poids, y compris les quatre replis et les neuf vérifications de périmètre. |
| Questions ouvertes | 2 | G190 niveau de départ de l’aide au développement et G232 portée de l’abattement fiscal. |

**Convention de prudence.** J’ai suspendu les groupes autrement admissibles dès qu’une fiche porte le statut `non_reprise` ou que le titre ou la description diffère, sauf le complément déjà vérifié de G250, uniquement testé sous condition. Ce choix inclut G041 et G151, dont le périmètre doit être vérifié. Au total, 12 fiches sont non reprises et 13 présentent une différence de texte, dont G250. Plusieurs contrôles se recoupent avec les motifs du tableau. G307 illustre le risque lié à un identifiant conservé pour un autre objet. La fiche 0368 de Marine Le Pen passe des normes des entreprises au soutien à l’innovation.

Le marqueur `a_annoter` concerne 106 fiches sur 218. Il ne prouve pas une erreur. Si l’on suspend aussi tout groupe retenu comportant ce marqueur, 11 groupes restent simulables. Cette variante laisse subsister l’alerte Famille chez Philippe. Vérifier les sources et annotations avant tout transfert en base.

## Comparaisons au pilote

| Scénario | Groupes plafonnés | Unités | Candidatures touchées | Bulles touchées | Alertes ≥10 | Plus grand écart du centre sur un axe |
|---|---:|---:|---:|---:|---:|---:|
| Ancien prudent | 36 | 14 803 | 11 | 27 | 0 | 0,77 |
| Consolidé | 35 | 14 804 | 10 | 32 | 3 | 2,69 |
| Avec les six conditions | 41 | 14 797 | 10 | 39 | 4 | 2,69 |
| Avec les douze absences seules en plus | 35 | 14 804 | 12 | 43 | 5 | 4,80 |
| Cumul des deux hypothèses | 41 | 14 797 | 12 | 50 | 6 | 4,80 |
| Sans annotations en attente | 11 | 14 829 | 7 | 12 | 1 | 2,69 |

Les comparaisons portent sur les axes Économie et Société. Une bulle touchée contient au moins une contribution modifiée, même si sa moyenne reste stable. Parmi les 32 bulles du scénario consolidé, 17 ont moins de cinq observations sur au moins un axe renseigné après calcul. Aucun axe de bulle ne disparaît. Les écarts de centre sont mesurés séparément sur chaque axe.

## Trois alertes dans le calcul principal

| Groupe et sujet | Bulle sur l’axe Économie | Avant → après | Notes avant → après |
|---|---|---:|---:|
| G030 Philippe, exonération après naissance → Fiscalité | Famille | −10,86 → −31,86 | 8 → 7 |
| G008 Le Pen, niches professionnelles → Fiscalité | Institutions | +5,78 → +20,00 | 4 → 3 |
| G034 Retailleau, interface PME → Économie | Europe | −3,55 → +6,47 | 11 → 10 |

Les trois mouvements viennent du retrait d’une fiche du thème initial. Ils sont déjà présents à l’étape des sujets seuls. Le centre économique de Philippe passe de +6,64 à +3,95. Chez Le Pen les contributions successives au centre économique sont +0,48 pour les sujets, −0,57 pour les notes, +0,35 pour le plafond. Chez Retailleau elles sont de +0,66, −0,20 et +0,08. Les résultats dépendent de cet ordre car les moyennes sont robustes. Les colonnes de [décomposition](etapes.csv) donnent les différences successives sans arrondi intermédiaire.

Le cumul ajoute trois alertes. G036 déplace Numérique de +19,25 en Société chez Retailleau. G215 fait varier Éducation de +62,67 en Société chez Lisnard, et G287 Europe de −14,30 en Économie chez Philippot. Les deux derniers mouvements sont obtenus en laissant les poids intacts. L’absence de note doit donc être examinée séparément de la pondération.

**Recommandation.** Garder le scénario consolidé pour étudier le niveau C. Revalider G030, G008 et G034 sur leurs sujets et contrôler les versions avant généralisation. Les options conditionnelles et les notes absentes restent des tests.

## Reproduction

Depuis la racine, lancer `node docs/notes/audit_grille_2027/repetitions/validation/consolidation/simuler.cjs`. Le script lit les [avis Q2](../arbitrages/notation/README.md), vérifie l’empreinte de l’export, les 218 appartenances, les masses, les effectifs, les bulles initiales du pilote et les centres du précédent scénario prudent. Le contrôle de version reflète la base locale au lancement. Les scénarios « sujets » et « notes » sont intermédiaires, sans plafonnement. Leurs groupes sont les groupes testés. Les sorties se limitent aux tableaux et au comparatif de ce dossier. Aucun appel réseau, reclassement ou changement de note dans les données sources.
