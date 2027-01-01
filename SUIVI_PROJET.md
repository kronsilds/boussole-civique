# Suivi du projet

**Q3 · Export local corrigé, publication sur Atlas en attente.** La renotation est appliquée, les sujets sont classés et la règle de l’axe Société est en place. [Journal Q3](docs/suivi/32_2026-12-28_grille_q3.md)

| Priorité | Prochaine action | Quand passer à la suite |
|---|---|---|
| **P0 · Accord de publication** | Contrôles locaux terminés, y compris « Sens » via l’API. | Seul le feu vert distinct d’Olivier reste à obtenir avant publication sur Atlas. |
| **P1 · En parallèle** | Relire les données, trier la veille et tester les parcours déjà en ligne. | Si une correction change l’export Q3, refaire les contrôles concernés. |
| **P2 · Après Q3** | Reporter les extensions, les nouveaux essais et les décisions de fond sur le calcul. | Reprendre ces sujets après la mise en ligne. |

[Publication Q3](#publication-q3) · [Données](#données) · [Veille](#veille) · [Interface](#interface) · [Exploitation](#exploitation) · [Méthode](#méthode) · [Décisions durables](#décisions-durables) · [Index](#index)

## Publication Q3

### P0 · Décision de publication

- [ ] **Publication sur Atlas.** Demander à Olivier son accord distinct pour cette version contrôlée. Consigner la version et la date après mise en ligne. [Marche à suivre, § 5](docs/notes/lancement_q3_2027.md)

### P0 · Vérifié sur l’export local

- [x] **Revenus.** Retour des trois axes préparé à partir des lectures déjà payées (accord des deux lecteurs). Contrôle sur 40 cas réussi le 1er janvier : les trois axes sont retenus, et activés dans l’export local. Reste à publier, sur accord séparé. [Rapport](docs/notes/q3_intermediaire_2027.md)
- [x] **Limite de l’axe Économie.** 732 règles pour des professionnels sans note, 6,3 points d’effet au plus. Dit dans la fiche et dans Méthode, une fois la version intermédiaire activée. [Rapport](docs/notes/q3_intermediaire_2027.md)
- [x] **Recherche « Sens » via l’API.** Requête inédite sur l’accès à un médecin loin des villes. Neuf des dix premiers résultats proposent des soins de proximité. Le dixième traite seulement des distances entre villes. [Requête et résultats](docs/suivi/32_2026-12-28_grille_q3.md#recherche-sens-avec-une-requête-inédite)
- [x] **11 fiches en révision.** Les textes, citations et notes correspondent à la base Q3. Corrigées par GPT Sol le 31 décembre, validées par Olivier le 1er janvier. Dix fiches changent de notes. [Contrôle détaillé](docs/suivi/32_2026-12-28_grille_q3.md#corrections-de-lexport-local-avant-publication)
- [x] **Mentions de citation.** Sur 408 fiches sans correspondance à la dernière extraction, 236 citations complètes sont retrouvées et 172 restent à vérifier. L’interface explique les deux cas. [Fiche](web/constellation/fiche.js)
- [x] **Méthode et Coulisses.** Règle des deux lecteurs sur Société, exception humaine, choix du trio malgré le critère non atteint et limites du contrôle explicités. [Pages](web/constellation_2027.html)
- [x] **Carte et fiches.** Contrôle local des 11 fiches, des deux mentions de citation et de la fiche Philippe dont la note Société passe de 66 à 41. Les 74 propositions à classer restent hors carte. Le passage de Lisnard sur l’école apparaît dans la rubrique « Propositions pas encore classées ».

### P2 · Prochaine grille

- Achever la relecture à l’aveugle des 140 cas de [l’audit du contexte](docs/notes/audit_contexte_2027.md) et évaluer les choix A à F sur copie. La grille candidate reste à l’essai. [Journal 32](docs/suivi/32_2026-12-28_grille_q3.md)
- Après Q3, deux chantiers cadrés, rien de lancé : [observations atomiques (Q4)](docs/notes/chantier_q4_observations_atomiques_2026-12-31.md) et [questions par sujet](docs/notes/audit_couverture_questions_sujets_2026-12-31.md).

## Données

### P1 · Relectures des mises à jour

- **Mise à jour avant Q3 du 2026-12-28** (non publiée) : relire les réponses lues et les 9 cas du contrôle ; décider des 138 sous-pages de Branco et des 119 fiches d'Attal ([26](docs/suivi/26_2026-12-28_mise_a_jour_avant_q3.md)).
- **Mise à jour du 2026-12-25** (non publiée) : relire les 83 mesures « non reprises » dont la citation est encore en ligne et les 35 réponses lues ; décider des trois nouveaux déclarés, du retrait de Bouamrane et des annonces à ajouter comme sources ([24](docs/suivi/24_2026-12-25_mise_a_jour_programmes.md)).
- **Sommaire de Villepin** (2026-12-24, publié) : trancher `m-villepin-0163` dans la file de validation ([note](docs/notes/sommaire_villepin_2027/README.md)).
- **Réponses par sujet** : les 1 696 codes ne sont pas vérifiés par une personne ; en relire un échantillon ([16](docs/suivi/16_2026-12-18_trois_affichages.md)).
- **P2** · **Tableaux des documents** (2026-12-23, affichage publié, titre de la page 5 confirmé) : allumer la protection des nouveaux documents (`collecte`, puis `extraction`) ; 13 pages de tableaux à reprendre à la main ; échantillon q2 prêt, à lancer sous plafond ([19](docs/suivi/19_2026-12-23_tableaux_des_documents.md)).

### P1 · Contrôle des fiches et des sources

- **Tondelier.** Trancher la dérive de `m-tondelier-1285` entre relocalisation générale et relocalisation limitée aux médicaments et stocks stratégiques. Le contrôle du 29 décembre la signale encore. Les dix autres cas ont déjà été examinés. [Contrôle](donnees/controle_base_2027.json)
- **Attal.** Relire les choix manuels du 14 décembre. Le fichier contient aujourd’hui 66 entrées au total. Distinguer les liens, les créations et les fiches sans lien sûr. [Choix enregistrés](donnees/rattachements_fiches_2027.json)
- **Mélenchon.** Refaire le bilan des rapprochements incertains et des mesures non reprises après la réparation de décembre. Retrouver le PDF du Front populaire en erreur 404 le 28 décembre. [Collecte](docs/suivi/26_2026-12-28_mise_a_jour_avant_q3.md)
- **Retailleau et Arthaud.** Contrôler la couverture de l’immigration et de la sécurité dans les neuf documents de Retailleau. Recalculer la densité chez Arthaud après retrait des slogans avant de décider d’une nouvelle extraction. [Signalements initiaux](docs/suivi/archives_reprise.md)

## Veille

### P1 · Tri et accès aux sources

- **Tri en cours.** Traiter les 1 295 éléments en attente dans la [file locale](donnees/veille_2027.json). Le relevé du 28 décembre a trouvé 57 nouveautés. Rétablir le flux de Révolution permanente pour Kazib (HTTP 403).
- **P2** · **À intégrer au relevé hebdomadaire.** Relier le registre et les flux à la chaîne de mise à jour. Compléter la détection des candidatures (annonces sur X, parrainages, liste des candidats) et le suivi des interventions parlementaires. [Veille indépendante](docs/suivi/10_2026-11-20_veille_independante.md)

## Interface

### P1 · Essais sur la version en ligne

- **Fiche et « Sujet »** (2026-12-23) : fusionné et poussé ; survols, repères, « Chercher » et « Rangées » publiés le 2026-12-23 ; décider de la suite des P1 (focus rendu à la fermeture, jauges, étoile du candidat, candidats par catégorie, pictogrammes et focus dans la fiche : faits, ce dernier publié le 2026-12-24 ; nom du thème au survol, cibles, formulations et choix d'un axe au clavier : publiés le 2026-12-24 (`a334ad8`) ; taille des textes de jauge, étoile gardée sur la jauge et confiance en barres : faites et poussées le 2026-12-25 ; libellé « Moyen » remplacé, fusionné en local le 2026-12-26 ; auteur du résumé affiché (modèle ou campagne, revu ou non) le 2026-12-26, fusionné en local le même jour ; les deux poussés le 2026-12-26, visibles au prochain export ; pas de publication pour l'instant, Olivier ne la juge pas prête ; reste l'essai avec cinq lecteurs, [protocole prêt](docs/notes/essai_lecteurs_fiche_2027.md)) ; à part, trier les 31 questions à catégories composites ([18](docs/suivi/18_2026-12-23_ux_fiche_et_sujet.md)).
- **Visite guidée** : sa dernière étape désigne le bouton « Aide » de la barre en parlant du « ? » de la carte ([16](docs/suivi/16_2026-12-18_trois_affichages.md)).
- **Survol** : éprouver à la main les seuils de vitesse de la souris ([16](docs/suivi/16_2026-12-18_trois_affichages.md)).
- **Espace presse** (2026-12-24, publié) : vérifier la vidéo sur un vrai iPhone et dans Firefox, et l'aperçu des partages ([22](docs/suivi/22_2026-12-24_espace_presse_video.md)).

- **Carte sur écran étroit.** Vérifier que les autres candidats restent lisibles après cadrage sur un candidat. Tester le placement des infobulles près des bords et les libellés de revenus si la couche est activée. Q3 reporte l’exploitation des revenus. [Placement](web/constellation/infobulle.js)

### P2 · Programmes annotés et extension

- **Programmes annotés** (validés, fusionnés et poussés le 2026-12-28) : décider des droits avant toute publication ; l'entrée par la source d'une fiche est faite ; extension de navigateur prête pour un essai local, tous candidats, avec miroir de deux vrais sites (fusionnée et poussée sur GitHub le 2026-12-28, pas publiée) ; PDF lus à leur adresse d'origine et données mises à jour sans nouvelle version de l'extension ([guide](docs/notes/extension_donnees_2027.md)), fusionnés et poussés le 2026-12-28 ; version publique et page de confidentialité prêtes, ni déposées ni en ligne : droits, compte et mise en ligne de la page à décider ([25B](docs/suivi/25_2026-12-27_programme_augmente.md)).

## Exploitation

### P1 · Surveillance des services

- **Dépôts** — Surveiller les prochains envois réels et la mémoire du service après le correctif. Un signalement de notation sans axe est accepté localement. Le lien entre le 502 et l’arrêt par manque de mémoire reste à confirmer ([suivi 16](docs/suivi/16_2026-12-18_trois_affichages.md)).
- **Mesure d'audience** (2026-12-24, ouverte en ligne, correctif de l'écriture publié) : vérifier un envoi réel depuis Safari et Firefox ([21](docs/suivi/21_2026-12-24_mesure_audience.md)).
- **Audience.** Vérifier les journaux de flux IONOS et réexaminer les domaines classés « autre site » après quelques semaines. Relecture juridique facultative. [Mesure](docs/suivi/21_2026-12-24_mesure_audience.md)
- **P2** · **À la prochaine alerte PDF de `plan`**, relancer le contrôle des [pages des citations](docs/suivi/20_2026-12-23_pages_des_citations.md).

- **Tâche hebdomadaire.** Vérifier sur le poste le dernier passage de `Boussole 2027 - mise a jour`. Si la tâche manque, utiliser la commande affichée par `planifier`. La requête Windows a échoué avec « Adresse réseau non valide ». [Planification](boussole_2027.py)
- **P2** · **Budget de décembre.** Rapprocher les 1,47 $ de l’extraction Terra du relevé mensuel si ce plafond s’applique. Vérifier le manifeste des trois documents Terra et le solde réel des 67 morceaux avant toute nouvelle extraction. [Historique](docs/suivi/15_2026-12-07_mise_a_jour_et_modeles_dans_env.md)

## Méthode

### P2 · Prochaines campagnes et documentation

- **Relecture.** Vérifier la concordance des formulaires publics et du corrigé Q3 avant une nouvelle campagne. Pour les 40 fiches contestées déjà relues, isoler le taux d’accord des humains avec les trois modèles si cette comparaison est reprise. [Bilan des volontaires](docs/suivi/13_2026-12-02_questionnaire_v8.md)
- **Masquage.** Décider du traitement des 313 indices faibles résiduels. Le contrôle de production est passé de 1 039 indices sûrs à zéro pour les noms connus. [Contrôle](docs/suivi/31_2026-12-27_fiabilisation_renotation.md)
- **Étalons.** Avant de réutiliser le lot v8, revalider le crédit d’impôt sous `m-dupont-aignan-0417`. L’ancien identifiant `0004` est déjà classé parmi les exemples périmés dans [l’essai Q3](essai_q3_2027.py).
- **Coulisses.** Préciser que le calcul ne mesure pas la trajectoire de dette et de déficit du programme. [Audit](docs/suivi/11_2026-11-22_audits_externes.md)

### P2 · Décisions de méthode en attente

- **Importance et fiabilité.** Décider si la précision conserve ses 20 points dans [le calcul](base_2027.py). Tester la sensibilité aux constantes et le seuil de 10 propositions utilisé dans [la fiche](web/constellation/fiche.js).
- **Votes.** Après les liens manuels de l’Assemblée, décider du prétri lexical, de l’arbitrage plafonné, de la cohérence avec les programmes, du poids des votes et du Sénat. Mesurer la recherche par le sens sur les scrutins. [Import et liens](votes_2027.py)
- **Validation externe.** Vérifier le codage français de 2022 et 2024 dans MARPOR. Décider du test de stabilité sur 2022, du second classement des thèmes par Manifestoberta et d’une référence indépendante à plusieurs codeurs. Les essais payants par fausse attribution et reformulation attendent une décision. [Propositions initiales](docs/suivi/archives_reprise.md)

## Mise à jour du suivi

Réserver P0 aux conditions de publication. Classer en P1 les travaux indépendants et en P2 les suites différées. Une priorité indiquée sur une ligne prime sur celle de sa rubrique. [Bilan de la revue](docs/suivi/archives_reprise.md#revue-des-demandes-anciennes)

Tenir ici une seule ligne par action avec son statut, la prochaine étape et le lien vers le journal. Déplacer les actions terminées dans le journal daté. Signaler les accords attendus et les plafonds. Consigner les décisions durables ci-dessous.

- Une étape terminée s'ajoute au sous-fichier de sa période. Quand une période devient longue, créer un sous-fichier nommé par dates (`NN_AAAA-MM-JJ_sujet.md`), l'ajouter à l'index ci-dessous et à la chaîne « Précédent / Suivant » des sous-fichiers voisins.

## Index

Les deux journaux 25 gardent leur nom de fichier. **25A** désigne le référentiel et **25B** les programmes annotés. Les [anciens états de reprise](docs/suivi/archives_reprise.md) regroupent le démarrage, les publications et les anciennes listes.

| Fichier | Période | Contenu |
|---|---|---|
| [01](docs/suivi/01_2026-11-04_05_corpus_et_scoring_jev.md) | 2026-11-04 et 05 | Journal de démarrage, corpus, sélection, audit et corrections du scoring Jev, axes, runs, extension aux thèmes culturels |
| [02](docs/suivi/02_2026-11-05_constellation_revision_arbitrage.md) | 2026-11-05 | Première constellation, révisions v2 et étendue, arbitrage aveugle Jev / Haiku, axe économique resserré |
| [03](docs/suivi/03_2026-11-06_constellation_descripteurs_pipeline.md) | 2026-11-06 | Refonte visuelle, descripteurs factuels, pipeline unifié, base et tableau de bord, rapprochement des mesures |
| [04](docs/suivi/04_2026-11-06_q1_effort_et_chaine.md) | 2026-11-06 | Questionnaire q1 (pilotes, batch, comparaison low / medium / high), centre des marges, axe gauche-droite, chaîne complète |
| [05](docs/suivi/05_2026-11-06_07_rangement_et_integration.md) | 2026-11-06 et 07 | Rangement du dépôt, file de validation, positions fragiles, intégration des propositions restantes |
| [06](docs/suivi/06_2026-11-07_contexte_lexique_importance.md) | 2026-11-07 | Axes pondérés par la fiabilité, essais de contexte et de lexique, relecture contextuelle, importance moyenne |
| [07](docs/suivi/07_2026-11-07_08_comparaison_modeles.md) | 2026-11-07 et 08 | Comparaison de modèles (Terra, Luna, Sol, Sonnet, Qwen, DeepSeek), accès aux droits précisé, relecture complète en contexte-v2 |
| [08](docs/suivi/08_2026-11-07_09_votes_publication_revenus.md) | 2026-11-07 à 09 | Votes à l'Assemblée, constellation (survols, marges, fiche), parcours des pages, pages publiques et contributions, signalements, niveau de revenu |
| [09](docs/suivi/09_2026-11-10_11_questionnaire_q2.md) | 2026-11-10 et 11 | Review de la notation, modèle de décision drex-max, centre des candidats, questionnaire q2 (essais, étalons, institutions, portée), audit externe |
| [10](docs/suivi/10_2026-11-20_veille_independante.md) | à partir du 2026-11-20 | Veille documentaire indépendante : architecture, registre local des candidats et des thèmes (phase 0), flux des sites et file de tri, retrait, recherche des programmes (phase 1) |
| [11](docs/suivi/11_2026-11-22_audits_externes.md) | à partir du 2026-11-22 | Audits externes du site (ChatGPT, Mammouth) et corrections de la page, critique du q2 vérifiée : degré compté deux fois, propositions sans axe |
| [12](docs/suivi/12_2026-11-29_accueil_relooking.md) | à partir du 2026-11-29 | Constellation : accueil des nouveaux visiteurs, départ simple, axes cliquables, ergonomie (marges, hauteur, noms), tiroir, téléphone, habillage « encre et papier » |
| [13](docs/suivi/13_2026-12-02_questionnaire_v8.md) | à partir du 2026-12-02 | Questionnaire q2, v8 : portée en deux (particuliers ou professionnels) et âge visé retenus, renotation complète, spec nettoyée |
| [14](docs/suivi/14_2026-11-28_relecture_aleatoire_et_llm.md) | à partir du 2026-11-27 (branche fusionnée le 2026-12-02) | Relecture humaine d'un échantillon tiré au hasard (q2), partagée entre relecteurs ; relecture d'essai par Opus 5.5, GPT-6.2 Sol et Gemini 4 Argon ; tirage complémentaire par axe |
| [15](docs/suivi/15_2026-12-07_mise_a_jour_et_modeles_dans_env.md) | à partir du 2026-12-07 | Mise à jour gratuite des programmes (amont, veille, collecte), incident d'extraction par Terra et réparation du manifeste, modèles fixés dans le `.env`, recherche de programmes des autres déclarés du 2026-12-08 (Asselineau toujours sans programme, Bouamrane retiré, sept noms ajoutés au registre) ; au 2026-12-14 : fiches détaillées d'Attal, réparation des rattachements faux, notation et publication, page des candidats déclarés |
| [16](docs/suivi/16_2026-12-18_trois_affichages.md) | à partir du 2026-12-17 | Questions à réponses fermées par sujet et leur pipeline, affichages « Sujet », « Rangées » et « Carte », fil d'Ariane unique, entêtes collés, survol selon la vitesse ; polissage du 2026-12-19 (barre, défilement unique, fiches réordonnées, bandeau des pages, clair ou sombre) |
| [17](docs/suivi/17_2026-12-22_migration_sujets.md) | à partir du 2026-12-22 | Un seul classement, par sujet : grille de 213 sujets, reprises et fiches incluses sans poids, dates et liens corrigés à l'export ; sujets dans les « Rangées » et les fiches ; nettoyage des textes de lecture ; réponses comparées question par question |
| [18](docs/suivi/18_2026-12-23_ux_fiche_et_sujet.md) | à partir du 2026-12-23 | Fiche d'une proposition et classement par sujet d'après huit critiques UX : résumé, extrait et classement distingués, silences séparés, vocabulaire des catégories ; analyse des P1 (accessibilité) et des P2 (qualité des catégories) |
| [19](docs/suivi/19_2026-12-23_tableaux_des_documents.md) | 2026-12-23 | Tableaux des documents : lecture d'après le PDF ou le HTML, rangement à côté du texte, affichage, protection de l'extraction, audit du corpus (affichage publié, collecte et extraction éteintes) |
| [20](docs/suivi/20_2026-12-23_pages_des_citations.md) | 2026-12-23 | Citations cachées dans les PDF : contrôle de la page visible, 78 fiches corrigées à l'export |
| [21](docs/suivi/21_2026-12-24_mesure_audience.md) | 2026-12-24 | Mesure d'audience sans identifiant : options comparées, cadre CNIL, compteur agrégé fermé par défaut, notice et refus, tableau de bord privé, tests réseau |
| [22](docs/suivi/22_2026-12-24_espace_presse_video.md) | 2026-12-24 | Espace presse : visuels refaits, démonstration filmée dans le site, vidéo lue dans la page, prise reproductible |
| [23](docs/suivi/23_2026-12-24_phrases_coupees.md) | 2026-12-24 | Phrases coupées par un changement de page : 59 fiches complétées à l'export, pages de relecture |
| [24](docs/suivi/24_2026-12-25_mise_a_jour_programmes.md) | 2026-12-25 | Mise à jour des programmes, défaut corrigé de l'intégration partielle |
| [25A](docs/suivi/25_2026-12-25_referentiel_q2_v8.md) | 2026-12-25 | Référentiel q2 v8 à deux juges IA : protocole, tirage, 16 lots clos, banc des modèles en trois phases |
| [25B](docs/suivi/25_2026-12-27_programme_augmente.md) | 2026-12-27 | Lire un programme avec ses propositions en contour, seul ou en miroir : place exacte des citations, page archivée inerte, liens avec la carte |
| [26](docs/suivi/26_2026-12-28_mise_a_jour_avant_q3.md) | 2026-12-28 | Mise à jour des programmes avant Q3 : 4 annonces ajoutées, intégration sans notation |
| [30](docs/suivi/30_2026-12-27_prevol_renotation.md) | 2026-12-27 | Prévol de la renotation : inventaire, devis, garanties du code, lots, reprise, checklist GO/NO-GO |
| [31](docs/suivi/31_2026-12-27_fiabilisation_renotation.md) | 2026-12-27 | Fiabilisation de la renotation : registre des appels, masquage, application en une fois, retour arrière, simulation |
| [32](docs/suivi/32_2026-12-28_grille_q3.md) | 2026-12-28 au 29 | Grille q3 sans les revenus : textes A15 et A16, page, étalons proposés, devis |

## Décisions durables

Décisions de départ de l'utilisateur, conservées telles quelles dans [docs/suivi/01](docs/suivi/01_2026-11-04_05_corpus_et_scoring_jev.md#décisions-de-lutilisateur).

Décisions datées depuis le 2026-11-05 :

- **2026-12-14** : les fiches détaillées (une page par mesure) sont lues sans modèle et rattachées à la mesure qu'elles décrivent ; une fiche = une mesure, et une page de liste ne remplace plus son texte ([15](docs/suivi/15_2026-12-07_mise_a_jour_et_modeles_dans_env.md)).

- **2026-11-05** : importance structurelle utilisée directement comme importance programmatique, sans LLM ([01](docs/suivi/01_2026-11-04_05_corpus_et_scoring_jev.md)).
- **2026-11-05** : axe économique réservé aux mesures à objet économique ou à effet direct sur l'économie ; le seul coût d'une mesure régalienne relève de la faisabilité ; estimation de coût indicative, jamais additionnée ([02](docs/suivi/02_2026-11-05_constellation_revision_arbitrage.md)).
- **2026-11-06** : une seule méthode pour tout le corpus (q1) ; publication immédiate avec badge « non relue », sauf mesure modifiée ou rapprochement douteux ([03](docs/suivi/03_2026-11-06_constellation_descripteurs_pipeline.md)).
- **2026-11-06** : effort low pour les batchs (coût et qualité comparables à medium) ; aucun appel payant sans plafond explicite ([04](docs/suivi/04_2026-11-06_q1_effort_et_chaine.md)).
- **2026-11-06** : la file de validation ne retient que les questions qui fixent le sens d'une position ; pas de seconde lecture automatique ([05](docs/suivi/05_2026-11-06_07_rangement_et_integration.md)).
- **2026-11-07** : poids des thèmes dans un centre = importance moyenne de leurs propositions ; lexique par candidat affiché comme information, pas utilisé pour annoter ([06](docs/suivi/06_2026-11-07_contexte_lexique_importance.md)).
- **2026-11-07** : votes hors notation, importance et positions ; chaque lien vote-mesure est validé par un humain ([08](docs/suivi/08_2026-11-07_09_votes_publication_revenus.md)).
- **2026-11-09** : niveau de revenu traité en trois axes ; la portée remplace `rights_income` ([08](docs/suivi/08_2026-11-07_09_votes_publication_revenus.md)).
- **2026-11-10** : centre d'un candidat pondéré par l'importance moyenne × racine du nombre de mesures notées sur l'axe ; précision non prise en compte dans l'importance (non tranché) ([09](docs/suivi/09_2026-11-10_11_questionnaire_q2.md)).
- **2026-11-11** : poids du gauche-droite gardés (économie 1, société 2, souveraineté 0,5, écologie 0,5) ; la proposition de l'audit de les retirer n'est pas retenue ([09](docs/suivi/09_2026-11-10_11_questionnaire_q2.md)).
- **2026-11-16** : arbitre q2 = vrai arbitrage (litiges seuls, lectures A/B anonymes avec leurs probabilités ; réponse, confiance et raison) au lieu d'un troisième lecteur ; quatre groupes de questions réécrits, relus par une passe ciblée ([09](docs/suivi/09_2026-11-10_11_questionnaire_q2.md)).
- **2026-11-11** : l'accès aux droits selon le statut fait partie de l'axe immigration (« Étrangers : accueil et droits ») et ne compte plus à part dans le composite société, appliqué dès q1 ; protection contre les discriminations comptée en indicateur de fréquence (fiche candidat), règle q2 sur l'axe société au passage à q2 ([09](docs/suivi/09_2026-11-10_11_questionnaire_q2.md)).
- **2026-11-20** : système de veille indépendant du dépôt amont ; l'amont devient une source de veille parmi d'autres ; un humain valide tout ce qui entre dans le corpus ; presse lue par la BnF en lecture humaine seulement, sans fouille ([10](docs/suivi/10_2026-11-20_veille_independante.md)).
- **2026-11-21** : déclarations et entretiens traités comme les autres sources, le rapprochement trie ; inclusion des candidats qui ont un programme écrit pour l'élection de 2027 (pas celui d'une élection passée ; citer 2027 n'est qu'un indice) ; Branco, Philippot, Egger, Kazib et Cazeneuve ajoutés au registre ; candidats retirés masqués au départ et consultables dans la constellation ; ressource BnF : Europresse, en lecture humaine ; phase 1 de la veille lancée ([10](docs/suivi/10_2026-11-20_veille_independante.md)).
- **Relecture au hasard (q2)** (2026-11-27 et 28) : 120 propositions tirées au hasard, relues à l'aveugle sur une page artifact partagée (5 relues au 2026-11-28). Essai par trois modèles forts sur les mêmes 120 fiches (14,28 $, rien d'appliqué) : leur consensus confirme 96 % des réponses publiées, mais les contredit ensemble sur 40 fiches (blocs cochés à tort, degré surévalué pour des annonces vagues, régulation économique oubliée) et signale deux résumés déformés ([14](docs/suivi/14_2026-11-28_relecture_aleatoire_et_llm.md)).

- **2026-12-07** : les modèles de la chaîne se fixent dans le `.env`, pas par des paramètres de ligne de commande qu'on peut oublier ; les paramètres ne servent qu'à un essai ponctuel et leur écart avec le `.env` doit être signalé. Deux fournisseurs : OpenRouter (`fournisseur/modèle`) et cheaperinference (`ci/<modèle>`, lecteurs q2 seulement, utile pour la renotation v8), reconnus au nom, chacun avec sa clé ; `boussole_2027.py modeles` affiche rôle, modèle, fournisseur et état de la clé. Cause : `update_corpus_2027.py` lancé seul a pris `OPENROUTER_WEB_MODEL` (Terra) au lieu du modèle du corpus (Haiku), le cache d'extraction dépendant du modèle, d'où une réextraction à 1,47 $ pour un plafond de 0,50 $ ; son plafond est un nombre d'appels à 0,004 $, pas un coût ([15](docs/suivi/15_2026-12-07_mise_a_jour_et_modeles_dans_env.md)).
- **2026-12-09** : granularité des propositions. Relecture de la fiche 92 (« Formation des professionnels de l'immobilier ») : titre, résumé et citation, exacts mais lus seuls, perdent l'intention du point 5 dont la phrase est le dernier alinéa (lutte contre les discriminations). Cause : l'extraction découpe à la phrase sans rattacher la mesure parente (morceaux de 10 000 caractères, consigne « sépare les actions indépendantes »). Réponse retenue, affichage seulement (option 1) : `point_programme_2027.py` rend le point (de son numéro, puce ou saut de ligne au suivant) qui entoure la citation ; montré dans les deux pages de relecture (bloc « Le point du programme où se trouve la proposition », citation en relief, ou « Phrases voisines » si le début du point est inconnu) et dans la fiche publique de la constellation (`ctx` de l'export, seulement quand le début du point est connu : 7 393 propositions sur 13 048, export passé de 28 à 32 Mo). Rien n'entre dans la notation, les clés de cache ni les uid. Option 3 écrite puis **lancée le même jour** (réextraction complète 3,70 $, 817 morceaux, 15 280 propositions dont 10 060 avec `context` ; arbitrage 0,51 $ ; sauvegarde de la base avant : `sauvegardes/base_2027_avant_reextraction_20261209.json`) : l'intégration a gardé 12 374 uid avec leurs nouveaux textes (« à réannoter »), ajouté 1 225 propositions, mais 1 148 mesures ne sont pas retrouvées par la nouvelle extraction (un échantillon de 200 : environ 60 % ont vraiment disparu, par exemple « Retraite à 60 ans » de Ruffin). Décision de l'utilisateur (option 1) : elles sont remises « actives » avec leur ancien texte et sans cadre, marquées `historique.conservee` (`rapprochement_2027.conserver_non_reprises` ; une intégration suivante ne les repasse pas en « non reprise », et enlève la marque si elle les retrouve). Reste : la renotation q2 (avec la v8), qui demande un plafond explicite. Conception : extraction v2 (description qui se comprend seule, champ `context` verbatim vérifié), `integrer --adopter-textes` (uid et décisions conservés par le rapprochement des citations, nature `reextraction` sans relecture en bloc), `cx` dans l'export et la fiche, `contexte` dans la relecture ; réextraction complète estimée à 4-6 $ (801 morceaux), à lancer avec la renotation q2 v8 ([procédure](docs/reextraction_contexte_2027.md)).
- **2026-12-08** : règle d'inclusion du registre élargie : programme partiel, projet de mouvement ou programme détaillé d'une élection précédente (daté, marqué `ancien`, à remplacer dès qu'un programme 2027 paraît), déclarations de presse acceptées comme sources typées ; un candidat seulement pressenti n'est pas listé. Batho, Rohou, Asselineau (programme 2022) et Markovic (programme 2022) ajoutés ; Lassalle non (pas déclaré). Importance : +15 sous un titre de mise en avant (« mes priorités », « mesure clé »…), position neutre et plafond de 60 pour une déclaration de presse sans programme à l'appui, hypothèses à valider ; recalcul gratuit lancé le même jour (957 propositions changées, surtout Mélenchon, aucune étoile déplacée ; copie d'avant dans `sauvegardes/avant_importance_2026-12-08/`) ([15](docs/suivi/15_2026-12-07_mise_a_jour_et_modeles_dans_env.md)).
- **2026-12-23** : dans la fiche, le résumé n'est jamais présenté comme une citation ni attribué à l'Atlas ; la validation humaine enregistrée, l'accord des modèles et le classement par sujet ont chacun leur mention, qui dit ce qui est enregistré et rien de plus ; une réponse déterminée passe avant les autres, et « non déterminée », « ne touche pas à la question » et « pas encore lue » ne se confondent pas ; on dit « même catégorie de réponse », jamais « même réponse » ([18](docs/suivi/18_2026-12-23_ux_fiche_et_sujet.md)).
- **2026-12-23** : la fiche garde le langage de la carte : sur une jauge, le rond est la proposition et l'étoile le candidat, tous thèmes réunis ; un graphique compte chaque candidat une seule fois et n'est jamais sans ses noms ; un pictogramme n'est jamais sans ses mots ; aucune échelle ne va de l'ocre au vert, qui jugeraient la mesure ([18](docs/suivi/18_2026-12-23_ux_fiche_et_sujet.md)).
- **2026-12-23** : partout le même ordre, thème › sujet › candidat › proposition, avec un mot et un signe par niveau (le picto d'un thème ne sert jamais à un sujet) ; survoler un élément le fait ressortir partout où il est, sans rien effacer dans un texte ; la proposition ouverte porte un anneau qui respire lentement, jamais une lueur ([18](docs/suivi/18_2026-12-23_ux_fiche_et_sujet.md)).
- **2026-12-23** : un tableau n'est affiché ou envoyé à un modèle que si ses cases redonnent exactement le texte collecté ; sinon il va au contrôle. Rien n'est deviné ni recalculé, et le texte, les offsets et les identifiants ne changent pas ([19](docs/suivi/19_2026-12-23_tableaux_des_documents.md)).
- **2026-12-24** : une phrase coupée par un changement de page est montrée entière, avec ses deux pages ; la suite est jointe à part à l'export et relue avant d'être enregistrée, la citation de la base ne change pas ([23](docs/suivi/23_2026-12-24_phrases_coupees.md)).
- **2026-12-23** : une fiche renvoie à la page où sa citation se voit ; la correction se fait à l'export, la base garde la page collectée ; une citation visible nulle part est listée pour une personne, qui peut choisir la page (`choix`), jamais retirée ([20](docs/suivi/20_2026-12-23_pages_des_citations.md)).
- **2026-12-22** : un seul classement, celui des sujets ; le thème affiché est la catégorie du sujet, l'ancien thème ne sert plus qu'à l'historique. Une reprise, une fiche incluse ou un texte sans mesure ne pèse pas et reste lisible avec sa source. Entre deux versions, la source la plus récente l'emporte, sauf si elle dit seulement moins ([17](docs/suivi/17_2026-12-22_migration_sujets.md)).
- **2026-12-19** : en « Rangées » et sur la « Carte », un thème ouvert se compare chez tous les candidats ; seule une proposition désigne un auteur ([16](docs/suivi/16_2026-12-18_trois_affichages.md)).
- **2026-12-19** : constellation : un seul défilement, celui de la page, et ce qui doit rester visible se colle sous la barre ; une proposition ouverte n'est reliée sur la carte que par les arcs « même réponse » et « réponse opposée » (plus de traits droits « même sujet ») ; axes « sans rapport » montrés dans les fiches seulement sur réglage ; bouton clair ou sombre commun à toutes les pages, à côté de « Mentions légales », et pages fixes sous le bandeau de la carte ([16](docs/suivi/16_2026-12-18_trois_affichages.md)).
- **2026-11-29** : l'interface de la constellation n'a pas de couleur propre (« encre et papier ») : seules les données sont en couleur, aucun accent ne doit rappeler un parti ; pas d'effet lumineux autour des étoiles, le halo dit l'importance du thème ([12](docs/suivi/12_2026-11-29_accueil_relooking.md)).

- **2026-12-21** — Le recadrage de la carte garde la cible sous la souris, même si la limite de dézoom empêche de montrer tout le lien. Les marges conservent le quadrillage et restent ouvertes pendant le déplacement ([suivi 16](docs/suivi/16_2026-12-18_trois_affichages.md)).
