# Extension de navigateur : l'Atlas sur le vrai site des candidats (essai local)

2026-12-28, branche `extension-navigateur`. Demandé par Olivier : « Prépare l'extension. Essai local sur deux ou trois vrais sites ; rien n'est publié ni mis sur le VPS. »

## Pourquoi une extension

Douze des dix-neuf sites demandent aux navigateurs de ne pas être montrés dans une autre page. Un relais sur notre serveur passerait outre ([droits](programme_augmente_droits_2027.md)). Avec l'extension, la personne est **sur le site du candidat**, à sa vraie adresse, dans son propre navigateur. Aucune page n'est recopiée, aucune consigne du site n'est contournée, et notre serveur ne sert rien.

## Ce qu'on voit

- Sur une page connue, chaque proposition relevée est entourée, avec les mêmes contours arrondis que sur la page de lecture.
- Un clic dans le texte entouré ouvre la fiche de la carte dans le panneau latéral du navigateur. Le site se met à la largeur restante ; rien n'est posé dessus.
- Le panneau a la liste des propositions de la page, « ‹ 4 / 31 › » et un bouton pour couper les contours.
- Une étiquette « ☆ 31 », au bord droit, ouvre le panneau quand il est fermé.
- Le bouton de l'extension, dans la barre du navigateur, liste les pages annotées par candidat.

## L'essayer

1. Fabriquer l'extension (gratuit, hors ligne) : `python extension_2027.py assembler`. Elle est écrite dans `runs/extension_atlas/` (ignoré par git).
2. Dans Chrome ou Edge, ouvrir `chrome://extensions` et activer le « Mode développeur ».
3. « Charger l'extension non empaquetée », puis choisir le dossier `runs/extension_atlas`.
4. Ouvrir une page, par exemple <https://lafrancehumaniste.fr/programme/economie.html>.

Les liens de la fiche ouvrent l'Atlas de ce PC (`http://127.0.0.1:8032`) ; `--atlas https://…` en choisit un autre. `--sites a,b` choisit les sites parmi ceux du relais. `plan` compte sans rien écrire.

## Essai sur trois vrais sites

| Site | Consigne d'affichage | Pages connues | Page essayée | Propositions entourées |
| --- | --- | --- | --- | --- |
| lafrancehumaniste.fr | aucune | 43 | Projet économique | 31 |
| melenchon2027.fr | `SAMEORIGIN` | 30 | Bifurcation écologique, chapitre 3 | 101 |
| attalpresident.fr | `DENY` | 234 | Refonder l'école | 28 sur 29 |

Aucune erreur dans la page, ni sur ces sites ni dans le panneau. Sur attalpresident.fr, qui change de page sans la recharger, les contours et le panneau suivent ; sur une page inconnue, ils disparaissent.

## Ce qu'elle garantit

- **Elle n'envoie rien.** Tout est dans son dossier. Son script n'a aucun appel à un serveur, et la politique de sécurité du panneau l'interdit au navigateur.
- **Une seule permission**, le panneau latéral, et elle n'agit que sur les sites de sa liste. Le navigateur annonce quand même qu'elle peut lire et modifier ces trois sites : c'est vrai, il faut ça pour entourer le texte.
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

## À décider avant toute diffusion

- Le droit : les 90 caractères autour des citations et le fait d'ajouter des contours au site d'un candidat sont à relire avec une personne compétente. Ce n'est pas un avis juridique.
- Le nom, la fiche de présentation et le compte de publication (Chrome Web Store).
- L'adresse publique de l'Atlas dans les liens, et un export publié de la même date.

## Pour le code

[extension_2027.py](../../extension_2027.py) assemble ; `web/extension/` a ce qui lui est propre : `porte.js` (dans la page du site), `fond.js`, `panneau.js`, `pages.*`. Les contours viennent de `web/programme_direct/agent.js`, commun avec le relais : `CHEZ_LUI` y marque l'extension, où rien du site n'est coupé. Une nouvelle interception dans `agent.js` doit donc être réservée au relais (`!LUI`). Tests : `tests/test_extension_2027.py` (12, dont 5 dans un vrai navigateur, sur un site fabriqué).
