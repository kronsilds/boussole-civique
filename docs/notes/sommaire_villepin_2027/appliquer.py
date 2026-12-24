"""Rattache les fiches du sommaire de Villepin à leur fiche de chapitre, d'après decisions.csv (à côté), une fois validé.

    python -B docs/notes/sommaire_villepin_2027/appliquer.py --racine DOSSIER [--lots sommaire,inverse] [--ecrire --validee-le AAAA-MM-JJ]

Sans --ecrire : montre ce qui changerait, n'écrit rien. Aucun appel. La base n'est pas modifiée : seuls roles_propositions_2027.json
et classement_sous_themes_2027.json changent, puis `boussole_2027.py mise-a-jour` refait l'export. Pour écarter une ligne, remplacer
sa décision par « inchangée ». Refuse un texte modifié depuis la lecture (empreintes.json) et une fiche qui a déjà un autre rôle.
Une fiche rattachée prend le sujet de sa première fiche de référence. Relancer ne fait rien.
Lots : sommaire (les 76 fiches), inverse (deux fiches de chapitre moins complètes que le sommaire), hors_liste (même cas, absentes
de la liste), chapitre (fiches de chapitre contenues dans une autre du même numéro)."""
import argparse
import csv
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[2]))
import roles_2027 as RO
from boussole_2027 import charger_base, chemins
from sous_themes_2027 import empreinte_texte

LOTS = ("sommaire", "inverse", "hors_liste", "chapitre")


def appliquer(base, roles, sujets, lignes, lues):
    mesures, faites = {m["uid"]: m for m in base["mesures"]}, []
    for x in lignes:
        uid, vers = x["fiche"], x["vers"].split()
        if x["decision"] not in ("reprise", "incluse"):
            continue
        textes = {u: empreinte_texte(mesures[u]) for u in (uid, *vers)}
        changes = [u for u, e in textes.items() if e != lues[u]]
        if changes:
            raise ValueError(f"{uid} : texte changé depuis la lecture ({', '.join(changes)}).")
        role = {"role": x["decision"], "vers": vers, "textes": textes}
        if roles["roles"].get(uid) == role:
            continue
        if uid in roles["roles"]:
            raise ValueError(f"{uid} : a déjà un autre rôle.")
        roles["roles"][uid] = role
        sujets[uid] = [sujets[vers[0]][0], textes[uid]]
        faites.append(uid)
    return faites


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--racine", required=True)
    ap.add_argument("--lots", default="sommaire,inverse")
    ap.add_argument("--ecrire", action="store_true")
    ap.add_argument("--validee-le")
    args = ap.parse_args()
    lots = args.lots.split(",")
    if set(lots) - set(LOTS) or (args.ecrire and not args.validee_le):
        ap.error(f"lots possibles : {', '.join(LOTS)} ; --ecrire demande --validee-le")
    c = chemins(args)
    f_roles, f_sujets = c["donnees"] / RO.FICHIER, c["donnees"] / "classement_sous_themes_2027.json"
    roles, sujets = (json.loads(f.read_text(encoding="utf-8")) for f in (f_roles, f_sujets))
    lues = json.loads((ICI / "empreintes.json").read_text(encoding="utf-8"))
    with (ICI / "decisions.csv").open(encoding="utf-8-sig", newline="") as fh:
        lignes = [x for x in csv.DictReader(fh, delimiter=";") if x["lot"] in lots]
    base = charger_base(c)
    faites = appliquer(base, roles, sujets, lignes, lues)
    for uid in faites:
        print(uid, "|", roles["roles"][uid]["role"], *roles["roles"][uid]["vers"], "|", sujets[uid][0])
    print(len(faites), "fiches rattachées" + ("" if args.ecrire else " (essai, rien d'écrit)"))
    if args.ecrire and faites:
        phrase = f"Fiches du sommaire de Villepin ({', '.join(lots)}) validées par l’utilisateur le {args.validee_le}"
        roles["decision"] = roles["decision"].rstrip(".") + " ; " + phrase + "."
        for f, x in ((f_roles, roles), (f_sujets, sujets)):
            f.write_text(json.dumps(x, ensure_ascii=False, indent=1) + ("\n" if f.read_bytes().endswith(b"\n") else ""), encoding="utf-8")
        RO.charger(c["donnees"])   # refuse une boucle ou une décision mal formée


if __name__ == "__main__":
    main()
