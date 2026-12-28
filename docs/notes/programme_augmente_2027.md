# Lire un programme avec ses propositions en contour (V4, dans le site)

État au 2026-12-27 : codé et testé sur la branche `programme-augmente`, aperçu local seulement. Rien n'est fusionné, poussé ni publié. La rubrique est **fermée par défaut**.

## Voir l'aperçu

```powershell
# depuis le dossier D:\Temp\presid\boussole civique\.claude\worktrees\programme-augmente
python programmes_2027.py generer --sources "D:\Temp\presid\boussole civique"
python serveur_constellation_2027.py --port 8031 --sans-contributions --programmes --recherche-de "D:\Temp\presid\boussole civique"
```

- Une lecture simple : <http://127.0.0.1:8031/programme/dupont-aignan-5091a9?proposition=m-dupont-aignan-0432>
- La liste des sept documents : <http://127.0.0.1:8031/programme/>
- Depuis la carte : ouvrir une proposition d'un de ces documents, puis cliquer sur le titre de sa source.

L'export (`donnees/donnees_interface_2027.json`) doit être dans la copie de travail ; il y a été copié depuis le dossier principal, qui n'est que lu.

## Ce que fait la page

| Demande | Réponse |
|---|---|
| Accès | Fiche d'une proposition (carte) : le titre de la source ouvre le passage annoté, « Document d'origine » reste à côté ; si le passage n'est annoté que dans un autre document, le titre garde l'adresse d'origine et « Lire dans le document » s'ajoute ; « Dans le document » sur les pages candidats, thèmes et sujets, « Lire un document annoté » dans la fiche d'un candidat. Jamais en noms masqués |
| Lecture | Un contour par proposition, au plus près des lignes. Survol : aperçu. Clic : gardé. Échap : relâché. Flèches et Entrée au clavier |
| Fiche | Celle de la carte : même code (`propDetail`), mêmes styles, mêmes données. Au-dessus, la position dans le document ; dessous, ce que le document ajoute (passage redit, contour partiel, mêmes mots, même sujet en miroir) |
| Fiche en miroir | Les deux candidats dans le même panneau : relation, question et deux réponses, deux extraits, deux repères sur chaque axe. « A » et « B » ouvrent la fiche entière de l'un ou de l'autre |
| Signature | Une petite étoile creuse, celle du logo, au coin du contour qu'on lit. Elle le trace en moins d'une seconde quand on le garde. À la première ouverture d'un document, les contours à l'écran s'écrivent une fois. Le bas du document dit « Contours ajoutés par l'Atlas ». Rien ne bouge en mouvement réduit |
| Miroir | Même page, bouton « Miroir ». Choisir dans un document mène l’autre au même sujet, dans les deux sens ; s’il n’en dit rien, B se vide et A reste où il est, et c’est dit ; chaque document garde son zoom et sa présentation |
| Relations | Mots, signes et règles de `web/constellation/reponses.js`, chargé tel quel. Vert `=`, rouge `≠`, ocre `·`, bleu `≈` (catégorie descriptive), violet `±` (résultat différent selon la question), gris `?`, filet pâle et continu (non comparable, ou sans question) |
| Absences | « Pas dans ce document », avec le nombre de propositions dans les autres textes lus ; ou « aucune non plus ailleurs », sans en déduire une absence de position |
| Retour | Tout l'état est dans l'adresse. « ← Ma vue » rend la carte telle qu'elle était (axes, filtres, candidats, sujet) ; « Sur la carte » y ouvre la proposition lue ; le bouton précédent du navigateur remonte pas à pas |
| Téléphone | Un document à la fois (A ou B), fiche en feuille au bas de l'écran, texte d'abord et page d'origine à un toucher |

## Résultats

- Sept documents, 382 propositions publiées : **382 situées**, aucune approchée. Le prototype V3 en avait 363.
- Exemples de référence confirmés : 0432 et 1098, catégorie opposée ; 0411 et 0886, autre catégorie ; 0281 et 0050, même catégorie ; prix de l'électricité, sans question commune.
- Pages web : les 236 contours reposent sur des mots visibles à l'écran, contrôlés un par un dans le navigateur.
- Une proposition sur plusieurs pages : aucune dans les sept documents. Vérifié sur un cas fabriqué et sur le programme d'Attal (66 pages, 177 propositions sur 177 situées, `m-attal-0178` aux pages 37 et 38), sans l'ajouter à la liste.
- Deux générations donnent les mêmes 69 fichiers (`programmes_2027.py controler`).
- Rubrique fermée : les 632 pages fixes du site sont identiques à celles du commit de départ.

Captures (ignorées par git, elles montrent des documents de tiers) : `runs/programme_augmente_2026-12-27/`.

## Comment une place est trouvée

Le texte collecté et les lettres du PDF sont comparés sans les espaces. S'ils sont identiques, la place notée dans la base donne les lettres exactes. Sinon, la citation n'est placée que si elle figure une seule fois. Une page web est relue par le même lecteur que la collecte, qui retient d'où vient chaque mot.

Quand la place n'est pas sûre, il n'y a pas de contour et la fiche en donne la raison : page lue sur image, passage caché, page tournée, titre d'onglet, citation introuvable. « Contour partiel » est dit à part. Si la citation change dans l'export après la génération, son contour disparaît et la fiche le signale.

## Fichiers

- [programmes_2027.py](../../programmes_2027.py) : prépare tout, hors ligne (`plan`, `generer`, `controler`, `ressources`, `ajouter`). Demande pdfplumber, pypdfium2 et Pillow.
- [programmes_site_2027.py](../../programmes_site_2027.py) : routes `/programme/…`, bibliothèque standard seule.
- `web/constellation/programme.js`, `programme_formes.js`, `programme.css` : la page. `programme_miroir.js` : la comparaison de deux passages, commune avec l'extension de navigateur. `programme_liens.js` : les liens depuis la carte.
- `donnees/programmes_2027.json` : la liste versionnée (adresse, empreinte, date ; aucun texte).
- `donnees/programmes/` : ce qui est généré (11,4 Mo), ignoré par git.
- Tests : `tests/test_programmes_2027.py` (31) et `tests/test_programme_interface_2027.py` (24, dans un navigateur), sur un petit dossier fabriqué.

La base, la notation et le schéma de l'export ne changent pas. Un nouveau module est importé par le serveur : il est dans la liste du paquet et dans celle de l'installateur.

## Sécurité

- `--programmes` est refusé avec `--proxy` et `--reseau`, et la rubrique ne répond qu'à `localhost` et `127.0.0.1`.
- Le serveur ne sert que les fichiers de l'index et n'ouvre jamais un lien.
- La page archivée est réécrite avec une liste fermée de balises, sans lien ni script, puis montrée dans un cadre `sandbox` sans script, sous une politique qui interdit tout chargement.
- Tests : injections HTML et CSS, adresses détournées, chemins remontants, hôte étranger, connexions sortantes.

## Limites

- **Pages web incomplètes.** À la collecte, aucune feuille de style externe des cinq pages n'a été archivée. Le texte restitué est donc montré d'abord, et « Page (partielle) » reste à côté, avec ce qui manque. `programmes_2027.py ressources` liste les fichiers absents, sans les télécharger.
- **Villepin** : ses trois feuilles de style et ses deux logos ont été archivés le 27 décembre, avec l'accord d'Olivier. Le corps de la page est fidèle. L'en-tête ne l'est pas : ses styles sont fabriqués par un script tiers (Tailwind), que l'aperçu n'exécute pas. Polices et icônes d'origine absentes. Les styles datent du 27 décembre, la page du 21 novembre.
- **PDF sans texte.** Une page lue par OCR n'aura pas de contour sur l'image, seulement dans le texte. Aucun OCR n'a été lancé.
- **Page d'Attal remplacée depuis** : l'aperçu montre la version du 14 décembre et le dit.
- **Cas mixte et catégorie descriptive** : absents des sept documents, vérifiés sur des données fabriquées.
- Essayé dans Chromium seulement. Restent Firefox, Safari, un vrai téléphone et un lecteur d'écran.
- Les relations viennent du classement automatique, comme sur le reste du site : elles ne sont pas relues.

## Étendre par étapes

1. Relire l'aperçu avec quelques personnes, sur ordinateur et téléphone.
2. Décider des droits et des ressources manquantes ([note](programme_augmente_droits_2027.md)).
3. Ajouter les PDF principaux, un par candidat : `programmes_2027.py ajouter EMPREINTE`, puis `generer`, et lire le bilan. Compter environ 0,65 Mo par page (deux tailles d'image). *Fait pour tous les documents sur la branche `programme-direct` (`ajouter --tous`), voir [sa note](programme_direct_2027.md#tous-les-candidats).*
4. Ajouter les pages web une fois leurs styles archivés à la collecte, pour ne plus les perdre.
5. Brancher `generer` à la fin de la mise à jour des programmes, en gratuit.
6. Publier seulement les documents dont `publication` a été décidé, avec un contrôle dans le paquet. Ce contrôle n'est pas écrit : aujourd'hui, aucun document ne peut partir.
