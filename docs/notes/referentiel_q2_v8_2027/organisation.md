# Conduite des 16 lots restants

> **Repris le 25 décembre au soir** avec la version gelée qui contient [A15](a15/amendement.md) : mêmes fiches, mêmes identifiants, même répartition, seul le questionnaire change. Tout est dans un dossier neuf, `runs\referentiel_q2_v8_a15\`. L'ancien, `runs\referentiel_q2_v8\`, garde le pilote et la calibration ; il reste suspendu et ne s'écrit plus.

Écrit le 25 décembre 2026. Tout est gratuit et local. **Aucune session du projet n'est nécessaire entre deux lots** : une seule commande fait avancer le travail, sans afficher de réponse.

## Où sont les choses

| Quoi | Où |
|---|---|
| Dossier de Dot pour un lot | `D:\Temp\juge-dot-q2-v8-a15\<lot>\` |
| Dossier de Claude pour un lot | `D:\Temp\juge-claude-q2-v8-a15\<lot>\` |
| Retour d'un juge | `retour\<lot>.json`, dans son dossier |
| Sceau d'un juge | `sceaux\<lot>.<juge>.json`, dans son dossier, puis copié dans `runs\referentiel_q2_v8_a15\partage\sceaux\` quand les deux sont là |
| Tour de discussion | `tour-<n>\`, dans chaque dossier |
| Retours bruts, avis, états, référence | `runs\referentiel_q2_v8_a15\confrontation\<lot>\` |
| Fichiers remis à chaque juge, avec leurs empreintes | `runs\referentiel_q2_v8_a15\envois\<lot>.json` |

Un dossier de juge contient les fiches d'un seul lot, le questionnaire, les consignes et le vérificateur. Il est hors du dépôt : ni `CLAUDE.md`, ni mémoire du projet, ni résultat, ni autre lot.

## Un lot, pas à pas

1. **Annoter.** Chaque juge ouvre une conversation neuve sur son dossier et reçoit le texte de `A_COLLER.md`. Il finit par déposer son sceau. L'ordre entre les deux juges est libre.
2. **Avancer.** Lancer la commande ci-dessous. Avec un seul sceau, elle ne fait rien. Avec les deux, elle vérifie, compare, prépare le premier tour et ouvre le lot suivant.
   Pour comparer sans ouvrir le lot suivant, ajouter `--sans-ouvrir` à la fin de la commande. Le lot suivant s'ouvrira au prochain `avancer` sans cette option.
3. **Discuter.** Chaque juge reçoit le texte de `tour-1\A_COLLER.md` et écrit `avis.json`. Relancer la commande. Deux tours au plus par point.
4. **Clos.** La référence est écrite quand plus aucun point n'est ouvert.

```powershell
python -X utf8 "D:\Temp\presid\boussole civique\.claude\worktrees\referentiel-q2-v8\referentiel_organisation_2027.py" avancer --racine "D:\Temp\presid\boussole civique"
```

`etat` à la place de `avancer` affiche seulement qui doit faire quoi.

## Ordre

| Étape | Lots | Condition |
|---|---|---|
| Développement | `lot-01` à `lot-10` | dans l'ordre, deux lots ouverts et non clos au plus |
| Point d'arrêt | après `lot-03`, puis à chaque lot | une condition indéterminée sur plus d'une fiche sur dix : pause ([règle](gel.md)) |
| Textes difficiles | `difficulte-01` | après `lot-10`, compté à part |
| Clôture | commande `clore` | les 11 références sont écrites ; décision sur `a_eco` |
| Confirmation | `lot-11` à `lot-15` | refusée par l'outil avant la clôture |

Les empreintes des 16 lots sont engagées depuis le tirage. L'outil refuse un lot modifié.

## Indépendance

- **Une conversation neuve par lot, pour chaque juge**, Dot compris. La conversation où Dot suit le projet connaît le pilote et le débat sur `a_eco` : elle ne doit pas annoter.
- Même modèle et même niveau de raisonnement du premier au dernier lot. S'ils changent, l'écrire dans `modele` et au journal.
- Ne donner à un juge ni l'accord des lots passés, ni les retours de l'autre, ni un résultat de modèle.
- Un tour peut se faire dans la conversation qui a annoté le lot, puisque tout est scellé. Sinon, une conversation neuve sur le même dossier suffit : le tour contient tout ce qu'il faut.

## Quota de Claude Opus

Mesuré sur le pilote, session dans le dépôt, effort Extra :

| | Jetons écrits par Claude | Contexte |
|---|---:|---|
| Annotation et sceau (5 minutes) | 39 000 | de 109 000 à 194 000 |
| Deux tours | 15 500 | jusqu'à 228 000 |

- Le dossier isolé retire environ 24 000 jetons de mémoire du projet à chaque échange. Ne pas lire `verifier.py` et n'écrire que les questions posées en économisent encore.
- Le 25 décembre à 12 h 20, l'abonnement était à 29 % de la fenêtre de 5 heures, tout compris (pilote, confrontation et préparation), et à 76 % de la semaine, remise à zéro le 26 décembre à 1 h.
- **Rythme proposé : un lot aujourd'hui au plus, puis deux par fenêtre de 5 heures.** Relever l'usage avant et après le lot 01, seule vraie mesure, puis ajuster. À deux lots par jour, les 16 lots prennent environ huit jours.
- Une session interrompue par le quota se reprend telle quelle si le retour n'est pas scellé.
- Dot peut avancer sans attendre Claude, dans la limite de deux lots ouverts.
