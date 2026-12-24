# Tableaux des documents : rapport du chantier (2026-12-23)

Branche `tableaux-extraction`, partie de `pipeline-unifie` (`3ca9a55`) et fusionnée en local le 2026-12-23. Rien n'est poussé ni publié. Aucun appel payant.
**Les trois réglages sont éteints** (`donnees/tableaux_2027.json`) : la fusion ne change ni l'export, ni les requêtes, ni les clés.

## Le problème et le résultat

La fiche `m-dupont-aignan-0905` montrait « … 20 20 Éradiquer les escroqueries à la TVA 5 7 10 10 10 … ». Le PDF contient un tableau ; la
collecte n'en gardait que les mots, à la suite. Il est maintenant relu dans le PDF d'origine et rangé à côté du texte, qui ne change pas.

![Avant et après sur ordinateur](tableaux_2027/avant_apres_0905_ecran.png)

- Les 7 lignes et 35 montants de la page 5 sont ceux du PDF. La hiérarchie vient des sommes et des fonds de ligne : le total réunit quatre
  lignes, « grande fraude fiscale et TVA » en réunit deux.
- La phrase citée reste la citation, mot pour mot, seule surlignée.
- Le titre « 40 milliards de recettes supplémentaires » est dessiné dans le PDF : aucun programme ne peut le lire comme du texte. Il a été lu
  sur l'image et enregistré comme tel ; confirmé par Olivier le 2026-12-23.
- Le document se contredit sur la taxe sur les données : 2 Md€ en 2027–28 dans le tableau, « 1Md dès 2027 » dans la phrase. Les deux restent
  affichés tels quels.

Autres images : [téléphones, clair et sombre](tableaux_2027/avant_apres_0905_telephone.png),
[citation prise dans un tableau](tableaux_2027/avant_apres_0912_citation.png). Requête envoyée à Haiku :
[avant et après](tableaux_2027/requete_avant_apres.md).

## Audit du corpus

Registre complet : [audit_tableaux_2027.json](audit_tableaux_2027.json) (page, méthode, état, confiance, provenance, fiches touchées). Constats
faits en regardant les pages : [audit_tableaux_2027_images.json](audit_tableaux_2027_images.json). 472 contenus lus, dont 2 483 pages de PDF.

**Confirmé** (page ou code de la page regardé, par Claude ; pas encore par une personne)

| Objet | Nombre | Ce qui est fait |
| --- | --- | --- |
| Tableaux lus avec certitude | 28, dans 11 documents | utilisables ; les 28 comparés case par case, aucun écart |
| Vrais tableaux non lus avec certitude | 13 pages | en file de contrôle, jamais affichés ni envoyés comme tableaux |
| Graphiques | 21 pages | signalés : ce sont des données, pas des tableaux |
| Cartes et listes de chiffres | 5 pages | signalées |
| Sommaires, numéros de points, mentions légales, mots croisés, encadrés | 50 pages environ | reconnus comme faux positifs |
| Bandeau de la Web Archive pris pour un tableau | 1 page | seul vrai parasite trouvé parmi les grilles |

Les 28 tableaux : Dupont-Aignan 12, Retailleau 5, Roussel 4, Le Pen 2, Tondelier 2, Philippot 2, Ruffin 1.

Les 13 pages à reprendre à la main : Mélenchon `004ac331` p. 16 et `8c89a1c7` p. 23 ; Le Pen `efd69a11` p. 12, `5ddaa58e` p. 7, `86140707` p. 4 et
`58c6eda9` p. 11 (police illisible) ; Ruffin `bd91c0f2` p. 18, 19, 30 et 59 ; Retailleau `6c5c51c3` p. 47, `063a2d2f` p. 10 et 30.

**Estimé**

- *Tableaux oubliés* : aucun sur 36 pages tirées au hasard hors du registre, ni sur les pages les plus chargées en nombres, vues en miniature.
  36 pages sur 2 380 n'excluent pas un oubli sur 12 pages : c'est un sondage, pas une preuve.
- *Repérage de Dot* (4 entiers ou plus à la suite) : je retrouve 60 pages dans 28 documents, contre 64 et 31 annoncées ; je n'ai pas expliqué
  l'écart. 18 de ces pages seulement portent une grille : ce filtre trouve surtout des sommaires et des graphiques.

**Fiches touchées** : 150 mesures actives citent un tableau lu avec certitude, dont 14 seulement dans le registre d'Astra. Affichage allumé,
138 propositions publiées reçoivent un tableau et 23 la mention d'un tableau incertain.

**Les fiches déjà publiées sont-elles justes ?** Pour les 123 qui citent une ligne de tableau, tous les montants et toutes les années du titre et
du résumé se retrouvent dans le document ; une seule fiche convertit (0,150 Md€ écrit « 150 millions »). Le défaut était dans l'affichage du
passage, pas dans les montants. Restent cinq lignes de Dupont-Aignan publiées en même temps que leurs composantes, à juger : `0913` (avec `0912`,
`0706`), `0922` (`0923`, `0924`, `0925`), `0932` (`0933`, `1046`), `0943` (`1047`, `0944`, `0945`), `0947` (`0948`, `0949`).

## Comment c'est lu

- **PDF** : pdfplumber (licence MIT, seule dépendance ajoutée) donne traits, fonds et position des mots. pypdf reste la source du texte.
- **HTML** : balises `table`, `th`, `td`, `tr`, avec `rowspan` et `colspan`, y compris un tableau écrit en HTML échappé.
- **Un tableau n'est sûr que si** ses cases, remises bout à bout, redonnent le texte collecté dans le même ordre. Chaque case garde sa place exacte.
- **Rien n'est deviné** : une somme fausse n'est ni corrigée ni affirmée ; une case vide reste vide ; un montant fusionné n'est écrit qu'une fois.
- Rangement : `corpus_programmes/tableaux/<contenu>.json`. Ni le document brut, ni le texte, ni les offsets, ni les identifiants ne bougent.

## Migration à blanc

`tableaux migrer --ecrire` lancé sur une copie complète, environ 32 s : manifeste, textes, extractions et documents bruts identiques, empreintes
comparées avant et après. Export allumé : 161 lignes changent, dans les seuls champs du passage et du tableau ; environ 33 Ko de plus. Export
allumé puis éteint : identique à celui de production, date de calcul mise à part.

## Protection de Haiku

- Seuls les morceaux qui contiennent un tableau sûr changent : **19 sur 824**. Les 805 autres gardent requête et clé, à l'octet près.
- Le réglage `nouveaux` ne refait **aucun** morceau déjà payé. `tous` en referait 19, pour environ 0,07 $.
- Mettre la consigne dans le prompt commun aurait invalidé les 824 morceaux, soit environ 3,2 $ et tout le corpus à réintégrer : écarté.
- Une proposition tirée d'un tableau nomme sa ligne, ses colonnes, ses valeurs et son unité. Un écart l'envoie en file de contrôle avec son motif.

## Échantillon pour les lecteurs q2 (préparé, pas lancé)

`tableaux echantillon --sortie …` : 40 mesures, 7 candidats, moitié citations de tableau, moitié prose, et 10 témoins. Trois passages masqués par
mesure :

- **A** : celui d'aujourd'hui ;
- **B** : les mêmes mots, en colonnes ; A contre B mesure le format seul ;
- **C** : le tableau entier, avec titre, unité et lignes que la fenêtre coupait ; B contre C mesure le fond. 21 des 40 passages sont coupés.

A est lu deux fois, pour connaître le bruit. En tout 360 appels de lecteurs, environ 0,38 $, plus l'arbitre : environ 0,14 $ s'il est appelé autant
que dans la base, 0,90 $ au plus. À relever : accord des lecteurs, « chiffrée » et montant contre le tableau, blocs ouverts, part arbitrée, coût.

## Limites

- Les colonnes sans traits verticaux sont signalées, pas reconstituées. Un PDF scanné ou lu par OCR n'a pas de géométrie : signalé aussi.
- Une proposition dont le montant vient de la prose n'est comparée qu'aux tableaux de son morceau.
- « Par an » n'est pas contrôlé : aucun tableau ne dit si un montant est annuel ou cumulé.
- Une conversion exacte (0,150 Md€ en 150 millions) est écartée elle aussi : la consigne l'interdit.
- Le tableau de bord local n'affiche pas les tableaux.
- Haiku n'a pas été appelé : son respect de la nouvelle consigne reste à mesurer.

## Tests

639 tests, tous passés : 38 sur la lecture, l'extraction, l'affichage et la commande, 8 dans un vrai navigateur (1 440, 390 et 320 px, clavier,
noms masqués). Sans pdfplumber, 34 sont sautés et le reste passe. À refaire :

```powershell
python -m unittest discover -s tests
```

## Mise en service, étape par étape

Chaque étape attend une validation. Revenir à `false` ou `non` suffit pour revenir en arrière.

1. Fusion locale faite le 2026-12-23 : rien ne change encore. Confirmer le titre de la page 5.
2. `python -m pip install -r requirements.txt`, puis `python .\boussole_2027.py tableaux migrer --ecrire` (gratuit).
3. `affichage: true`, `python .\boussole_2027.py etape export`, relire en local, puis publier.
4. `collecte: true` et `extraction: "nouveaux"` : les prochains documents sont protégés, sans rien repayer. À faire avec un premier document
   nouveau sous plafond, et `tableaux controle` ensuite.
5. Lancer l'échantillon q2, sous plafond, avant de changer le passage des lecteurs.

## Avec q2-v8

- La fusion à blanc donne les cinq mêmes conflits avec et sans cette branche (`CLAUDE.md`, `SUIVI_PROJET.md`, `fiche.js`, `texte_lecture_2027.py` et son
  test), une zone chacun dans les trois premiers. Aucun conflit ajouté.
- `contexte_2027.py`, `base_2027.py`, le questionnaire, les étalons et les entrées figées de la relecture humaine ne sont pas touchés.
- Ordre conseillé : terminer et fusionner q2-v8, puis fusionner cette branche. Le passage des lecteurs ne change qu'après l'échantillon.
- Si les lecteurs reçoivent un jour les tableaux, les poser **après** `lecture(...)` : le nettoyage des folios de la v8 ne doit pas passer sur des
  colonnes de nombres. Seules les mesures touchées changeraient de clé de cache.
