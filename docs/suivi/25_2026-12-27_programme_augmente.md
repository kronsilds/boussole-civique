# Suivi : lire un programme avec ses propositions en contour (2026-12-27)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent :
> [24](24_2026-12-25_mise_a_jour_programmes.md).

**Commité sur la branche `programme-augmente` (depuis `1cb0c4d`), ni fusionné, ni poussé, ni publié. Aucun appel payant, aucun document téléchargé.** Commandes, résultats, limites et étapes suivantes : [note de passation](../notes/programme_augmente_2027.md). Droits : [note](../notes/programme_augmente_droits_2027.md).

## Fait

- Le prototype autonome V3 (27 Mo) devient une rubrique du site, `/programme/<document>`, chargée page par page. Fermée par défaut (`--programmes`), refusée avec `--proxy` et `--reseau`.
- Sept documents, 382 propositions, toutes situées à leur place exacte. Une place incertaine n'a pas de contour, et la fiche dit pourquoi.
- Lecture simple, miroir et relations avec les règles de `reponses.js`, chargées telles quelles. Trois absences distinctes. État entier dans l'adresse, aller et retour avec la carte.
- Pages web archivées réécrites sans script ni lien, dans un cadre isolé.
- Tests : 29 pour le générateur et le serveur, 20 dans un navigateur.

## Défauts trouvés en vérifiant, corrigés

- Une balise `<embed>` faisait disparaître la suite de la page archivée.
- La page de Retailleau était coupée à 142 pixels, avec des contours autour de mots invisibles. Un contour n'est plus dessiné que si ses mots se voient.
- Un PDF en double page s'ouvrait au mauvais endroit : les pages pas encore chargées étaient trop hautes.

## Choix faits, réversibles

- Page web sans ses styles : le texte restitué d'abord, la page partielle à côté.
- Téléphone : le texte d'abord, car une page A4 entière donne des lettres de 6 pixels.
- PDF en double page : zoom de départ de 150 % (200 % en miroir).
- Le bouton « Voir sur la carte » n'est plus dans la fiche : il est dans la barre, toujours visible.

## Reste

- Décider des droits, document par document, et de l'archivage des 163 feuilles de style et images manquantes.
- Lire les mentions légales de Dupont-Aignan et du Rassemblement national, et les articles L122-4 et L122-5, non lus.
- Essayer dans Firefox, Safari, sur un vrai téléphone et avec un lecteur d'écran.
