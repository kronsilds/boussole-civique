# Q3 intermédiaire : rapport de préparation (1er janvier 2027)

Décision d'Olivier : publier Q3 à partir de la notation déjà payée, **avec les revenus**, pour ne pas perdre d'axes ; Q4 continue à part. L'essai A à G et la renotation complète sont gelés.

**État : activé dans l'export local le 1er janvier à 12 h 05, sur accord d'Olivier ; rien de publié.** Aucun appel payant. La base n'a pas changé. L'export d'avant est gardé dans `sauvegardes/q3_intermediaire/` (ignoré par git).

## 1. Revenus

Les deux lecteurs de Q3 ont répondu, pour les 15 717 mesures, aux cinq classes de revenu. Ces réponses n'étaient ni arbitrées ni affichées. Le site en ligne, lui, montre encore ces axes d'après l'ancienne notation, avec la même question.

**Règle proposée** : une note seulement si les deux lecteurs voient un effet **et** s'accordent sur son sens ; elle vaut la moyenne des deux. Pas d'arbitre. Pour « ménages visés », au plus 25 points d'écart. Les axes restent marqués « expérimental ».

| Axe | En ligne (24 décembre) | Q3 intermédiaire |
|---|---:|---:|
| Gain ou perte des ménages | 1 125 | 1 240 |
| Redistribution | 1 125 | 1 006 |
| Ménages visés | 1 125 | 906 |

**Ce qu'on sait de leur justesse : trop peu.** Sur 117 propositions relues au hasard avant Q3 (même question), les deux lecteurs voient un effet sur 8. Le relecteur est d'accord pour 4, et le sens est alors juste 4 fois sur 4. Les 4 refus portent pourtant sur un impôt, une cotisation ou un supplément de loyer : la case « ménages » a pu être oubliée, sans que ce soit établi. Les lecteurs manquent aussi 2 effets vus par le relecteur, et un seul lecteur en voit 2 autres.

**Contrôle à faire** : 40 cas à l'aveugle (28 vus par les deux lecteurs, 6 par un seul, 6 par aucun). Règle écrite avant toute réponse, dans `q3_intermediaire_2027.REGLE` :

- les axes reviennent si au moins 20 des 28 cas sont confirmés, et si au plus 2 des 6 cas « aucun » sont des oui ;
- « gain ou perte » et « redistribution » : au plus 2 sens opposés chacun ;
- sinon, l'axe concerné reste masqué.

**Résultat (1er janvier, 40 réponses d'Olivier, `reponses_olivier_2027-01-01.txt`, SHA-256 `63ebb9c6…`) : les trois axes sont retenus.**

| Critère | Seuil | Obtenu |
|---|---:|---:|
| Effet confirmé, vu par les deux lecteurs (28) | 20 au moins | 25 |
| Effet trouvé quand aucun lecteur n'en voit (6) | 2 au plus | 0 |
| « Gain ou perte », sens opposés | 2 au plus | 1 |
| « Redistribution », sens opposés | 2 au plus | 1 |

Vus par un seul lecteur : 3 oui sur 6, restés sans note. Trois réserves :

- « Redistribution » nomme parfois un camp là où Olivier voit tous les niveaux de revenu (6 cas). Seuls 8 cas permettaient de juger son sens : 7 accords.
- « Ménages visés » est retenu avec les autres, sans critère de sens propre : c'est l'axe le moins contrôlé.
- Cas 3 : Claude a indiqué le bouton « Non » pour « non concerné ». Olivier précise que c'était déjà son avis : la réponse est bien la sienne.

Olivier explique les écarts de camp : il a parfois choisi « tous les niveaux » parce que le texte disait « toutes les familles », ou ne précisait rien. Le type de mesure peut pourtant favoriser un camp, souvent les plus modestes. Il accepte donc ces deux réserves.

**Limites** : trois à quatre candidats ont moins de 10 notes par axe. « Gain ou perte » va dans le même sens pour 19 candidats sur 20, il les départage donc mal.

Le pilote « revenus » (nouvelle question) reste séparé : rien n'en a été lu ici, et son intégration attend son verdict. Les 40 cas ont été tirés sans connaître ses fiches, puisque leur liste est privée. Un recoupement est possible : au responsable du pilote de le vérifier avec `cle.json`.

## 2. Économie : le défaut signalé par le choix G

- **Cause** : la condition de l'axe écarte une norme ou une interdiction qui protège l'environnement ou les personnes, même imposée à des entreprises. La question posée ensuite les compterait.
- **Étendue** : 732 propositions publiées (486 règles créées, 246 allégées) touchent des professionnels et restent sans note en Économie. Dans 723 cas, les deux lecteurs avaient fermé l'axe : ils appliquent le texte, ce n'est pas une erreur de lecture.
- **Effet possible** : si toutes comptaient, un candidat bougerait de 1,3 point en moyenne et de 6,3 au plus ; 11 changent de rang, de 3 places au plus, et un change de côté, tout près du centre. C'est une estimation haute, car certaines visent des écoles ou des administrations.
- **Conclusion** : l'axe actuel reste utilisable. Les notes affichées ne sont pas fausses ; il en manque.

**Mitigation, déjà codée** : la fiche de ces propositions dit pourquoi elle n'a pas de note, et la page Méthode donne le nombre et l'effet possible. Aucune note n'est inventée. Les compter vraiment demande une relecture par les modèles, donc attend.

Non appliqués, car gelés avec A à G : D (Société sans aucun sens, 131 notes) et la partie calculable de A (nucléaire). Ils seraient gratuits.

## 3. Blocages avant publication

| Quoi | Qui | Durée |
|---|---|---|
| ~~40 cas « argent des ménages »~~ | Olivier | fait le 1er janvier |
| ~~11 fiches en révision~~ : corrigées par GPT Sol le 31 décembre, approuvées par Olivier le 1er janvier | Olivier | fait (décisions `d-001020` à `d-001030`) |
| Relire Méthode et Coulisses (revenus, limite de l'Économie, règle des deux lecteurs) | Olivier | environ 15 min |
| ~~Activer, refaire l'export, contrôler la carte et le paquet d'essai~~ | Claude | fait le 1er janvier |
| Accord de publication | Olivier | séparé |
| Clore le signalement e-0001 (`m-glucksmann-0155`) | après mise en ligne | |

Fiches validées : `m-philippe-0015`, `m-philippe-0062`, `m-attal-0392`, `m-attal-0399`, `m-attal-0412`, `m-attal-0758`, `m-dupont-aignan-0420`, `m-dupont-aignan-0778`, `m-dupont-aignan-0819`, `m-dupont-aignan-0831`, `m-dupont-aignan-0835`.

Le signalement est fondé. Avant Q3, la proposition était placée à 100 vers la droite ; avec Q3, sa position gauche – droite est 0.

Ne bloquent pas : 74 propositions sans sujet (hors carte, mais lisibles), 170 rapprochements en attente.

## 4. Commandes

```powershell
python .\q3_intermediaire_2027.py preparer --racine .                     # extrait et export à part
python .\q3_intermediaire_2027.py bilan --racine . --reponses FICHIER     # applique la règle
python .\q3_intermediaire_2027.py activer --racine . --reponses FICHIER   # accord séparé ; puis mise-a-jour
```

Tout tient à un fichier, `donnees/q3_intermediaire_2027.json`. Absent, l'export est celui d'avant. Le retirer et refaire l'export suffit pour revenir en arrière. Une note tombe d'elle-même si le texte ou la lecture de la mesure change.

**Piège : refaire l'export avec un Python qui a numpy.** Sans lui, l'export sort sans erreur mais perd « Le même sujet chez d'autres candidats » (7 412 fiches). Le Python ordinaire de ce PC ne l'a pas ; l'essai à blanc l'a montré avant toute écriture.

Contrôle de l'activation : mêmes propositions, et seuls changent les axes de revenu, la mention Économie et trois champs de `meta`. « Expérimental » s'affiche sur la carte, dans les rangées, les menus et la fiche.

Contrôles passés avant l'activation : réponses de PPLX identiques au registre et dans la base (0 écart), aucun autre champ modifié dans l'export, essai dans Edge sans erreur, page des 40 cas essayée à 390 px.
