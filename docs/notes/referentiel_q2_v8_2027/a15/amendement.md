# A15 : préciser `a_eco` (validé, testé, gelé)

Écrit le 25 décembre 2026 par Claude Opus 5.6. **Olivier a retenu les quatre propositions D1 à D4 le même jour.** La rédaction a été arrêtée avec Dot, puis testée ([calibration](calibration.md)) : [la première série échoue sur un critère](resultats_serie_1.md). Le texte ci-dessous est la rédaction 2, l'unique réécriture prévue : [la réserve remplit les quatre critères](resultats_serie_2.md). **Gelé le 25 décembre au commit `7382a96`** (méthode `essai-q2-v8-a15`), sur la branche du référentiel seulement ; rien n'est appliqué en production. Le lot 01 est retiré, sans avoir été ouvert par un juge. Aucun lot principal n'a été consulté : les cas viennent de fiches déjà vues, du pilote, ou sont inventés. Aucun appel payant.

## Ce qui ne va pas dans le texte actuel

1. **« Le niveau d'un service public »** peut désigner l'offre ou le résultat. C'est le cas indéterminé du pilote.
2. **Le domaine et l'argent se contredisent.** Le « oui » cite les agents publics et le volume de la dépense ; le « non » exclut la sécurité, la justice, la défense et l'investissement pour l'environnement. Or `eco_destination` a une option « régalien », impossible à atteindre si ces mesures restent fermées. Olivier a pourtant validé cette option pour des postes de policiers, de magistrats et de douaniers (étalons A12, 20 décembre).
3. **Une phrase ajoutée à toutes les conditions** dit qu'« un objectif seulement annoncé compte s'il porte clairement sur ce sujet ». Avec elle, « relever le niveau en maths » ouvre l'économie, puisque l'école est citée.

Le problème dépasse le pilote. Sur 108 fiches tirées au hasard, la relecture humaine et la lecture publiée ouvrent ou ferment l'économie de la même façon 71 fois (66 %), avec le même texte de `a_eco` (il n'a pas changé entre la v7 et la v8). 23 fiches ne sont ouvertes que par la relecture humaine, 14 que par la lecture publiée. Cet écart ne dit pas qui a raison, ni qu'il vient du seul texte.

## Le principe

**Ce que le public fournit, paie ou règle ouvre l'économie. L'état du monde qu'on espère ne l'ouvre pas.** Le domaine ne compte plus : c'est le levier qui ouvre.

| Ce que dit la mesure | `a_eco` |
|---|---|
| Un levier change : impôt, aide, travail, prix, marché, propriété, offre publique, argent annoncé | oui |
| Un objectif sans moyen, mais qui dit dans quel sens irait un levier | oui |
| Un résultat, sans levier reconnaissable | non |
| Un coût probable que le texte n'annonce pas | non |

## Le texte proposé

La question ne change pas : « La mesure tranche-t-elle un choix de politique économique ou sociale ? » Depuis la première version, les précisions de Dot disent ce que D1 a tranché : un droit social reconnu suffit, même sans modalités, alors que « garantir un médecin à chacun » reste un résultat. Pour un simple changement de gestion, `eco_depense` parle désormais d'un volume « étayé par le texte » : il ne prétend pas que l'effet réel est nul. La rédaction 2 lève les deux ambiguïtés de la série 1 : une condition générale d'accès compte, une décision individuelle de discipline non ; créer une activité publique ou en transférer la gestion compte, composer un organe de direction non. La phrase générale sur les objectifs est retirée pour cette condition seule, puisque le texte dit lui-même quand un objectif suffit.

**Oui.** Quel que soit son domaine, elle change l'un de ces leviers : impôts ou cotisations ; revenus, prestations ou aides, y compris aux entreprises ; droit du travail, prix ou règles d'un marché ; propriété publique ou privée d'une activité, y compris la création d'une activité publique, ou passage de sa gestion du privé au public ou l'inverse ; offre d'un service public ou d'une protection sociale (ouverture, fermeture, places, agents, tarif, conditions générales d'accès) ; argent public que le texte engage ou retire lui-même (montant, budget, moyens, recrutements, programme d'investissement), y compris pour la sécurité, la justice, la défense, la culture ou l'environnement. Un objectif sans moyen suffit s'il dit dans quel sens irait l'un de ces leviers (« réduire la dépense publique », « sortir du tout-marché », « développer les transports publics »), ou s'il reconnaît un droit social à une prestation ou à l'accès à un service, même si les modalités restent à préciser (« faire du logement un droit »).

**Non.** Elle ne change aucun de ces leviers, ou on ne peut pas dire lequel : un résultat à atteindre, sans moyen, droit formulé ni modification directe de l'offre ou de l'accès (« relever le niveau en maths », « en finir avec les déserts médicaux », « garantir un médecin à chacun ») ; une règle de discipline, de fonctionnement ou de gouvernance, un contrôle, une peine, un organisme, une action de formation ou d'information, une réorganisation, dont le coût n'est qu'une conséquence que le texte n'annonce pas ; une norme ou une interdiction qui protège l'environnement ou les personnes (contenus en ligne, algorithmes, encadrement des enfants), sans changer le droit du travail, un impôt, un prix, une aide ni la propriété d'une activité.

**`eco_depense`, option « inchangé »**, avec deux ajouts en gras :

> Pas d'effet sur le volume des dépenses ni des prélèvements : règle sans coût, **frais de mise en œuvre que le texte n'annonce pas**, charge déplacée d'un public à un autre, ou effets qui se compensent ; **service existant repris en gestion publique ou confié au privé, sans changement de volume étayé par le texte** ; aide ou avantage recentré, ciblé ou redirigé vers d'autres bénéficiaires ou d'autres usages, sans que le total baisse ou augmente

**Inchangés** : `eco_marche`, `eco_transfert`, `eco_destination` et `cout`. Un coût non annoncé reste donc estimé dans `cout` : l'information n'est pas perdue, elle ne donne simplement plus de direction. Les lectures déjà payées de `eco_destination` restent valables.

## Étalons proposés

Tableau produit par `python etalons_a_eco_2027.py`. La dernière colonne applique la formule du code, règle A12 comprise, avant force et ampleur. D1 à D4 : la réponse dépend d'une décision, plus bas. « Contradictoire » : le texte actuel soutient les deux réponses.

<!-- tableau -->
| | Cas | Texte actuel | `a_eco` proposé | Budget | Règles, propriété | Qui gagne | Destination | Axe économique |
|---|---|---|---|---|---|---|---|---|
| | **Résultat ou offre** | | | | | | | |
| R1 D1 | Remontée du niveau en maths et lecture. Un résultat des élèves. Rien ne dit ce que l'école recevrait ou changerait. | flou | **non** | – | – | – | – | aucune note |
| R2 | Recruter 90 000 enseignants. Des agents publics en plus. | oui | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| R3 D1 | En finir avec les déserts médicaux. Le résultat peut venir d'une contrainte, d'une prime ou de recrutements : le levier est inconnu. | flou | **non** | – | – | – | – | aucune note |
| R4 | Moratoire sur la fermeture d'hôpitaux et de maternités. L'offre est nommée, et le sens aussi : elle ne baisse plus. | oui | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| R5 D1 | Atteindre 400 000 logements par an. Ni qui construit, ni avec quel argent, ni selon quelles règles. | flou | **non** | – | – | – | – | aucune note |
| R6 | 200 000 logements sociaux par an. Une offre publique, même sans montant. | oui | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| R7 | Sortie des établissements disciplinaires au mérite. Une décision de discipline, prise au cas par cas. Ce n'est pas une condition générale d'accès. | non | **non** | – | – | – | – | aucune note |
| | **Objectif qui tranche** | | | | | | | |
| O1 | Baisser la dépense publique. L'objectif dit le sens. Aucun moyen n'est exigé. | oui | **oui** | réduit | inchangé | neutre | autre | droite (+0,50) |
| O2 | Sortir de la société du tout-marché. L'objectif dit que le marché recule, pas que l'État dépense plus. | flou | **oui** | inchangé | encadre | neutre | – | gauche (−0,50) |
| O3 | Développer les transports collectifs. Plus d'offre publique, sans chiffre. | oui | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| O4 D1 | Faire du logement un droit fondamental. Cas limite : une protection sociale est promise, mais rien ne dit ce qui changerait. | flou | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| O5 D1 | Atteindre le plein emploi. Tout le monde peut le viser, par des voies opposées. | flou | **non** | – | – | – | – | aucune note |
| | **Argent public annoncé** | | | | | | | |
| B1 D3 | 10 000 policiers et gendarmes de plus. Postes annoncés. La destination neutralise la dépense : aucune note en économie. | contradictoire | **oui** | augmente | inchangé | neutre | régalien | aucune note |
| B2 D3 | Porter le budget de la défense à 3,5 % du PIB. Même règle que les postes de police. | contradictoire | **oui** | augmente | inchangé | neutre | régalien | aucune note |
| B3 D3 | Moyens pour le recueil des plaintes. Des moyens sont annoncés, même sans montant. Accueil des plaintes et des victimes par la police ou la justice. | contradictoire | **oui** | augmente | inchangé | neutre | régalien | aucune note |
| B4 | Peines planchers. Une règle pénale. Les places de prison qu'elle demanderait ne sont pas annoncées. | non | **non** | – | – | – | – | aucune note |
| B5 | Plan d'investissement nucléaire et hydroélectrique. Investissement annoncé, vers une filière : aucune note en économie. | flou | **oui** | augmente | inchangé | neutre | filières | aucune note |
| B6 | 10 Md€ par an pour le ferroviaire. Équipement collectif. | oui | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| B7 D3 | 3 Md€ par an pour rénover les bâtiments de l'État. Crédits annoncés. Leur but écologique se lit sur l'axe écologie. | contradictoire | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| B8 D3 | 1 Md€ par an pour restaurer rivières et zones humides. Même règle, pour la nature. | contradictoire | **oui** | augmente | inchangé | neutre | autre | gauche (−0,50) |
| B9 | Interdire le chalutage dans les aires marines protégées. Norme de protection, sans impôt, prix, aide ni propriété. | non | **non** | – | – | – | – | aucune note |
| B10 D3 | Aide aux petites communes pour leur patrimoine. Une aide publique, même culturelle et entre collectivités. | flou | **oui** | augmente | inchangé | neutre | autre | gauche (−0,50) |
| B11 D3 | Financer l'aide psychologique et sociale aux victimes. Un service aux personnes, distinct de la procédure : pendant de B3. | flou | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| | **Coût accessoire** | | | | | | | |
| C1 D2 | Contrôle annuel de la réalité des études. Un contrôle a un coût, mais le texte n'engage pas d'argent. | non | **non** | – | – | – | – | aucune note |
| C2 D2 | Recruter 500 agents pour contrôler la réalité des études. Le même but, mais des postes annoncés. | contradictoire | **oui** | augmente | inchangé | neutre | régalien | aucune note |
| C3 D2 | Responsable formé obligatoire dans le périscolaire. Règle de protection des enfants. Son coût n'est pas annoncé. | non | **non** | – | – | – | – | aucune note |
| C4 D2 | Interconnecter les données environnementales et sanitaires. Un chantier administratif, sans budget annoncé. | non | **non** | – | – | – | – | aucune note |
| | **Gestion et propriété** | | | | | | | |
| G1 D4 | Créer un service public des ordures. Le service existe déjà : la gestion devient publique, l'offre ne s'étend pas. | oui | **oui** | inchangé | encadre | neutre | – | gauche (−0,50) |
| G2 D4 | Service public de la petite enfance, avec un droit opposable à la garde. L'offre s'étend, et de l'argent est annoncé. | oui | **oui** | augmente | inchangé | neutre | services | gauche (−0,50) |
| G3 D4 | Privatiser l'audiovisuel public. Symétrique de G1 : la propriété change. Aucune baisse de dépense n'est annoncée. | oui | **oui** | inchangé | libéralise | neutre | – | droite (+0,50) |
| G4 | Seuils thermiques et pauses obligatoires au travail. Protège des personnes, mais par le droit du travail. | oui | **oui** | inchangé | encadre | neutre | – | gauche (−0,50) |
| G5 | Recentrer le crédit d'impôt recherche sur l'industrie. Le levier est touché ; aucune direction, donc aucune note. | oui | **oui** | inchangé | inchangé | neutre | – | aucune note |
| G6 D4 | Gouvernance mixte du pôle public du médicament. Fixe qui siège, sans transférer la gestion. Créer ce pôle compterait. | oui | **non** | – | – | – | – | aucune note |
<!-- /tableau -->

Aucun de ces cas ne contredit un étalon déjà validé par Olivier.

**La frontière des victimes** (B3 et B11), précisée par Dot : l'accueil et le recueil des plaintes par la police ou la justice sont régaliens ; un accompagnement social ou médical distinct de la procédure est un service aux personnes. Si la fiche ne permet pas de choisir, le juge répond « indéterminé ». Cette règle vit dans les étalons : le texte de `eco_destination` ne change pas, car il ferait relire et repayer toutes les destinations, et les juges ne la voient donc pas.

## Ce qu'Olivier a décidé le 25 décembre

La colonne « Retenu » vaut pour les quatre lignes.

| | Question | Retenu | Écarté | Ce que cela change |
|---|---|---|---|---|
| **D1** | Un résultat sans levier (niveau en maths, déserts médicaux, plein emploi) situe-t-il en économie ? | Non : tous les camps peuvent le viser. Mais un droit social promis (logement) compte. | Fermer aussi les droits promis sans contenu. | Décide des intentions vagues, les plus nombreuses. |
| **D2** | Un coût que le texte n'annonce pas compte-t-il ? | Non. | Oui : toute mesure qui coûte est à gauche. | S'écarte de la relecture humaine sur 8 fiches, comme le contrôle des études ou le responsable du périscolaire. |
| **D3** | De l'argent annoncé hors du social (police, défense, culture, environnement) compte-t-il ? | Oui. La règle A12 retire ensuite la direction pour le régalien et les filières. | Garder l'environnement et la culture hors de l'axe. | Environ 380 propositions s'ouvriraient, dont 118 régaliennes, sans note. |
| **D4** | Reprendre en public un service qui existe déjà augmente-t-il la dépense ? | Non : c'est la propriété qui change. Même règle, en miroir, pour une privatisation. | Oui : créer un service public vaut toujours plus de dépense. | La mesure reste à gauche, mais deux fois moins (−0,50 au lieu de −1,00). |

## Ordres de grandeur

Calculés par mots-clés sur les propositions publiées ; les fiches du tirage n'entrent que dans ces totaux. Moyennes simples pour les 17 programmes d'au moins 100 propositions, sur une échelle de −100 à +100. Ce ne sont pas les positions de la carte.

- **D3** : les moyennes bougent de 1,3 point au plus.
- **D1 et D2** : 960 propositions n'ont pour direction que « budget en hausse », sans argent annoncé et avec un coût faible, nul ou non lu. Si toutes perdaient leur note, les moyennes bougeraient d'environ 5 points au plus. C'est une borne très haute : sur 28 déjà vues, parcourues par Claude, 2 se fermeraient et 4 seraient discutables.

## Plan de test, sans toucher à la confirmation

1. **Confronter** cette rédaction et celle de Dot : fait le 25 décembre.
2. **Calibration** : 24 fiches neuves, 4 par famille du tableau et 4 témoins sans rapport, tirées par une règle et une graine écrites d'avance. Elles sont prises hors des 204 fiches du tirage, hors de leurs passages et de leurs quasi-doublons.
3. Chaque juge répond aux cinq questions du bloc économie, une fois avec le texte actuel et une fois avec le nouveau, dans deux conversations neuves. Les quatre retours sont scellés avant toute comparaison.
4. **Critères, fixés maintenant** : avec le nouveau texte, au moins 21 accords sur 24 pour `a_eco` et pas moins qu'avec l'ancien ; une fiche indéterminée au plus ; deux écarts au plus qui changent le sens ou la présence d'une note.
5. **En cas d'échec** : une seule réécriture, puis 24 autres fiches. Ensuite, Olivier choisit entre garder l'ancien texte et ne plus décider sur l'économie.
6. **En cas de succès** : nouvelle version gelée, avec ses propres empreintes et son propre dossier. Les 180 fiches, leur répartition et leurs textes ne changent pas, puisque le tirage ne dépend pas du questionnaire. La confirmation reste scellée. Le pilote reste attaché à l'ancienne version.

Avec 24 fiches, le test voit un gros défaut, pas une petite amélioration. Et deux juges d'accord sur un texte clair ne prouvent pas que la règle est la bonne : c'est l'objet de D1 à D4.

Avant la renotation, il faudra aussi vérifier que les lecteurs de production suivent le nouveau texte, sur ces étalons et ceux d'A14. Cet essai est payant et demandera un accord à part.
