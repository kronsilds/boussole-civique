"""Repère par mots clés les propositions déjà classées qui pourraient rejoindre un sujet nouveau. À lire une à une : un mot commun ne suffit pas."""
import collections, csv, json, re
from pathlib import Path
ICI = Path(__file__).resolve().parent
F = {p['id']: p for p in json.loads((ICI.parents[3] / 'donnees/donnees_interface_2027.json').read_text(encoding='utf-8'))['proposals']}
MOTS = {
    'impot-revenu': r"imp[ôo]ts? sur le revenu|quotient (familial|conjugal)|tranches? d.imp|\bCSG\b|demi-part|prélèvement à la source|barème",
    'emploi-seniors': r"\bseniors?\b|cumul emploi|plus de 5[05] ans|retraite progressive",
    'gratuite-ecole': r"fournitures scolaires|cantines?|gratuité.{0,30}(école|scolaire|éducation)|frais scolaires",
    'sport-loisirs': r"\bsport|vacances|olympi|piscine|loisirs|colonies?\b",
    'modele-economique': r"\bPIB\b|croissance économique|décroissance|capitalis|planification (démocratique|économique)|collectivis",
    'tourisme': r"touris|stations? de (ski|montagne)|remontées mécaniques",
    'consommation': r"publicit|fast.?fashion|surconsommation|influenceur|consommateurs|obsolescence|score (carbone|environnemental)",
    'politique-ecole': r"(budget|moyens|loi de programmation).{0,40}(école|éducation nationale)|instruction obligatoire|scolarité obligatoire",
    'groupes-evaluation': r"redoublement|groupes? de (niveau|besoin)|classes? de niveau|collège unique|notes? chiffrée|évaluations? nationale|choc des savoirs",
    'politique-migratoire': r"(abroger|abrogation).{0,40}(immigration|asile)|politique migratoire|moratoire.{0,30}immigration|solde migratoire|réduire.{0,20}immigration|lois? (asile|immigration)",
    'delinquance': r"délinquan|incivilité|cambriol|médiateurs? socia|prévention spécialisée|tranquillité publique",
    'prostitution': r"prostitu|proxén|travail(leu\w+)? du sexe",
    'securite-routiere': r"sécurité routière|permis (de conduire|à points|à vie)|radars?\b|contrôle technique|80 ?km|limitations? de vitesse|accidents? de la route",
    'laicite': r"laïcité|laïque|\bcultes?\b|séparatisme|concordat|\bvoile\b|signes? religieux|sectaire|Miviludes|mosquée|imams?\b|islami(que|sme|ste)",
    'justice-constitutionnelle': r"Conseil constitutionnel|contrôle de constitutionnalité|Cour constitutionnelle|question prioritaire",
    'amenagement': r"aménagement du territoire|ruralités?|politique de la ville|enclav|cœur de ville|petites villes|quartiers prioritaires|métropolisation|rénovation urbaine",
    'alimentation': r"sécurité sociale de l.alimentation|cantine|végétari|végétal|restauration (collective|scolaire)|aide alimentaire|chèque alimentaire|Nutri|ultra-?transformé",
    'aides-logement': r"\bAPL\b|aides? (personnelles? |personnalisées? )?au logement|\bALS\b",
    'fin-de-vie': r"fin de vie|euthanasi|palliati|aide à mourir|suicide assisté|mourir",
    'lien-social': r"solitude|isolement|obsèques|funéraire|deuil|lien social|tiers-lieux",
    'memoire': r"commémor|jour férié|génocide|esclavage|devoir de mémoire|crimes coloniaux|mémoriel",
    'place-numerique': r"déconnexion|sobriété numérique|tout.numérique|écoconception|dématérialis|alternative.{0,20}numérique|sans smartphone",
}
C = {r['id']: r for r in csv.DictReader((ICI / 'classement.csv').read_text(encoding='utf-8-sig').splitlines(keepends=True), delimiter=';')}
trouve = collections.defaultdict(list)
for u, r in C.items():
    if r['role'] == 'compte' and r['origine'] == 'classement existant':
        for s, m in MOTS.items():
            if re.search(m, F[u]['title'] + ' ' + F[u]['desc'], re.I):
                trouve[u].append(s)
with (ICI / 'a_revoir.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['n', 'id', 'sujet_actuel', 'sujets_possibles', 'titre', 'description'])
    for n, (u, s) in enumerate(sorted(trouve.items(), key=lambda x: (x[1][0], x[0])), 1):
        w.writerow([n, u, C[u]['sujet'], ' '.join(s), F[u]['title'], F[u]['desc']])
print(len(trouve), 'propositions à revoir', collections.Counter(s for v in trouve.values() for s in v))
