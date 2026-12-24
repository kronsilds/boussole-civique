"""Contrôle local des 30 groupes R. Aucun enregistrement dans les sources."""
import csv, json, sys
from pathlib import Path
out = Path(__file__).resolve().parent
root = out.parents[6]
sys.path.insert(0, str(root))
sys.dont_write_bytecode = True
import questionnaire_q2_2027 as q

def table(name):
    with (out.parent / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))

def write(name, rows):
    with (out / (name+'.csv')).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';')
        w.writeheader()
        w.writerows(rows)

def eco(levier, depense, marche='inchange', transfert='neutre', degre='notable', portee='ciblee'):
    return dict(levier=levier, eco_depense=depense, eco_marche=marche,
                eco_transfert=transfert, degre=degre, portee=portee)

service='depense_ou_service'
modestes='vers_modestes_ou_salaries'
baisse='suppression_ou_allegement'
profils = {
 'service': eco(service,'augmente'),
 'soins': dict(eco(service,'reduit'),droits_statut='conditionne'),
 'taxe': eco('prelevement','augmente'),
 'parc': eco(service,'augmente',portee='large'),
 'postes': eco(service,'reduit',degre='ajustement'),
 'derogation': dict(eco(baisse,'inchange','liberalise'),soc_autorite='inchange',
                    soc_libertes='restreint',soc_egalite='non'),
 'economies': eco(baisse,'reduit',degre='rupture'),
 'allocation': eco(service,'augmente',transfert=modestes,degre='ajustement',portee='large'),
 'statut': eco('declaration_ou_symbole','inchange','encadre',modestes,portee='large'),
 'tarif': eco('controle_prix_ou_revenus','inchange','encadre'),
 'capital': eco('prelevement','augmente',transfert=modestes),
 'intention': eco('declaration_ou_symbole','inchange','liberalise',degre='ajustement'),
 'priorite': dict(eco('obligation_ou_interdiction','inchange'),droits_statut='reserve_nationaux'),
 'pret': eco(service,'augmente',degre='ajustement'),
 'consortium': eco(service,'augmente','encadre',portee='individuelle')
}
variantes={
 'G036': ('Pas de restriction individuelle démontrée',eco(baisse,'inchange','liberalise')),
 'G082': ('Changement notable, portée large',eco(service,'augmente',transfert=modestes,portee='large')),
 'G096': ('Avantage net aux entreprises démontré',dict(profils['tarif'],eco_transfert='vers_aises_ou_entreprises')),
 'G190': ('Hausse établie, hypothèse de 1565',eco(service,'augmente',degre='ajustement',portee='large')),
 'G212': ('Condition plus stricte au lieu de préférence nationale',dict(profils['priorite'],droits_statut='conditionne')),
 'G213': ('Ciblage modeste démontré',dict(profils['pret'],eco_transfert=modestes)),
 'G250': ('Dotation sans propriété publique établie',dict(profils['consortium'],eco_marche='inchange')),
}
def calcul(rep):
    for k,v in rep.items():
        assert v in q.QUESTIONS[k]['options'], (k,v)
    vals=q.calculer(rep)[0]
    assert vals['soc'] is None or vals['ouverture'] is None
    return vals['eco'],vals['soc'] if vals['soc'] is not None else vals['ouverture']

def fmt(n):
    return '—' if n is None else str(n)

with (root/'donnees/base_2027.json').open(encoding='utf-8-sig') as f:
    data=json.load(f)['mesures']
base={m['uid']:m for m in (data.values() if isinstance(data,dict) else data)}
groups={x['id']:x for x in table('arbitrages') if x['lot']=='R'}
pieces={x['fiche']:x for x in table('pieces')}
result,checks=[],[]
for line in (out/'lectures.txt').read_text(encoding='utf8').splitlines():
    gid,code,why=line.split('|')
    group=groups[gid]
    ids=group['membres'].split()
    changed=[]
    for uid in ids:
        m=base[uid]
        a=m['annotation']
        prop=m['proposition']
        old=pieces[uid]
        assert old['id']==gid
        rep=a['reponses']
        # Rejeu diagnostique uniquement, y compris si l'annotation est ancienne.
        v=q.calculer(rep)[0]
        if prop['description']!=old['description']:
            changed.append(uid)
        fields=['degre','portee','levier','eco_depense','eco_marche','eco_transfert',
                'soc_autorite','soc_libertes','ouv_sens','droits_statut']
        checks.append(dict(groupe=gid,fiche=uid,description_export=old['description'],
            description_base=prop['description'],description_modifiee=int(uid in changed),
            citation_export=old['citation'],citation_base=next((e['quote'] for e in prop['source_evidence'] if e.get('quote')),None),
            source_export=old['source'],source_base=prop['source_url'],
            a_annoter=int(m['a_annoter']),version_annotation=a['version_mesure'],
            derniere_version=max(z['n'] for z in m['versions']),
            eco_export=old['eco'],eco_rejoue=v['eco'],libertes_export=old['libertes'],
            libertes_rejoue=v['soc'],ouverture_export=old['ouverture'],ouverture_rejoue=v['ouverture'],
            **{k:rep.get(k) for k in fields}))
    assert code in profils or code in ('attente','hors','neutre')
    rep=profils.get(code)
    x,y=calcul(rep) if rep else (None,None)
    variant=''
    if gid in variantes:
        label,alt=variantes[gid]
        variant=label+' ('+' / '.join(map(fmt,calcul(alt)))+')'
    result.append(dict(groupe=gid,candidat=group['c'],decision=group['decision'],fiches=group['membres'],
        eco_export=group['eco'],societe_export=group['societe'],lecture=code,
        eco_propose=fmt(x) if code!='attente' else 'à instruire',societe_propose=fmt(y),
        motif=why,alternative_eco_societe=variant,description_modifiee=' '.join(changed),
        alerte_autre_axe=group['autres_alertes'],hypothese_Q2=json.dumps(rep,ensure_ascii=False) if rep else ''))
assert len(groups)==len(result)==len({r['groupe'] for r in result})==30
assert len(checks)==len({r['fiche'] for r in checks})==61
write('propositions',result)
write('controle_fiches',checks)
for r in result:
    print(r['groupe'],r['lecture'],r['eco_propose'],r['societe_propose'],r['alternative_eco_societe'])
print('Descriptions différentes',sum(r['description_modifiee'] for r in checks),'à annoter',sum(r['a_annoter'] for r in checks))

