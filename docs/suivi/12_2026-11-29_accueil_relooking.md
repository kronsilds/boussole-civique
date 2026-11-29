# Suivi : accueil des nouveaux visiteurs et relooking de la constellation (à partir du 2026-11-29)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [11](11_2026-11-22_audits_externes.md)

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

Rien n'est commité à la date de ce journal.
