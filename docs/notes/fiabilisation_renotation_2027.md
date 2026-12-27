# Fiabilisation de la renotation : ce qui a changé depuis le prévol

27 décembre 2026, branche `prevol-renotation`, ni fusionnée ni poussée. Suite du [prévol](prevol_renotation_2027.md). Aucun appel réseau, 0 $, aucune écriture en production, aucun gel modifié, aucune donnée de relecture ou de confirmation ouverte. Grille et modèles inchangés.

## Résultat

**Toujours NO-GO.** Le code de renotation tient maintenant les 16 garanties demandées (2 au prévol), et les trois contre-exemples de Dot sont des tests. Mais aucun vrai appel n'est possible : les prix et limites de chaque modèle ne sont pas établis, et la grille et les lecteurs ne sont pas choisis.

À savoir avant de fusionner : **la lecture quotidienne des nouveautés est arrêtée elle aussi** tant que les contrats de prix ne sont pas remplis. C'est voulu : elle passe par le même code.

| | Vérifié sur le code qui servira | Vérifié en simulation seulement | Encore hypothétique |
|---|---|---|---|
| Plafond, réserve, reprise, doublons | Oui, avec un fournisseur inventé | Coupures et pannes | Vrais fournisseurs |
| Maximum d'un appel | Le calcul, et le refus si une donnée manque | Avec des limites inventées | Toutes les limites et tous les prix |
| Masquage du texte envoyé | Oui, sur les 15 628 vraies mesures | | Effet des indices faibles laissés |
| Application, invariants, retour arrière | Oui, sur une copie des vraies données | Maintien des votes et des validations | Coupure de courant réelle |
| Arbitre en batch | Le dépôt et la récolte | Format des réponses | Prix et réglages acceptés en batch |
| Isolation | La garde arrête notre propre code | | Isolation du système : non prouvée |

« Code qui servira » : la commande `annoter --q2`, lancée dans son propre programme. Seule la connexion au fournisseur est remplacée.

## Sceau de Dot

**27 décembre 2026, 12 h 31 : delta technique validé en simulation, pas de GO en production.** Contrôle indépendant de `681f58f` et `fc9fb57`.

- Ses deux contre-exemples du second contrôle, rejoués sur un registre neuf : aucun départ fictif après l'arrêt.
- 116 tests rejoués, 116 réussis : 104 ciblés (dont la vraie commande en simulation, les 16 constats et les trois premiers contre-exemples), puis les 12 d'`ArretGlobalTests`.
- Manifeste : 15 628 lignes, 15 628 identifiants distincts, empreinte `b1ea778a…8676` recalculée et égale à celle de ce rapport.
- Branche propre et production principale inchangée (`git status`) au moment du contrôle.

**Ce que le sceau ne couvre pas**, et qui bloque toujours : prix, contrats et factures réels, batch, grille, lecteurs, décisions d'Olivier.

## 1. Les commits

| Commit | Contenu |
|---|---|
| `75137ae` | Le prévol audité par Dot, tel quel |
| `d9422c6` | Garde des simulations (`garde_2027.py`) |
| `79827d1` | Registre des appels payants (`appels_2027.py`) |
| `2005377` | Masquage du texte envoyé (`masquage_2027.py`) |
| `526267a` | Écriture de la base vidée sur le disque, rotation des copies |
| `47ba9f0` | Renotation par le registre, application en une fois, simulation |
| `d96a5fa` | Les 16 constats visent le vrai code ; prototype retiré |
| `0b79010` | La chaîne tient compte du code de la lecture |
| `cb42f84`, `2b01c50` | Manifeste établi sur le texte réellement envoyé |
| `eb785b1` | Contrats vérifiés avant d'ouvrir la campagne, rien de payé sur une copie |
| `681f58f` | Second contrôle de Dot : une anomalie arrête tous les passages (section 2 bis) |

Le prototype du prévol (son moteur, ses invariants, sa répétition) n'existe plus que dans `75137ae`.

## 2. Les trois contre-exemples de Dot

| Contre-exemple | Avant | Maintenant | Tests |
|---|---|---|---|
| **1.** Coût rendu supérieur à la réserve | Accepté | La réponse et la facture sont gardées, puis plus rien ne part avant un rapprochement à la main | `test_appels_2027` : `contre_exemple_de_dot_cout_au_dessus_de_la_reserve`, `facture_absente_ou_impossible` (absente, négative, NaN, texte) |
| **2.** Identifiant en double ; calculs effacés | Aucune erreur | Refus, base intacte | `test_application_q2_2027` : `contre_exemple_de_dot_uid_en_double`, `contre_exemple_de_dot_calculs_effaces` |
| **3.** Garde contournable | Descripteur, jonction, casse | Chemins résolus, descripteurs vérifiés, sortie limitée à un dossier dédié | `test_garde_2027`, 12 tests |

La règle « 2,5 octets par jeton » ne sert plus qu'au devis. Le maximum d'un appel vient d'un **contrat par modèle** : prix les plus chers, contexte, sortie raisonnement compris, écriture en cache, frais par appel, palier de prix, date de validité, preuve. Un champ vide : refus avant l'envoi.

Trois défauts de plus sont apparus en route, corrigés et testés : après un refus pour plafond, un envoi moins cher déjà dans la file pouvait partir ; la campagne se figeait avant le contrôle des contrats ; une copie de simulation acceptait une vraie commande payante.

## 2 bis. Second contrôle de Dot : l'arrêt vaut pour tout le registre

Dot a trouvé deux défauts dans le registre, avec deux connexions sur le même fichier. Je les ai reproduits avant de corriger, y compris entre deux vrais programmes.

| Défaut | Avant | Maintenant (`681f58f`) |
|---|---|---|
| **Facture douteuse vue par un autre passage** | Un passage déjà ouvert continuait d'acheter | Plus aucune réservation, dans aucun passage ni programme, avant le rapprochement |
| **Passage fermé** | Il achetait encore | Refus définitif, batch compris |
| Campagne close ou remplacée | Ses passages ouverts achetaient encore | Refus ; une campagne finie ne change plus d'état |
| Batch d'une requête déjà reçue | Déposé avec un identifiant faux | Refus |
| Rapprochement sans preuve | Accepté | Refus : montant et preuve obligatoires |

Les trois derniers sont apparus en écrivant les tests.

**Quand l'arrêt tombe, où en est chaque envoi ?**

| L'envoi | Part-il ? | Compté |
|---|---|---|
| Attend son tour de débit | Non. Il n'a rien réservé : l'attente se fait maintenant avant la réservation | 0 $ |
| Réservé, pas encore remis à la connexion | Non. Une dernière lecture du registre précède la connexion ; refusé là, il est « annulé » et repartira sans décision humaine | 0 $, c'est certain |
| Déjà engagé, réponse reçue | Oui, rien ne peut le rappeler | Sa facture ; la réponse est gardée |
| Déjà engagé, sans réponse | Peut-être | Son maximum, jusqu'au rapprochement |

**La fenêtre qui reste** : entre la dernière lecture et la connexion, un envoi est engagé. Au pire, un par fil de chaque programme, plus un batch en cours de dépôt. Si le programme est tué dans cette fenêtre, l'appel est « sans réponse » et compte pour son maximum, même s'il n'est jamais parti.

**Plafond et preuves après un rapprochement** :

- une facture inconnue compte pour la réserve, jamais pour zéro, même redemandée ;
- le plafond de la campagne additionne tous ses passages : en changer, ou corriger une facture, ne rend rien sans montant prouvé ;
- chaque relevé reste dans l'historique, que `appels etat` affiche (`decisions`) ; le dernier montant compte ;
- un passage arrêté par sa propre facture le reste après le rapprochement : il en faut un nouveau ;
- **limite** : `--nouvelle-campagne` ouvre un nouveau plafond total. C'est une décision explicite, pas un contournement automatique.

Le format du registre passe à 2 ; aucun registre réel n'existait.

**Contrôles rejoués pour ce correctif** : 156 tests des modules touchés, dont 13 nouveaux ; onze protections retirées une à une, toutes vues ; la répétition sur 75 vraies mesures, avec pannes et arrêts, six contrôles sur six. Par la vraie commande, une facture douteuse inscrite par une autre connexion en plein passage arrête tout, et la reprise donne le même résultat. La suite complète et le corpus entier n'ont pas été rejoués.

## 3. Les 14 défauts du prévol

| | Défaut | Correction | Où |
|---|---|---|---|
| 1 | Plafond contrôlé sur un coût moyen | Maximum réservé avant chaque appel, par passage et pour toute la campagne | `appels_2027.Registre` |
| 2 | Une panne perdait des réponses payées | Chaque réponse est écrite dès sa réception | idem |
| 3 | Un délai dépassé comptait 0 $ | Il compte pour son maximum jusqu'au rapprochement, et ne repart jamais seul | idem |
| 4 | Modèle sans prix accepté | Refusé | `Contrat` |
| 5 | Batch accepté sur un coût moyen | Somme des maximums, réservée d'un bloc | `Moteur.deposer_batch` |
| 6 | Fournisseur et prix de l'arbitre libres | Imposés dans la requête | contrat, `imposer` |
| 7 | La base d'avant disparaissait | Copie en lecture seule, hors rotation, avec empreintes | `application_q2_2027.instantane` |
| 8 | Lecture partielle appliquée | Tout ou rien pour une renotation | `renotation_q2_2027` |
| 9 | Changement de lecteur invisible | Lecteurs, arbitre et effort comparés ; campagne figée | `lecture_q2_2027.meme_systeme` |
| 10 | Ancienne annotation incomplète | Gardée entière | `lecture_q2_2027.appliquer` |
| 11, 12 | Clé qui ignorait le nettoyage et le découpage | Clé : empreinte de l'adresse et des octets envoyés | `appels_2027.empreinte` |
| 13 | Probabilités perdues | Gardées, et la réponse brute aussi | registre |
| 14 | Nom réapparu après le masquage | Nettoyer, masquer, puis relire le texte ; une fuite arrête tout | `masquage_2027` |

`python .\prevol_renotation_2027.py constats` rejoue les seize garanties : **16 sur 16**.

## 4. Comment une renotation se déroule

1. **Plan** : gratuit, ne crée aucun fichier.
2. **Premier passage** (`--max-cost` et `--plafond-total`) : les mesures, leurs textes et les modèles sont figés. Un changement ensuite est refusé.
3. **Relances** : la même commande reprend. Une réponse reçue n'est jamais redemandée. Un appel sans réponse attend une décision (`appels rapprocher` ou `appels redemander`, avec une preuve).
4. **Application** : seulement quand tout est lu. Copie de l'état d'avant, calcul en mémoire, contrôle, export, puis base. Un seul écart imprévu et rien n'est écrit.
5. **Retour** : `--retour-arriere` remet la base et l'export à l'octet près. Il garde les décisions prises depuis et l'état quitté, et refuse si des mesures sont arrivées entre-temps.

Le contrôle avant écriture porte sur le nombre, l'unicité et l'ordre des mesures ; l'égalité complète des mesures non relues ; une liste fermée de champs modifiables pour les autres ; les anciennes annotations et versions ; les motifs de validation ; les votes et les validations dans l'export.

## 5. Masquage

Mesuré sur les 15 628 mesures à lire, en lecture seule :

- **1 039 mesures laissaient un indice sûr** de leur auteur avec l'ancien masquage ; aucune avec le nouveau, pour les noms et formes connus. Une personne absente des listes n'est pas vue.
- 1 492 textes changent, dont 425 où des mots courants étaient effacés à tort (« debout », « reconquête »).
- **313 mesures gardent un indice faible**, laissé exprès : adjectif d'un courant (226), fonction ou lieu (50), slogan (37). Les effacer abîmerait le sens. Leur effet sur la notation n'est pas mesuré ; je n'en suppose aucun, et rien ne prouve qu'il soit nul.
- Citations publiques, base et preuves : inchangées. Le masquage ne touche que la copie envoyée.
- Les adresses des sites publics (insee.fr…) sont masquées aussi.

## 6. Simulations

Par la vraie commande, sur des copies des vraies données, avec un fournisseur inventé. **Les montants sont fictifs.**

| | 60 tirées au hasard | 400 tirées au hasard | Corpus entier |
|---|---:|---:|---:|
| Mesures dans la copie | 75 | 496 | 15 835 |
| Appels, passage sans incident | 451 | 3 012 | 99 508 |
| Appels avec incidents | 458 | 3 020 | non joué |
| Appels sans réponse, redemandés après accord | 19 | 19 | — |
| dont payés deux fois | 5 | 5 | — |

La copie contient en plus des mesures rares : en révision, en attente, votées ou corrigées.

Incidents joués : programme tué pendant un appel, pendant l'écriture d'une réponse et entre l'export et la base ; délai dépassé, erreur 500, refus de débit, réponse illisible, réponse coupée, facture absente. Résultat à 60 et à 400 :

- même base et même export qu'un passage sans incident, aux dates près ;
- registre et relevé du fournisseur d'accord ; aucun envoi répété sans décision enregistrée, sauf le second essai permis pour une réponse illisible, payé lui aussi deux fois ;
- plafonds tenus ; relance après la fin : aucun appel ;
- retour arrière à l'octet près.

**Corpus entier**, passage sans incident (code du commit `d96a5fa`), compté par un script séparé du code d'application :

| | Avant | Après |
|---|---:|---:|
| Mesures, identifiants distincts | 15 835 | 15 835 |
| Lignes de l'export | 15 252 | 15 252 |
| Propositions en révision | 541 | 541, lignes identiques |
| Mesures en attente, non publiées | 376 | 376 |
| Versions de textes | 28 627 | 28 627, identiques |
| Mesures notées par le nouveau système | 0 | 15 628 |
| Anciennes notes gardées entières | | 15 194 sur 15 194 |

- Registre et relevé du fournisseur d'accord sur les 99 508 appels ; aucun répété. Les citations, sources, sujets et rôles de l'export n'ont pas bougé.
- Retour arrière : base et export identiques à l'octet près, en 23 secondes.
- Durée : six minutes de préparation, 34 minutes d'appels inventés, deux minutes et demie d'application. La base passe de 194 à 237 Mo, car chaque ancienne note est gardée.
- Il n'y a aujourd'hui **aucun vote relié ni aucune date de validation dans l'export** : leur maintien n'est vérifié que sur des données d'essai.

En plus, `test_renotation_q2_2027` tue le programme à 14 moments différents, et `test_appels_2027` fait travailler deux programmes à la fois sur le même registre.

**Les tests voient-ils les défauts ?** Onze protections ont été retirées une à une sur des copies jetables du code (plafonds, doublons, facture douteuse, contrôle avant écriture, tout ou rien, fuite après masquage, jonctions, descripteurs). Dix faisaient échouer un test ; la onzième, l'arrêt quand un nom reste visible, n'était pas couverte : le test est ajouté.

**Vitesse** : 5,5 appels par seconde avec 4 appels simultanés et 10,3 avec 12, pour des réponses en 0,5 seconde. Le registre s'écrit sur le disque deux fois par appel, ce qui plafonne vers 13. Soit 2 h 30 à 5 h pour environ 94 000 appels de lecture ; la vraie durée dépend des fournisseurs. Il faut aussi environ six minutes de préparation par lancement.

## 7. Isolation : ce que la garde ne prouve pas

`garde_2027.py` est un crochet dans Python. Il arrête une erreur de notre code, pas un code hostile. Lui échappent :

- une extension compilée, ou SQLite par `ATTACH`, qui ouvre un fichier ou une connexion sans le signaler ;
- un code du même processus qui désarme la garde ;
- un dossier remplacé par une jonction entre le contrôle et l'ouverture ;
- un fichier ouvert avant l'entrée dans la garde.

Pour une preuve, il faut une isolation extérieure : par exemple le bac à sable de Windows, réseau coupé, données d'origine en lecture seule. **Je ne l'ai pas essayé.** Exemple de configuration à relire avant usage :

```xml
<Configuration>
  <Networking>Disable</Networking>
  <MappedFolders>
    <MappedFolder><HostFolder>D:\Temp\copie_sans_env</HostFolder><SandboxFolder>C:\source</SandboxFolder><ReadOnly>true</ReadOnly></MappedFolder>
  </MappedFolders>
</Configuration>
```

Monter une copie sans le `.env`, jamais le dossier du projet, qui le contient. Python doit aussi être disponible dans le bac à sable.

## 8. Ce qui bloque encore

**Avant tout appel réel**

1. **Contrats de prix** (`donnees/contrats_appels_2027.json`) : contexte, sortie maximale, écriture en cache, frais par appel et date de validité à relever pour chaque modèle. Rien n'a été inventé : les champs sont vides.
2. **Arbitre** : sans le nombre de jetons que le fournisseur ajoute à notre texte, la réserve d'un appel vaut le contexte entier du modèle. Le plafond bloquerait alors très tôt.
3. **Batch** : l'acceptation du fournisseur et du prix imposés dans un batch n'est pas vérifiée. Un batch ne s'annule pas.
4. **Un premier essai réel minuscule**, avec plafond écrit, pour confronter le registre à une vraie facture.

**Décisions d'Olivier** : grille q3, lecteurs et arbitre, sort des 541 propositions en révision et des 376 en attente, indices faibles, plafonds.

**Limites connues**

- Extraction, rapprochement, sous-thèmes, réponses par sujet et programmes d'essai gardent l'ancienne boucle d'appels, avec ses défauts.
- Les outils de relecture (`relecture_q2_2027.py`) cherchent les lectures dans l'ancien cache : ils ne verront pas celles du registre.
- Les lectures d'essai de la destination servent encore à `--destination`, pas à une renotation.
- Une collecte ou une décision qui change un texte pendant une campagne la bloque : ne pas lancer `mise-a-jour --complet` avant la fin.
- Coupure de courant : l'écriture est vidée sur le disque à chaque étape, mais seul l'arrêt brutal du programme a été joué.

**Fusion** : `referentiel-q2-v8` et `dialogue-decision` n'ont de conflit avec cette branche que dans `CLAUDE.md` et `SUIVI_PROJET.md` ; `pipeline-unifie` n'en a aucun.

## 9. Où chercher une faille

1. **`appels_2027.Contrat.maximum`** : un poste de facture que le contrat ne prévoit pas ?
2. **`Registre.reserver`** : deux programmes qui dépassent ensemble le plafond, ou qui envoient la même requête ?
3. **`application_q2_2027`, `CHAMPS_BASE` et `CHAMPS_EXPORT`** : un champ permis qui ne devrait pas l'être ?
4. **`masquage_2027.fuites`** : un nom de candidat ou de parti absent des listes ?
5. **`simulation_q2_2027`** : le fournisseur inventé et les contrôles viennent du même auteur que le moteur. C'est la limite principale de ces preuves.

## 10. Refaire les contrôles

```powershell
python -B -m unittest discover -s tests                                                  # environ 4 minutes en série
python -B .\prevol_renotation_2027.py constats                                           # 16 garanties, quelques secondes
python -B .\simulation_q2_2027.py repeter --racine "D:\Temp\presid\boussole civique" --dossier D:\Temp\rep60 --echantillon 60   # une minute
python -B .\prevol_renotation_2027.py inventaire --racine "D:\Temp\presid\boussole civique"   # manifeste, six à sept minutes
```

`--dossier` doit être neuf. `--sortie` du prévol n'accepte plus qu'un sous-dossier de `runs/prevol_renotation/`.

- **Tests** : 810 réussis dans 67 fichiers, avant le second contrôle ; 156 rejoués après (section 2 bis). Cinq tests ou classes de tests d'interface sont sautés : Chromium n'est pas installé pour Playwright. Aucun fichier de `web/` n'a changé.
- **Manifeste** : 15 628 identifiants, les mêmes que ceux contrôlés par Dot ; 1 492 textes différents, tous par le masquage ; devis inchangé. Empreinte `b1ea778a2eb61a5b36b8375a391f7097f1426e266f0fe4993523791aeb1f8676` (celle de l'ancien texte était `6d58c08f…e921`).
- **Empreintes** : 158 fichiers de la copie principale (racine et `donnees/`), SHA-256 identiques entre 10 h 12 et 12 h 00 ; 18 dossiers scellés ou en cours de relecture, mêmes tailles et mêmes dates, contenu jamais ouvert. Les autres copies de travail n'ont pas été recontrôlées.
