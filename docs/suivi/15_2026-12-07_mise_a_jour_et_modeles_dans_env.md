# Suivi : mise à jour du 2026-12-07, incident d'extraction et modèles dans le .env

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [14](14_2026-11-28_relecture_aleatoire_et_llm.md). Suivant : [16](16_2026-12-18_trois_affichages.md). Écrit pendant que la relecture humaine (tirage au hasard et tirage par axe) se poursuit : rien n'a été intégré à la base ni noté.

## Mise à jour demandée le 2026-12-07 (gratuite)

- **Candidats** : `registre plan --pull`, amont mis à jour (`f850bf6` → `c815dc3`). Aucun nouveau candidat ; 20 au registre (18 déclarés, 1 probable, 1 retiré : Ruffin). Trois écarts avec l'amont, **non appliqués** : date de publication du programme de Philippe (2026-11-18) ; deux cahiers de campagne de Ruffin (n° 10 « souverainetés numériques » et n° 11 « jeunesses »), candidat retiré.
- **Veille** (`veille relever`) : 31 flux relevés, 2 en erreur (Kazib : 403 sur le flux de Révolution permanente ; Roussel : `sitemap_index.xml` en 404). 267 nouveautés, 305 éléments en attente de tri au total, **aucun trié ni devenu source**. `veille decouvrir` propose 6 flux, non écrits : deux sitemaps pour Arthaud, deux flux RSS pour Philippe, un RSS et un sitemap pour Roussel (le sitemap de Roussel est `sitemap.xml`, pas `sitemap_index.xml`).
  - À regarder dans la file : environ 80 pages `programme/mesures/…` d'Attal ; plans thématiques de Mélenchon (féminisme, mer, eau, handicap, accords de coalition) ; Tondelier : carnet de doctrine « État de droit », livret « État providence », avant-propos du projet 2027, accord de coalition v2, projet de protocole LFI–Écologistes ; Philippe : page Santé ; Dupont-Aignan : « 25 mesures pour redonner vie à nos communes » et projet économique.
- **Collecte** (`mise-a-jour --complet` sans `--max-cost`) : 239 documents, 0 nouveau, 0 modifié, 1 indisponible (non identifié par le journal), 57 pages liées par les parcours (0 nouvelle). Sauvegarde vérifiée sur E: et sur le OneDrive.
- **Lecture q2** : plan seulement (10 990 mesures ; lecteurs environ 9,2 $, arbitre 11,5 $ en batch ou 23 $ en direct). 114 mesures ont toutes leurs lectures en cache, appliquées au prochain run payant. Rien lancé.
- **Extraction restante** : 67 morceaux à extraire par Haiku, environ 0,27 $ (Dupont-Aignan 22, Branco 15, Lisnard 13, Kazib 6, Villepin 5, Attal 2, Glucksmann 2, Arthaud 1, Zemmour 1).

## Incident : extraction lancée par Terra, 1,47 $ au lieu de 0,50 $

- **Ce qui a été fait** : après l'accord de l'utilisateur (plafond 0,50 $), l'extraction a été lancée par `update_corpus_2027.py --no-pull --max-cost 0.5` **seul**, au lieu de la chaîne. Cet outil prend son modèle dans `OPENROUTER_WEB_MODEL` du `.env` (`openai/gpt-6.1-terra`) ; la chaîne, elle, fige le modèle du corpus (`claude-haiku-5.5`) par `--modele-extraction` ou `chaine_2027.modele_du_corpus`.
- **Pourquoi c'est coûteux** : le cache d'extraction dépend du modèle. Terra a donc retraité des documents que Haiku avait déjà extraits, par ordre alphabétique (Arthaud, Attal, Branco, Cazeneuve). Appels directs un par morceau sur `https://openrouter.ai/api/v1/chat/completions` (ni batch OpenRouter, ni cheaperinference), température 0, jusqu'à 32 768 tokens de sortie, environ 0,017 $ l'appel.
- **Plafond** : `update_corpus_2027.py` convertit le plafond en nombre d'appels à 0,004 $ (`--cost-per-call`), soit 125 appels pour 0,50 $ ; le coût réel n'est relu qu'à la fin d'un essai. 84 requêtes (298 213 jetons d'entrée, 220 467 de sortie) avaient coûté **1,4748 $** quand le run a été arrêté à la main, au milieu du document de Cazeneuve (6 morceaux sur 14). Journal : `logs/llm_20261207T203136Z_2d54502e.jsonl`. La dépense n'est pas dans `donnees/budget_2027.json` (celui-ci ne compte que les runs de la chaîne).
- **Effet** : le manifeste attribuait 23 documents à Terra : 20 qui étaient complets avec Haiku (Arthaud, Attal, Cazeneuve) et 3 jamais extraits (dont `ruches.org/le-projet`, Branco, 15 morceaux). Cazeneuve tombait de 139 à 67 propositions dans l'export (6 morceaux sur 14), Branco passait à 989 (66 par morceau, alerte de densité), Attal de 763 à 825, Arthaud de 53 à 64. Les empreintes de contenu, de texte et de rattachement des documents n'avaient pas changé : aucun document n'était modifié.
- **Arrêt de sécurité** de la chaîne : 3 documents « nouveaux ou modifiés », 1 185 propositions à rapprocher (seuil de 300). Pas de `--forcer` : rien n'a été intégré, la base est intacte.
- **Réparation** (accord de l'utilisateur) : sauvegarde du manifeste actuel dans `corpus_programmes/manifest.avant_reparation_2026-12-07.json`, puis, pour les 20 documents Haiku → Terra, remise de l'entrée `extraction` du manifeste de la sauvegarde de 21 h 21 (`E:\Sauvegardes\boussole\boussole_sauvegarde_20261207_212102.zip`, antérieure au run). Les extractions de Terra restent en cache (rien supprimé). Reste 3 documents extraits par Terra pour la première fois : à garder ou à refaire par Haiku (environ 0,06 $ pour Branco), à décider.

## Vérification après réparation (2026-12-07, soir)

- Chaîne gratuite relancée (`--force-verrou mise-a-jour --complet --sans-sauvegarde`) : Cazeneuve revient à 14 morceaux et 216 propositions dans l'export ; export à 14 056 propositions ; le manifeste donne 212 documents extraits par Haiku, 3 par Terra.
- **L'arrêt de sécurité reste** (1 185 propositions, 3 documents), et ces 3 documents sont de **vrais changements de source** : leur texte (`text_hash`) diffère de celui de la dernière intégration. Ce sont les trois que Terra avait extraits pour la première fois : page logement d'Arthaud (7 propositions), `attalpresident.fr/programme` (189), `ruches.org/le-projet` de Branco (989). Ils faisaient partie des 67 morceaux à extraire par Haiku (18 morceaux : Branco 15, Attal 2, Arthaud 1).
- **Pré-tri du rapprochement, gratuit** (`integrer --input <les 3 documents> --plan`, rien écrit) : sur 1 185 propositions, **1 130 retrouvent une mesure existante** (« même »), 32 sont déjà connues, **8 nouvelles**, **15 à arbitrer** (0,007 $ avec Terra). L'arrêt de sécurité compte les propositions des documents changés, pas les mesures nouvelles : ici il vient surtout de la taille de la page de Branco. La densité de Branco (66 par morceau) n'ajoute donc presque rien à la base.
- La chaîne sans `--max-cost` **n'intègre rien** : elle passe `plan=True` au rapprochement et ne note pas `documents_integres`. Pour intégrer, il faut un plafond (`--max-cost`) et `--forcer`. Avec un plafond, la chaîne extrait d'abord les 67 morceaux (Haiku, environ 0,27 $) avant d'intégrer ; `--sans-annotation` évite la lecture q2.

## Modèles dans le .env : mise en œuvre (2026-12-07)

- **Nouveau module** [modeles_2027.py](../../modeles_2027.py) : sept rôles lus dans l'environnement chargé depuis le `.env` (`BOUSSOLE_MODELE_EXTRACTION`, `BOUSSOLE_MODELE_NOTATION`, `BOUSSOLE_EFFORT_NOTATION`, puis ceux de la lecture q2 ci-dessous), documentés dans `.env.example` ; ajoutés à la liste des variables permises de `load_env_file`. Valeurs vides = non définies.
  - **Extraction** : pas de valeur par défaut dans le code. Ordre : essai en ligne de commande, puis `.env`, puis modèle du corpus existant. `OPENROUTER_WEB_MODEL` (recherche web) n'est **plus** un repli : c'est lui qui avait fait extraire par Terra.
  - **Notation** (arbitrage du rapprochement, q1, compléments) : défaut du code = GPT-6.1 Terra, effort low, comme avant. La chaîne ne porte plus de constantes `MODELE` et `EFFORT`.
  - **Lecture q2 et deux fournisseurs** (ajouté le même soir, à la remarque de l'utilisateur : cheaperinference sert aux lecteurs, notamment pour la renotation v8 à venir, OpenRouter au reste) : `BOUSSOLE_MODELE_LECTEUR1`, `BOUSSOLE_MODELE_LECTEUR2`, `BOUSSOLE_MODELE_ARBITRE`, `BOUSSOLE_EFFORT_ARBITRE`, avec pour défauts les anciennes constantes de `lecture_q2_2027.py` (drex-max, pplx-decider-v1.2, Terra low : clés de cache inchangées).
    - Le fournisseur se reconnaît au nom du modèle, convention déjà en place dans `decisions_2027.py` : `fournisseur/modèle` = OpenRouter (`OPENROUTER_API_KEY`), `ci/<modèle>` = cheaperinference (`CHEAPER_API_KEY`), par exemple `ci/drex-max-v1.1` et `ci/pplx-decider-v1.2`.
    - Seuls les lecteurs (modèles de décision) peuvent être `ci/` ; extraction, notation et arbitre sont des appels de chat OpenRouter (batch de l'arbitre compris) et un `ci/` y est refusé avec un message.
    - **Correction de la lecture de production** : `boussole_2027.py annoter --q2` utilisait la clé OpenRouter pour tous les appels, donc un lecteur `ci/` aurait échoué. Chaque lecteur prend maintenant la clé de son fournisseur (`modeles_2027.cle`, erreur nette avant tout appel si elle manque), l'arbitre celle d'OpenRouter, et le journal masque toutes les clés utilisées. Seul l'essai comparatif (`essai_q2_2027.py`) gérait déjà les deux clés.
    - Le nom du modèle, préfixe compris, entre dans les clés de cache : passer un lecteur chez cheaperinference relit tout (plan gratuit d'abord). Les coûts estimés viennent de `COUT_PAR_MODELE` (bornes de l'essai du 2026-11-26) ; un modèle inconnu prend la borne la plus haute des lecteurs.
    - Pour la v8 : les lecteurs chez cheaperinference coûteraient environ 5,5 $ au lieu de 10,6 $ mais lisent autrement ([11](11_2026-11-22_audits_externes.md)) ; le choix reste à départager sur des réponses humaines, il se fera en changeant deux lignes du `.env`.
    - La commande `modeles` indique pour chaque rôle le fournisseur et si sa clé est présente ou absente (jamais la clé).
- **Sous-commandes `extract` et `ocr` de `programme_corpus_2027.py`** : même défaut corrigé (elles repliaient aussi sur `OPENROUTER_WEB_MODEL`), même garde-fou, option `--changer-modele`.
- **Garde-fou** (`verifier_extraction`, appelé par `update_corpus_2027.run`, donc aussi par la chaîne) : un modèle d'extraction différent de celui du corpus est refusé, sauf `--changer-modele` (outil seul) ou `--modele-extraction` (chaîne). Il se déclenche avant toute collecte.
- **Essais ponctuels** : `--modele`, `--effort` (`integrer`, `annoter`), `--model` (`update_corpus_2027.py`), `--modele-extraction` restent possibles ; tout écart avec le `.env` est signalé (« ATTENTION : … impose en ligne de commande »). Ces options n'ont plus de défaut propre : le défaut est le `.env`.
- **Commande `boussole_2027.py modeles`** : modèle de chaque rôle, fournisseur, état de la clé et origine (variable du `.env`, défaut du code, modèle du corpus), modèles réellement présents dans le manifeste. À lancer avant un run payant.
- **Plafond d'`update_corpus_2027.py`** : toujours un nombre d'appels à `--cost-per-call` (0,004 $) ; le coût réel n'est relu qu'à la fin d'un essai. Il affiche maintenant « ATTENTION : budget dépassé » quand le coût réel dépasse le plafond. Pour un plafond fiable, passer par la chaîne.
- Tests : [tests/test_modeles_2027.py](../../tests/test_modeles_2027.py) (valeurs, écarts, priorités, `OPENROUTER_WEB_MODEL` pas un repli, garde-fou, fournisseurs, clés, tableau) ; suite complète : 416 tests, OK. Pas d'appel réel : les chemins `ci/` de la lecture de production ne sont vérifiés que par ces tests unitaires, pas par un appel à cheaperinference.
- **À faire par l'utilisateur** : ajouter au `.env` `BOUSSOLE_MODELE_EXTRACTION=anthropic/claude-haiku-5.5` (le `.env` n'est jamais lu ni modifié par Claude) ; sans elle, la chaîne garde le modèle du corpus et le dit.

## Pièges rencontrés pendant le run

- `Select-Object -First N` sur la sortie de la chaîne coupe le tube et **tue le processus** (code 255), en laissant `.boussole_chaine.lock`. Écrire la sortie dans un fichier (`*> logs\…log`) et le lire après.
- Verrou périmé : vérifier qu'aucun `boussole_2027.py` ne tourne, puis `--force-verrou`. C'est une option **globale**, placée avant la sous-commande : `boussole_2027.py --force-verrou mise-a-jour --complet`.
- Une chaîne complète (collecte de 239 documents, relecture locale, export, sauvegarde) dure plus de dix minutes : la lancer en arrière-plan.

## Décision : les modèles se fixent dans le .env, pas en ligne de commande (2026-12-07)

L'incident vient d'un modèle choisi par un défaut de l'outil que l'on avait oublié. Décision de l'utilisateur : la chaîne normale ne doit dépendre d'aucun paramètre de ligne de commande pour ses modèles, mais de variables du `.env` ; les paramètres ne servent qu'à un essai ponctuel. Mise en œuvre : voir « Modèles dans le .env » plus bas.

## Autres déclarés : recherche de programmes du 2026-12-08 (gratuite, web seulement)

Décision de l'utilisateur de ne lancer aucune notation avant la fin de la relecture humaine. Question posée : Asselineau et les autres déclarés ont-ils publié un programme ?

- **Asselineau** : toujours non. `upr.fr/notre-programme` (relu le 2026-12-08) annonce « sera publié prochainement » ; seuls les programmes de 2012, 2017 et 2022 sont en ligne. Les « 136 » ou « 173 mesures » des agrégateurs sont des compilations tierces, hors règle d'inclusion.
- **Autres** : aucun programme écrit pour 2027 trouvé. Riner (candidat le 2026-11-09) : pistes dans la presse, programme « prêt » mais à détailler plus tard. Batho : un agrégateur annonce 42 mesures et un programme officiel en lien, **document non retrouvé, à vérifier sur le site du parti** (seule piste réelle). Polony, Platret, Becht, Markovic : rien de primaire. Non recherchés cette fois : Durif, Labib, Lalanne, Mathieu, Mikolajczak, Mlekuz.
- **Bouamrane retire sa candidature le 2026-12-03** et soutient Glucksmann (Public Sénat, LCP) : inscrit dans `meta.other_declared` (`retrait` : date, source, soutien).
- **Registre complété** : sept noms listés par franceinfo (« 37 candidats au 2026-12-03 ») et absents du registre, ajoutés aux autres déclarés avec `resultat: "non_recherche"` : Billetdoux, Chevé, Collovati, Lassalle (Wikipedia le range parmi les pressentis), Legendre, Rohou (aussi déclaré sur Wikipedia, septembre 2026), Tinland. Il y a maintenant 21 autres déclarés. Source ajoutée à `inclusion_sources`. Opération `autres_declares_maj` au journal du registre.
- **Contrôle de complétude** (Wikipédia, modifiée le 2026-12-08, et franceinfo) : les 20 fiches et les 14 autres déclarés du registre figurent dans l'une des deux listes, à Branco et Egger près (franceinfo seulement) ; aucun nom des listes ne manquait au registre en dehors des sept ci-dessus. Pas d'autre source consultée : Wikipédia et franceinfo ne sont pas officiels, la liste officielle viendra du Conseil constitutionnel après les parrainages.
- **Deuxième passe (même jour)** : recherche web des 13 autres (6 non revérifiés et 7 nouveaux). Aucun programme écrit pour 2027 ; les 21 autres déclarés ont maintenant `verifie_le: 2026-12-08`, `resultat: aucun`, une note (opération `autres_declares_recherche`). Billetdoux, Chevé, Collovati, Legendre, Tinland : aucune trace hors de la liste franceinfo (des noms à surveiller, pas à croire). Pistes à ouvrir à la main : **Rohou** (le Mouvement écologiste indépendant l'a présenté le 2026-09-11 ; RCF décrit un programme en dix points dont le texte n'est pas donné) et **Batho** (document officiel annoncé par un agrégateur). Lassalle : candidature non confirmée (financement participatif, décision à l'automne). Mathieu dit avoir un programme ouvert à tous, non trouvé. Les recherches web utilisées sont celles de l'assistant (résultats souvent issus de sites d'analyse génériques) : « aucun » veut dire « non trouvé », pas « inexistant ».
- **Pistes ouvertes (même jour)** : deux programmes partiels existent. **Batho** : `delphinebatho.fr/priorites/`, « Programme présidentiel 2027 », « Premières propositions », 4 axes, 24 propositions numérotées (Votons en annonce 25), page web sans date. **Rohou** : `les-ecologistes-mei.org/projet-politique-du-mei-pour-2027/`, projet du mouvement intitulé pour 2027, 10 chapitres, 39 propositions annoncées (59 priorités comptées), de nouvelles propositions annoncées au fil de la campagne. Notés dans le registre (`resultat: programme_partiel`) **sans fiche candidat** : la règle d'inclusion demande « un programme écrit pour cette élection » et dit que les entretiens seuls ne suffisent pas, elle ne tranche pas les programmes partiels ni le projet d'un mouvement. Décision à prendre ; un ajout passerait par `registre ajouter FICHES.json` (id, couleur à choisir sans confusion avec les 20 existantes), l'extraction restant payante au run plafonné suivant.
- **À surveiller** : vote interne des Écologistes du 10 au 13 décembre 2026 sur le retrait de Tondelier au profit d'un accord avec LFI (annoncé le 2026-11-30, selon Wikipédia) ; Cazeneuve classé « pressenti » par Wikipédia mais déclaré dans le registre (Le Monde, 2026-07-16) ; Bertrand absent de la liste franceinfo mais « déclaré » sur Wikipédia ; Ruffin retiré le 2026-11-21 (franceinfo l'affiche aussi retiré). Les retirés sans fiche (Autain, Lucas-Lundy, Massard, Faure, Guedj, Maurel, Royal) ne sont pas dans le registre : la règle ne les liste que s'ils avaient une fiche.
- Le test `test_free_update_job_applies_decisions` du tableau de bord a échoué une fois dans la suite complète (HTTP 400 sur `/api/job`) et passe seul (11 tests) : aléa de temporisation, à surveiller.

## Règle d'inclusion large, quatre candidats ajoutés et importance (2026-12-08)

**Constat d'intégrité** : les fiches du registre n'avaient pas toutes un programme écrit pour 2027. Écarts les plus nets : Bertrand sans programme (fiche sans mesures) ; Le Pen dont 95 propositions viennent du programme des législatives 2024 et 78 des européennes 2024 (522 au total) ; Glucksmann dont 354 sur 409 viennent d'« Acte I » (projet de Place publique, juin 2025). Partiels : Cazeneuve (lettre), Dupont-Aignan (programme en partie de 2024), Retailleau (livrets), Roussel (congrès), Lisnard, Zemmour (tract).

**Décision de l'utilisateur** : règle large, donc inclure aussi les candidats qui ont un programme détaillé d'une élection précédente ; les déclarations de presse sont acceptées mais à préciser (type de source) et à équilibrer dans l'importance ; l'importance doit aussi tenir compte d'un titre de section du genre « mes priorités », « mes chantiers prioritaires ».

- **Règle** : `meta.inclusion_rule` réécrite (opération `regle_inclusion`, ancien texte conservé au journal du registre). Programme partiel, projet de mouvement, programme d'une élection précédente (`program.status: ancien`, daté, à remplacer), déclarations de presse typées. Un candidat seulement pressenti n'est pas listé.
- **Fiches ajoutées** (`registre ajouter`, `runs/fiches_ajout_2026-12-08.json`, aucun appel payant ; 24 fiches, 17 autres déclarés) :
  - **Batho** : `delphinebatho.fr/priorites/`, programme présidentiel 2027 partiel (24 propositions), parcours de 2 clics sous `/priorites/` (30 pages au plus).
  - **Rohou** : projet du MEI pour 2027 (39 propositions annoncées).
  - **Asselineau** : programme **de 2022**, 28 sections (`upr.fr/notre-programme/programme-2022`) ; upr.fr annonce toujours celui de 2027 pour « prochainement ».
  - **Markovic** : programme national du Parti animaliste **de 2022**, environ 150 propositions (page `programme-legislatives`, PDF non collecté) ; son programme européen 2024 n'est pas retenu.
  - **Lassalle non ajouté** : aucune candidature 2027 annoncée (Wikipédia le range parmi les pressentis) ; son seul programme en ligne est un PDF de 12 pages de 2022.
  - Couleurs choisies par recherche de l'écart minimal (OKLab) avec les 20 existantes, clair et sombre : écart d'au moins 0,089 avec n'importe quelle autre (le plus petit écart du registre reste 0,074 clair et 0,063 sombre, entre deux candidats existants).
  - L'extraction reste à payer au run plafonné suivant (après la relecture) ; rien n'a été collecté ni extrait.
- **Code** : `programme_corpus_2027.inventory` lit `program.parcours` d'une fiche pour sa page principale (jusque-là seulement sur un lien thématique), test ajouté.
- **Importance** (`base_2027.importance_structurelle`, hypothèses à valider) : `+15` (plafond 100) si une preuve de programme est sous un titre de mise en avant (`TITRE_MIS_EN_AVANT` : priorités sauf « priorité nationale », chantiers prioritaires/capitaux, mesure ou proposition phare/clé, engagements, l'essentiel, résumé, synthèse, ce que je ferai, premières mesures, 100 premiers jours ; ni introduction ni sommaire). Une preuve de type entretien, discours, communiqué, tribune ou vidéo : position neutre (0,5), pas de bonus de titre, importance plafonnée à 60 si aucune preuve de programme n'appuie la mesure. Page Méthode de la constellation mise à jour, tests ajoutés (`test_base_2027.py`).
- **Effet mesuré sur la base actuelle (simulation, rien n'est recalculé)** : 1 045 mesures sur 13 220 changeraient, dont 998 chez Mélenchon à cause de ses encadrés « Mesure clé » (liste de mesures phares qu'il met lui-même en avant, 63 % de ses mesures), les autres chez Villepin (14), Philippe (13), Dupont-Aignan (9), Lisnard (8), Glucksmann (3). Peu d'effet ailleurs : le titre lu est le plus proche de la proposition (une sous-rubrique cache « Mes priorités »), et les PDF n'ont aucun titre (5 188 preuves sur 13 913 en ont un). **Recalcul lancé le même jour** (`boussole_2027.py mise-a-jour`, gratuit, journal `logs/recalcul_importance_2026-12-08.log`, bilan `runs/2026-12-08_1243.md` ; copie d'avant dans `sauvegardes/avant_importance_2026-12-08/`, base et export) : 957 propositions changent d'importance dans l'export (915 Mélenchon, 14 Villepin, 12 Philippe, 7 Lisnard, 6 Dupont-Aignan, 3 Glucksmann), 949 en hausse de 15 ou 16 points. Huit baissent de 2 à 5 points (Philippe, Glucksmann) : leur première preuve était une déclaration (vidéo, tribune) et c'est maintenant la position du document de programme qui compte. Moyenne de Mélenchon 38,9 → 47,6 (quartiles 30/38/46 → 37/48/58), Villepin inchangé. Aucune étoile déplacée, aucune mesure ajoutée ni retirée. L'importance ne pèse qu'à l'intérieur d'un programme (moyennes pondérées par candidat), donc ce relèvement ne change pas la comparaison entre candidats ; il est à valider avant de relire les étoiles de Mélenchon.
- **Pas fait** : lire les titres parents ou ceux des PDF (changer les segments du corpus changerait les empreintes de texte, donc les extractions : payant) ; un marquage visible « déclaration de presse » dans la fiche de la constellation ; ajouter des déclarations de presse pour Bertrand, Le Pen, etc.

## Reste à faire

- Décider du sort des 3 documents extraits par Terra (garder, ou refaire par Haiku : 18 morceaux) et de l'intégration (8 mesures nouvelles, 15 rapprochements à arbitrer), maintenant ou après la relecture humaine.
- Extraire les 67 morceaux restants par la chaîne (Haiku, environ 0,27 $, plafond explicite), par exemple `mise-a-jour --complet --sans-annotation --max-cost 0.35 --forcer` après `modeles` et un contrôle du plan.
- Ajouter `BOUSSOLE_MODELE_EXTRACTION` au `.env` (voir ci-dessus). Reporter la dépense de 1,47 $ dans le suivi du budget si le plafond mensuel doit en tenir compte (`budget_2027.json` ne la compte pas).
- Trier la file de veille (305 éléments) dans l'onglet Sources ; décider des 6 flux proposés par `veille decouvrir` (`--ecrire`) ; décider des 3 écarts de l'amont (Ruffin est retiré).
- Lecture q2 des mesures nouvelles ou modifiées : après la relecture humaine et la décision sur la v8.

## 2026-12-13 : retrait de Marine Tondelier (0 $)

- Source : [Le Monde](https://www.lemonde.fr/politique/video/2026/12/13/presidentielle-2027-marine-tondelier-annonce-le-retrait-de-sa-candidature_6821372_823448.html). Retrait annoncé le 13 décembre, après le vote des adhérents des Écologistes : accord de coalition avec La France insoumise approuvé à 67 % (participation 75 %). Soutien inscrit : Mélenchon.
- `registre retrait tondelier --soutien melenchon` : ses flux ne sont plus relevés, ses propositions restent dans la base et consultables.
- Essai sur une copie de l'export en ligne (30 novembre, 13 048 propositions), dans Edge : absente de la carte au départ, rangée sous « Candidatures retirées » avec Ruffin, fiche « Candidature retirée le 13 décembre 2026 ; soutien : Jean-Luc Mélenchon », 17 candidats et 2 candidatures retirées, aucune erreur.
- L'export du PC prendra ce statut au prochain recalcul, après la notation en cours.

## 2026-12-13 et 14 : notation, textes mélangés par l'intégration du 9 décembre, réparation (4,65 $)

- **Première notation** : 1 426 propositions lues (lecteurs et arbitre), 2,28 $ sur un plafond de 5 $. Le contrôle de la carte a montré des notes qui parlaient d'une autre proposition.
- **Cause** : le rapprochement reconnaissait une mesure à son document, son numéro de segment et sa position, sans vérifier que le document avait été redécoupé. Le 2026-12-09, environ 560 mesures ont pris le texte d'une autre et environ 530 propositions ont été absorbées à tort.
- **Correction** (`rapprochement_2027.py`) : les positions ne comptent que pour un texte de document identique ou des citations ressemblantes ; une mesure ne prend qu'un texte par export ; un passage qui porte plusieurs mesures passe à l'arbitrage.
- **Réparation** : base refaite depuis `sauvegardes/base_2027_avant_reextraction_20261209.json` (arbitrage des paires 0,70 $) : 15 165 mesures actives, 357 rapprochements incertains non publiés. Copies d'avant dans `sauvegardes/avant_reparation_2026-12-13/`.
- **Renotation** : 983 propositions à lire, 1 339 reprises du cache sans coût ; lecteurs 1,09 $, arbitre 0,59 $ en quatre lots. Total de la réparation : 2,37 $ sur un plafond de 2,50 $. Aucune mesure active sans note.
- **Second défaut, dans l'export** : une mesure en attente de validation garde la ligne de l'export précédent ; celui-ci venait de la base abîmée, donc 269 lignes restaient fausses (dont 101 d'un tout autre sujet) malgré la base réparée, et se seraient recopiées à chaque recalcul. `base_2027._meme_mesure` n'accepte plus qu'une ligne dont le titre est celui d'une version de la mesure ; export refait à partir de celui du 2026-12-07 (`sauvegardes/avant_importance_2026-12-08/`).
- **Résultat** : 15 001 propositions (13 048 en ligne), 20 candidats et 2 retraits. Idéologie, après la correction d'Arthaud et les fusions ci-dessous : 4 points d'écart au plus avec le site. Les plus grands écarts sont sur les petits axes.
- **Reste** :
  - fiches de relecture dont le numéro désigne maintenant une autre mesure : correspondance calculée le 2026-12-15, sans modèle, dans `runs/relecture_q2_2027/correspondance_uids_2026-12-15.json` (555 fiches des six relectures, chacune retrouvée par sa citation et son titre dans la base). 460 ont le même texte, 69 la même proposition au texte réextrait, 13 un texte actuel qui ne garde qu'une partie de ce qui a été lu, et 13 un numéro qui désigne une autre proposition (`uid_actuel` donne celle qui a été lue) : `m-dupont-aignan-0407`, `m-melenchon-0212` (première page) ; `m-cazeneuve-0099` (axes) ; `m-le-pen-0135`, `m-melenchon-0926`, `m-branco-0430`, `m-philippe-0066` (ciblée) ; `m-dupont-aignan-0004`, `m-philippe-0017`, `m-philippe-0019`, `m-retailleau-0233`, `m-le-pen-0300`, `m-ruffin-0193` (étalons v8). `m-philippe-0022`, `-0051`, `-0008` ne désignent pas une autre mesure : leur texte a seulement été réextrait. Les 30 fiches des volontaires (`double`) sont toutes justes. Pages et réponses inchangées : un calcul qui rapproche une réponse humaine d'une note doit passer par `uid_actuel`. Sept fiches renvoient à une mesure qui n'est plus active (non reprise ou remplacée) : elles n'ont pas de note dans l'export ;
  - `meta.relecture_aleatoire` (taux provisoires) n'entre plus dans l'export tant que le bilan n'est pas `publiable` (`boussole_2027.executer`).
- **Doublons et Arthaud (2026-12-14, 0 $, à la demande de l'utilisateur)** :
  - des 50 doublons exacts (même titre, même citation ; 8 en ligne), seize environ n'étaient que d'affichage : une mesure en attente de validation montrait son ancien texte, porté maintenant par une autre. L'export la montre alors avec son texte courant ;
  - 34 vrais doublons fusionnés (décisions `fusion`, réversibles). Gardée : la fiche utilisée dans une relecture, sinon l'active, sinon celle déjà en ligne, puis la plus importante. Deux groupes avaient des notes différentes : « Supprimer le permis à points » (Dupont-Aignan, gardée `-0350`, société -100 ; l'autre, +41) et « Fin de la politique de la Ville » (Zemmour, gardée `-0023`, économie 56 ; l'autre, 100) ;
  - `m-arthaud-0057` (« À bas l'Europe-forteresse », citation coupée) : question du niveau de décision mise « sans objet » ; sa note Europe revient à -85, sur 2 propositions ;
  - export : 14 967 propositions, aucun doublon exact.
- **Étalons v8 de A1 à A6 et A10** : l'utilisateur a relu les 62 fiches ; 88 réponses attendues sur 88 confirmées, aucun « je ne sais pas ». Avec les précédents : 246 sur 246.

## Tous les déclarés sur la page Candidats (2026-12-14)

- Recherche des programmes des 15 déclarés sans fiche (en direct et par leur parti) : texte repéré pour 11 (Becht, Chevé, Collovati, Lalanne, Legendre, Mikolajczak, Mlekuz, Platret, Polony, Riner, Tinland) ; rien pour Billetdoux, Durif, Labib et Mathieu. Résultats et adresses dans `meta.other_declared[].programme_recherche`. Aucune fiche créée, rien de collecté ni lu.
- Lassalle marqué `statut: pressenti` (déclaré selon franceinfo, pressenti selon Wikipédia) : non affiché.
- L'export porte `declares` (`base_2027.declares_du_registre`) ; `/candidats/` liste à part les programmes repérés pas encore lus, les candidats sans programme trouvé et les retraits. La constellation ne change pas. Publié le 2026-12-14.
- Sous-pages (constat, rien modifié) : la page `attalpresident.fr/programme` enregistrée dans le corpus lie 205 pages non collectées (224 fiches de mesure sur le site) ; la fiche Attal n'a pas de `parcours` et le plafond `max_pages` est 200. Aucune détection ne signale ces liens.

## Sous-pages et fiches détaillées (2026-12-14)

Signalé par l'utilisateur sur m-attal-0343 : la mesure venait d'une page de résumé alors que chaque bloc renvoie à une fiche plus complète. Trois changements demandés et faits :

- rapport gratuit des sous-pages liées non collectées (`plan` et collecte) ; au 2026-12-14, seul Attal dépasse le seuil de cinq (Philippe en a 3, Villepin quelques articles) ;
- option `details` du parcours : la fiche détaillée devient la source principale (nouvelle version « fiche » à l'intégration), ses résumés ne comptent pas comme redites, un résumé ne remplace pas son texte ;
- parcours activé pour Attal (profondeur 1, 300 pages au plus, listes par public et par thématique exclues : elles ne font que relister), plafond général porté à 400.

Collecte gratuite faite : les 224 fiches, sans échec ; les six pages « chantiers » de la fiche redirigent désormais vers des pages de synthèse et ont changé, comme la page programme et l'actualité. À lire : 238 morceaux (environ 1,10 $ au coût réel du 2026-12-09, 0,0045 $ l'appel). Pages de synthèse (france-puissante, urgences, vies-meilleures, autre-presidence) exclues : elles relistent les fiches. Aucune extraction ni notation. Limite : le rapprochement d'une fiche avec la mesure tirée du résumé repose sur la comparaison des textes et l'arbitrage ; à contrôler en plan avant d'intégrer, sinon des doublons entreraient.

Lecture payée ensuite, à la demande de l'utilisateur (0,53 $, plafond 1,50 $), puis **résultat non intégré** : 1003 des 1537 propositions tirées des fiches venaient des blocs « La mesure dans l'actualité » et « À lire aussi » répétés en bas de 220 fiches, et la comparaison des textes ne reconnaissait pas m-attal-0343 dans sa propre fiche. Remplacé (accord de l'utilisateur, 2026-12-14) par `fiches_2027.py` : lecture sans modèle, blocs d'actualité coupés, rattachement par le titre du lien (162 fiches), choix à la main pour les 62 autres (25 mesures existantes, 37 nouvelles ; jugés par Claude, à relire), une fiche = une mesure. Les fiches ne vont plus à l'extraction. `--appliquer` essayé sur une copie des données, puis appliqué à la base le même jour, avec l'accord de l'utilisateur : 187 mesures rattachées, 37 créées, Attal à 875 mesures actives (872 après la réparation ci-dessous).

Constaté au passage, non corrigé : certaines mesures portent les preuves d'autres engagements (m-attal-0025, 0028, 0033, 0039) et il existe des doublons (m-attal-0802 et 0809).

**Réparation des rattachements faux (2026-12-14).** Diagnostic : `runs/diagnostic_preuves_melangees.md` (défaut de position de
l'intégration, corrigé par `a77d2be`, mais dont la base gardait les dégâts). Corrigé dans le code : un identifiant rattaché
à tort ne donne plus son texte à une mesure (`alias_incoherents` dans le rapport d'intégration), deux propositions
identiques écartées d'une même cible ne font qu'une mesure, les remplacements de texte très éloignés sont signalés
(`remplacements_eloignes`). Réparé dans la base : 37 mesures rendues à leur engagement d'origine (fusion de leur jumelle,
décisions d'auteur « reparation », réversibles), 5 mesures recréées pour les textes sans autre porteur, 852 identifiants
faux retirés, citations étrangères retirées, fiches Plan Eau et quotas déplacées vers 0370 et 0038. Au moment de la réparation,
aucune notation ni publication ; le même soir, 37 mesures neuves puis 202 textes changés notés (0,55 $, lecteur 1
`nace-ai/drex-max` par OpenRouter le temps de ces passages) et le site publié. État d'avant : `sauvegardes/base_2027_avant_reparation_20261214.json`. Reste : un étalon v8
(`m-dupont-aignan-0004`) porte le texte « crédit d'impôt production », désormais sous `m-dupont-aignan-0417` ; à la
prochaine intégration, `m-philippe-0007`, `0027`, `0035` et `0195` passeraient en « non reprise » ; les 240 paires
« deux engagements dans une phrase » ne sont pas traitées.

Complément (2026-12-14) : un faux identifiant donnait encore ses **citations** à la mesure quand la proposition d'origine
était aussi dans l'export. Les preuves d'un autre identifiant ne sont plus reprises que si `_alias_coherent` le confirme
(texte ou citation principale proche de la première ou de la dernière version, ou rattachement tranché par l'arbitre) ;
sinon il est listé dans `alias_incoherents`. Rejoué en mémoire sur la base réparée : 3 refus, tous des reformulations
dont la citation y est déjà, aucune preuve retirée.

**Contrôle de la base dans `mise-a-jour` (2026-12-14).** Étape gratuite `controle` (`controle_2027.py`) : dérive de texte,
citations sans lien lexical, descriptions identiques ; signale sans modifier, nouveaux cas seuls mis en avant. Mesuré sur
la base : avant réparation, 34 des 37 mesures détournées ; après, 31 cas (6 dérives, 11 citations, 14 groupes identiques),
dont des restes réels, traités ensuite :

**Restes du contrôle de la base (2026-12-14, 0 $, à la demande de l'utilisateur).** `m-dupont-aignan-0012`,
`m-lisnard-0490` et `m-melenchon-0294` ont repris leur engagement d'origine (nouvelle mesure `m-lisnard-0592` pour le
contenu pris à tort), 6 citations d'un autre engagement retirées de `m-philippe-0007`, `0032` et `0583`, 14 doublons
fusionnés (17 décisions en tout). Le contrôle passe de 31 cas à 11, jugés légitimes sauf `m-tondelier-1285`, à juger.
Publié avec l'accord de l'utilisateur : 14 958 propositions. Script, détail et export d'avant :
`runs/reparation_restes_2026-12-14/`. À la prochaine intégration : trois titres de mesures fusionnées changeront et
`m-dupont-aignan-0843` sera signalée « identifiant incohérent », sans effet sur son texte.
`m-lisnard-0490`, restaurée mais encore lue sur l'ancien contenu, a été relue le 2026-12-15 (0,001 $, lecteur 1 `nace-ai/drex-max` par OpenRouter, lecteur 2 `ci/pplx-decider-v1.2`, aucun litige) : version 6, aucune position sur les grands axes (mesure sans effet idéologique), pas encore republiée.
