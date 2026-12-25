# Référentiel Q2 v8 à deux juges : protocole préenregistré

Écrit le 25 décembre 2026, avant le tirage, avant toute annotation et avant tout appel de modèle. Décision d'Olivier : deux juges IA, Dot (ChatGPT) et Claude Opus 5.6, annotent chacun à l'aveugle un même lot, puis confrontent leurs preuves. Le résultat sert ensuite à comparer des lecteurs et des arbitres, famille de questions par famille de questions.

Toute modification après le tirage s'ajoute au journal en fin de page, avec sa date et sa raison. Le texte d'origine reste dans git.

## 1. Ce que le référentiel est, et n'est pas

- C'est un ensemble de jugements **documentés** : chaque réponse a un appui cité dans le texte, un motif court et une certitude.
- Ce n'est pas la vérité. Deux IA peuvent se tromper ensemble, et un accord entre elles ne prouve rien par lui-même. L'accord initial est publié à côté de chaque mesure.
- Les juges ne sont pas candidats : ni Claude Opus 5.6, ni le modèle derrière Dot ne figurent parmi les lecteurs et arbitres comparés.
- Il porte sur **ce que le lecteur reçoit**. Une fiche mal extraite est jugée telle quelle ; le diagnostic d'extraction a sa propre colonne.

## 2. Ce qui est figé

| Objet | Où |
|---|---|
| Rédaction v8 (13 conditions, 35 questions, complément `eco_destination` A12), règles, format des requêtes, consigne de l'arbitre, seuil d'ouverture | `gel_v8.json`, empreintes dans le manifeste |
| Code de lecture (questionnaire, contexte, masquage, nettoyage, arbitrage) | empreinte de chaque fichier et commit |
| Corpus : base, export, lexique, rôles, index des sens | empreintes |
| Texte exact de chaque fiche tirée, comme la production l'enverrait | `items.json` |

La v8 évaluée est celle de `pipeline-unifie` au 25 décembre : A12, A13 et A14 compris. Elle diffère de la rédaction des essais des 20 au 25 décembre pour `eco_depense`, `cout` et `financement`. La production lit en **trois appels de 16 questions** ; les essais lisaient en un appel de 48. La comparaison principale se fait au format de production.

Le questionnaire et la base ne changent pas pour ce test. Si la base évolue, les textes figés restent ceux du référentiel.

## 3. Population et exclusions

Unité : une proposition active, publiée, qui compte sur le site (ni reprise, ni incluse, ni sans mesure, ni à classer). Exclusions, dans cet ordre, chacune comptée :

1. **déjà vue** : citée dans un essai Q2, un étalon, un contrôle, une relecture humaine ou assistée, l'audit Q2 v8, le pilote de 72 fiches, le pilote de la grille des sujets, une note ou un test du projet ;
2. **quasi-doublon d'une fiche déjà vue** ;
3. **nom non masqué** : un nom de candidat ou de mouvement reste lisible dans le texte envoyé aux lecteurs (voir le journal). La fiche n'est plus aveugle, elle n'entre dans aucun lot ;
4. **défaut de texte repérable par une règle** : tableau aplati, citation coupée à 600 caractères, césure ou caractère parasite, mots collés, passage répété, texte sans rapport avec la citation (contrôle de la base). Ces fiches forment le vivier du lot « difficulté » ;
5. **quasi-doublons entre elles** : une seule fiche par grappe, tirée au sort.

Quasi-doublon : similarité de sens d'au moins 0,84 dans l'index local déjà calculé (seuil réglé sur des paires réelles, avant tirage : en dessous, ce sont surtout des propositions voisines), ou même citation. Deux fiches tirées ne partagent jamais le même passage : citations à moins de 1 200 caractères dans le même segment. Une fiche qui n'est que voisine d'une fiche déjà vue, dans le même passage, reste éligible : les retirer toutes viderait les programmes courts.

Les règles ne lisent que le texte. **Aucune réponse de modèle, aucune note publiée, aucun désaccord entre lecteurs ne sert à choisir une fiche.** Le thème utilisé est celui de l'extraction, envoyé tel quel aux lecteurs. Le sujet, classé par Terra, ne sert qu'à décrire la couverture après coup.

Limite acceptée : les exclusions retirent davantage de fiches aux petits programmes, très relus depuis novembre. Le référentiel décrit donc la population restante.

## 4. Tirage

Graine `20261225`. 180 fiches principales, jamais mélangées au pilote ni au lot de difficulté.

| Composante | Développement | Confirmation | Total |
|---|---|---|---|
| **P, probabiliste** : tirage systématique sur la population triée par candidat puis thème ; même chance pour chaque fiche | 72 | 36 | 108 |
| **E, enrichie** : 12 domaines du texte, 6 fiches chacun | 48 | 24 | 72 |
| Total | 120 | 60 | 180 |

Domaines de E, du plus rare au plus courant ; une fiche appartient au premier qu'elle remplit : droits selon le statut, alliances, défense, mœurs et libertés, police et peines, étrangers, Europe et international, institutions, montant chiffré, revenus des ménages, orientation vague, mesure composée ou à contreparties. Les deux derniers visent l'ambiguïté. Les mots-clés sont dans `referentiel_q2_2027.py` ; un faux positif est utile, il teste la fausse ouverture.

La confirmation est tirée dans chaque composante : une fiche sur trois consécutives pour P, deux sur six par domaine pour E. Chaque fiche garde sa probabilité de tirage. P et E sont toujours présentés séparément ; un total n'est donné que repondéré.

- **Pilote** : 12 fiches à part, pour essayer les consignes et le format. Elles ne serviront ni à choisir un modèle ni à confirmer. Leur composition reste dans le dossier privé, pour ne pas orienter les juges.
- **Difficulté** : 12 fiches du vivier des textes défectueux, lues et comptées à part.

**Précision attendue**, d'après les essais précédents : un écart entre deux modèles est connu à environ ± 3 points sur 120 fiches et ± 5 sur 60 (toutes questions, hors blocs fermés). Par famille ou par axe, la marge est bien plus large.

## 5. Dossiers et aveugle

- `partage/` : [consignes](referentiel_q2_v8_2027/CONSIGNES.md), questionnaire, lots publiés, gabarits vides, vérificateur, manifeste. C'est tout ce qu'un juge doit ouvrir.
- `prive_ne_pas_ouvrir/` : base de sondage, correspondances, sel des identifiants, lots à venir, gel complet. Un juge n'y entre pas avant la clôture.
- Identifiants aléatoires, salés. Aucun nom, aucune adresse, aucune date, aucun numéro de page, aucune réponse, aucun nom de modèle. L'ordre est celui des identifiants.
- Le masquage est celui des lecteurs. Un engagement célèbre peut rester reconnaissable : le juge le signale (`auteur_reconnu`), et l'analyse est refaite sans ces fiches.
- La confirmation reste scellée : ses lots ne sont publiés qu'après la clôture du développement ; leurs empreintes sont déjà dans le manifeste.
- Le juge Claude travaille dans une session neuve, ouverte sur une copie de `partage/` **hors du dépôt**. Dans le dépôt, une session charge d'elle-même `CLAUDE.md` et la mémoire du projet, où figurent des résultats de modèles.

## 6. Notation

Les textes, les questions et les options sont ceux des lecteurs, sans règle ajoutée. Le juge répond aux 13 conditions, puis aux questions des blocs ouverts. Une question d'un bloc fermé vaut `null`.

- **Certitude** : `sure`, `probable`, `incertaine`. Une réponse incertaine donne l'autre option défendable.
- **Appui** : extrait exact du texte reçu. Obligatoire pour ouvrir un bloc et pour toute réponse autre que l'option « rien de particulier » (inchangé, non concernée, non financé…).
- **Bloc fermé sans certitude** : le juge répond quand même aux questions du bloc, dans `si_ouvert`. Ces réponses sont scellées avec le reste. Sans cela, un bloc rouvert pendant le dialogue n'aurait qu'un avis indépendant.
- **Abstention** : `indetermine`, avec un motif. Elle n'est jamais convertie en réponse.
- **Extraction** : `saine`, `douteuse` ou `inexploitable`, avec un motif, sans changer la réponse au questionnaire.
- **Texte suffisant** : `oui`, `en_partie`, `non`, et ce qui manque.

## 7. Scellés et confrontation

1. Chaque juge garde son fichier chez lui, le vérifie, puis dépose seulement son **sceau** (empreinte SHA-256) dans `partage/sceaux/`.
2. Les fichiers ne s'échangent que lorsque les deux sceaux sont là. Un fichier qui ne correspond plus à son sceau est refusé.
3. Statut de chaque réponse :
   - **consensus initial** : même réponse, appui valable des deux côtés quand il est exigé ;
   - **à discuter** : réponses différentes, abstention d'un seul, ou accord sans appui valable ;
   - contrôle des accords : 10 % des consensus initiaux, tirés au sort, sont rediscutés comme les autres. Si plus d'un sur dix change, toute la famille est relue.
4. Dialogue en deux tours au plus. Au premier, chacun écrit son argument sans lire celui de l'autre ; au second, chacun maintient ou change. Un changement cite un mot du texte ou de l'option, jamais l'accord ou l'insistance de l'autre.
5. Issue : **consensus après dialogue** ou **indéterminé**. Un consensus n'est jamais forcé et personne ne tranche à la place des juges. Un avis d'Olivier serait noté dans une colonne à part.
6. Tout est gardé : réponses brutes, révisions, raisons, statut. Rien n'est réécrit.
7. L'extrait étendu de la source n'est ouvert qu'après les deux sceaux. Il alimente la colonne `diagnostic_extraction`, jamais la référence.

**Les références des 180 fiches, confirmation comprise, sont closes avant le premier appel payant.** Aucun juge ne peut donc être influencé par une réponse de modèle.

Accord insuffisant : une famille où les juges ne donnent pas la même réponse au départ dans au moins 60 % des cas utiles ne sert pas à décider. Elle est décrite.

## 8. Comparaison des modèles

**Candidats lecteurs** : drex-max v2, pplx-decider v1.2, Jev 1.16.0, Solon 1.0. **Arbitres** : Terra et Muse Ember 1.1, effort bas. **Témoin** : la production actuelle, drex-max v2 et pplx v1.2 avec Terra.

**Familles**, mesurées séparément :

| Famille | Contenu |
|---|---|
| Ouverture | les 13 conditions |
| Sens | les 13 questions de direction |
| Portée | les deux tailles de public |
| Degré | ajustement, notable, rupture |
| Revenus | les cinq classes, le statut des ménages |
| Dispositif | levier, instrument, coût, financement, engagement chiffré |
| Descriptif | âge, étendue, domaines, voie de l'écologie, objet institutionnel, protection contre les discriminations, destination de l'argent |

**Mesures.** Une chaîne est jugée entière : un bloc fermé à tort perd ses sous-réponses, et elles comptent comme perdues.

- Ouverture : rappel, précision, omissions, fausses ouvertures, par bloc.
- Sous-questions utiles (bloc ouvert dans la référence) : justes, fausses, perdues par bloc fermé. À part, la justesse quand le bloc est ouvert des deux côtés.
- Axes recalculés par la formule publique : signe opposé (15 points au moins de chaque côté), note manquante, note en trop, écart moyen.
- Échelles : écart en crans pour le degré, le coût et les revenus.
- **Erreurs critiques** : signe opposé sur un axe, gain lu pour une perte chez une classe de revenu, axe noté alors que la référence n'en touche aucun.
- Réponses invalides, délai, coût réel par fiche.
- Écarts **appariés par fiche**, intervalle à 95 % par rééchantillonnage des fiches (2 000 tirages), P et E séparés, repondérés pour le total.

Les réponses indéterminées sont exclues et comptées. Analyses de sensibilité : consensus initial seul ; toute réponse défendue par un juge acceptée ; sans les fiches douteuses ; sans les auteurs reconnus.

**Déroulé.**

1. Développement : les quatre lecteurs, puis les arbitres sur les litiges de la paire actuelle et de deux autres paires au plus. Les routages par famille (lecteur seul, moyenne des probabilités, paire arbitrée) sont comparés par validation croisée sur les fiches. À moins d'une erreur type du meilleur, on garde le plus simple.
2. On écrit et on scelle **deux systèmes au plus** à confirmer, en plus du témoin.
3. Confirmation : une seule passe sur les 60 fiches, sans réglage. Correction de Holm pour les deux comparaisons.

**Règle de décision**, fixée maintenant. Un système remplace le témoin si, sur la confirmation :

- le gain est d'au moins 3 points sur l'ouverture (moyenne du rappel et de la précision) ou sur le sens en chaîne entière, et son intervalle exclut 0 ;
- aucune des deux ne perd plus de 5 points (borne basse de l'intervalle) ;
- il ne fait pas plus d'erreurs critiques ;
- P et E vont dans le même sens.

Sinon, on garde le témoin et on dit ce qui reste inconnu. Le score global est affiché, jamais décisif. Une famille avec moins de 30 réponses de référence ou moins de 15 fiches reste descriptive : deux ou trois exemples ne prouvent rien.

## 9. Garde-fous

Aucun appel payant sans plafond écrit d'Olivier, une enveloppe par phase, réservation du coût maximal avant chaque appel, cache neuf, reprise sans repayer. Aucune écriture dans la base, l'export ou les caches existants. Ni fusion, ni envoi, ni déploiement.

## 10. Journal

- **25 décembre 2026** : protocole écrit. Avant cette date, seuls les textes ont été explorés, pour régler les seuils de défaut et de doublon.
- **25 décembre 2026, premier lancement arrêté** : le contrôle de fuite a trouvé un nom de mouvement dans une fiche. Aucun fichier n'a été écrit et aucune fiche n'a été regardée, sauf l'extrait qui portait le nom. Cause, dans la chaîne de production : le `lexique` n'est jamais masqué, et le nettoyage recolle après le masquage un nom coupé en fin de ligne. Une exclusion par règle est ajoutée (« nom non masqué ») ; la graine ne change pas, la population si, donc le tirage aussi.
- **25 décembre 2026, tirage fait** (commit `98b4717`), 204 fiches, 17 lots, empreintes dans `manifeste.json`. Seul le lot pilote est publié.
- **25 décembre 2026, correction de l'entrée sur le premier lancement** : le nom trouvé était un homonyme, « la Convention de Genève » dans un `lexique`, et non le mouvement La Convention. Sur les 52 fiches écartées par cette règle, 9 montrent un vrai nom (« Rassemblement National », recollé après le masquage) et 43 des homonymes (Convention de Genève 33, « renaissance » 7, « reconquête » 3). Écarter ces 43 fiches était inutile, mais elles font 0,4 % de la population restante, dont 33 avec le même lexique. **Le tirage est gardé** : le refaire après l'avoir vu serait pire que cette perte. La fuite des 9 fiches est un défaut du masquage de production, à corriger après le test et avant la renotation.
- **25 décembre 2026, analyses ajoutées avant toute annotation** : chaque système est aussi mesuré contre les réponses scellées de chaque juge pris seul, parce que Terra et Dot viennent du même éditeur ; une famille dont un contrôle sur dix a changé est relue une seule fois par lot.
- **25 décembre 2026, pilote clos** : [bilan et limites](referentiel_q2_v8_2027/pilote.md). Il reste hors de toute décision. La session du juge Claude était dans le dépôt, contrairement au point 5.
- **25 décembre 2026, avant le lot 01** : [gel maintenu](referentiel_q2_v8_2027/gel.md), sans changement de sens. Ajouts de procédure : un dossier isolé par juge et par lot, une conversation neuve par lot, une recherche de l'erreur commune sur les accords rediscutés, une règle d'arrêt sur les conditions indéterminées, et le lot difficile compris dans la clôture du développement. [Conduite des lots](referentiel_q2_v8_2027/organisation.md).
- **25 décembre 2026, après-midi, lots suspendus** : Olivier juge la définition de `a_eco` trop floue pour annoter. Le lot 01 est retiré ; aucun juge ne l'avait ouvert (dossiers identiques à l'envoi, aucun retour, aucun sceau). [Amendement A15 proposé](referentiel_q2_v8_2027/a15/amendement.md), non validé. Le tirage, la confirmation et le pilote ne changent pas.
- **25 décembre 2026, sens de A15 validé** : Olivier retient D1 à D4. Un résultat sans levier ne compte pas, sauf un droit social promis ; un coût non annoncé ne compte pas ; l'argent annoncé compte dans tous les domaines ; reprendre un service existant en gestion publique change la propriété, pas la dépense. La [règle de calibration](referentiel_q2_v8_2027/a15/calibration.md) est écrite avant le tirage des fiches.
- **25 décembre 2026, fiches de calibration tirées** (après le commit `eeaad6b`, qui fixe la règle) : 24 fiches et 24 de réserve, 15 auteurs, 17 thèmes, aucune du tirage principal ni de ses passages. Tirage refait à l'identique. Empreintes SHA-256 : `tirage.json` 6fbe8747777a0e7a630e2e379a2bbd8679183131eabf4e1216c03e056717cd00, `items.json` 2af3b11d0df3d31ac02dc090980779a81b61580cfa1fceb8b90e9babee28493d. Aucun dossier ouvert aux juges : la rédaction reste à confronter à celle de Dot.
- **25 décembre 2026, rédaction de A15 arrêtée** : trois précisions de Dot intégrées avant toute ouverture (droit social reconnu, contre-exemple « garantir un médecin à chacun », volume « étayé par le texte » quand seule la gestion change). Même sens, même formule, mêmes options. Un étalon ajouté (B11). Le tirage était déjà fait et n'a pas bougé.
- **25 décembre 2026, calibration ouverte** (rédaction : commit `05a959a`) : deux dossiers par juge, `D:\Temp\juge-<dot|claude>-q2-v8\calibration-1a` puis `calibration-1b`, chacun dans une conversation neuve. Ordre des textes tiré au sort, inversé entre les juges et gardé fermé jusqu'aux quatre sceaux. Empreinte SHA-256 de `envoi-1.json`, qui le contient : 3c98b72481d80eb4d56a872d5e652850638b3488c663ae5d290ec657c21ad0db.
- **25 décembre 2026, calibration série 1 comparée** après les quatre sceaux : trois critères sur quatre remplis, donc [non réussie](referentiel_q2_v8_2027/a15/resultats_serie_1.md) (22 accords avec le nouveau texte, 24 avec l'ancien). Sceaux SHA-256 : Dot 1a et 1b déposés à 12:47:53 et 12:48:53 UTC ; Claude 1a 989ddff21a7ba59be28df474aa4434982b01a61500835360bfdd0378c646d838, 1b f305b74f7047b58df8fe84513f864886f356977cf8de5626c1eae8e84f1ebc87. La réserve reste fermée, aucune version n'est gelée.
- **25 décembre 2026, unique réécriture de A15** : trois retouches limitées aux deux ambiguïtés de la série 1 (condition générale d'accès, passage de gestion et création d'une activité publique, règle de discipline ou de gouvernance). D1 à D4, A12, les quatre critères et la réserve ne changent pas ; aucune fiche de la réserve n'a été consultée. Dot confirme que ses deux lectures étaient des conversations indépendantes, lancées en parallèle.
- **25 décembre 2026, réserve ouverte** (rédaction 2 : commit `3e40201`) : dossiers `calibration-2a` et `calibration-2b` chez chaque juge, nouvel ordre tiré au sort, inversé entre les juges et fermé jusqu'aux quatre sceaux. Empreinte SHA-256 de `envoi-2.json`, qui le contient : 5c8750562d3d850d231ce80a246a56d6ae673ecc66bb68464d42ed7c0cae772a.
- **25 décembre 2026, calibration série 2 comparée** après les quatre sceaux : quatre critères sur quatre, [réussie](referentiel_q2_v8_2027/a15/resultats_serie_2.md) (24 accords avec le nouveau texte, 23 avec l'ancien). Retours, SHA-256 : Dot 2a 133b2d0e27b79a8962980a267a9e38911cfcda14ac0364bb6e84684916d3f86f, 2b 906c9e28258bad5398f2b4ff870ea4a2154ab7c20ee1e060526778fb8906f2b0 ; Claude 2a 38aa44c71f033a7ec72a2de43e66863ed5efc65b4f0b20c992c299d0dd29100d, 2b 7dfd264ad210cdf305af8f544c71dee3f7d11a807d84a481ad8f1e7d18dfc3cf. Aucune version gelée, lots toujours suspendus.
- **25 décembre 2026, version avec A15 gelée** (accord d'Olivier ; commit `7382a96`, méthode `essai-q2-v8-a15`, questionnaire 98b0a26bfe42e93939ec52aa1a5e9db72c15bd48b2f8fbac6ec8a2bf2b4c0d99). Seuls `a_eco` et une option d'`eco_depense` changent, mot pour mot ceux de la série 2. Les 16 lots sont refaits par `refaire` dans `runs/referentiel_q2_v8_a15/` : tirage, textes, identifiants et répartition repris tels quels, 180 fiches et 12 fiches difficiles, aucune fiche de calibration. Le pilote reste attaché à la v8 d'origine, contrôlée intacte ; son contrôle complet se rejoue depuis le commit `40eaeb8`. [Manifeste](referentiel_q2_v8_2027/a15/manifeste.json). `lot-01` préparé pour les deux juges, confirmation scellée.
- **25 décembre 2026, deux corrections du banc, avant tout appel payant.** Ni la règle de décision, ni le questionnaire, ni les fiches, ni une référence ne changent ; les fichiers gelés sont intacts.
  1. **Lot difficile.** La lecture de ses références s'arrêtait, car ses 12 fiches n'ont pas de probabilité de tirage. Elles se lisent maintenant, et se décrivent à part : comptes et taux, sans intervalle, ni écart, ni décision. Le programme refuse de les mêler à un choix de modèle, à un total repondéré ou à la confirmation. C'est la section 4 appliquée : le choix par validation croisée porte sur les 120 fiches de développement.
  2. **Prix de l'arbitre.** Chaque requête aux arbitres fixe le fournisseur (OpenAI pour Terra, Meta pour Muse Ember) et un prix maximal. Une requête sans ces limites est refusée avant tout envoi, et un écart de facture ou de fournisseur arrête le lancement. Terra facture 1,25 $, et non 1 $, le million de jetons d'entrée, car il les écrit en cache : vu sur les 9 lots déjà payés, et compté dans la réservation. Le texte, les options et l'effort envoyés à l'arbitre ne changent pas.
- **25 décembre 2026, les 16 lots sont clos** : 192 fiches. Développement et lot difficile engagés avant l'ouverture de la confirmation. Les 16 références ont été refaites à l'identique depuis les retours scellés ; [bilan et empreintes](referentiel_q2_v8_2027/a15/cloture.md). La famille des revenus reste sous 60 % d'accord initial : descriptive seulement, comme prévu en section 8.
- **25 décembre 2026, banc prêt, avant tout appel payant** : lecture en trois appels, phases, garde-fous et devis dans [banc.md](referentiel_q2_v8_2027/banc.md). Sept points que le protocole laissait ouverts y sont fixés avant la première lecture : choix des deux autres paires, deux propositions au plus, ordre de simplicité, usage d'`eco_destination`, blocs en conflit, confirmation inutile sous 3 points de gain, arbitrage illisible. Questionnaire, tirage, références et règle de décision ne changent pas.
- **25 décembre 2026, phase 1 faite** (accord écrit d'Olivier, plafond 0,50 $ ; code : commit `f28f9cb`) : 2 112 appels, 0,2222 $, 528 lectures valides sur 528. La règle écrite d'avance désigne les deux autres paires à arbitrer : pplx et Jev, pplx et Solon. Les justesses calculées pour ce choix n'ont pas été affichées. [Détail et devis de la phase 2](referentiel_q2_v8_2027/banc.md).
