# Accueil des nouveaux visiteurs et relooking de la constellation : pistes (2026-11-29)

Rien n'est décidé. Constat fait sur la page servie en local (`serveur_constellation_2027.py`), en 1440 × 900 et en téléphone (375 × 812), à la première visite (stockage du navigateur vidé).

## Ce que voit un nouveau visiteur

1. **Tout arrive en même temps.** En-tête (titre, chiffres, avertissement, 7 liens), barre de 9 réglages (vue, deux axes, couleurs, recherche, 4 boutons-icônes), « Plus de réglages », consigne, graphique, et 4 cartes à droite (guide, « Non placé sur ces axes », candidats, thèmes).
2. **300 étoiles rondes et 18 étoiles à branches dès l'ouverture.** La différence entre les deux est la clé de lecture, et elle n'est dite que par du texte.
3. **L'échelle est montrée à l'envers.** On voit d'abord l'agrégat (le candidat), puis les thèmes ; la proposition citée, ce qui est concret et fait la force du site, arrive au deuxième ou troisième clic. Un débutant comprend du concret vers l'abstrait.
4. **Le guide se lit au lieu de se faire.** Quatre paragraphes à côté d'un graphique qui ne réagit pas à ce qu'ils disent.
5. **Les fiches parlent d'abord en statistiques** (« fréquence nette : +31 pour 1 000 propositions », dispersion, moyenne robuste) avant de parler en propositions.
6. **Les étiquettes se chevauchent** dans les grappes (Mélenchon, Roussel, Tondelier, Glucksmann ; Attal, Philippot).
7. **Téléphone : un écran entier de réglages** avant la première étoile.
8. **Look générique** : police du système, contrôles de formulaire par défaut, gris neutre, pictos en émojis (dessin différent selon le système, couleurs qui se mêlent à celles des candidats), boutons-icônes sans libellé.

À garder : le logo aux trois étoiles, le fond coloré par quadrant, la caméra fluide, l'adresse de la vue (paramètres d'URL), les vues prêtes, les noms masqués, les citations avec lien, le clavier, le clair et le sombre.

## Accueil : quatre pistes, de la plus légère à la plus riche

### A. Un départ plus simple (sert à tout le monde, pas seulement à la première visite)

- Au départ, seulement les 18 étoiles à branches. Survoler ou cliquer un candidat fait « éclater » son étoile en étoiles rondes (ses thèmes) ; un bouton « Afficher tous les thèmes » donne la vue actuelle. Paramètre d'URL comme le reste.
- Les titres des axes écrits sur le graphique et cliquables pour en changer : l'axe devient le réglage (comme dans les outils Gapminder). Les deux menus quittent la barre.
- « Non placé sur ces axes », halos, marges : toujours là, mais repliés par défaut.

C'est le prérequis des autres pistes : un tutoriel sur une interface trop chargée apprend surtout qu'elle est chargée.

### B. L'aide au moment du geste, plutôt qu'un guide à lire

- Premier survol d'une étoile : une ligne de plus dans l'infobulle, « Cliquez pour lire ses 42 propositions ».
- Première fiche ouverte : une bulle sur la citation, « chaque proposition est citée mot pour mot, avec le lien vers le programme ».
- Chaque astuce ne paraît qu'une fois (stockage du navigateur, comme le guide aujourd'hui). Le guide actuel, avec ses figures, devient la page ouverte par « ? ».

### C. Des portes d'entrée par question (carte d'accueil, première visite)

« Que voulez-vous faire ? »

- Voir où se placent les candidats → départ simple (A).
- Lire ce que propose un candidat sur un sujet → choix du candidat et du thème → liste des propositions.
- Chercher un sujet (« retraites », « nucléaire ») → recherche.
- Comparer deux ou trois candidats → mode comparer.
- Découvrir en une minute → visite guidée (D).

Chaque porte est une vue prête (une chaîne de paramètres) : peu de code, beaucoup d'effet. On arrive avec une question, rarement pour explorer un nuage de points.

### D. La visite guidée : construire la vue par l'exemple

Bonne idée, à une condition : partir du concret (une proposition) et monter vers l'abstrait (le candidat), pas l'inverse. Une minute, six étapes. Chaque étape demande un vrai geste et garde un bouton « Suivant ».

0. **Constellation vide**, seulement les deux axes. « Choisissez un candidat pour commencer », avec « au hasard » et « noms masqués ». Le site ne choisit pas l'exemple.
1. **Une proposition.** Un seul point, avec sa citation et sa source. « Lue à l'aveugle, elle est placée sur deux axes : ici plutôt "plus d'État", plutôt "ordre". »
2. **Un thème.** Les autres propositions du même thème arrivent, puis se rassemblent en une étoile ronde, à leur centre. « Une étoile ronde : un candidat sur un thème. » Geste : cliquer l'étoile, le nuage pointillé montre si elles sont proches ou variées.
3. **Tous les thèmes.** Les autres étoiles rondes du candidat apparaissent et se relient à l'étoile à branches. « L'étoile à branches : le candidat, tous thèmes réunis. »
4. **Les autres candidats.** Les 17 autres étoiles à branches s'allument. Geste : en survoler une.
5. **Changer de regard.** L'axe vertical passe à l'écologie : les étoiles glissent vers leur nouvelle place. « Les axes se choisissent ici. »
6. **À vous.** La vue construite reste à l'écran (pas de retour brutal à la vue d'ensemble). Rappel : « ? » relance la visite ; liens vers Méthode et Avertissement.

Règles : passer à tout moment (Échap) ; proposée, jamais imposée, une seule fois ; légende lue par les lecteurs d'écran (`aria-live`) ; sans animation si « mouvement réduit » ; rien d'autre que le stockage du navigateur.

Mise en œuvre : la vue s'écrit déjà dans l'adresse (`x`, `y`, `candidats`, `themes`, `etoile`, `proposition`) et la caméra fait ses transitions. Une étape = une chaîne de paramètres + une cible à mettre en lumière + un texte. Il manque : un mode « une seule proposition » et l'animation de rassemblement (étapes 1 et 2), un calque de mise en lumière et la bulle.

Proposition d'exemple (étape 1) : choisie par une règle publique, la même pour tous : importante dans le programme, relue, les deux lecteurs d'accord, dans le thème où le candidat en a le plus.

Lien avec « Et moi ? » ([comparateur_et_moi_2027.md](comparateur_et_moi_2027.md)) : mêmes briques (une proposition à la fois, citation, noms masqués). La visite pourra finir plus tard sur « Et vous, d'accord ? ».

### Avis

D est la plus mémorable, mais une visite guidée est souvent sautée, et ne sert qu'une fois. A et C servent à chaque visite. Ordre conseillé : A, puis C, puis D ; B au passage.

## Relooking : « atlas éditorial de nuit »

Le sérieux d'un site de données de presse, avec la constellation assumée.

1. **Le graphique en héros.** Pleine hauteur de fenêtre ; la colonne de droite devient un tiroir qui ne s'ouvre qu'avec une fiche (ou le guide).
2. **Barre réduite** : Vue · Recherche · Candidats · Thèmes · Réglages · ?. Les axes se changent sur le graphique (A). Libellés visibles à côté des icônes sur grand écran.
3. **Hiérarchie des étoiles.** Étoiles à branches plus grandes, nom dans une pastille (fond, contour de la couleur du candidat) ; étoiles rondes plus petites et atténuées tant qu'on ne les survole pas ; étiquettes qui s'évitent, avec un trait de rappel dans les grappes.
4. **Pictos dessinés** : un jeu d'icônes SVG au trait fin, d'une seule couleur, pour les thèmes, à la place des émojis. Même dessin partout, sans concurrence avec les couleurs des candidats (l'emblème européen dessiné existe déjà : même famille).
5. **Couleurs** : sombre en bleu nuit profond (pas un gris), avec un champ d'étoiles de fond très discret ; clair en papier ivoire. Un seul accent. Quadrants plus doux.
6. **Typographie** : une police de titres qui a du caractère (serif éditoriale : Fraunces, Source Serif 4 ou Newsreader) et une sans-serif d'interface très lisible (Inter, Public Sans ou Atkinson Hyperlegible). Licences libres, fichiers servis par le site, pas de Google Fonts (aucun appel à un tiers). Éviter Marianne et le style du DSFR : ils feraient croire à un site de l'État.
7. **Fiche candidat** : commencer par ce qui se lit (ses trois propositions les plus importantes, citées ; une « empreinte » d'une ligne par axe, point et zone) ; statistiques repliées sous « Détails chiffrés ».
8. **Mouvement** : changement d'axe animé (on suit les mêmes étoiles), apparition des étoiles à l'ouverture une seule fois, « mouvement réduit » respecté.
9. **Téléphone** : graphique d'abord, plein écran ; réglages et fiche dans des feuilles qui montent du bas.

## Garde-fous (neutralité)

- Pas de photo de candidat : droits à l'image, et une photo pèse plus qu'un point.
- Même traitement visuel pour tous ; ordre alphabétique ou tiré au hasard, jamais selon une position.
- L'avertissement reste visible au premier écran (une ligne plus discrète, mais permanente).
- L'exemple de la visite est choisi par le visiteur ou par une règle publique.

## Ordre proposé

1. Lot 1 : départ simple (A), portes d'entrée (C), aide au moment du geste (B). Aucune dépendance nouvelle.
2. Lot 2 : relooking (polices, couleurs, pictos dessinés, barre réduite, tiroir, téléphone). Le plus long : les pictos sont à dessiner.
3. Lot 3 : visite guidée (D), qui reprend les briques du lot 1.

Avant chaque lot : une maquette cliquable pour juger sur pièce. Pour mesurer si l'accueil marche : trois à cinq personnes qui ne connaissent pas le site, deux ou trois tâches (« trouvez ce que propose tel candidat sur l'école », « qui est le plus favorable au marché ? »), sans aide, en notant où elles bloquent.

## Lot 1 : accueil et ergonomie (2026-11-29, finalisé, non commité)

Fait directement dans `web/constellation_2027.html`. Tests : 375, tous passent. Journal : [docs/suivi/12](../suivi/12_2026-11-29_accueil_relooking.md).

- **Départ simple** : seules les 18 étoiles à branches, un peu plus grandes. Survoler un candidat déplie ses étoiles de thème depuis son étoile (animation, sauf « mouvement réduit »), nommées par thème ; elles restent un instant, le temps d'aller jusqu'à elles, et restent dépliées quand sa fiche est ouverte. Bascule « Candidats / + thèmes » au-dessus du graphique, case dans « Plus de réglages », paramètre d'adresse `etoiles=1`. Les étoiles de thème sont montrées d'office pendant une recherche, avec un thème ouvert (même thème chez les autres), en comparaison, ou avec trois candidats au plus. Survoler un thème dans la légende montre ses étoiles chez tous.
- **Axes sur le graphique** : les titres d'axe (en bas, à gauche) sont des boutons ; la liste groupée des axes s'ouvre à côté, avec les pôles de chaque axe et, en bas, ce que mesure celui qui est survolé ou sélectionné au clavier. Les deux menus ont quitté la barre pour « Plus de réglages ».
- **Accueil** : fenêtre « Par où commencer ? » à la première visite (pas sur un lien partagé qui porte une vue, ni sur une page), rouverte par « ? ». Quatre portes : voir la carte (les titres d'axe clignotent pour montrer où changer d'axe), lire un candidat (candidat, puis thème classé par nombre de propositions, ou sa fiche), chercher un sujet (liste des propositions trouvées, exemples), comparer deux ou trois candidats. Chaque porte repart de tous les candidats en lice, sans toucher au masquage des noms ni aux réglages avancés.
- **Divers** : « Non placé sur ces axes » replié par défaut (ouvert avec un thème) ; guide de lecture réordonné (l'étoile à branches d'abord).

Ajustements demandés (même jour) :

- **Marges** : la molette (Ctrl), le double-clic et le pincement faits dans une marge ne zooment que sur son axe (horizontal en bas, vertical à gauche) ; y glisser ne déplace aussi que sur cet axe. « Recadrer » rend les proportions de départ.
- **Graphique entier dès l'arrivée** : sa hauteur se calcule sur la place réelle sous le bandeau et les réglages en haut de page (« Plus de réglages » compté replié), et non plus sur la place laissée une fois la barre collée en haut. Contrôlé : bas de la carte à 885 px sur 900, et à 731 px sur 760 en 1100 × 760. Le graphique est un peu moins haut qu'avant une fois la page défilée.
- **Noms des candidats** : chaque nom cherche une place autour de son étoile (droite, gauche, diagonales, dessus, dessous, puis plus loin avec un trait de rappel) qui ne couvre ni un autre nom ni une autre étoile, reste dans le graphique et ne se trouve pas plus près d'une autre étoile que de la sienne. Les plus entourés choisissent d'abord ; une place libre est gardée d'une image à l'autre (pas de saut pendant un zoom). Sur téléphone, le graphique reste trop étroit pour 18 noms sans chevauchement (lot 2 : graphique d'abord, plus grand).

- **Aide de la liste des axes** : la zone du bas prend la hauteur du plus long texte d'aide (mesurée à l'ouverture) et ne rétrécit plus ; c'est la liste qui défile. La fenêtre garde la même taille d'un axe à l'autre et se cale dans la partie visible de la carte (sous la barre collée, au-dessus du bas de l'écran). Contrôlé sur les 16 axes en 1440 × 900, 1100 × 680 (en haut de page et après défilement) et 375 × 812 : aucun texte coupé.

- **Bas du graphique « collé » au bas de l'écran** (deux colonnes) : la hauteur se calcule sur la position actuelle de la carte. En haut de page elle tient entière sous le bandeau ; au défilement, la carte monte jusqu'à la barre collée et le graphique grandit d'autant, sans redessiner la scène (même caméra, positions recalculées). Ouvrir ou fermer « Plus de réglages » la recalcule aussi (au moins 400 px). Plafond relevé de 780 à 900 px, et de 0,68 à 0,9 fois la largeur. Contrôlé en 1440 × 900 : 627 px en haut de page, 742 px une fois la carte collée, bas de la carte maintenu à 885 px. Coût : 13 à 20 ms par image, seulement pendant les ~115 premiers pixels de défilement.

Limites connues : un ancien lien filtré par thème sans `etoiles=1` s'ouvre maintenant en départ simple (les trois vues prêtes par thème ont reçu `etoiles=1`) ; CLAUDE.md et la page Méthode ne décrivent pas encore ces changements.

## Lot 2 : relooking « encre et papier » (2026-11-29, finalisé, non commité)

Seul look de la page depuis la finalisation : la palette est dans les variables de `:root` (l'ancienne a disparu), les règles d'aspect portent `:root[data-habillage]` (attribut fixe de `<html>`), les émojis des thèmes ont été retirés. Le bouton de comparaison de la maquette n'existe plus.

- **Couleurs : encre et papier** (le bleu nuit, jugé trop commun, a été abandonné). L'interface n'a pas de couleur à elle : les couleurs des candidats couvrent presque toutes les teintes, un accent bleu, ocre, vert ou violet en rappellerait toujours un. Seules les données sont en couleur. Clair : papier (`#f2eee4`, cartes `#fbf9f3`), encre `#1d1b17`. Sombre : encre chaude, pas bleue (`#161412`, cartes `#1e1b18`), texte crème `#efe9dd`. Liens et boutons enfoncés en encre (crème en sombre), grain de papier très léger, lignes pointillées aux limites des bandes qualitatives sur le graphique (mêmes seuils que les repères sous les axes), étiquettes des réglages en petites capitales.
- **Halos** : aucun effet lumineux ajouté autour des étoiles des candidats ; le halo garde son seul sens (importance du thème).
- **Typographie** : titres en serif éditoriale (Sitka sous Windows, Iowan Old Style sous macOS, repli Palatino et Georgia), interface en Segoe UI Variable ou la police du système. Polices déjà installées : rien n'est téléchargé pour la maquette. Le choix final d'une police servie par le site (Fraunces, Source Serif 4, Newsreader…) demandera de télécharger ses fichiers.
- **Composants** : onglets des pages en pastilles, avertissement en ligne cerclée de doré, barre de réglages en verre dépoli, champs et boutons arrondis, libellés à côté des boutons-icônes en grand écran (Aide, Noms masqués, Liste, Clair / sombre), cartes plus arrondies avec ombre douce, puces sans bordure, infobulle translucide, fenêtre d'accueil et pages avec titres en serif.
- **Graphique** : nom de chaque candidat dans une pastille cerclée de sa couleur (placement sans chevauchement repris), noms des quarts en serif italique, titres d'axe en serif.
- **Pictos dessinés** : 20 symboles au trait (`#pi-<thème>`), dans la couleur du candidat sur le graphique et dans la légende des thèmes. Les émojis disparaissent des textes (nom du thème seul) ; l'ancien look les garde.

Structure (pour les deux looks) :

- **Candidats et Thèmes** : deux boutons dans la barre (résumé : « Tous (18) », « 17 sur 18 », « Comparaison (3) », un nom seul…). D'abord des menus déroulants ; le 2026-11-30, ils ouvrent plutôt un panneau en haut de la colonne de droite (onglets Candidats / Thèmes, collé en haut pendant que la fiche défile), parce que le menu couvrait le graphique (on ne voyait pas l'effet du survol) et se refermait à chaque clic. Mêmes puces, même survol, Tous / Aucun.
- **Comparaison** (2026-11-30) : le menu « Couleurs » (couleurs de parti ou « Comparer 3 candidats ») a disparu : il n'avait que deux choix et, en mode comparaison, tout passait en gris sans dire quoi faire. On compare par l'écran guidé de l'assistant (porte « Comparer des candidats », ou « Comparer deux ou trois candidats… » dans le panneau, prérempli et sans toucher au reste de la vue). Pendant la comparaison, un bandeau au-dessus du graphique nomme les candidats comparés (× pour en retirer un), propose d'en ajouter ou d'en changer, de montrer les autres en gris, et de terminer (tous les candidats reviennent).
- **Tiroir** : en deux colonnes, la colonne de droite n'apparaît qu'avec une fiche, le guide ou le panneau des candidats et thèmes ; sinon le graphique prend toute la largeur (971 → 1 351 px en 1440 × 900). Le changement de largeur redessine le graphique avec un cadrage en douceur. « Non placé sur ces axes » vit dans le tiroir.
- **Téléphone** : le graphique vient juste après le bandeau ; un bouton « Réglages » fait monter du bas une feuille qui contient la barre et « Plus de réglages » (Échap ou le bouton la referment). Bandeau resserré, onglets des pages sur une ligne qui défile.
- **Fiche d'un candidat** : après ses deux positions, ses quatre propositions les plus importantes (titre, thème, importance ; un clic ouvre la citation et la source) ; fréquences et couverture repliées sous « Détails chiffrés ».

Police des titres : Spectral (Production Type, OFL), retenue parmi Spectral, EB Garamond et Literata ; deux styles (demi-gras, italique moyen) intégrés en base64 dans la page, CSP du serveur élargie à `font-src data:`, licence dans `docs/licences/spectral_OFL.txt` et Mentions légales. L'interface reste dans la police du système.

## Lot 3 : visite guidée (2026-11-29 et 30, commitée)

Faite selon le scénario de la piste D : six étapes, du concret à l'abstrait, candidat choisi par le visiteur, exemple fixé par une règle publique (repli sur une proposition en marge pour les candidats sans proposition sur les deux axes affichés). Détail : [docs/suivi/12](../suivi/12_2026-11-29_accueil_relooking.md).

## Lot 4 : lisibilité et fluidité de la carte (2026-11-30, commité le jour même)

- **Étiquettes** (`placerEtiquettes`) : une seule passe place tous les noms affichés : noms des candidats, des étoiles des thèmes (survol, thème ouvert, « Tous les noms », trois candidats au plus) et des étoiles en marge. Chaque nom prend la première place libre autour de son étoile (huit directions, quatre distances, trait de rappel au-delà) ; il ne couvre ni un autre nom, ni une étoile visible, ni un repère de l'axe vertical écrit dans le graphique, ni ne sort de sa zone, et n'est pas plus près d'une autre étoile de même sorte que de la sienne. Ordre : candidats, thème ouvert, survol, autres ; un nom sans place libre est caché (sauf ceux des candidats et du thème ouvert). Largeurs mesurées au canvas, grille d'occupation : 0,6 ms au repos, 0,8 ms au survol, 5 ms avec « Tous les noms » (une centaine de noms posés, une soixantaine cachés faute de place). Contrôlé par calcul : aucun chevauchement au repos, au survol de cinq candidats, d'un thème, avec « Tous les noms ».
- **Hiérarchie des traits** : du candidat à ses thèmes, des branches (1,8 px, pleines) ; d'un thème à ses propositions, des brindilles (0,8 px, pâles, très pâles pendant une recherche) ; d'un glyphe écarté à sa vraie place, un pointillé discret ; d'un nom écarté à son étoile, un trait neutre. Au survol, les brindilles des autres candidats disparaissent au lieu de rester tendues vers des points estompés.
- **Un clic sur un thème l'ouvre** : la prise de focus à la souris sélectionnait l'étoile ; la fiche ouverte faisait redessiner ou déplacer l'étoile avant que le bouton soit relâché, et le clic se perdait. Le focus ne sélectionne plus qu'au clavier.
- **Clic sur le fond** (sans glisser) : remonter d'un cran, comme le fil d'Ariane : proposition → thème → candidat → vue d'ensemble (`remonter`). Un double-clic zoome sans remonter ; au doigt, le toucher qui referme un aperçu ou une marge ne remonte pas.
- **Fiches** (`enteteFiche`) : l'en-tête est le fil d'Ariane. Candidat : « ★ Nom » ; thème : « ★ Nom · picto Thème » ; proposition : « ★ Nom · picto Thème » puis le titre à la ligne. Les niveaux au-dessus sont des liens ; au survol, le candidat ressort sur la carte (ses thèmes reliés, son étoile signalée), le thème est signalé. × ferme la fiche (vue d'ensemble), à la place de « ← Vue d'ensemble ».
- **Survol dans la fiche** (`voirDansLaVue`) : si la proposition, le thème ou le candidat survolé est hors de la vue (zoom, déplacement), la caméra glisse juste assez pour le montrer, après un quart de seconde d'arrêt (parcourir une liste ne fait pas bouger la carte).
- **Fluidité** : mesurée dans le navigateur de l'application à 1400 × 900. Avant : 39 à 45 images par seconde en déplacement, 32 avec un thème ouvert. Après : 58 à 60 dans tous les cas (départ simple, « + thèmes », survol, recherche, thème ouvert ; 54 avec « Tous les noms »). Causes trouvées, par essais : une opacité posée sur un groupe (fiabilité d'une étoile, estompage) ou sur un picto (`<use>` de plusieurs tracés) oblige le navigateur à dessiner l'élément à part puis à le fondre, à chaque image ; des éléments transparents (étoiles repliées du départ simple, traits invisibles) étaient encore dessinés ; l'écart de repli des 156 étoiles cachées était réécrit à chaque image d'un zoom. Corrections : opacité sur les formes simples, sur le trait pour les pictos, sur le remplissage et le contour pour les cœurs et les noms ; étoiles repliées et traits invisibles masqués (`visibility`) ; pictos et halos des étoiles estompées masqués ; écart de repli écrit seulement quand une étoile se plie ou se déplie (`ecrireReplis`) ; attributs écrits seulement s'ils changent.

## Lot 5 : tiroir, noms au premier plan, tablette (2026-11-30, non commité)

- **Tiroir collé à la hauteur du graphique** : le panneau des candidats et thèmes et l'en-tête de la fiche se collent au même niveau que le haut du graphique. Panneau ouvert, l'en-tête se colle juste sous lui (`choixHauteur`, variable `--choix-h`) au lieu de passer à moitié dessus et à moitié dessous ; des bandes de la couleur de la page cachent ce qui défile dans les écarts. Le liseré de la couleur du candidat et l'arrondi du haut de la fiche sont portés par l'en-tête : collé, son bord coloré arrive à la hauteur du bord du graphique (une première version les cachait sous la bande). La liste du panneau est montrée en entier, sans barre de défilement.
- **Survol des listes du panneau** (`apercuChoix`) : après un court arrêt sur un candidat ou un thème, si certaines de ses étoiles sont hors de la vue, la vue se recadre sur toutes (cadrage du candidat, ou de toutes les étoiles du thème) ; en quittant la liste, elle revient au cadrage d'avant (ou au cadrage du moment si la vue n'avait pas été réglée à la main). Rien ne bouge si tout est déjà visible.
- **Thème ouvert** : survoler un candidat (son nom dans la fiche) ou l'étoile d'un autre candidat fait ressortir son étoile à branches au bout de ses traits (elle restait presque invisible depuis l'estompage élément par élément).
- **Noms au premier plan** : les noms des candidats et des étoiles des thèmes sont dans un calque au-dessus de tous les traits (y compris ceux qui partent des marges), découpé sur le graphique, un groupe par nom qui suit son étoile et s'estompe avec elle. Au départ simple, un nom de thème apparaît en fondu une fois son étoile dépliée ; au changement d'axe et pendant la visite, il glisse ou apparaît avec elle.
- **Tablette** : un toucher sur un élément ouvre son infobulle ; un toucher sur l'infobulle (« Touchez cette bulle pour… ») ouvre la fiche, le thème ou la proposition (un second toucher sur l'élément marche toujours). Aucune infobulle tant que le doigt est posé : elle ne s'ouvre qu'au relâchement d'un toucher, jamais pendant un glisser (défilement de la fiche, déplacement de la carte).

## À trancher

- Départ avec seulement les 18 étoiles à branches ?
- Visite : candidat choisi par le visiteur, au hasard, ou noms masqués d'office ?
- Direction visuelle : « atlas éditorial de nuit », ou une autre ?
- Pictos : dessinés, ou garder les émojis ?
