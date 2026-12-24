"""Applique des résumés réécrits à la main et validés (textes.json, à côté) : une version « precisee » par fiche, son rôle et son sujet.

    python -B docs/notes/resumes_reecrits_2027/appliquer.py --racine DOSSIER [--textes FICHIER.json] [--ecrire]

Sans --ecrire : montre ce qui changerait, n'écrit rien. Aucun appel. L'ancienne version et les sources restent dans la base, et une
relecture du même document ne remet pas l'ancien texte (`complete`, base_2027.texte_connu). Écrit la base (avec sa copie dans
sauvegardes/), roles_propositions_2027.json et classement_sous_themes_2027.json : les décisions y sont liées à l'empreinte du texte.
Une fiche rattachée prend le sujet de sa fiche de référence. Relancer ne fait rien : une fiche déjà réécrite est passée."""
import argparse
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[2]))
import base_2027 as B
import roles_2027 as RO
from boussole_2027 import charger_base, chemins
from sous_themes_2027 import empreinte_texte


def appliquer(base, roles, sujets, textes, date):
    mesures, faites = {m["uid"]: m for m in base["mesures"]}, []
    for uid, t in textes["fiches"].items():
        m = mesures[uid]
        v = m["versions"][-1]
        titre = t.get("titre") or v["title"]
        if (v["title"], v["description"]) == (titre, t["description"]):
            continue
        if v["description"] != t["avant"] or v["title"] != t.get("titre_avant", v["title"]):
            raise ValueError(f"{uid} : texte changé depuis la validation.")
        if any(f["motif"] in B.BLOQUANTS for f in m.get("file") or []):
            raise ValueError(f"{uid} : version en attente de validation.")
        m["versions"].append({"n": len(m["versions"]) + 1, "date": date, "title": titre, "description": t["description"],
                              "empreinte": B.empreinte(titre, t["description"]), "sources": list(v["sources"]), "nature": "precisee",
                              "complete": v["empreinte"], "precision": {"fiches": t["vers"], "validee_le": textes["validee_le"]}})
        m["proposition"] = {**m["proposition"], "title": titre, "description": t["description"]}
        m["a_annoter"] = True
        faites.append(uid)
    for uid in faites:   # après tous les textes : une fiche de référence pourrait changer aussi
        t = textes["fiches"][uid]
        roles["roles"][uid] = {"role": t["role"], "vers": t["vers"], "textes": {u: empreinte_texte(mesures[u]) for u in (uid, *t["vers"])}}
        sujet = sujets[t["vers"][0]][0] if t["vers"] else sujets[uid][0]
        sujets[uid] = [sujet, empreinte_texte(mesures[uid])]
    return faites


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--racine", required=True)
    ap.add_argument("--textes", type=Path, default=ICI / "textes.json")
    ap.add_argument("--ecrire", action="store_true")
    args = ap.parse_args()
    c = chemins(args)
    base = charger_base(c)
    f_roles, f_sujets = c["donnees"] / RO.FICHIER, c["donnees"] / "classement_sous_themes_2027.json"
    roles, sujets = (json.loads(f.read_text(encoding="utf-8")) for f in (f_roles, f_sujets))
    textes = json.loads(args.textes.read_text(encoding="utf-8"))
    faites = appliquer(base, roles, sujets, textes, B.maintenant())
    for uid in faites:
        print(uid, "|", roles["roles"][uid]["role"], *roles["roles"][uid]["vers"], "|", sujets[uid][0], "|", textes["fiches"][uid]["description"])
    print(len(faites), "fiches réécrites" + ("" if args.ecrire else " (essai, rien d’écrit)"))
    if args.ecrire and faites:
        roles["decision"] = roles["decision"].rstrip(".") + " ; " + textes["decision"] if textes["decision"] not in roles["decision"] else roles["decision"]
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        for f, x in ((f_roles, roles), (f_sujets, sujets)):
            f.write_text(json.dumps(x, ensure_ascii=False, indent=1) + ("\n" if f.read_bytes().endswith(b"\n") else ""), encoding="utf-8")
        RO.charger(c["donnees"])   # refuse une boucle ou une décision mal formée


if __name__ == "__main__":
    main()
