# Consignes du juge

Tu lis des propositions de programmes politiques et tu réponds, pour chacune, à un questionnaire fermé. Un autre juge fait le même travail de son côté. Vos réponses ne seront comparées qu'une fois les deux scellées.

## Ce que tu ouvres

Seulement ce dossier, qui contient un seul lot :

- `questionnaire.json` : la règle de lecture (`regles`), 13 conditions, 36 questions, leurs options ;
- `lots/<lot>.json` : les fiches ;
- `verifier.py` : le contrôle du format, puis le sceau (Python 3.10, sans dépendance). Inutile de le lire, il suffit de le lancer.

N'ouvre rien d'autre : ni un autre dossier, ni un dépôt, ni le site, ni le web, ni une ancienne conversation. Ne cherche pas à savoir qui a écrit la proposition, d'où vient la fiche ou pourquoi elle est dans le lot. N'utilise aucun autre modèle ni aucun assistant. Ne demande pas et ne lis pas les réponses de l'autre juge.

Travaille dans une conversation neuve. Si tu te souviens d'un lot précédent ou d'une discussion sur le questionnaire, n'en tire aucune règle : seul le texte de `questionnaire.json` compte.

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

Écris ton retour dans `retour/<lot>.json`. Mets-y les 13 conditions de chaque fiche, puis seulement les questions qui se posent :

```json
{"format": "referentiel-q2-v8/retour/1", "lot": "<lot>", "empreinte_lot": "<champ empreinte du lot>",
 "juge": "<dot ou claude>", "modele": "<nom exact et niveau de raisonnement, ou « non exposé »>",
 "fiches": [{"id": "<id>", "conditions": {}, "reponses": {}, "si_ouvert": {},
             "extraction": {"etat": "", "motif": null}, "texte_suffisant": {"reponse": "", "manque": null},
             "auteur_reconnu": false, "remarque": null}]}
```

1. Contrôle : `python verifier.py verifier lots/<lot>.json retour/<lot>.json`. Corrige les erreurs de format. Ne change pas un jugement pour satisfaire le contrôle : trouve le bon extrait, ou abstiens-toi.
2. Scelle : `python verifier.py sceller lots/<lot>.json retour/<lot>.json`. Cela dépose dans `sceaux/` l'empreinte du fichier, sans aucune réponse. Un retour scellé ne se modifie plus.
3. Laisse ton retour dans ce dossier. Ne le copie nulle part et ne le montre pas.

Dans ton message de fin, dis seulement que le lot est scellé et donne l'empreinte. Ne résume pas tes réponses.
