# Extension de navigateur : l'Atlas sur le vrai site des candidats (essai local)

2026-12-28, branche `extension-navigateur`, fusionnée en local dans `pipeline-unifie` le même jour. Demandé par Olivier : « Prépare l'extension. Essai local sur deux ou trois vrais sites ; rien n'est publié ni mis sur le VPS. »

## Pourquoi une extension

Douze des dix-neuf sites demandent aux navigateurs de ne pas être montrés dans une autre page. Un relais sur notre serveur passerait outre ([droits](programme_augmente_droits_2027.md)). Avec l'extension, la personne est **sur le site du candidat**, à sa vraie adresse, dans son propre navigateur. Aucune page n'est recopiée, aucune consigne du site n'est contournée, et notre serveur ne sert rien.

## Ce qu'on voit

- Sur une page connue, chaque proposition relevée est entourée, avec les mêmes contours arrondis que sur la page de lecture.
- Un clic dans le texte entouré ouvre la fiche de la carte dans le panneau latéral du navigateur. Le site se met à la largeur restante ; rien n'est posé dessus.
- Le panneau a la liste des propositions de la page, « ‹ 4 / 31 › » et un bouton pour couper les contours.
- Une étiquette « ☆ 31 », au bord droit, ouvre le panneau quand il est fermé.
- Le bouton de l'extension, dans la barre du navigateur, liste les pages annotées des 22 candidats. Un programme en PDF s'ouvre dans le lecteur de l'extension, plus bas.
- Sur un fond sombre (Zemmour, Branco), les contours prennent les couleurs du thème sombre.

## L'essayer

1. Fabriquer l'extension (gratuit, hors ligne) : `python extension_2027.py assembler`, dans la copie de travail `programme-direct`, la seule qui a les documents préparés (`donnees/programmes/`). Elle est écrite dans `runs/extension_atlas/` (ignoré par git).
2. Dans Chrome ou Edge, ouvrir `chrome://extensions` et activer le « Mode développeur ».
3. « Charger l'extension non empaquetée », puis choisir le dossier `runs/extension_atlas`.
4. Ouvrir une page, par exemple <https://lafrancehumaniste.fr/programme/economie.html>.

Les liens de la fiche ouvrent l'Atlas de ce PC (`http://127.0.0.1:8032`) ; `--atlas https://…` en choisit un autre. `--sites a,b` n'en garde que quelques-uns. `plan` compte sans rien écrire, et signale un site de candidat absent de la liste.

## Essai sur les vrais sites

Étendue à tous les candidats le 2026-12-28, à la demande d'Olivier : 19 sites, 380 pages, 17 candidats. Cazeneuve, Egger, Philippot, Roussel et Tondelier n'ont que des PDF : ils s'ouvrent dans le lecteur de l'extension. Une page par site, la plus fournie, ouverte une fois ou deux :

| Site | Candidat | Entourées |
| --- | --- | --- |
| attalpresident.fr | Attal | 219 sur 222 |
| parti-renaissance.fr | Attal | 8 sur 8 |
| budget2027.fr | Zemmour | 22 sur 22 |
| debout-la-france.fr | Dupont-Aignan | 168 sur 168 |
| edouardphilippe.fr | Philippe | 77 sur 77 |
| horizonsleparti.fr | Philippe | 22 sur 22 |
| lafrancehumaniste.fr | Villepin | 164 sur 164 |
| lcp.fr | Glucksmann | 6 sur 6 |
| les-ecologistes-mei.org | Rohou | 68 sur 68 |
| lutte-ouvriere.org | Arthaud | 16 sur 16 |
| melenchon2027.fr | Mélenchon | 101 sur 101 |
| nouspresident.fr | Ruffin | 33 sur 33 |
| parti-animaliste.fr | Markovic | 265 sur 266 |
| rassemblementnational.fr | Le Pen | 15 sur 15 |
| republicains.fr | Retailleau | 63 sur 63 |
| revolutionpermanente.fr | Kazib | 11 sur 11 |
| ruches.org | Branco | 891 sur 893 |
| unenouvelleenergie.fr | Lisnard | 73 sur 74 |
| upr.fr | Asselineau | 255 sur 255 |

En tout, 2 477 propositions sur 2 484. Une erreur de script vue une fois chez Horizons, pas revue ensuite, ni avec ni sans l'extension. Chargée aussi dans le Chrome de ce PC (159, profil jetable) : même résultat sur la page de Villepin.

- **rassemblementnational.fr** oppose un contrôle au relais local. Ici, c'est un navigateur ordinaire qui ouvre la page : rien à contourner.
- **lcp.fr** est un média : l'extension n'y agit que sur la page connue.
- **Une adresse, une page.** Cinq documents ont été lus à la même adresse chez Philippe, deux chez Attal : ils sont réunis. Sur la page « Une France puissante » d'Attal, 11 propositions sur 21 n'y sont plus ; le panneau le dit.
- **budget2027.fr** ouvre sa propre fenêtre à l'arrivée. Tant qu'elle est là, le premier clic lui revient.

## La version publique

Préparée le 2026-12-28, pas déposée : `python extension_2027.py publique`. Elle prend les données du site en ligne, pas celles de ce PC ; ses liens vont sur le site public ; un PDF y est lu chez celui qui le publie, comme dans la version d'essai. Textes du magasin et marche à suivre : [extension_publication_2027.md](extension_publication_2027.md). Page de confidentialité : `/extension/confidentialite`, écrite dans `pages_candidats_2027.py`, à relire avant toute permission ou tout site ajouté.

## Changements de la 1.2.0 (1er janvier 2027, bêta non publiée)

- Un panneau distinct par onglet, même avec plusieurs candidats dans une fenêtre. Le miroir reste une paire explicite ; changement de programme, retour et fermeture sont limités à ses onglets.
- Routage des liens PDF du catalogue, y compris depuis la fiche et le site Atlas, vers le lecteur local par clé connue ; paramètres identifiant le document conservés, paramètres de suivi ignorés, numéro de page repris. Les liens ordinaires et PDF inconnus restent natifs ; l’accord d’accès au PDF ne change pas.
- Code de fiche et feuilles Astra repris depuis la branche Q3 publiée. Les champs descriptifs et de validation, ainsi que la règle deux_lecteurs des revenus expérimentaux sont inclus dans le lot (sans ajouter de passages complets de documents tiers). Le manifeste exige désormais la version 1.2.0 : les anciennes extensions ne doivent pas afficher Q3 avec les anciens libellés.

Le lot Q3 du 1er janvier 2027 (export enrichi de l’index sémantique, SHA-256 822ebfdbffef0829ac01135b389bac2ecfd9b4a6ecc3170d4b3ddc50d0a918b8) contient 15 547 fiches, 459 documents (380 pages web et 79 PDF), 15 403 occurrences annotées et 15 846 passages. 14 835 fiches distinctes disposent d’un passage préparé ; les 712 autres restent accessibles dans des listes dépliables par candidat, avec leur raison : 180 citations dont l’empreinte a changé depuis la préparation, 221 documents hors du catalogue courant et 311 sources non préparées. Ce sont des ancrages préparés, pas une garantie de présence sur les sites actuels. Aucun contour n’est inventé.

Validation v1.2.0 : 63 tests de régression réussis dans Edge/Chromium, profil jetable, avec les sites et les PDF de test ; contrôle de la véritable archive et du manifeste, inspection du popup réel (712 fiches sans contour repliées) et affichage d’une véritable fiche Q3 avec badge de revenu expérimental et libellé actualisé, citation publique servie hors ligne. Les tests ne couvrent pas les permission-dialogues natifs ni chaque site actuel ; installation de la bêta et vérification manuelle de Chrome restent nécessaires avant le magasin.

Mise à jour 1.2.1 : Chrome masque un panneau natif lié à un seul onglet quand le focus passe à l'autre document d'une vue partagée. Le panneau natif est donc global à sa fenêtre ; ses contextes restent strictement séparés par onglet ou paire A/B. Un autre onglet suspend le miroir sans commander ses documents, qui reprennent leur contexte au retour. Ni les permissions ni le lot Q3 (extension minimale 1.2.0) ne changent.

## Ce qu'elle garantit

- **Elle n'envoie rien** sur la personne ou sa lecture. Deux appels à un serveur seulement : les données de l'Atlas, les mêmes pour tous, à heure fixe ([détail](extension_donnees_2027.md)), et un PDF que la personne ouvre, à celui qui le publie. La politique de sécurité interdit tout autre serveur.
- **Deux permissions à l'installation**, le panneau latéral et une minuterie. L'accès aux hôtes des PDF est demandé plus tard, un par un. Son script n'agit que sur les sites de sa liste. Le navigateur annonce quand même qu'elle peut lire et modifier ces sites : c'est vrai, il faut ça pour entourer le texte.
- **Le site garde ses gestes** : liens ordinaires, formulaires, scripts, demandes de cookies, sélection du texte. Seul un clic vers un PDF déjà catalogué peut ouvrir le lecteur Atlas, dans l’onglet demandé. Elle ajoute deux éléments à la page, dans des arbres fermés, et ne change ni les mots ni les balises.
- **Aucun document de candidat dans le dossier** : les citations déjà publiées. Quelques mots autour (44 lettres de chaque côté) ne sont gardés que si la citation ne suffit pas : 545 passages sur 15 605. Mesuré sur une page de chacun des 19 sites : 2 contours perdus sur plus de 2 300.
- **La fiche et les contours sont ceux de l'Atlas**, copiés tels quels à l'assemblage ; un test le vérifie.
- Une citation introuvable ou répétée n'a pas de contour, et le panneau dit pourquoi.

## Limites

- Chrome et Edge sur ordinateur. Firefox demande un autre panneau, pas essayé. Sur iPhone, il faudrait passer par une application.
- Une extension ne dessine pas dans le lecteur PDF natif du navigateur. Depuis la version 1.2.0, les liens vers un PDF connu du catalogue sur les sites des candidats et sur l’Atlas, ainsi que les liens de source de la fiche, s’ouvrent directement dans le lecteur annoté. Les PDF inconnus, les téléchargements explicites, les adresses saisies directement et les fenêtres nommées gardent leur fonctionnement habituel. Le lecteur ne reçoit qu’une clé reconnue et un numéro de page éventuel.
- Un nouveau site de candidat demande une nouvelle version de l'extension ; les données, non.
- Un site peut remarquer que deux éléments ont été ajoutés à sa page.
- Pour aller à un passage rangé dans un volet fermé du site, elle ouvre ce volet, comme le ferait un clic.
- Peu de monde installera une extension : elle complète le site, elle ne le remplace pas.

## Les programmes en PDF

Demandé par Olivier le 2026-12-28 : « Lecteur, contours et miroir pour les PDF d'origine, en local, sans rien publier. »

- **Le document vient de celui qui le publie.** Le navigateur de la personne le demande à son adresse d'origine, sans cookie. L'Atlas n'en a pas de copie dans l'extension, n'en sert aucune et n'est pas prévenu. Rien n'est gardé après la fermeture.
- **L'accord est demandé au premier PDF de chaque hôte**, jamais à l'installation. Sans accord, rien n'est demandé, et un lien ouvre le PDF ordinaire. La fenêtre d'accord elle-même est celle du navigateur : les tests automatiques ne savent pas y répondre, elle est à essayer à la main.
- **Liste fermée** : 79 PDF, 18 hôtes (`HOTES_PDF`, dans `pages_candidats_2027.py`, que montre aussi la page de confidentialité). Le lecteur reçoit une clé, jamais une adresse. `plan` signale un hôte absent.
- **Le reste ne change pas** : mêmes contours, même panneau, même fiche, miroir avec un site ou un autre PDF.
- **La recherche est exacte**, sur la page connue puis dans les autres. Sinon pas de contour, et le panneau dit pourquoi : répétée, absente, page sans texte, mots qui ne se voient pas.

- **Zoom** : de 50 à 500 %, avec « − », « + », « Largeur », Ctrl + molette ou Ctrl et + ou −. Le texte est redessiné net jusqu'à environ 340 % ; au-delà, il s'adoucit un peu.

`lecteur.js` tient le rôle d'`agent.js` pour des pages dessinées par PDF.js (`web/programme_direct/pdf.js`, commun avec la page de lecture).

Essai du 2026-12-28 dans Chromium 153, un PDF par hôte, accord donné d'avance : 17 lus sur 18, en 2 à 7 secondes, 4 647 passages retrouvés sur 4 835. Dans le contre-budget de Marine Le Pen, 152 passages sur 347 restent sans contour : ce sont des lignes de tableau écrites plusieurs fois. Un PDF de Mélenchon n'existe plus à son adresse (404) : le lecteur le dit. Le miroir avec un PDF est testé sur un dossier fabriqué, pas sur de vrais documents.

## Le miroir : deux vrais sites côte à côte

Demandé par Olivier le 2026-12-28 : « Second candidat, comparaison dans le panneau et couleurs de relation, en local. »

- **L'ouvrir** : le bouton « Miroir » en haut du panneau, ou les noms sous une fiche (« Même sujet, en miroir »). Le panneau propose d'abord les candidats dont une page parle du sujet qu'on lit, puis tous les autres, avec une recherche.
- **Les deux sites** se mettent côte à côte dans la même fenêtre (`chrome.tabs.createSplit`, Chrome 155 et suivants, et Edge). Dans un navigateur plus ancien, ce sont deux fenêtres. Chaque site porte sa lettre, A ou B, au bord droit.
- **Le panneau compare** les deux passages, avec les blocs de la page de lecture : questions et réponses, extraits, axes, et les mots quand il manque quelque chose. « A » et « B » ouvrent la fiche entière de chacun.
- **Les couleurs de relation** ne sont que dans B, toujours avec un signe, et en mots dans le panneau. En haut, le nombre de propositions par relation : un clic va à la suivante.
- **Le passage lu reste en place** quand le panneau ou le miroir s’ouvre ou se ferme. La page change alors de largeur et son texte de hauteur ; sans rien faire, le navigateur laissait le passage loin au-dessus ou au-dessous (2 000 pixels sur la page de Villepin). Un geste du visiteur arrête la correction. Même règle dans le lecteur de PDF.
- **Chacun suit l’autre** : une proposition choisie dans A amène B sur le même sujet, et l’inverse. Une page de site ne parle souvent que de quelques sujets : si celle de A n’a pas le sujet choisi dans B, A va à la page du même site qui en parle (et l’inverse), une fois par choix. Si c’est dans un PDF ou sur un autre site, le panneau propose un bouton. Mesuré : sur les sites, le sujet choisi est dans la page ouverte en face pour 12 % des propositions, et dans une autre page ou un PDF du même candidat pour 68 %. « Suivre le sujet » coupe ce lien ; ⇄ inverse les côtés, à l’écran aussi : les deux onglets de la vue partagée (ou les deux fenêtres) échangent leur place ; le nom de A et celui de B ouvrent chacun la liste des programmes, ceux du sujet choisi en face d’abord. Sans miroir, le nom du candidat ouvre la même liste.

Citation (décision du 2026-12-28, extension seulement) : quand le passage est entouré en entier dans la page, la fiche ne le recopie pas ; une ligne y ramène et « Voir la citation » la garde dans un repli. Elle reste écrite, avec la raison, si le passage n’est pas retrouvé en entier ou si la fiche cite un autre passage (4 % des propositions). `extraitDetail` est enveloppé dans `panneau.js` ; `fiche.js` et la carte ne changent pas.

- **Le quitter** : ×, ou fermer un des deux onglets, ou défaire la vue partagée du navigateur. × ne ferme que l'onglet que l'Atlas a ouvert, et seulement s'il montre encore une page annotée. Aller voir un autre onglet suspend le miroir ; il reprend au retour.

Essais sur les vrais sites : Villepin face à Branco puis Mélenchon (Chrome 159, Edge 159, Chromium 153), Dupont-Aignan face à Mélenchon (Chrome 159). Dans une fenêtre de 1 900 pixels, chaque site a environ 735 pixels.

Limites du miroir :

- Il faut un écran large. Plus étroit, les sites passent à leur version de téléphone.
- Les demandes de cookies des deux sites restent à l'écran tant qu'on n'y répond pas. L'extension n'y répond jamais.
- Toutes les paires de sites n'ont pas été essayées.

## À décider avant toute diffusion

- Le droit : les citations, les captures du magasin et le fait d'ajouter des contours au site d'un candidat sont à relire avec une personne compétente. Ce n'est pas un avis juridique.
- Le nom, la fiche de présentation et le compte de publication (Chrome Web Store).
- L'adresse publique de l'Atlas dans les liens, et un export publié de la même date.

## Pour le code

[extension_2027.py](../../extension_2027.py) assemble ; `web/extension/` a ce qui lui est propre : `porte.js` (dans la page du site), `fond.js`, `panneau.js`, `pages.*`. La comparaison est `web/constellation/programme_miroir.js`, le même fichier que pour la page de lecture : une règle ou un mot se change là, pour les deux. Le panneau natif appartient à sa fenêtre (panneau.html), mais les contextes de lecture appartiennent à chaque onglet ou paire A/B. Un autre onglet garde ses propres choix ; en miroir, seuls les deux onglets de sa paire sont commandés. Les deux modes n’utilisent jamais le « dernier onglet actif » pour changer un document. Les contours viennent de `web/programme_direct/agent.js`, commun avec le relais : `CHEZ_LUI` y marque l'extension, où rien du site n'est coupé. Une nouvelle interception dans `agent.js` doit donc être réservée au relais (`!LUI`). Tests : `tests/test_extension_2027.py` (31, dont 13 dans un vrai navigateur, sur un site fabriqué).
