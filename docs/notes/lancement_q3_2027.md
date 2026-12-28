# Lancer la renotation Q3 : marche à suivre

Écrite le 28 décembre 2026. **Rien n'est lancé.** Accord d'Olivier : 15 $ au plus, au total. Chaque passage payant demande encore son « oui ».

Le plafond du programme est compté **par campagne**. Le premier lot et le passage complet en font deux : les 15 $ sont donc partagés.

| Dépense | Plafond | Attendu |
|---|---|---|
| Premier lot, 200 propositions | 1,00 $ | 0,15 $ |
| Passage complet, 15 428 autres | 13,80 $ | 11,80 $ |
| Sujets et réponses des propositions qui paraissent | 0,20 $ | 0,09 $ |
| **Total** | **15,00 $** | **12,00 $** |

Cas haut du devis : 21 $. Dans ce cas le programme s'arrête à son plafond, garde tout ce qui est payé, et Olivier décide.

## Avant le jour du lancement

- [ ] Olivier relit les 34 fiches du tri.
- [ ] **Tri à corriger avant de l'appliquer.** Le contrôle du 28 décembre a trouvé des engagements perdus et des doubles comptes. Constats à ouvrir après la relecture : `D:\Temp\tri-q3-2026-12-28\controle-conservation\constats_apres_relecture.md`. Olivier tranche, puis le contrôle est refait sur une copie.
- [ ] Reprendre `pipeline-unifie` dans `grille-q3` (l'extension de navigateur y est entrée depuis), puis rejouer tous les tests. Essayé à blanc le 28 décembre avec `054ed46` : aucun conflit, 1 188 tests réussis sur le résultat, aucune branche modifiée. À refaire si l'une des deux avance. Les tests de l'extension demandent le Chromium de Playwright : le Chrome ordinaire refuse de la charger.
- [ ] Olivier vérifie ses soldes : 10 $ chez CheaperInference, 3 $ chez OpenRouter ; 18 $ et 4 $ dans le cas haut.
- [ ] Remises affichées jusqu'au 4 janvier 2027, vers 1 h 50 à Paris. Le passage complet dure de 18 à 22 heures : partir **le 2 janvier au plus tard**. Après, environ 6 $ de plus, donc plafond à revoir.

## 1. Préparer (gratuit)

Fermer le tableau de bord (port 8765). Aucune collecte, aucune décision dans la base jusqu'à la fin.

Olivier met ces quatre lignes dans le `.env` du dossier principal :

```
BOUSSOLE_MODELE_LECTEUR1=ci/pplx-decider-v1.2
BOUSSOLE_MODELE_LECTEUR2=ci/jev-1.16.0
BOUSSOLE_MODELE_ARBITRE=meta/muse-ember-1.1
BOUSSOLE_EFFORT_ARBITRE=low
```

La renotation part du dossier principal, pas de la copie de travail : c'est là que sont les clés. Fusion locale d'abord, sans envoi ni publication. Les deux branches ont avancé chacune de leur côté : `--ff-only` ne marche qu'après la reprise de `pipeline-unifie` dans `grille-q3`.

```powershell
python .\tri_q3_2027.py preparer D:\Temp\tri-q3-2026-12-28\decisions.json --reponses REPONSES.json   # dans la copie de travail, puis commit
git merge pipeline-unifie                         # dans la copie de travail, puis tous les tests
git merge --ff-only grille-q3                     # dans le dossier principal
python .\boussole_2027.py modeles                 # le trio doit s'afficher, origine .env
python .\prevol_renotation_2027.py constats       # 16 sur 16
python .\boussole_2027.py sauvegarder
```

Relire les prix des trois modèles, puis remplir `verifie_par` et `valable_jusqu_au` dans `donnees/contrats_appels_2027.json`. Tant qu'ils sont vides, aucun appel ne part.

## 2. Appliquer le tri (gratuit)

```powershell
python .\boussole_2027.py mise-a-jour                       # l'export repart du code actuel
python .\tri_q3_2027.py plan --racine .
python .\tri_q3_2027.py appliquer --racine .                # refusé sans les réponses d'Olivier
python .\controle_q3_2027.py tirer --racine .               # 200 propositions, graine fixée
```

Jusqu'à la fin de la renotation, l'export local montre les nouveaux textes avec leurs anciennes notes : **ne rien publier entre les deux**. Retour : `python .\tri_q3_2027.py annuler --racine .`

## 3. Premier lot (payant, 1 $ au plus)

```powershell
python .\boussole_2027.py annoter --q2 --uids runs\controle_q3_2027\lot1.txt --max-cost 1 --plafond-total 1 --simultanes 8
python .\boussole_2027.py appels etat
python .\controle_q3_2027.py page --racine .
```

Rien n'est appliqué (code 3, normal). Regarder : coût par proposition, refus 429, part envoyée à l'arbitre (attendu : 69 à 84 %), factures.

Olivier répond à 40 questions, puis :

```powershell
python .\controle_q3_2027.py bilan --racine . --reponses REPONSES.json
```

**Règle fixée d'avance** : on continue avec 3 erreurs au plus sur 40, et 2 au plus parmi les 20 où les deux lecteurs sont d'accord. Sinon, on s'arrête et on cherche pourquoi. Avec 3 % d'erreurs réelles, le lot passe 97 fois sur 100 ; avec 10 %, 42 fois ; avec 15 %, 13 fois. Ce contrôle attrape un problème général, il ne mesure pas la justesse.

## 4. Passage complet (payant, 13,80 $ au plus)

```powershell
python .\boussole_2027.py annoter --q2 --max-cost 13.8 --plafond-total 13.8 --nouvelle-campagne --simultanes 8
```

- Les 200 premières sont reprises sans être repayées (vérifié en simulation).
- Environ 104 000 appels : de 18 à 22 heures à 4 appels simultanés, sans doute la moitié à 8 si CheaperInference l'accepte. Le PC doit rester allumé, sans mise en veille.
- Après une coupure : la même commande, sans `--nouvelle-campagne`.
- Quand tout est lu, la base est copiée, vérifiée, puis changée en une fois.

## 5. Vérifier, puis publier

1. `python .\prevol_renotation_2027.py comparer AVANT.json APRES.json` : positions qui bougent, candidat par candidat.
2. `python .\boussole_2027.py sujets --max-cost 0.2` : 37 propositions sans sujet, 23 réponses à lire. Sans cela, les 37 ne comptent pas sur la carte.
3. Relire les pages Méthode et Coulisses. Ne jamais écrire que le banc a « validé » ce trio.
4. Vérifier la recherche « Sens », la carte et quelques fiches.
5. Publier seulement sur accord séparé d'Olivier.

Retour arrière à l'octet près : `python .\boussole_2027.py annoter --q2 --retour-arriere`.

## Ce qui a été répété le 28 décembre

- Tri appliqué sur une copie de la vraie base : 358 nouveaux textes, 172 anciens gardés, 37 propositions en plus, 11 laissées en suspens. Aucune autre fiche ne change, hors voisinages. Second passage refusé.
- Premier lot simulé, page de contrôle remplie sur ordinateur et à 375 px, puis passage plus large.
- 1 165 tests réussis, aucun sauté, navigateur compris ; 16 garanties sur 16 ; répétition générale avec pannes sur 60 propositions triées.
