# Répétitions et poids des décisions · étude locale

[Résultats par candidat](candidats.csv) · [28 paires relues](relecture_A.csv) · [Toutes les alertes](paires.csv) · [Simulation Kazib](simulation.csv) · [Détail des 23 fiches par scénario](kazib_detail.csv) · [Sensibilité](sensibilite.csv)

**Proposition à valider** — une décision confirmée contribue une fois, avec le poids maximal de ses formulations et la note du passage de référence. Les citations, liens, dates et identifiants restent consultables. Aucun regroupement dans les données sources. Une proximité sémantique ouvre une vérification.

## 1. Audit sur les 14 840 propositions de l’export

Comparaison de toutes les paires d’un même candidat, sans filtre de thème, de sujet ou de document. L’index local recherche_sens_2027, construit à partir des titres et descriptions de la base, est utilisé sans appel réseau. Vérification des identifiants dans l’ordre et de l’empreinte des vecteurs. Les formules publiées peuvent différer de la dernière version de la base. Les égalités et citations du tableau utilisent l’export.

| Périmètre | Paires examinées | A | B | C | D | Textes distincts en A ou B |
|---|---:|---:|---:|---:|---:|---:|
| Export complet | 10 498 656 | 28 | 280 | 166 | 668 | 575 |
| 20 candidats visibles | 4 991 330 | 19 | 208 | 121 | 464 | 425 |

Les catégories sont exclusives, par ordre de priorité décroissante. Les seuils de repérage sont exploratoires.

- **A** — description égale, ou titre et citation égaux, ou cosinus d’au moins 0,95. Première relecture des 28 paires sur les extraits publiés, sans validation externe. Je retiens 23 reprises probables, quatre portées à clarifier et une variante de montant. Les quatre réserves portent sur le mécanisme de la règle d’or (Philippe), le champ de l’attestation d’honorabilité et du pastoralisme (Tondelier), les conditions de révocation des commissaires (Branco).
- **B** — titre ou citation égaux, ou cosinus d’au moins 0,90, hors A. Dans A et B réunis, 76 paires traversent des thèmes et 184 ont des URL différentes. Un contrôle limité au même thème ou à la même adresse manquerait ces cas.
- **C** — autres similarités d’au moins 0,85.
- **D** — entre 0,69 inclus et 0,85 exclu, même URL non vide et au moins un terme commun rencontré dans au plus 60 propositions (titre et description, mot d’au moins cinq caractères ou nombre). Cette extension de rappel a été choisie après examen du cas Kazib. Sa qualité reste à mesurer sur un autre échantillon.

Les 1 142 paires sont des pistes pouvant se recouper. Elles ne donnent pas un nombre de décisions à retirer. Les 133 égalités de titres, 99 de citations et 4 de descriptions sont calculées après normalisation de la casse, des accents et de la ponctuation. Ne pas s’en servir pour trancher une quantité ou une négation. Exemple critique, m-dupont-aignan-0002 et 1012 proposent 10 et 11 centimes par kWh malgré un cosinus de 0,985. Rechercher la chronologie et les sources. Chez Markovic, les fiches du pilote 35 et 39 sont à 0,603, hors des quatre niveaux. Conserver la distinction entre la norme européenne appliquée à l’élevage et la référence française de portée plus large. À l’inverse la chasse aux baleines et celle aux dauphins ressortent en D, avec des objets distincts.

## 2. Contrat de pondération proposé

1. **Même candidat, même décision vérifiée.** Comparer action, sens, objet, population, conditions, montant, durée et période de validité. Un changement de justification, de support ou de formulation est compatible avec la reprise. Séparer les instruments autonomes et conserver les versions incompatibles en attente de vérification. Examiner tous les membres du groupe, sans fusion transitive par simple chaîne de similarité.
2. **Désigner une formulation de référence** avant de regarder les notes. Privilégier la version valide, explicite et complète, puis la source primaire et l’identifiant stable en dernier départage. Réconcilier le principal avant de regrouper des thèmes différents. Ne pas regrouper un titre composite avec chacune de ses composantes. Un texte ne contribue qu’à une unité de calcul.
3. **Poids du groupe** égal au maximum des poids actuels de ses membres. Sur la carte pondérée, utiliser le maximum des valeurs de weightOf, avec les réglages du lecteur. En mode non pondéré, une décision vaut une unité. Dans base_2027.py, importance_structurelle donne déjà jusqu’à 20 points aux redites, avec une composante distincte pour les propositions connexes. Le plafond supprime le cumul des fiches, sans neutraliser l’insistance déjà incluse dans l’importance. Ne pas ajouter de bonus par source.
4. **Note et effectifs.** Utiliser la note de référence sur chaque axe après validation. Si les notes diffèrent matériellement ou si la référence n’est pas notée, demander une relecture de l’axe, sans fabriquer de moyenne politique. Conserver le calcul publié en attendant la décision. Dans la simulation, ces choix restent des hypothèses. Calculer le poids thématique avec l’importance moyenne des unités et la racine du nombre d’unités notées. Afficher séparément le nombre de textes, de décisions et de décisions notées. Pour le seuil de page, tester le décompte en décisions avant de changer la règle historique.
5. **Traçabilité.** Registre séparé avec identifiant de groupe, membres, référence, périmètre, sources, empreintes, motif, date et validation humaine. Invalider la validation si une version change. Recherche et liens retrouvent toutes les citations, sans additionner leur poids. Conserver l’historique des réponses par texte. Aucun accord politique inféré.

## 3. Simulation à grille constante chez Anasse Kazib

Point de départ vérifié par égalité avec les coordonnées du [pilote](../simulation_pilote/comparatif.html). Les 23 textes sont conservés dans les trois rubriques simulées. Les numéros ci-dessous sont les suffixes des identifiants m-kazib, pas les rangs du pilote. Les valeurs sont des coordonnées sur l’axe Économie à l’intérieur de chaque bulle, avec les paramètres par défaut. Aucune note Société ne permet de calculer une étoile à deux axes. Institutions conserve six textes sans note sur ces deux axes.

| Scénario | Économie | Emploi | Unités notées Économie / Emploi |
|---|---:|---:|---:|
| Pilote sans correction des répétitions | −66,09 | −56,12 | 5 / 11 |
| Total seul, 0017–0019 | −33,32 | −56,12 | 3 / 11 |
| Total et semaine de 28 heures, 0001, 0006, 0022 | −33,32 | −53,06 | 3 / 9 |
| Même plafond, poids réparti proportionnellement entre les notes | −33,32 | −51,59 | 3 / 9 |
| Regroupement large de contrôle, déconseillé | −33,32 | −67,60 | 3 / 5 |

- **Total** — 0017, 0018 et 0019, fiches 137, 142 et 151 du pilote. Même source, même expropriation et même note de −78. Motifs différents. Garder 0017 comme référence explicite sur le contrôle ouvrier. Les poids passent de 65 + 44 + 37 à 65, soit de 68,9 % à 49,6 % de la masse notée avant moyenne robuste. Garder 0020 et 0021 à part, car la fixation des prix et la supervision de la transition sont des prérogatives différentes.
- **28 heures** — 0001, 0006 et 0022. Même source, cible commune dans les descriptions, mais 0022 évoque un horizon et sa citation n’indique pas de durée. Notes −64, −64 et −46. Vérifier ce troisième rattachement et la divergence avant tout usage. La référence 0001 explicite le maintien du salaire. Les poids cumulés passeraient de 201 à 73. Le scénario proportionnel conserve les trois notes et reste sensible à la duplication d’une formulation.
- **Test large** — réunir 0001, 0002, 0003, 0006, 0009 et 0022, puis 0020 et 0021, en plus de Total. Cette hypothèse efface la spécificité du maintien de salaire et des pouvoirs des travailleurs. Le déplacement en sens inverse justifie de rejeter le regroupement par thème.
- **Élus** — 0011 est un titre composite en révision. Distinguer révocation, contrôle et rémunération. Les 0014 et 0016 mentionnent des bases salariales et des périmètres différents. Ne pas les regrouper par défaut.

## 4. Pourquoi la coordonnée économique change autant

Le calcul robuste conserve les observations comprises entre les quantiles pondérés de 20 % et 80 %, bornes incluses. Dans Économie, les deux autres fiches sont 0016 (+29, poids 35) et 0023 (−10, poids 31). Avant correction, 0016 dépasse la borne haute et est écartée. Après correction elle réintègre la moyenne. Quand le poids de Total passe de 109 à 108, la coordonnée saute de −62,94 à −44,36. La moyenne pondérée ordinaire passe, pour les poids 146 puis 65, de −50,39 à −33,32.

| Test de périmètre, sans réattribution | Avant | Après plafond Total |
|---|---:|---:|
| Cinq textes | −66,09 | −33,32 |
| Sans 0016, rémunération des élus | −78,00 | −56,04 |
| Sans 0023, alliances sociales | −78,00 | −40,55 |
| Sans ces deux textes | −78,00 | −78,00 |

**Priorité avant généralisation.** La 0016 est hors pilote et a déjà le sujet privileges-elus sous Institutions, tout en restant dans Économie dans l’export. La 0023 relève peut-être de la stratégie militante. Revoir ces deux textes avant d’interpréter le déplacement. Une fois la grille complète, signaler toute variation de 10 points ou plus et les groupes à moins de cinq unités notées. Comparer les moyennes robuste et ordinaire sur ces petits groupes avant toute évolution de méthode.

## Reproduction gratuite

Depuis la racine, exécuter `python docs/notes/audit_grille_2027/repetitions/audit.py` avec NumPy puis `node docs/notes/audit_grille_2027/repetitions/kazib.cjs`. Les scripts écrivent uniquement les tableaux d’étude dans ce dossier. Le fichier relecture_A.csv contient une lecture éditoriale manuelle distincte des sorties automatiques. Aucune décision appliquée à la base, à l’export ou à l’interface.
