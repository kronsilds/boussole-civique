# Mettre la constellation en ligne

Architecture : un VPS Debian ou Ubuntu, Caddy pour le HTTPS, et `serveur_constellation_2027.py` en service local sur le port 8000. Le pipeline, la base, les caches, `.env` et le tableau de bord restent sur le PC.

Les scripts de `deploiement/` n'ont pas encore été exécutés sur un vrai VPS : vérifier chaque étape au premier passage.

## Avant la première publication

1. Louer un VPS (1 à 2 Go de mémoire, Debian 12+, Ubuntu 24.04+ ou AlmaLinux 9+) avec un accès SSH par clé, en `root` ou avec un utilisateur autorisé à utiliser `sudo`. Sur AlmaLinux, la préparation installe Python 3.12 (le Python 3.9 du système est trop ancien), Caddy depuis le dépôt COPR du projet Caddy, et ouvre HTTP et HTTPS dans firewalld.
2. Acheter un nom de domaine et faire pointer son enregistrement DNS `A` (et `AAAA` si le VPS a une adresse IPv6) vers le VPS.
3. Ouvrir les ports 22, 80 et 443 dans le pare-feu de l'hébergeur.
4. Compléter la page **Mentions légales** de `web/constellation_2027.html` (`#mentions` ; les feuilles et scripts de la page sont dans `web/constellation/` et partent avec le paquet) : éditeur, contact et hébergeur. Le paquet est refusé tant qu'il reste un champ « À COMPLÉTER ».

## Publier

Première fois (prépare le VPS, puis publie) :

```powershell
.\deploiement\publier.ps1 -Hote utilisateur@serveur -Domaine exemple.fr
```

Mises à jour, après `mise-a-jour` :

```powershell
.\deploiement\publier.ps1 -Hote utilisateur@serveur
```

Le script construit le paquet (`paquet_constellation_2027.py`), l'envoie et l'installe. L'installation vérifie les empreintes, redémarre le service et revient à la version précédente si le service ne répond pas. Les contributions déjà reçues ne sont pas touchées.

Le paquet contient le serveur, `contributions_2027.py`, `relecture_site_2027.py`, la page, l'export, l'image d'aperçu des partages, les liens des sources ajoutées, `robots.txt` et `sitemap.xml`, plus la page et les fiches de relecture si elles ont été préparées. Il est refusé si l'export est vide ou illisible, ou si la page ou l'export contient un chemin local ou une clé.

L'image d'aperçu (`web/partage_2027.png`, 1200 × 630, balises Open Graph et Twitter de la page) se redessine avec `.\deploiement\image_partage.ps1` : champ d'étoiles décoratif aux couleurs des candidats, sans position réelle ni nom. Les réseaux sociaux gardent l'ancien aperçu en cache ; après un changement, le rafraîchir avec leur outil de débogage (Facebook : Sharing Debugger ; LinkedIn : Post Inspector).

## Presse et données ouvertes

Lancer `python3.14 -X utf8 -B presse_2027.py` pour préparer l’aperçu local `diffusion-atlas/apercu.html` et le ZIP de travail daté. Le ZIP contient aussi les [brouillons data.gouv.fr et les contrôles de relecture](data-gouv/publication.md). Garder une copie de l’archive avant la relecture.

Le paquet reconstruit automatiquement `/presse`, le CSV, le JSON, le dictionnaire et le manifeste depuis sa propre copie de l’export public. Il embarque uniquement les médias listés dans `RESSOURCES_PRESSE` du serveur, pris dans `visuels-presse/`. Le ZIP et les brouillons restent sur le PC.

Les captures et la vidéo ne changent pas avec le corpus. Si l’interface ou ses résultats changent, les refaire :

```powershell
python .\captures_presse_2027.py visuels --recherche-de "D:\Temp\presid\boussole civique"
python .\captures_presse_2027.py video --recherche-de "D:\Temp\presid\boussole civique"
```

Le script démarre le site sur ce PC (mesure d’audience fermée), s’en sert dans un Chromium sans fenêtre et filme cette seule page : vraie navigation à la souris et au clavier, sans coupe ni accélération, légendes dans un bandeau ajouté dessous. Il écrit aussi `visuels-presse/captures.json`, d’où la page tire la date des captures, le corpus montré, la durée et le texte de la vidéo. Il faut Playwright, un Chromium et ffmpeg. `--brouillon FICHIER` fait un essai rapide sans toucher aux médias ; le parcours se change dans `scenario()`. Regarder la vidéo en entier avant de la publier.

Le serveur envoie la vidéo par tranches (`Range`), sans quoi Safari ne la lit pas, et n’autorise les médias que sur `/presse`.

## Référencement

- La page est servie à la racine du site, son adresse canonique (`<link rel="canonical">`). Le paquet est refusé sans cette adresse ; il en tire `robots.txt` (tout est ouvert sauf `/api/`) et `sitemap.xml` (date de l'export).
- Le serveur produit le sommaire de l’accueil en HTML à chaque nouvel export. Les sujets choisis dans `SUJETS_ACCUEIL` figurent dans le sommaire uniquement si leur page existe. Les programmes sont classés par nom de famille et les candidatures retirées sont regroupées à part. Ces liens fonctionnent sans JavaScript.
- Les données structurées `WebSite`, `Dataset`, `CollectionPage` et `ItemList` décrivent le site, le jeu de données téléchargeable et les listes visibles sur l’accueil. La date de mise à jour des données et de la collection reprend celle de l’export.
- Une fois en ligne : déclarer le site dans Google Search Console et Bing Webmaster Tools (validation du domaine par un enregistrement DNS TXT chez le registraire), puis y soumettre `https://<domaine>/sitemap.xml`. Le Rich Results Test de Google vérifie les données structurées.
- Les vues de la carte utilisent `/#carte?…`. Les anciens liens `/?…` restent lisibles. Les rubriques internes (`#methode`, `#sources`…) ne sont pas indexées séparément. Chaque programme et chaque sujet publié dispose de sa propre page HTML.

## Traiter les contributions du public

Les sources proposées et les erreurs signalées arrivent sur le VPS, alors que le tableau de bord tourne sur le PC :

```powershell
.\deploiement\synchroniser.ps1 -Hote utilisateur@serveur   # avant de traiter : récupère les nouveaux dépôts
python .\boussole_2027.py tableau-de-bord
.\deploiement\synchroniser.ps1 -Hote utilisateur@serveur   # après : renvoie les décisions
```

La fusion se rejoue sans effet. Une décision l'emporte sur « en attente ». Deux entrées différentes sous le même identifiant, ou deux décisions opposées, arrêtent la fusion sans rien écrire. Pour éviter ces conflits, ne pas déposer de contributions de test sur le PC : lancer le serveur local avec `--sans-contributions`.

Ces deux fichiers n'existent que sur le VPS et le PC : les sauvegarder avec `donnees/`.

## Faire relire des fiches par des volontaires

Les 30 fiches de la seconde lecture se relisent sur le site, à `/relecture`, sans compte. Chaque volontaire reçoit un lien personnel.

```powershell
python .\relecture_site_2027.py preparer                    # page, fiches et 40 liens (--liens 60 pour en ajouter)
.\deploiement\publier.ps1 -Hote utilisateur@serveur
python .\relecture_site_2027.py liens --complets            # liens à envoyer, un par personne
.\deploiement\synchroniser.ps1 -Hote utilisateur@serveur   # rapporte les réponses reçues
python .\relecture_site_2027.py liens                       # nombre de fiches relues par volontaire
```

- Noter de son côté à qui va chaque numéro (`v01`, `v02`…) : le projet n'enregistre aucun nom.
- Les liens existants ne changent jamais ; en ajouter demande une nouvelle publication.
- Fin : `python .\relecture_site_2027.py fermer`, puis publier. La page remercie et n'accepte plus rien.
- Effacer les réponses d'une personne : supprimer `donnees/relectures/<numéro>.json` sur le VPS et `runs/relecture_q2_2027/double/lectures/<numéro>.json` sur le PC ; les sauvegardes plus anciennes les gardent jusqu'à leur rotation.
- Essayer sur le PC sans toucher aux vraies données : `python .\paquet_constellation_2027.py`, puis `python .\serveur_constellation_2027.py --racine .\deploiement\paquet`, et ouvrir `http://127.0.0.1:8000/relecture#<jeton>`. Les réponses d'essai disparaissent au paquet suivant.

## Ce que fait le serveur en ligne

- `--proxy` : limite les envois par visiteur d'après l'adresse transmise par Caddy, crue seulement si la connexion vient de la machine elle-même. Une adresse IPv6 compte pour son réseau /64.
- Compression gzip en mémoire (l'export passe de 23,6 à 2,1 Mo) et revalidation par `ETag` : un visiteur qui revient ne retélécharge pas un export inchangé.
- Connexions inactives coupées après 30 secondes ; en-têtes de sécurité (CSP, `nosniff`, pas de référent).
- Aucun journal d'accès, ni dans le serveur ni dans Caddy, conformément à la page Avertissement. Vérifier aussi les journaux éventuels de l'hébergeur.

## Mesure d'audience (fermée par défaut, ouverte sur Atlas depuis le 2026-12-24)

Le paquet contient `mesure_2027.py`, mais rien n'est compté tant que le service n'est pas lancé avec `--mesure` : sans l'option, la page garde « ne mesure pas l'audience » et `/api/mesure` répond 404. Ce qui est compté, ce qui ne l'est jamais, le cadre CNIL et les limites : [notes/mesure_audience_2027.md](notes/mesure_audience_2027.md).

- **Ouvrir** (sur décision) : ajouter `--mesure` à `ExecStart` dans `/etc/systemd/system/boussole-constellation.service` (jamais `--mesure-hote` ni `--mesure-automates` en ligne), puis `systemctl daemon-reload && systemctl restart boussole-constellation`. Vérifier la balise `atlas-mesure` dans la page, la notice et le bouton dans les Mentions légales, puis, après une visite et une minute, `donnees/mesure_2027.json` (des jours et des totaux, rien d'autre) ; vérifier qu'aucun journal (Caddy, service, hébergeur) ne garde d'adresse.
- **Lire** : `.\deploiement\synchroniser.ps1 -Hote atlas` rapporte les totaux sur le PC, puis l'onglet « Audience » du tableau de bord (`boussole_2027.py tableau-de-bord`) les montre ; `python .\rapport_mesure_2027.py` écrit la même page dans `runs/` (`--demo` : données fictives).
- **Revenir en arrière** : retirer `--mesure`, `daemon-reload`, `restart`. Pour effacer les totaux : `donnees/mesure_2027.json` sur le VPS et sur le PC. Un paquet ne remplace jamais ce fichier (l'installateur le refuse).

## Recherche par le sens

Elle ne s'ouvre que si le serveur a les trois : numpy, l'index (`donnees/recherche_sens_2027.npy` et `.json`, envoyés par `publier.ps1`) et la clé. Sans l'un d'eux, la page garde la seule recherche par mots.

1. Sur un VPS préparé avant le 2026-12-14, installer numpy : `apt-get install -y python3-numpy` (AlmaLinux : `dnf install -y python3.12-numpy`).
2. Créer chez OpenRouter une clé réservée à la recherche, avec une limite de crédit chez eux.
3. L'écrire sur le VPS dans `/srv/boussole/.env.recherche` (jamais dans le paquet), puis `chown root:boussole` et `chmod 640` :

   ```
   OPENROUTER_RECHERCHE_KEY=...
   RECHERCHE_PLAFOND_MENSUEL=1
   ```
4. `systemctl restart boussole-constellation`.

La dépense du mois est dans `donnees/budget_recherche_2027.json` sur le VPS. Le service est limité à 700 Mo (`MemoryMax`) : vérifier la mémoire après la première mise en ligne. `--sans-recherche` ferme la route.

## Commandes utiles sur le VPS

```sh
systemctl status boussole-constellation
journalctl -u boussole-constellation -n 50
sudo systemctl restart boussole-constellation
```
