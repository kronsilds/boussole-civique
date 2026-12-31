# Suivi : audits externes du site et vérifications du questionnaire q2 (à partir du 2026-11-22)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 10](10_2026-11-20_veille_independante.md) · [Suivant · 12](12_2026-11-29_accueil_relooking.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

## 2026-11-22 : audits du site par des modèles d'IA

L'utilisateur a soumis le site en ligne (https://atlasdesprogrammes.fr) à plusieurs modèles d'IA : deux analyses ChatGPT et quatre analyses Mammouth. Chacune a été triée ainsi : ce qui est juste, ce qui est faux, ce qui est à faire.

- **Lectures erronées, venues d'une page peu claire, corrigées** (commit 7d9ac31) :
  - le poids 2 de « Société » dans le gauche-droite est expliqué : chacun des deux axes qu'elle réunit pèse 1, autant que l'économie ;
  - le 64e désaccord du comparatif drex-max / Terra est compté (aucun des deux n'avait raison) ;
  - les noms des modèles sont lisibles sans JavaScript ;
  - un lien vers le fichier JSON publié est ajouté dans les références de Coulisses.
- **En-tête de la note q2 mis à jour** (commit 01f68d0) : la note dit que q2 est en production depuis le 2026-11-16.
- **Relecture humaine sur un échantillon aléatoire** confiée à une session séparée : page de saisie de 120 fiches publiée en artifact privé, sur la branche `claude/gracious-grothendieck-481bcb`. Cette branche n'est pas fusionnée et touche aussi `web/constellation_2027.html`.
- **Points récurrents non traités** : « faisabilité » à renommer « obstacle juridique » (proposé par trois audits) ; aucune proposition validée par un humain (`lec.val`) dans l'export.

## 2026-11-22 : critique du questionnaire q2 (ChatGPT) et deux vérifications gratuites

### Ce que dit la critique

- **Confirmé dans le code (`questionnaire_q2_2027.py`)** :
  - **Le degré compte deux fois.** Il fixe une force minimale (`DEGRE_FORCE` dans `force`) et entre aussi dans l'ampleur (`DEGRE_AMPLEUR`). Passer d'« ajustement » à « rupture » multiplie donc une position par environ 3,9 pour une incitation (force 0,4), mais par 1,56 seulement pour une nationalisation.
  - **La portée ne joue que sur l'économie et l'écologie**, et la tranche « ciblée » va de 10 000 à un million de personnes.
  - **Société additionne autorité et libertés** (0,8 chacune). La protection contre les discriminations n'est qu'un indicateur de fréquence.
- **Faux ou déjà traité** :
  - il n'y a pas de mélange entre q1 et q2 : toute la base est en q2, en deux rédactions (v5 et v7, signalées au § 7 de Coulisses) ;
  - le poids 2 de « Société » est le même malentendu, lu cette fois dans la note q2 ;
  - ~~les options « indéterminé » existent déjà~~ : erreur corrigée le 2026-11-23. L'option existait en q1 ; le q2 l'a remplacée par les conditions oui/non, et une mesure aux effets opposés reçoit le niveau du milieu. La critique est donc juste sur ce point (voir [spec v8](../spec_q2_v8_2027.md), B3).
- **Axes proposés** : une matrice d'incidence sociale (patrimoine, statut, génération, territoire), un axe institutions découpé, le multilatéralisme, la justice sociale de la transition, le numérique, un « q3 ». Ce sont des décisions de l'utilisateur. Toute question nouvelle change la clé du cache et oblige à relire tout le corpus (environ 20 $).

### Vérification 1 : positions sans double comptage du degré

Méthode, gratuite :
- recalcul de toutes les positions depuis les réponses de la base (`base_2027.calculer`, avec `Q2.force` ou `Q2.ampleur` remplacés) ;
- copie de l'export avec les valeurs recalculées ;
- centres des candidats relus par la constellation elle-même, servie depuis un dossier temporaire isolé ;
- le calcul de référence retrouve 95 % des valeurs publiées ; les autres sont des lignes « en révision » ou en attente, laissées telles quelles.

Variantes :
- **A** : le degré ne fixe plus de force minimale ; il ne compte que dans l'ampleur ;
- **B** : le degré garde la force minimale mais sort de l'ampleur ; l'ampleur ne garde que la portée en économie et en écologie, et vaut 1 ailleurs.

**Résultat : l'ordre des candidats tient.**
- Gauche-droite : corrélation de rang de Spearman 0,986 (A) et 0,998 (B) avec le calcul actuel ; 3 places de déplacement au plus (A), 1 place (B).
- Axes simples : corrélation entre 0,95 (contre-pouvoirs, A) et 1.

Ce qui change, c'est l'étirement des extrêmes, dont les mesures sont plus souvent des ruptures :

| Axe | Candidat | Actuel | A | B |
|---|---|---|---|---|
| Gauche-droite | Zemmour | 47,6 | 37,8 | 54 |
| Souveraineté | Dupont-Aignan | 75,9 | 51 | 81,4 |
| Souveraineté | Philippot | 75,1 | 54,3 | 82,3 |
| Immigration | Arthaud | −95,1 | −71,6 | −95,1 |

Moyenne des positions en valeur absolue, mesure par mesure : la variante A les baisse de 2 à 9 points selon l'axe, la variante B les monte de 1 à 11 points.

**À décider** : garder la formule et l'expliquer dans Coulisses, ou adopter une variante. Une variante se recalcule gratuitement, sans rien relire.

### Vérification 2 : les propositions sans axe

**3 705 propositions sur 12 492 (30 %) n'ont de position sur aucun axe.** Par thème : culture 70 %, institutions 58 %, sécurité 47 %, outre-mer 45 %, éducation 44 %, numérique 41 %, international 39 %, santé 24 %.

Ce qui les a exclues, d'après les réponses de la base (une proposition peut avoir plusieurs motifs) :

| Motif | Propositions |
|---|---|
| aucune condition de bloc remplie | 1 906 |
| bloc économie ouvert, mais trois réponses « au milieu » | 1 337 |
| institutions sans effet sur les contre-pouvoirs : contrôle inchangé (dont le RIC), probité, contenu encore à écrire | environ 400 |

Côté levier : 1 800 sont des déclarations sans dispositif.

Relecture d'un échantillon aléatoire de 60 propositions (graine 20261122) :
- **environ 47 sont légitimement sans axe** : déclarations vagues, organisation de l'administration, procédure, simplification ;
- **5 sont des oublis nets** (environ 8 %, soit environ 300 propositions si on extrapole ; intervalle large, de 3 à 18 %) :
  - pauses obligatoires sans perte de salaire en cas de canicule (économie) ;
  - fin des inégalités entre régimes de retraite (économie) ;
  - loi d'urgence pour construire des centres de rétention (immigration) ;
  - coopération « indépendante du bloc euro-atlantique » (alliances) ;
  - consultation libre sans parcours de soins (économie) ;
- **environ 8 sont des cas limites** : hébergement sous juridiction européenne, cour d'assises avec jurys populaires, allègement des contrôles agricoles, critères non académiques des concours, entre autres.

Deux limites tiennent aux règles elles-mêmes, pas aux lecteurs :
- **La condition « société » (`a_soc`) écarte par principe « les moyens ou l'organisation de la police ».** Pour cette raison, « démanteler BAC et BRAV-M » et « recruter 30 000 policiers » n'ont aucun axe. La règle est probablement trop large pour la doctrine de maintien de l'ordre.
- **Aucun axe ne mesure le territoire** : délocalisation d'administrations, commerces dans les villages.

**À décider** :
- publier le taux de propositions sans axe dans Coulisses, avec cette explication (gratuit) ;
- resserrer `a_soc` pour les pouvoirs de la police, ou ajouter un axe territoire : questions nouvelles, donc relecture payante.

Scripts de la vérification (hors dépôt, dossier temporaire de la session) : `variantes.py` et `sans_axe.py`. Rien n'a été modifié dans la base ni dans l'export.

## 2026-11-22 : suites gratuites dans la constellation (commit a1d2c2b)

- Fiche d'un candidat : part de propositions sans position (et moyenne des candidats), part lue avec l'ancienne rédaction (v5), « Écologie et revenus » à partir de 5 cas, dispersion sur les axes affichés, étendue du gauche – droite selon cinq lectures des poids (lectures fragiles exclues).
- Réglages : cinq lectures toutes faites des poids du gauche – droite.
- Coulisses : degré compté deux fois (§ 4), tableau des rangs selon les poids (§ 5), propositions sans position, choix sur la démocratie directe et « qui paie la transition » (§ 7).

## 2026-11-23 : liste des changements d'une v8, à arbitrer

Rédigée dans [docs/spec_q2_v8_2027.md](../spec_q2_v8_2027.md), avec les volumes comptés sur la base du jour (12 634 mesures lues en q2). Rien n'est écrit dans le code.

- **Recommandés** :
  - condition « société » élargie à la doctrine de la police et aux règles de la vie en ligne (154 mesures sur la police et 52 sur les plateformes sans note société) ; seule `a_soc` est à relire, les réponses « Autorité » et « Libertés » sont déjà en cache ;
  - question nouvelle sur le domaine institutionnel (décompte et indicateurs décentralisation et mode de scrutin, pas d'axe) ;
  - question nouvelle sur le statut des ménages touchés (1 067 mesures avec un profil de revenu).
- **Facultatif** : multilatéralisme en indicateur (164 mesures, dont 68 sans aucun axe et 72 déjà sur Europe ou nation).
- **Déconseillés** :
  - petites entreprises séparées des ménages aisés (environ 50 mesures sur 438, pour une relecture de `eco_transfert` sur environ 5 500) ;
  - option « effets contradictoires » (365 notes à 0 au plus, environ 3 %).
- **Sans relecture, plus tard** :
  - poids des déclarations, le plus grand biais de forme mesuré (42 % des mesures ; de 25 % chez Branco à 74 % chez Arthaud ; vérifier d'abord `a_dispositif` sur la relecture humaine) ;
  - degré compté deux fois ;
  - plafond de l'économie ;
  - portée sur les autres axes ;
  - faisabilité à renommer « obstacle juridique ».
- **Coût** : questions v8 lues dans la même passe ciblée que la relecture v5 → v7, environ 25 à 30 $ en bornes prudentes (21 $ pour la seule relecture v5 → v7). Il faut figer les textes v7, comme ceux de la v5, pour garder les 1 844 lectures v7.
- Script des comptages, hors dépôt : `chiffres_v8.py` (dossier temporaire de la session).

### Décisions du 2026-11-23 et suites gratuites

- L'utilisateur retient les recommandations de la note v8 :
  - A1 (condition société, effectifs de la police hors de l'axe), A2 (domaine institutionnel) et A3 (statut des ménages) sont retenus ;
  - B1 (multilatéralisme) est retenu en indicateur, puisque la passe a la place (15 questions sur 16) ;
  - B2 et B3 sont écartés.
- Coulisses, § 7 : deux limites ajoutées.
  - « Qui gagne, qui paie » met les entreprises dans un seul camp.
  - Effets opposés et absence d'effet se confondent. La part des positions à 0 est recalculée depuis l'export : 4 % (369 sur 10 484), 25 % en défense et 20 % en alliances.
- « Faisabilité » devient « Obstacle juridique » :
  - dans la constellation : titre de l'axe, pôles « Obstacle majeur » et « Aucun obstacle », niveaux de « Majeur » à « Aucun », pages Méthode et Coulisses avec la mention de l'ancien nom ;
  - dans le libellé de `feasibility_q2` de l'export.

  Le champ `feasibility` et l'échelle ne changent pas : 0 pour une révision de la Constitution, 100 pour un décret.
- Vérifié : 359 tests OK ; page servie en local, aucune erreur console, menus et textes à jour. Le libellé de l'export ne sera pris en compte qu'au prochain export.

## 2026-11-23 : revue critique d'Opus, triée et suivie

L'utilisateur a fourni une revue critique d'Opus (document Claude Docs) et son script de vérification `verifier_constellation.py` (bibliothèque standard seulement, lit l'export, n'écrit rien). La revue porte sur le commit 65e9ae5 du 22 novembre, donc avant 7d9ac31, 01f68d0, a9198a2, a7957c1 et a1d2c2b, et sur l'export du 22 novembre à 19 h 57 UTC, le même que l'export local.

- **Le script reproduit tous les chiffres de la revue.** Il s'arrête sur la console Windows à la section 4 (caractère « − ») ; il passe avec `python -X utf8`.
- **Juste et vérifié** :
  - validation : 37 étalons écrits par une IA et non validés, un seul relecteur, arbitre pas meilleur que drex-max seul sur les cas relus, degré disputé dans 13,3 % des mesures, portée et classes de revenu faibles sur les cas disputés (chiffres de nos notes, [09](09_2026-11-10_11_questionnaire_q2.md)) ;
  - état publié : 86 % des mesures lues en v5, 68 % « non relue » ;
  - cas types retrouvés avec la formule du code : une cantine gratuite pour tous vaut −32, la même aide réservée aux modestes −56 ; en société, une déclaration vaut 10 en ajustement et 85 en rupture ;
  - axes mêlés :
    - société : 366 notes côté ordre, dont 142 hors du thème sécurité (protections, identité, devoirs civiques) ;
    - contre-pouvoirs : 36 % des notes portent sur les collectivités (repérage par mots-clés) ;
    - Europe ou nation : les accords commerciaux sont dans le « oui » de `a_sov`, environ 83 notes ;
  - axes à sens unique : environnement 85 % contre 6 %, contre-pouvoirs 67 % contre 16 %, défense 32 % contre 6 % ;
  - Le Pen (+37) est moins du côté de l'ordre qu'Attal (+42), Philippe (+51) et Retailleau (+52) ;
  - revenus : les cinq classes pèsent pareil, alors qu'elles couvrent 30, 30, 30, 9 et 1 % des ménages ;
  - H1 réfutée par la revue elle-même : les déclarations tassent les centres vers le milieu, surtout à gauche, sauf Philippe (+8, et +25 sans les déclarations).
- **Faux, dépassé ou nuancé** :
  - la carte est déjà en deux dimensions par défaut (économie × société) ;
  - la sensibilité aux poids est publiée depuis a1d2c2b ; celle aux constantes manque toujours ;
  - l'identité n'est pas absente : les interdictions identitaires sont notées « ordre ». Seule l'identité sans contrainte manque ;
  - la politique de filière comptée « plus d'État » n'est pas un biais : l'axe mesure l'intervention ;
  - la limite du masquage était déjà dans Coulisses, mais la page Méthode la contredisait (« ne peut pas corriger ») ;
  - régler les poids sur Chapel Hill rendrait la comparaison circulaire : c'est notre seul contrôle externe ;
  - la fréquence nette vaut le centre (0,91 contre 0,90 sur 8 candidats), elle ne fait pas mieux : on l'affiche en complément.
- **Décisions de l'utilisateur (« Oui, applique-les », mes recommandations)** :
  - v8 ([spec](../spec_q2_v8_2027.md)) :
    - A4 (`soc_domaine`) et A5 (`sov_objet`) remplacent le multilatéralisme ; la passe compte 15 questions sur 16 ;
    - agriculteurs séparés des indépendants dans A3 ;
    - chiffres de la revue ajoutés à C1 ;
    - variantes C7 à C9 (société par domaine, Europe sans le commerce, contre-pouvoirs sans la décentralisation), à décider après la relecture.
  - Constellation, fait le même jour :
    - Méthode : la phrase sur la lecture à l'aveugle dit que le masquage retire le nom, pas le contenu, et qu'aucun test ne mesure encore cet effet ; Coulisses le dit aussi ;
    - Coulisses, § 7 : quatre limites ajoutées (milieu des axes proche de la politique actuelle ; aide ciblée notée plus à gauche que l'aide universelle ; axe des libertés mêlé, part recalculée depuis l'export, 39 % soit 142 sur 366 ; commerce dans Europe ou nation). Part des collectivités dans les contre-pouvoirs ajoutée ; déséquilibre des trois axes à sens unique recalculé depuis l'export ;
    - fiche d'un candidat : fréquence nette de l'environnement, de la défense et des contre-pouvoirs, pour 1 000 propositions, avec la moyenne des candidats. Exemple : Tondelier, environnement +196 (moyenne +72) ;
    - les trois dimensions de revenu sont marquées « expérimental » dans les menus et à côté des curseurs, avec la raison au survol.
  - À décider plus tard :
    - sensibilité aux constantes (recalcul gratuit) ;
    - seuil de fiabilité de 10 notes (la défense de Le Pen compte comme fiable avec 10 notes) ;
    - référence humaine indépendante : 2 ou 3 codeurs, environ 300 mesures, alpha de Krippendorff ;
    - test de la lecture à l'aveugle par fausse attribution (payant).
- Vérifié : 359 tests OK ; page servie en local (configuration `boussole-verif`, port 8010), aucune erreur console. Les chiffres affichés retrouvent ceux du script.

## 2026-11-23 au soir : publication et fusion de la relecture

- Mise à jour gratuite (`mise-a-jour`) : aucune mesure ajoutée, retirée ou modifiée (12 492 propositions). Page vérifiée en local, puis publiée sur le VPS (`publier.ps1 -Hote root@atlas`) à 22 h 16 ; le site sert la nouvelle page (limites, fréquence nette, revenus expérimentaux, « Obstacle juridique »). Sous PowerShell 5.1, le message « Connection closed » de ssh fait échouer le script alors que l'installation a réussi : vérifier le site plutôt que le code de sortie.
- Aperçu des partages (balises Open Graph et Twitter, `web/partage_2027.png`) et installateur livré avec chaque paquet : commit 79d1d84.
- Branche de relecture humaine tirée au hasard (`claude/gracious-grothendieck-481bcb`) fusionnée : commit 3294eef. Conflit dans `web/constellation_2027.html` résolu en gardant les deux côtés (limites du § 7 et tableau de sensibilité ; emplacement des taux de la relecture). La limite « Relecture humaine partielle » distingue désormais le relecteur unique des désaccords de l'échantillon tiré au hasard, relu à deux (chaque fiche par une seule personne). 371 tests OK, page sans erreur console.
- La page de relecture (artifact) n'est pas touchée par la fusion : ses fichiers et ses réponses vivent dans l'artifact. Republication de la constellation repoussée après la relecture, à la demande de l'utilisateur. Branche `pipeline-unifie` poussée sur `origin`.

## 2026-11-23 : review DeepSeek, triée

Conversation partagée (chat.deepseek.com) : analyse critique du dépôt et du site. DeepSeek n'a lu qu'une partie de `questionnaire_q2_2027.py` (« le fichier se termine brusquement ») ; plusieurs manques signalés existent déjà.

- **Juste, déjà traité ou prévu** : axe société composite (A4 de la v8, limite dans Coulisses) ; commerce et politique industrielle (A5 ; une aide à une filière compte sur « règles et propriété ») ; validation humaine (relecture de 120 fiches tirées au hasard, en cours) ; robustesse (sensibilité aux poids publiée en a1d2c2b, deux lecteurs comparés ; constantes à décider) ; attraction vers le centre et biais des modèles (Coulisses, chiffres de la revue d'Opus).
- **Faux ou dépassé** :
  - démocratie participative « noyée » : `inst_direct` est une question à part, comptée en fréquence, hors contre-pouvoirs ;
  - genre et discriminations « absents » : `soc_egalite` (protection contre les discriminations) existe ;
  - dette et financement : `financement` dit si la mesure est non financée, évoquée ou désignée ; une trajectoire de déficit se juge sur un programme, pas sur une phrase ;
  - méthode écologique : `levier` distingue interdiction, incitation, investissement ; nucléaire ou renouvelables écarté dans la v8 (étiquette de domaine) ;
  - axes territoire, genre, position sociale : examinés et écartés dans la v8, motifs écrits ;
  - éducation, santé, culture : des thèmes, pas des clivages ; leurs mesures sont placées sur les axes ;
  - importance qui favoriserait les programmes longs : note de 0 à 100 par proposition (`importance_structurelle`), qui ne pèse qu'à l'intérieur d'un programme ; les redites (20 %) sont un signal voulu ;
  - consignes à publier : questionnaire q2 complet en annexe des Coulisses, code public.
- **Seule idée neuve** : test de reformulation (même question, autres mots ; payant), ajouté à « à décider plus tard » avec le test d'attribution fictive. Aucun changement à la v8 ni au site.


## 2026-11-23 : France-Vote examiné, adresse de la vue et menu « Vue »

- **France-Vote** (france-vote.fr) : 40 propositions fixes × 32 personnalités notées de −2 à +2 par la rédaction, un tiers des positions sourcées (certaines de 2022-2023) ; simulateur, comparateur par paires (91 duels en pages statiques), sondages, carte ; données en CSV et JSON sous CC BY 4.0, journal daté des entrées et retraits. Pistes retenues pour l'Atlas, à décider : licence explicite des données (le JSON-LD `Dataset` n'a ni `license` ni `creator`), pages statiques par candidat, journal public des changements, comparaison gratuite de leurs positions à nos axes comme référence externe faible. Comparateur et « Et moi ? » : l'utilisateur veut garder une approche originale ; pistes dans [docs/notes/comparateur_et_moi_2027.md](../notes/comparateur_et_moi_2027.md).
- **Adresse de la vue** : les réglages de l'explorateur s'écrivent dans les paramètres d'URL (écarts au départ seulement) et se relisent au chargement : axes, halo, candidats (`tous`, `aucun` ou liste), thèmes, comparaison, sélection de 8 propositions, statistique, options, poids, recherche, liste et onglet, noms masqués, fiche, étoile ou proposition ouverte. Le fragment reste celui des pages. Un lien vers une proposition affiche son candidat même retiré. En noms masqués, ni fiche, ni étoile, ni proposition, ni candidats comparés dans l'adresse.
- **Menu « Vue »** (premier champ du bandeau) : dix vues prêtes (axes et thèmes, aucune sélection de candidats par famille politique), vues enregistrées dans le navigateur (localStorage, 30 au plus, suppression), lien de la vue à copier. Le menu affiche le nom de la vue en cours, ou « Vue libre ».
- Vérifié dans le navigateur (configuration `boussole-verif`) : lecture d'une adresse partagée, normalisation, vues prêtes et enregistrées, suppression, étoile, comparaison, noms masqués, liste, poids, page Méthode, proposition d'un retiré, écran de téléphone en thème clair ; aucune erreur de console. 374 tests OK. Commit ad5d83e (poussé), publié sur le VPS le 2026-11-24 vers 0 h 15 : page, `robots.txt` et `sitemap.xml` servis, export du 23 novembre à 23 h 45 (Ruffin retiré), adresse partagée vérifiée en ligne. Le référencement du 2026-11-23 et le texte d'attente de la relecture tirée au hasard sont partis avec cette publication.

## 2026-11-25 : seconde review DeepSeek, triée

DeepSeek a relu le site du 24 novembre (12 926 propositions, 18 candidats) et le dépôt après les corrections du 23. La plupart des critiques reprennent la première review, déjà triée. Elles sont confrontées ici au site et au code.

- **Juste, déjà traité ou prévu** :
  - formule `sens × force × ampleur` et tassement vers le milieu : chiffré (poids des déclarations, degré compté deux fois avec les variantes A et B, plafond de l'économie ; [spec v8](../spec_q2_v8_2027.md), partie C) et dit dans Coulisses (§ 4 et § 7) ; les décisions sont prises plus tard, sans relecture ;
  - validation humaine partielle : relecture de 120 propositions tirées au hasard en cours ; référence humaine indépendante (2 ou 3 codeurs, environ 300 mesures) à décider ;
  - sensibilité aux poids : publiée (§ 5 de Coulisses, cinq lectures des poids dans la fiche d'un candidat) ; sensibilité aux constantes à décider ;
  - axe société composite : A4 et C7 de la v8 ; commerce et protectionnisme : A5 et C8, limite déjà dans Coulisses (sortir d'un traité de libre-échange compte vers la nation) ;
  - territoire : écarté dans la v8 (environ 150 mesures, surtout de l'organisation), limite dite dans Coulisses et dans la fiche ; la décentralisation devient un indicateur avec A2 ;
  - l'étoile retenue au lieu de la dispersion : la fiche d'un candidat affiche déjà la dispersion, la zone des quartiles et l'étoile à branches.
- **Faux ou dépassé** :
  - « le poids `importance moyenne × racine du nombre` favorise les programmes longs » : ce poids ne joue qu'entre les thèmes d'un même candidat ; la longueur d'un programme ne déplace pas son centre. Elle rend seulement ses positions plus ou moins fragiles, ce qui est affiché. Le biais de forme réel est celui des déclarations, déjà mesuré : 42 % des mesures, de 25 % chez Branco à 74 % chez Arthaud, tassement vers le milieu surtout à gauche ;
  - démocratie participative non distinguée : l'indicateur « Démocratie directe » existe (fréquence dans la fiche, hors contre-pouvoirs), et son choix est expliqué au § 7 ;
  - dette et déficits : `financement` dit si une recette est désignée, les coûts ne sont jamais additionnés, et la v8 écarte le « financement crédible » (C6). La trajectoire budgétaire d'un programme ne se lit pas phrase par phrase. Mais aucune limite de la page ne nomme le déficit ni la dette, et c'est la deuxième review qui le demande ;
  - méthode écologique : `levier` distingue interdiction, incitation et investissement ; nucléaire ou renouvelables écarté dans la v8 (étiquette de domaine, pas un axe).
- **Neuf** : **sensibilité au modèle.** On n'a jamais calculé les positions des candidats avec un seul lecteur, drex-max seul ou pplx-decider seul. On a seulement compté leurs réponses justes (§ 6.3 de Coulisses) et l'écart de 7 à 8 points mesuré en q1. Le calcul est gratuit : les lectures brutes des deux lecteurs sont dans `donnees/cache_essai_q2_2027.json`, et la méthode est celle de la vérification 1 du 2026-11-22 (recalcul, copie de l'export, centres relus par la constellation).
- **Incohérence relevée au passage** : l'Avertissement dit encore « Il n'y a qu'un seul relecteur », alors que Coulisses précise que l'échantillon tiré au hasard est relu par deux personnes.
- Rien n'est changé dans la v8, le site ou la base.

### Vérification : positions avec un seul lecteur (2026-11-25, gratuit)

Demande de l'utilisateur, suite de la seconde review DeepSeek. Aucun appel, rien d'écrit dans la base ni dans l'export.

Méthode :
- lectures brutes de drex-max et de pplx-decider reprises du cache, mesure par mesure (même logique que `relecture_aleatoire_q2_2027.references`) : lecture v5 pour une annotation v5, lecture actuelle sinon ;
- trois exports recalculés depuis la base (`base_2027.calculer` puis `exporter`) :
  - **publiée** : réponses de la base ;
  - **drex-max seul** : réponses et confiances de la lecture 1 ;
  - **pplx-decider seul** : réponses et confiances de la lecture 2 ;
- même file de validation pour les trois ;
- centres relus par la constellation elle-même, servie depuis un dossier temporaire isolé (vue de départ : 18 candidats, retirés masqués).

Contrôles :
- l'export « publiée » recalculé retrouve l'export du 24 novembre à l'identique (0 écart sur 12 926 lignes) ;
- sans arbitrage, la lecture 1 est bien la publication (6 196 mesures sur 6 196) ;
- les lectures de 267 mesures (2 %) ne se retrouvent plus dans le cache (clé changée depuis la lecture) : elles gardent leurs réponses publiées dans les trois variantes ;
- les 469 lignes « en révision » affichent l'export précédent dans les trois variantes.

Ce que mesure chaque comparaison :
- drex-max seul contre publiée : l'effet de l'arbitrage, puisque la publication reprend la lecture 1 hors litiges ;
- drex-max contre pplx-decider : l'écart entre deux modèles, le plus proche de la question de DeepSeek.

**Résultat, hors positions déjà signalées fragiles par la constellation** (corrélation de rang de Spearman, places gagnées ou perdues au plus, écart moyen des centres en points) :

| Axe | Candidats | drex-max contre pplx-decider | drex-max seul contre publiée | pplx-decider seul contre publiée |
|---|---|---|---|---|
| Gauche – droite | 14 | 0,969 ; 2 places ; 3,0 | 0,987 ; 1 ; 1,6 | 0,982 ; 2 ; 2,1 |
| Économie | 17 | 0,987 ; 2 ; 3,5 | 0,985 ; 2 ; 2,2 | 0,997 ; 1 ; 2,4 |
| Société (synthèse) | 13 à 14 | 0,947 ; 3 ; 6,9 | 0,929 ; 4 ; 4,5 | 0,978 ; 2 ; 3,0 |
| Libertés et ordre | 14 à 15 | 0,875 ; 5 ; 8,9 | 0,846 ; 5 ; 7,3 | 0,934 ; 3 ; 3,7 |
| Immigration | 13 | 0,978 ; 2 ; 6,8 | 0,984 ; 2 ; 3,6 | 0,995 ; 1 ; 4,5 |
| Europe ou nation | 14 | 0,965 ; 3 ; 8,2 | 0,982 ; 2 ; 4,5 | 0,982 ; 1 ; 6,0 |
| Environnement | 14 | 0,832 ; 5,5 ; 5,8 | 0,961 ; 2,5 ; 3,6 | 0,851 ; 4 ; 4,9 |
| Contre-pouvoirs | 13 à 14 | 0,965 ; 3 ; 8,8 | 0,835 ; 5 ; 5,8 | 0,797 ; 6 ; 5,7 |
| Alliances | 11 | 0,855 ; 3 ; 11,0 | 0,945 ; 2 ; 10,5 | 0,927 ; 3 ; 7,9 |
| Défense | 11 | 0,800 ; 5 ; 12,1 | 0,836 ; 4 ; 6,3 | 0,973 ; 1 ; 6,1 |

Lecture :
- **Le gauche – droite et l'économie tiennent** : changer de modèle déplace un centre de 3 points en moyenne, 7 au plus (Attal, +3,8 contre −3,4), et deux places au plus.
- **L'axe « Libertés et ordre » est le plus sensible des grands axes.** Lisnard, 28 notes, est à +23,8 avec drex-max seul et à +58,7 avec pplx-decider seul ; il est publié à +52,5.
- **Les petits axes (contre-pouvoirs, alliances, défense) et l'environnement dépendent davantage du modèle**, avec des écarts moyens de 6 à 12 points. Exemples : Glucksmann en alliances, −39,7 contre −9,3 ; Roussel en alliances, +50,6 publié contre +24,7 avec drex-max seul.
- **drex-max seul placerait deux fois plus de mesures sur l'axe des alliances** (456 contre 229 publiées), et environ 20 % de plus sur les contre-pouvoirs et la défense : l'arbitre en retire une bonne part.
- **Les positions déjà signalées fragiles bougent beaucoup** : environnement de Kazib (2 notes) −46 publié contre +34 avec pplx-decider seul ; « Libertés et ordre » d'Arthaud (2 notes) −41,9 contre 0 ; gauche – droite d'Egger, +10,8 à +28,1 selon le lecteur. L'avertissement « fragile » est donc fondé.
- Mesure par mesure : en économie, 23 % des notes changent avec un seul lecteur, 8,5 % gagnent ou perdent l'axe, et 41 à 48 changent de sens sur 5 536.

Publié dans Coulisses le même jour, à la demande de l'utilisateur :
- § 5, sous-partie « Les positions selon le lecteur », après le tableau des poids : comparaison des deux lecteurs, avec les colonnes candidats comparés, accord des classements, déplacement maximal et écart moyen, puis quatre phrases de lecture ;
- tableau fixe, daté du 25 novembre : les réponses de chaque lecteur ne sont pas dans l'export, il ne se recalcule donc pas à l'ouverture de la page ;
- aucun nom de candidat dans le texte, pour respecter les noms masqués ;
- Résumé : une phrase renvoie au § 5.

Vérifié : page servie en local, aucune erreur console, 374 tests OK. Pas encore republiée.

Reste à examiner : pourquoi les deux lecteurs divergent sur l'axe « Libertés et ordre » de Lisnard.

Scripts (hors dépôt, dossier temporaire de la session) : `sensibilite/un_lecteur.py` (exports) et `sensibilite/analyse.py` (comparaisons), avec `sortie/centres.json` et `sortie/fragiles.json`.

## 2026-11-25 : deux nouveaux modèles de décision, essai de format (0,014 $)

L'utilisateur signale `perplexity/pplx-decider-v1.3:free` et `liquid/d1.2-ultra`. D'après l'API publique d'OpenRouter :
- **pplx-decider v1.3** est sorti le 12 novembre et succède à la v1.2. Même API ; il ajoute `locate` (extraction avec position dans le texte). Seule la version gratuite est servie, avec un débit et un quota limités : elle sert à un essai, pas à relire le corpus (environ 39 000 appels). La v1.2 reste servie, et le code l'appelle par son nom exact.
- **d1.2-ultra** est sorti le 16 novembre : modèle de décision « le plus capable » de Liquid AI, même API. Il coûte 0,042 $ par million de jetons d'entrée (pplx v1.2 : 0,02 ; drex-max : 0,06). Contexte de 65 536 jetons. Disponibilité de 71 % sur la journée du 25. Aucun résultat publié. Intérêt : une troisième famille de modèles, plus indépendante de nos deux lecteurs ; candidat possible comme second lecteur ou comme arbitre de décision.

**Essai de format** (accord de l'utilisateur, plafond 0,05 $) : `essai_q2_2027.py --modeles perplexity/pplx-decider-v1.3:free:decisions liquid/d1.2-ultra:decisions --limite 3`, 27 mesures (3 par groupe), rapport `runs/essai_q2_format_nouveaux.{json,md}`.
- Les deux modèles acceptent nos lots de 16 questions, sans aucun échec. Coût : d1.2-ultra 0,014 $ (0,0005 $ par mesure), v1.3 0 $.
- Étalons : v1.3 conforme sur 11 réponses sur 11 ; d1.2-ultra sur 9 sur 11 (« Fin des aides à l'Ukraine » : condition alliances manquée, donc aucun axe). Échantillon trop petit pour juger.
- Accord complet de sens entre eux : 8 sur 15 en mise au point, 4 sur 9 sur les neuves.
- drex-max et pplx v1.2 n'ont aucune lecture en cache pour ces mesures avec la rédaction actuelle (v7) : la comparaison avec nos lecteurs demande aussi de les relire (estimation 0,06 $ pour 27 mesures).

Corrigé en chemin :
- le rapport de l'essai comparait les lectures aux notes q1 de la base, qui est en q2 depuis le 16 novembre (`KeyError` dans `couverture`) : il prend maintenant le questionnaire de l'annotation ;
- `decisions_2027.lire_direct` comptait un modèle gratuit (coût estimé 0) à 0,003 $ par mesure dans le plafond ; 0 n'est plus pris pour « inconnu ». Coûts des deux modèles ajoutés à `COUT_PAR_MESURE`.
- 374 tests OK.

Suite possible : l'essai complet (étalons, échantillon neuf, `--repetitions 2`) avec drex-max, pplx v1.2, v1.3 et d1.2-ultra, plan gratuit d'abord ; le juge final sera la relecture des 120 propositions tirées au hasard.

### Essai complet des deux nouveaux modèles (2026-11-25, 0,61 $)

Accord de l'utilisateur, plafond 1 $. Échantillon de l'essai, rédaction actuelle (`essai-q2-v7`) : 287 mesures, dont 37 étalons et 80 neuves. Deux runs :
- une lecture des quatre modèles (0,457 $ ; drex-max 0,249, pplx v1.2 0,072, v1.3 0, d1.2-ultra 0,136), rapport `runs/essai_q2_nouveaux.{json,md}` ;
- une seconde lecture des deux nouveaux seulement (0,150 $, tout pour d1.2-ultra), rapport `runs/essai_q2_nouveaux_rep2.{json,md}`.

Aucun échec. La version gratuite de v1.3 a rendu 6 refus de débit (429), repris par le code.

| | drex-max | pplx v1.2 | pplx v1.3 (gratuit) | d1.2-ultra |
|---|---|---|---|---|
| Étalons conformes (sur 143 réponses) | 140 | 142 | 141 | 139 |
| Seul contre les trois autres, mise au point (170 mesures) | 37 | 20 | **17** | 66 |
| Seul contre les trois autres, neuves (80) | 20 | 8 | 13 | 21 |
| Même sens à la relecture | 80/80 (essai v6) | 78/80 (essai v6) | 279/287 | 287/287 |
| Coût par mesure | 0,00087 $ | 0,00025 $ | 0 (quota) | 0,00052 $ |

Accord entre paires, sur 287 mesures :

| Paire | Accord complet de sens | Conditions différentes | Écart moyen sur les axes | Axes à 25 points près | Signes opposés |
|---|---|---|---|---|---|
| drex-max / v1.2 (production) | 192 | 90 | 9,3 | 84 % | 2 |
| drex-max / v1.3 | 187 | 86 | 9,2 | 86 % | 3 |
| drex-max / d1.2-ultra | 165 | 115 | 11,2 | 80 % | 3 |
| v1.2 / v1.3 | **200** | 66 | 7,0 | 88 % | 0 |
| v1.2 / d1.2-ultra | 176 | 97 | 10,2 | 83 % | 1 |
| v1.3 / d1.2-ultra | 193 | 87 | 8,8 | 84 % | 1 |

Lecture :
- **pplx v1.3** est très proche de la v1.2. C'est la paire la plus d'accord, sans aucun signe opposé. Il est un peu plus souvent du côté de la majorité (17 désaccords isolés contre 20). Face à drex-max, il donne presque le même accord que la v1.2 (187 contre 192 accords complets, 86 contre 90 conditions différentes) : la file de l'arbitre ne changerait guère. Étalons : un écart de plus que la v1.2, sur le référendum européen d'Attal (vu comme une mesure institutionnelle, ce que l'étalon refuse). Il ne justifie pas de relire le corpus : le gain est faible, et seule la version gratuite est servie (débit et quota limités, environ 39 000 appels). À reconsidérer si la v1.2 est retirée ou si une v1.3 payante sort.
- **d1.2-ultra** est parfaitement stable, et il est le moins cher après la v1.2. Mais c'est le plus isolé : 66 désaccords seul contre trois en mise au point, et le plus faible accord avec drex-max. Il a aussi le plus d'écarts aux étalons : condition alliances manquée sur « Fin des aides à l'Ukraine », référendum d'Attal, juge d'application des peines. Comme troisième famille, son indépendance se paie en justesse. Il n'est retenu ni comme second lecteur ni comme arbitre.
- L'écart commun à tous sur l'étalon « Supprimer le juge d'application des peines » (condition `a_soc` attendue, aucun modèle ne la donne) met en cause l'étalon ou la question plutôt que les lecteurs. À revoir avec la v8.

Décision proposée : garder drex-max + pplx v1.2 + Terra. Rien n'est changé dans le code de production.

### Écarts aux étalons relus (2026-11-25, gratuit)

Les quatre étalons manqués à l'essai, relus avec les probabilités des quatre modèles (cache de l'essai) et des mesures semblables dans la base :
- **« Supprimer le juge d'application des peines »** : les quatre répondent non à `a_soc` (0,27 à 0,38). Le « non » de `a_soc` écarte « l'organisation de la justice », alors que `a_institutions` renvoie ce juge vers la société. Dans la base, 15 mesures sur 17 sur l'exécution des peines ont une note « Autorité » ; les deux oubliées portent sur ce juge. → v8 A1 : exécution des peines ajoutée au « oui » de `a_soc` (relue de toute façon).
- **Référendum européen d'Attal** : nos deux lecteurs répondent juste (drex-max 0,06, pplx v1.2 0,36) ; seuls les nouveaux modèles le voient comme institutionnel (0,73). Rien à changer.
- **« Fin des aides à l'Ukraine »** : drex-max 0,99, pplx v1.2 0,51 de justesse. Les 15 mesures sur l'Ukraine sans note sur les alliances portent sur l'élargissement ou l'aide humanitaire. Rien à changer.
- **« Se libérer des contraintes des juges » (Lisnard)** : drex-max non à `a_institutions` (0,02), pplx v1.2 0,505. La base traite ces mesures de façon inégale : 24 mesures ont une note sur les contre-pouvoirs et sur Europe ou nation, dont 8 sur la CEDH, la CJUE ou la primauté du droit national, tandis que « Sortir de la CEDH » et la primauté du droit national (Dupont-Aignan) n'ont que la note Europe ou nation. **Décision de l'utilisateur : les cours et institutions européennes comptent sur l'axe Europe ou nation seulement.** → v8 A6 : `inst_controle` réécrite (« cours européennes » retirées, renvoyées vers « inchangé », qui ne donne pas de note), relue pour les 59 mesures qui ont une réponse à `inst_controle` et à `sov_niveau` ; étalon Lisnard : la mesure vise les juges nationaux, donc la réponse validée par l'utilisateur le 16 novembre (`a_institutions` oui, « affaiblit ») est gardée, et l'utilisateur y ajoute `a_sov` oui, « vers la nation ». Les étalons étaient bien validés (143 sur 143 le 16 novembre) : le champ `statut` du fichier, resté à « à valider », est corrigé. Spec : [docs/spec_q2_v8_2027.md](../spec_q2_v8_2027.md), « Décisions du 2026-11-25 ».

### Lecteurs de décision chez cheaperinference (2026-11-26, 0,43 $ sur un plafond de 0,50 $)

But : savoir si la renotation complète de la v8 peut passer par cheaperinference (revendeur, prix sous le prix public) plutôt que par OpenRouter. Clé `CHEAPER_API_KEY` dans `.env` (ajoutée à la liste des variables admises et à `.env.example`).

**Adaptateur** ([decisions_2027.py](../../decisions_2027.py), essai seulement, rien en production) : un modèle nommé `ci/<modele>` passe par `https://api.cheaperinference.com/v1/decisions`, au format « OpenAI Decisions » : `input` en texte (l'état y est mis en JSON), questions en liste nommée, `noul` → `predicate` (les définitions du oui et du non passent dans les instructions, faute de champ), `choice` → `choices` [{value, description}], `score` → `levels` [{label}] ; probabilités rendues en liste, ramenées au dictionnaire d'OpenRouter pour que les deux soient lus pareil ; coût réel lu dans `billing.billed_cost_usd`. Le nom `ci/...` entre dans la clé de cache. [essai_q2_2027.py](../../essai_q2_2027.py) : `modele:decisions-1` lit toutes les questions en un seul appel par mesure (clé distincte). Tests ajoutés (375 au total).

**Mesures** (échantillon figé de l'essai q2 v7, 287 mesures, dont 37 étalons et 80 neuves) :

| | coût par mesure | écart à OpenRouter | étalons (sur 145) |
|---|---|---|---|
| drex-max, OpenRouter (cache) | 0,00075 $ | | 142 |
| `ci/drex-max-v1.1`, 3 appels | 0,00032 $ | −57 % | 142 |
| `ci/drex-max-v1.1`, 1 appel | 0,00029 $ | −62 % | 144 |
| pplx-decider v1.2, OpenRouter (cache) | 0,00021 $ | | 144 |
| `ci/pplx-decider-v1.2`, 3 appels | 0,00018 $ | −14 % | 144 |
| `ci/pplx-decider-v1.2`, 1 appel | 0,00019 $ | −10 % | 143 |

- **Déterminisme** : relus une seconde fois (3 appels), les deux modèles cheaperinference rendent exactement les mêmes réponses sur les 287 mesures. Les écarts ci-dessous sont donc réels, pas du bruit.
- **Même modèle ?** Accord complet de sens OpenRouter / cheaperinference : drex-max 158 sur 250 (95 conditions en désaccord), moins qu'entre drex-max et pplx-decider chez OpenRouter (167) ; pplx-decider 217 sur 250 (33 conditions). Le format diffère forcément (état en texte, définitions du oui et du non dans les instructions) et explique sans doute l'écart de pplx-decider ; pour drex-max, l'écart est trop grand pour le format seul : `drex-max-v1.1` ne lit pas comme le `drex-max-20261016` d'OpenRouter. Les étalons ne départagent pas (142 partout).
- **Questions par appel** : pas de limite à 16 chez cheaperinference (38 et 76 questions acceptées, contre HTTP 422 au-delà de 16 chez OpenRouter). Un appel contre trois change les réponses : accord complet de sens 184 sur 250 (drex-max) et 179 sur 250 (pplx-decider), surtout le bloc économie (`a_eco` et les trois questions `eco_` sur environ 20 mesures chacune) : le modèle répond selon les autres questions de l'appel. Étalons à égalité. Coût : on paie surtout le texte des questions (l'état d'une mesure ≈ 300 jetons, les 38 questions ≈ 10 600), un appel ne fait économiser que quelques pour cent.
- **Vitesse** : par appel, cheaperinference est un peu plus lent (drex-max 1,06 s contre 0,85 s ; pplx-decider 0,94 s contre 0,44 s), mais aucun HTTP 429 sur 4 021 appels (dont 2 009 pplx-decider ; seuls refus : les 3 HTTP 400 de la mise au point du format), contre 502 chez OpenRouter en essais et production q2. La pause d'une seconde imposée à pplx-decider n'a pas été retirée à l'essai.
- **Projection, renotation complète (≈ 11 000 mesures, questionnaire v7)** : lecteurs chez OpenRouter ≈ 10,6 $ ; chez cheaperinference ≈ 5,5 $ ; l'arbitre Terra reste en batch chez OpenRouter (moins cher que leur meilleur prix en direct, et pas de batch pour gpt-6.1-terra chez eux).

**À décider** : (1) passer les lecteurs chez cheaperinference pour la v8 : c'est changer de lecteur drex-max, pas seulement de fournisseur ; (2) un ou trois appels : un appel lève la limite de 16 questions (B1 pourrait revenir) mais ses lectures diffèrent de celles en trois appels, sans meilleure justesse démontrée ; départager sur des réponses humaines plus nombreuses que les 37 étalons (relecture des 120 fiches en cours, désaccords relus le 16 novembre). Rapports : `runs/essai_q2_cheaperinference.*`, `runs/essai_q2_ci_un_appel.*`, `runs/essai_q2_ci_bruit.*`.

### Versions récentes chez cheaperinference et pplx-decider sans pause (2026-11-26, 0,235 $ sur un plafond de 0,30 $)

Mêmes 287 mesures, 3 appels par mesure. `essai_q2_2027.py --sans-pause` retire la pause entre deux appels (les HTTP 429 restent réessayés).

| | coût par mesure | étalons (sur 145) | durée des 861 appels |
|---|---|---|---|
| `ci/drex-max-v1.1` (rappel) | 0,00032 $ | 142 | 27 min (1,06 s par appel) |
| `ci/drex-max-v1.2`, sans pause | 0,00043 $ | 142 | 42 min (1,48 s par appel) |
| `ci/pplx-decider-v1.2`, pause d'1 s (rappel) | 0,00018 $ | 144 | 39 à 41 min |
| `ci/pplx-decider-v1.2`, sans pause | 0,00018 $ | 144 | 27 min (0,98 s par appel) |
| `ci/pplx-decider-v1.3`, sans pause | 0,00021 $ | 143 | 28 min (0,98 s par appel) |

- **drex-max v1.2 = v1.1** : les probabilités rendues sont identiques jusqu'à la quinzième décimale (860 réponses sur 861 ; accord complet de sens 250 sur 250). Même modèle sous un autre nom, ou nouvelle version qui ne change rien à nos questions ; seule différence, le prix : la v1.1 a bénéficié d'une remise d'environ 15 % (`effective_discount_percent`) et la v1.2 non, au tarif public plus haut (0,034 $ contre 0,03 $). Elle est aussi plus lente ce soir-là. Rien à gagner à la v1.2.
- **pplx-decider v1.3** : accord complet de sens avec la v1.2 de cheaperinference 182 sur 250 ; avec la v1.3 gratuite d'OpenRouter (essai du 25) 220 sur 250 (même écart de format que pour la v1.2). Un étalon de moins que la v1.2, 17 % plus chère par mesure. Comme chez OpenRouter, rien ne la fait préférer à la v1.2.
- **Sans pause** : aucune erreur ni HTTP 429 sur les 2 583 appels de ces trois lectures ; pplx-decider passe de 39 à 41 min à 27 min pour 861 appels (environ −30 % de durée, le reste du temps est pris hors de l'appel). La troisième lecture sans pause est identique aux deux premières (287 sur 287) : la pause ne sert à rien chez cheaperinference. Pour une renotation complète (≈ 33 000 appels par lecteur), l'écart est de l'ordre de 8 heures par lecteur.

**Conséquence pour les choix ouverts** : chez cheaperinference, garder `drex-max-v1.1` et `pplx-decider-v1.2`, sans pause pour pplx-decider. Rapports : `runs/essai_q2_ci_versions.*`, `runs/essai_q2_ci_sans_pause.*`, comparaison gratuite des six lectures `runs/essai_q2_ci_versions_comparaison.*`.

## 2026-12-13 : audit Gemini du q2, trié, et deux corrections

Conversation partagée par l'utilisateur : Gemini a lu d'abord la page Méthode, puis `questionnaire_q2_2027.py` et `docs/questionnaire_q2_2027.md`. Il n'a pas lu la [spec v8](../spec_q2_v8_2027.md), d'où plusieurs redites. Vérifications en lecture seule, sur la base d'avant la réextraction du 9 décembre (12 467 mesures actives lues en q2, dont 12 053 avec les deux lectures retrouvées dans les caches).

**Corrigé.**
- **Aide selon le statut, sans effet sur les ménages.** Gemini signale que le contrôle de cohérence des revenus (`signal_menages`) ne regarde que les transferts vers les modestes. Le défaut est réel : suppression de l'AME, APL ou logement social réservés, prestations sous condition sont publiés « aucun ménage touché », contre la définition même de `a_menages`.
  - Son correctif (ajouter `vers_aises_ou_entreprises`) enverrait 230 mesures de plus à l'arbitre, surtout des allègements de normes pour les entreprises, et manquerait la plupart des cas, classés « neutre » ou hors économie.
  - Règle retenue (`Q2.aide_sans_effet`) : l'accès aux droits change selon le statut, le texte nomme une aide, et aucune classe de revenu ne gagne ni ne perd. Elle joue dans les deux sens (restriction et ouverture).
  - Ces mesures vont en **validation humaine** (motif `aide_sans_effet`, « Aide sans effet » au tableau de bord), pas à l'arbitre. Sur la base du jour : 30 mesures (Dupont-Aignan 7, Le Pen 4, Lisnard 4, Zemmour 4, Mélenchon 3, Attal 2, Retailleau 2, Tondelier 2, Glucksmann 1, Philippe 1). La liste de mots peut en manquer.
- **Obstacle juridique sans budget.** Le coût et le financement n'entrent plus dans `Q2.faisabilite` : il reste le texte nécessaire, et un cran de moins pour une rupture qui passe par un traité. 318 valeurs publiées changent pour cette raison, sur 7 456 (274 passent de 75 à 50, 44 de 25 à 50). Aucune position, aucun gauche – droite, aucune importance ne bouge. Méthode, Coulisses et libellé de l'export mis à jour.

**Juste, mais déjà dans la v8 ou à décider après la renotation** : domaines de l'axe société (A4), commerce (A5), décentralisation dans les contre-pouvoirs (A2, C9), degré compté deux fois (C2), plafond de l'économie (C3). Ajouté à la spec : variante de l'axe société où la fermeté pénale seule pèse moins (C11).

**À décider pendant l'essai v8 : qui tranche les revenus.** Sur les 15 mesures aux revenus disputés relues le 16 novembre, l'arbitre est juste 22 fois sur 48, drex-max 24, pplx-decider 30. Gemini a raison de le relever ; l'échantillon est petit.

**À nuancer.**
- *« 40 % de litiges »* : 52 % des mesures sont arbitrées, souvent pour une seule question. Quand les deux lecteurs ouvrent la question, ils s'accordent à 82-97 %. Alpha de Krippendorff nominal, « sans objet » compris : 0,84 à 0,87 sur l'économie, 0,79 sur la société, 0,94 sur l'entrée et le séjour, 0,77 sur le degré, 0,65 à 0,76 sur les classes de revenu, 0,60 sur les alliances (c'est la condition qui divise : 0,88 une fois le bloc ouvert).
- *Biais de l'arbitre* : en économie, il déplace les notes de +0,3 point en moyenne par rapport à la moyenne des deux lecteurs (2 923 mesures), et de moins de 3 points pour chaque candidat. En société, +2,4 points, et de −7 à +7 selon le candidat, sur peu de mesures (17 à 86). L'ordre A/B est déjà tiré par mesure.
- *Philippe et Attal plus « ordre » que Retailleau* : ses chiffres viennent de q1. Recalcul approché en q2 : Philippe +48, Retailleau +39, Attal +34, Le Pen +28. Sa formule (0,4 × autorité + 0,6 × libertés) donne Philippe +37 et Retailleau +39, parce que 21 des 54 mesures de Philippe sont purement pénales. Elle ne doit pas être réglée sur Chapel Hill, notre seul contrôle extérieur.

**Faux** : le JSON du site serait cassé (le fichier en ligne est valide : 13 048 propositions, 29 millions de caractères ; Gemini s'arrête vers le milieu). Axes territoire, numérique, sobriété : examinés et écartés dans la v8.

**Seule idée d'axe neuve** : droits universels ou soumis à une contrepartie (travail, comportement). `droits_statut` ne voit que le statut. À compter avant d'ajouter une question ; il reste une place sur 48.

### La relecture humaine et la v8

- **Les questions posées sont celles de la v8** depuis le 2 décembre, sur les deux pages (28 questions). Copie locale du 9 décembre : 33 fiches sur 120, toutes complètes en v8, dont 12 commencées en v7 ; la page en ligne a reçu des réponses depuis. Tirage par axe : à peine commencé.
- **Le bilan, lui, compare encore des réponses humaines v8 à des lectures v7** : aucun modèle n'a lu la v8. Sur `a_soc` et `inst_controle`, réécrites, un écart peut venir de la question et non du lecteur.
- **Les erreurs portent sur l'attribution, pas sur le sens.** Questions de sens que la v8 ne touche pas, lecteurs d'accord, 53 réponses : 32 justes, 19 écarts parce que le bloc est ouvert d'un côté et fermé de l'autre, 2 erreurs de sens ou de niveau. Ce sont les conditions, surtout `a_eco`, qu'il faut surveiller à l'essai v8. Provisoire.
- **Textes changés** : la réextraction du 9 décembre a modifié le titre ou le résumé de 98 des 120 fiches et de 83 des 105. L'essai v8 doit lire les fiches avec **leur texte figé** (`donnees.json` du tirage), pas celui de la base, sinon la comparaison est faussée.
- **Représentativité** : les 120 le sont (strates candidat × arbitrage, thèmes étalés, ordre mélangé). Un nouveau tirage au hasard n'apporterait rien. Il manque en revanche des cas sur ce que la v8 change : 11 fiches seulement, sur 225, touchent le budget des ménages, pour 11 statuts possibles (A3) et pour départager l'arbitre ; et le tirage par axe part des blocs ouverts en v7, donc il ne voit pas ce que l'élargissement de `a_soc` (A1) fait entrer. D'où un tirage ciblé de 40 fiches, ci-dessous.

### Tirage ciblé : 40 fiches (fait le 13 décembre, 0 $)

Page privée : https://claude.ai/artifact/XPyV5uBcoeNoWZfCsJBhkE (« Relecture, troisième lot », questions v8, réponses dans la base de l'artifact). Commande : `relecture_q2_2027.py aleatoire --tirage ciblee` ([relecture_ciblee_q2_2027.py](../../relecture_ciblee_q2_2027.py)), graine 20271213, dossier `runs/relecture_q2_2027/ciblee/`.

- **Ménages, 30** : 8 aides selon le statut lues sans effet ; 22 mesures qui touchent un budget, 2 par statut de A3, l'une aux revenus disputés, l'autre non (indépendants : 2 disputées, faute d'autre cas).
- **Société, 10** : mesures hors de l'axe en v7, sur ce que A1 nomme : 4 police (unités, armes, contrôle), 2 peines, 4 vie en ligne.
- 18 candidats, 1 à 3 fiches chacun. 394 mesures déjà dans un lot de relecture ou un étalon sont exclues.
- **Non représentatif** : il départage des lectures, il ne donne aucun taux d'ensemble et n'entre pas dans le bilan public.
- Statut et sujet sont approchés par mots-clés, pour répartir les fiches seulement. Les mots-clés de la société ont été resserrés deux fois avant toute relecture : le premier tirage ramenait surtout des effectifs et des constructions de prisons. Les 30 fiches des ménages n'ont pas changé.
- Les lectures v7 des deux modèles manquent pour 32 fiches sur 40, dont le texte a changé le 9 décembre. Ce n'est pas gênant : ces fiches attendent les lectures v8, faites sur le texte figé de `donnees.json`.

**Défaut trouvé en chemin, corrigé** : `test_safety_stop` (`tests/test_chaine_2027.py`) lisait le vrai `.env` et lançait un vrai arbitrage de rapprochement, environ 0,0009 $ à chaque passage de la suite (0,0018 $ le 13 décembre), et échouait sans clé. L'arbitrage et le `.env` y sont maintenant simulés.

Vérifié : tous les tests passent, sans clé ni appel. La base et l'export ne sont pas recalculés : les corrections y entreront au prochain `mise-a-jour` (gratuit). Scripts hors dépôt (dossier temporaire de la session).

## Retour de Gemini sur la spec v8 (13 décembre, 0 $)

Même conversation, après lecture de la [spec v8](../spec_q2_v8_2027.md). Vérifié en lecture seule sur les 12 467 mesures notées avant la réextraction, et sur 33 fiches relues. Les volumes par sujet sont des comptages par mots-clés.

**Retenu et inscrit dans la spec.**
- **L'axe écologie mélange des politiques opposées** (sortie du nucléaire +66, construction d'EPR +48) : nouvelle question `ecolo_voie` (A10), qui prend la 48e et dernière place.
- **Des zéros sans direction** tirent vers le centre, surtout en défense (72 notes sur 293) : variante C12, à décider après la renotation. Les alliances gardent leur zéro : « équilibre » y est une vraie position.
- **Deux textes ambigus**, précisés dans `donnees/questions_q2_v8_2027.json` : les armes de la police (A1), les règles qui protègent les mineurs en ligne (A4).
- **Domaines non arbitrés** : utilisables dans un axe seulement si le résultat tient avec chacun des deux lecteurs.

**Écarté, chiffres à l'appui.**
- Changer le seuil de 0,5 : `a_eco` juste 21 à 26 fois sur 33, de 0,2 à 0,7.
- Séparer les petites entreprises : 47 mesures, 0,9 point au plus sur un centre.
- Droits avec contrepartie : 47 mesures au plus. Multilatéralisme : 137, dont 114 chez Roussel, Mélenchon et Tondelier. Axe territoire : environ 140. Femmes et hommes : 195, mais presque toutes dans le même sens.
- « Double compte » de la portée (A7) : faux, la plus grande des deux tailles est prise.

**Trouvé en vérifiant.**
- Aucun étalon v8 ne couvrait A1 à A6. 62 mesures ajoutées à `donnees/etalons_q2_v8_2027.json` (88 réponses, champ `a_valider`), sur la page privée [Étalons q2 v8](https://claude.ai/artifact/7XDMUJJpwRHfuJ5GffZR74) ; les 73 fiches validées y gardent leurs textes et leurs réponses. `etalons-v8` conserve désormais les fiches déjà préparées.
- **Fiches de relecture touchées par les deux textes** : aucune réponse déjà donnée n'est à reprendre. Une fiche à venir l'est : « Limitation de la durée d'utilisation pour les mineurs » (tirage par axe), qui va en « protection ». Les trois pages de relecture (au hasard, par axe, ciblée) ont été refaites avec les nouveaux textes et republiées le 13 décembre : mêmes fiches, mêmes textes de fiche, réponses gardées (51 et 1 ; aucune encore sur la page ciblée).
- **Trou dans A4, signalé par deux commentaires de relecture** (m-roussel-0639 et m-tondelier-1902) : `a_soc` cite les discriminations, mais aucune option de `soc_domaine` ne les accueillait. Domaine `egalite_discriminations` ajouté le jour même, sur décision de l'utilisateur, avec quatre étalons dont un piège (« Fin du contrôle au faciès » reste avec la police). **Ces deux fiches sont à reprendre** (« Modifier ») : la page les compte comme faites, puisqu'elles ont une réponse.
- Une partie des écarts d'attribution peut venir de la saisie (« Interdiction du voile à l'université » cochée « économie ») : à revoir une fois les 120 fiches finies, avant de retoucher une condition.

### Dernière relecture de Gemini (13 décembre, 0 $)

Gemini a relu la spec et les questions du jour : il valide A1, A4 et A10, avec une correction.
- **Retenu** : l'option `equipements` ne décrivait que le sens positif, alors que `renouvelables` et `regles_sobriete` disent les deux. « … ou au contraire réduire ou supprimer ces aides » est ajouté, et la même précision à `nature_agriculture`. Effet attendu petit : sur 105 mesures « allège », 8 parlent d'équipements dans leur titre, dont la plupart lèvent une règle.
- **Étalons** : presque aucun n'allait dans le sens « allège » en écologie. Trois ajoutés (photovoltaïque, néonicotinoïdes, CEE sur l'électricité).
- **Nucléaire** : ses deux options ne se croisent jamais avec `env_sens`, précisé dans la spec.
- **Limite** : `ecolo_voie` n'est pas posée sur les pages de relecture humaine ; seuls les étalons la jugent.

## Analyse de ChatGPT sur la v8 (13 décembre, 0 $)

Faite sur l'état à 59 étalons, avant le dernier commit. Vérifiée en lecture seule sur la spec, le code et la base d'avant la réextraction. Elle recoupe surtout la partie C de la spec ; aucune question n'est changée.

**Retenu.**
- **Plusieurs lectures humaines de la même fiche.** Sur 51 fiches relues au hasard, aucune n'en avait deux : un écart avec un modèle pouvait être une erreur du modèle ou une question ambiguë. Page de double lecture préparée, ci-dessous.
- **Deux positions à l'affichage**, toutes les mesures et dispositifs seuls (spec, C1), et **signes de confiance** près de la position (C14). Après la renotation, sans lecture.

**Déjà prévu** : domaines des axes larges (A2, A4, A5, A10), degré compté deux fois (C2), plafond de l'économie (C3), zéros (C12), oublis mesurés par le tirage au hasard. Les taux d'erreur qu'il cite viennent d'un consensus de trois modèles, pas d'une relecture humaine.

**Écarté, chiffres à l'appui.**
- Axe sur le pouvoir des salariés : environ 57 titres par mots-clés, 39 déjà notés en économie (« Règles et propriété »), les autres presque tous hors sujet.
- Grille cumulable des bénéficiaires : les 48 places sont prises, et l'effet sur les revenus est déjà parmi les réponses les moins fiables.
- Immigration plus fine : l'entrée et le séjour (`ouv_sens`) sont déjà séparés de l'accès aux droits (`droits_statut`).

### Analyse de Fable sur la v8 (13 décembre, 0 $)

Deux passes (dépôt et site, puis spec et suivi complets), suivies d'une relecture critique par Fable de ses propres recommandations. Vérifiée en lecture seule. Aucune question changée, aucun axe ajouté.

**Sa priorité n° 1, tester l'arbitre, est trop forte.** Le chiffre cité (22 sur 48) ne porte que sur les revenus de 15 mesures choisies parce qu'elles étaient disputées. Sur les 51 fiches au hasard déjà relues, toutes questions confondues (bilan provisoire, humain en v8 contre lecteurs en v7, un relecteur par fiche) :

| Les deux lecteurs | Réponses | Publiée juste | drex-max | pplx-decider |
|---|---|---|---|---|
| en désaccord | 37 | 22 | 14 | 18 |
| d'accord | 740 | 637 | 638 | 638 |

103 des 118 erreurs sont sur des réponses où les lecteurs sont d'accord, dont 74 d'attribution (bloc ou question ouverte d'un seul côté) : la relecture humaine et le texte des conditions comptent plus que l'arbitre.

**Retenu.**
- L'essai v8 compare l'arbitre à chaque lecteur, famille par famille (spec, partie E).
- L'économie en trois parties sur la fiche d'un candidat : C15, à l'affichage, sans lecture nouvelle.
- **Contradiction dans `a_eco`** : son « oui » cite le nombre d'agents publics, son « non » la sécurité, la justice et la défense. Sur 14 recrutements de policiers, de douaniers, de magistrats ou de surveillants (mots-clés, puis tri à la main), 12 n'ont pas de note en économie ; deux mesures presque identiques de Tondelier sur la justice sont traitées différemment. Limite ajoutée à Coulisses. Le texte n'est pas touché : les fiches de relecture posent déjà cette question ; à reprendre avec les autres écarts de `a_eco`, une fois les 120 fiches finies.

**Déjà prévu ou fait** : accord entre humains (30 fiches pour les volontaires ; en ajouter selon leur résultat), incertitude affichée (C14), commerce, collectivités, nucléaire et déclarations (C8, C9, C13, C1), société par domaine (C7), test d'attribution fictive (à décider plus tard). Le second lecteur ne voit pas la réponse du premier.

**Écarté.**
- Pondérer les classes de revenu par leur part de la population : 1 091 mesures, 6 changent de signe, 3 points au plus sur la moyenne d'un candidat.
- Axes commerce et géopolitique, les deux que Fable garde : décrits par A5, trop peu de mesures pour un axe.
- Solde budgétaire par programme : il pénaliserait les programmes chiffrés, et nos coûts sont des ordres de grandeur.

### Double lecture : 30 fiches (13 décembre, 0 $)

Page privée : https://claude.ai/artifact/AkjcU4q7ZSP9J3sqiF3ZgV (« Relecture, seconde lecture »). Commande : `relecture_q2_2027.py aleatoire --tirage double` ([relecture_double_q2_2027.py](../../relecture_double_q2_2027.py)), graine 20271214, dossier `runs/relecture_q2_2027/double/`.

- **Vivier, 39 fiches** : celles que le premier relecteur a relues seul. Écartées : 8 d'un autre relecteur, 2 sans identifiant, et les 2 à reprendre (discriminations). 30 tirées au hasard.
- Mêmes textes et mêmes questions v8 que la page au hasard ; ni les réponses du premier relecteur ni celles des modèles n'y sont, et la page le dit. Les premières lectures sont figées dans `premieres_lectures.json`.
- Les réponses n'entrent pas dans le bilan du tirage au hasard.
- **Limites** : 30 fiches donnent un ordre de grandeur, pas un taux par question : 18 touchent l'économie, 4 au plus chaque autre bloc. Le second relecteur a déjà travaillé sur la page au hasard, où les fiches faites restent visibles : il a pu en voir.
- **Plusieurs volontaires** (adapté le jour même) : chaque personne relit les 30 fiches de son côté, ses réponses rangées à part (`lectures/<id>/fiches`). Les autres volontaires ne peuvent pas les lire, la page l'explique. Essayé avec plusieurs lecteurs simulés, et les droits vérifiés sur la base en ligne.
- **Accès** : une personne extérieure n'enregistre en ligne que si elle est invitée comme éditrice, et elle peut alors modifier la page. Pour des inconnus, préférer l'accès en lecture seule : les réponses restent dans leur navigateur et se téléchargent à la fin, à envoyer à la main.
- Reste à écrire, une fois la page remplie : le calcul de l'accord entre les personnes.

### Les 30 fiches sur le site, sans compte (13 décembre, 0 $)

La page claude.ai demande un compte, et une personne extérieure n'y enregistre ses réponses que si elle peut aussi modifier la page. Les fiches sont donc prêtes à être servies par atlasdesprogrammes.fr, à `/relecture` ([relecture_site_2027.py](../../relecture_site_2027.py)), avec un lien personnel par volontaire (40 créés). La page claude.ai reste comme secours.

- Le lien porte un jeton de 128 bits dans le fragment de l'adresse ; le serveur n'en a que l'empreinte. Sans lien valide, aucune fiche n'est donnée.
- Les fiches sont renommées `f01` à `f30` : l'identifiant d'une mesure contient le nom du candidat.
- Un fichier de réponses par volontaire, la dernière réponse à une fiche l'emporte. Une coupure de réseau garde la réponse dans le navigateur, puis la renvoie.
- Contrôles : tests automatiques, et le paquet de mise en ligne essayé dans Edge avec plusieurs volontaires simulés (séparation, reprise sur un autre appareil, coupure, modification, 30 fiches jusqu'au bout, mobile, aucun appel extérieur).
- **En ligne le 13 décembre** sur https://atlasdesprogrammes.fr/relecture. Essai réel avec le lien `v40` : enregistrement, reprise dans un autre navigateur, retour sur le PC par `synchroniser.ps1` ; réponse d'essai effacée.
- **La carte et l'export en ligne n'ont pas été remplacés** (export du 30 novembre, 13 048 propositions ; seule la phrase sur les volontaires a été ajoutée aux mentions légales). L'export du PC (9 décembre, 14 273 propositions) contient 1 225 propositions sans aucune note, dont toutes celles d'Asselineau, Markovic et Rohou, et les taux provisoires de la relecture (`meta.relecture_aleatoire`, 5 fiches). Un `publier.ps1` ordinaire les mettrait en ligne : annoter, puis refaire l'export avant.
- Pas encore fait : l'essai avec une vraie personne, et le calcul de l'accord entre lecteurs.
