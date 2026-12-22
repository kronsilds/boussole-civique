# Passation — Migration des thèmes et sujets de Constellation 2027

**État du projet** — Migration appliquée aux données locales le 22 décembre 2026, pas encore publiée ([bilan](audit_grille_2027/cible/passage_en_production.md)). Aucun sujet secondaire attribué. Le texte de passation qui suit date d’avant.

## Pour démarrer la nouvelle conversation

> Lis cette passation et l’étude interactive liée ci-dessous. Reprends la migration au stade de l’audit. Étudie comment faire du sujet principal la source du thème affiché dans les bulles, avec des sujets secondaires pour les liens transversaux. Prépare une première révision argumentée de la nomenclature, un schéma de données compatible, un plan de test réversible et une estimation des coûts IA. Avance sur les analyses locales gratuites. Préserve les données originales et les travaux en cours. Avant tout appel payant, reclassement appliqué ou déploiement, présente le périmètre et attends mon accord.

- **Dépôt** — `D:\Temp\presid\boussole civique`. Chemins ci-dessous relatifs à la racine du dépôt.
- **À ouvrir en premier** — [Comparatif interactif avant/après](etude_themes_sujets_2027.html). Essayer Culture chez Glucksmann, Santé chez Branco et International chez Markovic.
- **Reproductibilité** — [Script de simulation](simuler_themes_2027.cjs) et [décisions historiques du 17 décembre 2026](sous_themes_2027.md#décisions-du-2026-12-17). La note historique décrit plusieurs stades du projet. Les effectifs de référence sont ceux de l’étude.
- **État local** — Révision Git observée au moment de la passation `b29ec59`, avec de nombreux fichiers modifiés et des documents non suivis, dont l’étude et son script. Lire `git status --short` et les différences pertinentes. Ne pas réinitialiser le dépôt. Si la conversation change de copie de travail, vérifier que les trois fichiers de passation ont suivi.

## État d’avancement au 22 décembre 2026

Ajout postérieur à la passation. Appliqué aux données locales, rien n’est publié.

- **Fait** — [grille proposée](audit_grille_2027/README.md), [double lecture](audit_grille_2027/contrelecture/README.md) et [simulation des 300 textes](audit_grille_2027/simulation_pilote/README.md), sans appel payant.
- **Cadre confirmé par l’utilisateur** — le double classement thème et sujet est supprimé. La catégorie du sujet principal devient le thème affiché dans la constellation. Les sujets secondaires servent aux rapprochements transversaux, sans effet sur la pondération. L’ancien thème ne subsiste que pour la traçabilité et les propositions encore sans sujet.
- **Doublons, préalable à la migration** — réunir des fiches répétées dans une même catégorie déformerait les positions. [Niveaux A à C relus](audit_grille_2027/repetitions/niveau_C/validation/README.md), 62 groupes plafonnés dans la simulation, identifiants et sources conservés. 60 autres groupes n’en sont exclus que faute de note : les enregistrer aussi.
- **Renotation complète à venir** — les notes et positions actuelles, v7 comprise, sont provisoires. Ne pas s’en servir pour choisir les doublons à lire ou les sujets.
- **À reprendre dans la grille** — un seul sujet principal par groupe de doublons. Sept groupes sont répartis entre deux sujets, deux ont un membre sans sujet. S’y ajoutent les catégories proposées pour C001, G087, C071 et C123.
- **Registre unique des doublons** — [niveaux A à D et lecture complémentaire](audit_grille_2027/repetitions/registre/README.md), 568 groupes et 1 248 fiches, y compris sans note. Règle adoptée pour les 257 inclusions : la fiche incluse est rattachée à la fiche large et ne pèse plus seule (245 propositions, `rattachements.csv`). Toutes les paires d’un même candidat à 0,75 de similarité ou plus sont lues.
- **Groupes sous condition** — les dix ont été relus dans leurs sources. Chacun décrit bien une seule mesure.
- **Sujets des groupes, validés par l’utilisateur** — un sujet principal pour 566 des 568 groupes ([tableau](audit_grille_2027/repetitions/registre/sujets_registre.csv)), quatre sujets à créer (impôt sur le revenu et réforme fiscale ; emploi des seniors ; sport, loisirs et vacances ; gratuité de l’école) et [deux frontières](audit_grille_2027/repetitions/registre/frontieres.txt), rénovation et carbone. En place dans les données locales.
- **Propositions sans sujet** — les 1 731 ont été lues le 22 décembre ([bilan](audit_grille_2027/sans_sujet/README.md)). 1 554 reçoivent un sujet, 172 n’énoncent pas de mesure, 5 n’ont pas de sujet adapté. Validés par l’utilisateur le même jour : ces choix, 18 sujets nouveaux et 11 libellés élargis. Les 172 sans mesure ne seront ni sur la carte ni dans les positions, et restent dans la base avec leur source.
- **Grille cible** — [213 sujets et classement complet](audit_grille_2027/cible/README.md), construits à part, puis appliqués en local. Ils contiennent les 154 reclassements de propositions déjà classées, validés par l’utilisateur le même jour.
- **Versions et précisions, validées par l’utilisateur** — [six cas de version](audit_grille_2027/repetitions/registre/six_cas.txt) appliqués au registre, et [38 précisions](audit_grille_2027/repetitions/registre/precisions_a_appliquer.csv) ajoutées aux textes de la base.
- **Passage en production, chiffré** — [coût, pièges et ordre](audit_grille_2027/cible/passage_en_production.md). Reprendre le classement validé ne coûte rien ; un nouveau classement par le modèle n’est pas nécessaire.
- **Cinq dernières mesures, validées** — [délinquance et armes, mémoire et symboles](audit_grille_2027/cible/cinq_sans_sujet.txt). Toutes les propositions qui comptent ont un sujet.
- **Code du pipeline, actif** — `roles_2027.py`, activé par `donnees/roles_propositions_2027.json`. État et reste à faire dans la [note de passage](audit_grille_2027/cible/passage_en_production.md).
- **Interface adaptée et essayée sur une copie** — constellation, pages fixes et tableau de bord ([détail](audit_grille_2027/cible/passage_en_production.md)). 
- **Appliqué en local** — précisions (36 écrites), grille, classement et rôles, après sauvegarde vérifiée.
- **Commité** le 22 décembre avec l’interface ([suivi 17](../suivi/17_2026-12-22_migration_sujets.md)).
- **En attente** — réponses et index (moins de 0,20 $), publication, puis renotation.

## Demandes de l’utilisateur du 22 décembre 2026

### Migrer totalement

**Il n’y aura plus qu’un seul classement, celui des sujets.** Les 20 thèmes ne restent qu’en historique. La constellation affichera *Candidat → Catégorie → Propositions dont le sujet principal est dans la catégorie*. Aucune vue, aucun filtre et aucun calcul ne lira plus l’ancien thème.

Conséquence : une proposition sans sujet n’aurait plus de place sur la carte. Il en reste 1 731 parmi celles qui pèsent, dont 1 311 chez les candidats visibles. **Les classer est un préalable à la bascule** (fait et validé le 22 décembre, sauf 5 mesures sans sujet adapté). L’ancien thème ne doit pas leur servir de repli.

### Intégrer la vérification des doublons au pipeline

Les programmes seront mis à jour régulièrement. Les règles de l’audit doivent donc s’appliquer d’elles-mêmes à chaque mise à jour. **Demandé, pas encore développé.** Aujourd’hui, `rapprochement_2027.py` compare une nouvelle extraction aux mesures connues, mais le registre des doublons vient de scripts d’audit liés à un export figé.

Conception proposée :

1. **Registre versionné** dans `donnees/`, par identifiant et empreinte du texte. Une décision reste valable tant que les deux textes n’ont pas changé. Sinon, la paire est à relire.
2. **Repérage gratuit** après l’intégration et l’indexation : pour chaque fiche nouvelle ou modifiée, les paires du même candidat à 0,75 de similarité ou plus, plus celles qui citent le même passage. L’indexation des nouvelles fiches est payante, donc plafonnée.
3. **Lecture par un modèle**, seulement avec `--max-cost`, avec le passage source de chaque fiche. Mêmes codes que l’audit : reprise, incluse, cadre, chevauchement, distincte, ambiguë. Nom du candidat masqué.
4. **Validation** dans le tableau de bord. Une décision humaine n’est jamais écrasée. Étalonner le modèle sur les paires déjà relues avant d’accepter la moindre décision automatique.
5. **Application à l’export** : un seul poids par groupe, aucun poids propre pour une fiche incluse, sources et identifiants conservés, aucune moyenne de notes, une absence de note reste vide.
6. **Contrôle** dans l’étape `controle` : contradictions, fiche de référence retirée, groupe réparti entre plusieurs sujets, paires non lues.

**Règles de l’utilisateur :**

1. **La source la plus récente l’emporte** quand le contenu change : chiffre, attribution, date, périmètre.
2. **La précision enregistrée est conservée** quand la source récente ne change rien et dit seulement moins. Un silence n’est pas un retrait.
3. **Dans une même source**, plusieurs formulations d’une même proposition donnent une seule proposition, la plus précise.

Compléments tirés des 74 vérifications, à faire suivre par le modèle :

- Garder deux informations par groupe : la fiche de référence et la dernière source qui confirme la mesure.
- Des lignes qui s’additionnent sont distinctes entre elles, et incluses dans leur total.
- Deux instruments ou deux étapes restent séparés, même si le but est commun.
- Sans date fiable, ne pas choisir automatiquement : demander.

**Préalable : les dates.** `regles_dates.py`, dans le [registre](audit_grille_2027/repetitions/registre/README.md), a examiné les 460 documents.

- `source_date` est inutilisable pour la règle 1 : quand un lien n’a pas de date, `programme_corpus_2027.py:450` reprend celle du programme principal. Au moins 34 documents portent ainsi une date contredite.
- 84 documents ont une date dans leur titre ou leur adresse. 305 n’ont qu’une date de modification de la page. 71 n’en ont aucune, dont le programme des Écologistes.
- Une date de modification est un indice, pas une preuve : 29 pages de Mélenchon et 15 de Philippe portent la même, sans doute une mise à jour du site entier.
- **Ne pas corriger `published_date` dans les rattachements** : elle entre dans leur empreinte, donc relancerait l’extraction payante. Mettre les dates vérifiées dans un fichier séparé.

### Pictogrammes des catégories

Chaque catégorie de sujet aura son pictogramme. Les catégories actuelles des sujets portent les mêmes noms que les 20 anciens thèmes, donc leurs dessins existent déjà (symboles `#pi-<thème>` de `web/constellation_2027.html`, repris par `pages_candidats_2027.py`). À faire à la bascule : lire le pictogramme d’après la catégorie, en dessiner un pour toute catégorie ajoutée, et tester qu’aucune n’en manque.

## 1. Ce qui est décidé et ce qui reste ouvert

**Règle en vigueur depuis le 17 décembre.** Une proposition conserve son thème d’origine sur la carte. Elle reçoit au plus un sujet précis, éventuellement rattaché à un autre thème. Chaque sujet appartient à un seul thème. Son libellé décrit un objet de politique publique sans exprimer une position. La création d’une page demande au moins 3 candidats et 15 propositions. Un sujet peut exister sans page.

**Orientation demandée par l’utilisateur.** Avoir une seule arborescence publique, *Thème → Sujet principal → Proposition*. Le sujet principal détermine la bulle thématique chez chaque candidat. Des sujets secondaires permettent les rapprochements transversaux. La migration remet donc en question la règle historique de conservation du thème d’origine pour l’affichage. Le passage en production reste à valider.

**Recommandation issue de l’étude.** Conserver le thème d’origine en interne, pour la traçabilité et les cas non classés. Dériver le thème public à partir du sujet principal. Compter une proposition une seule fois dans les bulles, les pondérations et les totaux, même si plusieurs sujets sélectionnés la retrouvent. Ne jamais fabriquer une réponse ou un accord politique à partir d’un simple lien thématique.

## 2. Le cas qui a déclenché la réflexion

La capture montrait la fiche Culture de Raphaël Glucksmann et, parmi les points du même sujet, une proposition de François Asselineau reliée à sa bulle Défense. Les deux portent le sujet `accords-commerciaux`, « Accords commerciaux et sanctions », dont le parent est `international`. Le croisement est permis par les règles actuelles. La pertinence de la comparaison reste discutable.

| Proposition | Classement actuel | Exemple à soumettre à relecture |
|---|---|---|
| `m-glucksmann-0155` — Exclure la culture des accords de libre-échange | Culture et médias | Principal « Exception culturelle », parent Culture. Secondaire « Accords commerciaux » |
| `m-asselineau-0226` — Sanctionner les États finançant le terrorisme | International et défense | Principal « Sanctions internationales », parent International. Secondaire « Terrorisme » |

**Conséquence d’une bascule mécanique** — Glucksmann passerait dans International et défense. Les deux mesures resteraient associées. Il faut donc revoir le périmètre de certains sujets. Les libellés proposés ci-dessus sont des pistes, à confronter aux sujets déjà présents et à leur couverture.

Critère éditorial suggéré — identifier ce que la mesure change directement. Un moyen technique ou un public concerné peut justifier un lien secondaire. Par exemple, utiliser l’IA pour simplifier les démarches administratives peut relever principalement de la simplification administrative. Si deux décisions sont réellement indépendantes, examiner leur séparation en conservant la citation et la provenance.

## 3. Ce que la simulation a établi

Export `donnees/donnees_interface_2027.json` généré le **20 décembre 2026 à 23 h 14 UTC**. Seul le rattachement thématique a été modifié en mémoire. Les propositions sans sujet ont gardé leur thème d’origine. Les textes, notes et poids individuels sont inchangés. Aucun sujet secondaire n’a été simulé.

| Périmètre | Propositions | Changent de thème | Sans sujet |
|---|---:|---:|---:|
| Export complet, retraits inclus | 14 840 | 2 651 | 1 829 |
| 20 candidats visibles par défaut | 10 796 | 1 805 (16,7 %) | 1 382 (12,8 %) |

- Sur les 191 sujets, 187 ont une page. Dans la vue par défaut, 171 réunissent des textes issus de plusieurs thèmes. Pour 12 sujets d’au moins 15 propositions, plus de la moitié des textes seraient déplacés. Un croisement ne constitue pas en lui-même une erreur.
- Les groupes candidat–thème passent de 356 à 346. Douze disparaissent et deux apparaissent. Sur les 310 groupes ayant au moins un axe commun avant et après, 99 bougent d’au moins 10 points. En exigeant au moins cinq notes de part et d’autre sur l’axe comparé, 35 groupes sur 204 franchissent encore ce seuil.
- Une seule des 19 étoiles positionnables bouge d’au moins 10 points. **Santé chez Juan Branco** conserve 74 propositions, avec quatre entrées et quatre sorties. La coordonnée Société passe de +37,8 à −43 avec quatre notes puis trois. **International chez Markovic** passe de dix propositions à zéro. Vérifier ce que l’utilisateur retrouvera depuis les anciens liens.
- Les calculs reprennent les axes Économie et Société, la moyenne robuste et les pondérations par défaut. Les positions dépendent de la composition des groupes. Les seuils de 5 notes et 10 points servent à l’étude et ne constituent pas des règles de publication.

Pour actualiser l’étude depuis la racine du dépôt, exécuter `node docs/notes/simuler_themes_2027.cjs`. **Archiver le HTML de référence au préalable.** Le script remplace le bloc de données du comparatif. Relire les exemples rédigés à la main si l’export a changé. Il ne modifie ni l’export ni le classement. Les résultats ont été recoupés dans Chrome avec les fonctions de la carte.

## 4. Arbitrages à présenter à l’utilisateur

| Question | Proposition de départ | Point à vérifier |
|---|---|---|
| Faut-il imposer un sujet principal à tous les textes ? | Autoriser provisoirement zéro ou un sujet principal. Garder le thème d’origine si aucun sujet ne convient. | Distinguer « aucun sujet pertinent », « à relire » et « classement périmé ». Prévoir l’accès à ces textes même sans page de sujet. |
| Combien de liens secondaires ? | Tester zéro à deux sujets distincts du principal, justifiés par le texte. | Mesurer la pertinence des liens supplémentaires et le bruit introduit. Aucun plafond arrêté. |
| Quels sujets scinder ou déplacer ? | Commencer par accords commerciaux et sanctions, usages de l’IA, recherche, service national, financement de la Sécurité sociale et privatisations. | Comparer les désaccords de lecture et les effectifs par candidat avant de créer des sujets trop étroits. |
| Que retrouve un filtre de sujet ? | Afficher les mesures principales par défaut et proposer « Aussi lié à » séparément. | Définir les intersections avec le filtre Thèmes, les compteurs, le tri, la recherche par sens et les URL partagées. |
| Qui peut être comparé ? | Réserver accord et opposition aux réponses exploitables à une même question. | Décider si un secondaire pourra un jour avoir sa propre réponse. Ne pas recopier celle du principal. |
| Comment stabiliser les étoiles ? | Garder le calcul actuel pour le pilote, afficher les effectifs notés, versionner la grille. | Décider si un calcul indépendant des thèmes est souhaitable. Pour une évolution temporelle, recalculer les deux dates avec la même grille. |
| Que deviennent les anciennes pages ? | Conserver les identifiants de proposition et prévoir une correspondance des anciens sujets et chemins. | Une scission peut conduire à plusieurs destinations. Prévoir une page de choix et tester les ancres historiques. |

## 5. Carte du code à examiner

| Zone | Fichiers et dépendances |
|---|---|
| Nomenclature et attribution | `donnees/sous_themes_2027.json`, `sous_themes_2027.py`, `donnees/classement_sous_themes_2027.json`. Aujourd’hui, le classement associe un identifiant à un sujet ou à une valeur vide et à une empreinte de texte. Le modèle reçoit des textes anonymisés. |
| Chaîne et export | `boussole_2027.py`, `export_interface_2027.py`, `base_2027.py`. Vérifier l’ordre des traitements. Le thème d’origine peut aussi servir en amont à l’annotation et à la sélection. Éviter toute réécriture globale de ce champ. |
| Questions et réponses | `reponses_sujets_2027.py`, `donnees/questions_sujets_2027.json`, `donnees/reponses_sujets_2027.json`. La signature dépend du sujet, du texte et des questions. Examiner aussi les corrections humaines et le gel des questions. |
| Calculs et filtres | Dans `web/constellation/`, lire `rendu.js` pour `visibleProps`, `buildStars`, `themeWeight`, `centres`, puis `donnees.js` pour les axes composites. Examiner `sujets.js`, `reponses.js`, `choix.js`, `sens.js` et `voisinage.js`. |
| Navigation et publication | `affichage.js`, `adresse-vue.js`, `rangees.js`, `scene.js`, `fiche.js`, `pages.js`, `web/constellation_2027.html`, `pages_candidats_2027.py`, `recherche_semantique_2027.py`, `paquet_constellation_2027.py`. Inclure les pages statiques, citations, liens partagés, exports publics et textes de méthode. |

**Contrat de données à prototyper.** L’export utilise actuellement `id` pour la proposition, `c` pour le candidat, `t` pour le thème et `st` pour le sujet. Chaque entrée de `sous_themes` a son propre `t` parent. Les questions sont dans `q` et les réponses dans `rp`. Le champ `tags` a déjà un autre usage. Tester dans un export parallèle un champ de provenance, un tableau distinct de sujets secondaires et une version du classement. Garder `st` scalaire pour le principal et calculer le thème public une seule fois. Ne décider du sens définitif de `t` qu’après inventaire de ses lecteurs.

## 6. Plan de migration réversible

1. **Figer la référence.** Relever la version du code, les empreintes des fichiers, le périmètre des candidats, les réglages, les classements, les corrections et les coordonnées. Conserver un jeu de référence en lecture seule et travailler dans une copie séparée.
2. **Auditer la nomenclature sans appel payant.** Inventorier les sujets ambigus, les cas sans sujet et les flux entre thèmes. Préparer un tableau de conservation, renommage, fusion, scission ou changement de parent. Documenter les inclusions, exclusions et exemples frontières. Conserver les identifiants stables quand le sens ne change pas.
3. **Prototyper le schéma et chiffrer.** Définir les règles de priorité des corrections humaines, les empreintes et l’invalidation des caches. Chiffrer séparément l’échantillon, le reclassement complet, les réponses à relire et les mises à jour incrémentales. Un changement de liste ou de consigne peut invalider tout le cache. Le plan gratuit de `python sous_themes_2027.py` décrit le modèle actuel. Recalculer le devis pour le nouveau format. Aucun budget approuvé.
4. **Piloter après validation.** Proposer un échantillon stratifié par thème et candidat, avec cas ambigus, sans sujet, petits effectifs et groupe témoin. Faire relire indépendamment le principal et les secondaires. Consigner les désaccords, faux rapprochements et omissions. Fixer les critères d’acceptation avant généralisation.
5. **Comparer deux exports.** Produire un export expérimental sans écraser le premier. Recalculer les bulles, les centres, les pages et les réponses valides. Distinguer les effets de la nouvelle nomenclature de ceux du calcul. Vérifier chaque disparition de bulle et les mouvements importants.
6. **Brancher l’interface et tester.** Prévoir une activation réversible du classement. Migrer ensemble les vues, filtres, fiches, recherches, liens et pages publiques. Vérifier le retour à l’ancien export et aux anciens liens avant toute publication.
7. **Décider de la bascule.** Présenter les résultats et le coût réel. Après accord, publier ensemble la grille, l’export et le code compatibles. Conserver le paquet précédent et une procédure de retour arrière qui préserve les contributions et signalements reçus.

## 7. Critères de recette et acquis UX à préserver

- [ ] Chaque identifiant de proposition est conservé. Un seul thème public par proposition, aucun double comptage, aucun sujet secondaire dupliqué. Les textes sans sujet restent accessibles.
- [ ] Chaque sujet a un parent valide. Les décisions humaines et les citations restent traçables. Un changement de sujet ou de question invalide les réponses périmées, sans supprimer leur historique.
- [ ] Les vues **Sujet, Rangées et Carte** restent trois modes d’affichage. Elles ne correspondent pas aux trois niveaux de la future arborescence. Un clic descend, un clic sur un fond approprié remonte. Si un menu est ouvert, le premier clic extérieur le ferme uniquement.
- [ ] Les Rangées comparent le thème chez tous les candidats au survol et au clic. La remontée reste dans les Rangées. Le passage Rangées ↔ Carte conserve le thème partagé et la proposition sélectionnée. L’ouverture collective ne cite aucun candidat dans le fil ni l’URL. Tester `?affichage=rangees&themeOuvert=economie`, les anciens liens `etoile`, les liens `proposition`, le rechargement et l’historique.
- [ ] La carte conserve la cible sous le pointeur pendant le recadrage et montre la chaîne proposition → thème → étoile. Les marges restent ouvertes pendant le glissement, avec leur quadrillage. Les autres points restent visibles. Pour les liens secondaires, tester d’abord un libellé discret. Les traits pleins, pointillés et pictogrammes sont à arbitrer en tenant compte des conventions déjà utilisées.
- [ ] Conserver recherche par mots et par sens, modes clair et sombre, noms masqués, listes groupées, défilement indépendant des détails sur ordinateur et défilement de page sur mobile. Vérifier compteurs, axes, préréglages et liens candidats/thèmes.
- [ ] Étendre les tests `tests/test_sous_themes*_2027.py`, `tests/test_sujets_chaine_2027.py`, les tests des réponses, des pages, du serveur et du paquet. Contrôler aussi les parcours dans un navigateur sur ordinateur et mobile.

## 8. Sujet distinct à ne pas perdre — signalement sans axe

L’utilisateur a observé un 502 en envoyant un signalement sans choisir d’axe. Dans la version locale testée, la précision est facultative. Le cas « Notation », axe vide et motif valide, a renvoyé HTTP 200 sur une copie temporaire. La cause en ligne reste à établir. Ne pas rendre l’axe obligatoire sur cette seule observation.

Les deux formulaires ont été testés localement, y compris après un 502 simulé. La saisie est conservée. La réutilisation de l’export en mémoire a abaissé le pic local mesuré de 555 à 391 Mio. Ce résultat ne démontre pas la cause du 502. Vérifier séparément la version déployée et les journaux du service au moment de l’incident. Ne pas envoyer de fausse contribution publique.

**Premier livrable recommandé pour la reprise** — une proposition de nouvelle grille illustrée sur les cas ci-dessus, accompagnée du schéma de données, des arbitrages encore nécessaires et d’un devis distinguant pilote et généralisation. La production reste inchangée à ce stade.
