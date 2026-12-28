# Prévol de la renotation (q2 v8, puis q3)

27 décembre 2026. Simulation à blanc sur la base du 25 décembre : aucun appel, aucun débit, aucune écriture en production. Branche `prevol-renotation`, depuis `pipeline-unifie` `1cb0c4d`.

> **Suite, même jour** : le code a été fiabilisé, voir [fiabilisation_renotation_2027.md](fiabilisation_renotation_2027.md). Ce rapport garde l'état contrôlé par Dot (`75137ae`) ; seules les lignes 7 à 9 de la liste GO / NO-GO sont à jour. La commande `repeter` est passée dans `simulation_q2_2027.py`, et l'empreinte du manifeste a changé avec le masquage.

## Verdict : NO-GO aujourd'hui

- **La grille n'est pas arrêtée.** Le pilote des revenus attend les deux lois pour 2027, les trois dimensions attendent le dépouillement humain, l'amendement q3 n'est ni écrit ni testé d'un seul tenant.
- **Les lecteurs ne sont pas choisis.** Le système scellé n'a que des résultats de développement ; sa confirmation n'est pas autorisée.
- **Le code de lecture ne tient pas 14 des 16 garanties demandées** : plafond avant chaque appel, réponse payée jamais redemandée, base d'avant gardée, rien d'appliqué avant la fin. Ces corrections ne dépendent ni de la grille ni des modèles : elles peuvent commencer maintenant.

À titre d'ordre de grandeur, pour les 15 628 mesures avec la grille v8 : environ **13 $** avec le système scellé (12 à 23), **22 $** avec les modèles en service et l'arbitre en batch (19 à 33), **34 $** avec l'arbitre en direct (28 à 51). Les revenus de q3 ne sont pas compris.

## Prêt ou hypothétique

| Sujet | Prêt, vérifié ici | Encore hypothétique |
|---|---|---|
| Inventaire | 15 628 mesures à lire, texte exact reconstruit par le code de production, empreinte par mesure | Le nombre changera à la prochaine collecte, et 996 textes avec la correction du masquage |
| Coût des lecteurs | Octets exacts des requêtes ; le calcul retombe sur le coût facturé au banc (0,000543 $ par mesure pour drex, 0,000232 $ pour pplx) | Prix du 25 décembre, non relus ; versions retirées sans préavis chez CheaperInference |
| Coût de l'arbitre | Jetons par fiche mesurés sur 519 arbitrages | Part des litiges : 132 fiches seulement, d'où l'écart entre bas et haut |
| Batch Terra, Terra et Muse chez CheaperInference | — | Prix de catalogue, jamais facturés ici |
| Grille | v8 (48 questions et la destination) dans le code ; A15 gelée sur sa branche, fusion sans conflit | A15 jamais essayée avec l'arbitre de production ; tout q3 |
| Moteur borné et reprenable | Joué sur 400 vraies mesures et deux systèmes, avec coupures, délais et plafond atteint : 8 contrôles sur 8 | Pas branché sur les vrais fournisseurs ; à porter dans le code de lecture |
| Retour arrière | Rejoué sur une copie, identique à l'octet près | Pas encore protégé en production (rotation des copies) |
| Routage par question | Résultats de développement par famille | Aucun choix confirmé |

## 1. Questionnaire : ce qui est intégré, ce qui attend

- **Dans `pipeline-unifie`** : méthode `essai-q2-v8`, changements A1 à A14, 13 conditions et 35 questions en trois appels de 16, plus `eco_destination` en complément. **La base n'a aucune lecture v8** : elle est en v5 (10 511 mesures) et v7 (4 683).
- **A15**, sur `referentiel-q2-v8` (`7382a96`) : `a_eco` réécrite, `eco_depense`, consigne. C'est la version lue par le banc et la calibration A16. Fusionner la branche change aussi la méthode, donc toutes les clés : à faire au moment du lancement, pas avant. Texte plus long de 1,6 %, soit 0,13 à 0,17 $ de plus.
- **q3**, décidé mais pas dans la grille : texte de `degre` accepté ; `eco_marche` (clause sur les quotas et obligations d'offre non testée) ; gel d'un montant indexé (à tester) ; revenus reconçus (public, sens et table publique) ; patrimoine affiché à part. Portée, autorité et libertés gardent A15.
- **Trois dimensions v0.2** (pouvoir local, accès sous condition, culture commune) : 71 cas en dépouillement humain ; recommandation provisoire, ne pas les déployer.
- **À publier avec la grille** : page Méthode, annexe de Coulisses, pages de relecture (A12 et A15 absentes aujourd'hui).
- **À régler avant** : « vague » et « peu important » se confondent à deux endroits, la jauge « Statu quo » (`web/constellation/etat.js`) et jusqu'à 20 points d'importance (`base_2027.importance_structurelle`).

Une seule renotation doit porter tout cela : relire pour v8 puis pour q3 coûterait deux fois.

## 2. Inventaire

15 835 mesures : 15 263 actives, 365 non reprises, 118 rejetées, 89 remplacées. **15 628 à lire** (actives et non reprises). Aucune lecture v8 déjà payée n'est réutilisable, aucun texte en double, aucun passage manquant.

| Rôle dans l'export | Mesures | | État de la note actuelle | Mesures |
|---|---:|---|---|---:|
| Comptent dans les positions | 14 014 | | Sur un texte antérieur | 10 761 |
| Reprises ailleurs | 702 | | Sur le texte courant | 4 433 |
| Incluses dans une autre | 310 | | Sans note | 434 |
| Sans mesure | 168 | | | |
| À classer | 58 | | | |
| En attente, non publiées | 376 | | | |

- **Deux notes sur trois portent sur un texte qui a changé depuis**, surtout par la réextraction (10 117 mesures).
- **541 propositions publiées sont en révision** : l'export garde leur ancienne note même après la renotation, tant que personne ne valide leur texte.
- Quatre absences de direction sont comptées à part, sur la base car l'export ne porte qu'un vide pour les trois premières. Exemple sur l'économie aujourd'hui : 434 non lues, 6 665 hors sujet, 1 909 sans note (sujet ouvert, aucune réponse ne donne de direction), 59 neutres, 6 561 orientées.
- Détail par candidat, méthode et nature : [prevol.json](prevol_renotation_2027/prevol.json). Le manifeste mesure par mesure (identifiant, lot, version, empreinte du texte) se refait en 72 secondes ; empreinte d'ensemble `6d58c08f…e921`.

## 3. Devis

En dollars, 15 628 mesures, grille v8. Bas, central, haut : part des litiges, relances, et prix sans remise dans le cas haut.

| Système | Lecteurs | Arbitre | Bas | **Central** | Haut |
|---|---:|---:|---:|---:|---:|
| Scellé : pplx + jev, arbitre Muse | 9,53 | 3,35 | 12,04 | **12,88** | 22,64 |
| En service : drex + pplx, Terra en batch | 12,34 | 9,27 | 18,78 | **21,61** | 33,12 |
| En service, tout CheaperInference (interdit par le code) | 12,34 | 12,05 | 20,75 | **24,39** | 35,17 |
| En service : drex + pplx, Terra en direct | 12,34 | 21,59 | 27,52 | **33,93** | 50,61 |
| En service, tout OpenRouter | 19,14 | 21,59 | 34,25 | **40,73** | 54,94 |
| pplx + jev, Terra en direct | 9,53 | 34,63 | 36,53 | **44,16** | 70,01 |

« Lecteurs » comprend la destination. Lire seulement les 14 014 mesures qui comptent retire environ 10 % (scellé : 11,56 $ ; Terra en batch : 19,39 $). Je conseille de tout lire : un rôle peut changer, et des méthodes mélangées se comparent mal.

**Hypothèses.** Litiges : 48 % des mesures avec drex et pplx (39 à 56), 77 % avec pplx et jev (69 à 84) ; 52 % des mesures actuelles ont été arbitrées. Relances : 1 % des lectures et 3 % des arbitrages au central, 5 et 10 % au haut. Destination : 31 % des mesures (28 à 38). Cache des fournisseurs : aucune économie comptée, et le surcoût d'écriture en cache de Terra est compris (1,25 $ au lieu de 1 $). Batch : non annulable.

**Recoupement avec le réel.** La renotation v5 a payé l'arbitre 10,29 $ en batch pour 5 809 mesures, soit 0,0018 $ chacune, avec un arbitre qui relisait alors toute la fiche. À ce tarif, l'arbitre en batch coûterait 13,30 $ au lieu de 9,27 $, et l'ensemble 26 $ au lieu de 22 : dans la fourchette, mais au-dessus du central.

**Par famille de questions**, cas central. Les lecteurs sont répartis selon la longueur des questions, l'arbitre selon les questions qu'il reçoit : c'est une approximation.

| Famille | Part du texte | En service, lecteurs | dont Terra direct | Scellé, lecteurs | dont Muse |
|---|---:|---:|---:|---:|---:|
| Ouverture (13 conditions) | 24 % | 2,90 | 0 | 2,24 | 0 |
| Sens | 23 % | 2,81 | 6,36 | 2,17 | 1,20 |
| Revenus | 19 % | 2,28 | 9,27 | 1,76 | 1,02 |
| Descriptif | 16 % | 1,98 | 0 | 1,53 | 0 |
| Dispositif | 11 % | 1,34 | 0 | 1,03 | 0 |
| Degré | 4 % | 0,46 | 1,99 | 0,35 | 0,23 |
| Portée | 3 % | 0,36 | 3,97 | 0,28 | 0,90 |

Une question de plus dans un appel existant coûte environ 0,20 $ pour tout le corpus. En revanche, **les revenus de q3 lus par un modèle de texte** seraient d'un autre ordre : 16 $ avec Muse, 26 $ avec Luna, 260 $ avec Terra pour 13 694 mesures, d'après le protocole du pilote. C'est le plus gros inconnu du budget, et le pilote sert à le lever.

**Durée.** Le code actuel fait un appel à la fois : environ 39 heures pour les lecteurs seuls. À 12 appels simultanés, comme au banc, environ 11 heures. Le contrôle du plafond relit en plus tout le journal à chaque mesure : jusqu'à 40 heures de plus sur un run entier.

## 4. CheaperInference ou OpenRouter

Prix par million de jetons d'entrée, puis de sortie. « Facture » : prix payé par nos appels à cette date. « Catalogue » : lu ce jour-là, jamais payé. **Aucun prix n'a été relu pour ce prévol** : tous sont à vérifier le jour du lancement.

| Modèle | CheaperInference | OpenRouter | Équivalence |
|---|---|---|---|
| drex-max | 0,04, payé 0,035 (`v2`, facture 25/12) | 0,06 (facture 14/12) | **Non.** Fin novembre, `v1.1` et le modèle d'OpenRouter ne s'accordaient sur le sens que pour 158 mesures sur 250 ; `v2` pas comparée |
| pplx-decider v1.2 | 0,02, payé 0,015 (facture 25/12) | 0,02 (facture 13/12) | Proche : même sens pour 217 mesures sur 250, l'écart venant sans doute du format |
| jev 1.16.0 | 0,042, payé 0,021 (facture 25/12) | Non documenté | — |
| Terra 6.1 | 0,65 et 3,25 (catalogue 14/12) | 1,25 et 5 (facture 26/12) ; batch 0,50 et 2,50 (catalogue 14/12) | Jamais comparés |
| Muse Ember 1.1 | 0,07 et 0,34 (catalogue 19/12) | 0,07 et 0,35 (facture 26/12) | Jamais comparés |

- **Lecteurs** : CheaperInference coûte environ 35 % de moins (12,34 contre 19,14 $), mais la remise n'est pas garantie et `v1.1` et `v1.2` ont été retirées sans préavis. Un run commencé avec une version doit pouvoir s'arrêter proprement si elle disparaît, sans finir avec une autre.
- **Arbitre** : le garder chez OpenRouter. Le format de réponse imposé n'est pas documenté chez CheaperInference, et le code l'y interdit. Avec Muse, l'écart est d'un centième de dollar par million de jetons de sortie. Avec Terra, le batch d'OpenRouter est moins cher que CheaperInference, sur les deux prix de catalogue.
- **Débit** : aucun refus pour excès d'appels chez CheaperInference sur 4 021 appels, contre 502 chez OpenRouter pendant les essais et la renotation v5.
- Chez OpenRouter, Terra varie de 0,5 à 2 $ selon l'hébergeur : il faut imposer le fournisseur et un prix maximal.

## 5. Routage par question

**Ce que montrent les essais.** Banc A15, 120 fiches de développement, deux juges IA pour référence, en % de réponses justes. Ce n'est pas une confirmation.

| Famille | En service | Scellé | Meilleur résultat de développement | Ce qu'on peut en faire |
|---|---:|---:|---|---|
| Ouverture | 87,9 | 90,0 | pplx + jev, 90,9 | Candidat, à confirmer |
| Sens | 84,5 | 89,7 | scellé, 89,7 | Candidat, à confirmer |
| Portée | 64,4 | 78,6 | jev seul, 83,5 | Piste : ne pas arbitrer la portée |
| Degré | 83,3 | 82,7 | pplx + jev avec Terra, 87,7 | Le texte change en q3 : à remesurer |
| Dispositif | 78,1 | 85,0 | solon, 87,2 | Candidat, à confirmer |
| Descriptif | 87,0 | 88,0 | jev seul, 97,0 | Candidat, à confirmer |
| Revenus | 73,4 | 68,5 | pplx + jev avec Terra, 75,9 | **Aucun routage** : les juges eux-mêmes sont d'accord à moins de 60 % |

- Un routage par famille a déjà été essayé au banc : gain trop faible pour justifier une confirmation (+3,0 points sur l'ouverture, +2,8 sur le sens). **Le seul système scellé est uniforme.**
- **Router ne supprime aucun appel de lecture** : chacun des trois appels mélange plusieurs familles, et les redécouper change les réponses. L'économie ne vient que de l'arbitre : ne pas arbitrer la portée retirerait 0,90 $ avec Muse, 3,97 $ avec Terra.

**Règles proposées, valables quel que soit le choix des modèles :**

1. **Blocs liés, une seule source par bloc** : les trois questions d'économie ; autorité, libertés et égalité ; les deux tailles de public ; les classes de revenu et le statut. On ne compose jamais un bloc avec les réponses de deux modèles.
2. **L'ouverture décide d'abord.** Si la condition est fausse, les réponses du bloc ne comptent pas, même données. Si la source du bloc n'a pas ouvert un sujet que la source d'ouverture a ouvert, le bloc entier part à l'arbitre.
3. **Désaccord** : un seul arbitrage, avec les deux réponses anonymes. Arbitrage peu sûr ou réponse nouvelle : file de validation humaine.
4. **Pas de dialogue entre lecteurs** : deux essais, aucun gain.
5. **L'accord n'est pas une preuve** : 58 des 93 erreurs du système scellé sont des accords. Un échantillon d'accords doit être relu, pas seulement les litiges.

## 6. Ce que le code garantit aujourd'hui

`python prevol_renotation_2027.py constats` essaie chaque propriété sur le vrai code, avec des réponses inventées. Une correction fait passer le constat à « tenu ». **2 tenues sur 16** : la clé distingue modèle, fournisseur, texte et contexte ; les réponses précédentes restent dans l'historique.

| | Défaut | Où | Correction |
|---|---|---|---|
| **Argent** | | | |
| 1 | Plafond contrôlé par mesure ou par lot, sur un coût moyen | `decisions_2027`, `contexte_2027` | Réserver le coût maximal avant chaque appel (`Banc`, `Depenses` et `borner`, déjà écrits sur `dialogue-decision`) |
| 2 | Une panne au 3e appel perd les deux réponses payées | `decisions_2027.lire_direct` | Écrire chaque réponse dès sa réception |
| 3 | Un délai dépassé compte pour 0 $ | `update_corpus_2027.journal_cost` | Compter la réserve entière |
| 4 | Pas de prix de secours pour `drex-max-v2` | `decisions_2027.TARIFS_CI` | Refuser un modèle sans prix |
| 5 | Batch accepté sur un coût moyen, et non annulable | `commun_2027.batch_submit` | Comparer le maximum au plafond |
| 6 | Fournisseur et prix maximal de l'arbitre non imposés | `arbitrage_q2_2027.requete` | Les fixer dans la requête |
| **Données** | | | |
| 7 | La base d'avant disparaît : 5 copies gardées, 2 places déjà prises | `base_2027.ecrire_json` | Copie nommée hors rotation, vérifiée |
| 8 | Une partie lue est appliquée puis exportée : anciennes et nouvelles notes mélangées | `boussole_2027.cmd_lecture_q2` | N'appliquer qu'à la fin, en une fois |
| 9 | Changer de lecteur en route n'est pas vu | `lecture_q2_2027.a_lire` | Comparer aussi les modèles |
| 10 | L'ancienne annotation perd les arbitrages, les divergences, les lecteurs et la version du texte | `lecture_q2_2027.appliquer` | La garder entière |
| **Clés et texte** | | | |
| 11 | Le texte est nettoyé après le calcul de la clé (8 127 mesures changent) | `essai_q2_2027`, `texte_lecture_2027` | Clé sur les octets envoyés |
| 12 | La clé ignore le découpage en appels | `essai_q2_2027` | Idem |
| 13 | Probabilités des conditions perdues chez CheaperInference | `essai_q2_2027.GARDE` | Garder la réponse brute |
| 14 | Un nom coupé en fin de ligne réapparaît après le masquage | `contexte_2027` puis `texte_lecture_2027` | Masquer après le recollage |

À traiter en même temps :

- **Masquage** : 924 propositions sur 15 252 (6,1 %) laissent voir un indice sûr du candidat. Corriger avant la première lecture payée est gratuit ; après, il faudrait relire 996 mesures (0,8 à 2,8 $).
- **Vitesse** : appels simultanés, et compteur de dépenses tenu en mémoire. Sur ce disque, rouvrir un fichier à chaque ligne coûte 86 ms, contre 2 ms s'il reste ouvert.
- **Ne pas lancer `mise-a-jour --complet` avec un plafond** avant la fin : il collecterait, réextrairait et commencerait à relire en v8.
- **Revenus** : une classe sans réponse vaut 0 dès qu'une autre répond. À régler avec q3.

## 7. Plan de lots

Le manifeste est gelé avant le premier appel : identifiant, version, empreinte du texte envoyé. Une mesure dont le texte change ensuite sort du run et attend la passe suivante. L'ordre est tiré par empreinte, donc un arrêt ne favorise aucun candidat.

| Lot | Contenu | Plafond, scellé | Plafond, Terra en batch | Plafond, Terra direct |
|---|---|---:|---:|---:|
| 0 | Étalons de toute la grille, avec l'arbitre de production | à chiffrer | à chiffrer | à chiffrer |
| 1 | 200 mesures, contrôlées en entier, **non appliquées** | 0,30 $ | 0,45 $ | 0,65 $ |
| 2 à 8 | 2 000 mesures chacun | 2,90 $ | 4,25 $ | 6,50 $ |
| 9 | 1 428 mesures | 2,10 $ | 3,05 $ | 4,65 $ |
| Ensemble | 15 628 mesures | **23 $** | **34 $** | **51 $** |

Plafonds : cas haut, grille v8, sans les revenus de q3. À recalculer avec la grille finale. Un lot de l'arbitre Terra réserve jusqu'à 0,10 $ pour un coût moyen de 0,03 $ : garder cette marge en fin de plafond, sinon le run s'arrête avec de l'argent restant.

**Arrêt automatique**, à chaque lot : plafond du lot ou global ; facture supérieure à la réserve ou absente ; modèle rendu différent du modèle demandé ; refus permanent du fournisseur ; plus de 1 % de réponses illisibles après deux essais.

**Arrêt pour décision humaine** (seuils proposés, à valider) : part des litiges hors de 39 à 56 % (drex et pplx) ou de 69 à 84 % (pplx et jev) ; un nom de candidat ou de parti dans un texte envoyé ; coût par mesure au-dessus du cas haut ; après le lot 1, relecture humaine d'un échantillon qui comprend des accords.

**Rien n'est appliqué avant le lot 9.** Ensuite : application sur une copie, invariants, comparaison des exports, décision, puis remplacement de la base en une fois. La publication est une décision séparée.

## 8. Reprise et retour arrière

**Reprise.** Deux journaux en ajout seul, les réponses et les dépenses ; rien d'autre ne survit à un arrêt.

1. Relancer la même commande : manifeste et empreintes sont vérifiés d'abord ; un écart arrête tout.
2. Une réponse déjà reçue est relue, jamais redemandée.
3. Un appel parti sans réponse compte pour son maximum, puis est redemandé.
4. Une ligne coupée net est ignorée ; sa réserve reste comptée.
5. Une fiche mal rendue par l'arbitre a droit à un second essai, puis va dans la file humaine. Le numéro d'essai est dans la clé.

Joué sur 400 mesures : deux arrêts brutaux, deux délais, un plafond trop bas. Résultat identique au passage sans incident, 4 appels refaits sur 2 584 (exactement les 4 perdus), plafond tenu, y compris pour l'argent facturé sans réponse.

**Retour arrière.** Avant le lot 1 : `sauvegarder` (archive hors du disque, relue), puis copies nommées de la base, des décisions et de l'export, avec leurs empreintes, hors de la rotation. Pour revenir : remettre ces trois fichiers, vérifier les empreintes, refaire l'export et le comparer. Les réponses payées restent dans les journaux. Le site public ne change qu'à la publication.

## 9. GO / NO-GO

| | Condition | État |
|---|---|---|
| **Grille** | | |
| 1 | Pilote des revenus fait, après les deux lois pour 2027 | Sans objet depuis le 28 décembre : revenus séparés de q3 (décision d'Olivier), voir [la grille q3](grille_q3_2027.md) |
| 2 | Dépouillement humain des trois dimensions, décision | Fait ; hors de q3, un module à part |
| 3 | Amendement q3 unique écrit, étalons validés, essayé avec l'arbitre de production | **Oui** (28 décembre) : écrit, étalons validés par Olivier, essayé avec Muse sur 184 étalons |
| 4 | Pages Méthode, Coulisses et relecture prêtes | Méthode et Coulisses écrites, à relire par Olivier ; pages de relecture pas revues |
| **Modèles** | | |
| 5 | Confirmation du banc autorisée et faite, ou choix assumé des modèles en service | **Oui** (28 décembre) : le nouveau trio ne passe pas la règle ; Olivier le choisit en connaissance de cause |
| 6 | Prix, versions et fournisseurs revérifiés le jour même | Non |
| **Code** | | |
| 7 | 16 constats tenus sur 16 | Oui, en simulation ; jamais avec un vrai fournisseur |
| 8 | Masquage corrigé, aucun nom dans les textes envoyés | **Oui** pour les noms connus ; les 313 indices faibles sont notés normalement et annoncés dans Méthode et Coulisses (Olivier, 28 décembre) |
| 9 | Appels simultanés, durée mesurée | Faits ; durée réelle inconnue |
| **Données** | | |
| 10 | Aucune collecte entre le manifeste et la fin ; `prevol` refait le jour même | À faire |
| 11 | Archive et copies nommées, relues | À faire |
| 12 | Sort des 541 propositions en révision et des 376 en attente décidé | Tri prêt, relecture d'Olivier en cours |
| **Contrôle** | | |
| 13 | Contrôle indépendant de Dot | Demandé, voir [la demande](prevol_renotation_2027/demande_controle_dot.md) |
| 14 | Plafonds par lot et global accordés par écrit | **15 $ au plus, au total** (Olivier, 28 décembre) ; le lancement lui-même n'est pas accordé |

**GO seulement si les 14 lignes sont vertes.** Après le lot 9, publication seulement si : invariants vides, aucune proposition perdue, écarts de position et changements d'ordre expliqués, retour arrière rejoué.

**Ordre conseillé.** Tout de suite, sans dépense : lignes 7 à 9. Ensuite le masquage et les textes q3, le pilote des revenus dès les deux lois parues, la confirmation du banc, puis un nouveau prévol.

## 10. L'outil

[prevol_renotation_2027.py](../../prevol_renotation_2027.py), 27 tests dans [test_prevol_renotation_2027.py](../../tests/test_prevol_renotation_2027.py).

```powershell
python .\prevol_renotation_2027.py inventaire --racine "D:\Temp\presid\boussole civique"          # 72 s
python .\prevol_renotation_2027.py constats                                                         # 2 s
python .\prevol_renotation_2027.py repeter --racine "D:\Temp\presid\boussole civique" --n 400       # 20 s
python .\prevol_renotation_2027.py comparer AVANT.json APRES.json                                   # deux exports
```

Une garde bloque dans tout le processus les connexions, les sous-processus, l'ouverture d'un `.env` et toute écriture hors du dossier de sortie (`runs/prevol_renotation/`). Le « fournisseur » est une fonction locale. Ses réponses inventées ne disent rien de la qualité d'un modèle.

`comparer` donne, par axe, l'écart de position et les paires de candidats qui changent d'ordre. C'est une approximation de la carte : elle ne passe pas par les thèmes.

## 11. Empreintes avant et après

Relevées le 27 décembre à 0 h 50, avant tout travail, et à 1 h 22, une fois le rapport écrit.

- **Copie principale** : 158 fichiers (racine et `donnees/`), SHA-256 identiques, aucun fichier nouveau.
- **Corpus, journaux, runs, sauvegardes, pages et tests** : 8 310 fichiers, aucun modifié depuis le premier relevé (dates, sans empreinte).
- **Dossiers scellés ou en cours de relecture** : 18 dossiers, mêmes tailles et mêmes dates. Leur contenu n'a pas été ouvert.
- **Dix autres copies de travail** : même commit, aucun fichier modifié depuis le premier relevé.
- **Seul ajout au dépôt** : la branche et la copie `prevol-renotation`.
