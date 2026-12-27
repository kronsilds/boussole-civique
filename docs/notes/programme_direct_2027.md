# Programmes annotés « en direct » : essai et comparaison (27 décembre 2026)

Branche `programme-direct`, partie de `120ae13`. Rien n'est changé par défaut, rien n'est publié.

**Retenu pour cette variante locale (« option B »).** Pages web et vue « Texte » : le navigateur situe les citations. PDF : les images et les places préparées, comme aujourd'hui, avec le bouton « PDF d'origine » en plus sur ordinateur. Les contours ont une [nouvelle finition](#finition-des-contours). La page ordinaire de la branche `programme-augmente` ne change pas.

## En bref

| Question | Réponse |
|---|---|
| Le navigateur retrouve-t-il seul les citations ? | Oui : 562 passages sur 563, dans 8 documents. Le dernier est refusé exprès (voir « Exactitude ») |
| Au même endroit que les places préparées ? | Oui : pages web identiques ; PDF à moins d'un pixel dans 90 % des cas, 3,5 au pire |
| Le PDF d'origine est-il plus lisible ? | Oui : texte net à tous les zooms, mots sélectionnables |
| Est-il plus rapide ? | Non : 2 à 4 fois plus lent à s'afficher, et très lourd si le PDF contient de grandes images |

## Essayer

```powershell
python .\serveur_constellation_2027.py --port 8032 --sans-contributions --programmes --programmes-direct "D:\Temp\presid\boussole civique" --recherche-de "D:\Temp\presid\boussole civique"
```

Avec cette option, « En direct » est le réglage de départ. La barre « Essai » donne la page ordinaire avec « Préparés » (`moteur=prepare`), en gardant ce qu'on lisait. `pdf=original` ouvre le PDF d'origine (`pdfB` à droite en miroir) ; un téléphone l'ignore et garde les images. `finition=voile` ou `finition=brute` change le tracé des contours. Sans `--programmes-direct`, le serveur envoie la même page qu'avant et les adresses de l'essai répondent « introuvable » ; `programme.js` contient les branchements, inactifs.

## Comment ça marche

1. **Ce que reçoit le navigateur.** La citation, sa page et 90 caractères de chaque côté. Aucune place préparée, aucun repère dans la page archivée.
2. **L'index** (`web/programme_direct/ancrage.js`). Le texte affiché devient une suite de lettres sans espaces, et chaque lettre garde l'endroit d'où elle vient. Ligatures, espaces, retours à la ligne, tirets invisibles, accents composés et balises ne gênent plus.
3. **La recherche.** Toutes les places où les mêmes lettres se suivent, sans plafond, y compris celles où un mot est coupé en bout de ligne. Puis les limites de mots sont comparées (« pas sage » n'est pas « passage », « 3 5 » n'est pas « 35 », « 10² » n'est pas « 102 »), et les deux bouts doivent tomber entre deux mots. S'il reste plusieurs places, l'entourage exact doit en désigner une seule.
4. **Le contour.** Mesuré sur les lettres trouvées, tracé par `programme_formes.js`, refait à chaque changement de taille.
5. **Le PDF** (`web/programme_direct/pdf.js`). PDF.js 6.5.438 lit le fichier archivé par tranches et dessine les pages proches de l'écran. Les liens, formulaires et scripts du PDF ne sont pas activés.

Le résultat dit ce qui a été vérifié. **« À l'identique »** : mêmes caractères, aux espaces près. **« À la typographie près »** : mêmes mots, écrits autrement (apostrophe, tiret, ligature, accent composé, mot coupé en bout de ligne). La barre compte les deux à part. Si les mots sont là mais que leur entourage a changé, la fiche le dit.

Pas de contour, et la raison écrite dans la fiche, quand : la citation est introuvable ; les lettres y sont mais pas les mêmes mots ; le passage a changé (l'entourage est là, pas les mots) ; les mêmes mots figurent plusieurs fois sans rien qui les distingue ; la page n'a pas de texte (scan) ; le texte est présent mais invisible, ou incliné. Aucune ressemblance n'est calculée.

**Texte caché dans un PDF.** Le contrôle compare les pixels de la page dessinée à l'endroit des mots. C'est un indice, pas une garantie : un mot recouvert par une image chargée peut passer pour visible, un mot très pâle pour absent. La fiche parle donc d'un « contrôle automatique ».

Si le navigateur ne sait pas lire le PDF, la page revient aux images et aux places préparées, et le dit.

## Exactitude

Contours « en direct » comparés à ceux de la V4, fenêtre de 1 500 px, tracés tous deux sans finition. Pour les PDF, c'est l'original dessiné ; leurs images gardent les places de la V4, au centième. Le recouvrement est la part commune des deux surfaces.

| Document | Passages retrouvés | Contours comparés | Recouvrement le plus faible | Écart de bord maximal |
|---|---|---|---|---|
| Villepin, page web | 30 / 30 | 30 | 100 % | 0 px |
| Retailleau, page web | 63 / 63 | 63 | 100 % | 0 px |
| Mélenchon, page web (644981) | 101 / 101 | 101 | 100 % | 0 px |
| Mélenchon, page web (1e54e3) | 41 / 41 | 41 | 100 % | 0 px |
| Attal, page web | 1 / 1 | 1 | 100 % | 0 px |
| Dupont-Aignan, PDF 5 pages | 41 / 41 | 41 | 99,9 % | 0,4 px |
| Le Pen, PDF 12 pages | 105 / 106 | 105 | 98,0 % | 3,5 px |
| Attal, PDF 66 pages (ajouté pour l'essai) | 180 / 180 | 178 | 99,2 % | 2,7 px |

- Un contour manque, aucun en trop. La citation collectée de `m-le-pen-0524` contient « l'É tat », avec une espace que le PDF dessiné n'a pas : les limites de mots diffèrent, donc pas de contour dans « PDF d'origine », et la fiche le dit. Il est bien là en « Page » et en « Texte ».
- Même résultat en vue « Texte », à 390 px de large et au zoom 150 %, sur les documents essayés.
- Tous sont retrouvés à l'identique. Trois, chez Retailleau, figurent en double et sont départagés par leur entourage.
- La proposition à cheval sur deux pages (`m-attal-0178`, p. 37 et 38) a ses deux morceaux.
- L'écart restant sur les PDF vient de PDF.js, qui donne la place d'une ligne et non de chaque lettre. Il est recalculé avec les largeurs de la police.
- Index et recherche : moins de 10 ms par document.

**Quand le document change.** Citations d'une version archivée cherchées dans la dernière version archivée de la même adresse : 140 couples, 5 245 citations, sur le texte collecté.

| Résultat | Citations | Part |
|---|---|---|
| Retrouvées à l'identique | 4 690 | 89,4 % |
| Retrouvées à la typographie près | 57 | 1,1 % |
| Passage modifié, sans contour | 251 | 4,8 % |
| Introuvables, sans contour | 245 | 4,7 % |
| Mêmes lettres, autres mots, sans contour | 2 | 0,04 % |

Parmi les citations retrouvées, 250 ont un entourage différent : les mots n'ont pas bougé, mais ce qui les précède ou les suit a changé. La fiche le signale, car le sens peut en dépendre.

C'est le principal gain : aujourd'hui, une nouvelle version demande de tout préparer à nouveau.

## Finition des contours

Demande d'Olivier : des contours arrondis, avec un brin de couleur. Deux variantes ont été comparées sur les mêmes pages.

| Variante | Au repos | Lecture | Choix |
|---|---|---|---|
| **Filet** | teinte à 8 %, filet fin | filet plein, étoile | retenue |
| Voile (`finition=voile`) | teinte à 14 %, sans filet | comme « Filet » | écartée |

« Voile » est plus calme sur une page aérée. Mais deux propositions qui se suivent s'y confondent, et l'aplat rappelle le surligneur.

- **Forme.** Une citation, une forme : les lignes se rejoignent, les coins sont arrondis, les petits décalages de bout de ligne s'effacent. Le début et la fin restent au mot près. Quand une citation finit une ligne et commence la suivante sans se toucher, un fil relie les deux morceaux.
- **Couleur.** Celle du candidat, comme son étoile, mêlée à l'encre pour rester lisible. Le contour lu garde un contraste d'au moins 3 pour 1 avec tous les candidats, en clair et en sombre (vérifié par un test).
- **Miroir.** Dans B, les couleurs, les signes et les tirets de relation sont inchangés. La couleur du candidat s'y efface dès qu'une relation s'affiche.
- **Mêmes mots, plusieurs propositions.** Leur fond n'est peint qu'une fois. Sinon la teinte s'additionnait et ressemblait à une nuance qui voudrait dire quelque chose.
- **Mouvement.** Un fondu de 0,18 s, et l'étoile trace le contour une fois quand on le garde. Rien ne bouge si le système demande moins de mouvement.

**Un mot voisin peut-il se retrouver dans la forme ?** Mesuré : pour chaque contour, les mots dont le centre tombe dedans, avant et après l'arrondi. Aucune différence sur les 325 contours des trois PDF entiers, ni sur les pages web et les textes essayés (de 390 à 1 500 px, zoom 100 et 150 %). Cette mesure a trouvé un défaut, corrigé : une proposition faite de deux citations comblait la phrase qui les sépare. Dans un PDF, deux paragraphes éloignés d'une même citation restent deux formes, car un intertitre peut être posé entre eux.

## Poids et vitesse des PDF

Ces chiffres datent du premier essai, quand le PDF d'origine s'affichait d'office. Ils expliquent pourquoi les images restent le réglage de départ.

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
- Vitesses mesurées dans Chromium sans carte graphique, téléphone simulé.
- Firefox 155 et WebKit 27.2 (le moteur de Safari), versions de test déjà installées sur ce PC : les cinq vues essayées donnent les mêmes comptes, sans erreur ni requête extérieure ; dans Firefox, survol et clic à la vraie souris vérifiés. Pas essayé dans Safari, ni sur un vrai téléphone.
- Aucun PDF scanné dans la liste : ce cas n'est vérifié que sur un fichier fabriqué.
- Le test entre versions porte sur le texte collecté, pas sur les pages affichées.
- **Droits.** Servir le PDF d'origine, c'est redistribuer le fichier entier. L'essai refuse `--proxy` et `--reseau`, comme la rubrique. Voir [les droits](programme_augmente_droits_2027.md).

## Sécurité

- Fichiers de l'essai : liste fermée. PDF : seulement ceux de la liste, relus par SHA-256 ; un octet changé et le fichier est refusé.
- PDF.js vient du paquet officiel `pdfjs-dist` de Mozilla (Apache 2.0), non modifié. Empreintes dans `PROVENANCE.json`, vérifiées par un test.
- Seul son fil de travail peut compiler du WebAssembly, pour les images JPEG 2000. La page garde sa règle d'origine.

## Fichiers

`web/programme_direct/` (moteur, lecteur, finition des contours, styles, PDF.js), `programmes_site_2027.py` (adresses `/programme/direct/…`), branchements dans `programme.js` (`DIRECT`, `d.direct`), `tests/test_programme_direct_2027.py` (31 tests). Pour retirer l'essai, abandonner la branche. Captures (avant et après dans `contours/`) et scripts de mesure, hors de git : `runs/programme_direct_2026-12-27/`.
