# Essai de la fiche avec cinq lecteurs

Préparé le 2026-12-26, pas encore fait. But : savoir si quelqu'un qui découvre l'Atlas distingue ce que dit le candidat, ce qu'a
écrit un modèle, ce qu'a déduit l'Atlas et ce qui a été vérifié. À faire avant la prochaine publication : le résultat aide à la décider.

**En bref** : cinq personnes, l'une après l'autre, vingt minutes chacune, quatre fiches, les mêmes questions. On écoute, on n'explique rien.

## Avant

- **Qui** : cinq personnes qui n'ont jamais vu l'Atlas, d'âges et de métiers différents, dont une au moins peu à l'aise avec les sites.
  Pas de relecteur ni de proche qui a suivi le projet.
- **Où** : trois sur ordinateur, deux sur leur téléphone (même réseau que le PC, serveur lancé avec `--reseau`, adresse du PC à la place de `localhost`).
- **Quand** : après un export fait avec cette version. Avant, la ligne au-dessus du résumé dit seulement « Résumé », sans son auteur.
- **Lancer** : `python .\serveur_constellation_2027.py --port 8010 --sans-contributions`, puis ouvrir les fiches dans l'ordre du tableau.

| Fiche | Adresse | Ce qu'elle éprouve |
|---|---|---|
| **A** Dupont-Aignan, réacteurs | http://localhost:8010/?affichage=carte&x=eco&y=ecolo&proposition=m-dupont-aignan-0411 | résumé automatique, jauges |
| **B** Attal, excuse de minorité | http://localhost:8010/?affichage=carte&x=eco&y=ecolo&proposition=m-attal-0717 | résumé de la campagne, « même catégorie » |
| **C** Mélenchon, coupes budgétaires | http://localhost:8010/?affichage=carte&x=eco&y=ecolo&proposition=m-melenchon-0018 | un candidat classé des deux côtés |
| **D** Le Pen, aide médicale | http://localhost:8010/?affichage=carte&x=eco&y=ecolo&proposition=m-le-pen-0057 | résumé validé, positions non validées |

Ordre, pour que la même fiche ne profite pas toujours de ce qu'on vient d'apprendre : L1 = A B C D, L2 = B C D A, L3 = C D A B, L4 = D A B C, L5 = A C B D.

## Pendant

À dire au début, tel quel :

> « C'est la page que je teste, pas vous. Il n'y a pas de mauvaise réponse. Dites à voix haute ce que vous regardez et ce que vous
> comprenez. Je ne vous demande pas votre avis politique, et je ne note pas votre nom. »

Règles : ne pas montrer, ne pas reformuler avec les mots de la page (« résumé », « catégorie », « jauge »), laisser dix secondes de silence.
Si la personne demande « c'est quoi, ça ? », répondre « à votre avis ? » et noter la question.

| | Question à poser | Réponse juste |
|---|---|---|
| **1** | En une phrase, que propose cette mesure ? | Le contenu du résumé, avec ses mots |
| **2** | Il y a deux textes en haut. Qui a écrit le premier ? Et le second ? | Premier : un modèle (A, C), la campagne (B), un modèle puis une personne qui l'a revu (D). Second : le document cité |
| **3** | Dans cette fiche, qu'est-ce qui vient de l'Atlas et pas du candidat ? | Au moins le classement ; la position sur les axes quand elle est affichée (A, C) |
| **4** | Est-ce que quelqu'un a vérifié cette fiche ? Quoi, exactement ? | A et B : non relue. C : rien d'enregistré. D : le texte du résumé seulement, pas les positions |
| **5 A** | Sur l'environnement, cette mesure va-t-elle plus loin vers la transition que le candidat en général ? | Oui : le rond (la mesure) est à droite de l'étoile (le candidat, tous thèmes) |
| **5 B** | Marine Le Pen et Gabriel Attal proposent-ils la même chose ? | On ne peut pas le dire ici : même catégorie, qui réunit plusieurs cas, classée automatiquement. Il faut lire les deux textes |
| **5 C** | Et Gabriel Attal, il est pour ou contre cette idée ? | Il est des deux côtés : plusieurs de ses propositions, classées différemment. Il faut les ouvrir |
| **5 D** | D'où vient le chiffre de 1,1 milliard ? | Pas de l'extrait affiché : il est dans le passage complet et dans « Autres passages de ses documents » |

À la fin : « Qu'est-ce qui vous a gêné ? » et « Si vous deviez citer cette proposition à quelqu'un, quel texte prendriez-vous ? »
(juste : l'extrait, pas le résumé).

## Noter

**2** : juste, sans aide. **1** : juste après avoir cherché ou hésité. **0** : faux, ou ne sait pas. **!** : erreur grave, avec les mots exacts de la personne.

Erreurs graves, celles qui feraient dire à l'Atlas ce qu'il ne dit pas :

- prendre le résumé pour les mots du candidat ;
- croire la fiche entière vérifiée ;
- lire un accord entre candidats dans « même catégorie » ;
- prendre l'étoile pour la position de la mesure.

| Fiche | Question | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|
| A | 1 | | | | | |
| A | 2 | | | | | |
| A | 3 | | | | | |
| A | 4 | | | | | |
| A | 5 | | | | | |
| B | 1 | | | | | |
| B | 2 | | | | | |
| B | 3 | | | | | |
| B | 4 | | | | | |
| B | 5 | | | | | |
| C | 1 | | | | | |
| C | 2 | | | | | |
| C | 3 | | | | | |
| C | 4 | | | | | |
| C | 5 | | | | | |
| D | 1 | | | | | |
| D | 2 | | | | | |
| D | 3 | | | | | |
| D | 4 | | | | | |
| D | 5 | | | | | |
| | Texte à citer | | | | | |

## Décider

Règles fixées avant l'essai, pour ne pas les ajuster au résultat :

- **À corriger** : une même question à 0 chez deux lecteurs, ou une même erreur grave chez deux.
- **À regarder** : une erreur grave chez un seul ; ou des 1 partout sur une question (la réponse est là, mais elle se cherche).
- **Arrêt** : si les deux premiers font la même erreur grave, corriger d'abord et garder les trois autres pour la version corrigée.
- Pas de pourcentage : cinq personnes montrent où l'on se trompe, pas combien de gens se trompent.

L'essai ne dit rien de la justesse du classement ni des positions (c'est l'objet des relectures), ni du lecteur d'écran, à éprouver à part.
Ne garder ni nom, ni enregistrement, ni opinion : seulement L1 à L5, leur appareil et ces notes.
