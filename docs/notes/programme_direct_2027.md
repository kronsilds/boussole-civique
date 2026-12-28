# Programmes annotés « en direct » : essai et comparaison (27 décembre 2026)

Branche `programme-direct`, partie de `120ae13`. Rien n'est changé par défaut, rien n'est publié.

**Retenu pour cette variante locale.** Olivier garde les contours en direct et leur tracé arrondi. Pages web : le vrai site du candidat, avec ses scripts ([page réelle](#la-page-réelle-du-candidat)) ; la page archivée et le texte restent à un clic. PDF : les images et les places préparées, avec le bouton « PDF d'origine » en plus sur ordinateur. Les contours ont une [nouvelle finition](#finition-des-contours). La page ordinaire de la branche `programme-augmente` ne change pas.

## En bref

| Question | Réponse |
|---|---|
| Le navigateur retrouve-t-il seul les citations ? | Oui : 562 passages sur 563, dans 8 documents. Le dernier est refusé exprès (voir « Exactitude ») |
| Au même endroit que les places préparées ? | Oui : pages web identiques ; PDF à moins d'un pixel dans 90 % des cas, 3,5 au pire |
| Le PDF d'origine est-il plus lisible ? | Oui : texte net à tous les zooms, mots sélectionnables |
| Est-il plus rapide ? | Non : 2 à 4 fois plus lent à s'afficher, et très lourd si le PDF contient de grandes images |

## Essayer

```powershell
python .\serveur_constellation_2027.py --port 8032 --sans-contributions --programmes --programmes-direct "D:\Temp\presid\boussole civique" --programmes-reels 8050 --recherche-de "D:\Temp\presid\boussole civique"
```

`--programmes-reels 8050` ouvre la page réelle des sites (ports 8050 à 8068, sur ce PC) ; sans cette option, tout le reste marche. `moteur=prepare` dans l'adresse rend la page ordinaire ; la barre « Essai » a été retirée, le choix étant fait. `pdf=original` ouvre le PDF d'origine (`pdfB` à droite en miroir) ; un téléphone l'ignore et garde les images. `finition=voile` ou `finition=brute` change le tracé des contours. Sans `--programmes-direct`, le serveur envoie la même page qu'avant et les adresses de l'essai répondent « introuvable » ; `programme.js` contient les branchements, inactifs.

## Comment ça marche

1. **Ce que reçoit le navigateur.** La citation, sa page et 90 caractères de chaque côté. Aucune place préparée, aucun repère dans la page archivée.
2. **L'index** (`web/programme_direct/ancrage.js`). Le texte affiché devient une suite de lettres sans espaces, et chaque lettre garde l'endroit d'où elle vient. Ligatures, espaces, retours à la ligne, tirets invisibles, accents composés et balises ne gênent plus.
3. **La recherche.** Toutes les places où les mêmes lettres se suivent, sans plafond, y compris celles où un mot est coupé en bout de ligne. Puis les limites de mots sont comparées (« pas sage » n'est pas « passage », « 3 5 » n'est pas « 35 », « 10² » n'est pas « 102 »), et les deux bouts doivent tomber entre deux mots. S'il reste plusieurs places, l'entourage exact doit en désigner une seule.
4. **Le contour.** Mesuré sur les lettres trouvées, tracé par `programme_formes.js`, refait à chaque changement de taille.
5. **Le PDF** (`web/programme_direct/pdf.js`). PDF.js 6.5.438 lit le fichier archivé par tranches et dessine les pages proches de l'écran. Les liens, formulaires et scripts du PDF ne sont pas activés.

Le résultat dit ce qui a été vérifié. **« À l'identique »** : mêmes caractères, aux espaces près. **« À la typographie près »** : mêmes mots, écrits autrement (apostrophe, tiret, ligature, accent composé, mot coupé en bout de ligne). La fiche le dit pour le second. Si les mots sont là mais que leur entourage a changé, la fiche le dit.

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

## Tous les candidats

Demande d'Olivier, le 27 décembre au soir. `python programmes_2027.py ajouter --tous` met dans la liste chaque document qui porte une proposition publiée : **508 documents, 22 candidats**. Delphine Batho n'a aucune proposition publiée, donc aucun document.

| | |
|---|---|
| Propositions publiées reliées à un document | 15 236 sur 15 252 |
| À leur place exacte dans un document préparé | 15 203 |
| Préparation (quatre processus) | 5 minutes à la dernière passe, 1,3 Go dans `donnees/programmes/` |
| Pages réelles ouvertes | 382 pages, 19 sites, 16 candidats |

- **Une entrée par document**, dans sa dernière version archivée. Une citation relevée dans une version plus ancienne y est replacée si elle s'y trouve encore mot pour mot, une seule fois ; la fiche le dit. Les autres restent avec l'ancienne version, à part (44 documents).
- **Les 16 propositions absentes** viennent d'une transcription de vidéo d'Édouard Philippe déposée à la main : elle n'a pas d'adresse publique.
- **Marine Le Pen** : le site du Rassemblement national renvoie un contrôle anti-robot. On ne le contourne pas ; ses pages web restent en version archivée.
- **Fabien Roussel, Marine Tondelier, Bernard Cazeneuve, Clara Egger, Florian Philippot** : seulement des PDF, donc pas de page réelle.

## La page réelle du candidat

Demande d'Olivier : voir la page telle qu'elle est, avec ses scripts. `relais_site_2027.py` la demande à son site, y ajoute l'agent de l'Atlas en tête, et la sert sur un port à part de ce PC. L'agent (`web/programme_direct/agent.js`) cherche les citations dans ce que la page affiche et dessine les contours dedans : ils suivent le défilement, les volets, les changements de taille.

| Site, le 27 décembre 2026 | Passages retrouvés à l'identique | Rendu |
|---|---|---|
| Villepin | 30 / 30 | complet, styles Tailwind compris |
| Retailleau | 63 / 63, tous dans des volets fermés | complet ; le bon volet s'ouvre à la demande |
| Mélenchon (deux chapitres) | 101 / 101 et 41 / 41 | complet ; menu comparé au vrai site, identique |
| Attal | 1 / 1 | complet |

**Étendu à 19 sites le soir même.** La page la plus fournie de chacun, dans Chromium : 2 466 propositions sur 2 472 ont leur contour, en 1 à 6 secondes. Douze pages essayées aussi avec le moteur de Safari : toutes s'ouvrent. L'agent ouvre maintenant un titre cliquable sans déclaration, un « Charger plus » à répétition ou une vue « Liste », jamais un bouton de formulaire ; il laisse paraître les textes que le site révèle au défilement ; et un contour reste touchable sous un lien transparent posé sur toute une carte (Ruffin). Un lien vers un document de la liste l'ouvre dans l'Atlas. Une page que le site refuse ou déplace cède aussitôt la place à l'archive.

Contours affichés en 2 à 3 secondes à la première ouverture, puis en 1 à 2 secondes pendant dix minutes (réponses gardées en mémoire, rien sur le disque). Seize ouvertures de suite sur les quatre premiers sites, toutes complètes.

**Ce que la page peut faire, et pas.**

- Ses scripts tournent, dans un cadre sans origine : ils ne lisent ni l'Atlas, ni un autre serveur de ce PC, ni un cookie. Ce que le navigateur leur refuse (`localStorage`, cookies) leur est prêté en mémoire, le temps de la visite.
- Le navigateur ne parle qu'au relais. Mesure d'audience, publicité, discussion, captcha, vidéos, formulaires et envois sont coupés, y compris la mesure servie par le site lui-même (`/ingest/`, `/matomo`…).
- Le relais ne parle qu'au site et à ses fournisseurs de polices et de styles (`FOURNISSEURS`, liste fermée), en https, à une adresse publique, en lecture, sans cookie ni mention de l'Atlas. Il ne sert, comme page, que les documents de la liste. Un site nouveau n'est pas ouvert tant que sa ligne n'est pas écrite.
- Les liens ne s'ouvrent pas dans le cadre : l'Atlas montre l'adresse, le lecteur l'ouvre s'il veut dans un autre onglet. Ancres, menus et volets marchent.
- Demande de cookies : la réponse est « Refuser », par le bouton du site. Les fenêtres de consentement connues sont masquées, sans rien accepter.
- Une fenêtre qui cache la proposition demandée est fermée par sa propre croix (l'annonce d'accueil des Républicains).
- L'agent se tait devant les faux messages : un canal à part, que les scripts du site ne voient pas passer.

**Si le site change, tombe ou refuse.** Un passage introuvable n'a pas de contour, et la page dit combien manquent. Sans réponse en 25 secondes, la page archivée prend la place, et le dit.

**Limites.** C'est le site d'aujourd'hui, pas celui que l'Atlas a lu : la vue « Archive » reste la référence. Le script anti-robot de Cloudflare, chez Mélenchon et Attal, ne tourne pas dans le cadre ; si un site bloquait le relais pour cela, on ne contournerait pas. Les sites sont réellement visités : une page, ses fichiers, jamais les pages liées.

**Pour une mise en ligne, c'est non en l'état.** Douze des dix-neuf sites, dont ceux des Républicains, de Mélenchon et d'Attal, envoient une consigne qui interdit de montrer leurs pages dans une autre (`X-Frame-Options`, `frame-ancestors` ; liste dans la [note sur les droits](programme_augmente_droits_2027.md), relevée le 2026-12-28). Le relais ne la transmet pas : sans conséquence pour un aperçu privé, sans cookie ni compte, mais ce serait passer outre en public. S'y ajoutent les droits sur les pages. L'option est refusée avec `--proxy` et `--reseau`, et le module n'est pas dans le paquet. Autre voie, à l'essai : une [extension de navigateur](extension_2027.md), où la personne est sur le site lui-même.

## Au téléphone

Retour d'Olivier sur son iPhone 11 : barres figées, et une bande étroite pour lire. Refait selon sa demande.

- **Le programme a tout l'écran.** Une seule barre en haut (retour, document, nombre de propositions, « ⋯ » pour le reste). Elle s'efface quand on descend et revient quand on remonte un peu : 723 points de haut sur 723 pendant la lecture, contre 339 avant.
- **Toucher une proposition fait monter un tiroir**, réduit à son titre. Il s'efface pendant le défilement et revient à l'arrêt. On le touche ou on le tire : il prend l'écran et ses détails défilent. « Revenir au programme », ou le tirer vers le bas, le referme. La croix lâche la proposition.
- **Longs PDF en vue « Texte ».** Aller à la page 156 du programme de Marine Tondelier (208 pages, 2 060 propositions) écrivait les 155 pages d'avant : 6 secondes, et parfois un plantage. Seules les pages voisines sont écrites désormais (0,3 seconde, 1,2 avec le moteur de Safari), et ce qu'on lit ne bouge pas quand une page au-dessus prend sa hauteur.

### Aller à la proposition choisie

Olivier l'a essayé sur son iPhone : la page n'allait pas toujours à la proposition choisie. Deux causes, corrigées le soir même.

- **Demande perdue.** Sur une connexion lente, la demande arrivait avant que le site ait écrit son texte, et elle était oubliée. Reproduit sur ce PC ; en ouvrant directement une proposition, Mélenchon, Philippe et Asselineau restaient en haut. La demande attend maintenant le passage, et la page y va dès que le texte est là, sans attendre les images. Si le visiteur fait défiler entre-temps, elle est abandonnée.
- **Défilement animé.** Des défauts connus de Safari sur iPhone l'arrêtent en route, après un saut ([263808](https://bugs.webkit.org/show_bug.cgi?id=263808)) ou quand la zone reçoit le focus ([239605](https://bugs.webkit.org/show_bug.cgi?id=239605)). Corrigés dans les versions récentes, et non reproduits ici : c'est une précaution. Au doigt, la page va droit à la place, puis vérifie qu'elle y est. À la souris, rien ne change.

Un premier chargement reste aussi lent que le site : de 2 à 9 secondes.

Vérifié avec le moteur de Safari aux mesures de l'iPhone 11. La correction n'est pas encore essayée sur le vrai téléphone.

## Choisir un document

Le menu déroulant est remplacé par une liste avec recherche : les candidats, puis leurs documents, les plus fournis d'abord. À droite en miroir, elle dit combien de propositions portent sur le sujet lu.

## La liste des propositions

Demande d'Olivier. Dans l'en-tête de chaque document, « 101 propositions » ouvre la liste des titres, dans l'ordre du document, avec un filtre au-delà de 12. Survoler un titre montre son contour et sa fiche ; le choisir y mène. Le numéro de page est à droite pour un PDF, le signe de la relation dans B en miroir, « sans contour » quand il n'y en a pas. Au téléphone, choisir un titre montre d'abord la place dans le document ; la fiche est à un toucher. Avant, cette liste disparaissait dès qu'une proposition était gardée.

## Finition des contours

Demande d'Olivier : des contours arrondis, avec un brin de couleur. Deux variantes ont été comparées sur les mêmes pages.

| Variante | Au repos | Lecture | Choix |
|---|---|---|---|
| **Filet** | teinte à 8 %, filet fin | filet plein, étoile | retenue |
| Voile (`finition=voile`) | teinte à 14 %, sans filet | comme « Filet » | écartée |

« Voile » est plus calme sur une page aérée. Mais deux propositions qui se suivent s'y confondent, et l'aplat rappelle le surligneur.

- **Forme.** Une citation, une forme : les lignes se rejoignent, les coins sont arrondis, les petits décalages de bout de ligne s'effacent. Le début et la fin restent au mot près. Quand une citation finit une ligne et commence la suivante sans se toucher, un fil relie les deux morceaux.
- **Couleur.** Celle du candidat, comme son étoile, mêlée à l'encre pour rester lisible. Le contour lu garde un contraste d'au moins 3 pour 1 avec tous les candidats, en clair et en sombre (vérifié par un test).
- **Miroir.** Dans B, les couleurs et les signes de relation sont inchangés. « Rien à comparer » (`?`) n'a plus de tirets depuis le 28 décembre : au ras des lettres, ils gênaient la lecture. Un voile gris, un filet fin et continu et un « ? » en creux les remplacent ; les mots de la fiche le disent toujours. Les passages sans mesure y perdent aussi leurs points. La couleur du candidat s'y efface dès qu'une relation s'affiche.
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
- Firefox 155 et WebKit 27.2 (le moteur de Safari), versions de test déjà installées sur ce PC : les cinq vues essayées donnent les mêmes comptes, sans erreur ni requête extérieure ; dans Firefox, survol et clic à la vraie souris vérifiés. Page réelle : trois sites essayés dans chacun des deux moteurs. Les contours arrondis ont été vus par Olivier sur son iPhone ; la page réelle, seulement sur un iPhone simulé.
- Aucun PDF scanné dans la liste : ce cas n'est vérifié que sur un fichier fabriqué.
- Le test entre versions porte sur le texte collecté, pas sur les pages affichées.
- **Droits.** Servir le PDF d'origine, c'est redistribuer le fichier entier. L'essai refuse `--proxy` et `--reseau`, comme la rubrique. Voir [les droits](programme_augmente_droits_2027.md).

## Sécurité

- Fichiers de l'essai : liste fermée. PDF : seulement ceux de la liste, relus par SHA-256 ; un octet changé et le fichier est refusé.
- PDF.js vient du paquet officiel `pdfjs-dist` de Mozilla (Apache 2.0), non modifié. Empreintes dans `PROVENANCE.json`, vérifiées par un test.
- Seul son fil de travail peut compiler du WebAssembly, pour les images JPEG 2000. La page garde sa règle d'origine.

## Fichiers

`web/programme_direct/` (moteur, lecteur, finition des contours, styles, PDF.js), `programmes_site_2027.py` (adresses `/programme/direct/…`), branchements dans `programme.js` (`DIRECT`, `d.direct`), `tests/test_programme_direct_2027.py` (31 tests). Page réelle : `relais_site_2027.py`, `web/programme_direct/agent.js`, `tests/test_relais_site_2027.py` (28 tests, avec un faux site hostile, sans réseau). Pour retirer l'essai, abandonner la branche. Captures (avant et après dans `contours/`) et scripts de mesure, hors de git : `runs/programme_direct_2026-12-27/`.
