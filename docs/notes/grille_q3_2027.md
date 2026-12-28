# Grille q3 (projet du 28 décembre 2026)

Branche locale `grille-q3`. Aucun appel payant, aucune mesure relue, rien en production. Toujours **NO-GO** pour la renotation : voir la section 6.

## 1. Ce qui change

| Sujet | Changement | Origine |
|---|---|---|
| Porte de l'économie (`a_eco`), budget public (`eco_depense`) | Textes A15 | Acceptés, gelés le 25 décembre |
| Degré de changement (`degre`) | On juge l'acte décrit, pas la force des mots ; dans le doute, le niveau le plus bas | A16, accepté par Olivier le 26 décembre |
| Règles et propriété (`eco_marche`) | Un quota ou une obligation sur l'offre compte comme une règle, même imposé à des communes | A16, accepté, clause à essayer |
| Revenus des ménages | Séparés : plus d'arbitrage, plus de note, plus d'axe | Décision d'Olivier du 28 décembre |
| Consigne de l'arbitre | Phrase « sans choisir par prudence le niveau le plus faible » retirée : elle visait les revenus et contredisait `degre` | Conséquence des deux lignes d'avant |

Les textes de `degre` et d'`eco_marche` sont, mot pour mot, ceux que les deux juges ont lus en A16 : un test compare leurs empreintes. Portée, autorité et libertés gardent leur texte. Méthodes : `q3-v1` (lecteurs), `arbitrage-q3-v1` (arbitre). `Q2.VERSION` reste `"q2"` : c'est le format de l'annotation.

## 2. Les revenus

- Aucun des huit axes n'en dépend. Vérifié sur 400 lectures tirées au hasard : mêmes notes avec et sans eux.
- « Qui gagne, qui paie » (`eco_transfert`) reste : c'est une question de l'axe économie.
- Les questions `rev_*` restent posées. Les retirer changerait le premier appel, donc la lecture des autres questions, que le banc a mesurée telle quelle. Leurs réponses ne servent à rien d'autre. Leur coût chez les lecteurs est donc conservé, celui de l'arbitre disparaît.
- Un seul réglage : `Q2.REVENUS_RETENUS` (`False`). La page le lit dans `meta.formules_q2.revenus` et ne propose plus ces axes.
- **Limite** : une proposition gardée « en révision » conserve son ancienne valeur dans le fichier d'export. La page ne la montre pas.
- La nouvelle question sera lue plus tard, dans un appel à part, après le pilote et les deux lois pour 2027.

## 3. Ce que voit le public

- Jauge d'ampleur : « Statu quo » devient « Ajustement ou peu détaillé ». Une réforme annoncée sans détail n'est pas un maintien.
- Méthode et Coulisses : phrases sur les revenus et sur le degré réécrites, **à relire par Olivier** (`web/constellation_2027.html`, `pages.js`).
- Essai dans Chrome sur l'export complet, ordinateur et téléphone : aucun axe de revenu, aucune erreur.

## 4. Étalons

`donnees/etalons_q3_2027.json` : 13 fiches, réponses proposées par Claude et **validées par Olivier le 28 décembre**, avant tout résultat de l'essai. Ce sont des exemples déjà vus, jamais une preuve de qualité.

**Police municipale obligatoire** (`m-le-pen-0023`) : Olivier tranche pour « ne change pas les règles du marché ». C'est de la sécurité, pas un marché. La clause sur les obligations imposées aux communes, lue à la lettre, mène pourtant à « plus de règles » : à regarder dans l'essai. Un repérage par mots trouve 16 mesures de ce genre.

## 5. Devis recalculé

Sur les 15 628 mesures à lire, prix de décembre à revérifier le jour même. Part de l'arbitre estimée au prorata des questions qui lui restent.

| Système | Avec les revenus | **Sans, central** | Bas | Haut |
|---|---:|---:|---:|---:|
| Scellé : pplx + jev, arbitre Muse | 13,01 $ | **11,99 $** | 11,38 $ | 21,34 $ |
| En service : drex + pplx, Terra en batch | 21,79 $ | **17,81 $** | 16,13 $ | 25,84 $ |
| En service, Terra en direct | 34,10 $ | **24,83 $** | 21,12 $ | 35,81 $ |

## 5 bis. Verdict du banc (28 décembre 2026)

Confirmation autorisée par Olivier : 60 fiches jamais utilisées, 729 appels, 0,16 $ sur 0,80 $. Les deux essais de dialogue ont été fermés avant la lecture, qui n'a lieu qu'une fois (`runs/banc_q2_v8_a15/confirmation/decision.json`, SHA-256 `eee7f847…58b2`).

| Nouveau trio (pplx + jev, arbitre Muse) contre les modèles en service | Écart | Intervalle à 95 % |
|---|---:|---:|
| Bons blocs ouverts | +1,1 point | −2,8 à +5,1 |
| Bon sens de la mesure | +1,9 point | −3,8 à +8,1 |
| Erreurs graves | une de plus | |

- **Règle fixée d'avance** : au moins 3 points de gain net, sans perte ni erreur grave en plus. Non remplie : le nouveau trio **ne remplace pas** `drex+pplx@terra`.
- Ce n'est pas la preuve qu'il est moins bon : avec 60 fiches, l'écart reste incertain. Le développement donnait +2,1 et +5,2 points ; le gain a fondu sur des fiches neuves.
- Mesuré avec la grille A15, avant les textes de `degre` et d'`eco_marche`.

**Décision d'Olivier, le même jour, après lecture du verdict : prendre le nouveau trio pour q3.** Ses raisons : un gain probable même s'il est faible, un coût plus bas, et une renotation complète, donc aucun mélange de deux systèmes. C'est un choix fait **en dehors** de la règle : ne jamais écrire que le banc a « confirmé » ou « validé » ce trio.

| | Nouveau trio | Modèles en service |
|---|---|---|
| Devis central | **11,99 $** | 17,81 $ (batch) ou 24,83 $ (direct) |
| Mesures envoyées à l'arbitre, sans les revenus (192 fiches du banc) | 72 % | 39 % |
| Même réponse si on relit | Jev en change environ 1,8 % | non mesuré ici |

- **L'arbitre pèse plus** : Muse tranchera près de trois mesures sur quatre. La part de « réponses identiques des deux lecteurs », publiée dans Coulisses, baissera d'autant. Ce n'est pas une baisse de qualité : les deux lecteurs se ressemblent moins. Le texte de la page devra le dire.
- Les questions de moyen (coût, instrument, financement) ne sont pas arbitrées : leur réponse est celle du lecteur 1, PPLX.
- Répétition générale refaite avec ces trois modèles, fournisseur inventé : voir la section 8.

**Au lancement seulement**, dans le `.env` (pas avant : la lecture des nouveautés mélangerait les deux systèmes) :

```
BOUSSOLE_MODELE_LECTEUR1=ci/pplx-decider-v1.2
BOUSSOLE_MODELE_LECTEUR2=ci/jev-1.16.0
BOUSSOLE_MODELE_ARBITRE=meta/muse-ember-1.1
BOUSSOLE_EFFORT_ARBITRE=low
```

## 5 ter. Découpage des appels : cadrage de Dot (28 décembre 2026)

Accord d'Olivier, de Dot et de Claude. Aucun nouvel essai sur le découpage avant la renotation.

- **Trois appels de 16 questions pour les deux lecteurs.** « PPLX trois, Jev un » était favorable, mais dans une comparaison secondaire, sans Muse : avec environ 72 % de recours à l'arbitre, elle ne valide pas le trio réel. À reprendre plus tard, surtout pour le temps gagné.
- La limite de 16 vient de Drex chez OpenRouter. PPLX et Jev acceptent 48 questions chez CheaperInference : la place n'est pas ce qui sépare « exigence » de q3.
- **Les sept questions sur les revenus restent posées, sans être exploitées.** Elles font 54 % du texte des questions du premier appel : les retirer peut changer les autres réponses, surtout chez PPLX. L'économie (environ 1,8 $) ne justifie pas un nouvel essai maintenant. Dot a relu le code : arbitrage, cohérence, `aide_sans_effet` et profil sont bien désactivés.
- **« Exigence » : appel à part, après q3.** Condition d'entrée autonome, avec le domaine, le texte complet de la mesure, le chapeau et les preuves ; public et exigence séparés ; symétrie à régler d'après les réponses d'Olivier. Les réponses de q3 servent de contrôle après lecture, jamais de vérité dans la question.
- **FBONYRMQ** (fiche de développement, appel unique) : formation à la transition énergétique dans des lycées agricoles. L'effet sur l'environnement est indirect, donc hors de l'écologie, malgré le sujet. PPLX et Jev y entrent tous les deux, de justesse (0,52). Un tel faux accord passe sans arbitre : signal sérieux, pas une preuve générale. À surveiller dans l'échantillon de contrôle. Le verdict de l'essai « un ou trois appels » reste « inconclusif ».
- Des quatre erreurs graves de Jev, les deux sur les revenus ne comptent plus en q3 ; FSC4TW3S (économie) reste pertinente.
- Aucun texte ne change pendant l'essai des étalons. Avant la renotation : écarts significatifs résolus (dont quota économique contre obligation régalienne), contrats et plafonds confirmés, prévol, gel, échantillon de contrôle.

## 5 quater. Essai de q3 sur les étalons (28 décembre 2026)

Autorisé par Olivier, 0,30 $ au plus : 184 étalons, 1 488 appels, **0,1497 $**, aucune erreur, aucune réponse illisible. Programme `essai_q3_2027.py`, résultats dans `runs/essai_q3_2027/`. Base et export inchangés.

| Réponses attendues | Trio, grille q3 | Note actuelle, mêmes questions |
|---|---:|---:|
| Degré de changement et règles du marché (textes neufs) | **23 sur 23** | 20 sur 23 |
| Axes : sujets ouverts et sens | 109 sur 111 | 107 sur 111 |
| Public, moyens, descriptif | 225 sur 244 | pas comparable |

- **Police municipale obligatoire** : « règles du marché inchangées », changement notable. Aucune position en économie, la dépense étant régalienne. Le texte n'a pas besoin de changer.
- **Une vraie erreur sur les axes** : `m-lisnard-0254` (se libérer des contraintes imposées par les juges). PPLX et Jev ferment tous les deux les contre-pouvoirs (0,30 et 0,31) : l'arbitre ne la voit pas. C'est le « faux accord » signalé par Dot, à chercher dans l'échantillon de contrôle.
- Le descriptif se trompe surtout sur le public touché et sa taille.
- 137 fiches sur 184 (74 %) sont passées par Muse, comme prévu.
- **Trois étalons périmés**, comptés à part après coup : `m-philippe-0019` et `m-dupont-aignan-0004` portent aujourd'hui une autre mesure, `m-villepin-0163` ne dit plus « sans vote de confiance ». Avec eux, les axes feraient 110 sur 114. À retirer ou refaire dans `etalons_q2_2027.json`, sur accord d'Olivier.
- **Limite** : ces fiches ont servi à écrire les questions. Le résultat dit que les textes sont compris, pas que q3 est juste à 98 %.

## 5 quinquies. Tri des propositions en suspens (28 décembre 2026)

Préparé sur une copie, hors du dépôt (`D:\Temp\tri-q3-2026-12-28\`, `bilan.md`), rien d'appliqué, aucun appel payant. Relecture d'un échantillon par Olivier en attente.

- 541 textes changés : 358 à prendre, 172 où l'ancien texte reste (toujours dans le programme, donc notable normalement), 11 à relire.
- 376 cachées : 37 à publier, 160 déjà dites sur le site, 179 laissées en attente.
- Les deux groupes sont liés : un ancien texte découpé et ses morceaux cachés se décident ensemble.
- Les 313 indices faibles sont notés normalement (décision d'Olivier, 28 décembre).

## 5 sexies. Prix et limites du trio (relevé du 28 décembre 2026)

Sources publiques, sans clé ni appel payant ; recoupées avec 3 061 factures (essais du 25 au 28 décembre). Écrit dans `donnees/contrats_appels_2027.json`, **contrats laissés fermés** jusqu'au jour du lancement.

| | PPLX | Jev | Muse (hébergeur Meta) |
|---|---:|---:|---:|
| Entrée, prix public ($ par million) | 0,020 | 0,042 | 0,07 |
| Entrée, prix du jour | 0,0145 | 0,0208 | 0,07 |
| Sortie | gratuite | gratuite | 0,35 |
| Contexte (jetons) | 262 144 | 32 000 | 1 048 576 |
| Frais par appel, palier | aucun | aucun | aucun |

- Remises de CheaperInference valables jusqu'au 4 janvier 2027, « estimées » par le fournisseur. `min_discount_percent: 0` dans la requête interdit de dépasser le prix public.
- La plus grosse requête (31 073 octets) tient dans les 32 000 jetons de Jev, même à un jeton par octet.
- Devis de la renotation aux prix du jour : **11,94 $**, 21,34 $ au plus haut (sans remise, plus de litiges, plus de relances).
- Débit : aucun quota publié chez CheaperInference, un refus 429 reste possible. Au rythme de l'essai (96 appels par minute, 4 à la fois), 104 000 appels prennent de 18 à 22 heures (corrigé le 28 décembre : 97 000 et 17 heures oubliaient la question « destination »).
- Prouvé le même jour par quatre appels réels (accord d'Olivier, 0,0003 $, `runs/essai_contrats_2027/`) : CheaperInference accepte le plafond au prix public et refuse, sans facture, une remise impossible ; Muse s'arrête à `max_tokens`, raisonnement compris. Un appel à Muse coûte donc 0,08 $ au plus.

## 6. Ce qui manque avant de lancer

1. ~~Étalons validés par Olivier~~ : **fait** le 28 décembre.
2. ~~Choix des modèles~~ : **fait**, PPLX + Jev, arbitre Muse (décision d'Olivier, section 5 bis).
3. ~~Essai payant de la grille q3 complète, arbitre compris~~ : **fait**, section 5 quater.
4. ~~Contrats de prix remplis d'après une source~~ : **fait** pour le trio, section 5 sexies. Appel réel minuscule : **fait**. Restent la date et le nom de la vérification, le jour du lancement.
5. Tri des 541 et des 376 : prêt, relu par Olivier puis appliqué avant le gel. ~~313 indices faibles~~ : **décidé** le 28 décembre, notés normalement et annoncés dans Méthode et Coulisses.
6. ~~Plafond~~ : **15 $ au plus**, accordé par Olivier le 28 décembre, sans accord de lancement. Aucune collecte entre le prévol et la fin.
7. ~~Reprise des commits de `pipeline-unifie`~~ : **faite** le 28 décembre (programmes annotés).
8. Marche à suivre : **écrite**, [lancement_q3_2027.md](lancement_q3_2027.md), avec le contrôle humain du premier lot.

**Ne pas fusionner avant le jour du lancement** : la nouvelle méthode rend toutes les mesures « à lire » et retire les axes de revenu de la page.

## 7. Laissé tel quel, à décider plus tard

La précision compte aussi dans l'importance d'une proposition. Selon le candidat, de 14 à 68 % des propositions sont une orientation sans acte nommé (médiane 37 %). Ne plus compter la précision changerait l'importance de 8 096 mesures sur 14 829, de 12 points au plus. C'est une décision de formule, sans lien avec q3 : rien n'a été changé.

## 8. Contrôles

- 28 décembre au soir, après la reprise de `pipeline-unifie` : 1 165 tests réussis, aucun sauté.
- 1 007 tests, tests d'interface compris, joués avec Chrome. Un échec (arrondi dans le test du devis), corrigé et rejoué seul.
- Tests écrits avant q3 et portant sur les revenus : gardés, avec `REVENUS_RETENUS` à `True`.
- 16 garanties de la renotation sur 16, en simulation.
- Répétition générale sur 60 vraies mesures copiées, fournisseur inventé : même résultat avec et sans pannes, retour arrière à l'octet près. Refaite avec PPLX, Jev et Muse : mêmes résultats.
