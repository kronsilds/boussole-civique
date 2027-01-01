# Publier l'extension : textes à copier et marche à suivre

2026-12-28. Tout est prêt sur ce PC, rien n'est déposé ni mis en ligne. Fonctionnement et limites : [extension_2027.md](extension_2027.md).

## Avant de déposer

1. **Les droits.** Faire relire par une personne compétente : les citations dans l'extension, les contours ajoutés au site d'un candidat, et les captures ci-dessous. Ce qui a été réduit : les mots autour d'une citation ne sont gardés que pour 545 passages sur 15 605, ceux qu'il faut départager ou qu'on ne retrouve pas tels quels, avec 44 lettres au plus de chaque côté.
2. **La page de confidentialité en ligne** : `/extension/confidentialite` est servie par le site dès la prochaine mise à jour du VPS. Les magasins vérifient que l'adresse répond.
3. **Refaire l'archive le jour du dépôt**, après toute mise à jour des données du site, dans la copie de travail `programme-direct` :

```powershell
python .\extension_2027.py publique
```

Elle télécharge l'export du site public (une demande, à notre site), écrit `runs/extension_atlas_publique/` et `runs/extension_atlas_publique-1.2.0-beta.zip`. Une nouvelle version déposée doit avoir un numéro plus grand : `VERSION` dans `extension_2027.py`.

Images prêtes dans `runs/extension_magasin/` (ignoré par git : on y voit des sites de tiers).

## Fiche à copier

**Nom** : Atlas des programmes 2027

**Description courte** (vient du manifeste) : Entoure, sur les sites des candidats à la présidentielle, les propositions relevées par l'Atlas. N'envoie rien de vos lectures.

**Description** :

> Lisez les programmes de la présidentielle de 2027 là où ils sont publiés : sur les sites des candidats.
>
> Sur une page connue, l'extension entoure les propositions relevées par l'Atlas des programmes. Un clic ouvre leur fiche à côté du site : résumé, citation exacte, sujet, place sur les axes et état de relecture.
>
> • 378 pages, sur les sites de 17 candidats. 
> • 79 programmes en PDF, demandés directement à ceux qui les publient, après votre accord.
> • Miroir : deux sites côte à côte, et ce que chacun dit sur le même sujet.
> • Une citation introuvable ou répétée n'est pas entourée, et le panneau dit pourquoi.
>
> Les résumés, les classements et les rapprochements sont faits par des modèles d'intelligence artificielle, en grande partie sans relecture humaine. Le texte du candidat fait foi.
>
> L'extension n'envoie rien sur vous et n'enregistre rien. Les données de l'Atlas sont rangées sur votre appareil et mises à jour en entier, les mêmes pour tout le monde ; leur date est écrite dans le panneau.
>
> L'Atlas est un projet indépendant, sans lien avec un candidat, un parti, un média ou une institution. Les sites des candidats n'y participent pas.

**Catégorie** : outils, ou actualités, selon la liste proposée. **Langue** : français. **Site** : https://atlasdesprogrammes.fr. **Contact** : contact@atlasdesprogrammes.fr

**Images** : `1-fiche.png`, `2-miroir.png`, `3-liste.png` (1 280 × 800), `vignette-440x280.png`, `logo-300.png` pour Edge. Une seule capture est obligatoire. `3-liste.png` ne montre aucun site : c'est la plus prudente. Les deux autres montrent les sites de Villepin et de Dupont-Aignan ; les mentions du premier permettent la reproduction avec la source, celles du second n'ont pas pu être lues.

## Questions sur les données

| Demande | Réponse |
|---|---|
| Fonction unique | Montrer, sur les sites des candidats à la présidentielle de 2027, les propositions relevées par l'Atlas des programmes et leur fiche. |
| `sidePanel` | Afficher la fiche à côté du site, sans rien poser sur la page. |
| Accès aux sites | Le script lit le texte de la page pour y retrouver des citations et dessiner un contour. Il n'agit que sur les 19 sites listés. Sur atlasdesprogrammes.fr, le script de routage ne traite que les liens vers un PDF du catalogue. Le site entier est nécessaire parce que plusieurs changent de page sans la recharger ; sur une page inconnue, il ne fait rien. |
| `alarms` | Vérifier toutes les six heures si l'Atlas a publié de nouvelles données. La demande ne dépend d'aucune page visitée. |
| Accès facultatif aux hôtes de PDF | Lire un programme publié en PDF, que la personne vient d'ouvrir, pour le montrer avec ses contours. Demandé à ce moment, hôte par hôte ; 18 hôtes, liste fermée. |
| Code distant | Non. Tout le code est dans l'archive, PDF.js compris (licence Apache 2.0). L'extension télécharge des données JSON de notre site (propositions et citations publiques), contrôlées et jamais exécutées. `wasm-unsafe-eval` sert à ses décodeurs d'images, présents dans l'archive. |
| Données collectées | Rien de ce que la personne lit ou fait n'est transmis à l'Atlas ni enregistré. La demande des données est la même pour tous. Un PDF ouvert est demandé à celui qui le publie. Le texte des pages est lu sur l'appareil : si le formulaire demande aussi les données traitées sur place, cocher « contenu de sites web » ; ne pas cocher « aucune donnée » dans ce cas. Lire la définition affichée le jour du dépôt. |
| Engagements (vente, autre usage, solvabilité) | Les trois peuvent être cochés : aucun de ces usages n'existe. |
| Politique de confidentialité | https://atlasdesprogrammes.fr/extension/confidentialite |

**Pour la personne qui examine** : Open https://lafrancehumaniste.fr/programme/economie.html. Outlined passages appear. Click one: the side panel shows its details. The toolbar button lists all supported pages. PDF programmes open in the extension's own viewer, which requests the file from its publisher after asking for permission. No account is needed and no user data is collected. Public Atlas data (JSON, never code) is refreshed every six hours from atlasdesprogrammes.fr; the request is identical for all users.

## Déposer

1. Créer le compte (Chrome : payant une fois, validation en deux étapes ; Edge : gratuit) avec une adresse propre à l'Atlas : celle de Chrome ne se change plus. Se déclarer professionnel ou non.
2. Déposer le zip, copier les textes, choisir « non répertorié » (« masqué » chez Edge), puis envoyer à l'examen.
3. Installer depuis le lien, essayer trois sites, puis passer en public.

Une nouvelle version du code ou un nouveau site repasse par l'examen. Les données seules, non : [extension_donnees_2027.md](extension_donnees_2027.md).
