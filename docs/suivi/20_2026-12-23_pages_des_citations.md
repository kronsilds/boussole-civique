# Suivi : la bonne page pour chaque citation de PDF (2026-12-23)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 19](19_2026-12-23_tableaux_des_documents.md) · [Suivant · 21](21_2026-12-24_mesure_audience.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Fait sur la branche `claude/affectionate-mclaren-7a8f5a`, à la suite de `e09f555`, en commits locaux, fusionné en local dans `pipeline-unifie`
le même jour, export refait, puis poussé et publié sur Atlas (22 h 49, `a7d2c90`) ; aucun appel payant.** Rapport et liste des fiches : [pages_visibles_2027.md](../notes/pages_visibles_2027.md).

## Fait

- **Contrôle** ([pages_visibles_2027.py](../../pages_visibles_2027.py)) : chaque citation comparée au texte visible de chaque page de son PDF, environ 50 s pour
  78 fichiers. Visible veut dire dans le cadre et réellement dessiné.
- **Correction à l'export** (`corriger`, après `aligner_source`) : numéro de page et lien `#page=N`, lus dans `donnees/pages_visibles_2027.json`. La base garde la
  page collectée.
- **Résultat** : 77 fiches corrigées (60 du contre-budget du RN, 17 du livret Santé de Lisnard), 8 834 déjà justes, une visible nulle part.
- **Décision d'Olivier** : `m-lisnard-0550`, cachée page 2, renvoie à la page 4, où la phrase est imprimée avec l'orthographe corrigée. Une telle décision
  s'écrit dans `choix` de `donnees/pages_visibles_2027.json`, que `--ecrire` garde. Commit à part, fusionné en local à son tour, export refait.
- `boussole_2027.py plan` signale les PDF à comparer.

## Trouvé en route

- Le cadre de la page ne suffit pas : du texte peut être dans le cadre et coupé par un masque. 12 fiches seraient restées fausses.
- La citation d'une fiche ne vient pas toujours de la première source de la mesure : autre source, version précédente, ou `proposition.source_evidence`
  (64 lignes). `source_affichee` retrouve la bonne.

## Reste à faire

- Rien pour l'instant. À la prochaine collecte, relancer le contrôle si `boussole_2027.py plan` signale des PDF à comparer.
