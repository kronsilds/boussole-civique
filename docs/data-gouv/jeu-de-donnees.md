# Fiche 1 · Jeu de données

## Titre

Propositions des candidats à l’élection présidentielle française de 2027 — Atlas des programmes

## Description à copier

Quelles mesures les candidats proposent-ils sur le logement, le pouvoir d’achat ou l’énergie ? Ce jeu de données rassemble les propositions recensées par l’Atlas des programmes dans les textes de campagne et prises de position publiques des candidats à l’élection présidentielle française de 2027.

Chaque ligne décrit une proposition publiée dans l’Atlas. Elle indique le candidat, son mouvement, le statut de sa candidature, le thème, le sujet lorsqu’il est identifié, un titre et un résumé. Elle fournit aussi la référence du document, son adresse et sa page lorsqu’elles sont connues, ainsi qu’un lien vers la fiche où consulter l’extrait d’origine.

Le champ `role` distingue les propositions principales des répétitions, des parties d’une mesure plus large et des passages sans mesure précise. Seules les lignes `principale` entrent dans les chiffres de l’Atlas. Pour compter ou comparer, filtrer sur cette valeur. Le champ `compte_avec` donne la proposition principale d’une ligne rattachée.

Les candidatures retirées restent accessibles pour les recherches historiques. Pour étudier les seules candidatures en lice, filtrer la colonne `statut_candidature` sur `declare`. Le corpus évolue avec les publications disponibles. Il ne constitue pas la liste officielle des candidats. La quantité de documents et le niveau de détail des textes varient d’une candidature à l’autre.

Certains documents sont antérieurs à la campagne ou sans date. Avant d’attribuer une mesure au programme de 2027, vérifier la citation dans son contexte et rechercher une prise de position récente.

Des modèles d’intelligence artificielle extraient, résument et classent les mesures. Les huit axes décrivent l’orientation de chaque proposition selon un questionnaire commun. Une valeur manquante indique que la note est inconnue ou sans objet. Les notes peuvent évoluer après réexamen.

Le champ `etat_publication` distingue les propositions publiées avant relecture, celles en révision, celles que la dernière extraction n’a pas reprises et les fiches sans badge. Une fiche en révision peut conserver la version précédente. Seul le champ `date_validation_humaine` atteste une validation humaine enregistrée pour la version publiée. Une nouvelle analyse automatique ne remplit pas ce champ.

Les fichiers CSV et JSON correspondent au même instantané. Pour reproduire une analyse, conserver le fichier, sa version et sa date de génération. Le dictionnaire précise le sens des champs et les bornes des axes. Le manifeste permet de contrôler les fichiers par leurs empreintes SHA-256.

Les données produites par l’Atlas sont diffusées sous Licence Ouverte 2.0. Merci de mentionner « Atlas des programmes, atlasdesprogrammes.fr » et la date de mise à jour du corpus. Les extraits originaux restent consultables sur le site et relèvent des droits de leurs auteurs.

[Méthode](https://atlasdesprogrammes.fr/#methode) · [Sources](https://atlasdesprogrammes.fr/#sources) · [Journal](https://atlasdesprogrammes.fr/#journal) · [État du corpus](https://atlasdesprogrammes.fr/presse)

Contact et corrections — contact@atlasdesprogrammes.fr

## Champs du formulaire

| Champ | Valeur proposée |
|---|---|
| Producteur | Compte personnel de l’éditeur de l’Atlas des programmes |
| Licence | Licence Ouverte / Open Licence version 2.0 |
| Couverture spatiale | France, échelle nationale |
| Fréquence | Irrégulière, à chaque publication du corpus |
| Langue | Français |
| Mots-clés | presidentielle-2027, elections, programmes-electoraux, propositions, candidats, politique, france |
| Couverture temporelle | Reprendre les bornes des sources datées dans le manifeste, champs `premiere_date_source` et `derniere_date_source`. Préciser que la datation est partielle lorsque `sans_date_source` est positif. |

## Ressources distantes à enregistrer après mise en ligne

| Titre | Format | Description | Adresse |
|---|---|---|---|
| Propositions par candidat et par thème | CSV | Une ligne par fiche, avec son rôle, UTF-8 avec BOM, séparateur point-virgule. | [CSV](https://atlasdesprogrammes.fr/presse/atlas-2027.csv) |
| Propositions et métadonnées | JSON | Les mêmes lignes, avec définitions, valeurs nulles et compteurs de la version. | [JSON](https://atlasdesprogrammes.fr/presse/atlas-2027.json) |
| Dictionnaire des champs et précautions d’emploi | TXT | Documentation des statuts, axes, sources et conditions de réutilisation. | [Guide](https://atlasdesprogrammes.fr/presse/LISEZ-MOI.txt) |
| Manifeste de la version | JSON | Date, effectifs, tailles et empreintes des fichiers. Les visuels sont distincts des données sous licence ouverte. | [Manifeste](https://atlasdesprogrammes.fr/presse/manifest.json) |
