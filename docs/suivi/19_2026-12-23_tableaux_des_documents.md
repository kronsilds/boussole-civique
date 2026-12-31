# Suivi : tableaux des documents, à l'affichage et avant Haiku (2026-12-23)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 18](18_2026-12-23_ux_fiche_et_sujet.md) · [Suivant · 20](20_2026-12-23_pages_des_citations.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Fait sur la branche `tableaux-extraction` (worktree `.claude/worktrees/tableaux-extraction`, partie de `3ca9a55`), fusionné en local dans
`pipeline-unifie` le 2026-12-23, en avance rapide. Poussé et publié sur Atlas le même jour (22 h 49, `a7d2c90`), affichage allumé ;
`collecte` et `extraction` éteints ; aucun appel payant.** Rapport, chiffres et images : [tableaux_2027.md](../notes/tableaux_2027.md).

## Origine

Olivier a trouvé `m-dupont-aignan-0905` : son passage contenait un tableau aplati en suite de nombres. `extract_text`, puis la réunion des
espaces, perdent les colonnes ; le lecteur HTML aplatissait aussi les cellules.

## Fait

- **Lecture** ([tableaux_2027.py](../../tableaux_2027.py), [tableaux_corpus_2027.py](../../tableaux_corpus_2027.py)) : géométrie du PDF ou balises
  HTML, rangée à côté du texte. Sûr seulement si les cases redonnent le texte collecté, dans le même ordre ; sinon, file de contrôle.
- **Extraction** ([tableaux_extraction_2027.py](../../tableaux_extraction_2027.py)) : le tableau part avec ses colonnes, son unité et ses sommes ;
  la réponse nomme sa case, vérifiée. 19 morceaux sur 824 concernés, clés des autres inchangées.
- **Affichage** ([tableaux_affichage_2027.py](../../tableaux_affichage_2027.py), `web/constellation/tableaux.js`, pages fixes) : le tableau à sa place,
  une seule fois ; citation inchangée.
- **Commande** `boussole_2027.py tableaux plan | migrer | controle | valider | payload | audit | echantillon`, toute gratuite.
- **Audit** : 28 tableaux sûrs, comparés case par case à la page ; 13 pages à reprendre à la main ; 21 pages de graphiques.

## Trouvé en route

- « 10 14 » dans une case se lisait 1 014 : les espaces ne séparent plus que des milliers.
- Un montant collé à son unité (« 11,7Md€ ») échappait au contrôle des réponses.
- Un rejet disparaissait de la file de contrôle quand le morceau était repris du cache.
- Une fiche en révision garde sa ligne d'un export à l'autre : éteindre l'affichage ne lui rendait pas son passage d'avant.
- À 320 px, les pages fixes écrivaient les intitulés lettre par lettre.

## Affichage allumé, puis publié (2026-12-23, au soir)

- pdfplumber installé, 472 contenus lus, export refait : 133 propositions avec un tableau, 23 avec un tableau incertain, 20 tableaux ; citations et
  positions inchangées.
- Entre 1 000 et 1 100 px de large, la dernière année sortait du cadre : le tableau se resserre maintenant d'après la largeur de la colonne.
- Avec les pages corrigées ([20](20_2026-12-23_pages_des_citations.md)), cinq fiches Le Pen montraient le tableau de la page 11 pour une citation de la
  page 12 : un tableau n'est plus montré s'il n'est pas sur la page du lien.
- Titre « 40 milliards de recettes supplémentaires », lu sur l'image de la page 5 : confirmé par Olivier.
- Avant la publication, export comparé à celui en ligne : 78 pages corrigées, 133 tableaux, 23 tableaux incertains, rien d'autre ; aucune proposition
  ajoutée ou retirée. Après, fichiers en ligne identiques à ceux du PC, réponses des relecteurs intactes.

## Reste à décider ou à faire

- Suite de la mise en service (rapport, « Mise en service ») : `collecte`, puis `extraction`.
- 13 pages de tableaux à valider ou à saisir ; cinq lignes publiées avec leurs composantes, à juger (rapport).
- Échantillon q2 prêt : 360 appels, environ 0,5 $ ; à lancer seulement sous plafond.
- **Hors de ce chantier** : dans le contre-budget 2027 du RN (`efd69a11`), chaque page 11 à 13 contient aussi, caché hors du cadre, le texte des
  autres. Corrigé à l'export, avec le livret Santé de Lisnard : 77 fiches ([20](20_2026-12-23_pages_des_citations.md)).
