"""Questionnaire q2, redaction v8 (docs/spec_q2_v8_2027.md), devenue la grille q3 (docs/notes/grille_q3_2027.md). La production
est en q2 depuis la renotation du 2026-11-16 ; les textes de la v7 sont figes dans donnees/gel_q2_v7_2027.json.

q3 (projet du 2026-12-28, methode q3-v1) = v8 + A15 + textes de `degre` et d'`eco_marche` acceptes le 2026-12-26 (A16), sans les
revenus (decision d'Olivier du 2026-12-28) : les questions sur les classes de revenu restent dans leur appel, pour ne pas changer
la lecture des autres, mais leurs reponses ne sont ni arbitrees, ni calculees, ni publiees (`REVENUS_RETENUS`). La nouvelle
question « qui gagne, qui paie » sera lue plus tard, dans un appel a part.

A15 (2026-12-25, methode essai-q2-v8-a15) : `a_eco` s'ouvre sur un levier (impot, aide, travail, prix, propriete, offre
publique, argent annonce) et plus sur un domaine ; un resultat sans levier ou un cout que le texte n'annonce pas ne
l'ouvre pas. Textes de la v8 d'origine figes dans donnees/gel_q2_v8_2027.json.

v8 (A1 a A10) : condition « societe » etendue a la police et a la vie en ligne ; contre-pouvoirs sans les cours
europeennes ; la portee est calculee depuis deux publics (particuliers, professionnels) et leur taille ; questions
descriptives, hors axes et non arbitrees : domaines (societe, institutions, Europe, voie de l'ecologie), statut des
menages, age vise, etendue geographique.

Ce qui change par rapport a q1 (review du 2026-11-10, docs/review_notation_2027.md) :
- une condition oui/non par bloc (`CONDITIONS`), decidee avant les questions du bloc : elle remplace `applies_if`, la
  reponse « indetermine » et les options « non identifiable », « non evaluable », « indeterminable » ;
- doublons retires : `public_vise` (jamais utilise), `changement` (remplace par `degre`, pose a toutes les mesures),
  `faisabilite` (calculee depuis l'instrument, le cout et le financement), `revenus_sens` (calcule depuis les classes
  de revenu), `soc_finalite` (une question oui/non, `soc_egalite` ; la probite passe aux institutions, hors axe) ;
- trois axes ajoutes : institutions (`inst`), alliances (`inter`), effort de defense (`defense`) ; une question
  `financement` ;
- une seule regle de calcul pour tous les axes : note = 100 x sens x force x ampleur, la force et l'ampleur venant du
  levier et du degre de changement (la portee ne compte que pour l'economie et l'ecologie).

Seconde redaction (2026-11-10, apres le premier essai et un audit externe) :
- un seul jugement « la mesure nomme-t-elle un acte ? » (`a_dispositif`) : sans dispositif, le levier est une
  declaration et la precision une orientation generale (calcules, plus demandes) ; `precision` devient calculee depuis
  `a_dispositif` et une question oui/non `chiffree` ;
- economie en trois aspects juges separement : budget public (`eco_depense`), regles et propriete (`eco_marche`), qui
  gagne et qui paie (`eco_transfert`) ; le pouvoir economique n'est plus melange au transfert de revenus ;
- proteger contre une discrimination : la sanction n'est plus comptee comme de l'ordre, mais le sens ne vient plus que
  de la question sur les libertes (plus de bascule automatique du cote des libertes) ;
- classes de revenu, degre, portee, instrument, cout : la question dit qui ou quoi juger et chaque niveau a un repere.

Decisions du 2026-11-11 : l'acces aux droits selon le statut fait partie de l'axe immigration et ne compte plus a part
dans le composite gauche-droite (`ideologie`) ; la protection contre les discriminations garde la regle ci-dessus sur
l'axe societe et devient en plus un indicateur de frequence (`antidiscrimination`).

Institutions (2026-11-11, apres l'essai sur les contre-pouvoirs : 87 notes « partage » pour 12 « concentre », referendum
compte comme un partage quel que soit son objet) : la probite est comptee a part, hors axe (`inst_objet`) ; un axe
contre-pouvoirs (`inst_controle`) ; la democratie directe (`inst_direct`) est un indicateur de frequence, pas un axe
(tous les programmes vont dans le meme sens) ; seule une procedure durable compte comme democratie directe, un
referendum ponctuel est juge sur son objet ; un referendum ou une initiative a la main des citoyens n'affaiblit pas les
contre-pouvoirs, sauf pour annuler une decision des juges ; un effet qui depend d'un contenu encore a ecrire (nouvelle
Constitution) n'est pas note.

Reecriture du 2026-11-16 (relecture humaine de 97 fiches et accord des deux lecteurs sur 11 054 mesures), sans
changer les cles des options (les lectures deja payees se decodent toujours ; leurs cles de cache viennent des textes
figes dans donnees/gel_q2_v5_2027.json) : `portee` compte des personnes ou des organisations avec des reperes chiffres
(un evenement de la vie se compte sur une annee, un statut sur son effectif) ; `degre` tient compte de l'ampleur d'un
changement de parametre (un tiers, un doublement : notable) et separe le droit encadre (notable) de la legalisation
generale (rupture) ; `a_menages` ne ferme plus un objectif fiscal ou social dont on sait qui paierait ou recevrait ;
classes de revenu : on juge les menages touches, meme minoritaires, d'une mesure ciblee sur un statut, mais pas ceux d'une mesure ciblee sur un autre niveau de revenu, et l'ampleur se juge en part du revenu du menage (5 %) ;
`soc_autorite` et `soc_libertes` ont des exemples dans leurs options. Ces questions sont relues par une passe ciblee
(lecture_q2_2027.QUESTIONS_CIBLE).

Redaction des questions (elle compte autant que leur choix) : une question = un jugement rapide et verifiable ; la
question est complete en elle-meme ; les definitions et les exemples sont dans les options, pas dans la consigne ; les
options d'une echelle vont d'un pole a l'autre avec des formulations symetriques ; ce qui releve d'un autre axe est
nomme dans le « non » de la condition. Les memes textes servent a Terra (bareme JSON) et aux modeles de decision
(essai_q2_2027.py).

Conventions de calcul (publiques, a documenter avec la methode) : les options d'une echelle sont equidistantes (-1 a
+1) ; une condition est remplie a partir d'une probabilite de 0,5 ; note = 100 x sens x force x ampleur.
"""
from __future__ import annotations

import re
from typing import Any

import descripteurs_2027 as D
import questionnaire_2027 as Q1

VERSION = "q2"
OUI, NON = "oui", "non"

# --- Conditions : une question oui/non par bloc, sur l'objet de la mesure ------------------------------------------------
CONDITIONS: dict[str, dict[str, str]] = {
    "a_dispositif": {
        "question": "La mesure nomme-t-elle l'acte que l'État accomplirait, de sorte qu'on saurait quoi écrire dans une "
                    "loi, un décret, un budget ou un mandat de négociation ?",
        "oui": "Elle dit ce qui serait créé, modifié, supprimé, financé, interdit, imposé ou refusé : une prestation, un "
               "impôt, une règle, un organisme, un recrutement, un équipement désigné, le rejet d'un texte précis, une "
               "règle précise à obtenir dans une négociation. Un chiffre n'est pas nécessaire.",
        "non": "Elle énonce un objectif, une valeur, une priorité ou un résultat, même chiffré (« atteindre 400 000 "
               "logements », « ramener les prélèvements à 40 % du PIB ») ; ou elle annonce une réforme, un plan, une "
               "stratégie ou un « droit à » sans dire ce qui changerait ; ou elle se borne à « renforcer », « garantir », "
               "« soutenir », « encourager », « défendre »."},
    "a_menages": {
        "question": "Peut-on dire, à la lecture de la mesure, quels particuliers paieraient ou recevraient plus ou moins "
                    "d'argent ?",
        "oui": "Elle change un salaire, une pension, une allocation, une bourse, un impôt ou une cotisation payés par des "
               "particuliers, un prix, un loyer, un tarif, un remboursement, le prix d'un service aujourd'hui payant, "
               "l'âge ou les conditions de départ à la retraite, la rémunération des stagiaires ou des apprentis, une "
               "prime ou une aide versée aux particuliers (rénovation, véhicule, chauffage), ou les conditions pour "
               "toucher une prestation ou obtenir un logement social. Un objectif suffit s'il désigne qui paierait ou "
               "recevrait : « baisser les impôts » touche les contribuables, « revaloriser les petites retraites » les "
               "retraités modestes.",
        "non": "Elle ne touche que des entreprises, des administrations ou des règles, sans montant payé ou reçu par des "
               "particuliers ; ou son effet sur le budget des ménages est indirect ou lointain (croissance, emploi, "
               "construction, qualité d'un service, équipement public ouvert à tous) ; ou elle annonce un objectif sans "
               "qu'on puisse dire quels particuliers paieraient ou recevraient (« une fiscalité plus juste »)."},
    "a_eco": {   # amendement A15 : textes testes par deux juges, docs/notes/referentiel_q2_v8_2027/a15/proposition.json
        "question": "La mesure tranche-t-elle un choix de politique économique ou sociale ?",
        "oui": "Quel que soit son domaine, elle change l'un de ces leviers : impôts ou cotisations ; revenus, "
               "prestations ou aides, y compris aux entreprises ; droit du travail, prix ou règles d'un marché ; "
               "propriété publique ou privée d'une activité, y compris la création d'une activité publique, ou "
               "passage de sa gestion du privé au public ou l'inverse ; offre d'un service public ou d'une "
               "protection sociale (ouverture, fermeture, places, agents, tarif, conditions générales d'accès) ; "
               "argent public que le texte engage ou retire lui-même (montant, budget, moyens, recrutements, "
               "programme d'investissement), y compris pour la sécurité, la justice, la défense, la culture ou "
               "l'environnement. Un objectif sans moyen suffit s'il dit dans quel sens irait l'un de ces leviers (« "
               "réduire la dépense publique », « sortir du tout-marché », « développer les transports publics »), ou"
               " s'il reconnaît un droit social à une prestation ou à l'accès à un service, même si les modalités "
               "restent à préciser (« faire du logement un droit »).",
        "non": "Elle ne change aucun de ces leviers, ou on ne peut pas dire lequel : un résultat à atteindre, sans "
               "moyen, droit formulé ni modification directe de l'offre ou de l'accès (« relever le niveau en maths "
               "», « en finir avec les déserts médicaux », « garantir un médecin à chacun ») ; une règle de "
               "discipline, de fonctionnement ou de gouvernance, un contrôle, une peine, un organisme, une action de"
               " formation ou d'information, une réorganisation, dont le coût n'est qu'une conséquence que le texte "
               "n'annonce pas ; une norme ou une interdiction qui protège l'environnement ou les personnes (contenus"
               " en ligne, algorithmes, encadrement des enfants), sans changer le droit du travail, un impôt, un "
               "prix, une aide ni la propriété d'une activité."},
    "a_soc": {
        "question": "La mesure change-t-elle ce que les personnes ont le droit de faire, ou la façon dont l'État les "
                    "contrôle et les sanctionne ?",
        "oui": "Elle touche aux libertés individuelles et publiques, aux mœurs, à la vie privée, à la laïcité, aux "
               "discriminations, à l'ordre public, aux pouvoirs de la police, à la doctrine et aux méthodes du "
               "maintien de l'ordre (unités, armes que la police porte ou non et règles de leur usage, techniques "
               "d'interpellation, contrôle de la police), aux peines et à leur exécution (aménagements, remises, "
               "libération conditionnelle, juge de l'application des peines) ou à la surveillance ; ou aux règles qui "
               "décident de ce que les personnes peuvent publier, voir ou garder privé en ligne (contenus, âge "
               "minimal, anonymat, données personnelles), même quand elles s'imposent aux plateformes.",
        "non": "Elle crée ou finance un service, une aide ou un « droit à » une prestation (logement, vacances, "
               "formation, soins) : ce n'est pas une liberté. Ou elle porte seulement sur les effectifs, le budget, "
               "le matériel courant (véhicules, gilets, locaux) ou l'organisation de la police, de la justice ou de "
               "l'administration, sans changer leurs pouvoirs ni leurs méthodes ; ou sur l'entrée et le séjour des "
               "étrangers ; ou sur le contrôle des élus et des institutions ; ou sur les règles économiques imposées "
               "aux entreprises (concurrence, fiscalité, prix)."},
    "a_sov": {
        "question": "La mesure change-t-elle le partage des décisions entre la France et l'Union européenne ou une "
                    "organisation internationale ?",
        "oui": "Elle transfère, partage, reprend ou refuse une compétence, une règle ou une politique commune : traités, "
               "droit européen, budget et politiques de l'Union, accords commerciaux, monnaie, défense commune.",
        "non": "Elle se décide et s'applique en France sans toucher aux règles européennes ou internationales. "
               "Mentionner l'Europe ou une « souveraineté » (industrielle, numérique, alimentaire) ne suffit pas."},
    "a_immigration": {
        "question": "La mesure porte-t-elle sur l'entrée, le séjour, l'asile, l'éloignement ou la naturalisation des "
                    "étrangers ?",
        "oui": "Visas, titres de séjour, régularisation, asile, regroupement familial, contrôles aux frontières, "
               "expulsions, droit du sol, accès à la nationalité.",
        "non": "Elle ne change pas ces règles : elle concerne l'intégration, l'hébergement, l'aide au développement, ou "
               "ne concerne pas les étrangers."},
    "a_droits": {
        "question": "La mesure fait-elle dépendre l'accès à un droit, une prestation, un emploi ou un service de la "
                    "nationalité, du titre de séjour ou de l'ancienneté de résidence ?",
        "oui": "Elle réserve, conditionne, ouvre ou étend un droit selon la nationalité ou le statut : priorité "
               "nationale, délai de résidence pour une allocation, aide médicale des étrangers, droit de vote des "
               "résidents étrangers, emplois fermés ou ouverts aux étrangers.",
        "non": "Elle s'applique à tous de la même façon. Désigner les bénéficiaires par « les Français », « chaque "
               "enfant » ou « les familles » sans exclure personne ne suffit pas."},
    "a_ecolo": {
        "question": "La mesure a-t-elle un effet direct sur l'environnement, le climat, l'énergie ou la biodiversité ?",
        "oui": "Elle change des émissions, une pollution, l'usage des sols, de l'eau ou des ressources, la production ou "
               "la consommation d'énergie, la protection d'espèces ou de milieux.",
        "non": "Son effet sur l'environnement est nul, incertain ou très indirect."},
    "a_institutions": {
        "question": "La mesure change-t-elle qui détient le pouvoir politique, comment ce pouvoir est contrôlé, ou la "
                    "part de décision laissée directement aux citoyens ?",
        "oui": "Elle modifie les pouvoirs du Président, du Gouvernement, du Parlement, des juges, du Conseil "
               "constitutionnel, des collectivités ou des autorités indépendantes, le mode de scrutin, l'indépendance "
               "de la justice ou des médias ; ou elle crée, élargit ou supprime une procédure durable de décision par "
               "les citoyens (référendum d'initiative citoyenne, référendum obligatoire pour une catégorie de textes, "
               "assemblée tirée au sort) ; ou elle porte sur la transparence et la probité des élus et des hauts "
               "fonctionnaires.",
        "non": "Elle réorganise des services, fusionne ou supprime des agences chargées d'appliquer une politique, "
               "change des moyens ou des procédures sans déplacer le pouvoir de décision ; ou elle allège des "
               "autorisations ou des normes pour les entreprises ou les particuliers ; ou elle concerne les associations, "
               "les syndicats ou la vie interne d'un parti ; ou elle change les peines, la procédure pénale ou "
               "l'exécution des peines (juge de l'application des peines) : c'est la société. Un référendum ponctuel "
               "sur un sujet qui n'est pas institutionnel (un traité européen, l'immigration, une réforme) ne suffit "
               "pas, ni le fait de passer par la Constitution pour adopter une règle : c'est l'objet de la règle qui "
               "compte."},
    "a_alliances": {
        "question": "La mesure prend-elle position sur les liens militaires ou stratégiques de la France avec d'autres "
                    "puissances ?",
        "oui": "OTAN et son commandement intégré, relation avec les États-Unis, la Russie ou la Chine, défense européenne "
               "commune, soutien militaire ou sanctions décidés avec les alliés (Ukraine, Russie), opérations et bases "
               "militaires à l'étranger, accords de défense, non-alignement.",
        "non": "Elle porte sur l'aide au développement, la francophonie, le commerce, l'ONU et le droit international, "
               "les seuls moyens de l'armée française, ou un conflit où la France n'est pas engagée aux côtés de ses "
               "alliés (reconnaissance d'un État, médiation, aide humanitaire)."},
    "a_defense": {
        "question": "La mesure change-t-elle les moyens militaires de la France ?",
        "oui": "Budget de la défense, effectifs, armement, dissuasion nucléaire, industrie d'armement, réserve, service "
               "militaire, renseignement militaire, cyberdéfense.",
        "non": "Elle porte sur la police, la sécurité civile, la diplomatie ou les anciens combattants sans changer les "
               "moyens des armées."},
    "a_particuliers": {
        "question": "La mesure change-t-elle directement la situation de personnes en tant que particuliers : leurs "
                    "droits, leurs obligations, leurs revenus, les prix qu'elles paient ou le service qu'elles "
                    "reçoivent ?",
        "oui": "Elle change, dès son application, ce que des personnes peuvent ou doivent faire, ce qu'elles "
               "reçoivent ou paient, ou un service qu'elles utilisent : ménages, salariés, élèves, étudiants, "
               "patients, usagers, locataires, contribuables, consommateurs, mineurs, étrangers. Les usagers d'un "
               "organisme comptent quand le service qu'ils reçoivent change par la mesure elle-même.",
        "non": "Elle ne touche que des entreprises, des professions ou des organismes ; ou son effet sur les "
               "personnes ne passe que par l'économie en général (croissance, emploi, prix futurs, recettes "
               "publiques) ; ou elle ne nomme aucun public (objectif, orientation, politique d'ensemble, position "
               "diplomatique, organisation de l'État) ; ou elle ne touche que des personnes hors de France."},
    "a_professionnels": {
        "question": "La mesure change-t-elle directement les règles, les aides, les impôts ou le marché d'acteurs "
                    "professionnels : entreprises, indépendants, professions, établissements, administrations, "
                    "collectivités ?",
        "oui": "Elle s'impose à ces acteurs dans leur activité, les aide, les taxe, les crée, les supprime, les "
               "nationalise ou change leur marché ; ou elle change l'organisation, les missions, les moyens ou les "
               "agents d'une administration ou d'un établissement (hôpitaux, écoles, EHPAD). Une profession "
               "(médecins, agriculteurs, soignants, enseignants) compte ici, même quand la mesure change son revenu.",
        "non": "Elle ne touche les entreprises et les organismes qu'à travers l'économie en général ; ou elle ne "
               "s'adresse qu'à des particuliers, les administrations n'y faisant qu'appliquer une règle nouvelle ; ou "
               "elle ne nomme aucun acteur (objectif, orientation, position diplomatique)."},
}

# --- Questions ---------------------------------------------------------------------------------------------------------
# type : « choix » (options sans ordre), « echelle » (options ordonnees d'un pole a l'autre) ou « oui_non ».
# famille : « moyen » (ce que le texte prevoit reellement) ou « vise » (ce que la mesure vise, meme seulement annonce).


def _q(libelle: str, type_: str, famille: str, question: str, options: dict[str, str],
       condition: str | tuple[str, ...] | None = None) -> dict[str, Any]:
    """`condition` : une condition, ou plusieurs (la question est posee des que l'une d'elles est remplie)."""
    return {"libelle": libelle, "type": type_, "famille": famille, "question": question, "options": options,
            "condition": condition}


def conditions_de(q: dict[str, Any]) -> tuple[str, ...]:
    c = q["condition"]
    return () if not c else (c,) if isinstance(c, str) else tuple(c)


def ouverte(q: dict[str, Any], remplie: Any) -> bool:
    """La question se pose-t-elle ? `remplie(condition)` dit si une condition est remplie."""
    cs = conditions_de(q)
    return not cs or any(remplie(c) for c in cs)


def _ordre(criteres: dict[str, str], *cles: str) -> dict[str, str]:
    return {k: criteres[k] for k in cles}


_LEVIER = {**D.QUESTIONS["levier"]["criteria"],
           "declaration_ou_symbole": "Acte symbolique ou prise de position, sans autre moyen : reconnaissance, "
                                     "commémoration, appel, soutien ou condamnation"}
_COMPENSE = "ou effets qui se compensent"

QUESTIONS: dict[str, dict[str, Any]] = {
    # --- nature de la mesure : toutes les mesures --------------------------------------------------------------------------
    "taille_particuliers": _q("Particuliers touchés", "echelle", "moyen",
                 "Combien de personnes la mesure touche-t-elle directement ? Un événement de la vie (naissance, "
                 "entrée dans les études, départ à la retraite) se compte sur une année ; un statut (étudiant, "
                 "retraité, locataire) sur tous ceux qui l'ont.",
                 {"petit_groupe": "Un petit groupe : moins de 10 000 personnes environ (un statut rare)",
                  "groupe": "Un groupe : de 10 000 à un million de personnes environ (une classe d'âge, c'est-à-dire "
                            "les personnes nées la même année : environ 800 000 ; les candidats au supérieur une "
                            "année donnée ; les détenus ; les boursiers)",
                  "large": "Plus d'un million de personnes, ou toute la population : les étudiants (environ 3 "
                           "millions), les retraités, les locataires, les salariés, les contribuables, les "
                           "consommateurs d'électricité, les patients de l'hôpital"}, "a_particuliers"),
    "taille_professionnels": _q("Professionnels touchés", "echelle", "moyen",
                 "Combien d'acteurs professionnels la mesure touche-t-elle directement ?",
                 {"quelques_acteurs": "Quelques acteurs : une ou quelques entreprises, un organisme ou une agence "
                                      "(même à créer), quelques sites ou projets",
                  "filiere": "Une profession, une filière ou une catégorie : les agriculteurs, les médecins, les "
                             "hôpitaux, les entreprises d'une industrie (défense, nucléaire, aéronautique), les "
                             "communes d'un type",
                  "plusieurs_filieres": "Plusieurs filières, un grand secteur ou toutes les entreprises : "
                                        "l'industrie, le commerce, le bâtiment, la fonction publique, tous les "
                                        "employeurs, les entreprises aidées en général"}, "a_professionnels"),
    "age_vise": _q("Âge visé", "choix", "moyen",
                 "La mesure vise-t-elle une tranche d'âge particulière, nommée ou impliquée par son public ?",
                 {"tous_ages": "Aucune : tous les âges, ou un public défini par autre chose que l'âge (salariés, "
                               "locataires, patients, contribuables)",
                  "enfants": "Enfants et adolescents, moins de 18 ans : petite enfance, élèves, mineurs, protection "
                             "de l'enfance ; et leurs parents quand la mesure vise l'enfant (garde, allocation pour "
                             "enfant)",
                  "jeunes": "Jeunes adultes, de 18 à 29 ans environ : étudiants, apprentis, premier emploi, service "
                            "national",
                  "ages": "Seniors et personnes âgées, à partir de 55 ans environ : emploi des seniors, retraités, "
                          "pensions, dépendance, EHPAD"}, "a_particuliers"),
    "etendue_geo": _q("Étendue géographique", "choix", "moyen",
                 "Où la mesure agit-elle directement : là où sa règle s'applique, ou, pour une mesure tournée vers "
                 "l'étranger, là où elle cherche son effet ? Une règle européenne ou internationale appliquée ou "
                 "transposée en France compte « nationale ». Une mesure propre à l'outre-mer compte « outre-mer », "
                 "même pour un lieu précis.",
                 {"locale": "Locale : un lieu précis : une commune, une ville, un site, un projet (un aéroport, une "
                            "usine, un canal)",
                  "territoriale": "Territoriale : une partie du pays : une région, la Corse, ou un type de territoire "
                                  "(zones rurales, montagne, littoral, métropoles, quartiers prioritaires)",
                  "outre_mer": "Outre-mer : un ou plusieurs territoires d'outre-mer, ou leurs liens avec l'Hexagone",
                  "nationale": "Nationale : tout le pays, le cas courant",
                  "europeenne": "Européenne : l'Union européenne ou des pays d'Europe (Royaume-Uni, Suisse, Ukraine, "
                                "Balkans) : changer une règle de l'Union ou refuser de l'appliquer, la place de la "
                                "France dans l'Union (sortir, désobéir, renégocier), un texte européen à porter",
                  "mondiale": "Mondiale : hors d'Europe ou le monde entier : d'autres continents, la politique "
                              "étrangère au-delà de l'Europe, une institution ou un accord mondial (ONU, OMC, FMI, "
                              "accord de Paris), l'aide au développement"}),
    "chiffree": _q("Engagement chiffré", "oui_non", "moyen",
                   "La mesure cite-t-elle un chiffre qui l'engage : un montant, un nombre, un taux, un seuil, une durée "
                   "ou une échéance ?",
                   {OUI: "`title` ou `description` donnent au moins un montant, un nombre, un taux, un seuil, une durée ou "
                         "une date propres à la mesure",
                    NON: "Aucun chiffre, ou seulement un chiffre de constat ou de contexte (situation actuelle, "
                         "comparaison)"}),
    "degre": _q("Degré de changement", "echelle", "vise",   # texte A16, accepte par Olivier le 2026-12-26 : dans le doute, le plus bas
                "Quel changement la mesure décrit-elle par rapport aux règles et aux services qui existent aujourd'hui ? "
                "Juge l'acte décrit, pas la force des mots ni l'importance du sujet. Dans le doute entre deux niveaux, "
                "choisis le plus bas.",
                {"ajustement": "Ajustement : aucun acte précis (intention, objectif chiffré sans moyen, « renforcer », "
                               "« refonder », prise de position) ; ou ce qui existe est appliqué, prolongé, gelé, ou "
                               "modifié de moins d'un quart (montant, taux, durée, effectif) ou sans que le texte dise de "
                               "combien ; ou un plan, une étude, une campagne, une instance consultative",
                 "notable": "Changement notable : crée ou supprime un droit, une obligation, une interdiction, une peine, un "
                            "impôt, une prestation, un service ou un organisme doté de pouvoirs ; ou change un montant, un "
                            "taux, une durée ou un effectif d'un quart ou plus ; sans mettre fin à un principe du domaine. "
                            "Un dispositif nouveau, même coûteux ou ambitieux, est un changement notable",
                 "rupture": "Rupture : met fin, pour tout un secteur ou toute la population, à un principe ou à un système "
                            "en vigueur que le texte désigne : nationalisation ou privatisation d'un secteur, sortie d'un "
                            "traité ou de l'OTAN, fin du droit du sol, régularisation générale, retraite par "
                            "capitalisation, suppression d'un impôt majeur ou d'un échelon de collectivités, nouvelle "
                            "République, légalisation ou interdiction générale d'une pratique jusque-là interdite ou "
                            "permise à tous"}),
    # --- dispositif : seulement si la mesure en decrit un -------------------------------------------------------------------
    "levier": _q("Levier", "choix", "moyen",
                 "Par quel moyen principal la mesure agit-elle ? Choisis celui qui porte l'essentiel de l'effet.",
                 _LEVIER, "a_dispositif"),
    "instrument": _q("Instrument juridique", "choix", "moyen",
                     "Quel texte faut-il au minimum pour appliquer la mesure ? Si elle en exige plusieurs, retiens le plus "
                     "difficile à obtenir.",
                     {"decret_ou_arrete": "Décision du Gouvernement dans le cadre des lois et du budget existants : décret, "
                                          "arrêté, circulaire, organisation des services, programmes scolaires, nomination, "
                                          "audit, plan d'action, vote ou veto de la France dans une instance européenne ou "
                                          "internationale",
                      "loi_ordinaire": "Loi votée par le Parlement : droit, obligation, interdiction, peine, organisme ou "
                                       "statut nouveaux ; règle qui s'impose aux personnes, aux entreprises ou aux "
                                       "collectivités",
                      "loi_de_finances_ou_securite_sociale": "Loi de finances ou de financement de la Sécurité sociale : "
                                                             "impôt, taxe, cotisation, niche fiscale ; dépense nouvelle "
                                                             "importante (prestation créée ou revalorisée, recrutements, "
                                                             "plan d'investissement)",
                      "loi_organique": "Loi organique : fonctionnement des pouvoirs publics, statut des élus et des "
                                       "magistrats, règles des lois de finances",
                      "revision_constitutionnelle": "Révision de la Constitution",
                      "traite_europeen_ou_international": "Accord des partenaires de la France : traité, règle ou budget de "
                                                          "l'Union européenne (commerce, concurrence, monnaie, normes "
                                                          "européennes), accord international"}, "a_dispositif"),
    "cout": _q("Ordre de grandeur budgétaire", "echelle", "moyen",
               "Quel est l'ordre de grandeur de l'effet annuel de la mesure sur les finances publiques (État, "
               "collectivités, Sécurité sociale), une fois en place ? Compte seulement la dépense ou la recette que la "
               "mesure crée elle-même, pas ses conséquences en chaîne. Une dépense nouvelle ou une baisse d'impôt est un "
               "coût ; une hausse d'impôt ou une économie est un gain. Sans montant cité, estime d'après le nombre de "
               "personnes concernées et des dispositifs comparables.",
               {"gain_massif": "Recette ou économie de plus de 10 Md€ par an : hausse d'un grand impôt, recul de l'âge de "
                               "la retraite, baisse générale des dépenses",
                "gain_important": "Recette ou économie de 1 à 10 Md€ par an : impôt sur les grandes fortunes, suppression "
                                  "d'une grande niche fiscale ou d'une prestation",
                "gain_modere": "Recette ou économie de 0,1 à 1 Md€ par an : taxe sectorielle, suppression de plusieurs "
                               "agences",
                "gain_faible": "Recette ou économie de moins de 0,1 Md€ par an : suppression d'un organisme ou d'une "
                               "petite dépense",
                "sans_impact_notable": "Ni dépense ni recette publique nouvelle : norme, interdiction, droit, peine, "
                                       "réorganisation, position diplomatique ; aide ou avantage recentré ou redirigé vers "
                                       "d'autres bénéficiaires à enveloppe constante : le texte ne dit ni qu'il économise ni "
                                       "qu'il dépense davantage",
                "cout_faible": "Coût de moins de 0,1 Md€ par an : organisme, étude, expérimentation, aide à quelques "
                               "milliers de personnes",
                "cout_modere": "Coût de 0,1 à 1 Md€ par an : prestation ciblée, quelques milliers de recrutements, plan "
                               "pour un secteur",
                "cout_important": "Coût de 1 à 10 Md€ par an : prestation versée à des millions de personnes, dizaines de "
                                  "milliers de recrutements, baisse d'un impôt important, grand programme d'investissement",
                "cout_massif": "Coût de plus de 10 Md€ par an : retraite à 60 ans, baisse massive de cotisations ou de "
                               "TVA, revenu universel"}, "a_dispositif"),
    "financement": _q("Financement", "echelle", "moyen",
                      "La mesure ou son `passage` disent-ils comment elle serait payée ? Un financement nommé plus loin "
                      "dans le passage, pour d'autres mesures, ne compte pas.",
                      {"non_finance": "Rien n'est dit sur son financement",
                       "evoque": "Un financement est évoqué sans mécanisme vérifiable : croissance attendue, lutte contre "
                                 "la fraude, « économies » non désignées ; ou des recettes nommées dans la même phrase ou le "
                                 "même paragraphe que la mesure, présentées avec elle comme un seul plan, sans qu'il soit dit "
                                 "que cette recette la paie",
                       "designe": "Une recette, une économie ou un redéploiement précis est désigné pour la payer"},
                      "a_dispositif"),
    # --- axes : sens, si la condition de l'axe est remplie -------------------------------------------------------------------
    # Economie : trois aspects juges separement (audit du 2026-11-10). Le niveau du milieu y est une reponse normale :
    # une mesure peut toucher un aspect sans toucher les autres.
    "eco_depense": _q("Budget public", "echelle", "vise",
                      "La mesure augmente-t-elle ou réduit-elle le poids du budget public : dépenses, services publics, "
                      "impôts et cotisations ?",
                      {"augmente": "Plus de dépenses, de services, d'agents publics ou de prestations ; ou plus d'impôts et "
                                   "de cotisations (y compris la fin d'une exonération)",
                       "inchange": "Pas d'effet sur le volume des dépenses ni des prélèvements : règle sans coût, frais de "
                                   "mise en œuvre que le texte n'annonce pas, charge déplacée d'un public à un autre, ou "
                                   "effets qui se compensent ; service existant repris en gestion publique ou confié au "
                                   "privé, sans changement de volume étayé par le texte ; aide ou avantage recentré, ciblé "
                                   "ou redirigé vers d'autres bénéficiaires ou d'autres usages, sans que le total baisse ou "
                                   "augmente",
                       "reduit": "Moins de dépenses, de services, d'agents publics ou de prestations ; ou moins d'impôts et "
                                 "de cotisations (y compris une nouvelle exonération)"}, "a_eco"),
    "eco_marche": _q("Règles et propriété", "echelle", "vise",
                     "La mesure renforce-t-elle ou allège-t-elle les règles imposées aux entreprises et aux marchés, ou la "
                     "part du public dans la propriété des activités ?",
                     {"encadre": "Plus de règles ou de propriété publique : obligations des employeurs et droits des "
                                 "salariés dans l'entreprise, prix, loyers ou salaires fixés ou plafonnés, normes et "
                                 "autorisations imposées aux entreprises ; quota ou obligation sur l'offre d'un bien ou "
                                 "d'un service, même imposé à des collectivités ou à des opérateurs publics (part de "
                                 "logements sociaux) ; activité du privé reprise par le public, entreprise ou producteur "
                                 "public créé (nationalisation, régie, monopole, pôle public)",
                      "inchange": "Ne change ni les règles du marché ni la propriété : dépense, aide, prestation, impôt, "
                                  "cotisation ou exonération ; service public créé, étendu ou mieux doté sans reprendre une "
                                  "activité privée ; organisation interne d'une administration ou d'une collectivité ; "
                                  f"règle pour les particuliers ; {_COMPENSE}",
                      "liberalise": "Moins de règles ou de propriété publique : droit du travail assoupli, prix ou loyers "
                                    "libérés, normes et autorisations allégées pour les entreprises, quota ou obligation "
                                    "sur l'offre supprimé (même pour des collectivités), ouverture à la concurrence, "
                                    "privatisation, délégation au privé"}, "a_eco"),
    "eco_transfert": _q("Qui gagne, qui paie", "echelle", "vise",
                        "La mesure fait-elle gagner un groupe aux dépens d'un autre, entre d'un côté les ménages modestes "
                        "et les salariés, de l'autre les ménages aisés, les détenteurs de capital et les entreprises ? "
                        "Juge l'effet de la mesure, pas la façon dont elle est présentée.",
                        {"vers_modestes_ou_salaries": "Oui, en faveur des ménages modestes ou des salariés : impôt ou charge "
                                                      "sur les plus aisés, le capital ou les entreprises ; hausse de "
                                                      "salaire imposée aux employeurs ; prestation ou aide réservée aux "
                                                      "plus modestes",
                         "neutre": "Non, aucun de ces groupes ne gagne nettement aux dépens de l'autre : service, "
                                   "investissement ou prestation ouverts à tous sans condition de ressources, politique "
                                   "industrielle ou de filière, règle qui s'applique à tous, gagnants et payeurs non "
                                   "désignés",
                         "vers_aises_ou_entreprises": "Oui, en faveur des entreprises, du capital ou des ménages aisés : "
                                                      "baisse de leurs impôts ou de leurs cotisations, subvention ou aide "
                                                      "versée aux entreprises sans contrepartie, ou charge qui pèse "
                                                      "surtout sur les plus modestes (hausse de TVA, franchise, "
                                                      "prestation réduite)"}, "a_eco"),
    "soc_autorite": _q("Autorité", "echelle", "vise",
                       "La mesure allège-t-elle ou renforce-t-elle le contrôle, la surveillance, la sanction ou les "
                       "normes que l'État impose aux personnes ?",
                       {"allege": "Moins de contrôle, de surveillance, de sanction ou de normes imposées aux personnes : "
                                  "peine allégée ou supprimée, dépénalisation, amnistie, fin d'une interdiction ou d'une "
                                  "obligation, pouvoirs de contrôle de la police ou de l'administration réduits",
                        "inchange": "Ni l'un ni l'autre, ou effets qui se compensent : la mesure change des moyens, des "
                                    "délais ou l'organisation de la police et de la justice sans changer ce qui est "
                                    "imposé aux personnes, ou ouvre un droit sans contrôle nouveau",
                        "renforce": "Plus de contrôle, de surveillance, de sanction ou de normes imposées aux personnes : "
                                    "peine alourdie ou plancher, délit nouveau, vidéosurveillance, contrôles d'identité ou "
                                    "fouilles élargis, couvre-feu, uniforme, service national obligatoire, obligation ou "
                                    "interdiction nouvelle pour les particuliers"}, "a_soc"),
    "soc_libertes": _q("Libertés", "echelle", "vise",
                       "La mesure étend-elle ou restreint-elle des libertés ou des droits individuels, y compris ceux "
                       "des minorités ?",
                       {"etend": "Étend des libertés ou des droits individuels : choix de vie reconnu (aide à mourir, "
                                 "procréation, mariage, changement d'état civil), liberté d'expression, de manifester ou "
                                 "de s'associer élargie, vie privée mieux protégée, usage dépénalisé, droit nouveau "
                                 "reconnu à une minorité",
                        "inchange": "Sans effet sur les libertés et droits individuels : la mesure ne retire ni ne donne "
                                    "de liberté, même si elle alourdit la peine d'un acte déjà interdit (cela relève de "
                                    "l'autorité) ou change l'organisation d'un service",
                        "restreint": "Restreint des libertés ou des droits individuels : interdiction d'une pratique "
                                     "jusque-là permise (signe religieux, usage, rassemblement), surveillance de la vie "
                                     "privée ou des communications, expression ou association limitée, droit retiré à une "
                                     "minorité"}, "a_soc"),
    "soc_egalite": _q("Protection contre les discriminations", "oui_non", "vise",
                      "La mesure a-t-elle pour objet principal de protéger des personnes contre des discriminations ou "
                      "des violences liées à ce qu'elles sont ?",
                      {OUI: "Lutte contre le racisme, le sexisme, l'homophobie, les violences faites aux femmes, les "
                            "discriminations liées à l'origine, au handicap ou à la religion, y compris par des sanctions",
                       NON: "Son objet principal est l'ordre public, la sécurité, la délinquance en général, les mœurs ou "
                            "une autre liberté"}, "a_soc"),
    "soc_domaine": _q("Domaine de l'axe société", "choix", "vise",
                 "Quel domaine la mesure touche-t-elle d'abord ?",
                 {"penal_police": "Délits, peines, police, justice pénale, prisons, surveillance",
                  "protection": "Protection de la santé, des enfants, des animaux ou de l'environnement par une "
                                "obligation ou une interdiction faite aux particuliers : écrans, tabac, chasse, "
                                "vitesse ; y compris en ligne quand la règle est faite pour protéger les mineurs (âge "
                                "minimal des réseaux sociaux, durée d'écran)",
                  "moeurs_famille": "Mœurs, famille et corps : mariage, filiation, PMA, GPA, IVG, fin de vie, "
                                    "drogues, prostitution",
                  "identite_religion": "Identité, religion, langue et laïcité : signes religieux, langue française, "
                                       "écriture inclusive, assimilation",
                  "libertes_publiques": "Libertés publiques : expression, manifestation, association, vie privée et "
                                        "données, en ligne compris (contenus, anonymat, chiffrement), sauf une règle "
                                        "faite pour protéger les mineurs, qui va dans la protection",
                  "devoirs_civiques": "Devoirs civiques : service national ou militaire, obligations des citoyens "
                                      "envers la collectivité",
                  "egalite_discriminations": "Égalité et discriminations : racisme, antisémitisme, sexisme, "
                                             "homophobie, handicap, âge ; égalité entre les femmes et les hommes, "
                                             "parité ; prévenir, contrôler ou sanctionner une discrimination ou un "
                                             "propos raciste. Mais les violences sexistes et sexuelles et les "
                                             "contrôles d'identité vont avec la police et les peines, la modération "
                                             "des contenus en ligne avec les libertés publiques"}, "a_soc"),
    "sov_niveau": _q("Niveau de décision", "echelle", "vise", "Vers quel niveau la mesure déplace-t-elle la décision ?",
                     _ordre(Q1.QUESTIONS["sov_niveau"]["criteria"], "vers_europe_international", "equilibre", "vers_national"),
                     "a_sov"),
    "sov_objet": _q("Objet du partage Europe ou nation", "choix", "vise",
                 "Quel domaine de décision la mesure déplace-t-elle d'abord ?",
                 {"institutions_droit": "Les institutions et le droit de l'Union : traités, primauté du droit "
                                        "européen, cours européennes, élargissement, vote à la majorité, sortie de "
                                        "l'Union",
                  "commerce": "Le commerce : accords de libre-échange, droits de douane, préférence européenne ou "
                              "nationale, marché unique",
                  "monnaie_budget": "La monnaie et le budget : euro, règles budgétaires, budget et emprunt communs, "
                                    "contribution française",
                  "politiques_communes": "Les politiques communes : agriculture, énergie, climat, migrations, "
                                         "numérique",
                  "defense_diplomatie": "La défense et la diplomatie européennes : défense commune, politique "
                                        "étrangère commune",
                  "organisations_internationales": "Une organisation internationale hors de l'Union : ONU, OMC, OMS, "
                                                   "juridictions internationales"}, "a_sov"),
    "ouv_sens": _q("Entrée et séjour des étrangers", "echelle", "vise",
                   "La mesure facilite-t-elle ou restreint-elle l'entrée, le séjour, l'asile ou la naturalisation des "
                   "étrangers ?",
                   _ordre(Q1.QUESTIONS["ouv_sens"]["criteria"], "accueil", "inchange", "fermeture"), "a_immigration"),
    "droits_statut": _q("Accès aux droits selon le statut", "echelle", "vise",
                        "Pour les personnes étrangères ou sans la nationalité, la mesure ouvre-t-elle ou ferme-t-elle "
                        "l'accès au droit, à la prestation, à l'emploi ou au service en cause ? Lis le verbe et son effet, "
                        "pas la simple mention des Français.",
                        _ordre(Q1.QUESTIONS["droits_statut"]["criteria"], "universel", "etendu", "inchange", "conditionne",
                               "reserve_nationaux"), "a_droits"),
    "env_sens": _q("Environnement", "echelle", "vise",
                   "La mesure allège-t-elle ou renforce-t-elle la protection de l'environnement, du climat ou de la "
                   "biodiversité ?",
                   _ordre(Q1.QUESTIONS["env_sens"]["criteria"], "allege", "neutre", "protege"), "a_ecolo"),
    "ecolo_voie": _q("Voie de l'écologie", "choix", "vise",
                 "Sur quoi la mesure agit-elle d'abord pour avoir cet effet sur l'environnement, le climat ou "
                 "l'énergie, qu'elle renforce ou qu'elle allège la protection ? Le nucléaire, les énergies "
                 "renouvelables et la nature passent avant les autres réponses quand la mesure porte sur eux, même si "
                 "elle agit par une règle ou un financement.",
                 {"nucleaire_developper": "Nucléaire, pour le développer ou le garder : nouveaux réacteurs, "
                                          "prolongation des centrales, recherche et filière nucléaires",
                  "nucleaire_reduire": "Nucléaire, pour le réduire ou en sortir : fermeture de centrales, arrêt des "
                                       "nouveaux réacteurs",
                  "renouvelables": "Énergies renouvelables, pour les développer ou les freiner : éolien, solaire, "
                                   "hydraulique, géothermie, biogaz",
                  "regles_sobriete": "Consommer, rouler, produire ou polluer moins, par une règle, une interdiction "
                                     "ou un prix : normes, taxe carbone, réparation et déchets, limites de vitesse ou "
                                     "de vols, énergies fossiles ; ou au contraire supprimer ou assouplir ces règles",
                  "equipements": "Équiper autrement, par l'investissement, l'aide ou la technique : rénovation des "
                                 "bâtiments, train et transports publics, véhicules électriques, hydrogène, industrie "
                                 "décarbonée ; ou au contraire réduire ou supprimer ces aides ou ces investissements",
                  "nature_agriculture": "Nature, eau, animaux et agriculture, pour les protéger davantage ou moins : "
                                        "biodiversité, forêts, pesticides, élevage, pêche, chasse, retenues d'eau, "
                                        "artificialisation des sols",
                  "cadre_general": "Aucune en particulier : planification, objectifs climatiques, accords "
                                   "internationaux, institutions ou financement d'ensemble de l'écologie"}, "a_ecolo"),
    # Institutions (2026-11-11) : la probite (consensuelle) est comptee a part, hors axe ; deux aspects juges separement,
    # car un meme programme peut vouloir plus de referendum et moins de juges ; un referendum ponctuel n'est pas une
    # procedure durable ; un effet qui depend d'un contenu encore a ecrire n'est pas note.
    "inst_objet": _q("Objet institutionnel", "choix", "vise",
                     "Pour ce qui touche au pouvoir politique, sur quoi porte la mesure ?",
                     {"pouvoir": "Elle déplace le pouvoir de décision ou change son contrôle de façon identifiable : "
                                 "pouvoirs d'une institution, mode de scrutin, procédure de décision par les citoyens, "
                                 "indépendance des juges ou des médias, compétences des collectivités",
                      "probite": "Seulement l'honnêteté des responsables publics : transparence, déclaration de patrimoine "
                                 "ou d'intérêts, conflits d'intérêts, lutte contre la corruption, peine d'inéligibilité, "
                                 "encadrement du lobbying, rémunération des élus",
                      "contenu_inconnu": "Son effet sur le pouvoir dépend d'un contenu qui n'est pas encore écrit : "
                                         "nouvelle Constitution, assemblée constituante, « refonte des institutions », "
                                         "réforme annoncée sans dire qui gagnerait ou perdrait du pouvoir"},
                     "a_institutions"),
    "inst_direct": _q("Démocratie directe", "echelle", "vise",
                      "La mesure donne-t-elle aux citoyens, de façon durable, plus ou moins de décision directe ?",
                      {"recule": "Moins de décision directe : suppression ou restriction du référendum, d'une initiative "
                                 "citoyenne ou d'une consultation obligatoire",
                       "inchange": "Ne crée ni ne supprime de procédure durable de décision par les citoyens. Un "
                                   "référendum ponctuel sur un sujet donné (un traité, un statut, une réforme) reste ici, "
                                   "quel que soit son sujet",
                       "etend": "Plus de décision directe, de façon durable : référendum d'initiative citoyenne ou "
                                "populaire, référendum obligatoire pour une catégorie de textes (révision de la "
                                "Constitution, traités), champ du référendum élargi, pétition qui oblige à un vote, "
                                "révocation des élus, assemblée citoyenne tirée au sort dont l'avis s'impose"},
                      "a_institutions"),
    "inst_controle": _q("Contre-pouvoirs", "echelle", "vise",
                 "La mesure renforce-t-elle ou affaiblit-elle les contre-pouvoirs qui limitent le Gouvernement et la "
                 "majorité : Parlement et opposition, juges et Conseil constitutionnel, autorités indépendantes, "
                 "collectivités, médias ?",
                 {"renforce": "Les renforce : plus de pouvoirs de contrôle au Parlement ou à l'opposition, "
                              "proportionnelle, indépendance des juges, du parquet ou des médias, compétences ou "
                              "autonomie des collectivités, autorité indépendante créée ou renforcée, fin du 49.3 ou "
                              "des ordonnances",
                  "inchange": "Ne touche pas aux contre-pouvoirs, ou effets qui se compensent. Un référendum ou une "
                              "initiative à la main des citoyens (référendum d'initiative citoyenne, référendum "
                              "obligatoire, pétition) reste ici, même s'il permet de voter une loi sans le Parlement "
                              ": donner la décision aux électeurs n'affaiblit pas un contre-pouvoir, sauf s'il sert à "
                              "annuler une décision des juges ou du Conseil constitutionnel. Limiter le rôle des "
                              "cours européennes, du droit européen ou des institutions de l'Union, ou au contraire "
                              "le renforcer, relève du partage entre la France et l'Europe (une autre question) : "
                              "ici, inchangé. Limiter le contrôle des juges français, y compris quand ils écartent "
                              "une loi contraire à un traité, reste un affaiblissement",
                  "affaiblit": "Les affaiblit : plus de pouvoirs au Président ou au Gouvernement, ordonnances, "
                               "référendum décidé par l'exécutif pour contourner le Parlement, vote ou référendum qui "
                               "permet d'annuler une décision des juges ou du Conseil constitutionnel, rôle des juges "
                               "ou des autorités indépendantes limité, organe de contrôle supprimé, recentralisation"}, "a_institutions"),
    "inst_domaine": _q("Domaine institutionnel", "choix", "vise",
                 "Pour ce qui touche au pouvoir politique, quel pouvoir la mesure change-t-elle d'abord ?",
                 {"executif": "Le Président ou le Gouvernement : leurs pouvoirs, 49.3, ordonnances, nominations, état "
                              "d'urgence",
                  "parlement": "Le Parlement : pouvoirs de contrôle, droits de l'opposition, procédure législative",
                  "election": "L'élection : mode de scrutin, proportionnelle, nombre et cumul des mandats, vote "
                              "blanc, droit de vote",
                  "juges": "Les juges : indépendance de la justice et du parquet, Conseil constitutionnel",
                  "collectivites": "Les collectivités : compétences, autonomie financière ou statut des communes, "
                                   "départements, régions, outre-mer, Corse",
                  "medias_autorites": "Les médias et les autorités indépendantes : indépendance, pluralisme, "
                                      "autorités de contrôle",
                  "citoyens": "Les citoyens : référendum, initiative citoyenne, assemblée tirée au sort, révocation "
                              "des élus"}, "a_institutions"),
    "int_alliances": _q("Alliances", "echelle", "vise",
                        "La mesure lie-t-elle davantage la France à ses alliés, ou lui fait-elle prendre ses distances ?",
                        {"alliances": "Lie davantage la France à ses alliés : engagement dans l'OTAN, lien avec les "
                                      "États-Unis, défense européenne commune, soutien militaire à un allié ou à l'Ukraine, "
                                      "sanctions communes, opérations extérieures menées avec eux",
                         "equilibre": f"Maintient les alliances tout en affirmant l'autonomie de la France, {_COMPENSE}",
                         "non_alignement": "Éloigne la France de ses alliés : sortie de l'OTAN ou de son commandement, "
                                           "refus de s'aligner sur les États-Unis, arrêt d'un soutien militaire, levée de "
                                           "sanctions, rapprochement avec la Russie ou la Chine, retrait de bases ou "
                                           "d'opérations extérieures"}, "a_alliances"),
    "def_effort": _q("Effort de défense", "echelle", "vise",
                     "La mesure réduit-elle ou augmente-t-elle les moyens militaires de la France ?",
                     {"reduit": "Réduit les moyens militaires : baisse du budget ou des effectifs, abandon d'un programme "
                                "d'armement, désarmement, réduction de la dissuasion",
                      "inchange": f"Les réorganise sans les augmenter ni les réduire, {_COMPENSE}",
                      "augmente": "Augmente les moyens militaires : hausse du budget ou des effectifs, nouveaux armements, "
                                  "renforcement de la dissuasion, service militaire"}, "a_defense"),
}
# Revenus separes de q3 (decision d'Olivier du 2026-12-28) : les cinq classes et le statut des menages sont encore demandes, car
# les retirer changerait le premier appel et donc la lecture des autres questions, mais rien n'en sort (ni arbitrage, ni note, ni
# page). True : comportement d'avant q3. Aucun des huit axes (`AXES`) n'en depend ; `eco_transfert` est une question d'economie.
REVENUS_RETENUS = False
# Effet par classe de revenu : memes classes et memes cles que q1 (questionnaire_2027.CLASSES_REVENU). La question dit qui
# juger (les menages de la classe que la mesure touche, pas la classe entiere) et donne un ordre de grandeur a chaque
# niveau : au premier essai, un modele comptait un service ouvert a tous comme un gain, l'autre repondait « pas concernee ».
_EFFET = {"perd_fortement": "Perdent fortement : 5 % ou plus du revenu du ménage touché (environ 75 € par mois pour un "
                            "ménage au SMIC, 300 € pour un ménage aisé), ou perte d'une prestation, d'un logement ou "
                            "d'un revenu essentiel",
          "perd": "Perdent modérément : moins de 5 % du revenu du ménage touché, ou un avantage ponctuel",
          "non_concernee": "Pas concernée : aucun ménage de cette classe ne recevrait ni ne paierait rien du fait de la "
                           "mesure ; ou gains et pertes qu'on ne peut pas départager",
          "gagne": "Gagnent modérément : moins de 5 % du revenu du ménage touché, ou un avantage ponctuel",
          "gagne_fortement": "Gagnent fortement : 5 % ou plus du revenu du ménage touché (environ 75 € par mois pour un "
                             "ménage au SMIC, 300 € pour un ménage aisé), ou accès à une prestation, à un logement ou à "
                             "un revenu essentiel"}
for _k, (_lib, _def, _pos) in Q1.CLASSES_REVENU.items():
    QUESTIONS[_k] = _q(f"Effet financier : {_lib}", "echelle", "moyen",
                       f"Classe jugée : {_def}. Les ménages de cette classe que la mesure touche directement y "
                       "gagnent-ils ou y perdent-ils du pouvoir d'achat ? Juge l'effet pour un ménage de la classe qui "
                       "recevrait ou paierait quelque chose du fait de la mesure (revenu, prestation, impôt, prix, loyer, "
                       "service devenu gratuit ou payant), rapporté à son revenu, pas la moyenne de la classe entière. "
                       "Une mesure ciblée sur un niveau de revenu (SMIC, bas salaires, minima sociaux, hauts revenus, "
                       "grandes fortunes) ne touche que les classes de ce niveau. Une mesure ciblée sur un statut "
                       "(fonctionnaires, locataires, retraités, parents) touche les classes où ce statut est courant, "
                       "même minoritaire. Une mesure ouverte à tous touche toutes les classes. Si le montant n'est pas "
                       "donné, juge l'ordre de grandeur que le dispositif implique : « modérément » n'est pas la réponse "
                       "par défaut. « Pas concernée » seulement si aucun ménage de la classe n'est touché.",
                       dict(_EFFET), "a_menages")
QUESTIONS.update({
    "statut_menages": _q("Statut des ménages touchés", "choix", "moyen",
                 "Parmi les ménages que la mesure touche directement, quel groupe vise-t-elle d'abord ?",
                 {"salaries": "Salariés",
                  "fonctionnaires": "Agents publics",
                  "independants": "Indépendants, artisans, commerçants, professions libérales",
                  "agriculteurs": "Agriculteurs, éleveurs, pêcheurs",
                  "retraites": "Retraités",
                  "jeunes": "Jeunes, étudiants, apprentis",
                  "familles": "Familles avec enfants, parents",
                  "locataires": "Locataires",
                  "proprietaires": "Propriétaires, épargnants, héritiers",
                  "chomeurs_allocataires": "Chômeurs, allocataires de minima sociaux",
                  "tous": "Tous les ménages, sans statut particulier (consommateurs, contribuables)"}, "a_menages"),
})

# Complements : questions posees apres coup, hors QUESTIONS (les trois appels de 16 questions sont pleins et leurs cles de
# cache ne changent pas). Lus seuls, par destination_q2_2027.py, sur les mesures dont le budget public augmente ou reduit ;
# la reponse est rangee dans les reponses de la mesure (`eco_destination`) et lue par `calculer`.
COMPLEMENTS: dict[str, dict[str, Any]] = {
    "eco_destination": _q("Destination de l'argent", "choix", "vise",
        "Quand la mesure fait dépenser plus ou moins, ou rentrer plus ou moins d'impôts : sur quoi porte d'abord cet argent ? Si plusieurs réponses conviennent, choisir qui reçoit en premier l'argent ou le service.",
        {
        "services_personnes": "Services publics, recherche publique, équipements collectifs, prestations ou aides aux personnes : santé, école, logement, transports, retraites, pouvoir d'achat",
        "entreprises_filieres": "Entreprises et filières : aide, subvention, commande ou investissement pour une activité économique (industrie, énergie, agriculture, recherche menée pour développer une filière)",
        "regalien": "Sécurité, justice, défense ou contrôle des frontières",
        "prelevement": "Un impôt ou une cotisation (hausse, baisse, exonération), et non une dépense",
        "autre": "Autre, ou le texte ne permet pas de le dire",
        }, "a_eco"),
}
# A12 (regle A, decision du 2026-12-21) : une depense ou une recette dont le premier beneficiaire est une entreprise ou une
# fonction regalienne ne dit pas si la mesure est de gauche ou de droite : `eco_depense` compte alors comme « inchange » ;
# le sens vient des autres questions (qui gagne, regles et propriete, ecologie).
DESTINATIONS_SANS_SENS = ("entreprises_filieres", "regalien")
# Methode de la lecture de la destination (son nom entre dans la cle des lectures payees ; changer le texte de la question
# ou de ses options demande d'en changer, comme pour les autres lectures). Egale a essai_destination_2027.METHODE.
METHODE_DESTINATION = "essai-destination-1"


def regle_destination(r: dict[str, Any]) -> dict[str, Any]:
    """Reponses lues par `calculer` : `eco_depense` devient « inchange » si l'argent va d'abord aux entreprises ou au regalien.
    Une destination non lue ou sans effet ne change rien."""
    if r.get("eco_destination") in DESTINATIONS_SANS_SENS and r.get("eco_depense") in ("augmente", "reduit"):
        return {**r, "eco_depense": "inchange"}
    return r


QUESTIONS_SENS = ("eco_depense", "eco_marche", "eco_transfert", "soc_autorite", "soc_libertes", "sov_niveau", "ouv_sens", "droits_statut",
                  "env_sens", "inst_direct", "inst_controle", "int_alliances", "def_effort")
# Questions d'aspect : le niveau du milieu y veut dire « la mesure ne touche pas cet aspect » (pas de note).
QUESTIONS_ASPECT = ("eco_depense", "eco_marche", "eco_transfert", "inst_direct", "inst_controle")
# Axes affichables : (question(s) de sens, pole -100, pole +100).
AXES = {"eco": ("Économie", "gauche", "droite"), "soc": ("Société", "libertés", "ordre"),
        "sov": ("Souveraineté", "européen et international", "national"),
        "ouverture": ("Immigration et droits des étrangers", "accueil", "fermeture"),
        "ecolo": ("Écologie", "moins de protection", "plus de protection"),
        "inst": ("Contre-pouvoirs", "contre-pouvoirs renforcés", "contre-pouvoirs affaiblis"),
        "inter": ("Alliances", "engagement dans les alliances", "non-alignement"),
        "defense": ("Défense", "moins de moyens militaires", "plus de moyens militaires")}

# --- Calcul --------------------------------------------------------------------------------------------------------------
_L = Q1._L
FORCES = {**Q1.FORCES,
          "inst": dict(zip(_L, (.15, .4, .8, .3, .4, .3, .7, .3, .6, .6, .3, .3))),
          "inter": dict(zip(_L, (.15, .15, .6, .3, .6, .4, .6, .3, .7, .6, .4, .3))),
          "defense": dict(zip(_L, (.15, .15, .5, .3, .8, .4, .6, .3, .4, .6, .6, .4)))}
DEGRE = {"ajustement": 0, "notable": 50, "rupture": 100}               # valeur affichee (« rupture »)
DEGRE_FORCE = {"ajustement": 0.0, "notable": .7, "rupture": 1.0}       # force minimale, quel que soit le levier
DEGRE_AMPLEUR = {"ajustement": .2, "notable": .6, "rupture": 1.0}
DECLARATION = {"ajustement": .15, "notable": .5, "rupture": .85}       # une intention ne pese jamais comme un dispositif
AXES_PORTEE = ("eco", "ecolo")       # axes ou le nombre de personnes concernees change l'ampleur
# Portee (v8) : la plus grande des deux tailles de public, sur l'echelle d'avant ; null sans public. Les lectures
# d'avant la v8 ont leur propre reponse `portee`. Trois niveaux : « large » et « generale » de q1 sont fusionnes
# (confusion la plus frequente entre modeles, 7,5 points au plus sur une note).
PORTEE = {"individuelle": 0.0, "ciblee": .5, "large": 1.0}
TAILLES = ("taille_particuliers", "taille_professionnels")
# Economie : sens = 0,5 x budget public + 0,5 x regles et propriete + 0,75 x qui gagne et qui paie, borne a [-1, 1].
# Qui gagne et qui paie compte plus que la taille du budget (q1 : 0,75 pour l'action publique, 0,5 pour la redistribution).
POIDS_ECO = {"eco_depense": .5, "eco_marche": .5, "eco_transfert": .75}
POIDS_SOC = .8                       # q1 : 0,6. Une seule question tranchee ne plafonne plus a 60.
# Niveaux de q1 (0 obstacle majeur, 25 faible, 50 moyenne, 100 immediate), cales sur ses reponses : une loi etait jugee
# « moyenne » dans 60 a 73 % des cas, une revision constitutionnelle « obstacle majeur » dans 99 % des cas.
BASE_FAISABILITE = {"decret_ou_arrete": 100, "loi_ordinaire": 50, "loi_de_finances_ou_securite_sociale": 50,
                    "loi_organique": 50, "traite_europeen_ou_international": 25, "revision_constitutionnelle": 0}
COUTS = ("cout_faible", "cout_modere", "cout_important", "cout_massif")
# Indicateurs de frequence : pas une position sur un axe, mais une mesure comptee. Tous les programmes vont dans le meme
# sens (essai du 2026-11-11 : 42 notes sur 42 « plus de decision directe », personne ne propose la probite contraire) ;
# un centre ne departagerait personne, seule la place dans le programme le fait. Par candidat : mesures comptees pour
# 1 000 mesures de son programme (`frequences`).
# Indicateurs de la v8, tires d'un domaine : mesures comptees dans un sens moins celles de l'autre. Null tant qu'aucune
# mesure du candidat n'a la question du domaine (lecture d'avant la v8).
INDICATEURS_V8 = {"decentralisation": "Décentralisation : collectivités renforcées moins collectivités affaiblies",
                  "mode_scrutin": "Mode de scrutin : mesures sur les élections et les mandats",
                  "protection_commerciale": "Protection commerciale : commerce ramené vers la nation moins vers l'Europe"}
INDICATEURS = {"democratie_directe": "Démocratie directe : procédure durable de décision par les citoyens créée ou élargie",
               "probite": "Probité : transparence, conflits d'intérêts, lutte contre la corruption, lobbying",
               "antidiscrimination": "Protection contre les discriminations ou les violences liées à ce que sont les "
                                     "personnes (racisme, sexisme, homophobie, handicap, religion)"}
# Indicateur « Constitution ou accord international » (A11), en deux parts parce que les obstacles different beaucoup :
# cle -> reponse `instrument` comptee. Les lois organiques n'y entrent pas. `instrument` n'est pas arbitre. Ce n'est pas
# une note : proposer de changer les regles est un choix politique.
INDICATEURS_INSTRUMENT = {"revision_constitution": "revision_constitutionnelle",
                          "accord_international": "traite_europeen_ou_international"}


def sens(k: str, valeur: str) -> float:
    """Position d'une option sur son echelle : -1 (premiere option) a +1 (derniere)."""
    options = list(QUESTIONS[k]["options"])
    return -1 + 2 * options.index(valeur) / (len(options) - 1)


def portee(r: dict[str, Any]) -> str | None:
    """Portee d'une lecture : calculee depuis les deux tailles (v8), sinon la reponse `portee` (avant la v8)."""
    if "portee" in r:   # une lecture v8 n'a jamais cette cle
        return r["portee"]
    cles = list(PORTEE)   # les options des tailles sont dans le meme ordre : rang -> portee
    rangs = [list(QUESTIONS[k]["options"]).index(r[k]) for k in TAILLES if r.get(k)]
    return cles[max(rangs)] if rangs else None


def levier(r: dict[str, Any]) -> str:
    """Sans dispositif (`levier` null), la mesure est une declaration."""
    return r.get("levier") or "declaration_ou_symbole"


def precision(r: dict[str, Any]) -> str | None:
    """Precision calculee : chiffree si un chiffre engage la mesure, sinon precise si elle nomme un acte."""
    if r.get("chiffree") is None:
        return None
    return "chiffre" if r["chiffree"] == OUI else "precis" if r.get("levier") else "orientation_generale"


def force(axe: str, r: dict[str, Any]) -> float:
    if levier(r) == "declaration_ou_symbole":
        return DECLARATION[r["degre"]]
    return max(FORCES[axe][levier(r)], DEGRE_FORCE[r["degre"]])


def ampleur(axe: str, r: dict[str, Any]) -> float:
    a = DEGRE_AMPLEUR[r["degre"]]
    if axe in AXES_PORTEE:
        p = portee(r)
        a = (a + PORTEE[p]) / 2 if p else a
    return D.AMPLEUR_MIN + (1 - D.AMPLEUR_MIN) * a


def note(axe: str, s: float, r: dict[str, Any]) -> int:
    return round(100 * max(-1.0, min(1.0, s)) * force(axe, r) * ampleur(axe, r))


def faisabilite(r: dict[str, Any]) -> int | None:
    """Obstacle juridique calcule (0..100, champ `feasibility`), sans question propre : le texte necessaire, un cran de
    moins pour une rupture qui passe par un traite. Le cout et le financement n'y entrent plus (decision du 2026-12-13) :
    ils sont affiches a part. None si la mesure ne decrit pas de dispositif."""
    base = BASE_FAISABILITE.get(r.get("instrument"))
    if base is None:
        return None
    if r.get("degre") == "rupture" and r.get("instrument") == "traite_europeen_ou_international":
        base -= 25
    return max(0, base)


def calculer(r: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Reponses q2 -> valeurs de toutes les dimensions et explications en mots. Une reponse absente ou null = axe non note."""
    neutralisee = regle_destination(r) is not r
    r = regle_destination(r)
    cout = r.get("cout")
    v: dict[str, Any] = {"rupture": DEGRE.get(r.get("degre")), "precision": precision(r), "levier": levier(r),
                         "legal_instrument": r.get("instrument"), "cost_estimate": cout,
                         "financement": r.get("financement") if cout in COUTS else None, "feasibility": faisabilite(r),
                         "rights_status": Q1.DROITS.get(r.get("droits_statut"))}
    expl: dict[str, str] = {}
    profil = Q1.profil_revenu(r) if REVENUS_RETENUS else None
    v.update({champ: r.get(champ) if garde else None for champ, garde in (
        ("statut_menages", profil), ("soc_domaine", r.get("soc_autorite")), ("sov_objet", r.get("sov_niveau")),
        ("inst_domaine", r.get("inst_objet") == "pouvoir"), ("ecolo_voie", r.get("env_sens")),
        ("age_vise", True), ("etendue_geo", True), *((k, True) for k in TAILLES))})
    for axe_revenu, cle in Q1.AXES_REVENU.items():
        v[axe_revenu] = profil[cle] if profil else None
    v["income_direction"] = profil["effet"] if profil else None   # q1 : question revenus_sens
    if profil:
        expl["revenu"] = Q1.explication_revenu(r)
    mots = [D.MOTS["levier"][levier(r)], QUESTIONS["degre"]["options"][r["degre"]].split(" :")[0].lower()]

    def poser(axe: str, s: float, *questions: str) -> None:
        v[axe] = note(axe, s, r)
        expl[axe] = " · ".join([*(f"{QUESTIONS[q]['libelle'].lower()} : {r[q].replace('_', ' ')}" for q in questions), *mots])

    for axe in AXES:
        v[axe] = None
    if all(r.get(q) for q in POIDS_ECO):
        s_eco = sum(p * sens(q, r[q]) for q, p in POIDS_ECO.items())
        if any(sens(q, r[q]) for q in POIDS_ECO):   # trois fois le niveau du milieu : la mesure ne prend pas de direction
            poser("eco", s_eco, *(q for q in POIDS_ECO if sens(q, r[q])))
            if neutralisee:
                expl["eco"] += " · dépense vers " + COMPLEMENTS["eco_destination"]["options"][r["eco_destination"]].split(" :")[0].split(" (")[0].lower() + " : ne compte pas dans le budget public"
    if r.get("soc_autorite") and r.get("soc_libertes"):
        a, lib = sens("soc_autorite", r["soc_autorite"]), sens("soc_libertes", r["soc_libertes"])
        if r.get("soc_egalite") != OUI:
            poser("soc", POIDS_SOC * (a + lib), "soc_autorite", "soc_libertes")
        elif lib:   # proteger contre une discrimination : la sanction n'est pas de l'ordre, seul le sens des libertes compte
            poser("soc", POIDS_SOC * lib, "soc_libertes", "soc_egalite")
    # protection contre les discriminations : comptee a part (INDICATEURS), notee ou non sur l'axe societe (decision du
    # 2026-11-11 : regle q2 sur l'axe, plus un indicateur de frequence pour ne pas perdre les sanctions sans effet sur
    # les libertes)
    v["antidiscrimination"] = r["soc_egalite"] == OUI if r.get("soc_egalite") else None
    # immigration et droits des etrangers : la regle d'entree et de sejour d'abord, sinon l'acces aux droits selon le statut
    if r.get("ouv_sens"):
        poser("ouverture", sens("ouv_sens", r["ouv_sens"]), "ouv_sens")
    elif r.get("droits_statut"):
        poser("ouverture", sens("droits_statut", r["droits_statut"]), "droits_statut")
    for axe, q in (("sov", "sov_niveau"), ("ecolo", "env_sens"), ("inter", "int_alliances"), ("defense", "def_effort")):
        if r.get(q):
            poser(axe, sens(q, r[q]), q)
    # institutions : seulement si la mesure deplace le pouvoir (ni probite ni contenu encore a ecrire). Contre-pouvoirs :
    # un axe, le niveau du milieu (aspect non touche) ne donne pas de note. Democratie directe et probite : indicateurs
    # (INDICATEURS), « etend » / « recule » ou vrai / faux, comptes par candidat.
    objet = r.get("inst_objet")
    v["probite"] = objet == "probite" if objet else None
    v["democratie_directe"] = r["inst_direct"] if objet == "pouvoir" and r.get("inst_direct") not in (None, "inchange") else None
    if objet == "pouvoir" and r.get("inst_controle") and sens("inst_controle", r["inst_controle"]):
        poser("inst", sens("inst_controle", r["inst_controle"]), "inst_controle")
    domaine = v["inst_domaine"]
    v["decentralisation"] = None if not domaine else 0 if domaine != "collectivites" \
        else {"renforce": 1, "affaiblit": -1}.get(r.get("inst_controle"), 0)
    v["mode_scrutin"] = None if not domaine else int(domaine == "election")
    v["protection_commerciale"] = None if not v["sov_objet"] else 0 if v["sov_objet"] != "commerce" \
        else {"vers_national": 1, "vers_europe_international": -1}.get(r.get("sov_niveau"), 0)
    return v, expl


def frequences(valeurs: list[dict[str, Any]], n_mesures: int) -> dict[str, float | None]:
    """Indicateurs d'un candidat : mesures comptees pour 1 000 mesures de son programme (`valeurs` : sorties de
    `calculer` de ses mesures ; `n_mesures` : toutes ses mesures, notees ou non). Une mesure qui retire de la decision
    directe compte en moins."""
    if not n_mesures:
        return dict.fromkeys((*INDICATEURS, *INDICATEURS_V8, *INDICATEURS_INSTRUMENT))
    compte = {"democratie_directe": sum({"etend": 1, "recule": -1}.get(v.get("democratie_directe"), 0) for v in valeurs),
              **{k: sum(v.get(k) is True for v in valeurs) for k in ("probite", "antidiscrimination")}}
    compte.update({k: sum(v.get("legal_instrument") == i for v in valeurs) for k, i in INDICATEURS_INSTRUMENT.items()})
    out = {k: round(1000 * n / n_mesures, 1) for k, n in compte.items()}
    for k in INDICATEURS_V8:
        lus = [v[k] for v in valeurs if v.get(k) is not None]
        out[k] = round(1000 * sum(lus) / n_mesures, 1) if lus else None
    return out


def ideologie(v: dict[str, Any]) -> int | None:
    """Gauche-droite d'une mesure q2 : la formule de q1 (memes poids), sans l'acces aux droits comme composante a part.
    En q2, l'acces aux droits selon le statut fait partie de l'axe immigration (`ouverture`, repli quand la mesure ne
    touche pas a l'entree ni au sejour) : le compter aussi dans le composite societe le compterait deux fois (decision
    du 2026-11-11, solution A). `rights_status` reste exporte pour l'affichage.
    L'Europe et l'environnement seuls ne donnent pas de position (decision du 2026-12-31), comme dans la constellation."""
    if all(v.get(k) is None for k in ("eco", "soc", "ouverture")):
        return None
    return Q1.ideologie(v)   # la formule de q1 ne compte plus l'acces aux droits a part non plus


# --- Qui lit : file d'arbitrage (proposition du 2026-11-12, pas encore actee) ----------------------------------------------
# Deux modeles de decision lisent tout (drex-max, puis pplx-decider en seconde lecture) ; le troisieme lecteur (Terra)
# ne lit que les mesures de cette file. Un desaccord entre les deux lectures l'y envoie ; une erreur commune n'y entre
# pas. Relecture humaine du 2026-11-12 : quand les deux s'accordent sur les classes de revenu, ils n'ont raison que
# 10 fois sur 25, presque toujours parce qu'ils disent tous deux qu'aucun menage n'est touche (baisse d'impot, taxe,
# remuneration des stages). D'ou la regle de coherence : aucun effet sur les menages alors que la mesure, avec un
# dispositif, preleve, fixe un prix ou un revenu, ou transfere vers les modestes et les salaries. Sur les 573 mesures lues
# par les deux en essai-q2-v3 : 20 envoyees (3,5 %), dont la remuneration des stages ; 3 des 4 erreurs communes relues
# rattrapees (manquee : une aide a l'achat de pompes a chaleur, simple depense).
LEVIERS_MENAGES = ("prelevement", "controle_prix_ou_revenus")
MOTIFS_ARBITRAGE = {"sens": "réponses de sens différentes", "revenus": "classes de revenu différentes",
                    "portee": "portée différente", "degre": "degré différent",
                    "revenus_coherence": "aucun ménage touché selon les deux lectures, alors que la mesure prélève, fixe "
                                         "un prix ou un revenu, ou transfère vers les modestes"}


def sans_effet_menages(r: dict[str, Any]) -> bool:
    """Aucune classe de revenu ne gagne ni ne perd (condition fermee, ou toutes « pas concernee »)."""
    return all(r.get(k) in (None, "non_concernee") for k in Q1.CLASSES_REVENU)


def signal_menages(r: dict[str, Any]) -> bool:
    """La mesure a un dispositif qui, d'ordinaire, change ce que des particuliers paient ou recoivent."""
    return bool(r.get("levier")) and (r.get("levier") in LEVIERS_MENAGES
                                      or r.get("eco_transfert") == "vers_modestes_ou_salaries")


# Aide ou prestation ouverte, conditionnee ou retiree selon le statut (AME, APL, logement social...) et pourtant lue sans
# effet sur les menages : contraire a la condition `a_menages` (« les conditions pour toucher une prestation ou obtenir un
# logement social »). Controle du 2026-12-13 : 30 mesures de la base, dans les deux sens (restriction et ouverture). Elles
# vont en validation humaine (`base_2027.construire_file`), pas a l'arbitre, qui tranche mal les revenus.
AIDES = re.compile(r"\b(?:AME|APL|RSA|ASPA|AAH|HLM|[Aa]ides? (?:médicales?|sociales?|juridictionnelles?|au logement)|"
                   r"[Pp]restations? (?:sociales?|familiales?|de solidarité)|[Aa]llocations?|[Mm]inima sociaux|"
                   r"[Mm]inimum vieillesse|[Ll]ogements? soci(?:al|aux)|[Hh]ébergements? d['’]urgence|[Bb]ourses?)\b")


def aide_sans_effet(r: dict[str, Any], texte: str) -> bool:
    """Acces a une aide change selon le statut, mais aucune classe de revenu ne gagne ni ne perd."""
    return (REVENUS_RETENUS and r.get("droits_statut") not in (None, "inchange") and sans_effet_menages(r)
            and bool(AIDES.search(texte)))


# Axes notes seulement si les deux lecteurs les ouvrent (controle a l'aveugle du 2026-12-29, regle fixee avant les reponses,
# docs/suivi/32) : sur 18 cas ouverts par un seul, une personne n'en a retenu que 6. Les reponses restent dans l'annotation.
DEUX_LECTEURS = {"soc": tuple(k for k in QUESTIONS if k.startswith("soc_"))}


def un_seul_lecteur(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    """Axes de `DEUX_LECTEURS` ouverts par une seule des deux lectures."""
    return [axe for axe, qs in DEUX_LECTEURS.items() if any(a.get(k) for k in qs) != any(b.get(k) for k in qs)]


def reponses_retenues(annotation: dict[str, Any], corrections: dict[str, Any]) -> dict[str, Any]:
    """Reponses qui comptent : sans celles d'un axe ouvert par un seul lecteur, sauf si une personne a corrige cet axe."""
    r = dict(annotation.get("reponses") or {})
    for axe in annotation.get("axes_un_lecteur") or []:
        if not set(DEUX_LECTEURS[axe]) & set(corrections):
            r.update({k: None for k in DEUX_LECTEURS[axe] if k in r})
    return {**r, **corrections}


def motifs_arbitrage(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    """Motifs pour lesquels une mesure lue par deux modeles (reponses q2 `a` et `b`) passe au troisieme lecteur ;
    liste vide = les deux lectures suffisent."""
    motifs = []
    if any(a.get(k) != b.get(k) for k in QUESTIONS_SENS):
        motifs.append("sens")
    if not REVENUS_RETENUS:
        pass
    elif any(a.get(k) != b.get(k) for k in Q1.CLASSES_REVENU):
        motifs.append("revenus")
    elif sans_effet_menages(a) and (signal_menages(a) or signal_menages(b)):
        motifs.append("revenus_coherence")
    if portee(a) != portee(b):   # la portee calculee, pas les quatre reponses dont elle sort
        motifs.append("portee")
    if a.get("degre") != b.get("degre"):
        motifs.append("degre")
    return motifs
