# Suivi : mise à jour des programmes et intégration partielle (2026-12-25)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 23](23_2026-12-24_phrases_coupees.md) · [Suivant · 25A](25_2026-12-25_referentiel_q2_v8.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Commité sur `pipeline-unifie`, ni poussé ni publié. Dépense : 1,15 $, sous les plafonds donnés (1,50 $ puis 0,80 $).**

## Runs

- Collecte gratuite (veille amont, veille des sites, 473 documents) : 253 documents au texte changé, surtout des blocs d'actualités, et 2 livrets nouveaux de Ruffin.
- Extraction et intégration, sans notation (`--sans-annotation --forcer`) : 89 morceaux et 4 pages en OCR, 0,68 $. 434 mesures nouvelles (Dupont-Aignan 171, Ruffin 131, Attal 83, Branco 31, autres 18). Export local : de 14 840 à 15 252 propositions.
- Sujets : 633 propositions classées (0,45 $), dont 58 sans sujet ; 35 réponses aux questions lues (0,015 $), à vérifier. Index « Sens » complété (601 textes, moins de 0,001 $). 14 014 propositions comptent.

## Défaut de l'intégration partielle

La chaîne n'envoie à l'intégration que les propositions des documents nouveaux ou changés. Une proposition redite dans un autre document rendait cet autre document « couvert » : ses mesures, absentes de l'export partiel, passaient en « non reprise ». Ce run en a marqué 62 à tort (Villepin 53, Dupont-Aignan 9), rétablies dans la base.

Correction : l'export partiel porte `documents_relus`, seuls documents qu'il peut couvrir (`rapprochement_2027.integrer`, `chaine_2027`). Test : `test_partial_integration_covers_only_reread_documents`. Aucune des 181 mesures « non reprises » d'avant n'a la trace du défaut (identifiant encore présent dans le corpus).

## Second défaut de l'intégration : une proposition en effaçait une autre (2026-12-28)

**Commité sur `claude/suspicious-kilby-d10d5e`, ni fusionné ni poussé. Aucun appel payant, base non modifiée.**

Une mesure n'a qu'un texte courant. Dans une même intégration, deux propositions rattachées à la même mesure pouvaient le changer l'une après l'autre : la seconde restait, la première disparaissait du site. Quatre chemins, corrigés dans `rapprochement_2027` :

- deux verdicts « modifiée » ou « précisée » contre l'ancien texte (la protection n'existait que pour une réextraction) ;
- une proposition citant le même passage qu'une mesure créée juste avant par le même export : `plan` la prenait pour la « principale » de cette mesure, qui avait déjà son texte ; elle est maintenant soumise à l'arbitre ;
- la proposition d'origine, lue après le document nouveau, remettait l'ancien texte : les propositions déjà connues sont lues d'abord ;
- une proposition « même » et une autre « modifiée » : la première n'était plus dite nulle part.

Règle : la seconde devient une mesure à part, sauf si elle redit la première. Une précision peut toujours suivre un texte ancien ou tout juste créé, parce qu'elle le contient. En contrepartie, quelques doublons visibles sont possibles.

La mesure à part garde sa source, sa citation, son cadre et son identifiant de corpus, qui ne pointe que vers elle.

Relancer la même intégration ne change plus rien. Avant, une proposition jugée « même » laissait son texte à la mesure au premier passage, puis lui donnait le sien à la lecture suivante, avec une notation à refaire. Elle n'ajoute maintenant que sa source, sauf pour une réextraction (`--adopter-textes`).

Vérification : intégration du 25 décembre rejouée en mémoire avec les verdicts en cache.

| | Ancien code | Nouveau code |
|---|---|---|
| Mesures à deux textes dans la même intégration | 24, comme dans la base | 8, toutes des précisions d'une mesure tout juste créée |
| Textes remplacés par une proposition déjà connue | 144 | 93 |
| Textes changés en relançant la même intégration | 1 075 | 0, et aucun autre champ |

Avec les propositions dans l'ordre inverse : aucun texte effacé, aucun identifiant perdu, relance sans effet. Les 299 paires communes à arbitrer ont la même clé de cache ; 3 paires de plus à arbitrer (0,0015 $).

`python versions_effacees_2027.py --racine DOSSIER` liste ce qui a été effacé depuis l'origine : 527 textes, dont 81 dont la citation n'est plus affichée (13 du 25 décembre). Rien n'est réparé.

Deux défauts voisins, non corrigés :

- quand une proposition ressemble surtout à une autre du même export et que cette autre a rejoint une mesure existante, sa cible est introuvable : jugée identique, elle devient un doublon (8 cas le 25 décembre) ; jugée par l'arbitre, elle est mise en attente malgré un verdict sûr (22 cas, dont 12 « différente ») ;
- d'une intégration à l'autre, un document relu seul peut remettre l'ancien texte d'une mesure à la place d'un texte plus récent.

## Reste

- 184 mesures « non reprises » par ce run : 101 dont la citation n'est plus dans le texte (surtout la page santé de Dupont-Aignan et le programme d'Attal) ; 83 dont elle y est encore (surtout Branco, Lisnard, Philippe), à relire dans la file.
- Les mesures nouvelles ou modifiées attendent la renotation v8 pour leurs positions.
- Candidatures repérées sur le web, registre non modifié : Bouamrane retiré (3 décembre) ; Cazeneuve suspend ses ambitions, sans retrait officiel clair ; Herlin, Dubuisson et Mourguy déclarés, avec un programme en ligne.
- Annonces non ajoutées comme sources : santé (Philippe), retraites et électrification (Attal), entretiens de Lisnard, prises de position de Bertrand (aucun document au corpus).
- Écart amont non repris : date du programme de Philippe (elle entre dans le rattachement et ferait repayer son extraction).
- `delphinebatho.fr/priorites/` refuse la collecte (429) ; le PDF du Front populaire chez Mélenchon répond 404, copie gardée.
