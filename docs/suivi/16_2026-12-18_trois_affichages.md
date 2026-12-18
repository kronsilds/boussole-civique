# Suivi : questions par sujet, trois affichages et navigation (2026-12-18)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [15](15_2026-12-07_mise_a_jour_et_modeles_dans_env.md).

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

## Ouvert

- Les « même réponse » et « réponse opposée » viennent de codes d'un modèle, **non vérifiés** ; le site le dit
  (Avertissement, Méthode, pages des sujets).
- Écart avec le site avant publication (14 840 propositions contre 14 943) : ce sont les 103 propositions rejetées le
  2026-12-17 (vie interne ou stratégie de parti : 102 de Roussel, 1 d'Arthaud) ; aucune autre ne manque.
- La recherche « Sens » n'a pas été essayée avec une vraie requête (appel payant).
