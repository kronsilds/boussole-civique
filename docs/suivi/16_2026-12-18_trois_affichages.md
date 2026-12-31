# Suivi : questions par sujet, trois affichages et navigation (2026-12-18)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 15](15_2026-12-07_mise_a_jour_et_modeles_dans_env.md) · [Suivant · 17](17_2026-12-22_migration_sujets.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

Commité (`642057f`, branche `pipeline-unifie`) et **publié le 2026-12-18** : 14 840 propositions en ligne. Vérifié ensuite sur
atlasdesprogrammes.fr : les trois affichages, les titres des marges, le fil d'Ariane et les pages de thèmes, sans erreur. La
recherche « Sens » n'a pas été essayée.

## Pipeline

- Questions à réponses fermées par sujet (`donnees/questions_sujets_2027.json`, avec les règles de codage des 25 sujets) et lecture
  des réponses (`reponses_sujets_2027.py`) : codage initial et corrections dans `donnees/reponses_sujets_2027.json`
  (versionné), lectures des nouveautés dans un cache ignoré. 1 696 propositions codées, aucune en attente.
- Les propositions nouvelles ou modifiées reçoivent leur sous-thème et leurs réponses par `mise-a-jour --complet` (étape 4b)
  ou par `boussole_2027.py sujets`, sous le plafond ; plan sans `--max-cost`. Aucun appel payant n'a été fait pour ce
  branchement.
- Correction : sous Windows, lire la base pendant son remplacement levait parfois `PermissionError` (test du tableau de bord
  intermittent) ; la sauvegarde copie au lieu de déplacer, lecture et remplacement réessaient (`base_2027._patienter`).

## Constellation et pages

- Maquette validée portée dans le site : trois affichages « Sujet », « Rangées », « Carte », choix des candidats, thèmes et
  sujets sans cases à cocher, réglages en menu.
- Le panneau de choix se referme quand on navigue ; le menu des axes donne le nombre de propositions ; flèches haut et bas sur
  un titre d'axe.
- Survol d'un candidat ou d'un thème : ouverture quand la souris s'arrête ou ralentit, rien quand elle traverse. Seuils réglés
  sur des trajectoires simulées, à éprouver à la main.
- Un seul fil d'Ariane, dans les quatre vues et sur les pages fixes ; il remplace les retours « ← ». Question et titres de
  colonnes collés dans « Sujet », échelle collée dans « Rangées ».
- Survol d'une proposition dans la fiche : la marque visée grossit et des ondes en partent, sur la carte et dans les rangées
  (rangée teintée, et la liste défile jusqu'à elle) ; anneau fixe si le système demande moins de mouvement.
- Les points « sur le même sujet » dessinés par-dessus une marge la gardent ouverte (elle clignotait).
- Chaque marge de la carte porte son titre (« ⓘ sans rapport avec … ») sur une ligne à son bord extérieur, que les marques
  ne recouvrent pas (marges plus épaisses de 13 px). L'explication ne s'ouvre qu'au survol (ou au toucher) de ce titre.
- Infobulle d'une étoile, d'une pastille ou d'un point : posée d'après la marque et non d'après le pointeur, elle ne bouge
  plus tant qu'on la survole (`tip.ancre`, `infobulle.js`).
- Libellés des quatre boutons de la barre à partir de 1 470 px de large seulement (la barre passait sur deux lignes).

## Polissage de l'interface (2026-12-19)

Première passe de l'utilisateur, puis passe d'unification demandée : petits défauts (tailles, alignements, textes inutiles,
informations en double ou cachées), entêtes collés de même style, plus de double défilement, groupes des listes mis en
valeur, style « constellation » partout, thème clair ou sombre gardé d'une page à l'autre. Commité (`ff0ecc5`, branche
`pipeline-unifie`, avec la première passe), poussé et **publié le 2026-12-19 vers 1 h 20**. L'export en ligne était
identique au local (14 840 propositions, aucune ajoutée, retirée ou modifiée) : seule l'interface a changé. Vérifié en ligne :
fichiers servis identiques aux fichiers locaux, nouveau bandeau sur `/candidats/attal`, carte et fiche sans erreur.

- Barre collée : affichage « Sujet · Rangées · Carte », recherche « Mots / Sens », trois menus Candidats, Thèmes et Sujets
  (libellé et choix), icônes (Aide, Noms masqués, Liste, Vues et partage, Réglages) ; ligne fixe du fil d'Ariane et du
  décompte. Réglages en quatre groupes (Axes, Calcul des positions, Sur la carte, Dans les fiches), poids dessous.
- Un seul défilement, celui de la page : aucune vue ni liste n'a de défilement propre ; question et colonnes de « Sujet »,
  échelle de « Rangées », titres du tableau et en-tête de fiche collés sous la barre ; colonne de droite collée dans les
  deux sens (`collerColonne`). Choix de l'axe des rangées par un bouton et le même menu que la carte.
- Libellés de groupe d'un seul style (petites capitales) dans les menus, les listes, les réglages et les fiches ; étoiles
  des candidats dans la légende et les bandeaux de comparaison.
- Réglage « Montrer les axes sans rapport » (adresse `vides=1`) : piste hachurée à leur place dans les fiches ; sinon
  nommés et repliés en bas.
- Carte : plus de traits droits « même sujet » (ils brouillaient la carte) ; une proposition ouverte n'est reliée que par
  les arcs « même réponse » et « réponse opposée », sinon les points du même sujet ressortent seuls. Légende des arcs avec
  un échantillon de trait. Infobulle sans axe en double quand l'importance est aussi un axe affiché.
- Fiche d'une proposition dans l'ordre de lecture : texte, citation (plus en gras), une ligne pour la source et le passage
  entier, contexte, une rangée de pastilles (statut, lecture, place dans le programme, précision, hors sélection), axes
  affichés, sujet, puis autres axes, cadre juridique et signalement. Trois tailles de texte. Les listes « Même réponse »,
  « Réponse opposée », « Autre réponse » partagent les mêmes colonnes.
- Fiche d'un candidat : une ligne d'identité, ses positions, ses propositions phares, ses thèmes en tableau (une ligne
  par thème, une colonne par axe, noms et pôles une seule fois ; environ 3 600 px ramenés à 2 460 px), détails chiffrés
  repliés en lignes nom / valeur. Fiche d'une pastille : une ligne d'indications, ses positions, ses cinq propositions les
  plus importantes puis toutes à la demande (elles étaient toutes repliées), les sujets à comparer, les autres axes.
- Pages /candidats/ et /themes/ sous le même bandeau que la carte (logo, titre, menu des pages) ; bouton clair ou sombre en
  icône au bout du menu, à côté de « Mentions légales », sur toutes les pages ; choix gardé (localStorage `atlas-theme`).
- Défauts corrigés en route : menu Réglages qui s'ouvrait en bande de quelques pixels (ancré sur son bouton) ; icônes de
  « Sujet · Rangées · Carte » décalées (sélecteur mort) ; carte réduite à 520 px après un passage par Rangées ou Sujet
  avec un sujet choisi (la carte porte la classe `recherche`, comme le champ de la barre, dont la règle de largeur
  s'appliquait aussi à elle).
- Vérifié à 1 912 px en clair et en sombre, et au téléphone (390 px) ; 512 tests passent.

## Retouches des fiches (2026-12-19, commitées puis publiées)

- Pages fixes : la question d'une proposition mène à l'affichage « Sujet » de la carte ; quand le sujet a plusieurs questions,
  `question=<clé>` fait défiler jusqu'à la bonne (`allerQuestion`).
- Pages fixes : « Le même sujet chez d'autres candidats » est le même repli avec ou sans question, suivi des nombres.
- Fiche d'une proposition : le passage entier se déplie sous la citation, avant la ligne de la source.
- 514 tests passent.

## Seconde série de retouches (2026-12-19, commitée et publiée)

- Pages fixes : recherche par les mots (et par le sens quand le serveur sait répondre) repliée en haut des pages
  /candidats/ et /themes/, menu « Plus » sur petit écran, textes d'avertissement raccourcis. La mention « une absence ne
  veut pas dire que le candidat n'a rien proposé », retirée au passage des pages de thème et de sous-thème, y a été
  remise à la demande de l'utilisateur.
- Constellation : menus de filtres, historique du navigateur, rangées, visite guidée et habillage retouchés ; thème clair
  ou sombre relu à chaque retour sur une page, y compris sur /relecture.
- Entrée `boussole-verif-2` retirée de `.claude/launch.json`.
- Vérifié dans le navigateur intégré (1 440 px et 375 px) : trois affichages, filtres, réglages, fiches, visite guidée
  jusqu'au bout sur les deux formats, mode « Expliquer », pages fixes. 515 tests passent.
- Mineur, non corrigé : la dernière étape de la visite parle du « ? » au-dessus de la carte et montre le bouton « Aide »
  de la barre.
- Pas vérifié : une vraie recherche « Sens » (payante), la relecture avec un lien personnel, le survol à la souris,
  Safari, Firefox et un vrai téléphone.

## Comparer un thème chez tous les candidats (2026-12-19)

- « Rangées » et « Carte » : ouvrir une pastille de thème ouvre désormais ce thème chez **tous les candidats**, et non plus
  les seules propositions d'un candidat. Un bouton « thème × » et le fil d'Ariane ramènent aux thèmes ; le décompte et le
  menu des axes comptent le thème ouvert. Adresse de la vue : `themeOuvert=<thème>`.
- « Rangées » : survoler une pastille montre la même chez les autres candidats, sans déplier leurs rangées.
- « Carte » : « Tout le thème » ouvre ses propositions ; les positions d'ensemble des candidats restent affichées ; le
  survol d'une proposition la relie à sa pastille puis au centre du candidat ; le survol d'un nom ne déplie plus d'étoile
  quand une sélection, un filtre ou une recherche est en cours.
- 515 tests passent ; vérifié dans le navigateur intégré (ouverture du thème en Rangées puis sur la Carte, proposition,
  deux retours), sans erreur. Pas vérifié : le survol à la souris et le téléphone.

Poussé et **publié le 2026-12-19**. Export en ligne identique au local avant publication (14 840 propositions) ; les 29
scripts et feuilles servis sont identiques aux fichiers locaux, et un thème ouvert en « Rangées » s'affiche en ligne sans
erreur.

## 2026-12-19 : survol qui recadre la carte, libellé « Constitution ou accord international »

- **Survol** : survoler sur la « Carte », ou dans la fiche, un thème, une proposition ou un candidat recadre juste assez
  pour montrer le lien avec sa pastille et son centre (`camera.js` : `cadrerLien`, `fiche.js` : `voirDansLaVue`). Un geste
  sur le graphique interrompt le recadrage. 515 tests passent ; vérifié dans le navigateur avant publication (une pastille hors de la vue est ramenée avec son
  centre, sans erreur). Pas vérifié : le téléphone, le survol depuis la fiche.
- **Libellé** : « Constitution ou traité » devient « Constitution ou accord international » (fiche et page Méthode), parce
  que la réponse couvre aussi une règle ou un budget de l'Union européenne. Fiche vérifiée en local.
- **Spec v8** : section A11 ([spec](../spec_q2_v8_2027.md)), libellés des repères et indicateur en deux parts.
- Poussé et **publié le 2026-12-19**. Export en ligne identique au local avant publication (14 840 propositions) ; les
  29 scripts et feuilles servis sont identiques aux fichiers locaux, et le nouveau libellé s'affiche en ligne.

## 2026-12-21 — Survol, marges et formulaires

Correctif `4503141` poussé sur `pipeline-unifie` et publié sur [Atlas](https://atlasdesprogrammes.fr/).
L’export public de 14 840 propositions et le classement sont inchangés. Le paquet a conservé les
changements de recherche déjà en ligne. L’étude de migration des thèmes et sujets reste séparée.

- **Carte.** Le zoom animé garde la marque survolée au même endroit, y compris dans les marges.
  Si l’axe atteint sa limite, la cible reste prioritaire. Les repères de la grille se prolongent dans
  les deux marges et la capture du pointeur pendant un glissement ne les replie plus.
- **Sujets transversaux.** La légende et l’infobulle distinguent le thème de la proposition et le sujet
  partagé. Cas vérifié avec la proposition `m-glucksmann-0155` et le point `m-asselineau-0226`.
- **Formulaires.** Un envoi sans confirmation conserve le texte saisi. Le serveur réutilise les lignes
  de l’export déjà chargées au premier dépôt et renvoie une erreur explicite en cas d’échec d’écriture.
  Sur le même corpus de test, le pic mémoire local passe de 555 à 391 Mio.
- **Incident.** Le journal du service signale un arrêt par manque de mémoire le 21 décembre à 10 h 28 UTC.
  Le plafond de 700 Mio a été atteint. Le 502 rapporté lors d’un signalement sans axe n’a pas été
  reproduit localement et sa cause précise reste ouverte. L’axe reste facultatif.
- **Vérifications.** 50 tests automatisés réussis. Dans Chrome sur copie temporaire, essais des deux
  marges, des deux formulaires, d’une erreur 502 simulée et d’un nouvel envoi. Après installation,
  service actif, 15 empreintes vérifiées, réponse HTTPS 200, huit ressources UX identiques au paquet
  et deux formulaires accessibles. Aucun dépôt de test sur le site public.

## Ouvert

- Les « même réponse » et « réponse opposée » viennent de codes d'un modèle, **non vérifiés** ; le site le dit
  (Avertissement, Méthode, pages des sujets).
- Écart avec le site avant publication (14 840 propositions contre 14 943) : ce sont les 103 propositions rejetées le
  2026-12-17 (vie interne ou stratégie de parti : 102 de Roussel, 1 d'Arthaud) ; aucune autre ne manque.
- La recherche « Sens » n'a pas été essayée avec une vraie requête (appel payant).
- La visite guidée et la fiche d'une proposition au téléphone ont été rejouées le 2026-12-19 ; la visite et l'aide « ? »
  restent à éprouver à la main.
