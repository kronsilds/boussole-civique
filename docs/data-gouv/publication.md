# Préparer la publication sur data.gouv.fr

Ces fiches sont des brouillons. Leurs liens de téléchargement supposent la mise en ligne de la page presse. La description de chaque fiche est autonome. Les rubriques consacrées aux champs et aux ressources servent à remplir le formulaire.

## Avant la relecture complète

- Conserver le ZIP daté avec le corpus initial pour pouvoir comparer les versions. Ce dossier de travail inclut les brouillons, à garder en interne.
- Laisser les chiffres et les états de relecture dans les fichiers et sur la page presse. Les descriptions data.gouv.fr restent valables lorsque les effectifs évoluent.
- Vérifier le choix du compte de publication, le nom qui sera visible et le crédit. Le site indique une édition à titre personnel.
- La Licence Ouverte 2.0 concerne les données de l’Atlas. Vérifier les conditions de diffusion des captures et de la vidéo séparément avant la publication.

## Après la relecture et avant le premier dépôt

1. Régénérer le corpus public selon la procédure habituelle, puis lancer `python3.14 -X utf8 -B presse_2027.py` depuis la racine du projet. Conserver les deux archives datées.
2. Comparer les fichiers sur la colonne `id`. Examiner les ajouts, suppressions, changements de résumé, notes et badges. Écarter `version` et `genere_le` de la comparaison des valeurs. Contrôler plusieurs citations dans les documents d’origine et vérifier les fiches en révision.
3. Vérifier dans le manifeste les validations humaines datées, les retraits et les sources sans URL. Une relecture par modèle peut modifier toutes les notes sans ajouter de date de validation humaine. Ne présenter la couverture comme intégrale que si elle est établie sur les versions publiées.
4. Si l’interface ou ses résultats changent, refaire les captures et la vidéo avec `captures_presse_2027.py` ([mise en ligne](../mise_en_ligne_2027.md#presse-et-données-ouvertes)), qui met aussi à jour leurs dates, puis relire les légendes de `web/presse_2027.html` et regarder la vidéo. Relancer le générateur. L’aperçu local s’ouvre dans `diffusion-atlas/apercu.html`.
5. Après la publication du site, ouvrir la [page presse](https://atlasdesprogrammes.fr/presse) sans connexion, télécharger les quatre ressources et contrôler leur version. La date de génération du corpus peut différer de la date de dépôt.
6. [Publier le jeu de données](https://guides.data.gouv.fr/jeux-de-donnees) avec ses quatre ressources distantes. Utiliser les liens publics directs du tableau. Conserver l’adresse de la fiche créée et vérifier que les ressources sont lisibles sur la plateforme.
7. Depuis cette fiche, [déclarer la réutilisation](https://guides.data.gouv.fr/reutilisations/publier-une-reutilisation) avec une capture de l’interface et le lien vers la carte. Vérifier que le jeu associé est bien celui de l’Atlas.

## Mises à jour suivantes

Le paquet de déploiement reconstruit les fichiers et la page à partir du même export. Les URL restent stables. Après un changement important, vérifier l’actualisation des ressources sur data.gouv.fr, mettre à jour les métadonnées qui ont changé et décrire la révision dans le journal du projet. Conserver la fiche existante pour préserver les liens.
