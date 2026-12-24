# Suivi : questionnaire q2, v8 (à partir du 2026-12-02)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [12](12_2026-11-29_accueil_relooking.md). Les critiques, revues et essais qui ont conduit à la v8 (22 au 26 novembre) sont dans le [suivi 11](11_2026-11-22_audits_externes.md). La spec à jour : [docs/spec_q2_v8_2027.md](../spec_q2_v8_2027.md).

## Historique de la spec v8 jusqu'au 2026-12-02

- **2026-11-23** : spec rédigée après la critique du q2 et les vérifications du 22 novembre, et arbitrée le jour même.
  - Retenus : A1 (condition société : police et vie en ligne ; les effectifs restent hors de l'axe), A2 (domaine institutionnel) et A3 (statut des ménages ; les agriculteurs séparés des indépendants après la revue d'Opus).
  - Le multilatéralisme en indicateur (B1) a d'abord été retenu, puis remplacé par A4 (domaine de l'axe société) et A5 (objet de l'axe Europe ou nation) après la revue critique d'Opus. Les garder tous aurait dépassé 16 questions dans la passe prévue.
  - B2 et B3 écartés, avec une phrase pour chacun dans Coulisses. « Faisabilité » renommée « Obstacle juridique » (C5).
- **Lecture prévue alors** : une passe ciblée sur les 10 790 mesures lues en v5. Elle comptait les 10 questions de la relecture v5 → v7 et les 5 questions v8, soit 15 questions sur 16 en un appel. La 16e place était réservée à `inst_controle` pour 59 mesures (A6). Coût estimé : 25 à 30 $ en bornes prudentes.
- **2026-11-25**, après l'essai des modèles de décision et la lecture des quatre étalons manqués ([suivi 11](11_2026-11-22_audits_externes.md)) :
  - A1 complété par l'exécution des peines ;
  - A6 retenu : les cours et institutions européennes comptent sur l'axe Europe ou nation seulement ;
  - étalon Lisnard complété (« vers la nation ») ;
  - le statut du fichier des étalons, resté à « à valider », a été corrigé : 143 sur 143 étaient validés depuis le 16 novembre.
- **2026-11-26** : essai des lecteurs chez cheaperinference, en vue d'une **renotation complète** de la v8 ([suivi 11](11_2026-11-22_audits_externes.md), « Lecteurs de décision chez cheaperinference »).

## 2026-12-02 : portée en deux et âge visé (A7, A8 ; 0 appel payant)

Deux idées de l'utilisateur : la tranche d'âge visée par une mesure, et une portée coupée en type de public, puis en taille. Toutes les vérifications ci-dessous sont gratuites : base locale, lectures en cache et relecture humaine du 16 novembre. Elles ont été faites avec des scripts jetables, non gardés.

**La portée à la relecture humaine** (`runs/relecture_q2_2027/evaluation.md`) : 10 réponses justes sur 20, la plus mauvaise famille (degré : 21 sur 25 ; revenus : 39 sur 70 pour la combinaison). Les 10 erreurs, avec les réponses de l'utilisateur et celles de la base :

| Mesure | Utilisateur | Base | Cause |
|---|---|---|---|
| Fin de la tarification à l'acte (Dupont-Aignan) | large | ciblée | qui compter : les établissements, ou tout le système de santé |
| Bloquer l'European Grid Package (Retailleau) | large | individuelle | qui compter : un texte et quelques opérateurs, ou les consommateurs |
| Grande foncière publique d'État (Roussel) | large | individuelle | qui compter : un organisme créé, ou tout le territoire |
| Formats ouverts et portabilité des données (Tondelier) | large | ciblée | qui compter : les plateformes, ou leurs utilisateurs |
| Hydrogène vert nucléaire (Le Pen) | individuelle | ciblée | taille d'un groupe d'entreprises |
| Réforme de SecNumCloud (Ruffin) | individuelle | ciblée | taille d'un groupe d'entreprises |
| Supprimer l'aide publique au développement (Zemmour) | sans objet | ciblée | pas de public direct en France |
| Rupture avec une industrie de défense capitaliste (Roussel) | sans objet | ciblée | orientation sans public |
| Engagements climatiques fondés sur l'empreinte carbone (Le Pen) | large | individuelle | position diplomatique ; voir plus bas |
| Médiateur de la simplification (Lisnard) | ciblée | sans objet | condition manquée |

**Désaccord entre les deux lecteurs** (lectures en cache) :
- 2 417 mesures ont deux lectures complètes retrouvables (v6 et v7). Les mesures lues en v5 attendent la passe v5 → v7 et ne sont pas comptées.
- La portée est posée par les deux lecteurs dans 1 354 cas, avec 84 % d'accord.
- Désaccords : ciblée ou large 108, ciblée ou individuelle 89, individuelle ou large 22.
- Par mots-clés, quand la mesure nomme des organisations, l'accord est de 82 % ; sinon, de 85 %. Le repérage par mots ne suffit pas à isoler la cause.
- Lus un par un, 45 désaccords tirés au hasard se répartissent ainsi :
  - 16 sur qui compter : taxer l'aérien, nationaliser la distribution électrique, service public du transport de malades, crédit d'impôt production pour les entreprises qui réinvestissent ;
  - 16 sur la taille d'un groupe identifié : fin du collège unique, Pass culture, impôt sur le patrimoine dès 2,2 M€ ;
  - 13 sur une orientation sans public précis : investir dans le nucléaire, souveraineté alimentaire, train de vie de l'État.
- Dans la base, la portée est un motif d'arbitrage pour 1 692 mesures actives sur 12 467.

**L'âge par mots-clés** (12 601 mesures actives ; mots de l'enfance, de la jeunesse, de la vieillesse) :
- 1 213 mesures nomment au moins un âge : enfants 613, jeunes 339, personnes âgées 339.
- Pour 1 000 mesures :

| Candidat | Mesures | Enfants | Jeunes | Personnes âgées |
|---|---|---|---|---|
| Tondelier | 2 926 | 61 | 22 | 20 |
| Mélenchon | 1 434 | 41 | 31 | 27 |
| Villepin | 1 020 | 47 | 33 | 31 |
| Roussel | 943 | 29 | 30 | 30 |
| Retailleau | 882 | 85 | 25 | 24 |
| Dupont-Aignan | 871 | 67 | 38 | 30 |
| Ruffin | 750 | 5 | 16 | 25 |
| Attal | 746 | 55 | 38 | 34 |
| Branco | 647 | 34 | 12 | 15 |
| Le Pen | 522 | 21 | 34 | 27 |
| Lisnard | 517 | 19 | 4 | 21 |
| Glucksmann | 409 | 42 | 34 | 39 |
| Philippe | 397 | 101 | 50 | 63 |
| Philippot | 190 | 63 | 11 | 16 |
| Cazeneuve | 139 | 65 | 65 | 50 |

Les mots mêlent des sujets différents (les « mineurs » de la justice, les « retraites » comme régime) : ce n'est qu'un ordre de grandeur.

**Décisions de l'utilisateur, le même jour.** A7 et A8 sont retenus tels que proposés :
- les usagers d'un organisme comptent parmi les particuliers quand le service qu'ils reçoivent change ;
- les professions se comptent côté professionnels ;
- trois niveaux de chaque côté ;
- l'âge visé a pour bornes 18, 29 et 55 ans, et les familles se rangent avec les enfants ;
- l'âge est un indicateur, pas un axe.

**Un écart repéré en écrivant les étalons.** Traduites avec la règle retenue, quatre réponses « large » de l'utilisateur à la relecture ne se retrouvent pas : la foncière publique, le Grid Package, la tarification à l'acte et les engagements climatiques. Dans les quatre cas, la mesure n'atteint les particuliers que de loin.

La proposition présentait la foncière comme un organisme compté par ses usagers. C'était une erreur : ses usagers sont des bailleurs. La spec prend désormais pour exemple le service public du transport de malades, qui touche directement les patients transportés.

Ces réponses jugeaient peut-être l'étendue de la mesure (tout le territoire, tout un système) plutôt que le nombre de personnes touchées. C'est à trancher à la validation des étalons.

**Une correction.** La proposition comptait d'abord un second appel par mesure lue en v5 (environ 3,5 $), en supposant la passe ciblée du 23 novembre. L'utilisateur a précisé que la v8 sera une renotation complète, après la relecture humaine en cours (120 fiches tirées au hasard, une centaine par axe). Le questionnaire passe de 38 à 46 questions :
- 4 de plus pour A2 à A5 ;
- 3 de plus pour A7 (`portee` sort, quatre questions entrent) ;
- 1 pour A8.

Chez OpenRouter, une lecture complète se fait en trois appels de 16 questions au plus, soit 48 places : la v8 tient sans appel de plus. Chez cheaperinference, un seul appel suffit, mais nos remarques du 26 novembre restent valables :
- un appel lit autrement que trois, surtout le bloc économie ;
- il ne fait presque rien économiser, car on paie surtout le texte des questions ;
- `drex-max-v1.1` n'est pas le drex-max d'OpenRouter.

Le choix se fera sur les réponses humaines, après l'essai.

**Nettoyage de la spec v8** ([docs/spec_q2_v8_2027.md](../spec_q2_v8_2027.md)) : elle ne décrit plus que l'état arrêté.
- **Retiré**, parce que l'historique est ici et dans le suivi 11 :
  - la passe ciblée et les sections « Ce qu'il faut relire » ;
  - les mentions « ajout du… » et « à décider » déjà tranchées ;
  - le détail de B1 à B3, ramené à quelques lignes.
- **Ajouté** :
  - la mise en œuvre pour une renotation complète, avec l'ordre des étapes ;
  - le choix des lecteurs, du fournisseur et du nombre d'appels ;
  - une estimation du coût : environ 20 à 27 $ pour 46 questions et environ 13 000 mesures, lecteurs et arbitre compris ;
  - un tableau des décisions datées.
- **Renvois** : la numérotation de C est gardée (C5 « fait », C10 « entre générations » ajoutée), pour que les renvois C7 à C9 restent justes.
- **Cohérence avec A6**, deux retouches d'options qui n'existent pas encore dans le code :
  - l'option `juges` de A2 ne cite plus les cours européennes ;
  - l'option `institutions_droit` de A5 les cite.

**Étalons de A7 et A8** : `donnees/etalons_q2_v8_2027.json`, à valider par l'utilisateur. Le fichier compte 42 mesures et 127 réponses attendues :
- les 20 mesures de la relecture du 16 novembre, traduites dans les nouvelles questions ; 4 d'entre elles sont marquées `ecart` ;
- 8 mesures à deux publics, sans public ou visant nommément des organisations ;
- 14 mesures par âge : mineurs, élèves, petite enfance, familles, étudiants, jeunes de 18 à 25 ans, retraite, pensions, EHPAD, emploi des seniors.

Le fichier contient aussi le texte provisoire des cinq questions, précisé sur un point : une administration ne compte côté professionnels que si la mesure change son organisation, ses missions, ses moyens ou ses agents, et non quand elle ne fait qu'appliquer une règle nouvelle aux particuliers. Sans cette précision, presque toute loi toucherait « des administrations ».

Les étalons sont dans un fichier à part parce que l'essai et la page de relecture lisent les questions du code, et échoueraient sur une clé inconnue.

**Page de validation à l'aveugle**, demandée par l'utilisateur : [Étalons q2 v8](https://claude.ai/artifact/7XDMUJJpwRHfuJ5GffZR74), privée.
- C'est la page de relecture des étalons du 16 novembre (`web/relecture_q2_2027.html`) :
  - les réponses attendues ne sont montrées qu'après la saisie ;
  - les réponses sont gardées dans la base de la page (collection `reponses`).
- `relecture_q2_2027.py etalons-v8` écrit ses fiches dans `runs/relecture_q2_2027/etalons_v8/donnees.json` :
  - textes masqués comme pour la relecture tirée au hasard (noms et alias) ;
  - ordre mélangé avec une graine fixe ;
  - les marques `ecart` et l'origine des étalons ne sont pas dans les fiches.
- `relecture_q2_2027.py bilan-etalons-v8` lit les réponses recopiées dans `export/reponses/`.
- La page a reçu trois retouches, sans effet sur l'ancienne relecture :
  - les réponses sont gardées dans le navigateur sous une clé propre à chaque relecture (`cle_stockage`) ;
  - les filtres vides sont masqués ;
  - le tableau des désaccords est masqué quand il n'y en a pas.
- Tests ajoutés : cohérence du fichier d'étalons et format des fiches (380 tests).

**Texte de `groupe`** (`taille_particuliers`), précisé à la demande de l'utilisateur : « une classe d'âge, c'est-à-dire les personnes nées la même année : environ 800 000 ». La forme courte « une classe d'âge, environ 800 000 » ne se comprenait pas. Page republiée, mêmes fiches dans le même ordre.

## 2026-12-02 : étalons de A7 et A8 validés à l'aveugle (0 appel payant)

L'utilisateur a rempli les 42 fiches. Réponses recopiées depuis la base de la page dans `runs/relecture_q2_2027/etalons_v8/export/reponses/`, bilan par `relecture_q2_2027.py bilan-etalons-v8` (`runs/relecture_q2_2027/etalons_v8/bilan.md`) : **125 réponses attendues confirmées sur 127**, aucun « je ne sais pas ».

- **Les quatre `ecart` suivent la règle.** Relues à l'aveugle, les mesures que l'utilisateur jugeait « large » le 16 novembre (foncière publique, European Grid Package, tarification à l'acte, engagements climatiques) reçoivent les réponses de la règle stricte. Les étalons sont donc justes pour les questions telles qu'elles sont écrites, qui excluent les effets indirects. J'en avais d'abord conclu que l'étendue d'une mesure ne devait pas compter ; l'utilisateur a relevé que les questions, fermées, ne permettaient pas de l'exprimer. Sa décision est plus bas.
- **Deux réponses attendues corrigées** (champ `revu` du fichier) :
  - « Conditionnalité des aides aux entreprises » : plusieurs filières, et non une filière. Les aides aux entreprises, sans secteur précisé, peuvent toucher toutes les entreprises, et leurs conditions avec elles. L'exemple « les entreprises aidées » de l'option `filiere` menait à la mauvaise réponse : il passe dans `plusieurs_filieres` sous la forme « les entreprises aidées en général ».
  - « Rupture avec une industrie de défense capitaliste » : touche des professionnels, alors que l'étalon disait « sans public ». L'utilisateur demandait si la mesure ne s'impose pas aux acteurs eux-mêmes. Oui : le passage place l'industrie de défense « sous le contrôle » de la nation et la détourne de l'exportation, ce qui change son marché et sa conduite ; la condition dit « les nationalise ou change leur marché ». Taille : une filière, l'exemple même de l'option (« les entreprises d'une industrie (défense…) »). Cette taille n'a pas été posée sur la page (la condition attendue était fausse) : déduite de l'option, elle a été confirmée ensuite par l'utilisateur.
- **Un commentaire sur une réponse confirmée** : « Taxer les usages les plus polluants, à commencer par l'aérien » : une filière, mais « à commencer par » laisse entendre d'autres filières polluantes. Les deux réponses sont acceptées.

Spec mise à jour : options de `taille_professionnels`, paragraphe sur l'étendue, étape 3 de la mise en œuvre (fusionner les étalons avec le code), tableau des décisions.

## 2026-12-02 : portée et étendue géographique (0 appel payant)

**Décision de l'utilisateur.** La question de l'étendue venait de discussions sur des analyses d'autres modèles. La règle de A7 suffit pour l'étendue de la population et des acteurs touchés. Elle ne dit rien de l'étendue géographique ou géopolitique, qui est une autre notion : il ne faut pas mélanger les deux portées. Piste de l'utilisateur : un indicateur d'étendue géographique, du village au monde (village, ville, territoire, métropole, outre-mer, pays, pays voisins ou Europe, monde).

**Repérage par mots-clés** (titre et description, 12 601 mesures actives ; repères bruités, ordre de grandeur seulement) :

| Repère | Mesures | Part |
|---|---|---|
| Europe (UE, européen, Schengen, zone euro) | 903 | 7,2 % |
| Monde (international, ONU, OTAN, pays nommés, diplomatie) | 592 | 4,7 % |
| Région ou département | 239 | 1,9 % |
| Outre-mer | 216 | 1,7 % |
| Rural, villages, petites villes | 166 | 1,3 % |
| Montagne, littoral, îles | 83 | 0,7 % |
| Métropoles, quartiers prioritaires, banlieues | 55 | 0,4 % |
| Corse | 12 | 0,1 % |
| Aucun repère (le plus souvent : tout le pays) | 10 564 | 83,8 % |

- **Les thèmes n'y suffisent pas** : 124 des 215 mesures qui nomment l'outre-mer sont hors du thème « Outre-mer » (Mayotte est souvent rangée en immigration) ; 586 des 903 mesures à repère européen sont hors du thème « Europe » ; 238 des 578 à repère mondial sont hors du thème « Défense ».
- **Les candidats diffèrent** : Philippot (21 %) et Le Pen (16 %) ont la plus forte part de mesures à repère européen, parce qu'elles parlent de sortir de l'Union ou d'en désobéir ; Roussel (12 %) et Mélenchon (7 %) la plus forte part à repère mondial (diplomatie, paix) ; Philippe a 6 % de mesures sur l'outre-mer.
- **Piège** : l'échelle européenne n'est pas une orientation pro-européenne. « Sortie de l'UE » se joue à l'échelle européenne. Le sens est déjà donné par l'axe Europe ou nation (A6) ; l'indicateur dirait seulement où la mesure agit.

**Proposition (A9, à décider)** : une question posée à toutes les mesures, sans condition, qui ne compte ni dans la portée ni dans l'ampleur, ni dans un axe : un indicateur, comme l'âge visé. À écrire dans la spec si l'utilisateur la retient.
- **Question** : « Où la mesure agit-elle directement : là où sa règle s'applique, ou, pour une mesure tournée vers l'étranger, là où elle cherche son effet ? » Une réponse (`choix`) :
  - `locale` : un lieu précis : une commune, une ville, un site, un projet (un aéroport, une usine, un stade) ;
  - `territoriale` : une partie du pays : une région, la Corse, un type de territoire (zones rurales, montagne, littoral, métropoles, quartiers prioritaires) ;
  - `outre_mer` : un ou plusieurs territoires d'outre-mer ;
  - `nationale` : tout le pays, le cas courant ;
  - `europeenne` : l'Union européenne ou des pays voisins : une règle européenne, la place de la France dans l'Union (sortir, désobéir, renégocier), un texte européen à porter ou à refuser ;
  - `mondiale` : au-delà de l'Europe : d'autres pays, la politique étrangère, un accord ou une institution mondiale, l'aide au développement.
- **Écarts à la liste de l'utilisateur** : village et ville fusionnés en `locale` (un lieu nommé est rare ; « les villages » est un type de territoire) ; « métropole » rangée dans `territoriale` comme type de territoire (le mot désigne aussi la France métropolitaine) ; le type de territoire reste un exemple, pas une question, pour ne pas mélanger encore type et étendue.
- **Coût** : 47 questions sur les 48 places de trois appels ; environ 2 à 3 % de plus pour les lecteurs. Ajoutée après la renotation, elle demanderait une relecture complète.
- **Reste** : non arbitrée ; étalons à écrire (une vingtaine) et à valider à l'aveugle sur la même page ; affichage (ligne de la fiche, part par candidat) à décider avec le code.

**A9 retenu** par l'utilisateur (« Oui, comme proposé »), écrit dans la spec. Trois précisions apportées en écrivant les étalons :
- l'Europe comprend les pays d'Europe hors de l'Union (Royaume-Uni, Suisse, Ukraine, Balkans) : le soutien à l'Ukraine est « européen » ;
- une règle européenne ou internationale appliquée ou transposée en France compte « nationale » (refuser de l'appliquer compte « européenne ») ;
- une mesure propre à l'outre-mer compte « outre-mer », même pour un lieu précis (la nouvelle piste de l'aéroport de Mayotte).

La question est posée à toutes les mesures : la page de relecture n'y propose pas « ne s'applique pas » (`sans_objet: false` dans la fiche). 47 questions, toujours trois appels chez OpenRouter (48 places).

**Étalons de A9** : 31 mesures ajoutées à `donnees/etalons_q2_v8_2027.json`, une réponse attendue chacune : locale 2, territoriale 6, outre-mer 5, nationale 7, européenne 6, mondiale 5. Les pièges : « Hors Mayotte, diviser l'immigration par deux » (nationale), des exemples nommés dans une mesure nationale (« notamment à Paris », Roissy), les COP régionales de toutes les régions, un salaire comparé aux États-Unis, une convention de l'ONU transposée (nationale), « Sortie de l'UE » et la loi Littoral portée en Europe (européenne). Les mesures à un lieu précis sont rares : deux seulement hors outre-mer (Paris, le canal Seine-Nord).

**Page** : republiée (version 3), 73 fiches dont les 31 nouvelles ; les 42 déjà faites gardent leurs réponses. La fiche « Rupture avec une industrie de défense capitaliste » montre désormais la taille des professionnels sans réponse, puisque la condition attendue a changé ; l'utilisateur l'a confirmée dans la conversation (une filière).

## 2026-12-02 : étalons de A9 validés à l'aveugle (0 appel payant)

L'utilisateur a rempli les 31 fiches nouvelles. Bilan (`relecture_q2_2027.py bilan-etalons-v8`, sur les 73 fiches) : **158 réponses attendues confirmées sur 158**, aucun « je ne sais pas », aucun commentaire.
- **A9 : 31 sur 31**, pièges compris (« Hors Mayotte… » nationale, « Sortie de l'UE » européenne, la convention de l'ONU transposée nationale, le soutien à l'Ukraine européen, la piste de Mayotte outre-mer). Les trois précisions de la question tiennent.
- **A7 et A8** : les réponses des 42 premières fiches confirment aussi les trois réponses attendues revues plus tôt (aides aux entreprises, industrie de défense, taxe sur l'aérien). La seule question sans réponse est la taille des professionnels de la mesure défense, apparue après la saisie et confirmée dans la conversation (159 réponses attendues, 158 saisies).
- Le bilan précédent (A7 et A8, 125 sur 127) est gardé dans `runs/relecture_q2_2027/etalons_v8/bilan_a7_a8_2026-12-02.md`.

Tous les étalons de la v8 sont validés. Ils restent dans leur fichier à part jusqu'au code de la v8.

## 2026-12-02 : les deux relectures humaines passées aux questions v8 (0 appel payant)

Demande de l'utilisateur, avant de tout commiter : poser les questions v8 dans les deux relectures en cours. Elles commençaient à peine (relecture au hasard : 12 fiches sur 120 ; relecture par axe : 0 sur 105), et leurs réponses serviront surtout à choisir les lecteurs de la v8 et à la juger.

- **Commit et fusion d'abord.** La relecture par axe et la relecture d'essai par trois modèles forts étaient sur la branche `claude/gracious-grothendieck-481bcb`, jamais fusionnée. Commit de l'état v8 (9db94aa), puis fusion (06fc535) : conflits dans `relecture_q2_2027.py` (commandes des deux côtés) et `SUIVI_PROJET.md`, résolus en gardant les deux ; son suivi devient le [14](14_2026-11-28_relecture_aleatoire_et_llm.md), le 12 étant pris. 392 tests OK.
- **Une seule source pour les textes v8** : `donnees/questions_q2_v8_2027.json` (3 conditions, 9 questions, `retirees: ["portee"]`). Textes complets écrits pour la condition société (A1 : doctrine du maintien de l'ordre, exécution des peines, vie en ligne ; effectifs et règles économiques gardés hors du « oui ») et pour les contre-pouvoirs (A6 : cours européennes retirées, phrase ajoutée à « inchangé »). Le fichier d'étalons ne garde plus que les réponses attendues ; sa page lit les textes dans ce fichier (fiches identiques).
- **Les deux pages** (`relecture_q2_2027.py aleatoire --v8 [--tirage axes]`, `passer_v8`) : mêmes fiches, mêmes identifiants, 28 questions. Portée retirée ; après le degré, particuliers puis leur nombre et l'âge, professionnels puis leur nombre (`si_oui`), étendue géographique ; domaine après les questions de sens de son bloc ; statut des ménages après les revenus. « Pas concernée » n'est pas proposée aux deux conditions du public ni à l'étendue.
- **Fiches déjà relues** : « à compléter ». Les réponses restent, portée comprise ; seules les questions sans réponse sont posées ; le même document est réécrit avec `complete_le` (et `complete_par`), la date et le relecteur d'origine gardés. La progression ne compte que les fiches complètes.
- **Lectures des modèles forts** (26,84 $) : leur cache dépend des questions de la page. Les questions v7 sont donc gardées dans `donnees.json` (`questions_v7`) et `relecture_llm_q2_2027.py` les utilise : vérifié, 120 et 105 lectures retrouvées en cache par modèle, aucun appel. Elles restent comparables aux saisies sur les questions inchangées ; plus sur la portée, et à peine sur la condition société et les contre-pouvoirs, réécrites.
- **Bilan** : il ne compare que les questions que les lectures v7 connaissent ; sur les 12 fiches, il donne le même résultat avec les données v7 ou v8. Les réponses aux questions nouvelles attendent les lectures v8.
- **Vérifications** : essai de la page dans Edge sans fenêtre (fiche v7 à compléter, puis fiche neuve, bloc société coché) ; 9 tests ajoutés (`tests/test_relecture_v8_2027.py`). Pages republiées : [Relecture au hasard](https://claude.ai/artifact/GyDMqCf7oiZbQdxDrH5ae3) (version 4) et [Relecture complémentaire](https://claude.ai/artifact/NKGjQQLkWP5bCqHWermGLb) (version 2) ; les données v7 d'avant sont gardées dans `runs/relecture_q2_2027/*/donnees_v7_avant_2026-12-02.json`.
- **À faire** : prévenir le second relecteur (les fiches sont plus longues, environ 13 à 14 réponses au lieu de 8 à 9, et les fiches déjà faites demandent un complément).

## 2026-12-14 : candidats pour l'essai de la v8, chiffrés sans appel payant

Question de l'utilisateur : d'après [Artificial Analysis](https://artificialanalysis.ai/models), quels modèles amélioreraient la qualité en restant économiques, chez CheaperInference d'abord, puis OpenRouter. Rien n'est lancé ni changé. Prix relevés le 14 décembre ; ils bougent (Haiku 5.5 chez CheaperInference : 0,07 $ le 8, 0,09 $ le 14).

**Ce que le classement ne dit pas** : il donne les indices à l'effort maximal (nos appels sont à l'effort bas), ni prix par million ni taux d'hallucination par modèle, et ne couvre pas les modèles de décision. Il mesure une capacité générale, pas la lecture de programmes en français.

**Arbitre et notation** (dollars par million de jetons, entrée / sortie) :

| Modèle | indice AA | CheaperInference, direct | OpenRouter, batch | par mesure arbitrée | renotation v8 |
|---|---|---|---|---|---|
| `gpt-6.1-terra` (actuel) | 51 | 0,65 / 3,25 | 0,50 / 2,50 | 0,0018 $ | environ 12 $ |
| `gemini-4-hydrogen` | 54 | 0,98 / 4,88 | 0,75 / 3,75 | 0,0027 $ (0,0035 $ en direct chez CI) | environ 18 $ (23 $ chez CI) |
| `gpt-6.2-sol` | 57 | 1,30 / 6,50 | 1,00 / 5,00 | 0,0035 $ | environ 24 $ |

Les coûts par mesure supposent le nombre de jetons de Terra (renotation v5 : 10,29 $ pour 5 809 mesures) ; le raisonnement d'Hydrogen peut le changer. Pas de `-batch` chez CheaperInference pour Hydrogen, ni pour aucun Gemini 4, ni pour `gpt-6.1-terra` ou `gpt-6.2-sol`. Voie retenue pour l'essai : batch OpenRouter (seul le nom du modèle change ; un arbitre `ci/` demanderait du code).

**Essai de l'arbitre** : Hydrogen contre Terra sur les mêmes litiges, jugés sur les réponses humaines, famille par famille (déjà prévu par la [spec v8](../spec_q2_v8_2027.md)). Environ 1 $ en batch pour environ 150 mesures en litige (hypothèse : les litiges ne seront connus qu'après la lecture v8). À faire après le code de la v8, avec le texte figé des fiches (la réextraction a changé les titres).

**Extraction** : seul `muse-ember` paraît au-dessus de Haiku 5.5 pour un prix voisin (indice 41 pour la « 1.1 » contre 37 ; 0,07 / 0,37 chez CI, 0,10 / 0,50 chez OpenRouter). Non vérifié : que le `muse-ember` vendu soit la 1.1. Changer réextrairait les 244 documents : pas proposé.

**Lecteurs de décision à essayer** (jamais lus par nous ; coût d'un essai sur les 287 mesures, environ) :

| Modèle | CheaperInference | OpenRouter | essai |
|---|---|---|---|
| `microsoft-decision-1.1` | 0,03 $ | 0,042 $ | 0,11 $ |
| `d1.3-ultra` (Liquid) | 0,03 $ | 0,042 $ | 0,11 $ |
| `gpt-6-luna-decisions` | 0,07 $ | 0,10 $ | 0,25 $ |
| `gemini-decision-1` | 0,09 $ | 0,10 $ | 0,32 $ |

Environ 0,80 $ chez CheaperInference, plafond proposé 1 $. Référence : `pplx-decider-v1.2` à 0,02 $, `drex-max-v1.1` à 0,03 $. Qualité inconnue ; `d1.2-ultra`, prédécesseur de `d1.3-ultra`, avait été écarté. Non vérifié : le nombre de questions acceptées par appel.

**2026-12-14.** cheaperinference ne propose plus `drex-max-v1.1` (HTTP 404) ; il reste `drex-max-v1.2`, dont l'essai du
26 novembre ([suivi 11](11_2026-11-22_audits_externes.md)) a montré qu'il rend les mêmes réponses que la v1.1, à un tarif
un peu plus haut. `BOUSSOLE_MODELE_LECTEUR1` est donc à passer à `ci/drex-max-v1.2`.

## 2026-12-19 : nouveaux venus (Muse Ember 1.1, modèles de décision), sans appel payant

**Arbitre : Muse Ember 1.1 en plus dans l'essai, non prioritaire** (décision de l'utilisateur). Indice [Artificial Analysis](https://artificialanalysis.ai/models/muse-ember-1-1) 37 contre 47 pour `gpt-6.1-terra` (51 le 14 : l'indice a changé, les valeurs du tableau du 14 ne se comparent plus). OpenRouter 0,07 / 0,35 $ par million, sans batch ; CheaperInference 0,07 / 0,34 (`muse-ember-1.1`, distinct de `muse-ember`). Part de l'arbitre dans la renotation, au nombre de jetons de Terra : environ 1,70 $ au lieu de 12 $. Qualité sur nos litiges inconnue ; pas un remplaçant direct.

**Décideurs apparus ou à mettre à jour depuis le 14** (prix d'entrée CheaperInference ; essai estimé sur les 287 mesures) :

| Modèle | prix | essai | remarque |
|---|---|---|---|
| `drex-max-v2` | 0,04 $ | 0,14 $ | successeur du lecteur 1 : à essayer en premier |
| `gemini-decision-2` | 0,10 $ | 0,36 $ | remplace `gemini-decision-1` dans la liste du 14 |
| `jev-1.16.0` | 0,02 $ | 0,07 $ | facultatif |

Restent de la liste du 14 : `gpt-6-luna-decisions`, `d1.3-ultra`, `microsoft-decision-1.1`. Avec les trois ci-dessus, environ 1 $ ; plafond proposé 1,50 $. Aussi vu sur OpenRouter, non retenu pour l'instant : `nvidia/nemotron-3.5-decision-8b`, `liquid/d1.3`, `cloudflare/clef-2` (0,24 $). Qualité et nombre de questions par appel non vérifiés. Rien n'est lancé.

## 2026-12-20 : état des relectures humaines, et « plus de deux modèles de décision ? » (sans appel payant)

Question de l'utilisateur : a-t-on assez de matière pour lancer des essais, et, si la foule trouve la bonne réponse, faut-il interroger plus de deux modèles de décision ?

**Relectures humaines au 20 décembre** (base des pages et fichiers du serveur, lus seulement) : au hasard 108 fiches sur 120 (106 complètes), presque toutes par le même relecteur ; par axe 2 sur 105 ; ciblée 10 sur 40 ; seconde lecture sur le site : un volontaire a tout lu, les autres 16, 7, 1 et 1 fiches ; étalons v8 validés. Assez pour écarter un mauvais modèle, sans doute pas pour départager deux modèles proches ; par axe et ciblée restent nécessaires pour les petits axes et les ménages.

**Les deux modèles de décision se trompent ensemble** (l'humain pour référence, 1 571 réponses) : 16,5 % du temps, contre 3,4 % si leurs erreurs étaient indépendantes (une partie vient de questions difficiles pour tous). Sur le contenu (degré, sens, revenus, portée), quand ils sont d'accord, ils contredisent encore l'humain dans 37 % des cas.

**Plus de voix**, essayé avec les lectures déjà payées d'Opus 5.5, GPT-6.2 Sol et Gemini 4 Argon (des modèles de texte forts, pas des modèles de décision) : quand les deux modèles de décision sont d'accord sur le contenu, les trois forts les contredisent ensemble dans 34 cas sur 369 ; l'humain donne raison aux forts 17 fois, aux deux 11 fois. Gain d'environ 1,6 point. Quand les cinq répondent pareil, l'humain répond autrement dans 36 % des cas.

**Les humains ne s'accordent pas non plus** (premier relecteur contre volontaires, petits effectifs) : contenu 61 % (80 sur 132), sens 61 % (43 sur 70), degré 58 % (30 sur 52), dispositif nommé 56 % (31 sur 55) ; blocs touchés 92 % (515 sur 560).

**Avis** (pas encore une décision) : ne pas ajouter un troisième modèle de décision pour voter. Plus utile : mieux définir degré, dispositif et sens ; essayer `drex-max-v2` en remplacement et non en plus ; juger d'abord sur les réponses où les humains s'accordent. **Limites** : troisième modèle de décision non essayé directement ; les étalons ne discriminent plus (142 sur 145) ; lectures v7, les questions nouvelles de la v8 ne sont pas mesurées.

## 2026-12-20 : premier essai des modèles de décision en v8 (environ 0,29 $, plafond 0,75 $)

`main` repris dans `q2-v8` (trois conflits réglés) et script [essai_q2_relecture_2027.py](../../essai_q2_relecture_2027.py) : chaque modèle reçoit les 108 fiches de la relecture au hasard telles que l'humain les a vues, avec les 48 questions v8 en un appel (cheaperinference). Réponses, lectures payées et bilan dans `runs/essai_q2_v8_relecture/` (ignoré).

| Accord | pplx v1.2 | drex-max v2 | pplx v1.3 | gemini-decision-2 |
|---|---|---|---|---|
| premier relecteur, 2 049 réponses | 80 % | 80 % | 79 % | 80 % |
| humains d'accord, 425 réponses | 94 % | 94 % | 92 % | 92 % |
| revenus (premier relecteur, 64) | 73 % | 73 % | 56 % | 52 % |
| coût | 0,030 $ | 0,060 $ | 0,029 $ | 0,166 $ |

Sens environ 50 %, degré 50 à 57 % pour les quatre. Erreurs communes : 16 à 18 % par paire, contre environ 4 % si indépendantes. Les « je ne sais pas » (particuliers 13, professionnels 19) ne sont pas comptés ; petits axes trop peu nombreux ; arbitre non essayé.

**`drex-max-v1.2` n'est plus proposé par cheaperinference** (HTTP 404), alors que c'est le `BOUSSOLE_MODELE_LECTEUR1` en production. **Avis** : `drex-max-v2` à sa place, `pplx-decider-v1.2` gardé, Gemini écarté. À décider ; le `.env` n'est pas modifié.

## 2026-12-20 : destination de la dépense (A12), coûts publiés vérifiés, financement d'un plan (A13)

Trois sujets, tous dans la [spécification v8](spec_q2_v8_2027.md) (sections A12 et A13, tableau des décisions). Rien n'est appliqué à la base ni à l'export ; les sorties sont dans `runs/` et `donnees/cache_essai_*` (ignorés).

- **A12, destination de la dépense** (règle A retenue le 21 décembre, pas encore codée ; lecture multi-axe consignée dans la spec). 36 étalons dans `donnees/etalons_q2_a12_2027.json`, relus à l'aveugle : 36 confirmés sur 36. Essai [essai_destination_2027.py](../../essai_destination_2027.py) sur les étalons : 0,003 $, 34/36 pour chaque lecteur. Question de symétrie de l'utilisateur : moins de dépense pour les entreprises compte pour 0 sous la règle A (spec), en sens inverse sous la variante B. **Essai sur les 4 569 mesures concernées fait le 20 au soir, 0,37 $ sur un plafond de 1,99 $** : lecteurs d'accord à 96 %, 184 arbitrées, étalons 34/36. Règle A : positions déplacées de 2,2 points au plus, aucun changement d'ordre ; règle B : jusqu'à 5,7 points et deux permutations. Avis : A (détail dans la spécification, section A12 ; rapport `runs/essai_destination_2027.md`).
- **Coûts et financements publiés vérifiés.** 48 fiches tirées au hasard par tranche (plus d'un milliard, moins, sans effet notable, gain), lues à l'aveugle par GPT-6.2 Sol et Gemini 4 Argon (effort bas), 0,36 $ au total ([essai_couts_llm_2027.py](../../essai_couts_llm_2027.py) : plan gratuit sans `--max-cost`, `--bilan` compare au site ; la page de relecture est dans `runs/relecture_q2_2027/couts/`). Même tranche que le site : 43/48 et 42/48, repondéré par la taille des tranches 88 % et 82 %. Les 11 fiches contestées relues à l'aveugle par l'utilisateur : réponse du site aux 22 questions. Les écarts de coût des modèles viennent d'une portée supposée, pas d'une erreur du site. Les humains estiment mal un montant : « je ne sais pas » est une réponse. Gemini Helium et Neon (prix relevés sur OpenRouter, environ 0,09 $ et 0,18 $ pour les 48 fiches) non essayés, à la demande de l'utilisateur. Bilan : `runs/relecture_q2_2027/couts11/bilan.md`.
- **A13, financement d'un plan présenté d'un bloc** (retenue, pas codée). Les écarts de financement viennent de la règle, pas d'une erreur de lecture : la question dit « la mesure ou son passage ». Règle : des recettes nommées dans la même phrase ou le même paragraphe que la mesure, rattachées à ce dont elle fait partie, donnent « évoqué ». 30 étalons relus à l'aveugle : 27 confirmés, les trois écarts étaient des erreurs de l'attendu (corrigées d'après l'utilisateur). Essai [essai_financement_2027.py](../../essai_financement_2027.py) (environ 0,004 $) : lecteurs de production 24/30 et 25/30 contre 19/30 pour la réponse publiée. La précision « un montant ou un coût n'est pas un financement » est écartée (23/30 et 24/30). Le financement reste lu par le premier lecteur seul, non arbitré.

**À décider ou à faire** : coder A12 avec la règle A (relecture des 23 baisses faite le 23 : 7 « moins d'État », 6 recentrages mal lus par `eco_depense`, voir la spec) ; A14 inscrit dans la spec (aide recentrée : « inchange » pour `eco_depense`, « sans_impact_notable » pour `cout`), étalons et essai à faire avant codage ; compter les mesures publiées que A13 toucherait avant une passe ciblée ; la définition de `a_eco` (investissements publics) reste ouverte.

## 2026-12-23 : accord entre humains sur la double lecture, A14

**Double lecture des volontaires** (données du serveur rapatriées le 23 décembre, lecture seule ; `runs/relecture_q2_2027/double/lectures/`). Trois lectures complètes sur 30 fiches (une 31e a été retirée du tirage) : la première relectrice, `v04` et `v05` ; `v06` (16 fiches) et `v11` (13) pas encore finies, `v01` et `v02` 1 fiche chacune. Accord question par question, sur les questions où les deux lecteurs ont donné une vraie réponse (« je ne sais pas » exclu) :

| Paire | Questions identiques | Répondues par un seul des deux |
|---|---|---|
| première lecture / `v04` | 160 sur 222 (72 %) | 100 |
| première lecture / `v05` | 145 sur 237 (61 %) | 143 |
| `v04` / `v05` | 128 sur 190 (67 %) | 133 |

Les trois lecteurs répondent pareil sur 98 questions sur 187 (52 %).
- **Bons accords** : fidélité de l'extraction 30 sur 30 ; étendue géographique de 23 sur 29 à 29 sur 30 ; `a_dispositif` 27 sur 29 entre volontaires.
- **Mauvais** : degré 38 à 59 % ; ouverture des blocs.
- **Ouverture des blocs, mesure correcte.** Comparer l'ensemble des blocs ouverts (12/30, 9/30, 7/30) est trop sévère. Bloc par bloc (oui ou non), l'accord est de 85 à 89 %, mais il est gonflé par les blocs fermés par les deux. Parmi les blocs ouverts par au moins un lecteur, les deux le sont ensemble dans 17 cas sur 49 (première lecture / `v04`), 12 sur 56 (`v05`) et 8 sur 46 (entre volontaires), soit 17 à 35 %. Le bloc économie est ouvert par les deux dans 11 à 18 fiches sur 30. Même défaut que la mesure du 20 décembre (92 %, 515 sur 560), qui comptait aussi les blocs fermés par tous.
- **Réserve** : la première lecture date du 25 novembre au 14 décembre, avant la page des volontaires ; `a_dispositif` y est « oui » 16 fois contre 27 et 28 chez eux, sans doute un effet de reformulation, non vérifié. Petits effectifs : ordres de grandeur.

**A14** : 27 étalons préparés (aide recentrée, questions `eco_depense` et `cout` avec la phrase nouvelle), page à relire à l'aveugle, fichier `donnees/etalons_q2_a14_2027.json` à valider.

**Idée de l'utilisateur** : ignorer l'ouverture des blocs, ou la mêler aux réponses des lecteurs. Les lecteurs répondent à toutes les questions dans leur appel ; la condition ne fait que mettre à null les réponses d'un bloc sous le seuil (`lire_decision`), et `brut` garde les probabilités. À mesurer gratuitement avant de décider, sur les probabilités gardées en cache : où la condition ferme un bloc que l'humain a ouvert, et où une réponse d'un bloc fermé aurait ajouté une note que l'humain n'a pas.

**Essai de l'ouverture des blocs (23 décembre, 0,0998 $ sur un plafond de 0,10 $, [essai_blocs_2027.py](../../essai_blocs_2027.py), rien d'appliqué).** Les cache de production ne retrouvaient plus les lectures des 120 fiches du tirage au hasard (textes changés depuis) : relues par les deux lecteurs de production sur les questions v8, en trois appels chacun, cache `donnees/cache_essai_blocs_2027.json`. Le plafond a arrêté le second lecteur à 113 fiches (le premier a coûté plus que prévu : 0,073 $ contre 0,048 $) ; l'analyse porte sur ces 113 fiches. Rapport : `runs/essai_blocs_2027.md`.
- **Bloc économie** : la condition (moyenne des deux lecteurs ≥ 0,5) et l'humain ouvrent tous deux 39 fois, l'humain seul 21, la lecture seule 18, aucun 35. Sur les blocs ouverts par l'un ou l'autre, 50 % d'accord ; entre humains, c'était de 17 à 35 % : la condition des lecteurs n'est pas plus instable que l'humain.
- **Sens de l'axe économie** (une ligne par lecteur et par fiche, 226 lignes) : règle actuelle 124 justes (86 « rien » et 38 même signe), 9 signes opposés, 64 notes en trop, 29 manquantes. Règle mixte (bloc rouvert par une réponse non neutre avec une confiance d'au moins 0,8) : 120 justes, 11 opposés, 72 en trop, 23 manquantes : **elle ne fait pas mieux**. Condition ignorée : 54 justes, 150 notes en trop, 22 opposés.
- **Fausses fermetures** de l'économie (l'humain ouvre, la lecture ferme, 44 lectures) : sans condition, la lecture retrouve le signe de l'humain 16 fois sur 44.
- **Écologie** : règle actuelle et règle mixte identiques (206 justes sur 226) ; sans condition, 204 notes en trop.
- **Avis** : garder la condition. L'ignorer ou la mêler à la confiance de la réponse ne retrouve pas mieux l'humain, et l'ouverture des blocs par les lecteurs est aussi stable que celle des humains entre eux. Limites : une seule relectrice pour la référence, signe seulement (pas la force), règle mixte à un seul réglage, pas de pondération douce par la probabilité de la condition.

**Étalons A14 relus (24 décembre, 27 fiches, 50 réponses).** La relecture à l'aveugle concorde avec les réponses proposées sur 46 réponses sur 50 (en acceptant les listes de réponses admises) ; `donnees/etalons_q2_a14_2027.json` est validé (`valide_le: 2026-12-24`), l'attendu devient la réponse relue et l'ancien attendu reste dans `propose` quand il a changé (10 fiches).
- **Les 4 écarts sont deux fiches, les deux sur le crédit d'impôt recherche ciblé sur les TPE-PME** (Ruffin 0620 et 0735) : lues « réduit » et « gain important », là où je proposais « inchangé » et « sans impact notable ». Les deux textes citent 3 Md€ d'économies : c'est exactement la règle d'A14 (un recentrage avec une économie chiffrée reste un gain). Mon attendu ignorait le chiffre ; la rédaction d'A14 n'est pas en cause.
- Recentrages sans montant, lus « inchangé » et « sans impact notable » : CIR sur l'industrie (Ruffin 0838), CEE (Ruffin 0696), EHPAD (Glucksmann 0308), logement social (Roussel 0502), réseaux (Retailleau 0508), produits d'épargne (Retailleau 0397), indemnisation conditionnée (Markovic 0147). Témoins « réduit » et « augmente » lus comme attendu.
- Cas limites tranchés : mix batteries outre-mer et arrêt des aides sans critères aux grandes entreprises, « réduit » ; recentrage des exonérations de cotisations, « augmente » ; CIR verdi (Tondelier 0880), « réduit » et « gain important » ; abondement ciblé du CPF, « augmente » et « coût modéré ».
- Commentaires utiles : la relectrice juge 10 Md€ par an trop élevé pour les énergies intermittentes (Dupont-Aignan 0903, jugement de réalisme, pas de classement) ; sur les produits d'épargne, un solde proche de zéro si le financement vient d'autres niches, effets indirects non chiffrés.
- **Reste** : essai payant de la rédaction d'A14 avec les lecteurs de production sur ces 27 fiches (plan gratuit d'abord, plafond à fixer), puis comptage des mesures touchées, puis codage avec les autres réécritures v8.

**Essai de la rédaction A14 (24 décembre, 0,0042 $ sur un plafond de 0,05 $, [essai_a14_2027.py](../../essai_a14_2027.py), rien d'appliqué).** Les 27 étalons validés, lus par les deux lecteurs de production sur `eco_depense` et `cout` seulement, sans condition de bloc, avec la rédaction actuelle (v8) puis la rédaction A14 ; l'arbitre n'est pas essayé. Rapport : `runs/essai_a14_2027.md`.
- **Réponses égales à l'étalon** (A14 contre v8) : `eco_depense` 22/27 contre 21/27 (drex-max) et 22/27 contre 20/27 (pplx) ; `cout` 19/23 contre 19/23 et 18/23 contre 17/23. Accord des deux lecteurs : `eco_depense` 25/27 contre 24/27, `cout` 21/23 des deux côtés. Gain net de quatre réponses sur 100.
- **18 lectures changent.** Onze deviennent justes : les recentrages sans montant (CIR sur l'industrie, certificats d'économie d'énergie, logement social) passent à « inchangé » et « sans impact notable » chez les deux lecteurs, et le CIR verdi passe à « réduit » chez pplx.
- **Sept deviennent fausses**, toutes sur des recentrages qui économisent ou dépensent sans que le texte cite de montant : exonérations de cotisations (trois), CIR verdi (trois), abondement du CPF (une, drex lit un gain). Hypothèse non vérifiée : la clause « sans montant d'économie ni de dépense cité » entre en conflit avec la consigne de `cout` « sans montant cité, estime d'après le nombre de personnes concernées », et fait basculer en « sans impact » des mesures dont l'effet est estimable.
- **À essayer avant de coder** : une clause de `cout` qui ne dépend pas de l'absence de montant (« à enveloppe constante : le texte ne dit ni qu'il économise ni qu'il dépense davantage »), puis la même lecture, de l'ordre de 0,004 $.

**Essai de la clause « à enveloppe constante » (A14b, 24 décembre, 0,0020 $ sur un plafond de 0,02 $, rien d'appliqué).** Seule l'option `sans_impact_notable` de `cout` change : « aide ou avantage recentré ou redirigé vers d'autres bénéficiaires à enveloppe constante : le texte ne dit ni qu'il économise ni qu'il dépense davantage » ; `eco_depense` garde la rédaction A14. Mêmes 27 étalons, mêmes lecteurs (54 lectures nouvelles).
- **`cout` justes** (A14b contre A14) : pplx 20/23 contre 18/23 (exonérations de cotisations et CIR verdi redeviennent des gains, comme l'étalon), drex-max 19/23 contre 19/23 (inchangé : il lit toujours ces deux fiches en « sans impact »). Une seule lecture se dégrade, l'abondement du CPF chez drex, déjà fausse avant (gain, désormais sans impact ; l'étalon est « coût modéré »).
- **Accord des deux lecteurs sur `cout`** : 19/23 contre 21/23, parce que pplx s'est corrigé et pas drex. L'écart est ce que l'arbitre aurait à trancher (non essayé).
- Bilan depuis la rédaction actuelle : `cout` pplx 17 → 20 sur 23, drex 19 → 19 ; `eco_depense` 21 → 22 et 20 → 22 sur 27. Aucune régression d'ensemble, un gain net de 6 réponses sur 100.
- **Reste** : drex-max ne suit pas la clause sur deux fiches (exonérations, CIR verdi) : essayer l'arbitre sur ces désaccords avant de décider, ou une règle sur le texte de la question de `cout` plutôt que sur l'option. Coder A14 avec les autres réécritures v8 seulement ensuite.

**Essai avec l'arbitre (24 décembre, 0,0192 $ sur un plafond de 0,03 $, rien d'appliqué).** Les désaccords des deux lecteurs (17 en tout, sur les trois rédactions) sont tranchés par l'arbitre de production (Terra, effort bas, sans les probabilités des lecteurs : le montage de l'essai de la destination). Un premier passage s'est arrêté trop tôt, la dépense du journal étant comptée deux fois dans le plafond ; corrigé, repris sans rien repayer.
- **Réponse retenue contre l'étalon** (rédaction actuelle, A14, A14b) : `eco_depense` 20/27, 21/27, 21/27 ; `cout` 19/23, 20/23, **22/23**. L'arbitre rattrape le désaccord de drex-max sur les exonérations de cotisations et le CIR verdi : avec A14b, une seule réponse de `cout` reste fausse (subventions contre la concurrence déloyale, « coût important » lu pour « coût modéré », sans lien avec A14).
- **`eco_depense`, six réponses retenues fausses avec A14**, dont trois lues pareil dans les trois rédactions (réseaux « réduit », logement social « augmente », indemnisation conditionnée « réduit » : l'étalon est « inchangé » ; ce sont des recentrages que la clause d'`eco_depense` ne fait pas lire en « inchangé »), et deux cas de sens (exonérations de cotisations, abondement du CPF) où le recentrage masque une hausse que l'étalon retient.
- Décision à prendre : coder A14 avec la clause de `cout` « à enveloppe constante » (22/23) et celle d'`eco_depense` telle quelle (gain de 1 sur 27 seulement) ou reprendre la clause d'`eco_depense` avant de coder.

**Essai de la clause d'`eco_depense` « à enveloppe constante » (A14c, 24 décembre, 0,0063 $ sur un plafond de 0,03 $, rien d'appliqué).** A14c = A14b plus trois ajouts aux options d'`eco_depense` : « inchangé » devient « aide ou avantage redirigé vers d'autres bénéficiaires ou d'autres usages à enveloppe constante : le texte ne dit pas que le total baisse ou augmente » ; « augmente » ajoute « aide ciblée qui s'ajoute à l'existant, ou exonération retirée à certains » ; « réduit » ajoute « aide ou exonération réduite, plafonnée ou supprimée pour certains, avec une économie annoncée ». Mêmes 27 étalons, mêmes lecteurs, arbitre (4 désaccords).
- **Réponse retenue contre l'étalon** (rédaction actuelle, A14, A14b, A14c) : `eco_depense` 20/27, 21/27, 21/27, **23/27** ; `cout` 19/23, 20/23, 22/23, 22/23 (inchangé, la question n'a pas bougé).
- **Lecture par lecteur** : drex-max 22/27 → 24/27, pplx 22/27 → 21/27. Accord des deux lecteurs 25/27 → 23/27 : le gain vient de l'arbitre, pas des lecteurs.
- Quatre lectures changent. Gagnées : réseaux (drex), CIR verdi (drex). Perdues ou fausses : CIR sur l'industrie (pplx lit « réduit »), exonérations de cotisations (pplx lit « réduit », l'étalon est « augmente »). Cinq réponses retenues restent fausses : CIR industrie, réseaux, logement social, CPF, et `cout` des subventions contre la concurrence déloyale.
- **Limite** : les étalons ont servi à écrire la clause, le gain de 2 sur 27 est donc optimiste et dans le bruit (un lecteur y perd). Avant de coder, contrôle sur des recentrages jamais vus (une dizaine, hors des 27), ou ne coder que la clause de `cout` (22/23 sur trois rédactions) et laisser `eco_depense` à A14.

**Essai de l'arbitre : Terra contre Gemini 4 Hydrogen (24 décembre, 0,41 $ sur un plafond de 0,60 $, [essai_arbitre_2027.py](../../essai_arbitre_2027.py), rien d'appliqué).** Les lectures de l'essai du 20 décembre (drex-max-v2 et pplx-decider-v1.2, 108 fiches, questions v8) donnent 53 fiches en désaccord et 84 litiges ; Terra et Hydrogen (OpenRouter, direct, effort bas, lots de 10) arbitrent les mêmes. Jugés sur le premier relecteur (58 questions jugeables ; la portée, calculée en v8, n'a pas de réponse humaine). Rapport : `runs/essai_q2_v8_relecture/bilan_arbitre.md`.
- **Réponses justes sur les questions en litige** (lecteur 1, lecteur 2, Terra, Hydrogen) : tout 27, 27, **34, 34** sur 58 ; sens 6, 9, 10, 10 sur 21 ; degré 9, 5, 11, 10 sur 15 ; nouveautés v8 5, 6, 10, 8 sur 12 ; **revenus 7, 7, 3, 6 sur 10**.
- **Hydrogen ne fait pas mieux que Terra** : même total (34 sur 58), un peu moins bien sur le degré et les nouveautés, mieux sur les revenus (6 contre 3). Il coûte 0,29 $ contre 0,13 $ (2,2 fois plus) et choisit presque toujours un des deux lecteurs (3 « autre » contre 10 pour Terra).
- **Sur les revenus, aucun arbitre ne fait mieux que les lecteurs** (Terra 3 sur 10, lecteurs 7 sur 10), comme le bilan du 16 novembre (arbitre 22 sur 48, drex-max 24, pplx 30). Avec 6 litiges de revenus sur 53 fiches, l'économie de ne pas arbitrer les revenus est faible ; à confirmer sur plus de fiches.
- **Limites** : 58 questions (21 de sens) ne départagent pas deux arbitres proches ; seulement 6 réponses où les humains s'accordent ; une seule relectrice pour la référence. Muse Ember 1.1 non essayé.
- **Avis** : garder Terra, pas de remplacement par Hydrogen.

**GPT-6.2 Sol ajouté à l'essai de l'arbitre (24 décembre, 0,2836 $ sur un plafond de 0,40 $, mêmes 53 fiches, même effort bas).** Prix OpenRouter en direct : 2 / 10 $ le million de jetons, le double de Terra (1 / 5) et plus que Hydrogen (1,5 / 7,5) ; coût réel 0,0054 $ par fiche contre 0,0024 $ pour Terra.
- **Réponses justes** (Terra, Hydrogen, Sol) : tout 34, 34, **29** sur 58 ; sens 10, 10, 11 sur 21 ; degré 11, 10, 8 sur 15 ; nouveautés v8 10, 8, 8 sur 12 ; revenus 3, 6, 2 sur 10. Humains d'accord : 5, 5, 4 sur 6.
- **Sol arbitre moins bien que les deux autres** (il fait à peine mieux que les lecteurs seuls, 27 sur 58) pour deux fois le prix de Terra. Il choisit un des lecteurs dans 73 cas sur 84, comme Terra (74). Pas de raison de le préférer ; Terra reste l'arbitre.

**Contrôle d'A14 sur 14 recentrages jamais vus (24 décembre, environ 0,013 $ sur un plafond de 0,04 $, `essai_a14_2027.py --controle`, rien d'appliqué).** Fiches tirées hors des 27 étalons (`donnees/controle_q2_a14_2027.json`), relues à l'aveugle par l'utilisateur (page privée, aucune réponse de référence montrée) : 7 recentrages sans montant, 4 économies ou gains, 3 autres. Rapport : `runs/essai_a14_controle_2027.md`.
- **Réponse retenue contre la relecture** (rédaction actuelle, A14, A14b, A14c) : `cout` 10/14, 11/14, **11/14**, 11/14 ; `eco_depense` 13/14 dans les quatre.
- **Clause de `cout`** : elle fait ce qu'elle doit. Les huit lectures qui changent avec A14 sont sept recentrages que la v8 lisait en gain ou en coût (CIR, alternance, cultures végétales, aides sur les premières années) et qui passent à « sans impact notable », comme la relectrice. A14b rend l'accord des deux lecteurs total (14/14 contre 11/14), sans arbitre, et ramène drex-max de 7/14 à 11/14. Une seule lecture déplace à tort vers « sans impact » (exonérations au SMIC, drex-max, corrigée par A14b).
- **Clause d'`eco_depense`** : sans effet sur ces fiches (13/14 partout) ; la v8 lisait déjà ces recentrages en « inchangé ». A14c ne gagne rien et ajoute un désaccord (pplx lit « réduit » le recentrage du CIR). Elle n'est pas retenue.
- **Ce qui reste faux** (3 réponses de `cout` et le sens d'une fiche) : l'ampleur d'une économie (plafonnement de l'allocation des hauts revenus et subventions à l'enseignement privé lus « gain important » pour « gain modéré ») et le crédit d'impôt recherche réservé à la France (lu « inchangé » et « sans impact », la relectrice y voit une économie modérée). Sans lien avec A14.
- **Décision proposée** : coder A14 avec la clause de `cout` « à enveloppe constante » (A14b) et la clause d'`eco_depense` de la rédaction A14 telle que validée, avec les autres réécritures v8 ; pas A14c.

**A14 codé (24 décembre).** `questionnaire_q2_2027.py` : `eco_depense`, option `inchange`, rédaction A14 validée ; `cout`, option `sans_impact_notable`, clause « à enveloppe constante » (A14b). Clés d'options inchangées ; la clé de cache de ces deux questions change, donc leurs lectures sont à refaire avec la passe ciblée. 555 tests OK. Spec A14 et SUIVI_PROJET à jour. **Reste** : compter les mesures touchées (lecture du texte) pour chiffrer la passe, avec les autres réécritures v8 (A12 règle A, A13) ; renotation non décidée.

**A14, mesures touchées (24 décembre, comptage gratuit).** 15 002 mesures actives lues en q2 ; `eco_depense` posée pour 8 408, `cout` pour 8 659. Vocabulaire de recentrage dans le titre de 427 mesures (274 avec `eco_depense` posée) et dans le titre ou la description de 990 : borne haute des réponses qui peuvent changer. **Il n'y a pas de passe ciblée à part** : la v8 relit toutes les mesures avec ses 48 questions, la lecture ciblée d'avant la v8 ne se relance plus. A14 ne coûte donc rien de plus ; il ne change que les clés de cache de deux questions, déjà toutes changées par la v8.

**A12 codé (24 décembre, aucun appel payant).** Question `eco_destination` en complément (`Q2.COMPLEMENTS`), hors des 48 questions : les trois lots de 16 sont pleins, et la spec voulait de toute façon une lecture seule, sur les mesures dont le budget public augmente ou réduit. Règle A dans `Q2.calculer` (`Q2.regle_destination`). Passe de production `annoter --q2 --destination` (`destination_q2_2027.py`) : plan gratuit, `--appliquer` sans appel, `--max-cost` pour lire ; elle lit le cache de l'essai, donc **4 541 des 4 569 mesures concernées ont déjà leur réponse** (28 à lire par lecteur, arbitrage d'environ 4 litiges : environ 0,01 $ au plus). Une première version manquait les 180 arbitrages de l'essai : la clé de l'arbitre contient le dictionnaire de la question, qui avait un champ de plus (`famille`) ; `DE.question()` rend maintenant la forme exacte du fichier des étalons, vérifiée par un test.
- **Contrôle en mémoire sur la base réelle** (rien d'écrit) : 4 541 destinations appliquées, 690 mesures neutralisées ; positions de 0 à 2,1 points (Attal −7,7 à −5,6, Zemmour 30,4 à 28,3, Retailleau 12,1 à 13,5, Mélenchon −37,0 à −36,3), conformes à l'essai ; ordre inchangé entre candidats à 10 mesures notées au moins (seule paire croisée : Mira Markovic et Erwan Rohou, qui a 5 mesures notées) ; l'export sort sans erreur.
- **Branchements** : la chaîne complète lance la passe après la lecture q2 (étape 3b) ; `lecture_q2_2027.appliquer` garde la destination d'un texte inchangé (et ne modifie plus le dictionnaire du résultat qu'on lui donne) ; la confiance de l'axe économie tient compte de celle de la destination. Tests : 574 OK (19 nouveaux, `tests/test_destination_q2_2027.py`).
- **Reste** : appliquer les 4 541 destinations (`--appliquer`, gratuit) au moment de la renotation, lire les 28 manquantes et les mesures devenues « augmente » ou « réduit » ; écrire la phrase de la page Méthode et l'annexe de Coulisses (`meta.questionnaire_q2` ne porte pas les compléments).

**A13 codé (24 décembre, aucun appel payant).** `questionnaire_q2_2027.py` : la question de `financement` dit qu'un financement nommé plus loin dans le passage, pour d'autres mesures, ne compte pas ; l'option `evoque` accepte des recettes nommées dans la même phrase ou le même paragraphe que la mesure, présentées avec elle comme un seul plan. Texte identique à celui des 30 étalons relus (essai du 20 décembre : 24 ou 25 réponses retrouvées sur 30, contre 19 pour la lecture publiée). Clés intactes ; la clé de cache de `financement` change. Comptage : le financement n'est posé que pour les 2 851 mesures dont le coût est une dépense chiffrée (2 600 « rien n'est dit », 37 « évoqué », 210 « désigné ») ; seules les premières peuvent monter. Pas de passe ciblée : la v8 relit tout. 574 tests OK. Les réécritures de questions A12, A13 et A14 sont codées ; reste la décision de la renotation (20 à 27 $), et A11 (libellés des repères et indicateur, gratuit) à vérifier.

**Indicateur A11 codé (24 décembre, aucun appel payant).** « Constitution ou accord international » en deux parts par candidat, pour 1 000 propositions, avec le nombre et la moyenne des candidats : révision de la Constitution ; traité, règle ou budget de l'Union européenne, accord international. `instrument` est déjà lue ; les lois organiques n'y entrent pas ; les limites (réponse d'un seul modèle, petits programmes) sont écrites sous les deux lignes et sur la page Méthode. Vérifié sur un export d'essai fait depuis la vraie base dans un dossier temporaire (base et export du projet non modifiés), fiche et page Méthode vues dans le navigateur, sans erreur de console. 574 tests OK. Restent deux libellés d'A11 différents de la spec : « public très restreint » (la spec dit « moins de 10 000 personnes » et « une ou quelques organisations ») et « (estimation) » absent du repère des 10 Md€.

**Libellés A11 codés (24 décembre, aucun appel payant).** « plus de 10 Md€ par an (estimation) » ; « moins de 10 000 personnes » et « une ou quelques organisations » à la place de « public très restreint » dès que les tailles sont lues (v8). La base actuelle n'a pas encore ces tailles : les 686 repères concernés gardent « public très restreint » jusqu'à la renotation. Vu dans le navigateur sur un export d'essai, avec une lecture v8 simulée sur une fiche dans le dossier temporaire seulement ; page Méthode à jour.

**Fusion de `pipeline-unifie` et plan de la renotation (24 décembre, aucun appel payant).** La branche avait 69 commits de retard. Six conflits (`boussole_2027.py`, `fiche.js`, `texte_lecture_2027.py` et son test, `CLAUDE.md`, `SUIVI_PROJET.md`). La fiche d'une proposition ayant été réorganisée sur `pipeline-unifie`, les apports de la v8 y sont replacés : publics au plus bas dans la ligne « Public touché », lignes des publics, de l'âge, de l'étendue et des domaines dans « Caractéristiques de la mesure ». 703 tests OK (5 ignorés) ; fiche d'une proposition et fiche d'un candidat vues dans le navigateur sur un export d'essai, sans erreur de console.

Plan de la renotation sur la base du jour : 15 193 mesures à relire par les deux lecteurs. Prix des lecteurs corrigés dans `lecture_q2_2027.py` d'après les montants facturés (plan : 13,67 $ au lieu de 31,91 $). Arbitre : le plan suppose 42 % de mesures en litige et affiche des bornes prudentes (31,91 $ en direct, 15,95 $ en batch) ; la base actuelle en a 52 %, ce qui donne environ 10 à 14 $ en batch et 20 à 28 $ en direct. Dépense attendue : 23 à 27 $ avec l'arbitre en batch.

**Fusion dans `pipeline-unifie` (24 décembre, en local).** Ni poussé, ni publié. Le dossier principal lit désormais en v8 : tant que la renotation n'est pas faite, un `mise-a-jour --complet` plafonné commencerait à relire les mesures en v8 jusqu'à son plafond. La renotation reste à lancer sur décision, avec les plafonds proposés : 16 $ pour les lecteurs, puis 22 $ pour l'arbitre en batch (dépense attendue : 23 à 27 $).
