# Suivi : fiche d'une proposition et classement par sujet, d'après huit critiques UX (2026-12-23)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [17](17_2026-12-22_migration_sujets.md).

**P0 et premier P1 (focus rendu à la fermeture) faits sur la branche `ux-fiche-sujet` (worktree `.claude/worktrees/ux-fiche-sujet`, partie de `8214e78`). Rien n'est
fusionné ni publié.** Aucun appel payant, aucune donnée, aucun code de réponse ni aucune question changés : seuls l'affichage,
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
  l'Atlas serait faux, et l'export ne permet pas de distinguer les deux cas.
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

Par ordre conseillé ; seul le premier est fait.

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
   - **Reste, à part** : passer d'une fiche à une autre, ou déplier une liste dans la fiche, perd encore le focus (la fiche
     est redessinée). Sur une colonne, il va à la fiche ; sur deux, à la page.
2. **Jauges.** « Obstacle juridique » va du brun au vert et « Majeur » s'écrit au milieu alors que le point est à gauche : la
   couleur juge et le mot est mal placé. Dire la valeur en mots d'abord, graduation neutre. Le glisser d'un axe vers la
   carte n'a pas d'équivalent dans la fiche au clavier ; le choix d'axe des titres du graphique existe : y renvoyer.
3. **Cibles sous 24 px** : `+1` (22), titre de la source et « Comprendre ce classement » (16, liens dans une phrase, donc
   exemptés par WCAG 2.2), « Comment lire les rapprochements ? », « 12 axes sans note » (18), « Les montrer à leur place »,
   « Revenir à la réponse » (17). À porter à 24, 44 sur téléphone pour les commandes principales.
4. **Pages fixes** (`/themes/<thème>/<sujet>`) : le vocabulaire est aligné, mais les questions restent dans l'ordre du
   questionnaire et la phrase « La citation ne permet pas de trancher. » y est encore.
5. **Libellé court « Moyen »** (`dette-deficit`) : peu clair seul. « Financement » conviendrait ; le changer ne périme aucune
   réponse, mais demande un nouvel export.
6. **Taille et largeur** : résumé à 15 px, extrait à 14, mais des textes de jauge à 11 ou 11,5. Essayer une colonne plus large
   sur grand écran avant de la généraliser.
7. **Origine du résumé** : un champ d'export disant « résumé de la campagne » ou « résumé par un modèle » permettrait une
   attribution exacte. Touche l'export : accord d'Olivier nécessaire.
8. **Avertissement et Coulisses** (`pages.js`) disent encore que les fiches « non relues » « n'ont pas encore été relues par un
   humain » : même prudence à y porter.
9. **Essai avec quelques lecteurs** : que propose cette mesure, qui parle dans l'extrait, qu'a déduit l'Atlas, est-ce relu ?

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

- Avec `pipeline-unifie` (`8214e78`) : fusion simulée sans conflit. Les changements non commités de ce dossier n'y sont pas
  comptés.
- Avec `q2-v8` : un conflit de plus, dans `fiche.js`. L'appel `lignesProfil(t, p)` de la v8 est à placer dans
  `caracteristiquesDetail`, juste après la ligne « Financement » ; `addRow` accepte toujours sa forme. Les conflits de
  `CLAUDE.md`, `SUIVI_PROJET.md` et `texte_lecture_2027.py` existaient déjà.
