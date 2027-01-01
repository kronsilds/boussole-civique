# Extension : mettre à jour les données sans republier l'extension

2026-12-28, version 1.1.0 (bêta), branche `extension-navigateur`. Demandé par Olivier. Tout est local : ni le site, ni les magasins n'ont reçu quoi que ce soit.

## Le partage

| Dans l'extension (nouvelle version au magasin) | Dans les données (publiées à côté de l'Atlas) |
|---|---|
| Code, PDF.js, contours, choix des propositions, fiche, liste des sites et des hôtes de PDF | Propositions, citations, sujets, axes, pages connues, rattachements |

Les magasins interdisent le code venu d'ailleurs et permettent les données : le lot est du JSON, jamais exécuté.

## Mini guide

**1. Fabriquer les données** (gratuit, rien n'est envoyé), dans la copie de travail `programme-direct`, la seule qui a les documents préparés :

```powershell
python .\extension_2027.py donnees
```

Elle écrit `runs/extension_donnees/1/lot.json.gz` (4,8 Mo) et `manifeste.json`. Le même export donne toujours la même version.

**2. Essayer sur ce PC** :

```powershell
python .\serveur_constellation_2027.py --port 8032 --sans-contributions --donnees-extension runs/extension_donnees
```

L'extension d'essai (`runs/extension_atlas`) les prend avec « Actualiser », dans la fenêtre de son bouton.

**3. Publier, seulement avec l'accord d'Olivier.** Les données partent avec l'export dont elles viennent, sinon le paquet est refusé :

```powershell
python .\paquet_constellation_2027.py --extension runs/extension_donnees
```

`publier.ps1` ne passe pas encore cette option : à ajouter le jour où la mise en ligne est décidée. Sans elle, rien ne change sur le site. Avant de fabriquer les données, prendre l'export qui sera publié (`--export FICHIER` pour un autre que celui du dossier).

**4. Revenir en arrière** : republier l'export et les données d'avant. L'extension prend ce que l'Atlas publie, même plus ancien.

## Quand faut-il une nouvelle version de l'extension ?

- **Nouvelles propositions, citations, corrections, sujets, pages d'un site connu, PDF d'un hôte connu** : non.
- **Nouveau site de candidat ou nouvel hôte de PDF** : oui. Le navigateur n'autorise que les sites inscrits dans la version installée, et la page de confidentialité les nomme. En attendant, ces pages sont laissées de côté et la liste le dit.
- **Changement de l'affichage ou des règles** : oui. Si les données en ont besoin, augmenter `EXTENSION_MIN` ; les versions plus anciennes gardent alors leurs dernières données et disent qu'il faut mettre à jour.
- **Forme des données incompatible** : augmenter `SCHEMA` (nouvelle adresse) et `Coffre.SCHEMA`, et continuer un temps à publier l'ancien.

## Comment ça marche

- Deux adresses fixes, `/extension/donnees/1/manifeste.json` et `lot.json.gz`. Le manifeste dit la version, la date, l'empreinte et les tailles.
- Une vérification au démarrage du navigateur, toutes les six heures, et sur le bouton. **Jamais parce qu'une page est ouverte** : l'heure de la demande ne dit donc rien de ce qu'on lit. D'où la permission `alarms`, sans avertissement à l'installation.
- Ni cookie, ni identifiant, ni page d'origine, ni renvoi suivi. Si rien n'a changé, le serveur répond 304.
- Contrôles avant de ranger : taille, empreinte, forme, identifiants, liens entre fiches, pages et sujets, nombres, couleurs, adresses web. Une balise ou une adresse exécutable fait refuser le lot entier ; `donnees` refuse déjà de le fabriquer.
- Rangement en une seule écriture. Coupure, erreur ou refus : les données d'avant restent. Un lot refusé n'est pas redemandé avant 24 heures, sauf par le bouton.
- Un panneau ouvert garde sa version ; un bouton propose de recharger la fiche. Une page et une fiche ne viennent jamais de deux versions.
- Le lot livré avec l'extension sert au premier démarrage, hors ligne et si le stockage est abîmé.
- Le serveur ne donne ces fichiers que s'ils vont ensemble et viennent de l'export que l'Atlas montre.

Code : `coffre.js` (lire), `lot.js` (recevoir, contrôler, ranger), `fond.js` (quand), dans `web/extension/`.

## Mesuré

Avec les vraies données (15 252 fiches, 459 pages) : 2,5 s pour ranger le lot livré à la première ouverture, 2 s pour une mise à jour depuis ce PC, 32 ms pour reconnaître une page.

## Limites

- L'empreinte protège d'un fichier abîmé ou mélangé, pas d'un site de l'Atlas piraté : le manifeste vient du même endroit. Une signature des données avec une clé gardée hors du serveur le ferait ; elle n'est pas faite.
- Le serveur reçoit l'adresse IP et l'identifiant public de l'extension, comme pour toute visite. La page de confidentialité le dit.
- Chaque mise à jour retélécharge tout (4,8 Mo) : c'est le prix pour ne rien dire de ce qu'on lit.

## Mise en ligne du 1er janvier 2027, extension 1.2.1 bêta

Accord d’Olivier à 19 h 15 ; 6 fichiers ciblés publiés (export Q3, index sémantique JSON/NPY, source de la page confidentialité, manifeste et lot de l’extension). Le Chrome Web Store n’a pas été modifié. Contrôles HTTPS : export 15 547 fiches, tous les vecteurs présents, 7 520 propositions rapprochées ; publication open data inchangée (14 068 propositions comptées, version 2027-01-01-5eda98495d32). 134 vecteurs nouveaux et un repris depuis le cache, coût 0,00006194 $. Seuls 280 champs px ont changé ; aucune note ni citation modifiée.

Lot 2027-01-01-b1cb0fe360ee, version minimale extension 1.2.0, 5 758 353 octets ; 14 835 fiches ancrées, 712 sans contour accessibles. Les deux endpoints HTTPS répondent 200 avec les empreintes exactes ; un If-None-Match reçoit 304. Page confidentialité, accueil, deux pages candidats, presse et sitemap : 200. Caddy / service actifs, aucun redémarrage inattendu ni avertissement journalisé ; 602 Mio sur 700 après contrôle. Collecte mémoire maintenue.

SHA de l’archive : d7f93e155b64b2f59da9da6ffb2658bd668b6d3c7fc0202a52ad04c67b440a48 ; export : 822ebfdbffef0829ac01135b389bac2ecfd9b4a6ecc3170d4b3ddc50d0a918b8 ; lot : eb23539d5e5d31ce123ce4a752766d07d502994a5da12f526185c11eb6805c24. Sauvegarde VPS /srv/boussole/.rollback-extension-2e7dab9-nw6ny00r, manifeste SHA 07894ae69a226c8f81f41c7cbace52ad508e37c8efe856357d80ff4b856ffbf3. Quatre fichiers opérationnels présents protégés et inchangés durant l’installation. Pas de push GitHub.
