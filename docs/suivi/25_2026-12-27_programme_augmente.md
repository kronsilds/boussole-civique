# Suivi : lire un programme avec ses propositions en contour (2026-12-27)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 25A](25_2026-12-25_referentiel_q2_v8.md) · [Suivant · 26](26_2026-12-28_mise_a_jour_avant_q3.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Fusionné dans `pipeline-unifie` et poussé sur GitHub le 2026-12-28 ; rien n'est publié (ni site, ni magasin). Aucun appel payant.** Commandes, résultats, limites et étapes suivantes : [note de passation](../notes/programme_augmente_2027.md). Droits : [note](../notes/programme_augmente_droits_2027.md).

## Fait

- Le prototype autonome V3 (27 Mo) devient une rubrique du site, `/programme/<document>`, chargée page par page. Fermée par défaut (`--programmes`), refusée avec `--proxy` et `--reseau`.
- Sept documents, 382 propositions, toutes situées à leur place exacte. Une place incertaine n'a pas de contour, et la fiche dit pourquoi.
- Lecture simple, miroir et relations avec les règles de `reponses.js`, chargées telles quelles. Trois absences distinctes. État entier dans l'adresse, aller et retour avec la carte.
- Pages web archivées réécrites sans script ni lien, dans un cadre isolé.
- Tests : 31 pour le générateur et le serveur, 24 dans un navigateur.

## Défauts trouvés en vérifiant, corrigés

- Une balise `<embed>` faisait disparaître la suite de la page archivée.
- La page de Retailleau était coupée à 142 pixels, avec des contours autour de mots invisibles. Un contour n'est plus dessiné que si ses mots se voient.
- Un PDF en double page s'ouvrait au mauvais endroit : les pages pas encore chargées étaient trop hautes.

## Page de Villepin complétée (même jour)

Sur accord d'Olivier, cinq fichiers archivés hors de git : trois feuilles de style et deux logos. Le corps de la page est fidèle, 30 contours sur 30 sur des mots visibles, aucune requête hors du PC. Elle reste dite « partielle » : son en-tête dépend d'un script tiers (Tailwind), non exécuté, et ses polices manquent. Une page n'est plus dite complète s'il manque une police ou si des styles viennent d'un script ; les icônes sans police ne laissent plus de carré vide.

## Signature des contours (même jour)

À la demande d'Olivier, pour qu'on sache que le trait vient de l'Atlas : étoile creuse du logo au coin du contour lu, tracé animé quand on le garde, mention au bas du document. L'étoile pleine et colorée reste celle du candidat. Dans B, le signe de la relation tient lieu d'étoile.

## La fiche de la carte, sans copie (même jour)

À la demande d'Olivier. La page avait sa propre version de la fiche. Elle appelle maintenant celle de la carte, avec les mêmes scripts, styles et données. Vérifié sur les 382 propositions : 375 fiches au contenu identique, 0 écart, et 7 passages sans mesure, qui n'ont pas de fiche sur la carte. Styles calculés identiques sur les 52 fiches relevées.

La comparaison en miroir garde les deux candidats dans le même panneau, écrite avec les blocs de cette fiche. La page lit l'export entier (4,6 Mo compressés), déjà dans le navigateur quand on vient de la carte ; les contours ne l'attendent pas.

## Essai « en direct » (même jour, branche `programme-direct`)

À la demande d'Olivier : citations situées par le navigateur, et PDF d'origine dessiné avec PDF.js au lieu des images. Les 563 passages de 8 documents sont retrouvés, au même endroit que les places préparées. Le PDF d'origine est plus net mais plus lent, et très lourd pour Le Pen (21,6 Mo contre 2,3). Comparaison et recommandation : [programme_direct_2027.md](../notes/programme_direct_2027.md). Comportement par défaut inchangé.

**Suite, le même jour.** Choix retenu pour cette variante locale : ancrage en direct pour les pages web et les textes, images pour les PDF, original en option sur ordinateur.

- Recherche durcie : limites de mots comparées, plus de plafond de places, « à l'identique » distingué de « à la typographie près ». Une citation de Le Pen (`m-le-pen-0524`) perd son contour dans le seul PDF dessiné, faute de mots identiques.
- Contours arrondis, à la couleur du candidat (variante « Filet ») ; couleurs et signes de relation inchangés. Aucun mot voisin n'entre dans une forme : mesuré sur les documents, et vérifié par des tests.
- Firefox et WebKit essayés avec les versions de test déjà installées.
- Rien n'est repris dans la branche `programme-augmente`, rien n'est publié.

**Page réelle et liste des propositions, le soir même.** Olivier garde les contours en direct et leur tracé arrondi, et demande deux choses.

- La page du candidat avec ses scripts : un relais local la montre dans un cadre fermé, contours dedans. Quatre sites, 236 passages sur 236 retrouvés. Mesure d'audience, formulaires, vidéos et liens coupés. Refusé en ligne : douze sites sur dix-neuf interdisent d'être montrés dans une autre page (« trois » dans la première version de cette fiche).
- La liste des titres d'un document, dans un menu toujours présent.
- PDF d'origine : revérifié sur ordinateur avec Le Pen, Attal et Dupont-Aignan (environ 1 s). Il n'existe pas au téléphone, d'où l'essai impossible d'Olivier sur son iPhone.
- Vu en passant : le site des Républicains annonce le programme de Bruno Retailleau sur avecretailleau.fr, adresse absente du registre. À examiner.

Détails : [programme_direct_2027.md](../notes/programme_direct_2027.md).

## Tous les candidats, et le téléphone refait (même soir, branche `programme-direct`)

Olivier trouve l'aperçu très bien sur ordinateur, demande de l'étendre à tous les candidats, et montre que l'écran de son iPhone 11 était mangé par les barres.

- **508 documents, 22 candidats**, 15 236 propositions sur 15 252 reliées à un document. Page réelle pour 382 pages de 19 sites. Le Rassemblement national oppose un contrôle anti-robot : version archivée, rien n'est contourné.
- **Téléphone** : le programme défile en plein écran ; une proposition touchée fait monter un tiroir, qui s'ouvre en grand et se referme.
- **Trouvé en vérifiant** : un très long PDF pouvait faire planter le téléphone. Corrigé et testé.
- **Essai sur l'iPhone** : la page n'allait pas toujours à la proposition choisie. Une demande faite pendant le chargement était perdue ; corrigé, avec quatre essais nouveaux.
- `donnees/programmes/` pèse 1,3 Go dans la copie de travail, hors de git. Généré dans le dossier principal, il entrerait dans les sauvegardes : à prévoir avant.
- Aucun appel payant, aucun document commité, rien de publié.

Détails : [programme_direct_2027.md](../notes/programme_direct_2027.md#tous-les-candidats).

## Validé et fusionné (2026-12-28)

- Olivier valide l’ensemble et demande la fusion.
- **Miroir** : les contours gris en tirets gênaient la lecture. Remplacés par un voile gris, un filet continu et un « ? » en creux.
- Fusion en avance rapide de `programme-direct` (donc aussi de `programme-augmente`) dans `pipeline-unifie`, en local. Ni poussé, ni publié ; la rubrique reste fermée par défaut. La question des droits reste ouverte.
- Le dossier préparé `donnees/programmes/` (1,3 Go) reste dans la copie de travail `programme-direct` : le garder tant qu'il n'est pas refait ailleurs.

## Entrer par la source d'une fiche (2026-12-28, après la fusion)

Olivier trouvait l'entrée trop cachée : le lien se perdait après un titre de source souvent long.

- **Dans la fiche de la carte**, le titre de la source ouvre la page annotée, sur le passage ; « Document d'origine ↗ » reste juste à côté. Même chose pour les « Autres passages de ses documents ».
- **Le titre ne mène jamais à un autre document que celui qu'il nomme.** 15 111 passages sont annotés dans le document cité ; 105 ne le sont qu'à une autre adresse et gardent la ligne d'avant.
- **Rubrique fermée ou noms masqués** : rien ne change, donc rien ne change sur le site public.
- Les pages fixes (candidats, thèmes, sujets) gardent leur bouton « Dans le document ».

## Extension de navigateur, à l'essai (2026-12-28, branche `extension-navigateur`)

Olivier voulait montrer les vraies pages en public, par un relais sur le serveur. Douze des dix-neuf sites demandent à ne pas être montrés ailleurs (et non trois, comme noté d'abord). Il a choisi une extension, en essai local : rien n'est publié.

- **La personne reste sur le site du candidat.** Les propositions y sont entourées ; la fiche de la carte s'ouvre dans le panneau latéral du navigateur, à côté du site.
- **Essayée d'abord sur trois vrais sites** : de Villepin (31 propositions), Mélenchon (101) et Attal (28 sur 29), sans erreur. Deux des trois refusent d'être montrés ailleurs.
- **Elle n'envoie rien** et ne touche ni aux liens, ni aux formulaires, ni aux cookies du site.
- Chrome et Edge sur ordinateur seulement ; ni les PDF, ni l'iPhone.

**Tous les candidats (même jour, à la demande d'Olivier)** : 19 sites, 380 pages, 17 candidats ; les cinq qui n'ont que des PDF ont un lien vers la page de lecture. Une page par site essayée : 2 477 propositions sur 2 484 entourées. Contours lisibles sur fond sombre, dans l'extension et dans l'aperçu local.

**Miroir** : possible, essayé dans Chrome 159 (deux vrais sites côte à côte, un seul panneau), pas construit.

**Le miroir (même jour, à la demande d'Olivier)** : deux vrais sites côte à côte, la comparaison dans le panneau, les couleurs de relation dans le second. Le code de comparaison est sorti de `programme.js` vers `programme_miroir.js`, commun à la page de lecture et à l'extension ; la page de lecture ne change pas (ses tests passent tels quels). Le panneau appartient maintenant à la fenêtre. Essayé sur de vrais sites dans Chrome 159, Edge 159 et Chromium 153 : ouvrir, inverser, changer d'onglet et revenir, quitter de trois façons. Sept suites, 188 tests.

**Fusion (même jour, à la demande d'Olivier)** : `extension-navigateur` dans `pipeline-unifie`, en avance rapide, puis `pipeline-unifie` poussée sur GitHub (dépôt public) le même jour, à sa demande : du code, des notes, des titres et des adresses, aucun document de candidat. Rien n'est mis en ligne : l'extension n'est dans aucun magasin, le paquet du site ne la contient pas, et `/programme/` reste fermé par défaut.

**Version publique préparée (même jour, à la demande d'Olivier)** : archive de 5,6 Mo faite avec les données du site en ligne (celles du PC ont 412 propositions de plus), liens vers le site public, PDF vers l'original, mots autour des citations retirés sauf pour 89 passages sur 6 129, page `/extension/confidentialite`, textes et images du magasin. Essayée sur les sites de Villepin et de Dupont-Aignan. Rien n'est déposé ni en ligne : [extension_publication_2027.md](../notes/extension_publication_2027.md).

**Suite (même jour, à la demande d'Olivier)** : cette version fusionnée en local dans `pipeline-unifie`. Le miroir va maintenant dans les deux sens : un choix dans B mène A au même sujet, dans l'extension et dans la page de lecture (branche `extension-navigateur`).

**PDF d'origine (même jour, à la demande d'Olivier)** : l'extension a son lecteur. Il demande le PDF à celui qui le publie, après accord de la personne, et le montre avec les contours, le panneau et le miroir ; l'Atlas n'en sert aucune copie. Page de confidentialité et textes du magasin mis à jour. Essayé sur un PDF de chacun des 18 hôtes : 17 lus, un disparu (404). En local, rien de publié.

**Données séparées du code (même jour, validé par Olivier)** : l'extension (1.1.0, bêta) prend ses données dans un lot unique et daté que l'Atlas pourra publier, contrôlé puis rangé en une fois ; coupure, erreur ou refus gardent les données d'avant. Mini guide : [extension_donnees_2027.md](../notes/extension_donnees_2027.md). Zoom du lecteur de PDF rendu visible (pourcentage, largeur, Ctrl + molette). Rien n'est en ligne : le paquet du site ne prend ces données qu'avec `--extension`.

**Miroir, sens B vers A (même jour, signalé par Olivier)** : A ne bougeait que si sa page parlait du même sujet, rare sur les sites. Il va maintenant à la page du même site qui en parle, ou le panneau propose le PDF. `extension-navigateur` fusionnée ensuite en local dans `pipeline-unifie`, à sa demande.

**Panneau de l'extension (même jour, à la demande d'Olivier)** : liste des programmes aussi du côté A ; le bouton d'inversion échange les onglets à l'écran (essayé dans Chrome 159, pas dans Edge) ; la citation se replie quand son passage est entouré dans la page, et reste affichée quand il ne l'est pas ou qu'elle en diffère (4 % des propositions). La carte ne change pas.

**Fusion et envoi (même jour)** : `extension-navigateur` fusionnée dans `pipeline-unifie` (`baef94c`), après y avoir repris le chantier Q3. GitHub est à jour depuis 17 h 56 (`30bbdc7`), extension et Q3 comprises.

**Place de lecture (même jour, signalé par Olivier)** : ouvrir ou quitter le miroir faisait perdre le passage lu, parfois jusqu'au bas de la page. Il reste maintenant à la même hauteur, sur les sites et dans les PDF ; mesuré sur la page de Villepin.

**Vidéo de démonstration (même jour, à la demande d'Olivier)** : une prise dans un vrai Chrome, dans `runs/teaser_extension/` (ignoré par git). Rien de publié.

Mode d'emploi, limites et décisions à prendre : [extension_2027.md](../notes/extension_2027.md).

## Choix faits, réversibles

- Page web sans ses styles : le texte restitué d'abord, la page partielle à côté.
- Téléphone : le texte d'abord, car une page A4 entière donne des lettres de 6 pixels.
- PDF en double page : zoom de départ de 150 % (200 % en miroir).
- Le bouton « Voir sur la carte » n'est plus dans la fiche : il est dans la barre, toujours visible.

## Reste

- Extension : essayer à la main la demande d'accord du premier PDF ; l'essayer dans le Chrome d'Olivier, puis décider si elle doit sortir de ce PC.
- Décider des droits, document par document, et de l'archivage des styles des quatre autres pages web.
- Lire les mentions légales de Dupont-Aignan et du Rassemblement national, et les articles L122-4 et L122-5, non lus.
- Essayer dans Safari, sur un vrai téléphone et avec un lecteur d'écran (Firefox et WebKit : essayés sur la variante seulement).
