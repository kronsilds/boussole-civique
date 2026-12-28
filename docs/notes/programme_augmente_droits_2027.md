# Programmes annotés : droits et publication

Note de travail du 2026-12-27. Ce n'est pas un avis juridique. **Tant que rien n'est décidé, les documents restent privés** : aperçu sur ce PC, rien dans le dépôt, rien dans le paquet.

## Ce qui est montré, et où cela reste

| Élément | À qui | Où |
|---|---|---|
| Image des pages d'un PDF, page web archivée, texte intégral | Partis, candidats, auteurs, photographes | `donnees/programmes/`, ignoré par git, refusé dans le paquet |
| Place des citations (nombres), adresse, empreinte, dates | Atlas | Liste versionnée : `donnees/programmes_2027.json` |
| Citation courte dans une fiche, avec source et date | Déjà publiée par le site | Export habituel |

Montrer un document entier n'est pas citer un extrait. L'accord qui vaut pour les citations du site ne vaut donc pas pour cette page.

## Ce que disent les sites

Pages lues le 2026-12-27.

| Document | Ce que dit le site | Conséquence |
|---|---|---|
| Villepin ([mentions](https://lafrancehumaniste.fr/mentions-legales)) | Reproduction intégrale avec la source et un lien vers la page ; usage commercial interdit sans accord écrit | Le plus ouvert. Logos et photos à part |
| Mélenchon, deux chapitres ([mentions](https://melenchon2027.fr/mentions-legales)) | Textes du site en CC BY-NC-SA 4.0, **sauf le livre-programme** (`/programme/livre`), tous droits réservés, courts extraits admis avec auteur et lien | Nos deux pages viennent du livre : accord écrit nécessaire |
| Retailleau ([mentions](https://republicains.fr/mentions-legales/)) | Toute reproduction, même partielle, demande un accord écrit | Accord écrit nécessaire |
| Attal ([mentions](https://attalpresident.fr/mentions-legales)) | Même règle ; seuls des portraits ont une licence libre | Accord écrit nécessaire |
| Dupont-Aignan (PDF) | Page introuvable à l'adresse habituelle (404) | Inconnu : traiter comme réservé |
| Le Pen (PDF) | Page non lue, redirection non suivie | Inconnu : traiter comme réservé |

Non vérifié : le texte des articles L122-4 et L122-5 du code de la propriété intellectuelle, Légifrance ayant refusé la lecture automatique. À relire avec une personne compétente : la courte citation, les discours publics, et le cas d'un programme électoral diffusé gratuitement.

**Consigne technique de douze sites sur dix-neuf.** Relevée le 2026-12-28 dans leurs réponses (`X-Frame-Options` ou `frame-ancestors`), ils demandent à ne pas être montrés dans une autre page : upr.fr, attalpresident.fr, parti-renaissance.fr, ruches.org, debout-la-france.fr, lcp.fr, revolutionpermanente.fr, unenouvelleenergie.fr, melenchon2027.fr, edouardphilippe.fr, horizonsleparti.fr et republicains.fr. Les autres ne disent rien : lutte-ouvriere.org, parti-animaliste.fr, les-ecologistes-mei.org, nouspresident.fr, lafrancehumaniste.fr, budget2027.fr. L'essai « page réelle » de la branche `programme-direct` ne la transmet pas, pour un aperçu privé sur ce PC. Le faire en public serait passer outre : à exclure sans accord. L'[extension de navigateur](extension_2027.md), à l'essai, évite cette question : la personne est sur le site lui-même.

**Depuis le 27 décembre au soir, la branche `programme-direct` prépare 508 documents de 22 candidats** et ouvre la page réelle de 19 sites, sur ce PC. Seules les mentions du tableau ont été lues ; pour tous les autres documents, traiter comme réservé.

## Trois façons de publier

1. **Sans le document (la plus prudente).** La page montre les citations dans l'ordre, leur numéro de page et un lien vers l'original. Aucune image ni texte intégral ne sort. Le code sait déjà le faire pour un visiteur sans JavaScript.
2. **Avec accord.** Demander à chaque équipe le droit de montrer son document, sans modification, avec source, date et lien. Garder la réponse écrite, puis passer `publication` à une valeur décidée pour ce seul document.
3. **Garder la page pour soi.** Elle sert alors à relire et à montrer la méthode, sur ce PC.

Je propose la première pour un premier lien public, et la deuxième en parallèle, document par document.

Dans tous les cas : dire que le document appartient à son auteur, montrer la date de l'archive et le lien d'origine, retirer sur demande, et ne pas laisser croire que le candidat approuve l'Atlas. Les pages portent déjà `noindex, noarchive`.

## Feuilles de style et images manquantes

À la collecte, 163 fichiers des cinq pages web n'ont pas été archivés (`python programmes_2027.py ressources` donne la liste).

**Fait le 2026-12-27, avec l'accord d'Olivier, pour Villepin seulement :** cinq fichiers, 135 ko, pour l'aperçu local. Trois viennent de `lafrancehumaniste.fr` (une feuille de style, deux logos), un de jsDelivr (feuille des icônes Bootstrap) et un de Google Fonts (feuille de la police Poppins). Les polices que ces feuilles appellent n'ont pas été prises. Adresse, empreinte et date sont dans `corpus_programmes/ressources/index.json`, dans la copie de travail, ignorée par git : **supprimer cette copie les supprime**.

Aucun autre site n'a été sollicité. Pour les autres, sur accord :

1. Seulement les feuilles de style et leurs polices, pas les images : une requête par seconde, `robots.txt` respecté, taille plafonnée, sites de la liste uniquement.
2. Rangement par empreinte dans `corpus_programmes/ressources/`, hors du dépôt. Le générateur les reprend et les neutralise ; ce cas est testé.
3. Ensuite, garder les styles au moment de la collecte, pour les nouveaux documents seulement.

Les polices ont souvent leur propre licence : pour un usage public, mieux vaut une police du système.
