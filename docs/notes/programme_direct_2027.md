# Programmes annotés « en direct » : essai et comparaison (27 décembre 2026)

Branche `programme-direct`, partie de `120ae13`. Rien n'est changé par défaut, rien n'est publié.

## En bref

| Question | Réponse |
|---|---|
| Le navigateur retrouve-t-il seul les citations ? | Oui : 563 passages sur 563, dans 8 documents, mot pour mot |
| Au même endroit que les places préparées ? | Oui : pages web identiques ; PDF à moins d'un pixel dans 90 % des cas, 3,5 au pire |
| Le PDF d'origine est-il plus lisible ? | Oui : texte net à tous les zooms, mots sélectionnables |
| Est-il plus rapide ? | Non : 2 à 4 fois plus lent à s'afficher, et très lourd si le PDF contient de grandes images |

**Recommandation.** Adopter l'ancrage en direct pour les pages web et la vue « Texte ». Garder les images pour les PDF, et proposer le PDF d'origine en option sur ordinateur, pas au téléphone.

## Essayer

```powershell
python .\serveur_constellation_2027.py --port 8032 --sans-contributions --programmes --programmes-direct "D:\Temp\presid\boussole civique" --recherche-de "D:\Temp\presid\boussole civique"
```

La barre « Essai » passe de « Préparés » à « En direct » (`moteur=direct` dans l'adresse) en gardant ce qu'on lisait. Sans `--programmes-direct`, le serveur envoie la même page qu'avant et les adresses de l'essai répondent « introuvable » ; `programme.js` contient les branchements, inactifs.

## Comment ça marche

1. **Ce que reçoit le navigateur.** La citation, sa page et 90 caractères de chaque côté. Aucune place préparée, aucun repère dans la page archivée.
2. **L'index** (`web/programme_direct/ancrage.js`). Le texte affiché devient une suite de lettres sans espaces, et chaque lettre garde l'endroit d'où elle vient. Ligatures, espaces, retours à la ligne, tirets invisibles, accents composés et balises ne gênent plus.
3. **La recherche.** Les mots exacts, une seule fois. S'ils figurent plusieurs fois, l'entourage exact doit désigner une seule place. Un mot coupé en bout de ligne est essayé en second.
4. **Le contour.** Mesuré sur les lettres trouvées, tracé par `programme_formes.js`, refait à chaque changement de taille.
5. **Le PDF** (`web/programme_direct/pdf.js`). PDF.js 6.5.438 lit le fichier archivé par tranches et dessine les pages proches de l'écran. Les liens, formulaires et scripts du PDF ne sont pas activés.

Pas de contour, et la raison écrite dans la fiche, quand : la citation est introuvable ; le passage a changé (l'entourage est là, pas les mots) ; les mêmes mots figurent plusieurs fois sans rien qui les distingue ; la page n'a pas de texte (scan) ; le texte est présent mais invisible, ou incliné. Aucune ressemblance n'est calculée.

Si le navigateur ne sait pas lire le PDF, la page revient aux images et aux places préparées, et le dit.

## Exactitude

Contours « en direct » comparés à ceux de la V4, fenêtre de 1 500 px. Le recouvrement est la part commune des deux surfaces.

| Document | Passages retrouvés | Contours comparés | Recouvrement le plus faible | Écart de bord maximal |
|---|---|---|---|---|
| Villepin, page web | 30 / 30 | 30 | 100 % | 0 px |
| Retailleau, page web | 63 / 63 | 63 | 100 % | 0 px |
| Mélenchon, page web (644981) | 101 / 101 | 101 | 100 % | 0 px |
| Mélenchon, page web (1e54e3) | 41 / 41 | 41 | 100 % | 0 px |
| Attal, page web | 1 / 1 | 1 | 100 % | 0 px |
| Dupont-Aignan, PDF 5 pages | 41 / 41 | 41 | 99,9 % | 0,4 px |
| Le Pen, PDF 12 pages | 106 / 106 | 106 | 98,0 % | 3,5 px |
| Attal, PDF 66 pages (ajouté pour l'essai) | 180 / 180 | 178 | 99,2 % | 2,7 px |

- Aucun contour manquant, aucun en trop. Même résultat en vue « Texte », à 390 px de large et au zoom 150 %, sur les documents essayés.
- 560 passages n'ont qu'une place possible ; 3, chez Retailleau, sont départagés par leur entourage.
- La proposition à cheval sur deux pages (`m-attal-0178`, p. 37 et 38) a ses deux morceaux.
- L'écart restant sur les PDF vient de PDF.js, qui donne la place d'une ligne et non de chaque lettre. Il est recalculé avec les largeurs de la police.
- Index et recherche : moins de 10 ms par document.

**Quand le document change.** Citations d'une version archivée cherchées dans la dernière version archivée de la même adresse : 140 couples, 5 245 citations, sur le texte collecté.

| Résultat | Citations | Part |
|---|---|---|
| Retrouvées mot pour mot | 4 749 | 90,5 % |
| Passage modifié, sans contour | 251 | 4,8 % |
| Introuvables, sans contour | 245 | 4,7 % |

C'est le principal gain : aujourd'hui, une nouvelle version demande de tout préparer à nouveau.

## Poids et vitesse des PDF

Temps jusqu'à la page demandée, avec la proposition gardée. Ordinateur : serveur local, sans ralentissement. Téléphone simulé : 10 Mbit/s, 80 ms de latence, processeur quatre fois plus lent ; deux mesures.

| PDF | Images, ordinateur | Direct, ordinateur | Images, téléphone | Direct, téléphone |
|---|---|---|---|---|
| Attal, 66 pages | 0,6 s | 1,1 s | 2,0 s | 3,6 à 4,8 s |
| Dupont-Aignan | 0,4 à 0,6 s | 0,8 à 1,1 s | 2,2 s | 4,7 à 7,0 s |
| Le Pen | 0,4 à 0,6 s | 1,5 à 1,7 s | 3,8 s | 13 à 15 s |

| Données reçues, document entier, ordinateur | Images | PDF d'origine |
|---|---|---|
| Attal, 66 pages | 8,7 Mo | 1,3 Mo |
| Dupont-Aignan | 1,0 Mo | 5,7 Mo |
| Le Pen | 2,3 Mo | 21,6 Mo |

À la première visite s'ajoutent 0,5 Mo pour PDF.js (0,6 Mo pour Le Pen). L'export de l'Atlas (4,6 Mo) est le même dans les deux cas.

- **Défilement.** Les images restent à 60 images par seconde. En direct, la médiane est la même, avec des à-coups de 0,1 à 0,2 s. En défilant vite dans Le Pen, l'écran attend le dessin les trois quarts du temps : ses pages sont de grandes images JPEG 2000.
- **Netteté.** Équivalente à 100 %. À 250 %, le PDF d'origine reste net quand l'image devient floue (nettement chez Attal, peu chez Le Pen).

## Ce que l'essai ne dit pas

- Les deux méthodes partent des mêmes citations : la comparaison vérifie la place, pas le choix de la citation.
- Mesuré dans Chromium sans carte graphique, téléphone simulé. Ni Safari, ni Firefox, ni un vrai téléphone.
- Aucun PDF scanné dans la liste : ce cas n'est vérifié que sur un fichier fabriqué.
- Le test entre versions porte sur le texte collecté, pas sur les pages affichées.
- **Droits.** Servir le PDF d'origine, c'est redistribuer le fichier entier. L'essai refuse `--proxy` et `--reseau`, comme la rubrique. Voir [les droits](programme_augmente_droits_2027.md).

## Sécurité

- Fichiers de l'essai : liste fermée. PDF : seulement ceux de la liste, relus par SHA-256 ; un octet changé et le fichier est refusé.
- PDF.js vient du paquet officiel `pdfjs-dist` de Mozilla (Apache 2.0), non modifié. Empreintes dans `PROVENANCE.json`, vérifiées par un test.
- Seul son fil de travail peut compiler du WebAssembly, pour les images JPEG 2000. La page garde sa règle d'origine.

## Fichiers

`web/programme_direct/` (moteur, lecteur, styles, PDF.js), `programmes_site_2027.py` (adresses `/programme/direct/…`), branchements dans `programme.js` (`DIRECT`, `d.direct`), `tests/test_programme_direct_2027.py` (17 tests). Pour retirer l'essai, abandonner la branche. Captures et scripts de mesure, hors de git : `runs/programme_direct_2026-12-27/`.
