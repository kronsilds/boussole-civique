# Intégration de la refonte Astra sur Q3 — 1er janvier 2027

Branche d’intégration locale issue de `c907d8c` (Q3 intermédiaire). Elle rassemble les améliorations de l’interface d’Astra et les 11 validations humaines enregistrées par Claude, sans modifier la notation, les décisions ni les deux copies de travail originales. Aucun appel payant, aucun push, aucun déploiement.

## Intégration

- Refonte des fiches, résumés/citations dépliables, repères de lecture et d’arbitrage, recherche unifiée et améliorations mobiles (carte plein écran, interaction tactile en deux temps).
- Seuls les nouveaux champs de métadonnées de lecture provenant d’Astra ont été ajoutés dans `base_2027.py`. La règle Claude concernant les fiches en cours de révision et le contrôle de présence des citations dans `boussole_2027.py` sont conservés.
- L’aide des menus d’axe occupe désormais une hauteur fixe adaptée à la fenêtre et reste défilable. Le survol et les flèches du clavier ne déplacent plus la liste : test carte et rangées aux formats 1440×1000, 390×844, 640×360.
- Les 26 corrections proposées par Astra restent des propositions de travail hors de la base publiée ; elles n’ont pas été appliquées.

## Contrôles

144 tests ciblés réussis (325,7 s) : base, Q2, Q3, conservation, fiches, mesure, recherche, pages et tableaux. Les essais navigateur utilisent Chromium (Edge en mode headless), sans accès externe ; les moteurs de recherche payants ne sont pas appelés.

Export complet réalisé avec numpy 2.6.0 dans la copie d’intégration. Le cache des réponses aux sujets doit être présent (`donnees/cache_reponses_sujets_2027.json`) : après sa copie vérifiée puis réapplication gratuite, toutes les réponses du dernier export Claude sont conservées.

Comparaison exacte des 15 547 fiches : seuls les champs `lec` (nouvelles métadonnées explicatives) changent ; toutes les anciennes informations de lecture, notes, citations, sources, sujets, réponses (1 835), liens sémantiques (7 412) et 11 validations sont inchangés. Dans `meta`, seuls `genere_le`, `questionnaire_q2` (compléments) et `formules_q2` (questions de sens, axes requérant deux lecteurs) changent. La structure de la grille reste identique.

Axes de revenu affichés : 1 045 positions des ménages visés, 1 440 gain/perte, 1 169 redistribution.

Contrôle de l’interface avec l’export réel : à 1440×1000 et 390×844, pages Méthode et Coulisses, affichage expérimental des revenus, validation humaine et recherche locale fonctionnent, sans débordement horizontal ni exception JavaScript. Le test s’appuie sur le véritable serveur de constellation avec recherche distante et contributions fermées.

Empreintes SHA-256 :
- décisions (identiques au dernier commit Claude) `2E3AEB65DDAAF7C9585BFE90D9064CB2205FE2CE941D213DA98F2179D1F24171` ;
- configuration revenus identique `CB267F200149A6CC2DAA725C640F00E875D8BE8B7E7C39AA2608F996FCBA35A9` ;
- export Claude source `B0CF0C1281734CD102ADC15755A6FF8168E611F46448C02E22B4402213C6AA69` ;
- export intégré `7CC0E65E7E1FA00E1FB2FF01256C9678DCC0EA9757E4F6C849F7EA99281E071D`.

## Avant toute publication

Relire les textes Méthode et Coulisses et arbitrer les corrections proposées. Aucun de ces contrôles ne constitue une approbation de publication. Les essais ne couvrent pas les navigateurs Firefox et Safari natifs, ni l'appel distant réel de recherche sémantique ou la consommation mémoire en production. La branche locale d'intégration et son export restent séparés de la version publique.
