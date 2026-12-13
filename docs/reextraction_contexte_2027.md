# Réextraction complète avec cadre (`context`) : procédure

Décision du 2026-12-09 (granularité des propositions, option 3). Une proposition est souvent une phrase d'un point plus
large ; lue seule, elle perd l'intention du point (fiche 92 de la relecture au hasard). L'affichage du point entier
(`point_programme_2027.py`) répare la lecture ; cette réextraction répare la donnée elle-même.

## Ce qui change dans l'extraction (`EXTRACTION_VERSION = 2`)

- La consigne demande une description qui se comprend sans le reste du document : un alinéa d'un point plus large est
  décrit avec l'objet et l'objectif du point (exemple : une extension de formation à la fin d'un point sur la lutte
  contre les discriminations est décrite comme une mesure de lutte contre les discriminations). Le titre reste court.
- Nouveau champ `context` : extrait verbatim (15 à 400 caractères) du texte du morceau qui donne le cadre (intitulé du
  point, phrase d'introduction, titre de section). Il est retrouvé dans le texte (`verified_context` : ligatures,
  espaces, césures et apostrophes ignorés) et rendu avec le texte exact de la source ; introuvable, trop long, trop court
  ou recopie de la citation : chaîne vide, jamais un rejet de la proposition. Facultatif (absent des extractions v1).
- Consigne et version entrent dans la clé de cache : **tout le corpus est réextrait** (801 morceaux, 241 documents prêts,
  6,2 M de caractères ; environ 0,0045 $ l'appel d'après les journaux, soit 4 à 6 $ avec la consigne plus longue).

## Identité des mesures

L'identifiant du corpus est un condensat (candidat, thème, titre, description) : une réextraction change tous les
identifiants. `integrer` les rapproche des mesures existantes (citation identique ou chevauchante = même mesure), donc
l'uid, les décisions humaines, les fiches relues, les signalements et les liens de votes restent attachés.

- Sans option : une mesure retrouvée « même » garde son titre et sa description ; seul `context` est repris
  (`proposition.context`, exporté en `cx`, affiché dans la fiche de la constellation et dans la relecture).
- `integrer --adopter-textes` : elle prend aussi le titre et la description du nouvel export (nouvelle version, nature
  `reextraction`, à réannoter). Cette nature ne déclenche pas `mesure_modifiee` : pas de relecture en bloc, la version
  publiée reste affichée jusqu'à la renotation.

## Procédure

1. Plan gratuit : `python .\boussole_2027.py mise-a-jour --complet` (collecte gratuite, extraction en plan : nombre de
   morceaux à relire) ; `python .\boussole_2027.py modeles` (extraction par `BOUSSOLE_MODELE_EXTRACTION`).
2. Extraction plafonnée, par la chaîne (le plafond d'`update_corpus_2027.py` seul n'est pas un coût) :
   `python .\boussole_2027.py mise-a-jour --complet --max-cost 8 --mensuel <plafond>`. La chaîne n'intègre rien (aucun
   texte de document n'a changé) ; l'export du corpus est écrit.
3. Plan d'intégration gratuit : `python .\boussole_2027.py integrer --input <export du corpus> --adopter-textes --plan`
   (combien de « même », de nouvelles, de paires à arbitrer ; le pire cas d'arbitrage est estimé à 0,0005 $ la paire).
4. Intégration : `... integrer --input <export> --adopter-textes --max-cost <plafond d'arbitrage>` ; les paires douteuses
   sans arbitrage deviennent « rapprochement incertain » (non publiées avant validation).
5. Renotation : `python .\boussole_2027.py annoter --q2 ...` (aussi la renotation q2 v8 prévue : une seule fois pour les deux
   raisons, les descriptions et les questions v8).
6. Nouveau tirage de relecture après la renotation si besoin ; la page affiche déjà le cadre (`contexte`) des fiches
   tirées après l'intégration.

Résultat du 2026-12-09 : extraction 3,70 $ (plafond 8 $), plan puis intégration (arbitrage 0,51 $, plafond 1 $). La nouvelle
consigne ne retrouve pas toutes les anciennes mesures : 1 148 sont passées « non reprises », dont une grande part de vraies
propositions (extraction instable sur les phrases courtes). Elles ont été remises « actives » à l'ancien texte avec
`rapprochement_2027.conserver_non_reprises` (marque `historique.conservee`, jamais repassées en « non reprise » par
l'intégration tant qu'elles ne sont pas retrouvées). Faire une copie de `donnees/base_2027.json` avant l'étape 4.

À ne pas faire : lancer l'étape 2 sans plafond explicite de l'utilisateur ; changer de modèle d'extraction en même temps
(deux changements dont on ne sépare plus les effets).

## Limites connues

- Les lecteurs de la notation ne reçoivent pas `context` (clé de cache des lectures) : ils lisent la description, plus
  autonome, et le passage.
- Une description réécrite peut ajouter de l'interprétation : le contrôle se fait à la relecture (fidélité du résumé).
- Les extraits `context` ne couvrent que le morceau de 10 000 caractères lu : un titre de chapitre plus ancien n'est pas
  visible du modèle (il reçoit seulement la liste des titres du document).
