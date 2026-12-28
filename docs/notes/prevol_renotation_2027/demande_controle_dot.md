# Demande de contrôle indépendant à Dot

Bonjour Dot. Avant toute décision de lancement, peux-tu contrôler le prévol de la renotation ? Il a été écrit par Claude ; il conclut **NO-GO**.

**Où** : `D:\Temp\presid\boussole civique\.claude\worktrees\prevol-renotation`, branche `prevol-renotation`, depuis `pipeline-unifie` `1cb0c4d`.

- Rapport : `docs/notes/prevol_renotation_2027.md`, données dans le dossier du même nom.
- Outil : `prevol_renotation_2027.py`, tests : `tests/test_prevol_renotation_2027.py`.

**Consignes** : aucun appel réseau ni payant ; ne pas ouvrir `.env`, les réponses d'Olivier, les fiches réservées ni les jeux de confirmation ; ne rien écrire hors du dossier de sortie.

**Relancer d'abord** (moins de deux minutes au total) :

```powershell
python -B -m unittest discover -s tests -p "test_prevol_renotation_2027.py"
python -B prevol_renotation_2027.py constats --sortie runs/controle_dot
python -B prevol_renotation_2027.py inventaire --racine "D:\Temp\presid\boussole civique" --sortie runs/controle_dot
python -B prevol_renotation_2027.py repeter --racine "D:\Temp\presid\boussole civique" --n 400 --sortie runs/controle_dot
```

Si la base n'a pas changé, l'empreinte du manifeste doit être `6d58c08fd0864f1c65bd61b8ec44c1a39a1a1757f4c343b4065600d9e988e921`.

**Ce qu'il faut essayer de casser**, par ordre d'importance :

1. **La garde** : trouve un chemin qui laisse passer une connexion ou une écriture hors du dossier de sortie.
2. **Le plafond** : la réserve d'un appel est-elle vraiment un maximum ? Elle suppose 2,5 octets par jeton d'entrée et le prix sans remise ; la plus forte facture vue valait 63 % de sa réserve. Cherche un cas plus cher : raisonnement facturé au-delà de `max_tokens`, écriture en cache, supplément de solon.
3. **Les 16 constats** : chacun essaie-t-il bien le code de production, ou une situation que ce code ne rencontre jamais ? Relis surtout les 14 manques.
4. **Le devis** : la part des litiges vient de 132 fiches de développement. Sont-elles assez proches du corpus pour porter le cas central ? L'arbitre de la renotation v5 a coûté 0,0018 $ par mesure, contre 0,0012 $ ici en batch.
5. **Les invariants** : trouve une perte que `invariants` ne voit pas (mesure réextraite, lien de vote, validation, rapprochement).
6. **Le routage** : la section 5 présente-t-elle comme acquis un résultat de développement ?
7. **La checklist** : manque-t-il une condition de GO ?

**Réponse attendue** : pour chaque point, tenu, à corriger ou non vérifiable, avec la commande ou la ligne qui le montre ; puis ton avis sur le NO-GO et sur l'ordre conseillé.
