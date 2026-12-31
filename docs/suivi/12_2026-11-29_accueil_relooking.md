# Suivi : accueil des nouveaux visiteurs et relooking de la constellation (à partir du 2026-11-29)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 11](11_2026-11-22_audits_externes.md) · [Suivant · 13](13_2026-12-02_questionnaire_v8.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

## 2026-11-29 : accueil, ergonomie et habillage « encre et papier » (0 appel payant)

Constat de départ, pistes et détail des réglages : [docs/notes/accueil_et_design_constellation_2027.md](../notes/accueil_et_design_constellation_2027.md). Tout est dans `web/constellation_2027.html` ; 375 tests passent.

**Accueil et départ simple**

- Départ avec les seules 18 étoiles à branches ; les étoiles des thèmes d'un candidat se déplient de son étoile au survol (un instant de grâce pour aller jusqu'à elles), restent avec sa fiche, et sont montrées d'office avec une recherche, un thème ouvert, une comparaison ou trois candidats au plus. Bascule « Candidats / + thèmes », case dans « Plus de réglages », paramètre `etoiles=1` (ajouté aux trois vues prêtes par thème).
- Titres d'axe du graphique cliquables : liste groupée des axes, pôles, aide de l'axe survolé dans une zone à la hauteur du plus long texte ; les menus d'axes ont quitté la barre pour « Plus de réglages ».
- Fenêtre « Par où commencer ? » à la première visite sans vue dans l'adresse (bouton « Aide » pour la rouvrir) : voir la carte, lire un candidat (candidat puis thème), chercher un sujet (liste), comparer deux ou trois candidats. Chaque porte repart de tous les candidats en lice sans toucher au masquage des noms.
- Guide de lecture réordonné (l'étoile à branches d'abord) ; « Non placé sur ces axes » replié par défaut.

**Ergonomie**

- Zoom (molette, double-clic, pincement) et déplacement faits dans une marge : sur son seul axe.
- Hauteur du graphique : entier à l'écran dès l'arrivée, puis il grandit au défilement, son bas restant collé au bas de l'écran (sans redessiner la scène).
- Noms des candidats placés autour de leur étoile sans chevaucher un autre nom ni une autre étoile, jamais plus près d'une autre étoile que de la sienne, trait de rappel s'ils sont écartés.
- Menus « Candidats » et « Thèmes » dans la barre (à la place de deux cartes) ; colonne de droite en tiroir, ouverte avec une fiche ou le guide, sinon le graphique prend toute la largeur.
- Téléphone : graphique juste après le bandeau, réglages dans une feuille qui monte du bas.
- Fiche d'un candidat : ses quatre propositions les plus importantes d'abord ; fréquences et couverture sous « Détails chiffrés ».

**Habillage**

- Une première maquette en bleu nuit a été refusée (trop commune aux comparateurs faits avec l'IA). Retenu : « encre et papier ». L'interface n'a pas de couleur à elle, puisque les couleurs des candidats couvrent presque toutes les teintes et qu'un accent en rappellerait toujours un : papier ivoire et encre en clair, encre chaude et crème en sombre ; seules les données sont en couleur.
- Titres en Spectral (Production Type, OFL), choisie parmi Spectral, EB Garamond et Literata : deux fichiers Fontsource (`@fontsource/spectral@5`, sous-ensemble latin, demi-gras 22,9 Ko et italique moyen 24,2 Ko, téléchargés avec l'accord de l'utilisateur) intégrés en base64 dans la page (+63 Ko), aucun appel tiers ; CSP du serveur élargie à `font-src data:` ; licence dans `docs/licences/spectral_OFL.txt` et dans Mentions légales. Interface dans la police du système. Étiquettes des réglages en petites capitales, grain de papier léger, graticule pointillé aux limites des bandes qualitatives.
- Noms des candidats dans une pastille cerclée de leur couleur. 20 pictos de thèmes dessinés au trait (symboles `#pi-<thème>`) à la place des émojis, dans le graphique, la légende et le guide.
- L'effet lumineux essayé autour des étoiles des candidats a été retiré : le halo a un sens (importance du thème).

Commité le 2026-11-29 sur la branche `constellation-accueil-relooking` (162fed8), avec ces ajustements faits avant :

- tiroir : étoile et liseré de la couleur du candidat, pictos des thèmes devant leurs noms (fiches, fil du graphique, « Non placé », accueil) ;
- un thème ouvert tout entier dans une marge ouvre cette marge, qui reste ouverte tant qu'il l'est ; survoler dans la fiche un thème ou une proposition rangés dans une marge l'ouvre le temps du survol (sans infobulle) ;
- défilement : la page est juste assez longue pour coller la carte sous la barre d'un seul geste, tiroir ouvert ou fermé (avant, chaque cran ne faisait gagner que quelques pixels).

## 2026-11-29 et 30 : visite guidée (commitée sur la même branche)

- Cinquième porte de l'accueil, « Découvrir en une minute ». Bandeau à la place du fil du graphique : étape, titre, texte, Précédent / Suivant, « Quitter la visite » (Échap).
- Étape 0 : constellation vide, le visiteur choisit le candidat (ou « Au hasard », « Noms masqués »). 1 : une proposition seule, entourée, vue recentrée sur elle, sa citation et sa source dans le tiroir. 2 : tout le thème et son étoile ronde. 3 : tous ses thèmes reliés à l'étoile à branches, sa fiche. 4 : les autres candidats. 5 : l'axe vertical passe à l'environnement (à l'Europe s'il l'était déjà) et les étoiles glissent. 6 : « À vous » (garder la vue ou revenir à celle de départ).
- Exemple par une règle fixe : parmi les propositions placées sur les deux axes, la plus importante (relue d'abord) du thème où le candidat en a le plus. Arthaud, Egger et Kazib n'en ont aucune sur les axes de départ : repli sur une proposition rangée dans une marge, texte adapté.
- Changement d'axe animé partout : chaque étoile glisse de son ancienne place à la nouvelle.
- Passages animés (2026-11-30) : la caméra va d'une étape à l'autre (1,1 s), serrée sur la proposition, puis centrée sur l'étoile du thème, puis sur le centre du candidat, puis l'ensemble ; en avançant, la vue recule toujours (au moins 1,25 fois plus large qu'à l'étape d'avant). Apparitions en fondu, des plus proches aux plus lointaines : les autres propositions du thème autour de celle de l'étape 1, les étoiles des thèmes qui sortent de l'étoile du candidat, puis les autres candidats. Du thème aux thèmes du candidat, les propositions rentrent d'abord dans leur étoile. Le tiroir reste ouvert pendant la visite (guide quand rien n'est ouvert) : la largeur du graphique ne change pas en route.
- « Découvrir en une minute » est la première porte de l'accueil.
- Proposition affichée dans le tiroir et rangée dans une marge (2026-11-30) : la marge s'ouvre et reste ouverte tant qu'elle est affichée, et l'anneau du survol signale 2,4 s toute sélection, en marge ou non : la proposition affichée (son étoile si le thème n'est pas ouvert), l'étoile du thème, l'étoile du candidat (pas pendant la visite, qui a son anneau) ; ouverte depuis la fiche, une proposition d'un thème rangé dans une marge ouvre aussi ce thème. Marche aussi à l'arrivée par un lien partagé (`proposition=`).

## 2026-11-30 : candidats et thèmes à côté du graphique, comparaison par l'assistant

Retour de l'utilisateur : les menus déroulants « Candidats » et « Thèmes » couvraient le graphique (on ne voyait pas l'effet du survol) et se refermaient à chaque clic (impossible d'enchaîner les choix) ; le menu « Couleurs » n'avait que deux choix, et « Comparer 3 candidats » grisait tout sans dire quoi faire.

- Les boutons « Candidats » et « Thèmes » de la barre ouvrent un panneau en haut de la colonne de droite (onglets Candidats / Thèmes, × ou Échap pour fermer, le bouton de la barre le referme). Il ne couvre plus le graphique et reste ouvert entre les clics ; en deux colonnes, il reste collé en haut pendant que la fiche défile dessous. Téléphone : sous le graphique, la feuille des réglages se ferme.
- Plus de menu « Couleurs ». La comparaison passe par l'écran guidé de l'assistant : porte « Comparer des candidats », ou « Comparer deux ou trois candidats… » dans le panneau (prérempli avec les deux ou trois candidats affichés, sans toucher au reste de la vue). Bandeau au-dessus du graphique pendant la comparaison : candidats comparés (× pour en retirer un), « + Ajouter » ou « Changer », « Autres candidats en gris », « Terminer la comparaison » (tous les candidats en lice reviennent). Adresse inchangée (`comparer=`).

## 2026-11-30 : étiquettes, traits, navigation et fluidité de la carte (0 appel payant)

Retour de l'utilisateur, sept points ; détail dans la note de design (lot 4). 375 tests passent ; vérifié dans le navigateur de l'application (grand écran, téléphone, comparaison, noms masqués, visite) sans erreur en console.

- Étiquettes : un seul placement pour les noms des candidats, des thèmes et des marges (`placerEtiquettes`, à la place de `placerNomsCentres` et `placerNoms`). Aucun chevauchement contrôlé par calcul ; un nom de thème sans place libre est caché.
- Traits : branches (candidat → thème) plus épaisses, brindilles (thème → proposition) fines et pâles ; au survol, les brindilles des autres candidats disparaissent.
- Un clic sur un thème l'ouvre (il en fallait deux : le focus pris à la souris sélectionnait l'étoile et le clic se perdait).
- Survol d'un élément de la fiche hors de la vue : la caméra va le chercher (`voirDansLaVue`).
- En-tête des fiches en fil d'Ariane (`enteteFiche`) : liens et survol vers le candidat et le thème, × pour fermer.
- Clic sur le fond sans glisser : remonter d'un cran (`remonter`).
- Fluidité : de 39-45 images par seconde (32 avec un thème ouvert) à 58-60 partout, à 1400 × 900. Plus d'opacité de groupe ni sur les pictos, rien de transparent dessiné, écart de repli écrit seulement au pliage.

## 2026-11-30 : tiroir, noms au premier plan, tablette (0 appel payant)

Retour de l'utilisateur, six points ; détail dans la note de design (lot 5). 375 tests passent.

- Panneau des candidats et thèmes et en-tête de fiche collés à la hauteur du graphique ; l'en-tête se colle sous le panneau ouvert (il passait à moitié dessus, à moitié dessous).
- Survol d'un candidat ou d'un thème dans le panneau : la vue se recadre sur toutes ses étoiles si certaines sont hors de la vue, et revient en quittant la liste.
- Noms des candidats et des thèmes dans un calque au-dessus de tous les traits.
- Tablette : infobulle au relâchement d'un toucher seulement (rien pendant un glisser) ; un toucher sur l'infobulle ouvre l'élément.
- Vérifié dans le navigateur de l'application (positions collantes, recadrage, gestes au doigt simulés, visite, départ simple), sans erreur en console. Le panneau se croyait masqué pendant une partie des essais : les animations (fondu des noms, glissement de la caméra) n'ont pas pu être regardées en mouvement ; leur logique a été contrôlée avec le réglage « mouvement réduit », qui pose les mêmes états sans animation.
- Retouches demandées après essai : le liseré de la couleur du candidat, caché par la bande qui masque l'écart, est maintenant porté par l'en-tête collé (bord coloré et arrondi à la hauteur du bord du graphique) ; liste du panneau en entier, sans barre de défilement ; avec un thème ouvert, l'étoile du candidat survolé ressort de nouveau.

## 2026-11-30 : couleurs des candidats mieux séparées (0 appel payant)

Retour de l'utilisateur : Mélenchon et Glucksmann, Philippe et Le Pen ont des couleurs trop proches. Cinq bleus (Le Pen, Retailleau, Lisnard, Philippe, Egger) et cinq rouges (Arthaud, Kazib, Roussel, Mélenchon, Ruffin) venaient de l'amont.

- Nouvelle palette dans le registre (`donnees/candidats_2027.json`) : `color` pour le thème clair, `color_sombre` (nouveau, facultatif) pour le thème sombre. Chaque candidat garde une teinte proche de l'usage (rouges à gauche, bleus à droite, vert écologiste, orange Renaissance, gris et anthracite), dans une plage fixée à la main ; une recherche aléatoire maximise ensuite l'écart minimal entre deux candidats (distance OKLab, clarté comptée à moitié parce qu'une petite étoile se reconnaît surtout à sa teinte ; Ruffin compté grisé). Écart minimal : de 0,044 à 0,10 en clair. Philippe passe au turquoise, Egger à l'olive, Lisnard au lavande, Kazib au prune, Mélenchon au framboise, Glucksmann au rose clair.
- Thème sombre : le mélange uniforme avec du blanc (`color-mix … 62 %, white`) rapprochait les couleurs (écart minimal 0,061) et rendait les rouges roses ; une palette sombre calculée de la même façon le remplace (0,089), Mélenchon y reste foncé pour ne pas se confondre avec Glucksmann. Sans `color_sombre`, la page garde l'ancien mélange.
- Les couleurs sont relues dans le registre à chaque export (`base_2027.statuts_du_registre`), comme le statut : changer une couleur ne demande pas de réintégrer le corpus. La veille de l'amont ne compare pas les couleurs.
- Noms masqués : on tire au sort un candidat dont on emprunte les deux couleurs, pour qu'elles restent ensemble.
- 375 tests passent ; vérifié dans le navigateur de l'application en clair, en sombre et en noms masqués, sans erreur en console.

## 2026-12-14 : visite guidée en mode « tour » et page découpée

- **Visite** : le bandeau au-dessus du graphique (qui le repoussait sous le bas de l'écran) est remplacé par une infobulle placée à côté de ce dont elle parle, avec voile, cadres et flèche animée. Six chapitres gardés, découpés en 3 à 5 pas (proposition, place, deux axes, marges ; thème, étoile, cadres en pointillés ; libellés ; quarts, étoiles pâles ; titres d'axe ; commandes). Le premier pas de chaque chapitre repart de ce qu'on vient de voir et le bouton annonce le suivant. Flèches du clavier, Échap ; sur téléphone, feuille en bas (en haut si elle cacherait la cible). Candidat sans étoile à branches sur ces axes : texte adapté, pas sautés.
- **Découpage** : `web/constellation_2027.html` passe de 558 Ko à la page seule ; feuilles et scripts dans `web/constellation/` (scripts classiques, sans étape de construction). Code déplacé sans changement ; `demarrage.js` lance la lecture des données en dernier. Serveur (liste `ANNEXES`, CSP `'self'`), paquet et page de relecture du site adaptés.
- Vérifié dans le navigateur (1366 × 800 et 375 × 812), 458 tests. Pas encore publié ni essayé par un visiteur.
- **Retours du 2026-12-14** : « étoile » désigne désormais le seul candidat, les ronds de thème sont des « pastilles » (site entier) ; étoiles des candidats plus petites ; « ? » retiré des positions fragiles (il faisait douter de la candidature), remplacé à la visite par la raison (moins de 7 propositions sur un axe) ; les pas des axes disent la question posée et « cette proposition » ; le dernier chapitre montre la recherche (« forêt »), ses résultats sur la carte et la liste.
- **Aide « Qu'est-ce que c'est ? »** (2026-12-14, `web/constellation/aide.js`) : le cadre et l'infobulle de la visite servent à tout moment ; bouton « ? » (ou touche `?`), on désigne un élément de la carte, une commande ou la fiche, il est expliqué d'après ce qui est affiché, dans un panneau posé en coin. La première version bloquait la page et figeait l'explication au clic ; remplacée le jour même (retour : on ne pouvait plus manipuler la carte) : un clic agit, au doigt un premier toucher explique et un second agit ; « Voir dans la visite » et la page Méthode portent sur le dernier élément cliqué. Écartés : des « ? » partout, des conseils qui surgissent, un assistant à questions libres (payant, risque d'invention sur les candidats). Textes partagés avec la visite (`DEFS`).
