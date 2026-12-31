# Suivi : espace presse actualisé et démonstration filmée (2026-12-24)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 21](21_2026-12-24_mesure_audience.md) · [Suivant · 23](23_2026-12-24_phrases_coupees.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Fusionné dans `pipeline-unifie` (avance rapide), poussé et publié sur Atlas le 2026-12-24 à 12 h 04 (`91d1596`), à la demande
d'Olivier.** Aucun appel payant ; données et pages du site inchangées (même empreinte de corpus qu'en ligne, `2026-12-23-fb9173d3095c`).

## Constat

- Visuels du 18 décembre : 14 840 propositions affichées au lieu de 13 743, ancien classement, ancienne barre.
- Vidéo : montage de captures fixes au format 4:5 fait pour LinkedIn, avec un pointeur dessiné ; proposée au téléchargement seulement.
- Une vidéo placée dans `/presse` n'aurait pas marché : la CSP refusait les médias, et le serveur ne répondait pas aux demandes
  partielles (`Range`), sans lesquelles Safari ne lit aucune vidéo.
- Page sans description ni type pour les partages, image d'aperçu de 1,9 Mo ; la page chargeait les PNG HD (1,9 et 0,7 Mo).

## Fait

- [captures_presse_2027.py](../../captures_presse_2027.py) : refait tout depuis le site en fonctionnement (`visuels`, `video`, `tout`).
  Vidéo en une seule prise, sans coupe ni accélération : souris, molette et clavier du navigateur, images prises par Chromium avec leur
  heure (médiane 16 ms en mouvement), 1920 × 1080 à 60 images par seconde. Légendes dans un bandeau ajouté **sous** la page. OBS n'a pas
  servi : la prise se fait sans fenêtre, sans occuper le PC et sans rien filmer d'autre. Un navigateur sans fenêtre ne dessine pas de
  pointeur : une flèche suit dans la page les mouvements de souris qu'elle reçoit. Mesure d'audience fermée ; toute requête hors du PC
  ou tout envoi fait échouer la prise.
- Parcours : carte, thèmes d'un candidat, choix d'un axe, sujet « Temps de travail », trois fiches (extrait et source), traits de la carte
  (demandés par Olivier en cours de route), cinq candidats en « Rangées » puis sur la carte, retour à tous.
- Neutralité : sujet pris parmi ceux dont les réponses se partagent le plus également (4, 2 et 4 candidats) ; une fiche par colonne de réponse
  (Mélenchon, Le Pen, Lisnard), regardée de la même façon ; les deux candidats ajoutés pour comparer sont Attal et Glucksmann. Le bandeau dit que le
  classement est automatique et finit sur « vérifier la source avant de citer ».
- Page [web/presse_2027.html](../../web/presse_2027.html) : vidéo avec commandes, image d'attente et `preload="none"` (rien n'est chargé avant
  le clic), son déroulé en texte, quatre visuels HD montrés en version légère, dates tirées de `visuels-presse/captures.json`, résultat de la
  relecture au hasard (déjà public dans Coulisses), balises de partage et image 1200 × 630.
- [serveur_constellation_2027.py](../../serveur_constellation_2027.py) : `media-src 'self'` sur `/presse` seulement ; envoi par tranches de la
  vidéo (206, 416, `If-Range`) ; la vidéo n'est plus envoyée en pièce jointe, ses liens portent `download`.
- Noms de fichiers en ligne gardés : `constellation.png`, `sujet.png`, `atlas.mp4`. Nouveaux : `rangees.png`, `rapprochements.png`, leurs aperçus
  `.webp`, `atlas-attente.jpg`, `partage.jpg`.

## Refaire

```powershell
python .\captures_presse_2027.py tout      # ou visuels, ou video ; quelques minutes
python .\presse_2027.py                    # page, CSV, JSON et dossier zip dans diffusion-atlas/
python .\serveur_constellation_2027.py --port 8010 --sans-contributions   # puis http://localhost:8010/presse
```

- Playwright et ffmpeg requis. Si le Chromium de Playwright n'est pas installé : `--chromium CHEMIN`.
- Depuis une copie de travail : y copier d'abord `donnees/donnees_interface_2027.json`, et ajouter `--recherche-de` avec le dossier principal,
  sinon le choix « Sens » manque à l'image.
- `--brouillon FICHIER` monte une vidéo d'essai sans toucher à `visuels-presse/` ; `--garder DOSSIER` garde les images de la prise.

## Contrôles

- Vidéo : 87,0 s, 12,5 Mo, H.264 1920 × 1080, 60 images par seconde, sans piste son, en-tête placé au début ; décodée en entier sans erreur ;
  regardée en 36 vignettes et plusieurs images pleines, du début à la fin.
- Page dans Chromium à 360, 390, 768, 1024 et 1440 px, claire et sombre : aucun débordement, aucune erreur, 361 Ko avant toute lecture et rien de
  la vidéo ; lecture, saut à 80 s et réponse 206 vérifiés à chaque largeur. Tous les liens internes répondent ; chaque téléchargement est identique
  au fichier versionné, et le dossier zip contient les mêmes.
- Corrigés au passage : chiffres mal alignés quand un libellé passait à deux lignes, icône d'onglet absente (404).
- Tests : 698 sur 698, ceux de l’interface dans Chromium compris ; paquet de mise en ligne assemblé à blanc (`--essai`).

## Contrôle en ligne, après publication

- Export inchangé (même empreinte avant l'envoi) ; service redémarré une fois, recherche par le sens et mesure d'audience toujours ouvertes.
- Derrière Caddy : 206 et 416 corrects, `media-src` sur `/presse` et pas sur la carte, les onze médias identiques aux fichiers versionnés.
- Lecture et saut à 57 s dans Chromium (téléphone et bureau, départ en moins de 0,2 s) et dans WebKit 27.2 sous Windows, le moteur de
  Safari ; accueil, `/candidats/` et `/themes/` sans erreur. Envois de mesure d'audience bloqués pendant ces visites.

## Pas vérifié

- Un vrai iPhone ou Mac, et Firefox (celui de Playwright installé ici n'est pas de la bonne version).
- Les aperçus des réseaux sociaux : ils gardent l'ancienne image tant qu'ils n'ont pas relu la page.

## Laissé en l'état

- `web/partage_2027.png`, image de partage du reste du site : elle ne porte aucun chiffre périmé.
- `publication-atlas/` du dossier principal et les brouillons data.gouv non versionnés.
