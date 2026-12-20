# Suivi : relecture au hasard des réponses q2, par des humains et par des modèles forts (à partir du 2026-11-27)

> Sous-fichier de [SUIVI_PROJET.md](../../SUIVI_PROJET.md) (sommaire et état courant). Précédent : [13](13_2026-12-02_questionnaire_v8.md) · Suivant : [15](15_2026-12-07_mise_a_jour_et_modeles_dans_env.md). Écrit du 27 au 29 novembre sur la branche `claude/gracious-grothendieck-481bcb`, fusionnée dans `pipeline-unifie` le 2026-12-02 ; numéroté 14 parce que le 12 était pris entre-temps

## 2026-11-27 : relecture humaine d'un échantillon tiré au hasard

- But : mesurer la justesse d'ensemble des réponses q2 publiées, et pas seulement celle des litiges.
- Commandes : `relecture_q2_2027.py aleatoire` (tirage) et `bilan-aleatoire` (bilan), dans [relecture_aleatoire_q2_2027.py](../../relecture_aleatoire_q2_2027.py).
- Tirage : 120 propositions de l'export, avec une graine journalisée.
  - Strates : candidat × arbitrage. Les fiches arbitrées sont surreprésentées et repondérées au bilan.
  - Tirage systématique par thème.
- Saisie à l'aveugle : les réponses des modèles ne sont jamais montrées. La page est publiée en artifact privé sur claude.ai (`web/relecture_aleatoire_q2_2027.html`).
- La relecture est partagée entre plusieurs relecteurs :
  - chaque réponse porte l'identifiant opaque du relecteur ;
  - le sens de parcours se règle (depuis le début ou depuis la fin) ;
  - une seconde lecture de la même fiche est rangée dans la collection `doublons` ;
  - le bilan compte les fiches par relecteur.
- Le résumé `donnees/relecture_aleatoire_q2_2027.json` passe dans `meta.relecture_aleatoire` de l'export (page Coulisses). Il n'est affiché que quand la relecture est complète.
- État au 2026-11-28 : 5 fiches relues sur 120.

## 2026-11-28 : relecture d'essai par trois modèles forts

### Méthode

- Commande : `relecture_q2_2027.py relecture-llm`, dans [relecture_llm_q2_2027.py](../../relecture_llm_q2_2027.py).
  - Sans `--max-cost`, la commande reste en plan.
  - Cache : `runs/relecture_q2_2027/aleatoire/llm/cache.json`.
  - Analyse : `llm/analyse.md` et `llm/analyse.json`, dans le même dossier `runs/relecture_q2_2027/aleatoire/`.
- Modèles, tous avec un effort moyen et un appel par fiche :
  - `anthropic/claude-opus-5.5` ;
  - `openai/gpt-6.2-sol` ;
  - `google/gemini-4-argon`.
- Chaque modèle reçoit la fiche masquée (titre, résumé, citation, passage, lexique) et les questions de la page humaine, avec « ne sait pas » et « ne s'applique pas ». Il ne voit ni les réponses de production ni l'identifiant de la fiche. Il ajoute un commentaire.
- Rien n'est appliqué à la base ni publié.
- Sur les 120 fiches du tirage, toutes ont été lues par les trois modèles : 360 lectures, aucun échec.
- Coût réel :

  | Modèle | Coût |
  |---|---|
  | Opus | 8,77 $ |
  | Sol | 2,78 $ |
  | Argon | 2,74 $ |
  | **Total** | **14,28 $** |

  Plafonds approuvés : 6 $ pour les 20 premières fiches, puis 14 $ pour l'extension.
- Le plafond se contrôle sur l'estimation prudente par fiche (0,14 $ Opus, 0,07 $ Sol et Argon). Le coût réel est environ deux fois plus bas (0,073 $, 0,023 $ et 0,023 $ par fiche). Le premier passage s'est donc arrêté avant la fin et un second passage a repris depuis le cache.

### Résultats

- **Accord entre modèles** : 95 à 96 % des questions jugées par deux modèles.
- **Justesse de la réponse publiée** :

  | Référence | Justesse |
  |---|---|
  | Consensus des trois modèles | 96 % (1 516 / 1 577) |
  | Claude Opus 5.5 seul | 90 % |
  | GPT-6.2 Sol seul | 92 % |
  | Gemini 4 Argon seul | 91 % |

  « Consensus » : les questions où les trois modèles répondent la même chose.
- **Lecteurs de production** : les modèles ne les départagent pas (lecteur 1 : 89-90 %, lecteur 2 : 90-92 %).
- **Par famille, avec le consensus pour référence** :

  | Famille | Justesse | Accord entre modèles |
  |---|---|---|
  | Blocs touchés | 98 % | |
  | Dispositif | 97 % | |
  | Sens | 89 % | |
  | Degré | 88 % | |
  | Revenus | 87 % (23 cas seulement) | 70-80 % |
  | Portée | 81 % | 75-83 % |

  La portée et les revenus divisent aussi les modèles entre eux : ce sont les questions les moins bien définies.
- **40 fiches où les trois modèles contredisent ensemble la réponse publiée**, dont 26 arbitrées : l'arbitrage ne corrige pas ces cas. Numéros dans la page de relecture : 2, 6, 7, 9, 10, 20, 22, 23, 27, 38, 39, 41, 48, 49, 50, 55, 56, 59, 60, 69, 73, 74, 75, 82, 83, 85, 88, 95 à 102, 106, 110, 112, 115, 116. Les écarts se regroupent ainsi :
  1. **Blocs cochés à tort : 15 cas.** Par exemple l'économie pour une campagne d'information sur la contraception, la société pour « Transformation révolutionnaire de la société ».
  2. **Degré surévalué : 8 des 12 écarts de degré.** Ce sont des annonces sans contenu : loi de programmation climatique, loi d'orientation sanitaire, veille contre la désinformation, « stratégie nationale », « plan spécifique ». La production y voit parfois aussi un dispositif. Dans l'autre sens, la pension minimum au niveau du SMIC est jugée *notable* par les modèles et publiée *ajustement*.
  3. **Bloc oublié pour une mesure de régulation : 4 cas.** Interdiction de la sous-traitance aux cabinets de conseil, visibilité de la création nationale, label prairies durables ; pour le critère de localisation des commandes publiques, c'est le bloc souveraineté qui manque.
  4. **Sens économique trop marqué sur des mesures neutres** : *libéralise* pour la suppression des subventions à la presse et la plus-value, *augmente* pour « ne pas couper dans la solidarité ».
- **Résumés probablement fautifs** (erreurs d'extraction) :
  - Signalés par les trois modèles :
    - « Rénovation énergétique des bâtiments de l'État » (m-ruffin-0709) : 3 Md€ attribués aux seuls bâtiments de l'État, quand le passage en donne environ 1. Le relecteur humain avait noté la fiche « fidèle ».
    - « Ne pas couper dans la solidarité nationale » (m-tondelier-0885) : le résumé ajoute un engagement absent de la citation.
  - Signalés par deux modèles : musées (gratuité du dimanche omise), éco-score et contrôle de l'ESS (une piste présentée comme une décision), visibilité de la création (cadre européen omis).
- **Sur les 5 fiches relues par un humain** : les modèles s'accordent avec le relecteur à 93-96 %, contre 79 % entre le relecteur et la réponse publiée. C'est trop peu de fiches pour conclure.

### Ce que l'essai permet de conclure, et ce qu'il ne permet pas

- Les modèles ne remplacent pas la relecture humaine : ils lisent le même texte avec les mêmes questions que les lecteurs de production, donc leurs erreurs peuvent aller dans le même sens. Leur consensus est une borne haute de la justesse, pas une mesure.
- Deux relectures humaines sont nécessaires pour conclure :
  1. **Les 40 fiches contestées, à l'aveugle.** Elles disent si le consensus des modèles a raison quand il contredit la production. S'il a raison le plus souvent, une relecture par modèles forts peut servir à repérer les erreurs à corriger.
  2. **Les 120 fiches du tirage.** Elles donnent la justesse publiée avec un intervalle de ±6 à 7 points par famille.

  Les 40 fiches font partie des 120. Si la relecture s'arrête en cours, le sous-ensemble relu n'est plus un échantillon au hasard ; il ne l'est qu'une fois les 120 relues.
- Rien n'est corrigé dans la base : les corrections attendent la relecture humaine.

## 2026-11-29 : tirage complémentaire par axe

### Pourquoi

Parmi les 120 fiches, les petits axes n'ont que 0 à 17 fiches chacun, trop peu pour être jugés. Première analyse par axe des lectures des modèles :
- les deux points les plus fragiles sont `soc_libertes` (la production voit un effet sur les libertés là où les modèles n'en voient aucun) et les effets par classe de revenu (les modèles eux-mêmes ne s'accordent qu'à 75 %) ;
- l'économie est solide sur le sens, mais sa frontière est floue (7 mesures comptées à tort, 3 oubliées) ;
- l'écologie et les contre-pouvoirs tiennent.

### Le tirage

- Commande : `relecture_q2_2027.py aleatoire --tirage axes`, graine 20271129, réalisé le 2026-11-29.
- 105 propositions : 15 pour chacun des axes société, souveraineté, immigration, droits, contre-pouvoirs, alliances et défense.
  - Chaque proposition est tirée parce que sa réponse publiée ouvre le bloc.
  - Les 120 fiches du tirage au hasard sont exclues.
  - Les axes rares tirent d'abord ; une proposition n'est tirée qu'une fois.
- Viviers : droits 168, alliances 226, immigration 279, défense 301, contre-pouvoirs 943, société 968, souveraineté 981.
- Page à part : titre neutre, l'axe tiré n'est pas montré. Publiée en artifact privé : https://claude.ai/artifact/NKGjQQLkWP5bCqHWermGLb, avec sa propre base de réponses.
- Le bilan et le résumé public du tirage au hasard n'en dépendent pas.
- Ce tirage mesure les blocs publiés (justes ou cochés à tort) et le sens de leurs questions. Il ne mesure pas les blocs oubliés.

### Lecture par les modèles

- Commande : `relecture-llm --tirage axes`. Elle ajoute une table par axe.
- Lancée le 2026-11-29 avec un plafond de 16 $ : 315 lectures, aucun échec, 12,56 $ (Opus 7,72 $, Sol 2,43 $, Argon 2,40 $). Le plafond, contrôlé sur l'estimation prudente, a arrêté Argon à 83 fiches ; un second passage a fini les 22 restantes (0,51 $).
- Ce qu'auraient coûté les 120 premières fiches chez cheaperinference, d'après leurs tarifs affichés : environ 8,80 $ au lieu de 14,27 $ (−38 %). Pas de bascule en cours de route : cheaperinference n'est branché que pour les modèles de décision, et il faudrait vérifier sur une fiche le schéma strict, l'effort et le coût renvoyé. À reconsidérer pour un gros run.

### Résultats par axe (consensus des trois modèles)

- Les modèles s'accordent sur le sens des questions de chaque axe (85 à 100 %). Le défaut principal est l'attribution de la mesure à l'axe, pas son sens.

  | Axe | Bloc publié confirmé (consensus) | Sens juste (consensus) | Bloc confirmé, modèle par modèle |
  |---|---|---|---|
  | Droits | 7/14 (50 %) | 5/5 | 47-53 % |
  | Souveraineté | 9/13 (69 %) | 7/8 | 60-73 % |
  | Défense | 9/12 (75 %) | 7/9 (78 %) | 60-73 % |
  | Contre-pouvoirs | 10/12 (83 %) | 14/16 (88 %) | 73-80 % |
  | Société | 10/12 (83 %) | 14/16 (88 %) | 67-80 % |
  | Immigration | 12/13 (92 %) | 9/9 | 80-93 % |
  | Alliances | 8/8 | 7/7 | 73-87 % |

- Ce qui revient :
  - **Droits** : ajouté à des mesures d'immigration ou de préférence nationale (regroupement familial, « BUY French Act », asile, syndicalisation des personnes immigrées) qui ne changent pas un statut de droits selon les modèles.
  - **Souveraineté** : ajoutée à des mesures de coordination européenne ou internationale (polices aux frontières, Conseil de sécurité de l'ONU, dissuasion européenne, ratification des traités).
  - **Défense** : ajoutée à la cybersécurité civile (ANSSI, « Bouclier cyber ») et aux coopérations industrielles. `def_effort` *augmente* est contesté sur les réservistes et les brevets de défense.
  - **Revenus** : les restrictions des aides sociales aux étrangers (AME remplacée par l'AMU, fin des prestations à l'expiration du titre de séjour, conditionnement des aides) sont publiées sans effet sur les ménages. Les trois modèles y voient une forte perte pour les revenus modestes.
- Conséquence : les petits axes ont peu de mesures, donc quelques mesures mal attribuées déplacent le centre d'un candidat (par exemple la cybersécurité qui pousse « plus de moyens militaires »). Le sens étant juste, la direction reste globalement bonne.
- Limites :
  - les chiffres ne sont pas pondérés ;
  - le tirage ne voit pas les blocs oubliés ;
  - les modèles ne sont pas la vérité : la relecture humaine des 105 fiches tranchera.

## 2026-12-20 : relecture au hasard terminée (120 fiches), bilan (sans appel payant)

Les 120 fiches sont relues et complètes au sens de la page v8 (vérifié dans la base de la page) : relecteur 1 99, relecteur 2 19, non identifié 2. Réponses recopiées dans `runs/`, puis `relecture_q2_2027.py bilan-aleatoire` : [bilan détaillé](../relecture_aleatoire_q2_2027.md), [résumé public](../../donnees/relecture_aleatoire_q2_2027.json).

| Ce qui est mesuré (réponses publiées) | Accord avec la relecture |
|---|---|
| Réponses de contenu (degré, portée, sens, revenus) | 258/466 (55 %, 51 à 60 %) |
| Résumés fidèles à la citation | 116/120 (97 %) |
| Blocs non touchés, laissés fermés | 1028/1083 (95 %) |
| Blocs touchés, ouverts aussi | 79/116 (68 %) |
| Dispositif nommé | 87/120 (72 %) |
| Effet sur les classes de revenu | 50/74 (68 %) |
| Degré de changement | 73/119 (61 %) |
| Sens (questions des axes) | 131/264 (50 %) |

- Quand les deux lecteurs sont d'accord, le sens publié n'est juste qu'une fois sur deux (118/234).
- **Le taux baisse au fil de la saisie** (découpage fait à part, pas dans le bilan) : contenu 66 % sur les 36 fiches saisies jusqu'au 9 décembre, 50 % ensuite ; sens 65 % puis 42 % ; les deux relecteurs principaux sont à 57 et 49 % sur l'ensemble de leurs fiches. Cause inconnue : fiches plus difficiles ou façon de juger qui évolue.
- **Limites** : les réponses jugées sont celles publiées au tirage, pas la v8 ; les humains ne s'accordent pas non plus (voir le suivi 13 au 20 décembre).
- Le résumé est désormais publiable : le prochain export mis en ligne l'affichera sur la page Coulisses (`meta.relecture_aleatoire`).
- La page artifact de la seconde lecture n'est plus utilisée : la seconde lecture se fait sur le site, à `/relecture`.
