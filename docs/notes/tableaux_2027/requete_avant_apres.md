# Requête d'extraction, avant et après : Cahier rouge, p. 5

Extrait du premier morceau du document `5015fe69e9e5d30460e08255`, produit sans aucun envoi par :

```powershell
python .\boussole_2027.py tableaux payload 5015fe69e9e5d30460e08255 --morceau chunk-0000 --sortie .\runs\requete.json
```

Clé de cache avant : `6ebd611381d0fc28…` ; après : `758b35f3d0d88e50…`. Le modèle, la température et le reste du morceau sont identiques.

## Avant

Le tableau arrive à plat, sans dire à quelle année va chaque nombre :

> GARANTIR LES RESSOURCES DE L’ÉTAT SANS PESER SUR L’ÉCONOMIE RÉELLE En milliards d’euros 2027–28 2028–29 2029–30 2030–31 2031–32 Recettes supplémentaires totales 20 32 40 40 40 Lutter contre la grande fraude fiscale et la fraude à la TVA 10 14 20 20 20 Éradiquer les escroqueries à la TVA 5 7 10 10 10 Lutter contre la grande fraude fiscale 5 7 10 10 10 Imposer le bénéfice consolidé des multinationales au prorata du chiffre d’affaires réalisé dans le pays (Accord OCDE) 6 10 10 10 10 Recettes liées à une taxe anti-dumping 2 3 5 5 5 Taxe sur l'exploitation des données personnelles 2 5 5 5 5 Les recettes supplémentaires du projet de Nicolas Dupont-Aignan proviennent principalement de : La lutte contre la fraude fiscale et la fraude à la TVA : nous avons po …

## Après

À sa place dans le texte :

> … ont considérablement grevé nos budgets depuis 4 ans. GARANTIR LES RESSOURCES DE L’ÉTAT SANS PESER SUR L’ÉCONOMIE RÉELLE [[TABLEAU s00004-t1]] Les recettes supplémentaires du projet de Nicolas Dupont-Aignan proviennent principalement de : La lutte contre la fraude fiscale et la fraude à la TVA : nous avons pour objectif de récupérer à terme 20 milliards d’euros par an sur les 40 …

Et, une seule fois, dans `tables` (page 5, segment `s00004`) :

Titre : 40 milliards de recettes supplémentaires · GARANTIR LES RESSOURCES DE L’ÉTAT SANS PESER SUR L’ÉCONOMIE RÉELLE
Unité : En milliards d’euros

| Ligne | En milliards d’euros | 2027–28 | 2028–29 | 2029–30 | 2030–31 | 2031–32 |
| --- | --- | --- | --- | --- | --- | --- |
| L1 | Recettes supplémentaires totales | 20 | 32 | 40 | 40 | 40 |
| L2 | Lutter contre la grande fraude fiscale et la fraude à la TVA | 10 | 14 | 20 | 20 | 20 |
| L3 | Éradiquer les escroqueries à la TVA | 5 | 7 | 10 | 10 | 10 |
| L4 | Lutter contre la grande fraude fiscale | 5 | 7 | 10 | 10 | 10 |
| L5 | Imposer le bénéfice consolidé des multinationales au prorata du chiffre d’affaires réalisé dans le pays (Accord OCDE) | 6 | 10 | 10 | 10 | 10 |
| L6 | Recettes liées à une taxe anti-dumping | 2 | 3 | 5 | 5 | 5 |
| L7 | Taxe sur l'exploitation des données personnelles | 2 | 5 | 5 | 5 | 5 |

`relations` : L1 additionne L2, L5, L6, L7 ; L2 additionne L3, L4.

## Consigne ajoutée à ces seuls morceaux

> Ce morceau contient des tableaux. Dans le texte, [[TABLEAU id]] marque leur place ; leur contenu est dans `tables`, en Markdown : intitules de colonnes, unite, et une ligne numerotee (L1, L2...) par ligne du document. Une ligne de tableau n'est une proposition que si son intitule decrit une action ou un engagement du candidat ; un total, un constat, une projection, un indicateur ou un montant seul n'en est pas une. Pour une proposition tiree d'une ligne : segment_id est le segment qui porte le marqueur, quote est l'intitule exact de la ligne, et ajoute "table_ref": {"table_id": identifiant, "row": "L3", "cells": [{"column": intitule exact de la colonne, "value": valeur exacte de la case}], "unit": unite exacte ou null}. Cite dans cells chaque case dont title ou description reprend le montant, et aucune autre. N'additionne, ne convertis, n'arrondis, ne moyenne et ne deduis aucun montant ; garde l'annee et l'unite de chaque montant. `relations` dit quelles lignes en additionnent d'autres : retiens les composantes ou la ligne qui les additionne, jamais les deux. Une proposition tiree de la prose garde sa citation de prose et les regles ci-dessus ; si elle reprend un montant d'un tableau, elle ajoute aussi table_ref.

## Réponses simulées

| Réponse de Haiku simulée pour « Recettes liées à une taxe anti-dumping » | Résultat |
| --- | --- |
| L6, 2027–28 = 2, en milliards d'euros, « 2 milliards d'euros en 2027-2028 » | gardée ; la citation enregistrée est la ligne du texte brut |
| L6, 2027–28 = **3** | écartée : valeur différente de la case |
| L6, 2 en 2027–28 et 5 en 2029–30, mais « **5** milliards en 2027-2028 » | écartée : montant d'une autre année |
| L6, 2027–28 = 2, mais « 2 **millions** d'euros » | écartée : unité différente |
| L1, « recettes supplémentaires totales » | écartée : ligne de total |
| L2, L3 et L4 ensemble | L3 et L4 gardées, L2 envoyée au contrôle : ligne citée avec ses composantes |

Chaque cas est un test de `tests/test_tableaux_2027.py` (classe `Reponses`), sur un PDF d'essai de même forme.
