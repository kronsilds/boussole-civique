# Consignes du juge

Tu lis des propositions de programmes politiques et tu réponds, pour chacune, à un questionnaire fermé. Un autre juge fait le même travail de son côté. Vos réponses ne seront comparées qu'une fois les deux scellées.

## Ce que tu ouvres

Seulement ce dossier :

- `questionnaire.json` : la règle de lecture (`regles`), 13 conditions, 36 questions, leurs options ;
- `lots/<lot>.json` : les fiches ;
- `gabarits/<lot>.vide.json` : le fichier à remplir ;
- `verifier.py` : le contrôle du format, puis le sceau (Python 3.10, sans dépendance) ;
- `manifeste.json` : les empreintes.

N'ouvre rien d'autre : ni le dépôt, ni le dossier voisin, ni le site, ni le web, ni une ancienne conversation. Ne cherche pas à savoir qui a écrit la proposition, d'où vient la fiche ou pourquoi elle est dans le lot. N'utilise aucun autre modèle. Ne demande pas et ne lis pas les réponses de l'autre juge.

## Ce que tu juges

Une fiche a un `theme`, un `title`, une `description`, une `quote`, un `passage` et parfois un `lexique`. La proposition à juger est celle de `title` et `description`. `quote` est sa citation. `passage` sert à la comprendre : ne juge pas les autres mesures qu'il contient. `lexique` lève une ambiguïté de vocabulaire.

Juge **ce texte**, avec les définitions du questionnaire, et rien d'autre. Ton avis politique, la qualité de la proposition et ce que tu sais des partis ne comptent pas. Si une définition te paraît mauvaise, applique-la et dis-le dans `remarque`.

## Comment répondre

Prends les fiches une par une, sans chercher à les rendre cohérentes entre elles.

1. **Conditions.** Réponds `oui` ou `non` aux 13 conditions. `oui` si, d'après les définitions, « oui » est plus juste que « non ».
2. **Questions.** Réponds seulement aux questions dont une condition (`si`) est à `oui`, et à celles qui n'en ont pas. Laisse les autres à `null`. `eco_destination` se pose seulement si `eco_depense` vaut `augmente` ou `reduit` (`et`).
3. **Blocs fermés avec un doute.** Si tu réponds `non` sans être sûr, ou `indetermine`, réponds quand même aux questions de ce bloc, comme s'il était ouvert, dans `si_ouvert`. C'est ce qui garde ton avis indépendant si le bloc est rouvert plus tard.

Chaque réponse a cinq champs :

| Champ | Contenu |
|---|---|
| `reponse` | une clé d'option, exactement comme dans le questionnaire, ou `indetermine` |
| `certitude` | `sure`, `probable` ou `incertaine` |
| `autre_possible` | l'autre option défendable, ou `null` ; obligatoire si `incertaine` (sauf pour un oui ou non) |
| `appui` | extrait **exact** de la fiche, ou `null` |
| `motif` | pourquoi cette option plutôt qu'une autre, en une phrase (400 caractères au plus) |

- `appui` et `motif` sont obligatoires pour une condition à `oui` et pour toute réponse qui n'est pas dans `par_defaut`.
- `motif` est aussi obligatoire quand tu n'es pas sûr et quand tu t'abstiens.
- Un extrait coupé s'écrit avec `[…]`. Il se copie depuis un seul champ de la fiche.
- `indetermine` : le texte ne permet pas de choisir, même en gardant l'option la plus défendable. Le motif dit ce qui bloque. Une difficulté ordinaire est une réponse `incertaine`, pas une abstention.

Puis, pour la fiche entière :

- `extraction` : `saine` ; `douteuse` si le titre ou la description dit autre chose que la citation, la complète ou mélange deux mesures ; `inexploitable` si on ne comprend pas la mesure. Avec un motif. Cela ne change pas ta réponse au questionnaire, qui porte sur le texte tel quel.
- `texte_suffisant` : `oui`, `en_partie` ou `non` ; `manque` dit quelle information aurait changé ou assuré une réponse.
- `auteur_reconnu` : `true` si tu as reconnu l'auteur malgré toi. Ne le nomme pas.
- `remarque` : ce que les champs ne permettent pas de dire, sinon `null`.

Forme d'une réponse (les valeurs sont à remplacer) :

```json
"<clé de la question>": {"reponse": "<clé d'option>", "certitude": "probable", "autre_possible": "<clé d'option ou null>",
                          "appui": "<mots copiés de la fiche>", "motif": "<une phrase>"}
```

## Rendre et sceller

1. Copie le gabarit hors de ce dossier, sous un nom à toi. Remplis `juge` (`dot` ou `claude`) et `modele` (nom exact et niveau de raisonnement). Une question qui ne se pose pas peut rester vide ou valoir `null`.
2. Contrôle : `python verifier.py verifier lots/<lot>.json <ton-retour>.json`. Corrige les erreurs de format. Ne change pas un jugement pour satisfaire le contrôle : trouve le bon extrait, ou abstiens-toi.
3. Scelle : `python verifier.py sceller lots/<lot>.json <ton-retour>.json`. Cela dépose dans `sceaux/` l'empreinte du fichier, sans aucune réponse. Un retour scellé ne se modifie plus.
4. Garde ton retour chez toi. Il ne s'échange que lorsque les deux sceaux sont déposés.

Dans ton message de fin, dis seulement que le lot est scellé et donne l'empreinte. Ne résume pas tes réponses.
