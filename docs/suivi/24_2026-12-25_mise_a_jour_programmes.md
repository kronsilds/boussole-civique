# Suivi : mise à jour des programmes et intégration partielle (2026-12-25)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent :
> [23](23_2026-12-24_phrases_coupees.md). Suivant : [25](25_2026-12-25_referentiel_q2_v8.md).

**Commité sur `pipeline-unifie`, ni poussé ni publié. Dépense : 1,15 $, sous les plafonds donnés (1,50 $ puis 0,80 $).**

## Runs

- Collecte gratuite (veille amont, veille des sites, 473 documents) : 253 documents au texte changé, surtout des blocs d'actualités, et 2 livrets nouveaux de Ruffin.
- Extraction et intégration, sans notation (`--sans-annotation --forcer`) : 89 morceaux et 4 pages en OCR, 0,68 $. 434 mesures nouvelles (Dupont-Aignan 171, Ruffin 131, Attal 83, Branco 31, autres 18). Export local : de 14 840 à 15 252 propositions.
- Sujets : 633 propositions classées (0,45 $), dont 58 sans sujet ; 35 réponses aux questions lues (0,015 $), à vérifier. Index « Sens » complété (601 textes, moins de 0,001 $). 14 014 propositions comptent.

## Défaut de l'intégration partielle

La chaîne n'envoie à l'intégration que les propositions des documents nouveaux ou changés. Une proposition redite dans un autre document rendait cet autre document « couvert » : ses mesures, absentes de l'export partiel, passaient en « non reprise ». Ce run en a marqué 62 à tort (Villepin 53, Dupont-Aignan 9), rétablies dans la base.

Correction : l'export partiel porte `documents_relus`, seuls documents qu'il peut couvrir (`rapprochement_2027.integrer`, `chaine_2027`). Test : `test_partial_integration_covers_only_reread_documents`. Aucune des 181 mesures « non reprises » d'avant n'a la trace du défaut (identifiant encore présent dans le corpus).

## Reste

- 184 mesures « non reprises » par ce run : 101 dont la citation n'est plus dans le texte (surtout la page santé de Dupont-Aignan et le programme d'Attal) ; 83 dont elle y est encore (surtout Branco, Lisnard, Philippe), à relire dans la file.
- Les mesures nouvelles ou modifiées attendent la renotation v8 pour leurs positions.
- Candidatures repérées sur le web, registre non modifié : Bouamrane retiré (3 décembre) ; Cazeneuve suspend ses ambitions, sans retrait officiel clair ; Herlin, Dubuisson et Mourguy déclarés, avec un programme en ligne.
- Annonces non ajoutées comme sources : santé (Philippe), retraites et électrification (Attal), entretiens de Lisnard, prises de position de Bertrand (aucun document au corpus).
- Écart amont non repris : date du programme de Philippe (elle entre dans le rattachement et ferait repayer son extraction).
- `delphinebatho.fr/priorites/` refuse la collecte (429) ; le PDF du Front populaire chez Mélenchon répond 404, copie gardée.
