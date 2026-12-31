# Suivi : fiche d'une proposition et classement par sujet, d'après huit critiques UX (2026-12-23)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 17](17_2026-12-22_migration_sujets.md) · [Suivant · 19](19_2026-12-23_tableaux_des_documents.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**P0, puis des P1 : focus rendu à la fermeture, jauges et graphiques, faits sur la branche `ux-fiche-sujet` (worktree
`.claude/worktrees/ux-fiche-sujet`, partie de `8214e78`), fusionnés dans `pipeline-unifie` et poussés le 2026-12-23
(`81ea9a5`). Ensuite, sur la même branche : survols, repères et touche V (`b8ffbec`), fusionnés et poussés le même
jour. Publié sur Atlas le 2026-12-23 (`d41ab09`).** Aucun appel payant, aucune donnée, aucun code de réponse ni aucune question changés : seuls l'affichage,
les textes et les tests bougent.

Point de départ : huit critiques de deux captures (`m-attal-0715`, responsabilité budgétaire, en sombre ; `m-attal-0717`,
excuse de minorité, en clair) et leur synthèse du 2026-12-23. Elles sont dans les téléchargements d'Olivier, pas dans le dépôt.

## Ce qui n'allait pas (vérifié dans le code et l'export)

- La réponse « la citation ne permet pas de trancher » (code `N`) passait avant une réponse trouvée (0717), et s'affichait deux
  fois de suite en gras (0715).
- Rien ne disait que le résumé n'est pas une citation, ni ce que « non relue » couvre.
- « Même réponse », « réponse opposée » laissaient croire à un accord ou à un désaccord entre candidats, alors qu'il s'agit de
  cases de classement qui réunissent souvent plusieurs cas.
- Un guillemet fermant manquait à 13 extraits (il était resté au début du contexte).

## Décisions

- **Ordre de la fiche** : résumé, extrait du document et sa source, passages rattachés, relecture, axes affichés, classement
  par sujet, votes, puis « Détail de l'analyse » replié (caractéristiques, autres axes, lecture par les modèles) et le
  signalement. Chaque repli annonce son contenu en mots. Les pastilles sont retirées, leur contenu et leurs explications sont
  dans ces replis.
- **« Résumé · pas une citation »**, et non « Résumé de l'Atlas » comme le proposait la synthèse : 183 fiches d'Attal, dont les
  deux des captures, portent le résumé écrit par la campagne elle-même (lu sans modèle par `fiches_2027.py`). L'attribuer à
  l'Atlas serait faux, et l'export ne permet pas de distinguer les deux cas. (Depuis le 2026-12-26, il le permet : section « L'auteur du
  résumé ». Ces fiches sont en fait 224, dont 222 publiées : 37 mesures créées depuis une page de campagne n'avaient pas été comptées.)
- **« Extrait du document source »**, et non « citation du candidat » : ces pages parlent souvent de lui à la troisième personne.
- **Trois vérifications, trois mentions** : la validation humaine enregistrée (« Non relue », « En révision », « Non reprise »,
  « Pas de relecture enregistrée », « Validation humaine enregistrée ») ; l'accord des deux modèles, dans « Lecture par les modèles » ;
  le classement par sujet, « automatique, non vérifié par une personne ». Aucune ne vaut pour une autre.
- **Dire ce qui est enregistré, pas ce qui a eu lieu** (ajustement du même jour, après relecture) :
  - sans badge, la fiche ne dit plus « personne n'a validé », mais « aucune validation humaine du résumé ni des positions n'est
    enregistrée pour cette version ». Même formule pour « Non relue » : les relectures au hasard, par exemple, ne sont pas dans
    l'export ;
  - « aucune vérification n'est en attente » est retiré : 407 des 3 187 fiches sans badge sont dans la file, pour un motif qui
    ne donne pas de badge (393 divergences entre lecteurs, 22 aides sans effet, parfois les deux) ;
  - `lec.val` ne garantit pas que résumé et positions ont été validés. C'est la date d'une décision sur la version du texte ;
    le bouton « Mesure distincte → valider » pose la même pour écarter un doublon, et une nouvelle lecture change les positions
    sans l'effacer. La fiche dit donc « Validation humaine enregistrée », sa date, et ce qu'elle ne permet pas de savoir. Un
    point signalé après la validation est annoncé, au lieu d'être masqué. Enregistrer la portée d'une validation toucherait au
    tableau de bord et à l'export : pas fait ici.
- **Réponses déterminées d'abord**, avec leurs rapprochements. Les silences viennent après, en une ligne repliée chacun, et ne
  sont jamais confondus : `N` « Réponse non déterminée d'après l'extrait », `X` « Questions auxquelles elle ne touche pas »,
  absence de code « pas encore lue ». Le repli donne les questions exactes, leurs réponses possibles, et les autres
  propositions du même candidat qui y sont classées. La vue « Sujet » sépare de même `N` et `X`.
- **Vocabulaire** : « Même catégorie de réponse », « Catégorie de réponse opposée », « Même catégorie descriptive », « Autre
  catégorie », partout (fiche, carte, pages fixes, Avertissement, Méthode, visite, aide). Quand l'intitulé d'une catégorie
  contient « ou », la fiche ajoute : « Cette catégorie réunit plusieurs cas : la proposition peut n'en couvrir qu'un. »
- **Boutons nommés d'après leur destination** : « Comparer les candidats sur ce sujet », « Voir ce sujet sur l'axe … »,
  « Toutes les citations du sujet ».
- **Confiance** en une échelle (faible, moyenne, élevée, très élevée), dite « confiance du modèle ». « Axes sans rapport »
  devient « axes sans note » : l'export ne dit pas si l'axe est hors sujet ou inconnu.

## Contrôles

- P0 : 565 tests passent, dont 8 nouveaux dans un vrai navigateur (`tests/test_fiche_interface_2027.py`, ignorés sans
  Chromium : `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`).
- Les 13 743 fiches de l'export du 2026-12-22 construites une à une en « Rangées », et une partie en « Sujet » et « Carte » :
  aucune erreur, aucun ordre faux, aucune question perdue, aucun extrait modifié sauf les 13 guillemets rendus.
- Vus à l'écran : 0715 et 0717 en clair et en sombre, téléphone (375 et 320 px), équivalent d'un zoom à 200 %, noms masqués,
  deux réponses classées ; lus par script : `N` et `X` mêlés, en révision, non reprise, sujet sans question, reprise, visite
  guidée, aide « ? », vue en liste. Aucun texte de la fiche sous 4,5:1, aucun débordement.
- **Pas testé** : téléphone réel, lecteur d'écran, lecteurs humains. Aucune fiche validée n'existe dans l'export (aucun
  `lec.val`) : cet affichage n'est couvert que par un test et par des cas simulés dans la page.

## P1 : interface et accessibilité

Par ordre conseillé. Les points 1 à 8 sont faits ; pour le 9, le protocole est prêt et il reste à voir les lecteurs.

1. **Focus rendu à la fermeture : fait** (défaut antérieur au chantier). Au clavier, toutes les croix (fiche, thème, sujet) et
   Échap ramènent à la ligne ou à la marque de ce qu'on lisait (`affichage.js` : `fermerFiche`, `rendreFocus`).
   - Si l'on est passé d'une fiche à une autre, on revient à la dernière lue, celle que la vue encadrait. Une proposition
     classée sous deux questions : à la question d'où l'on venait. Un thème ou un sujet : à sa marque chez le candidat où
     l'on était. Sans marque visible : au candidat, sinon au bouton de la vue.
   - Un focus encore en place n'est jamais déplacé. À la souris, rien ne prend le focus ; ouvrir à la souris puis fermer par
     Échap y ramène.
   - Le focus revient seul : ni bulle, ni constellation dépliée, ni caméra. La ligne est ramenée au milieu de l'écran si elle
     en était sortie ou passait sous un entête collé.
   - Corrigé au passage : « Revenir à la liste » au clavier, sans ligne choisie, levait une erreur.
   - Contrôles : 7 tests au clavier ; sur l'export réel, animations comprises, les quatre vues à 1440 et 390 px, sans focus
     perdu ni erreur. Pas testé : lecteur d'écran, téléphone réel.
   - **D'une fiche à l'autre : fait** (section « Le focus dans la fiche »).
2. **Jauges : fait** (section suivante). « Obstacle juridique » allait du brun au vert et « Majeur » s'écrivait au milieu alors que
   le point était à gauche. Le glisser d'un axe vers la carte a son équivalent au clavier et au doigt depuis le 2026-12-24 (section
   « Cibles, formulations, choix d'un axe »).
3. **Cibles sous 24 px : fait** le 2026-12-24 (même section). Relevé de départ : `+1` (22), titre de la source et « Comprendre ce classement » (16, liens dans une phrase, donc
   exemptés par WCAG 2.2), « Comment lire les rapprochements ? », « 12 axes sans note » (18), « Les montrer à leur place »,
   « Revenir à la réponse » (17). À porter à 24, 44 sur téléphone pour les commandes principales. Remesuré après le focus, replis
   ouverts : 12 genres de commandes sous 24 px à 1440 px, 9 à 390 px, liens dans une phrase compris.
4. **Pages fixes** (`/themes/<thème>/<sujet>`) **: fait** le 2026-12-24. Mêmes mots et même ordre que dans la fiche.
5. **Libellé court « Moyen »** (`dette-deficit`) **: fait** le 2026-12-25 (section « Le libellé Moyen »), visible au prochain export.
   « Financement », proposé ici d'abord, ne convenait pas.
6. **Taille et largeur : fait** le 2026-12-25 (section « La taille des textes de jauge »). Résumé à 15 px, extrait à 14, mais des textes de
   jauge à 11 ou 11,5. Colonne plus large essayée, pas retenue.
7. **Origine du résumé : fait** le 2026-12-26 (section « L'auteur du résumé »), visible au prochain export.
8. **Avertissement, Méthode et Coulisses : fait** le 2026-12-24.
9. **Essai avec quelques lecteurs** : que propose cette mesure, qui parle dans l'extrait, qu'a déduit l'Atlas, est-ce relu ?
   **Protocole prêt** le 2026-12-26 ([essai_lecteurs_fiche_2027.md](../notes/essai_lecteurs_fiche_2027.md)) : cinq personnes, quatre fiches, réponses
   attendues et règles de décision fixées d'avance. À faire après un export, avant de publier.

## Le langage de la constellation dans la fiche (intégré)

Retour d'Olivier : il apprécie la clarté de P0 et tient au langage de la constellation ; la fiche ne doit pas devenir un texte.
Principe : **le graphique permet de comprendre en un regard, le texte précise, la citation vérifie.** Des variantes ont été
comparées sur les mêmes cas (`m-attal-0717`, `m-attal-0715`, `m-dupont-aignan-0411`, 1440 et 390 px) avant de choisir ; Olivier a
retenu les quatre recommandées.

| Sujet | Intégré | Écarté, et pourquoi |
|---|---|---|
| Jauge | même piste, mêmes pôles, même curseur ; le mot à côté du nom de l'axe ; bornes des bandes des « Rangées », ou paliers des notes calculées | mot au-dessus du curseur : juste, mais une ligne de plus par jauge |
| Couleurs | indigo et gris pour « Obstacle juridique », ocre et indigo pour l'effet sur les revenus, dans `UI`, donc sur la carte aussi | ocre et vert : jugent, et se confondent pour un daltonien (écart 5,4 pour 8 visés) |
| Constellation | l'étoile du candidat (tous thèmes réunis) sur la jauge, avec le rond de la proposition ; bloc « Où elle se place » en vue « Sujet », trois axes d'orientation au plus | mini-carte : 161 propositions sur 13 743 ont une note sur les deux axes de départ, 1 217 sur les deux axes les mieux adaptés à leur sujet ; la jauge en sert 9 748 (71 %). Points des autres candidats : illisibles et sans nom |
| Candidats par catégorie | une colonne par candidat, un trait entre ses catégories ; étoile vide pour « non déterminée », « autre aspect » et « pas encore lue », chacune sur sa ligne ; absence de proposition écrite ; listes de P0 repliées dessous derrière les noms | un rang par candidat compté une fois : « plusieurs catégories » y cache 8 des 12 candidats classés sur le nucléaire |
| Pictogrammes | source, relecture, financement, § (juridique), public, toujours avec leurs mots ; une coche seulement si une validation est enregistrée | balance pour le juridique : déjà le thème Sécurité |

Où c'est : `fiche.js` (`slider`, `cleJauges`, `caracteristiquesDetail`), `donnees.js` (`programmeDe`, `pictoMot`), `reponses.js`
(`repartition`, `graphiqueRepartition`), `etat.js` (`crans`, `motAxe`), aide dans `aide.js`.

- Constat : les listes de P0 montraient deux fois un candidat classé dans deux catégories (nucléaire : 18 lignes pour
  11 candidats). Sur les 40 questions, c'est le cas de 69 couples candidat et question.
- Corrigé en intégrant : « plus d'état » (le mot perdait sa majuscule, déjà avant ce chantier dans « Autres axes ») ; les paliers ne
  sont montrés que pour une proposition, car la moyenne d'un candidat ou d'un thème peut tomber entre deux ; le rond a la même
  forme sur toutes les jauges d'une proposition. 26 notes de l'ancien questionnaire (33 ou 67) tombent entre deux paliers.
- Contrôles sur l'export réel : 40 questions recomptées à part, aucun écart, 20 candidats chaque fois ; 73 positions d'étoiles
  égales à celles de la carte ; 160 fiches (chaque question, chaque mot de chaque axe), replis ouverts, sans débordement à 1440 et
  360 px ; glisser d'une jauge vers la carte, aide et « Noms masqués » vérifiés. Six tests ajoutés, trois adaptés. Pas testé : lecteur
  d'écran, téléphone réel.
- Coût en hauteur à 1440 px : +17 % sur l'excuse de minorité, +5 % sur la responsabilité budgétaire, −2 % sur les EPR2 (à 390 px :
  +20 % sur la première, −1 % sur la dernière).
- Limite : cinq étoiles de candidats sont sous 3 pour 1 de contraste en clair (Branco 2,15), deux en sombre. Ce sont les
  couleurs de la carte ; les noms écrits sous le graphique y répondent. Changer les couleurs est un autre sujet.
- Non repris : les curseurs miniatures de la fiche d'un candidat (« Ses thèmes »), où le mot reste dessous.
- Captures comparées : `runs/essais_visuels_2026-12-23/comparatif.html` (hors du dépôt). Le prototype cliquable de ce dossier ne marche
  plus que sur le commit `3c219cd` : ses variantes sont maintenant dans la page.
- Alignements (signalés par Olivier sur une capture, après la fusion) : dans l'en-tête d'une fiche, candidat, thème et sujet étaient
  sur trois lignes de base (jusqu'à 3 px d'écart) ; le picto du titre de « Sujet » était 4 px trop bas. Cause : un picto placé en
  premier donnait sa ligne à la rangée. Règle : **le mot donne la ligne, l'étoile ou le picto se centre sur lui** (`.fil-titre svg`,
  `.nv-titre .chip-picto`). Écart restant : 0,3 px au plus. Même défaut corrigé dans les fiches de candidat et de thème ; les autres
  étoiles et pictos de 20 vues, à 1904 et 390 px, sont à 1,4 px au plus de leur mot, ou centrés exprès sur une carte de deux
  lignes. Un test ajouté (579 en tout).

## Se repérer : survols, proposition ouverte, touche V, thèmes et sujets

Demandé par Olivier le 2026-12-23, sur la version fusionnée. État des lieux mesuré avant et après par un script, sur l'export réel :
14 vues, une quarantaine d'éléments survolés, et combien d'autres changent d'aspect.

- **Survols** : rien ne réagissait dans « Sujet », ni dans le fil d'Ariane, ni dans les tableaux, ni au nom d'un candidat ou à un point
  dans les « Rangées » ; et la fiche ne répondait jamais à la vue. Un seul mécanisme maintenant, `web/constellation/survol.js` :
  chaque élément dit ce qu'il désigne (`designe`) et ce dont il fait partie (`partie`) ; ce qui correspond ressort partout. Le reste ne
  s'efface que dans les vues qui comparent (`data-lot`), jamais dans un texte ni entre des sujets sans rapport.
- **Proposition ouverte** : un anneau à l'encre, détaché du point par un filet de papier, le même sur la carte, dans une marge, dans les
  « Rangées » et devant sa ligne dans « Sujet ». Il respire trois fois à l'ouverture (3 s chacune), puis seulement quand la souris est
  sur la vue ; immobile si le système demande moins de mouvement. Pas de lueur : le halo dit l'importance. Ouverte depuis la
  fiche, la ligne ou la rangée est amenée à l'écran.
- **Touche V** : tenue, toute la carte s'affiche et la proposition survolée (sinon l'ouverte) est cerclée ; relâchée, on retrouve
  exactement son cadrage. Appui bref : la vue reste jusqu'à V, Échap ou un clic. Sans effet dans un champ, une autre page,
  la visite et les autres affichages. Annoncée dans l'infobulle d'une proposition, sur « Recadrer » et dans l'aide.
- **Thème ou sujet** : la même proposition avait deux adresses selon le chemin (« Énergie › Nucléaire › Dupont-Aignan » ou
  « Dupont-Aignan › Énergie », sans son sujet), et un sujet portait le picto de son thème. Un seul ordre : **thème › sujet › candidat ›
  proposition**, dans le fil comme dans l'en-tête des fiches ; un mot et un signe par niveau, ceux des « Rangées » : disque et picto
  pour un thème, rond et nombre de propositions pour un sujet, étoile, point. Un nom mène partout au même endroit : un thème ou un sujet
  chez tous les candidats, un candidat à sa fiche.
- Le clic sur le fond de la carte ne suit donc plus le fil : il referme ce qu'on vient d'ouvrir (la proposition, puis sa pastille, puis la
  fiche du candidat).
- Trouvé en route et corrigé : une proposition ouverte hors de la sélection redessinait la vue sans amener sa ligne à l'écran ; un
  nom déclaré deux fois entre deux scripts bloquait la page, ce que `node --check` fichier par fichier ne voit pas (la portée est commune).
- Tests : 8 ajoutés, 1 adapté (587 en tout). Sur l'export réel : 60 images par seconde avec l'anneau, aucun débordement à 1440 et 390 px,
  noms masqués respectés. Pas testé : lecteur d'écran, téléphone réel.
- Limite : une proposition sans note sur les deux axes n'est pas sur la carte ; elle n'a donc pas d'anneau. Sa fiche reste ouverte.

- Filet de couleur du candidat, dans « Sujet » (signalé par Olivier sur une capture) : il passait sous le fond du nom choisi et de la
  proposition ouverte, qui débordent de 5 px. Il est maintenant à côté du bloc, dans l'intervalle des colonnes (8 px au moins de 340 à
  1920 px). Un test ajouté (592 en tout). `2c65b58`, fusionné, poussé et publié le même jour.

## Le focus dans la fiche

Au clavier, toute commande de la fiche la redessine, et le focus retombait en haut de la page. Mesuré sur l'export réel, une commande de
chaque genre, dans 9 vues, à 1440 et 390 px : 22 genres sur 43 le perdaient sur grand écran ; plus aucun.

- **Autre fiche** (proposition, candidat, thème, sujet) : le focus va à son titre, cerclé ; Tab continue dans la fiche. Sur une colonne aussi,
  où il allait à la fiche entière.
- **Même fiche** (déplier, trier, filtrer) : la même commande, reconnue à son nom, ou à son rang si elle déplie. Une commande qui disparaît en
  servant (« Tout afficher ») : le titre, jamais sa voisine.
- **Autre vue** (« Comparer les candidats sur ce sujet », « Voir ce sujet sur l'axe … », « Revenir à … ») : la proposition qu'on lisait, dans cette
  vue ; à défaut, le bouton de la vue.
- À la souris, rien ne change. La fiche n'est plus annoncée en entier quand le focus y est déjà (`aria-live`) ; « + n autres » et « Voir les n
  autres » disent s'ils sont dépliés (`aria-expanded`).
- **Trouvé en contrôlant, déjà en ligne, à la souris aussi** : dans « Sujet », ouvrir depuis la fiche une proposition rangée dans une liste repliée
  en bas de page faisait défiler jusqu'à une ligne invisible, et poussait hors de l'écran la fiche qu'on venait d'ouvrir. La liste se
  déplie et la fiche reste entière (`survol.js` : `amenerOuverte`, `centrerVue`).
- De même, « Réduire à l'extrait » après un long passage (les tableaux publiés le même soir en font) laissait l'extrait au-dessus de l'écran ;
  il y est ramené.
- Six tests ajoutés, dont cinq échouent avec l'ancien code ; le sixième garde l'usage à la souris. Pas testé : lecteur d'écran, téléphone réel.
- `pipeline-unifie` (tableaux et pages des citations, `be360d4`) est repris dans la branche : 662 tests passent, focus remesuré avec une fiche à
  tableau. Fusionné en local, poussé et publié le 2026-12-24.

## Le nom du thème au survol, sur la carte (2026-12-24)

- Demandé par Olivier sur une capture : un thème ouvert chez tous ne laisse que les noms des candidats, et « Attal » se lit deux fois, sur son
  étoile et sur sa pastille. La pastille reliée à ce qu'on survole (elle-même, une proposition, une marge) dit maintenant « Attal · Emploi ».
- Même sans thème ouvert, ce nom pouvait manquer faute de place, surtout dans les marges : celui de la pastille sous la souris est toujours placé
  (`HL.sur`, `placerEtiquettes`). Toutes les marques survolées une à une dans douze sélections : plus aucun manque.

## Cibles, formulations, choix d'un axe (2026-12-24)

- **Cibles** (`affichages.css`, « les cibles de la fiche ») : plus aucune commande de la fiche sous 24 px, à 1440 comme à 390 px (il y en avait 13
  genres). Au doigt, 44 px pour ce qu'on touche le plus (fermer, « Lire le contexte », « Revenir à … », lignes de propositions et de sujets,
  puces de candidats, `+1`), 36 pour le reste. Trois restent à 24 au doigt : les noms de l'en-tête et les liens dans une phrase. Les fiches
  s'allongent de moins de 5 % sur ordinateur, jusqu'à 14 % sur téléphone. Les pages fixes et la barre du haut n'ont pas été mesurées.
- **Pages fixes** : « Réponse non déterminée d'après l'extrait », après les réponses trouvées ; « Ne touche pas à la question du sujet : la
  proposition porte sur un autre aspect. Ce n'est ni un accord, ni un désaccord. » Une proposition pas encore lue ne dit rien.
- **Pages d'information** : « 75 % n'ont pas encore été relues par un humain » laissait croire que les 25 % restants l'étaient. Dans l'export, aucune
  des 13 743 propositions publiées n'a de validation humaine enregistrée ; la page le dit, puis compte la mention « Non relue »
  (`motValidees`). L'échantillon tiré au hasard et relu à la main reste décrit dans Coulisses : il mesure la justesse, il ne valide pas des fiches.
- **Choix d'un axe** (`axeDepuisFiche`) : le nom de l'axe, dans une jauge, déplie « Axe horizontal / Axe vertical » (« Axe des rangées » dans
  cette vue, rien dans « Sujet » ni dans la liste). Au clavier, au doigt (le glisser n'y existe pas) et à la souris. Le focus suit la jauge quand
  elle passe parmi les axes affichés ; Échap referme le choix, pas la fiche.
- Trois tests ajoutés et deux adaptés, qui échouent avec l'ancien code. Pas testé : lecteur d'écran, téléphone réel.

## La taille des textes de jauge (2026-12-25)

- **Règle** (`style.css`, « Jauges ») : 13 px pour le nom de l'axe et ses pôles, 13,5 pour le mot de la position, 12 au moins pour le reste
  (confiance, décompte, « expérimental », légende). Avant : 12,5, 12, 13 et de 10 à 11,5.
- **Tableau « Ses thèmes »** : c'est là que les textes étaient les plus petits (10,5 et 11 px), et un mot trop long y était coupé
  (« Protection renfor… » sur 9 des 20 lignes de la fiche d'Attal au téléphone). Il passe maintenant à la ligne. La piste est en face du nom du
  thème et le mot en face du décompte : un mot sur deux lignes ne décale plus la piste voisine. « 126 propositions · 11 sujets » laissait
  « sujets » seul sur une ligne ; c'est « 126 prop. · 11 sujets », en entier pour un lecteur d'écran.
- **Hauteur** à 1440 et 390 px : fiche d'un candidat −11 et −7 % (le décompte tient sur une ligne), proposition +1 et 0 %, thème +1 et +3 %.
- **Coût** : la confiance du modèle passe plus souvent sous le nom de l'axe, 41 % des jauges d'orientation contre 24 % à 1440 px, 61 % contre
  48 % à 390 px (11 561 notes mesurées). Réglé le jour même, section suivante.
- **Écarté** : des textes encore plus grands (13,5 et 14 px, 74 % à deux lignes au téléphone) ; une colonne de 432 px au lieu de 403 à 1440 px, qui
  ramènerait ces 41 % à 8 mais prendrait 29 px à la carte.
- **Contrôles** sur l'export réel : 603 fiches (candidats, thèmes, propositions, neuf paires d'axes) à 1440 et à 360 px, rien sous 12 px, rien de
  coupé, pistes alignées ; clair, sombre, téléphone. Un test ajouté, qui échoue avec l'ancien style. Pas testé : téléphone réel.
- Restent sous 12 px, hors des jauges : le nombre dans les ronds de sujet (10 et 11), le thème et l'importance sous le titre d'une proposition
  et les deux boutons de tri (11,5).

## L'étoile sur la jauge et la confiance en barres (2026-12-25)

Deux remarques d'Olivier sur l'aperçu : l'étoile qui sort de la jauge « ressemble trop à un bug », et la confiance devrait être abrégée ou dessinée.

- **Étoile** : quand le rond la couvrait (moins de 3,5 % d'écart, soit 24 % des jauges d'économie et d'environnement), elle passait 9 px au-dessus
  de la piste. Elle y reste maintenant toujours. À l'ancienne taille (17 px sous un rond de 13), elle disparaissait sous le rond ; elle fait
  22 px, le rond 10 avec un trait de 1,5 : au même endroit, on voit une étoile avec un point au cœur, comme sur la carte. Vérifié dans les
  couleurs de dix candidats, en clair et en sombre. Écarté : un filet clair autour du rond, qui découpe l'étoile en miettes.
- **Confiance** : « confiance » et quatre barres croissantes, une par niveau (faible, moyenne, élevée, très élevée), alignées à droite d'une
  jauge à l'autre (`confianceEl`). Le niveau en mots et la valeur sont dans l'infobulle, au toucher et pour les lecteurs d'écran, qui ne
  l'entendaient pas dans une jauge sans bouton ; l'aide explique les barres.
- **Essayé sur les mêmes fiches** (part des jauges d'orientation où la confiance passe à la ligne, à 1440 puis 390 px) :

  | Écriture | 1440 px | 390 px | |
  |---|---|---|---|
  | « confiance du modèle : moyenne » (avant) | 40 % | 61 % | |
  | « confiance moyenne » | 0,2 % | 6,5 % | juste, mais rien ne se compare d'un coup d'œil |
  | « moyenne » et barres | 0 % | 1,4 % | « protection renforcée … faible » se lit comme une protection faible ; une ligne de légende en plus |
  | barres seules | 0 % | 0 % | même légende à ajouter |
  | **« confiance » et barres** | 0 % | 2,7 % | retenu |

- **Coût** : le niveau n'est plus écrit en toutes lettres dans la jauge, ni « du modèle », qui se lisent dans l'infobulle.
- **Contrôles** : 150 propositions réelles (535 jauges, 124 étoiles) à 1440 et 390 px (en sombre à 1440 px seulement) : aucune étoile hors de la piste, rien ne
  déborde. Fiche d'une proposition un peu plus courte (−27 px). Deux tests ajoutés, qui échouent avec l'ancien code ; suite complète verte (768).
  Pas testé : téléphone réel, lecteur d'écran.

## Le libellé « Moyen » (2026-12-25)

- **Où il se lit** : seulement dans la ligne repliée qui nomme les questions sans réponse (« Questions auxquelles elle ne touche pas : déficit,
  moyen »), sur 90 des 143 fiches affichées du sujet « Déficit, dette et budget ». La question entière est dans le repli.
- **Retenu** : « Baisse des dépenses ou hausse des recettes ». Il reprend les réponses possibles et reste vrai sur chaque fiche essayée.
- **Écarté** : « Financement », déjà une autre ligne de la même fiche (comment la mesure est payée), et faux pour « Financement par emprunts »
  (`m-roussel-0948`), dont on lirait qu'elle n'y touche pas ; « Dépenses ou recettes », faux pour « Revenir sur les coupes budgétaires »
  (`m-melenchon-0018`) ; « Économies ou recettes nouvelles », où « économies » est moins direct que « baisse des dépenses ».
- **Effet sur les réponses** : aucun. Les 1 825 réponses posées sont les mêmes avant et après, aucune n'est à relire ; dans l'export, ce seul
  libellé change. Aucun appel payant.
- **Contrôles** : les 143 fiches à 1440 et 390 px, deux lignes au plus, sans débordement. Un test : un libellé court n'est ni un mot vague, ni le
  nom d'une autre ligne de la fiche, ni répété dans son sujet.

## L'auteur du résumé (2026-12-26)

- **La fiche le dit** au-dessus du texte : « Résumé automatique », « Résumé de la campagne », et « , revu par une personne » ou « , modifié par
  l'Atlas » quand le texte a été repris puis validé. « Pas une citation » reste partout. Noms masqués, ou export d'avant : « Résumé » seul (une
  campagne qui écrit ses résumés se reconnaîtrait à cela : aujourd'hui, seulement Attal).
- **Export** : `ds` (« modele » ou « campagne ») et `dv` (jour de la validation), `base_2027.origine_resume`. L'auteur est lu sur la version
  dont le texte est affiché, pas sur la dernière : 418 fiches en révision montrent encore l'ancienne. Sur les 15 252 publiées : 15 030 d'un
  modèle, 222 de la campagne, aucune sans auteur ; 50 revues et validées.
- **Vérifié sur les copies des pages** : le texte des 224 résumés de campagne vient bien de la page qui a été lue, à l'accroche près (« X propose de… ») et
  aux deux complétés. Mais c'est la description destinée aux moteurs de recherche : 221 fois sur 224, elle ne se lit pas sur la page. Le libellé
  ne dit donc pas « repris de sa page », où on la chercherait en vain.
- **Contradiction trouvée** : 50 fiches affichaient « aucune validation humaine du résumé » alors que la base garde la date où leur texte a été validé
  (`precision.validee_le`, 2026-12-22 et 24). Elles disent maintenant « Résumé validé, pas les positions », avec la date. Celle dont le résumé n'est pas
  affiché (`m-villepin-1144`, identique au titre ou à l'extrait) garde sa mention d'avant.
- **Pages** : Avertissement, Méthode et Coulisses donnent le nombre de résumés de campagne et de textes validés, recalculés ; elles ne comptent plus
  « Non relue » une fiche qui affiche une validation. Mentions légales : quelques résumés viennent d'une campagne, et ne sont pas sous la licence
  du site. Espace presse : colonnes `origine_resume` et `date_validation_resume`, et « Résumé de l'Atlas » retiré, au prochain passage de `presse_2027.py`.
- **Contrôles** : export refait en mémoire sur la base réelle, seuls ces deux champs changent (+0,2 Mo sur 40,7) ; 524 fiches (toutes celles de
  la campagne, toutes les revues, une sur cinquante des autres) à 1440 et 390 px, sans débordement ni erreur ; suite complète, deux tests ajoutés.
  Aucun appel payant, aucune donnée de fond modifiée. L'export du dossier principal n'a pas été refait : il prendrait les changements en cours du registre.

## « Rangées » : deux défauts du 2026-12-22, présents sur le site publié

Signalés par Olivier sur deux captures ; tous deux viennent de `55f3093`, publié sur Atlas le 2026-12-22.

- **Rangée dépliée** (un thème ouvert, puis le nom d'un candidat) : les lignes de séparation des sujets passaient par-dessus les marques. Ni
  survol, ni infobulle, ni clic sur les sujets et les propositions ; seuls leurs noms répondaient. Les lignes laissent passer la souris.
- **Pictos des autres candidats** : au survol d'un thème, chez les autres, le disque était rempli de la couleur du candidat, comme son picto,
  donc invisible. Il garde l'anneau et le picto des autres pastilles.
- L'audit des survols les avait manqués : il ne passait que par des rangées repliées. Un script a posé la souris au centre de chaque élément
  cliquable, dans 16 vues, à 1920 et 390 px : dans les « Rangées », « Sujet » et la liste, plus rien n'est recouvert ; sur la carte, il
  reste des pastilles sous le nom d'un candidat, lui-même cliquable. Deux tests ajoutés, qui échouent avec l'ancien style (591 en tout).

## Recherche « Sens » absente de l'aperçu

- Signalé par Olivier après la fusion : « on a encore perdu la recherche par le sens ». Le code était intact. L'aperçu tournait depuis la
  copie de travail, qui n'a ni l'index (58 Mo, ignoré par git) ni `.env.recherche` ; un serveur sans index cache le choix sans rien dire.
- Relancé depuis le dossier principal, « Sens » est présent et cherche dans neuf vues, à 1440 et 390 px, et sous « Chercher une
  proposition » dans les pages Candidats (index réel, 14 840 propositions). L'appel à OpenRouter était simulé, donc rien dépensé.
- Pour que cela ne se reproduise pas : `--recherche-de DOSSIER` (l'index, la clé et le budget d'un autre dossier) ; le serveur dit au
  démarrage si la recherche est ouverte et sinon pourquoi ; un test passe par les neuf vues, sur grand écran et sur téléphone. Vérifié en
  cachant exprès « Sens » dans une seule vue du téléphone : le test échoue.
- Trouvé en regardant l'aperçu à sa largeur réelle (730 px) : sous 1000 px, toute la recherche était derrière « Filtres », sans que rien ne le
  dise. Un bouton « Chercher » (la loupe seule sous 560 px) est maintenant dans la barre ; il ouvre le champ, curseur dedans, avec
  Mots / Sens. Souligné quand une recherche est en cours ; Échap y ramène. Barre mesurée de 320 à 1440 px : rien ne déborde. Le test passe
  par ce bouton, à 730 et 390 px. 589 tests en tout.

## Publications du 2026-12-23 (17 h 55, `d41ab09` ; 18 h 09, `16fc897`)

- **Comparé avant l'envoi** : export et index de recherche identiques au site, empreinte pour empreinte (export du 2026-12-22, 21 h 43). Sur
  52 fichiers, 26 de code changent, `survol.js` est nouveau, 25 sont identiques. Les changements non commités (registre, veille, candidats) ne
  font pas partie du paquet.
- **Contrôlé en ligne** : 52 fichiers identiques au paquet ; pages, presse, relecture et plan du site répondent ; `.env` et la base en 404 ;
  signalements et relectures reçus intacts. Dans un navigateur : rangée dépliée (survol et clic), pictos des autres candidats, anneau, fil,
  « Sens » sur grand écran et téléphone, aucune erreur. Service à 460 Mo sur 734 après redémarrage. Pas de vraie recherche « Sens » envoyée.
- **Trouvé pendant ce contrôle** : avec un sujet ouvert, V n'allait qu'à la vue d'ensemble de ce sujet (nucléaire : cadre décalé, à peine plus
  large) ; sans sujet, il fonctionnait. V va maintenant toujours à toute l'étendue des deux axes. Un test ajouté (593 en tout). Republié à
  18 h 09 : seul `survol.js` change ; V vérifié en ligne dans quatre cas, dont un sujet ouvert.

## Publication du 2026-12-24 (1 h 20, `a334ad8`)

- Contenu : focus dans la fiche et ses deux corrections d'affichage, nom du thème au survol, cibles, formulations, choix d'un axe. Export et
  index inchangés ; avant l'envoi, les 14 fichiers qui différaient du site étaient exactement ceux du chantier.
- Contrôlé en ligne : fichiers identiques au paquet, pages en 200, « Attal · Emploi » au survol, axe choisi au clavier, aucune commande de la
  fiche sous 24 px à 1440 et 390 px, « Sens » présent, aucune erreur. Aucune relecture en cours, fichiers des volontaires intacts.

## P2 : qualité du classement (chantier à part)

À ne pas mêler à l'interface ni à la renotation v8 : la v8 change les axes, pas les réponses par sujet.

- **Catégories composites** : 31 des 40 questions ont au moins une réponse en « … ou … » (59 réponses sur 117), et 525 des 975
  réponses déterminées y tombent. Le « ou » n'est qu'un indice : « réduire l'usage ou interdire davantage » peut être une même
  orientation, alors que « supprimer l'excuse de minorité ou abaisser la majorité pénale à 16 ans » réunit deux mécanismes
  juridiques. Trier les 31 à la main, justice des mineurs en premier ; scinder seulement les secondes.
- **`N` ou `X`** : 0715 est codée `N` sur le déficit et sur le moyen, alors que son extrait parle de la responsabilité des
  ministres ; « autre aspect » serait sans doute plus juste. À juger sur un échantillon, pas sur ce seul cas : `N` 295 fois,
  `X` 1 302 fois ; les plus chargées en `N` sont le reste à charge (31), le moyen (23) et le déficit (18).
- **Relecture humaine** d'un échantillon des réponses par sujet, déjà dans « À faire » : c'est elle qui dira quoi scinder.
- Reformuler une question périme ses réponses (`signature`) et demande une relecture payante de ce seul sujet, sous plafond.

## Fusion

- Dans `pipeline-unifie` : faite en local le 2026-12-23, en avance rapide depuis `8214e78`. Les changements non commités des autres
  chantiers (registre, veille, candidats) sont restés identiques, empreintes comparées ; aucun fichier en commun. 578 tests passent
  sur la version fusionnée, avec ces changements en place. Poussée sur GitHub le même jour
  (`81ea9a5`), publiée sur Atlas le 2026-12-23.
- « Se repérer » (`b8ffbec`) : fusionnée en local le même jour, en avance rapide depuis `81ea9a5`, sans fichier en commun avec les
  autres chantiers. Poussée et publiée le même jour.
- « Sens » dans l'aperçu, bouton « Chercher » et « Rangées » (`7f15210`, `bad4495`, `e43abee`) : fusionnés en local le même jour, en avance
  rapide depuis `34b7651`. Poussés et publiés le même jour.
- Focus dans la fiche (`9f05837`, `7a8bb99`) : fusionné en local le 2026-12-24, en avance rapide depuis `be360d4`, sans fichier en commun
  avec les changements non commités. Poussé et publié le même jour.
- Nom du thème au survol (`86def0b`) et cibles, formulations, choix d'un axe (`43bdcb8`) : fusionnés en local le 2026-12-24, en avance rapide
  depuis `a19f92a`, sans fichier en commun avec les changements non commités ; 666 tests passent. Poussés et publiés le même jour.
- Libellé « Moyen » (`4e914aa`) : fusionné en local le 2026-12-26, en avance rapide depuis `25bfb49`, sans fichier en commun avec les
  changements non commités. Poussé sur GitHub le même jour, pas publié.
- Auteur du résumé et protocole d'essai (`58f4be8`) : fusionnés en local le même jour, en avance rapide depuis `4e914aa`, sans fichier en commun
  non plus. Poussés sur GitHub le même jour, pas publiés.
- Avec `q2-v8` : un conflit de plus, dans `fiche.js`. L'appel `lignesProfil(t, p)` de la v8 est à placer dans
  `caracteristiquesDetail`, juste après la ligne « Financement » ; `addRow` accepte toujours sa forme. Les conflits de
  `CLAUDE.md`, `SUIVI_PROJET.md` et `texte_lecture_2027.py` existaient déjà.
