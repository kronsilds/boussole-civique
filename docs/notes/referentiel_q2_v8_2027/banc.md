# Banc principal : conduite et devis

Écrit le 25 décembre 2026, avant tout appel payant. Applique la section 8 du [protocole](../referentiel_q2_v8_2027.md) sur les références [closes](a15/cloture.md). Programme : `referentiel_banc_2027.py`.

## Les phases

| Phase | Commande | Contenu | Attendu | Haut | Plafond |
|---|---|---|---:|---:|---:|
| 1 | `lecteurs` | 4 lecteurs × 132 fiches × 4 appels = 2 112 appels | **fait : 0,22 $** | 0,50 $ | 0,50 $ |
| 2 | `arbitres` | Terra et Muse Ember × 3 paires | 0,90 $ | 1,13 $ | **1,30 $** |
| – | `choisir`, puis `sceller` | bilan du développement, verrou | gratuit | | |
| 3 | `confirmer` | 60 fiches, témoin et systèmes scellés | 0,53 $ | | 0,80 $ |
| – | `decider` | règle de décision, une seule fois | gratuit | | |

Chaque phase attend son propre accord écrit. `plan` refait le devis ; après la phase 1, il chiffre la phase 2 sur les vrais litiges.

### Phase 1 en détail

| Lecteur | Appels | Attendu | Haut |
|---|---:|---:|---:|
| drex-max v2 | 528 | 0,076 $ | 0,088 $ |
| pplx-decider v1.2 | 528 | 0,033 $ | 0,044 $ |
| Jev 1.16.0 | 528 | 0,052 $ | 0,104 $ |
| Solon 1.0 | 528 | 0,107 $ | 0,261 $ |
| **Total** | **2 112** | **0,268 $** | **0,498 $** |

- Le nombre d'appels est exact ; les octets sont ceux des vraies requêtes. Les jetons par octet et les prix « attendus » viennent des factures des essais des 24 et 25 décembre.
- « Haut » : aucune remise, et le pire supplément de Solon à chaque appel.
- **Solon facture de façon irrégulière.** Sur le même questionnaire, 16 000 jetons pour deux fiches sur trois, et 27 000 à 34 000 pour les autres, sans raison visible. L'ancienne réserve était trop juste pour lui ; elle est élargie.
- La somme des réserves (0,81 $) dépasse le plafond, mais une réserve est rendue dès la facture reçue : au plus 12 sont ouvertes à la fois, soit 0,01 $. Si le plafond arrêtait la phase, relancer reprendrait sans repayer.

### Phase 1 : faite le 25 décembre 2026

Accord d'Olivier (« Oui je valide »), plafond 0,50 $. Un seul lancement, 2 112 appels, **0,2222 $ facturés**, aucune erreur, aucune facture au-dessus de sa réserve. Les 528 lectures sont valides, `eco_destination` comprise ; la reprise ne trouve rien à redemander. Facturé : drex 0,0757 $, Solon 0,0609 $, Jev 0,0533 $, pplx 0,0323 $.

### Phase 2 : devis sur les vrais litiges

Les deux autres paires sont celles que donne la règle 2 ci-dessous, sans choix à la main. Le programme a comparé les paires aux références du développement pour les désigner ; ces justesses n'ont été ni affichées ni enregistrées.

| Paire | Fiches en litige, sur 132 | Terra, attendu | Muse Ember, attendu |
|---|---:|---:|---:|
| drex + pplx (production) | 63 | 0,175 $ | 0,016 $ |
| pplx + Jev | 102 | 0,289 $ | 0,026 $ |
| pplx + Solon | 94 | 0,268 $ | 0,024 $ |

Total attendu 0,80 $, plus 0,10 $ au plus pour la destination de l'argent. Avec deux fois plus de texte rendu que prévu : 1,13 $. Un appel à Terra réserve jusqu'à 0,10 $ : le plafond de 1,30 $ laisse cette marge.

### Phase 3 : faite le 28 décembre 2026

0,1604 $ sur 0,80 $, 729 appels, aucune erreur. `pplx+jev@muse` ne remplit pas la règle : selon la règle, le témoin `drex+pplx@terra` reste. Olivier choisit ensuite le nouveau trio pour q3, hors de cette règle. Chiffres : [note q3](../grille_q3_2027.md), section 5 bis.

## Garde-fous

- **Refus avant le premier appel** : plafond absent ou au-dessus de celui du tableau, référence, code gelé ou questionnaire modifié, prix public plus haut que celui de la réserve, autre lancement en cours, clé absente.
- **Avant chaque appel**, son coût maximal est réservé. Le plafond vaut pour la phase, tous lancements confondus. Une coupure sans facture connue compte pour son maximum.
- **Arrêt immédiat** si une facture dépasse sa réserve, ou si l'arbitre change de fournisseur ou de prix.
- **Première fiche d'essai** : un lecteur qui ne la rend pas complète s'arrête là.
- **Reprise** : chaque réponse est écrite avant d'être lue, dans `runs/banc_q2_v8_a15/`, et n'est jamais redemandée. Les anciens caches ne sont ni lus ni écrits.
- La phase 1 ne lit aucune référence et n'affiche aucune justesse. Les références de la confirmation ne sont ouvertes que par `decider`.

## Précisions ajoutées au protocole

Le protocole laissait ces points ouverts. Ils sont fixés ici avant la première lecture ; la règle de décision ne change pas.

1. **Format** : trois appels de 16 questions, puis `eco_destination` seule. Elle est posée sur toutes les fiches, parce qu'on ne sait pas d'avance quel système ouvrira la question du budget. Elle ne compte que si ce budget augmente ou baisse. Coût : environ 5 % de la phase.
2. **Les deux autres paires à arbitrer** : les deux meilleures d'après la moyenne de leurs probabilités, sur « ouverture et sens » des 120 fiches. À égalité, la moins chère.
3. **Deux propositions au plus** : la meilleure source unique, et le meilleur routage par famille. Seules les familles qui ont le droit de décider choisissent leur source ; les revenus suivent la source de l'ouverture.
4. **Du plus simple au plus complexe** : lecteur seul, moyenne de deux lecteurs, paire arbitrée ; à complexité égale, le moins cher. Dans le routage, le plus simple est de garder la source de l'ouverture.
5. **Bloc ouvert par une source, fermé par l'autre** : l'ouverture décide seule. Si la source d'une famille avait fermé le bloc, la moyenne de ses lecteurs répond ; ils ont déjà répondu à tout.
6. **Confirmation utile seulement avec un gain d'au moins 3 points au développement.** Sinon, `sceller` pose un verrou sans candidat et le témoin reste, sans dépenser la phase 3.
7. **Arbitrage illisible** : redemandé une fois, puis compté comme illisible.

## L'essai du dialogue, en parallèle

Il reste dans sa branche, avec son dossier, ses dépenses et son verrou. Son code et sa note ne changent pas ; les modules communs sont identiques dans les deux branches. Son plan gratuit fonctionne sur les lots clos.

- `choisir` écrit `runs/banc_q2_v8_a15/developpement/temoin.json`, au format que demande son option `--temoin`.
- `runs/banc_q2_v8_a15/verrou.json` est le fichier que demande son option `--verrou-a15`.
- **Ordre à respecter** : sa note interdit d'ouvrir la confirmation d'un essai tant que l'autre peut encore changer d'avis. Donc, avant `decider` ici, le dialogue doit être verrouillé ou abandonné.
- Son développement n'est pas autorisé.

## Tests

31 tests propres au banc et à la clôture, avec de fausses réponses. L'un lance la vraie commande `lecteurs` jusqu'à la connexion, seule partie remplacée. `simuler` déroule les trois phases sur les vrais textes, avec des réponses et des références inventées, en une demi-minute : 2 112, 56 et 484 appels, 0,27 $, 0,79 $ et 0,14 $ comptés, aucun envoi en double. Ces montants dépendent des désaccords inventés, sauf le premier.

Les vrais lecteurs répondent bien à ce format en trois appels : vérifié par la phase 1. **Non vérifié** : les deux arbitres avec les textes d'A15.
