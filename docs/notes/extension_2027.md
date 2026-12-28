# Extension de navigateur : l'Atlas sur le vrai site des candidats (essai local)

2026-12-28, branche `extension-navigateur`. Demandé par Olivier : « Prépare l'extension. Essai local sur deux ou trois vrais sites ; rien n'est publié ni mis sur le VPS. »

## Pourquoi une extension

Douze des dix-neuf sites demandent aux navigateurs de ne pas être montrés dans une autre page. Un relais sur notre serveur passerait outre ([droits](programme_augmente_droits_2027.md)). Avec l'extension, la personne est **sur le site du candidat**, à sa vraie adresse, dans son propre navigateur. Aucune page n'est recopiée, aucune consigne du site n'est contournée, et notre serveur ne sert rien.

## Ce qu'on voit

- Sur une page connue, chaque proposition relevée est entourée, avec les mêmes contours arrondis que sur la page de lecture.
- Un clic dans le texte entouré ouvre la fiche de la carte dans le panneau latéral du navigateur. Le site se met à la largeur restante ; rien n'est posé dessus.
- Le panneau a la liste des propositions de la page, « ‹ 4 / 31 › » et un bouton pour couper les contours.
- Une étiquette « ☆ 31 », au bord droit, ouvre le panneau quand il est fermé.
- Le bouton de l'extension, dans la barre du navigateur, liste les pages annotées des 22 candidats. Un programme en PDF y a un lien vers la page de lecture de l'Atlas.
- Sur un fond sombre (Zemmour, Branco), les contours prennent les couleurs du thème sombre.

## L'essayer

1. Fabriquer l'extension (gratuit, hors ligne) : `python extension_2027.py assembler`. Elle est écrite dans `runs/extension_atlas/` (ignoré par git).
2. Dans Chrome ou Edge, ouvrir `chrome://extensions` et activer le « Mode développeur ».
3. « Charger l'extension non empaquetée », puis choisir le dossier `runs/extension_atlas`.
4. Ouvrir une page, par exemple <https://lafrancehumaniste.fr/programme/economie.html>.

Les liens de la fiche ouvrent l'Atlas de ce PC (`http://127.0.0.1:8032`) ; `--atlas https://…` en choisit un autre. `--sites a,b` n'en garde que quelques-uns. `plan` compte sans rien écrire, et signale un site de candidat absent de la liste.

## Essai sur les vrais sites

Étendue à tous les candidats le 2026-12-28, à la demande d'Olivier : 19 sites, 380 pages, 17 candidats. Cazeneuve, Egger, Philippot, Roussel et Tondelier n'ont que des PDF : ils sont dans la liste, avec un lien vers l'Atlas. Une page par site, la plus fournie, ouverte une fois ou deux :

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

## Ce qu'elle garantit

- **Elle n'envoie rien.** Tout est dans son dossier. Son script n'a aucun appel à un serveur, et la politique de sécurité du panneau l'interdit au navigateur.
- **Une seule permission**, le panneau latéral, et elle n'agit que sur les sites de sa liste. Le navigateur annonce quand même qu'elle peut lire et modifier ces sites : c'est vrai, il faut ça pour entourer le texte.
- **Le site garde tout** : liens, formulaires, scripts, demandes de cookies, sélection du texte. Elle ajoute deux éléments à la page, dans des arbres fermés, et ne change ni les mots ni les balises.
- **Aucun document de candidat dans le dossier** : les citations déjà publiées, et au plus 90 caractères de chaque côté pour les situer.
- **La fiche et les contours sont ceux de l'Atlas**, copiés tels quels à l'assemblage ; un test le vérifie.
- Une citation introuvable ou répétée n'a pas de contour, et le panneau dit pourquoi.

## Limites

- Chrome et Edge sur ordinateur. Firefox demande un autre panneau, pas essayé. Sur iPhone, il faudrait passer par une application.
- Les PDF s'ouvrent dans le lecteur du navigateur, où une extension ne dessine pas : la page de lecture de l'Atlas reste la seule façon de les annoter.
- Les données datent de l'assemblage. Une extension publiée devrait être mise à jour à chaque nouvel export, ou aller les chercher, ce qu'elle ne fait pas aujourd'hui.
- Un site peut remarquer que deux éléments ont été ajoutés à sa page.
- Pour aller à un passage rangé dans un volet fermé du site, elle ouvre ce volet, comme le ferait un clic.
- Peu de monde installera une extension : elle complète le site, elle ne le remplace pas.

## Un mode miroir ? Oui, essayé mais pas construit

Depuis Chrome 155, une extension peut mettre deux onglets côte à côte dans la même fenêtre (`chrome.tabs.createSplit`). Essai jetable du 2026-12-28 dans Chrome 159, fenêtre de 1 900 pixels : le site de Villepin et celui d'Attal, 734 pixels chacun, et un seul panneau à droite qui commande les deux.

- **Le panneau doit être attaché à la fenêtre.** Attaché à un onglet, comme aujourd'hui, il disparaît quand on passe à l'autre site. Attaché à la fenêtre, il reste (essayé).
- **Avant Chrome 155**, deux fenêtres côte à côte font l'affaire (essayé avec Chromium 153).
- **Aucune permission de plus.**
- **À construire** : choisir le second candidat, la comparaison des deux dans le panneau (celle de la page de lecture, `comparer`), les couleurs et les signes de relation dans le second site (les contours savent déjà les dessiner), et la sortie du mode.
- **Limites** : il faut un écran large, et un candidat qui n'a que des PDF ne peut pas être en face sur son site.
- Edge n'a pas été essayé.

## À décider avant toute diffusion

- Le droit : les 90 caractères autour des citations et le fait d'ajouter des contours au site d'un candidat sont à relire avec une personne compétente. Ce n'est pas un avis juridique.
- Le nom, la fiche de présentation et le compte de publication (Chrome Web Store).
- L'adresse publique de l'Atlas dans les liens, et un export publié de la même date.

## Pour le code

[extension_2027.py](../../extension_2027.py) assemble ; `web/extension/` a ce qui lui est propre : `porte.js` (dans la page du site), `fond.js`, `panneau.js`, `pages.*`. Les contours viennent de `web/programme_direct/agent.js`, commun avec le relais : `CHEZ_LUI` y marque l'extension, où rien du site n'est coupé. Une nouvelle interception dans `agent.js` doit donc être réservée au relais (`!LUI`). Tests : `tests/test_extension_2027.py` (17, dont 6 dans un vrai navigateur, sur un site fabriqué).
