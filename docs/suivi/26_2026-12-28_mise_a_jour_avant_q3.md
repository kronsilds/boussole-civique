# Suivi : mise à jour des programmes avant Q3 (2026-12-28)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 25B](25_2026-12-27_programme_augmente.md) · [Suivant · 30](30_2026-12-27_prevol_renotation.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Données locales mises à jour, rien n'est publié ni poussé. Dépense : 0,44 $, plafond donné 0,60 $.**

## Ce qui a été fait

- Sauvegarde vérifiée avant le run ; copie de la base et de l'export d'avant intégration dans `runs/avant_integration_2026-12-28/`.
- Correction `f40c52d` (une proposition n'en efface plus une autre du même export) fusionnée dans `pipeline-unifie` (`216973c`).
- Relecture forcée des documents (62 au texte changé, surtout des dates et des blocs d'actualités) et 4 annonces ajoutées comme sources : Roussel (énergie et climat), Attal (plan Messmer II), Lisnard (RTL), Philippe (santé, Institut Curie).
- `mise-a-jour --complet --sans-annotation`, arrêtée par la sécurité (1 451 propositions), puis relancée avec `--forcer` après contrôle des 17 documents.
- Base : 15 835 → 15 921 mesures (65 nouvelles, 21 incertaines), 90 textes courants changés (Branco 64), 73 « non reprises » (dont 70 encore citées dans les textes collectés), aucune disparue, aucun texte effacé.
- Export : 15 252 → 15 317 propositions ; 151 classées par sujet, 15 réponses lues.
- Aucune lecture q2 : les nouveautés n'ont pas de position sur les axes. Bilan transmis à la session Q3 pour revérifier son tri.

## Reste

- À relire : réponses lues (`runs/reponses_sujets_2026-12-28_130530.md`), 9 nouveaux cas du contrôle (`runs/controle_2026-12-28_1255.md`), 2 alias incohérents et 5 remplacements éloignés signalés par l'intégration.
- Hors de cette mise à jour : 138 sous-pages de Branco non collectées, 119 fiches d'Attal en attente de rattachement.
- Non lus : `delphinebatho.fr/priorites/` (429), PDF du Front populaire de Mélenchon (404).
- `donnees/sources_2027.json` (les 4 annonces) et `donnees/classement_sous_themes_2027.json` (151 classements) ne sont pas commités.
