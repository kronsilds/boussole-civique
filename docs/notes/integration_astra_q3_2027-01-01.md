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

## Mise en ligne et audit indépendant du 1er janvier

La version b5d44e7 a été installée avec le paquet officiel (70 fichiers vérifiés). L'export public est identique à l'export intégré. Après le redémarrage du PC de travail, un contrôle indépendant en HTTPS a parcouru séquentiellement les 635 URL du sitemap : 22 pages candidat, 385 pages candidat/thème, 20 thèmes, 204 sujets, deux index, accueil et presse. Tous les contrôles de statut HTTP, URL canonique, titre, date des données, compteurs et périmètre des fiches présentées ont réussi (aucun écart). Le CSV, le JSON et le dictionnaire Presse correspondent à leurs empreintes ; la vidéo accepte une requête partielle (HTTP 206). Les anciens visuels et la vidéo sont datés des 23 et 24 décembre 2026 ; à renouveler plus tard pour la nouvelle interface.

## Correctifs ciblés préparés après cet audit

Le chiffre de 258 réponses justes sur 466 (55 %) vient du contrôle historique de Q2 du 20 décembre 2026, sur 120 propositions tirées parmi 12 046. Il ne mesure pas la fiabilité des notations Q3. Le dossier Presse et la page Coulisses l'indiquent explicitement et distinguent le contrôle ciblé Q3 des revenus (25 effets confirmés parmi 28 cas d'accord, pas de taux global établi).

Le schéma 3 des données ouvertes ajoute en fin de ligne les trois axes de revenu expérimentaux : `axe_revenu_position`, `axe_revenu_effet`, `axe_revenu_redistrib`. Ils sont documentés et repérés dans le manifeste. Les 15 547 anciennes lignes CSV et JSON correspondent exactement aux précédentes, hors identifiant de version et colonnes ajoutées ; l'export de constellation et les notes restent inchangés. Nouvelle version de données ouvertes : `2027-01-01-5eda98495d32`, même date de corpus. Les nouvelles colonnes ont 1 045, 1 440 et 1 169 valeurs respectivement. 16 tests du paquet/données ouvertes et un test navigateur ciblé des libellés historiques sont réussis. Le correctif ne porte que sur sept ressources de diffusion publique ; aucun média, corpus, relevé, signalement, source, cache ou clé ne fait partie du paquet de correctif.

## Correctifs publies et signalement clos

Le 1er janvier 2027, le correctif cible de `81ad6aa` a ete publie dans un paquet de 7 fichiers, apres verification du manifeste et des empreintes avant/apres. Sauvegarde de retour arriere : `/srv/boussole/.rollback-q3-81ad6aa-9uomofrn` (SHA-256 du manifeste `f9ec8d283a5cfc941cdba5ace58c9752bcc8688d72c5a128ab1f286126875d1a`). Les cinq fichiers operationnels presents et proteges sont restes identiques. Les ressources publiques verifiees par HTTPS ont toutes les empreintes attendues ; le CSV compte 15 547 lignes et exactement 1 045, 1 440 et 1 169 valeurs des trois nouvelles colonnes. Le manifeste public est au schema 3 et a la version `2027-01-01-5eda98495d32`. L export public de constellation conserve son empreinte `7cc0e65e7e1fa00e1fb2ff01256c9678dcc0ea9757e4f6c849f7ea99281e071d`. Le signalement `e-0001` (fiche `m-glucksmann-0155`) a ensuite ete clos par la fusion officielle (0 ajout, 1 decision reprise) et son statut distant `corrige` verifie. Service et Caddy actifs, 519 Mio sur 700, aucun redemarrage automatique ni avertissement journalise depuis la mise a jour. Aucun appel payant ni changement de note.

## Résultat Q2 réservé à l’historique

Décision éditoriale du 1er janvier : ne plus présenter les 55 % (258/466) de Q2 dans le dossier Presse ni la synthèse de la version Q3. Le résultat intégral reste consultable dans le volet historique Q2, replié par défaut dans les Coulisses, et dans les données du contrôle. La présentation de Q3 conserve son contrôle ciblé sur les revenus et précise qu’aucun taux de fiabilité global de Q3 n’est établi. Les 17 tests ciblés ont réussi. L’export de constellation, les fichiers de données ouvertes (schéma 3, version inchangée) et les médias restent rigoureusement identiques. Correctif de trois fichiers publié, retour arrière `/srv/boussole/.rollback-historique-q2-tgsh52lc`, manifeste SHA-256 `c2047ac5155394d2400bac11d2ac028acdc4a12c933dc1e8320f5b8c4c6b8867`. Les cinq fichiers opérationnels protégés sont restés identiques.
