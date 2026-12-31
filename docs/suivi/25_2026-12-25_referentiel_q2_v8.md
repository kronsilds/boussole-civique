# Suivi : référentiel q2 v8 à deux juges (2026-12-25)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 24](24_2026-12-25_mise_a_jour_programmes.md) · [Suivant · 25B](25_2026-12-27_programme_augmente.md)

> Les lots sont clos et la phase 1 est terminée. La phase 2 attend un accord écrit.

**Branche locale `referentiel-q2-v8`, ni fusionnée ni poussée. Seule dépense : la phase 1 du banc, 0,22 $. Base inchangée.**

Décision de l'utilisateur : comparer les lecteurs et les arbitres à des jugements documentés de deux juges IA indépendants, Dot (ChatGPT) et Claude Opus 5.6, plutôt qu'à une relecture humaine non experte. Un consensus entre eux n'est pas présenté comme la vérité.

## Fait

- [Protocole](../notes/referentiel_q2_v8_2027.md) et code enregistrés avant le tirage (commits `426ec67` et `98b4717`), puis empreintes des lots (`26fa8f9`).
- V8 figée : celle de `pipeline-unifie` (`25bfb49`), A12 à A14 comprises. Elle diffère des essais des 20 au 25 décembre, dont les lectures ne servent pas ici.
- Tirage : 13 694 propositions qui comptent, 11 713 éligibles, 180 fiches (120 de développement, 60 de confirmation scellées), 12 pour le pilote, 12 difficiles à part. [Couverture](../notes/referentiel_q2_v8_2027/couverture.md).
- Contrôles : aucune fuite d'identité ou de réponse dans les 17 lots, textes refaits à l'identique, base inchangée, aucune lecture v8 déjà payée sur ces fiches.
- Outils, testés sur des réponses inventées : retour et sceau des juges (`referentiel_retour_2027.py`), confrontation (`referentiel_confrontation_2027.py`), mesures, routage, règle de décision et devis (`referentiel_mesures_2027.py`).
- [Points à trancher et devis](../notes/referentiel_q2_v8_2027/arbitrages.md) : 1,62 $ attendus, 2,60 $ de plafond proposé en trois phases.

## Pilote clos (25 décembre, midi)

- Les deux retours scellés ont été confrontés en deux tours (41 points, puis 7). Accord initial : 141 réponses sur 158 (89,2 %) hors blocs fermés des deux côtés. Résultat : 265 consensus initiaux, 6 après dialogue, 4 points indéterminés et 5 sous-questions qui en dépendent. 25 accords contrôlés, aucun changé.
- Limites : session du juge Claude ouverte dans le dépôt, avec `CLAUDE.md` et la mémoire chargés (non utilisés selon Claude, et le journal ne montre que des fichiers partagés ouverts avant le sceau) ; modèle exact de Dot inconnu ; auteur reconnu sur 4 fiches. [Bilan](../notes/referentiel_q2_v8_2027/pilote.md).
- Le pilote ne sert à aucune décision sur les modèles.

## Gel maintenu avant les 180 fiches

Aucune décision d'Olivier ne change le sens de la v8 depuis A14. La fuite d'anonymat ne touche aucun des 204 textes. Le flou de `a_eco` gêne juges et modèles de la même façon et devient « indéterminé » : il se tranchera une fois les références closes, avant la première lecture payante. Règle d'arrêt : une condition indéterminée sur plus d'une fiche sur dix, à partir de 36 fiches. [Raisons](../notes/referentiel_q2_v8_2027/gel.md).

## A15 : `a_eco` précisée, testée et gelée (après-midi)

Olivier préfère préciser `a_eco` avant d'annoter plutôt que de tout relire ensuite : le gel maintenu ce midi est dépassé. Le `lot-01` a été retiré avant qu'un juge l'ouvre, et l'outil refuse tout nouveau lot.

- Principe proposé : ce que le public fournit, paie ou règle ouvre l'économie ; un résultat espéré ne l'ouvre pas. Le domaine ne ferme plus le bloc, ce qui supprime la contradiction avec l'option « régalien » de `eco_destination`.
- 33 étalons contrastés, quatre décisions de fond (D1 à D4), toutes retenues par Olivier le jour même. [Amendement](../notes/referentiel_q2_v8_2027/a15/amendement.md), textes et étalons dans `a15/proposition.json`, contrôle par `etalons_a_eco_2027.py`.
- Constat à l'appui : sur 108 fiches relues au hasard, la relecture humaine et la lecture publiée tranchent `a_eco` de la même façon 71 fois, avec le même texte.
- Calibration prête : 24 fiches neuves et 24 de réserve, tirées après avoir écrit la [règle et les critères](../notes/referentiel_q2_v8_2027/a15/calibration.md) ; outil `calibration_a_eco_2027.py`, ouverture répétée à blanc. Rédaction arrêtée avec Dot le jour même, puis série 1 lue par les deux juges et comparée : **trois critères sur quatre**, donc [non réussie](../notes/referentiel_q2_v8_2027/a15/resultats_serie_1.md). 22 accords avec le nouveau texte, 24 avec l'ancien ; mais les cinq fiches où les deux juges changent d'avis vont toutes dans le sens de D2 et D3.
- Une réécriture, puis série 2 [réussie](../notes/referentiel_q2_v8_2027/a15/resultats_serie_2.md). Bilan honnête : A15 n'accorde pas mieux les juges (46 et 47 fiches sur 48), il leur fait appliquer la règle d'Olivier.
- **Gelé avec l'accord d'Olivier** : commit `7382a96`, méthode `essai-q2-v8-a15`, textes d'avant dans `donnees/gel_q2_v8_2027.json`. Les 16 lots sont refaits avec les mêmes fiches dans `runs/referentiel_q2_v8_a15/`.
- Aucun lot principal consulté, aucun appel payant, base et production inchangées.

## Lots de développement

`lot-01` est prêt pour les deux juges, avec la version gelée. Deux dossiers isolés par lot, hors du dépôt. La suite se conduit avec une seule commande, `referentiel_organisation_2027.py avancer`. [Mode d'emploi, ordre et quota](../notes/referentiel_q2_v8_2027/organisation.md).

## Les 16 lots clos, banc prêt (soir)

- 16 références refaites à l'identique depuis les retours scellés, empreintes engagées : [clôture](../notes/referentiel_q2_v8_2027/a15/cloture.md), `referentiel_cloture_2027.py`. Revenus sous 60 % d'accord initial : descriptifs seulement.
- Banc en trois appels, par phase, avec réserve, reprise et cache neuf : `referentiel_banc_2027.py` ; faux fournisseurs dans `referentiel_simulation_2027.py`. [Conduite, devis et précisions au protocole](../notes/referentiel_q2_v8_2027/banc.md).
- Trouvé en préparant le devis : Solon facture parfois deux fois plus de jetons sur le même questionnaire ; sa réserve était trop juste, elle est élargie.
- Phase 1 autorisée et faite le soir même : 0,22 $. Base et production inchangées.

## Où

- Lots en cours : `runs/referentiel_q2_v8_a15/`. Pilote et calibration, en lecture seule : `runs/referentiel_q2_v8/`.
- À partager : `runs/referentiel_q2_v8_a15/partage/` (consignes, questionnaire, vérificateur, manifeste, lots ouverts).
- À ne pas ouvrir par un juge : `prive_ne_pas_ouvrir/`, dans l'un ou l'autre. Ne jamais montrer à un juge les réponses de l'autre, ni un résultat de modèle, avant les deux sceaux.

## Reste

1. Phase 1 du banc faite (lecteurs, 0,22 $, 528 lectures valides sur 528). Accord écrit d'Olivier attendu pour la phase 2 (arbitres, plafond 1,30 $), puis pour la phase 3. Commandes : [banc.md](../notes/referentiel_q2_v8_2027/banc.md).
2. Avant la renotation : essayer A15 avec les lecteurs de production et l'arbitre, sur ses étalons et ceux d'A14 (payant, accord à part), et mettre le nouveau texte dans les pages de relecture et l'annexe de Coulisses.
3. Avant `decider`, verrouiller ou abandonner l'essai du dialogue (branche `dialogue-q2`) : aucune des deux expériences ne doit voir la confirmation tant que l'autre peut changer.

## Trouvé en chemin

- **Masquage de production** : le nettoyage passe après le masquage et recolle un nom coupé en fin de ligne. Le nom du parti reste lisible dans 9 propositions sur 13 694 (« Rassemblement National »). À corriger après ce test et avant la renotation, car le code de lecture est figé d'ici là.
- État de la v8 vérifié à la demande de l'utilisateur : branche `q2-v8` entièrement fusionnée, A1 à A14 codés. Restent la renotation, les pages Méthode et Coulisses, et la place des investissements publics dans la condition `a_eco` (tranchée depuis par A15).
