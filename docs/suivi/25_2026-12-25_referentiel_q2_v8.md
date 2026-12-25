# Suivi : référentiel q2 v8 à deux juges (2026-12-25)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent :
> [24](24_2026-12-25_mise_a_jour_programmes.md).

**Branche locale `referentiel-q2-v8`, ni fusionnée ni poussée. Aucun appel payant, aucune annotation, base et questionnaire inchangés.**

Décision de l'utilisateur : comparer les lecteurs et les arbitres à des jugements documentés de deux juges IA indépendants, Dot (ChatGPT) et Claude Opus 5.6, plutôt qu'à une relecture humaine non experte. Un consensus entre eux n'est pas présenté comme la vérité.

## Fait

- [Protocole](../notes/referentiel_q2_v8_2027.md) et code enregistrés avant le tirage (commits `426ec67` et `98b4717`), puis empreintes des lots (`26fa8f9`).
- V8 figée : celle de `pipeline-unifie` (`25bfb49`), A12 à A14 comprises. Elle diffère des essais des 20 au 25 décembre, dont les lectures ne servent pas ici.
- Tirage : 13 694 propositions qui comptent, 11 713 éligibles, 180 fiches (120 de développement, 60 de confirmation scellées), 12 pour le pilote, 12 difficiles à part. [Couverture](../notes/referentiel_q2_v8_2027/couverture.md).
- Contrôles : aucune fuite d'identité ou de réponse dans les 17 lots, textes refaits à l'identique, base inchangée, aucune lecture v8 déjà payée sur ces fiches.
- Outils, testés sur des réponses inventées : retour et sceau des juges (`referentiel_retour_2027.py`), confrontation (`referentiel_confrontation_2027.py`), mesures, routage, règle de décision et devis (`referentiel_mesures_2027.py`).
- [Points à trancher et devis](../notes/referentiel_q2_v8_2027/arbitrages.md) : 1,62 $ attendus, 2,60 $ de plafond proposé en trois phases.

## Où

- À partager : `runs/referentiel_q2_v8/partage/` (consignes, questionnaire, lot pilote, gabarit vide, vérificateur, manifeste).
- À ne pas ouvrir par un juge : `runs/referentiel_q2_v8/prive_ne_pas_ouvrir/`. Ne jamais montrer à un juge les réponses de l'autre, ni un résultat de modèle, avant les deux sceaux.

## Reste

1. Pilote annoté et scellé par chaque juge, puis confronté. La session Claude s'ouvre hors du dépôt, sur une copie (`copie-juge`), avec l'accord de l'utilisateur.
2. Consignes ajustées si besoin (mode d'emploi seulement), puis les dix lots de développement et les cinq de confirmation.
3. Accord écrit sur le devis. L'exécution payante reste à adapter depuis `essai_modeles_q2_v8_2027.py` (branche `essai-modeles-q2-v8`) au format à trois appels.

## Trouvé en chemin

- **Masquage de production** : le nettoyage passe après le masquage et recolle un nom coupé en fin de ligne. Le nom du parti reste lisible dans 9 propositions sur 13 694 (« Rassemblement National »). À corriger après ce test et avant la renotation, car le code de lecture est figé d'ici là.
- État de la v8 vérifié à la demande de l'utilisateur : branche `q2-v8` entièrement fusionnée, A1 à A14 codés. Restent la renotation, les pages Méthode et Coulisses, et la place des investissements publics dans la condition `a_eco` (spec, section A12).
