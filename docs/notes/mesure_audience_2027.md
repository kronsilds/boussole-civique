# Mesure d'audience de l'Atlas : choix, conception, validation (2026-12-24)

**Ouverte sur Atlas depuis le 2026-12-24, 10 h 59** (option `--mesure` ajoutée au service du VPS, à la demande d'Olivier ;
copie de l'ancien fichier : `/root/boussole-constellation.service.avant-mesure`). Le code reste fermé par défaut : le fichier
`deploiement/boussole-constellation.service` du dépôt n'a pas l'option, et un nouveau `preparer_vps.sh` refermerait donc la
mesure. Aucun service externe n'a été souscrit ni installé, et aucun appel payant n'a été fait.

## 1. Ce qui existe aujourd'hui

- **Hébergement réel** : un VPS IONOS S+ (1 vCore, 2 Go de mémoire, AlmaLinux 9, centre de données dans l'UE), Caddy pour le
  HTTPS, et `serveur_constellation_2027.py` (bibliothèque standard Python) sur le port 8000, limité à 700 Mo (`MemoryMax`). Le
  suivi signale encore un arrêt possible par manque de mémoire (502 à confirmer, [suivi 16](../suivi/16_2026-12-18_trois_affichages.md)).
- **Aucune statistique existante** : pas de journal d'accès, ni dans Caddy (pas de directive `log`, journal d'erreurs HTTP coupé)
  ni dans le serveur (`log_message` vide). Google Search Console et Bing Webmaster Tools figurent encore dans les choses à faire
  du suivi (déclaration non confirmée) ; ils ne donneraient de toute façon que les recherches qui mènent au site. Les seules
  données reçues sont les contributions, signalements et relectures.
- **Promesse publique** : l'Avertissement et les Mentions légales disent « ne dépose aucun cookie et ne mesure pas l'audience ».
  Cette phrase reste servie tant que la mesure est fermée ; elle est remplacée par la notice de la mesure quand elle est ouverte
  (§ 5).

## 2. Options comparées

Mémoire et prix des solutions tierces : ordres de grandeur, non revérifiés ce jour auprès de leurs éditeurs.

| Option | Infrastructure et coût | Entretien | Données collectées par défaut | Verdict |
|---|---|---|---|---|
| Matomo auto-hébergé | PHP + MySQL/MariaDB, environ 1 Go de mémoire de plus ; même VPS déjà serré (service à 700 Mo, incident mémoire) ou second VPS (environ 5 à 10 € par mois) | Mises à jour PHP, Matomo, base, sauvegardes, archivage cron | URL complète, titre, référent complet, résolution, version du navigateur, IP (anonymisable), visites et visiteurs | Possible en configuration exemptée (IP masquée, sans cookie), mais il faut désactiver ou contourner beaucoup de collecte implicite, et l'URL d'une vue de l'Atlas contient le candidat et la proposition ouverts. Surdimensionné ici. |
| Plausible CE (auto-hébergé) | Elixir + PostgreSQL + ClickHouse, 2 Go de mémoire au moins pour ClickHouse | Trois services, mises à jour fréquentes | Chemin de page, référent, pays, navigateur, identifiant de visiteur haché et renouvelé chaque jour | Pas viable sur ce VPS ; Plausible Cloud = un sous-traitant de plus (9 € par mois environ) et des chemins de page à neutraliser. |
| Umami, GoatCounter | Node + PostgreSQL, ou Go + SQLite (léger) | Un service de plus | Chemins de page, référents, empreinte quotidienne de session | GoatCounter tiendrait, mais compte par chemin et par référent : il faudrait le brider autant que le compteur ci-dessous. |
| Journaux du serveur (Caddy) | Aucun | Rotation, purge | IP, URL, référent, User-Agent de chaque requête | Contraire à la promesse publique (aucun journal) ; compte les robots ; ne voit ni les vues internes (`#carte?…`) ni les fonctions. |
| **Compteur agrégé first-party dans le serveur existant** | Aucun service ni coût ; quelques kilo-octets de mémoire, 2 Mo de disque au plus par an | Liste des événements à tenir à jour avec l'interface | Seulement une liste fermée de compteurs (§ 4) | **Retenu**, sans redondance : même serveur, même limite de débit, même dossier `donnees/`, même synchronisation vers le PC. |

Recommandation de départ (Matomo s'il est viable) écartée pour trois raisons : la mémoire du VPS, l'entretien d'une seconde
pile, et surtout la nature du site : l'adresse d'une vue désigne ce qu'on regarde (candidat, proposition, sujet). Le compteur
maison ne lit jamais l'adresse ; il ne connaît que des catégories écrites d'avance.

## 3. Cadre CNIL vérifié le 2026-12-24

Pages lues : [Mesurer la fréquentation de vos sites web et de vos applications](https://www.cnil.fr/fr/mesurer-la-frequentation-de-vos-sites-web-et-de-vos-applications)
(date affichée 27 janvier 2020), [Cookies : solutions pour les outils de mesure d'audience](https://www.cnil.fr/fr/cookies-et-autres-traceurs/regles/cookies-solutions-pour-les-outils-de-mesure-daudience)
(4 juillet 2025), [Cookies et traceurs : que dit la loi ?](https://www.cnil.fr/fr/cookies-et-autres-traceurs/que-dit-la-loi)
(29 septembre 2020) et l'outil d'auto-évaluation de juillet 2025 (PDF lié depuis la deuxième page).

| Critère de l'outil d'auto-évaluation (juillet 2025) | Ce que fait l'Atlas |
|---|---|
| Finalité unique : mesure d'audience (performances, problèmes de navigation, ergonomie, dimensionnement, contenus consultés) ; pas de marketing ni de cohortes | Seulement l'usage des pages et des fonctions, pour l'éditeur. Pas de campagne, de conversion ni de contenu différencié. |
| Au plus trois types d'événements : présence sur une page et informations sur la page ; usage d'une fonction ; temps de chargement ou de lecture | Deux types : la page (en catégorie) et l'usage d'une fonction (en catégorie). Aucun temps mesuré. |
| En-têtes HTTP minimisés (version majeure, etc.) | Aucun en-tête n'est lu pour la mesure, sauf `DNT` et `Sec-GPC` pour ne rien compter. L'appareil est réduit à trois familles d'après la largeur de la fenêtre et le type de pointeur. |
| Pas d'UTM ni d'identifiant de campagne ; référent limité au domaine | Le référent n'est jamais envoyé : le navigateur réduit son nom d'hôte à une famille (moteur, LinkedIn, presse…). |
| Pas d'identifiant multi-sites ; IP tronquée si elle sert à localiser ; empreinte limitée dans le temps | Aucun identifiant, aucune empreinte, aucune localisation. L'IP ne sert qu'à limiter le débit, en mémoire. |
| Pas de mesure de couverture unifiée, pas de rejeu de session, pas de suivi individuel | Aucun : les compteurs partent par paquets sans ordre ni heure et sont aussitôt fondus dans des totaux par jour. |
| Rapports anonymes, présentés à la dizaine la plus proche ; aucune combinaison de critères ne doit isoler quelqu'un | **Non suivi pour l'arrondi** : le tableau de bord donne les nombres exacts (choix d'Olivier du 2026-12-24 ; il reste privé, sur le PC, et rien n'est publié). Les seuls croisements gardés sont un compteur × l'appareil, sans heure ni ordre : un nombre exact ne permet pas d'isoler une personne. Si les chiffres devaient être montrés hors de l'équipe, les arrondir. |
| Opposition par un bouton dans la politique de confidentialité, refus gardé dans la durée | Bouton dans les Mentions légales (« Ne pas compter mes visites »), refus gardé dans le stockage local du navigateur. DNT et GPC valent refus. |
| Durées : traceurs 13 mois, données 25 mois au plus (recommandations) | Aucun traceur de mesure ; totaux effacés après 13 mois (395 jours). |
| Sous-traitance (DPA, pas de réutilisation) | Sans objet : aucun prestataire ; l'hébergeur ne reçoit que ce qu'il héberge déjà. |

Ce que ces pages ne tranchent pas : le cas d'une mesure **sans aucun stockage ni lecture d'identifiant** sur le terminal, et la
lecture de caractéristiques simples (largeur de fenêtre). Le dispositif est donc conçu pour remplir les conditions d'exemption
même si l'article 82 s'appliquait. C'est notre analyse, pas une validation : la CNIL rappelle qu'aucune solution n'est
« certifiée » ou « validée » par elle, et qu'une auto-évaluation ne préjuge pas d'un contrôle. Aucune phrase du site ne
revendique de conformité. Un relecteur juridique peut reprendre ce tableau tel quel.

## 4. Les événements (dictionnaire)

Chaque compteur est envoyé avec la famille d'appareil (`mobile`, `tablette`, `ordinateur`) et rien d'autre. Liste fermée,
identique dans [mesure_2027.py](../../mesure_2027.py) (`EVENEMENTS`, contrôlée par le serveur) et dans
[web/constellation/mesure.js](../../web/constellation/mesure.js) (`MESURE_EVENEMENTS`) ; un test vérifie qu'elles concordent.

| Événement | Valeurs | Compté quand | Limites |
|---|---|---|---|
| `vue` | `accueil`, `vue_precise`, `rubrique`, `candidats`, `candidat`, `candidat_theme`, `themes`, `theme`, `sujet`, `presse`, `autre` | Une fois par chargement de page, d'après le chemin et la présence de réglages, jamais d'après leur valeur | Un chargement, pas un visiteur. `vue_precise` réunit les liens partagés, les favoris et les rechargements. |
| `provenance` | `direct`, `interne`, `moteur`, `assistant`, `linkedin`, `facebook`, `x`, `autre_reseau`, `presse`, `autre` | Avec `vue` | Le site n'envoie pas de référent : passer d'une page du site à une autre compte en `direct`. Les applications mobiles en envoient rarement. Listes de domaines tenues à la main. |
| `affichage` | `sujet`, `rangees`, `carte`, `liste` | Clic sur le sélecteur d'affichage ou la bascule liste, s'il change l'affichage | Pas l'affichage atteint par effet de bord (choix d'un sujet, vue prête). Le départ (carte) n'est compté que si on y revient. |
| `fiche` | `proposition`, `pastille`, `candidat`, `theme` | Ouverture d'une fiche nouvelle après un geste | Rouvrir la même fiche ou redessiner la page ne compte pas ; une fiche ouverte par un lien au chargement non plus. |
| `source` | `document`, `passage` | Clic (ou clic du milieu) sur le lien d'un document source ; dépli du passage complet | Pas « ouvrir dans un nouvel onglet » du menu contextuel. Les autres liens sortants ne sont pas comptés. |
| `recherche` | `mots`, `sens` | Mots : une fois quand la frappe s'arrête (1,2 s), jusqu'à ce que le champ soit vidé ; sens : chaque envoi ; pages fixes : chaque envoi du formulaire | Le texte ne part jamais à la mesure (la recherche par le sens l'envoie au moteur, comme annoncé). |
| `filtre` | `candidats`, `comparaison`, `themes`, `sujets`, `axes`, `halo`, `propositions`, `options`, `poids`, `tri` | Changement venu de la commande du filtre (ou d'un geste sans commande connue qui n'ouvre ni fiche ni affichage), au plus une fois par filtre toutes les 2 s | Jamais la valeur choisie. Une vue prête ou un lien qui change les filtres ne compte pas comme filtre. |
| `partage` | `lien` | Bouton « Copier » du lien de la vue, ou copie au clavier du champ | Le lien lui-même n'est pas envoyé ; un partage par la barre d'adresse n'est pas vu. |
| `noms_masques` | `active`, `desactive` | Bouton « Noms masqués » | — |
| `rubrique` | `avertissement`, `methode`, `coulisses`, `journal`, `sources`, `contribuer`, `mentions` | Ouverture par un lien de la page | Pas par l'adresse tapée ou l'historique. |
| `outil` | `visite`, `aide`, `vue_prete`, `vue_mienne`, `vue_enregistree` | Lancement de la visite, de l'aide « ? », choix d'une vue prête ou enregistrée, enregistrement d'une vue | — |
| `accueil` | `chercher`, `rangees`, `carte`, `lire`, `comparer`, `visite` | Porte choisie dans « Par où commencer ? » | Les portes s'appellent Sujet, Rangées, Carte, Lire un programme, Comparer, Visite guidée. |

**Jamais envoyé** : candidat, parti, thème, sujet, proposition ou identifiant, axes et poids choisis, texte tapé, adresse de la
page, chaîne de requête ou fragment, référent, UTM, titre de page, liens sortants autres que les sources, nom, adresse IP
enregistrée, cookie, identifiant persistant, empreinte, horodatage fin, ordre des actions, rejeu ou carte de chaleur.

**Une action compte une fois** : la page note le dernier geste de la personne (clic, touche, choix dans une liste ; Tab et Maj
exclus ; un champ de texte qui perd le focus n'en est pas un) et la commande touchée. Après chaque écriture de l'adresse de la
vue (`ecrireUrl`), elle compare ce qui est affiché à l'état précédent, gardé en mémoire dans le navigateur et jamais envoyé, et
ne compte que ce que ce geste vient de changer, une seule fois par geste. Ce qui change sans geste (lien ouvert, retour arrière,
visite guidée) ne compte pas.

## 5. Flux et protections

1. Le serveur, lancé avec `--mesure`, ajoute `<meta name="atlas-mesure" content="hotes=atlasdesprogrammes.fr">` à la page et aux
   pages fixes (avec `mesure.js`), et sert la notice « avec mesure » à la place de « ne mesure pas l'audience ». Sans l'option,
   `mesure.js` est chargé par la constellation mais ne fait rien, et `POST /api/mesure` répond 404.
2. Dans le navigateur, rien n'est compté : hors des hôtes de la balise (copie locale, aperçu), dans un navigateur piloté
   (`navigator.webdriver`, sauf `--mesure-automates` pour les tests), avec Do Not Track ou Global Privacy Control, après un
   refus, ou sans JavaScript.
3. Les compteurs partent par paquets toutes les 5 s au plus, et à la fermeture ou au masquage de la page (`fetch` avec
   `keepalive`, `credentials: "omit"`, `referrerPolicy: "no-referrer"`, en-tête `X-Boussole`). Tout échec est ignoré.
4. Le serveur refuse tout paquet hors liste (clé inconnue, nombre non entier, plus de 20 par clé, 100 par paquet, 2 Ko), répond
   204 sans rien compter si `DNT: 1` ou `Sec-GPC: 1`, limite le débit à 60 paquets par minute et 600 par heure par adresse (en
   mémoire, comme pour les formulaires ; l'adresse est oubliée une heure après son dernier envoi, dix minutes de plus au pire),
   puis ajoute les nombres aux totaux du jour en mémoire.
5. Toutes les 60 s (un fil dédié, même sans nouvel envoi), et à l'arrêt du service (SIGTERM), les totaux sont ajoutés à `donnees/mesure_2027.json` par écriture
   atomique ; les jours de plus de 395 jours sont effacés. Un fichier illisible n'est jamais écrasé (les totaux restent en
   mémoire et le journal ne dit que le type d'erreur).
6. `synchroniser.ps1` rapporte ce fichier sur le PC ; `rapport_mesure_2027.py` en tire le tableau de bord. L'installateur refuse
   un paquet qui contiendrait ce fichier : une publication ne remplace jamais les totaux du VPS.

Format du fichier : `{"version": 1, "fuseau": "Europe/Paris", "conservation_jours": 395, "jours": {"2026-12-24":
{"fiche.proposition.mobile": 12, …}}}`. Rien d'autre : ni heure, ni IP, ni paquet reçu.

Journaux : le serveur n'écrit aucune requête ; Caddy n'a pas de journal d'accès. À vérifier au moment d'ouvrir : `journalctl -u
caddy` et `journalctl -u boussole-constellation` ne contiennent aucune adresse, et l'hébergeur ne garde pas de journaux de flux
(IONOS : à confirmer dans l'espace client).

## 6. Tableau de bord privé

```powershell
.\deploiement\synchroniser.ps1 -Hote atlas      # rapporte donnees/mesure_2027.json
python .\boussole_2027.py tableau-de-bord       # onglet « Audience » (http://127.0.0.1:8765) : période, données fictives
python .\rapport_mesure_2027.py                 # la même page en fichier : runs/mesure_audience_<date>.html (--jours N)
python .\rapport_mesure_2027.py --demo          # même page sur des données FICTIVES, bandeau en tête
```

La page est dans l'onglet « Audience » du tableau de bord général (adresse `/audience`, recalculée à chaque ouverture, même
accès que le reste du tableau de bord : l'ordinateur, ou le lien à jeton du téléphone), avec le choix de la période (7, 28,
90 jours ou 13 mois), une case « Données fictives » et le thème clair ou sombre du tableau de bord. `rapport_mesure_2027.py`
écrit la même page en fichier, sur le PC (runs/ est ignoré par git), en clair ou sombre selon le système : chiffres clés et comparaison avec
la période précédente, chargements par jour (infobulle et tableau des jours), entrées, provenance, appareils, puis chaque usage
avec son nombre et son taux « pour 100 chargements de la carte » (seulement au-delà d'une centaine de chargements), chacun
détaillable par appareil. Les nombres sont exacts (pas d'arrondi, voir § 3). Un encadré rappelle
ce que les chiffres ne disent pas.

**Ce que les chiffres ne disent pas** : ni visiteurs uniques, ni sessions, ni durée, ni taux de rebond ou de retour, ni
entonnoir ni parcours. Ils sous-comptent : DNT et GPC (Firefox, Brave, DuckDuckGo…), refus, bloqueurs, navigateurs sans
JavaScript, réseaux partagés au-delà de 60 paquets par minute. Les robots qui exécutent JavaScript sans se déclarer peuvent
gonfler un peu les chargements. Les tendances et les proportions restent lisibles ; les valeurs absolues sont des ordres de
grandeur.

## 7. Ouvrir, puis revenir en arrière (non fait)

Ouvrir, après décision d'Olivier :

1. Fusionner la branche, faire l'export habituel, `.\deploiement\publier.ps1 -Hote atlas` (le paquet contient désormais
   `mesure_2027.py` ; la mesure reste fermée).
2. Sur le VPS : ajouter `--mesure` à la ligne `ExecStart` de `/etc/systemd/system/boussole-constellation.service` (jamais
   `--mesure-hote` ni `--mesure-automates` en ligne), puis `systemctl daemon-reload && systemctl restart boussole-constellation`.
   Le service écrit déjà dans `donnees/` : rien d'autre à ouvrir.
3. Vérifier : `curl -s https://atlasdesprogrammes.fr/ | grep atlas-mesure` montre la balise ; la page Mentions légales montre la
   notice et le bouton ; après une visite et une minute, `donnees/mesure_2027.json` existe et ne contient que des jours et des
   totaux ; les journaux de Caddy et du service ne contiennent aucune adresse.
4. Le lendemain : `synchroniser.ps1`, puis l'onglet « Audience » du tableau de bord.

Revenir en arrière : retirer `--mesure` de `ExecStart`, `daemon-reload`, `restart`. La page revient aussitôt à « ne mesure pas
l'audience », la balise et le bouton disparaissent, `/api/mesure` répond 404. Pour effacer aussi les totaux :
`rm /srv/boussole/donnees/mesure_2027.json` sur le VPS et `donnees/mesure_2027.json` sur le PC (les sauvegardes plus anciennes
les gardent jusqu'à leur rotation ; ils ne contiennent aucune donnée personnelle). Le refus éventuellement gardé dans les
navigateurs (`atlas-mesure` en stockage local) reste sans effet.

Coût : aucun abonnement ni service ; mémoire de l'ordre du kilo-octet (au plus 240 compteurs par jour) ; disque : 5 Ko par jour
au pire, 2 Mo au bout des 13 mois ; page : `mesure.js` fait 18,7 Ko (7 Ko compressé, surtout la liste des sites de presse),
chargé même fermé, aucune requête de plus quand la mesure est fermée, un paquet de quelques centaines d'octets toutes les 5 s
au plus quand elle est ouverte. Entretien : ajouter une valeur à la liste quand une fonction nouvelle mérite d'être suivie
(serveur, `mesure.js`, libellé du tableau de bord ; les tests signalent un oubli).

## 8. Validé, et ce qui reste

Validé ici, sans appel réseau extérieur :

- `tests/test_mesure_2027.py` (19 tests) : liste fermée et refus de tout le reste (identifiants, adresses, textes, nombres
  invalides), concordance des listes serveur et navigateur, totaux par jour sans donnée brute, conservation de 13 mois, fichier
  illisible non écrasé, notice servie dans une seule version, route fermée par défaut (404, ni balise ni script), DNT et GPC non
  comptés côté serveur, limite de débit et oubli des adresses, nombres et modes (thème, onglet) du tableau de bord, module dans le paquet et protégé par l'installateur, service
  en ligne sans `--mesure`.
- `tests/test_mesure_interface_2027.py` (8 tests, Chromium, vrai serveur sur une copie temporaire du site, toutes les requêtes
  interceptées et toute adresse extérieure coupée) : un parcours complet (porte de l'accueil, affichages, liste, recherche par les
  mots et par le sens, fiche, passage, document source, noms masqués, deux candidats comparés, lien copié, vue prête, rubrique par
  lien, aide) compte chaque geste exactement une fois et rien de ce qui change sans geste ; aucun envoi ne contient de nom, d'uid,
  de thème, de sujet, de texte tapé, d'adresse, de `#`, `?`, `=` ou `/`, ni d'en-tête `Referer` ou `Cookie` ; la même fiche et des
  rendus répétés comptent une fois ; rien ne part sans `--mesure`, avec DNT, avec GPC, après un refus (et le refus levé, seuls les
  gestes suivants comptent), depuis un navigateur piloté ou sur un autre hôte ; téléphone et provenances ; pages fixes (entrée,
  document source, recherche vers la carte). Aucune erreur JavaScript.
- La suite complète du dépôt passe (les 44 tests navigateur de la fiche compris, `mesure.js` chargé et inerte).
- Le tableau de bord a été regardé en clair, en sombre et sur un écran de téléphone, sur les données fictives ; l'onglet
  « Audience » du tableau de bord général dans le navigateur intégré (période, bascule du thème, hauteur du cadre qui suit les
  replis, aucune erreur de console). `tests/test_tableau_de_bord_2027.py` couvre la route `/audience`.

Pas vérifié :

- En ligne : rien n'a été publié ni activé ; ni Caddy ni systemd réels, ni l'arrêt par SIGTERM d'un vrai service, ni les
  journaux de l'hébergeur.
- Navigateurs réels autres que Chromium piloté : Safari (iOS) et Firefox, en particulier l'envoi `keepalive` à la fermeture
  d'onglet et le navigateur intégré des applications (LinkedIn, Facebook), qui envoie souvent un référent vide.
- La valeur réelle des familles de provenance (listes de domaines de presse et d'assistants tenues à la main, à ajuster).
- Une relecture juridique de la notice et du tableau du § 3 (aucune revendication de conformité n'est faite) ; le texte de la
  notice est à valider par Olivier.
- La mesure des robots qui exécutent JavaScript : non filtrés au-delà de `navigator.webdriver`.

Pistes non retenues : compter côté serveur au chargement des pages (verrait les robots, ignorerait le refus) ; un drapeau de
session pour distinguer entrées et navigations internes (stockage pour la mesure, qu'on évite) ; envoyer chaque événement seul
(plus de requêtes, aucun gain de confidentialité) ; détailler la provenance par titre de presse (pourrait laisser deviner une
sensibilité politique).
