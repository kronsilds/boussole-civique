# Couverture des questions par sujet — diagnostic et tour de table

31 décembre 2026. Chantier indépendant de la notation générique Q3, conformément à la demande d'Olivier. Aucun crédit Claude utilisé, aucun appel API payant, aucune modification de la grille ou de la production. Les propositions qui suivent sont des hypothèses à valider sur citations, pas de nouvelles questions actives.

## 1. Inventaire réellement mesuré

Source : export local `donnees/donnees_interface_2027.json` et `donnees/questions_sujets_2027.json`. 15 547 entrées exportées, dont **14 068 propositions qui comptent** (exclusion des rôles `ro`). 213 sujets non vides. Inventaire intégral et empreintes des deux fichiers : `runs/audit_couverture_sujets_2026-12-31/inventaire.csv` et `empreintes.json`.

| Indicateur | Valeur |
|---|---:|
| Sujets équipés | 25/213 (11,7 %) |
| Questions existantes | 40 |
| Sujets sans question | 188/213 (88,3 %) |
| Propositions dans les sujets équipés | 1 688/14 068 (12,0 %) |
| Propositions sans question de sujet | 12 380/14 068 (88,0 %) |
| Propositions portant au moins une réponse rp | 1 686/14 068 |
| Propositions avec au moins une option substantive (hors X/N et options déclarées hors échelle) | 922/14 068 (6,6 %) |
| Paires (sujet, 2 candidats) partageant au moins une question avec deux réponses substantives | 1 459/13 952 paires de candidats co-présents dans un sujet (10,5 %) |

Les deux dernières lignes sont **des indices techniques de comparabilité, pas un taux de justesse**. Elles ne vérifient ni la qualité des textes, ni la compatibilité des périmètres, ni la validité des camps. Parmi les positions question-proposition effectivement possibles pour les 25 sujets : 941 options substantives, 1 318 X, 301 N, 47 options hors échelle, 3 réponses manquantes.

Six catégories sans aucune question de sujet : écologie/climat (1 141 mesures), institutions/démocratie (1 026), famille/société (572), numérique/IA (570), culture/médias (395), outre-mer (123). Éducation : 44/1 264 dans un sujet équipé ; santé 70/1 006 ; sécurité/justice 38/1 168. Une question présente ne signifie pas que tout le sujet est couvert.

## 2. Avis recueillis

### Astra 6.3, effort élevé

A consulté la documentation et le site public, huit sujets et un contrôle nucléaire ; n'a pas accédé directement aux fichiers GitHub. Son état public ne doit pas être confondu avec l'export local. Trois couches : positions, facettes, règles de relation, plus valeurs structurées (montant brut/net, horizon, unités). Critère crucial : incompatibilité pour **même objet, même périmètre, même période et mêmes conditions**, pas seulement verbes opposés. Deux politiques de fermeture et prolongation peuvent partager une limite à 60 ans. Audit des paires et non des seules réponses ; une réponse techniquement juste peut alimenter une relation fausse.

Propose une file de 20 sujets : 8 décisions récurrentes, 5 sujets hétérogènes, 4 rares, 3 tirés au hasard. Exploration gratuite sur les citations (TF-IDF, verbes, chiffres, diversité programmes), fiches définissant preuve/inclusions/exclusions, puis calibration indépendante et audit d'environ 100 paires. Cibles indicatives 95 % précision oppositions, 90 % rapprochements, avec intervalles et effectifs. Les accords unanimes ont aussi de la valeur. Garde le schéma historique A/B/X/N avec métadonnées et matrice explicite de relations, puis éventuelle correspondance Q4. Banque de dix sujets (SMIC, propriété publique, recherche, justice, PFAS, IA, police, école, fin de vie, gratuité).

### DeepSeek, pensée profonde

N'a pas lu les citations locales. File stratifiée par largeur des candidatures, comparaisons manquantes, matière positionnelle, sujets rares ; extraction acteur/action/objet/modalité/périmètre/condition et preuve. Q4 réutilisable ; séparer positions et facettes. Calibration 50–100 observations, 20–30 questions, métriques par strate et paires, X/N et stabilités. Sa doctrine est bonne, mais certains exemples contredisent la doctrine : opposition supposée des soins palliatifs à l'aide à mourir, mécanismes IA non exclusifs et « pas d'objectif chiffré » pris pour un non. À rejeter ou reformuler, pas à recopier dans le JSON.

### Gemini Neon

Préconise une première vague gain rapide (SMIC, propriété publique, fin de vie, Nouvelle-Calédonie), deuxième vague gros sujets hybrides, troisième catalogue/facettes. Clustering lexical/embeddings locaux comme découverte, pas vote ; largeur de programmes et concentration des objets, pas seul volume. Séparer assertions orientées et cumulables (règles renforcées, règles allégées), conserver hors champ/indéterminé. Certains prototypes restent trop composites : indépendance et responsabilité disciplinaires des magistrats peuvent coexister ; niveau du SMIC et indexation peuvent évoluer séparément ; transparence des corpus et dérogation RGPD ne sont pas forcément des opposés. Les contre-exemples doivent servir à tester les règles.

### Kimi K3.1 Pro Thinking

Propose une grille particulièrement utile : valeur attendue × « questionnabilité », issue d'un échantillon de citations. Quatre combinaisons (fort/faible volume × clivage récurrent/hétérogène), pas d'axe forcé ; sujets avec positions validées, descripteurs seulement, ou non traités/illisibles. Contrairement aux deux exemples précédents, sépare explicitement soins palliatifs et aide à mourir, interdiction PFAS et dérogation, niveau SMIC et mécanismes. Distingue différence non polaire, opposition et accord. Réserve des sujets rares, lit intégralement les petits sujets, contrôle des cas limites et test d'affichage synthétique avant extension. Avis méthodologique, pas validation des citations.

## 3. Contrôle local exploratoire des prototypes

Les exemples suivants proviennent du texte des fiches de l'export, pas des titres et pas d'une inférence à partir des candidats. Ne constituent pas des annotations scellées.

- **Fin de vie (10 fiches, 5 candidats, toutes lues)** : plusieurs textes sur le développement des soins palliatifs ; un texte associe droit de mourir avec assistance et accès garanti aux soins palliatifs (m-melenchon-0894). Un refus d'incitation à l'euthanasie des personnes handicapées (m-philippot-0067) ne suffit pas à affirmer une opposition à toute légalisation, vu le périmètre explicite. Droit général à l'aide à mourir, modalités exactes et palliatif sont des observations distinctes ; vérifier le contexte des formulations générales.
- **Gratuité école (6 fiches, 4 candidats, toutes lues)** : cantine gratuite, cantine à 1 euro, réduction pour les familles nombreuses, fournitures, tarifs avantageux. Une comparaison intéressante existe sur la restauration scolaire, mais une réduction ciblée ne démontre pas à elle seule une opposition à une gratuité plus large. Transport et fournitures sont des objets différents. Le code pourrait porter le tarif et les bénéficiaires séparément.
- **Nouvelle-Calédonie (11 fiches, 7 candidats, toutes lues)** : indépendance et refus d'État doté de nationalité/reconnaissance internationale, dégel du corps électoral et abandon du processus de dégel immédiat, négociations/consultation, plan économique. Au minimum deux décisions distinctes à examiner : indépendance/forme institutionnelle et dégel électoral (vérifier le mécanisme et le calendrier précis). Une demande de négociation ou d'accord ne code pas une position sur l'indépendance.
- **SMIC (76 fiches, 16 candidats, échantillon une par candidat)** : des hausses explicites avec valeurs nettes/brutes, une hausse du seuil national accompagnée de déconcentration, baisse de cotisations salariales pour modifier le net, salaires hors SMIC, indexation et négociation. Séparer niveau du SMIC brut, montant net lorsque le texte le précise, mécanisme d'indexation, cotisations et portée géographique. On peut documenter une convergence sans inventer une baisse ou opposition non observée.
- **Propriété publique (57 fiches, 12 candidats, échantillon une par candidat)** : maintien de l'actionnariat EDF, réorganisation du groupe, nationalisation des autoroutes à échéance des concessions, socialisation bancaire, expropriation sans indemnité, gestion publique exceptionnelle. La comparaison doit porter sur l'actif, l'objet (propriété/exploitation/gouvernance), le mécanisme, le calendrier. La direction générale seule peut servir de facette mais pas d'opposition sans comparer des périmètres.

## 4. Proposition de lancement (à valider)

D'abord distinguer le chantier Q3 de celui de la couverture des sujets ; Q4 n'est pas un préalable. L'audit ne doit pas se borner aux 188 nouveaux sujets : les 25 existants ont parfois des camps trop grossiers.

1. Lot pilote séparé : salaires/SMIC, nationalisations, fin de vie, gratuité école, Nouvelle-Calédonie, recherche/universités, magistrats, police, IA, pollutions/PFAS. Ajouter ensuite des sujets tirés au hasard hors de cette liste et une famille numérique/culture ou institutionnelle moins couverte. Le nucléaire existant sert de contrôle positif/négatif. Pour les petits sujets, lire tout ; dans les grands, tirer par diversité des sources et programmes, familles lexicales, cas atypiques et hasard. Séparer découverte/calibration d'un lot neuf quand possible.
2. Construire, par citation et sans nom des candidats, un registre de décisions élémentaires : identifiant, action, objet, public, périmètre, instrument, quantité, échéance, condition et exception, statut de preuve. Les facettes peuvent se cumuler. Une ouverture à condition n'est pas la négation d'une ouverture ; elle doit être examinée dans le même objet et public.
3. Chaque question de position doit avoir une preuve pour chaque option utilisée, exemples limites, conditions de comparaison. État N = pertinent mais non tranchable, X = autre objet/aspect, technique non traité distinct. Absence de mention ≠ opposition. Une convergence de plusieurs textes est un résultat même sans antagonisme. En cas d'oppositions potentielles, vérifier si le même programme pourrait contenir les deux sans contradiction, puis contrôler le périmètre, les exceptions et le temps. Si compatible, relation de complémentarité/similarité/différence, pas d'arc d'opposition.
4. Réutiliser les interfaces historiques et le principe des questions fermées lorsque proprement mutuellement exclusives. En expérimentation, facettes/valeurs structurées et relations explicites : ne changer aucun format en production avant test et arbitrage. Prévoir des identifiants stables et la correspondance future avec les observations Q4.
5. Contrôle indépendant à l'aveugle des réponses **et des relations** ; échantillon d'oppositions, accords, différences non polaires et comparaisons manquées. Ne pas forcer une question si la citation ne le permet pas. Rapporter couverture technique, substantielle et comparative (paires de programmes), précision de chaque relation avec effectifs, erreurs de sens, stabilité par taille de sujet, couverture par catégorie et candidats. Les cas de découverte ne sont pas un test de confirmation indépendant.
6. Si résultats satisfaisants, étendre par petites vagues de 20 sujets, y compris les rares et peu documentés. Les modèles forts peuvent proposer/contre-expertiser les formulations, réserver les lecteurs de pipeline au codage après validation des questions. Pas d'appel payant ou de fusion sans accord distinct.

**Décision à prendre :** commencer par constituer le paquet pilote anonyme, sceller les propositions de deux lecteurs de conception et faire confronter leurs questions à des citations inédites. Aucun modèle Claude requis à cette étape.
