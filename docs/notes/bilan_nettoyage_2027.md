# Nettoyage des textes de lecture · 20 décembre 2026

[Comparer les 518 citations](citations_nettoyees_2027.html) · [Journal JSON](citations_nettoyees_2027.json) · [Règles](../../texte_lecture_2027.py) · [Graphies retenues](../../donnees/graphies_lecture_2027.txt)

## Deuxième passe sur la pagination

[Voir les 743 changements de pagination](pagination_2027.html). Cette passe corrige une citation et 742 contextes (716 avant, 26 après). Sur 11 fiches, le fragment supprimé ne contenait que le bandeau. Sur la fiche `m-tondelier-2355`, le numéro 30 se trouve au pied de la page, vérifié visuellement sur le PDF. La phrase commence page 29. Il n’y a pas de quantité annoncée pour les points d’eau.

Les chiffres isolés ne sont retirés que si le début ou la fin du texte concorde avec un bord de page indexé (empreinte sur 40 caractères, folios correspondant au numéro physique et récurrents dans le document). Des règles spécifiques couvrent les bandeaux connus et les doubles en-têtes des cahiers thématiques. Les repères ne couvrent pas les numérotations décalées, toutes les fenêtres tronquées ni les nouveaux documents. Après ajout de PDF, reconstruire l’index depuis la racine contenant les textes avec `python -B pagination_2027.py`, contrôler l’évolution, puis actualiser l’export. Les autres pages n’ont pas toutes été vérifiées visuellement.

Les deux passes réunies modifient la présentation de 2 099 fiches, dont 519 citations. Les résultats et les caches A12 restent historiques. Le correctif Q2 v8 de la première passe a depuis été intégré dans le commit local `1cf4644`.

## Première passe sur les 14 840 fiches de l’export local

1 493 fiches ont changé de présentation. Les catégories se recoupent.

| Champ | Fiches modifiées |
|---|---:|
| Citation | 518 |
| Environnement immédiat de la citation | 1 114 |
| Cadre de la proposition | 117 |
| Au moins un des deux champs de contexte | 1 163 |
| Résumé | 1 |
| Titre | 0 |

Sur les 390 citations repérées par un tiret suivi d’un espace entre deux lettres, 388 ne présentent plus ce motif. Sur les deux autres, le tiret encadre une énumération dans `m-glucksmann-0271` ou marque le préfixe suspendu dans « éco- et de socio-conditionnalités » dans `m-attal-0784`. Ces signes sont conservés. Le total de 518 inclut aussi les ligatures typographiques et les traits d’union invisibles.

Les raccords utilisent une liste fixe de graphies établies à partir du corpus et complétée après examen de cas particuliers. Les mots inconnus restent en l’état. Le nettoyage ne tente pas de reconstituer des mots manquants ou des phrases interrompues par un en-tête de page. Les textes OCR très dégradés nécessitent encore un contrôle. Les 518 citations n’ont pas toutes fait l’objet d’une relecture humaine.

## Circulation des textes

La branche principale prépare une copie de lecture pour l’extraction, le rapprochement, le lexique, les questionnaires, les arbitrages, les essais, les sujets, la recherche et la relecture. Le repérage et la vérification des preuves se font dans le texte source. Les requêtes se construisent après la consultation des caches. Les anciennes lectures demeurent réutilisables et ne prouvent pas que le modèle a reçu le texte corrigé. Une comparaison expérimentale devra isoler les deux versions dans des caches distincts.

L’export local garde les anciennes valeurs des champs modifiés dans `original`. Le code vérifie que la présentation correspond exactement au nettoyage de cet original avant de réutiliser son empreinte. Les 1 497 codes sont inchangés. Parmi les 199 fiches toujours en attente, cinq citations ont été nettoyées. Les deux versions historiques du pilote passent leurs contrôles. Aucune publication.

## Effet simulé sur les lots de relecture archivés

| Lot | Citations modifiées | Passages modifiés |
|---|---:|---:|
| Tirage au hasard, 120 fiches | 3 | 27 |
| Étalons A12, 36 fiches | 1 | 9 |
| Coûts, 48 fiches | 1 | 10 |

Les formulaires déjà produits et leurs résultats restent intacts. Sur les 120 fiches, trois fragments de contexte demeurent à examiner, dont « trans- » suivi d’un en-tête de page. Les lots A12 et coûts ne présentent plus de coupure détectée après simulation.

## Reproduction et intégrité

Depuis la racine, `python -B bilan_nettoyage_2027.py` contrôle les chiffres sans écrire. L’option `--appliquer` actualise uniquement l’export local après vérification des réponses. L’option `--journal chemin.json` écrit un nouveau journal. Aucune clé d’API requise.

528 tests réussis, puis 56 tests de relecture relancés après les derniers ajustements. Les deux contrôles du pilote passent. L’empreinte des 3 032 fichiers contrôlés (base, manifeste, textes, extractions et caches JSON de travail) a été retrouvée à l’identique en prenant les 4 242 premières entrées du cache A12 présentes lors de l’instantané. Ce cache a reçu des ajouts concurrents pendant le contrôle.

L’essai A12 de Claude s’exécute dans un arbre de travail distinct. Pour laisser le protocole de cet essai stable, l’[adaptation des lecteurs Q2 v8 et A12](nettoyage_q2_v8.patch) a été testée sur une copie isolée de cette branche (neuf tests réussis). Elle n’a pas été appliquée à l’arbre de travail de Claude. Aucune mesure de l’effet sur la justesse des modèles n’a été effectuée.
