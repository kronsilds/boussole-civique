# 33. Publication Q3, interface et extension, chantier Q4 (2027-01-01)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 32](32_2026-12-28_grille_q3.md)

## Q3 et nouvelles interfaces : publiées

- 13 h 23 : publication après validation d’Olivier, intégration Astra `b5d44e7` et données Q3. Audit de 635 URL (candidats, thèmes, sujets, presse et autres) : toutes répondent correctement. Les trois axes de revenus sont expérimentaux, et non une estimation du revenu par décile. 11 validations reprises. Données ouvertes schema 3 : 15 547 entrées dont 14 068 propositions comptées ; signalement e-0001 corrigé.
- 13 h 56 : données ouvertes enrichies des trois axes et précisions des limites. Le taux historique Q2 (55 %) ne décrit pas Q3 ; retiré des espaces actuels à 14 h 03, conservé dans l’historique.
- 19 h 19 : recherche « Sens » complétée (15 547 vecteurs valides, 7 520 liens sémantiques), données de l’extension alignées sur Q3.
- 21 h 17 : suite Astra `bf85d66`, 9 fichiers de production et 98 tests passés, interface testée à 1 440 et 390 px. Site et ressources vérifiés en HTTPS après publication, données et fichier ZIP inchangés. [Notes d’intégration](../notes/integration_astra_q3_2027-01-01.md).

- Contrôles de préparation Q3 conservés : 732 règles pour les professionnels sans note (effet maximum 6,3 points) ; 9/10 résultats de proximité sur la requête de recherche inédite ; 236 citations complètes sur 408 retrouvées, 172 restent à vérifier ; 74 propositions à classer restent hors carte. Les onze fiches validées comprennent dix changements de notes, dont la fiche Philippe (Société 66 → 41). Règle des deux lecteurs sur Société, exception humaine et limites du choix du trio expliquées dans Méthode et Coulisses. [Journal Q3](32_2026-12-28_grille_q3.md) · [Rapport](../notes/q3_intermediaire_2027.md).

## Extension : bêta et préparation des stores

- Chrome/Edge 1.2.1 : PDF dirigés vers le lecteur, sessions indépendantes par onglet, miroir A/B et panneau conservé lors du focus. 64 tests passés. Bêta publique : https://atlasdesprogrammes.fr/extension/beta/atlas-extension-1.2.1.zip. Lot distant version `2027-01-01-b1cb0fe360ee` : 459 documents, 14 835 mesures ancrées, 712 sans ancrage ; ne pas inventer de contours.
- 1.2.2 : consentement explicite et local avant l’analyse, réversible ; dossiers Chrome Web Store et Edge Add-ons préparés, 66 tests passés. Notice FR/EN publiée. Pas de dépôt dans les stores. Les ZIP 1.2.3 incluent maintenant la suite Astra du soir, la liste des candidats alternatifs dans le miroir, les résumés, les liens identifiés et la preuve non redondante ; 68 tests Chromium et contrôle additionnel de l’icône réussis. Pas encore publiés sur le VPS ni déposés en magasin. Les captures doivent être actualisées avant soumission. [Préparation](../notes/extension_store_2027.md).
- Firefox 1.2.2 : pilote sur Firefox 162.0.2 (panneau natif, navigation, miroir et PDF, tests en navigateur réel) ; XPI temporaire et sources reproductibles prêts, version permanente soumise à signature Mozilla. Pas de dépôt. [Note Firefox](../notes/extension_firefox_2027.md).
- Communication bêta effectuée sur les quatre comptes Atlas. Surveillance de la mémoire VPS active ; publications vérifiées, aucune renotation lancée pour ces changements d’interface.

## Q4 : socle d’observations et couverture des sujets (recherche)

Questions atomiques indépendantes, liens action → objet → public/rôle/condition, preuves littérales. O : explicitement affirmé, R : explicitement refusé, X : non observé, N : indéterminé. Désaccord et erreur technique sont séparés ; l’intersection des oui est une statistique de consensus, pas une règle d’arbitrage finale. Réserve indépendante de 609 citations non utilisée.

| Essai | Référence stricte | Résultats | Limites |
|---|---:|---|---|
| C4 synthétique | 264 | PPLX 261/264, Jev 262/264 ; 27 vrais O communs, zéro faux O commun | Contrastes inventés |
| C4 réel | 740 (60 O), 52 ouverts | PPLX précision O 80 %, rappel 100 % ; Jev 87,88 % / 96,67 % ; intersection 92,06 % / 96,67 %, faux O 0,735 % | 72 citations enrichies, consensus IA, non représentatif |
| C4 rare | 82 (8 O), 5 ouverts | PPLX 81/82, Jev et intersection 82/82 | 29 citations ; aucun O sur seuil déclaratif, pas de validation globale |
| C5 synthétique | 138 (25 O, 3 R), 6 ouverts | PPLX 136/138, Jev et intersection 138/138, aucun faux O commun | 24 contrastes neufs, référence Dot puis Claude à l’aveugle, pas de preuve en population |

C5 sépare création, restauration, réforme, éligibilité, condition de mise en œuvre et financement explicite. Prochaine confirmation sur citations réelles fraîches, puis couverture métier des 213 sujets : 143 prédicats candidats dans 20 thèmes, pilote de découverte sur 5 thèmes seulement. Extendre aussi les dimensions revenu/CSP, secteurs et tailles d’entreprise, territoire, budget et unités ; dériver les axes après les observations, sans imputation de score. Coût connu des essais Q4 au 1er janvier 22 h 26 : 0,060628 USD, plus provision 0,012389 USD d’un appel antérieur à coût inconnu à rapprocher. Journaux et sceaux détaillés archivés localement dans `runs/q4_couverture_atomique_2026-12-31` (non publiés). Aucune note Q4 en production. [Cadrage](../notes/chantier_q4_observations_atomiques_2026-12-31.md).

- 2 janvier : bêta Chrome/Edge 1.2.4 publiée et vérifiée en HTTPS (71 tests Chromium, source exacte dans A/B, comparaison enrichie et icônes alignées). ZIP : https://atlasdesprogrammes.fr/extension/beta/atlas-extension-1.2.4.zip ; 1.2.1 conservée. Lot Q3 inchangé, aucun dépôt Store.
