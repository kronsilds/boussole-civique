# Consignes d'un tour de discussion

Les deux retours sont scellés. `a_discuter.json` liste les points ouverts : la réponse scellée de chaque juge, et les arguments des tours précédents s'il y en a.

Réponds à **chaque** point, une fois, sans lire l'avis que l'autre juge écrit en ce moment.

- Relis d'abord la fiche dans `lots/` et la question dans `questionnaire.json`.
- **Réponses différentes** : dis quel mot du texte ou de l'option tranche. Maintiens ou change.
- **Réponses identiques** (contrôle, ou accord incertain) : cherche d'abord l'erreur que vous pourriez faire tous les deux, et l'option qu'un lecteur attentif défendrait contre vous. Puis maintiens ou change.
- Ne change jamais pour être d'accord. L'insistance ou l'assurance de l'autre n'est pas un argument.
- `indetermine` est une bonne réponse si le texte ne permet pas de choisir. Personne ne tranchera à votre place, et un désaccord peut rester ouvert.
- N'invente pas de règle. Si la définition est en cause, dis-le dans le motif.

Écris `avis.json` à côté de `a_discuter.json` :

```json
{"<fiche>|<question>": {"reponse": "<clé d'option ou indetermine>", "certitude": "<sure, probable ou incertaine>",
                        "autre_possible": null, "appui": "<mots copiés de la fiche, ou null>", "motif": "<une phrase, obligatoire>"}}
```

Contrôle, depuis le dossier du lot : `python verifier.py avis lots/<lot>.json tour-<n>/avis.json --points tour-<n>/a_discuter.json`.

Dans ton message de fin, dis seulement que le tour est terminé. Ne résume pas tes avis.
