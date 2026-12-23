# Pages où les citations se voient : rapport (2026-12-23)

Certaines fiches renvoyaient à une page de PDF où leur citation ne se voit pas. **78 fiches sont corrigées à l'export : 77 par
comparaison, une par décision d'Olivier.**
Rien n'est changé dans la base, le corpus ni les relectures ; aucun appel payant. Branche `claude/affectionate-mclaren-7a8f5a`, fusionnée en local (`9c643d2`), sauf la page choisie à la
main, dans un commit à part. Pas publié.

| Fiches publiées qui montrent une page de PDF | Nombre |
| --- | --- |
| Citation visible à la page indiquée | 8 834 |
| Visible sur une autre page : corrigées | 77 |
| Visible nulle part, page choisie par une personne : corrigée | 1 |
| Indéterminé | 0 |

Les 77 corrections par comparaison touchent deux documents seulement : 60 dans le contre-budget 2027 du RN, 17 dans le livret Santé de Lisnard.

## Décidé à la main

`m-lisnard-0550` cite « en finir **réellemment** avec la réforme LAS/PASS », p. 2 du livret Santé. Cette phrase est cachée. La page 4 imprime la même,
orthographe corrigée : « en finir **réellement** avec la réforme LAS/PASS ». La proposition est donc bien réelle. Décision d'Olivier (2026-12-23) :
la fiche renvoie à la page 4. Le texte cité, lui, ne change pas : il garde « réellemment », comme le texte collecté.

La décision est dans `choix`, en tête de `donnees/pages_visibles_2027.json` (contenu du PDF, page collectée, texte cité, page choisie, motif, date) ;
`--ecrire` la garde. Si le PDF ou la citation change, elle ne s'applique plus, et le script le dit.

Aucune des 18 mesures de Lisnard n'est une proposition abandonnée ou une simple maquette : la page 2 est une couverture qui contient aussi, hors
du cadre, un premier état du texte des pages 3 et 4.

## Comment une citation est jugée visible

Une lettre est visible si elle est dans le cadre de la page **et** laisse une trace sur l'image de cette page ; une citation l'est si 90 % de ses
lettres le sont. Le cadre seul ne suffisait pas : sous le tableau de la page 11 du contre-budget, 1 018 caractères sont dans le cadre mais jamais
dessinés. Avec le cadre seul, 12 fiches de plus seraient restées sur une page où leur citation ne se voit pas : `m-le-pen-0060`, `0077`, `0108`, `0110`,
`0111`, `0293`, `0295`, `0329`, `0330`, `0331`, `0333`, `0334`.

**Plusieurs pages possibles** : la page retenue est celle où le texte voisin est le même que celui qui entoure la copie cachée, puis la plus proche.
Un seul cas parmi les fiches, `m-le-pen-0556` : page 11 (tableau détaillé) retenue, page 4 (résumé) possible. `m-le-pen-0341` n'en est pas un : la
page 5 écrit la même idée sans les guillemets de la citation, seule la page 12 la porte mot pour mot.

## Écart avec le premier constat (74 mesures, dont 56 du RN)

Ce constat comptait la première source de chaque mesure active, au cadre seul. Le compte se fait maintenant sur ce que chaque fiche publiée montre :

- 4 des 56 mesures ne sont pas publiées (rapprochement à valider) : `m-le-pen-0342`, `0353`, `0358`, `0558`. Leur page sera juste le jour où elles le seront ;
- 5 montrent déjà une autre source, avec la bonne page : `m-le-pen-0067`, `0068`, `0093`, `0094`, `0305` ;
- 1 s'ajoute, qui montre encore sa version précédente (`m-le-pen-0102`), et 12 grâce au critère du dessin.

## Vérifications

- Export avant et après, depuis le même état de départ : 14 840 lignes, 77 changées (78 avec `m-lisnard-0550`), dans les seuls champs `page` et `url`. Un second export par-dessus le
  premier ne change plus rien. Sans le fichier de corrections, l'export est identique à celui du dossier principal.
- Les 77 corrections ont été regardées sur l'image des pages (par Claude, pas par une personne) : rien à l'ancienne place, la citation à la nouvelle.
  Les 60 fiches du contre-budget laissées pages 11 et 12 aussi.
- Corpus : empreintes de tous les fichiers identiques avant et après. Base : versions et sources identiques.
- 656 tests passés, dont ceux du vrai navigateur, sur le code commun avec les tableaux (`97ab380`).

## Limites

- Un texte caché posé juste sous un autre dessin passe pour visible. Aucun cas trouvé dans le contre-budget ; pas cherché à l'œil ailleurs.
- Le passage autour de la citation (« Lire le contexte ») reste celui du texte collecté, y compris quand il est caché.
- Le tableau de bord local montre les sources de la base, donc l'ancienne page.
- Relancé après un export déjà corrigé, le script compte 75 fiches corrigées au lieu de 77 : `m-le-pen-0337` et `m-lisnard-0006`, en attente de
  validation, reprennent leur ligne du dernier export, donc la bonne page. Le fichier de corrections est le même.

## Refaire, mettre en service

```powershell
python -m pip install -r requirements.txt
```

```powershell
python .\pages_visibles_2027.py
```

`--ecrire` enregistre `donnees/pages_visibles_2027.json`, déjà à jour dans cette branche ; l'export le lit sans pdfplumber. Après la fusion, il suffit donc
d'un `mise-a-jour` (gratuit) et d'une publication. `boussole_2027.py plan` signale les PDF nouveaux, ou dont les citations ont changé, à comparer.

---

# Listes complètes

Écrites par `pages_visibles_2027.py`.

## Visible sur une autre page : corrigé à l'export

### Contre-budget 2027 du groupe RN à l'Assemblée nationale (dossier, octobre 2026) (60)

https://back.deputes-rn.fr/wp-content/uploads/2026/10/GRN-CONTRE-BUDGET-2027-DOSSIER.pdf

| Fiche | Indiquée | Visible | Citation |
| --- | --- | --- | --- |
| m-le-pen-0052 | p. 11 | p. 12 | Réformer la fiscalité des donations (alignement grands-parents/parents ; 100 k€/enfant tous les 10 ans) 0,500 |
| m-le-pen-0060 | p. 11 | p. 12 | Taxation à 14 % des transferts d'argent vers les pays tiers 1,920 |
| m-le-pen-0065 | p. 11 | p. 12 | Retour de la TICPE au niveau de 2017 3,900 |
| m-le-pen-0078 | p. 11 | p. 12 | Augmenter le ticket modérateur d'accès à la justice prévu par le Gouvernement 0,150 |
| m-le-pen-0079 | p. 11 | p. 12 | Suppression de la niche journalistes / conseillers régionaux 0,100 |
| m-le-pen-0081 | p. 11 | p. 12 | Prime d'activité étudiante pour ceux réussissant leurs examens 0,600 |
| m-le-pen-0083 | p. 11 | p. 12 | Suppression de la CVEC compensée aux universités 0,188 |
| m-le-pen-0084 | p. 11 | p. 12 | Instaurer une part fiscale pleine dès le 2ème enfant 3,500 |
| m-le-pen-0090 | p. 11 | p. 12 | Revaloriser le congé de proche aidant 2,000 |
| m-le-pen-0091 | p. 11 | p. 12 | Rembourser à hauteur de 100 % de la base de remboursement de la Sécurité sociale des soins dentaires 1,400 |
| m-le-pen-0092 | p. 11 | p. 12 | Mettre en œuvre la réforme des retraites de Marine Le Pen 1,900 |
| m-le-pen-0110 | p. 11 | p. 12 | Sécuriser la hausse d'un point par an de la cotisation employeur de la FPT jusqu'en 2028 et prolonger d'un point par an jusqu'en 2031 1,000 |
| m-le-pen-0111 | p. 11 | p. 12 | Timbre sur les visas touristiques 0,100 |
| m-le-pen-0274 | p. 11 | p. 12 | Généralisation de la demi-part pour les veuves et veufs 1,000 |
| m-le-pen-0293 | p. 11 | p. 12 | Renforcer l'Autorité de la concurrence pour lutter contre les ententes, cartels et la concurrence déloyale 1,200 |
| m-le-pen-0295 | p. 11 | p. 12 | Exporter en Europe le surplus de production d'électricité (via dividendes EDF) |
| m-le-pen-0299 | p. 11 | p. 12 | Baisse de la TVA sur les énergies (gaz, électricité, carburants, bois, fioul) 12,200 |
| m-le-pen-0301 | p. 11 | p. 12 | Dispositif industriel et agricole de suramortissement (robotisation et numérique) 2,100 |
| m-le-pen-0329 | p. 11 | p. 12 | Retour d'IS lié à la baisse des impôts de production 4,275 |
| m-le-pen-0330 | p. 11 | p. 12 | Mise en place du prélèvement de la TVA à la source -0,100 |
| m-le-pen-0331 | p. 11 | p. 12 | Redevance d'accès au marché historique électrique et gazier français 0,800 |
| m-le-pen-0333 | p. 11 | p. 12 | Transfert aux banques du financement de l'accessibilité bancaire 0,300 |
| m-le-pen-0334 | p. 11 | p. 12 | Application du principe de casseur-payeur 0,200 |
| m-le-pen-0336 | p. 11 | p. 12 | Régularisation des rapatriés fiscaux 0,900 |
| m-le-pen-0337 | p. 11 | p. 12 | Taxe sur les superdividendes |
| m-le-pen-0338 | p. 11 | p. 12 | Récupération des aides pour les entreprises qui délocalisent 0,200 |
| m-le-pen-0341 | p. 11 | p. 12 | Retour de TVA lié à la baisse des « dépenses contraintes » |
| m-le-pen-0343 | p. 11 | p. 12 | Économies sur le TURPE 2,000 Suppression de la niche journalistes / conseillers régionaux 0,100 |
| m-le-pen-0344 | p. 11 | p. 12 | Rebudgétisation des CPB Certificats de production de biogaz 0,250 |
| m-le-pen-0348 | p. 11 | p. 12 | Réforme du malus automobile avec un calcul portant sur l'ensemble de la chaîne de fabrication du véhicule 0,100 |
| m-le-pen-0350 | p. 11 | p. 12 | Exonérer d'IR tous les jeunes actifs jusqu'à 30 ans jusqu'à 4 SMIC 2,000 |
| m-le-pen-0351 | p. 11 | p. 12 | Réformer la fiscalité des successions : exonération de l'immobilier transmis à hauteur de 300 k€ 1,200 |
| m-le-pen-0352 | p. 11 | p. 12 | Suppression taxes à faible rendement 0,200 |
| m-le-pen-0354 | p. 11 | p. 12 | Un permis de conduire gratuit pour les jeunes avec casier judiciaire vierge 0,700 |
| m-le-pen-0527 | p. 11 | p. 12 | Baisse de l'impôt de production : suppression de la CFE 8,100 |
| m-le-pen-0555 | p. 11 | p. 12 | Baisse de l'impôt de production : suppression totale de la CVAE 3,700 |
| m-le-pen-0073 | p. 12 | p. 11 | Baisse de la dotation à l'audiovisuel public, puis privatisation (sauf FranceInfo, Arte, OM, etc) |
| m-le-pen-0077 | p. 12 | p. 11 | Rendre à la France sa part des droits de douane collectés par l'UE |
| m-le-pen-0095 | p. 12 | p. 11 | Réserver les prestations de solidarité aux étrangers ayant au moins 5 ans ETP travaillés en France |
| m-le-pen-0100 | p. 12 | p. 11 | Diminution et rationalisation des aides à la presse (hors avantage postal) 0,030 |
| m-le-pen-0102 | p. 12 | p. 11 | Réduire de 10 % le nombre de postes administratifs dans les hôpitaux publics sur 5 ans, à raison de 2 % par an 0,160 |
| m-le-pen-0105 | p. 12 | p. 11 | Suspendre les prestations familiales des parents d'enfants délinquants ou criminels |
| m-le-pen-0108 | p. 12 | p. 11 | Baisse de la contribution de la France à l'Union européenne 8,897 |
| m-le-pen-0288 | p. 12 | p. 11 | Economies sur la politique de logement social - dont la fin d'exonération de TF sur les bailleurs sociaux |
| m-le-pen-0308 | p. 12 | p. 11 | Rationalisation de l'Aide publique au développement et de l'action extérieure de l'Etat |
| m-le-pen-0311 | p. 12 | p. 11 | Suppression des coûts indirects du carbone pour les activités électro-intensives exposées à la concurrence internationale |
| m-le-pen-0315 | p. 12 | p. 11 | Supprimer le passage obligé par le médecin avant d’aller chez le kinésithérapeute et les autres spécialistes |
| m-le-pen-0317 | p. 12 | p. 11 | Rationaliser les structures et les aides aux professionnels (suppression des CPTS, usage du DPC, etc.) |
| m-le-pen-0318 | p. 12 | p. 11 | Réduire les coûts hospitaliers et fluidifier les parcours (mutualisation des achats, protocoles de prévention, hospitalisations évitables,… |
| m-le-pen-0319 | p. 12 | p. 11 | Lutter contre les dépenses indues (carte vitale biométrique, juste prescription, contrôle automatisé des factures avant paiement, détection… |
| m-le-pen-0320 | p. 12 | p. 11 | Fusion URSSAF-DGFiP, mutualiser les achats de la CNSA et autres mesures de modernisation dont IA |
| m-le-pen-0321 | p. 12 | p. 11 | Renforcer les contrôles relatif au travail dissimulé (détection par analyse de la déclaration sociale nominative) |
| m-le-pen-0359 | p. 12 | p. 11 | Ajustement des effectifs à la suite de la rationalisation des compétences des collectivités 0,800 |
| m-le-pen-0556 | p. 12 | p. 11 (aussi p. 4) | Remplacement de l'AME par l'AMU |
| m-le-pen-0557 | p. 12 | p. 11 | Remplacement de l'AME par l'AMU 1,100 Réformer la politique de l'asile 0,900 |
| m-le-pen-0355 | p. 12 | p. 13 | Création de 2 taxes sur les produits préemballés sucrés et transformés |
| m-le-pen-0356 | p. 12 | p. 13 | Création d’une taxe sur les dispositifs médicaux |
| m-le-pen-0357 | p. 12 | p. 13 | Création d’une taxe sur la chaîne de distribution du médicament |
| m-le-pen-0072 | p. 13 | p. 11 | Baisser les subventions de l'Etat aux associations ne relevant pas de l'intérêt général |
| m-le-pen-0360 | p. 13 | p. 11 | Economie sur le coût de la dette |

### Les Carnets – Santé (2026) (17)

https://nouvelle-energie-media-prod.s3.fr-par.scw.cloud/media/legacy/2026/05/Livret-Sante-Nouvelle-Energie.pdf

| Fiche | Indiquée | Visible | Citation |
| --- | --- | --- | --- |
| m-lisnard-0305 | p. 2 | p. 3 | La pratique avancée pour les infirmiers, leur permettant de prescrire et de suivre certains patients en accès direct, constitue une avancée… |
| m-lisnard-0306 | p. 2 | p. 3 | Libérer les compétences des infirmiers, kinésithérapeutes ou pharmaciens, c'est aussi permettre au médecin traitant de se consacrer à ce qu… |
| m-lisnard-0308 | p. 2 | p. 3 | Surtout, il est prioritaire d'en finir avec la régulation par la pénurie sanitaire. |
| m-lisnard-0309 | p. 2 | p. 3 | Il est urgent de recentrer le système sur le patient, en lui permettant de consulter librement sans être pénalisé par un parcours obligatoi… |
| m-lisnard-0310 | p. 2 | p. 3 | La généralisation du Dossier Médical Partagé et la prescription électronique constituent les outils technologiques les plus directs pour y… |
| m-lisnard-0006 | p. 2 | p. 4 | Les maires doivent retrouver la présidence des conseils d'administration des hôpitaux. |
| m-lisnard-0312 | p. 2 | p. 4 | Accompagner les malades chroniques pour éviter les complications |
| m-lisnard-0313 | p. 2 | p. 4 | Éduquer à la santé dès l'enfance, lutter contre la sédentarité, dépister tôt |
| m-lisnard-0314 | p. 2 | p. 4 | l'installation de maisons de santé locales à l'échelle de chaque ancien canton |
| m-lisnard-0549 | p. 2 | p. 4 | accélérer l'apprentissage avec un exercice supervisé dès la cinquième année, supprimer ParcourSup |
| m-lisnard-0551 | p. 2 | p. 4 | adapter le concours classant aux besoins réels de soins |
| m-lisnard-0552 | p. 2 | p. 4 | Diversifier les stages hors CHU, accroître l'autonomie des facultés |
| m-lisnard-0569 | p. 2 | p. 4 | Doubler le nombre d'étudiants formés d'ici 2030 |
| m-lisnard-0570 | p. 2 | p. 4 | accélérer l'apprentissage avec un exercice supervisé dès la cinquième année |
| m-lisnard-0571 | p. 2 | p. 4 | accroître l'autonomie des facultés pour contractualiser librement avec les acteurs du secteur |
| m-lisnard-0572 | p. 2 | p. 4 | il faut soulager l'hôpital par la relance de la médecine de ville |
| m-lisnard-0573 | p. 2 | p. 4 | la généralisation de la télémédecine et la simplification du partage des données médicales |

## Visible nulle part : page choisie par une personne, corrigée à l'export

### Les Carnets – Santé (2026) (1)

https://nouvelle-energie-media-prod.s3.fr-par.scw.cloud/media/legacy/2026/05/Livret-Sante-Nouvelle-Energie.pdf

| Fiche | Indiquée | Visible | Citation |
| --- | --- | --- | --- |
| m-lisnard-0550 | p. 2 | p. 4 (texte proche p. 4, 97 %) | en finir réellemment avec la réforme LAS/PASS |

## Visible nulle part, dans une source que la fiche ne montre pas

### Cahier n°2 – Pour une loi de séparation de l'argent et de l'État (3)

https://nouspresident.fr/wp-content/uploads/2026/07/Debout-Livret-Probite-Web-1.pdf

| Fiche | Indiquée | Visible | Citation |
| --- | --- | --- | --- |
| m-ruffin-0256 | p. 15 | — | Sur le modèle du principe « pollueur-payeur », nous défendons le principe du « broyeur-payeur » afin d’augmenter le coût du mal-travail |
| m-ruffin-0256 | p. 15 | — | Sur le modèle du principe « pollueur-payeur », nous défendons le principe du « broyeur-payeur » afin d’augmenter le coût du mal-travail pou… |
| m-ruffin-0256 | p. 18 | — | Sur le modèle du principe « pollueur-payeur », nous défendons le principe du « broyeur-payeur » afin d’augmenter le coût du mal-travail pou… |

### Les Carnets – Santé (2026) (4)

https://nouvelle-energie-media-prod.s3.fr-par.scw.cloud/media/legacy/2026/05/Livret-Sante-Nouvelle-Energie.pdf

| Fiche | Indiquée | Visible | Citation |
| --- | --- | --- | --- |
| m-lisnard-0004 | p. 2 | — (texte proche p. 4, 99 %) | Doubler le nombre d'étudiants formés d'ici 2030, accélérer l'apprentissage avec un exercice supervisé dès la cinquième année, supprimer Par… |
| m-lisnard-0005 | p. 2 | — (texte proche p. 4, 99 %) | Pratiquons la subsidiarité : que les élus locaux et les représentants des professionnels, en lien avec les préfets, organisent l'offre de s… |
| m-lisnard-0008 | p. 2 | — (texte proche p. 4, 93 %) | Supprimons les ARS en conﬁant leurs missions utiles aux préfets, en association avec les collectivités. |
| m-lisnard-0315 | p. 2 | — (texte proche p. 4, 98 %) | Le premier maillon de l'offre de soins doit être la médecine libérale qu'il vaut valoriser. |

## Indéterminé : à regarder, rien n'est changé

Aucune.

## Toutes les citations comparées

Une fiche montre une source, la base en garde souvent plusieurs. Citations distinctes : visible ici 12081, visible ailleurs 344, visible nulle part 8.
