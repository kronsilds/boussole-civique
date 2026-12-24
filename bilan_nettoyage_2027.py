"""Audit local de l'export, sans écriture par défaut. --appliquer actualise seulement l'interface locale."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from texte_lecture_2027 import COUPURE, nettoyer, presenter, raccorder, typographie
import reponses_sujets_2027 as sujets


def bilan(export):
    compte = Counter()
    exemples = []
    for row in export["proposals"]:
        # Relire les bords de page avant la conversion des ligatures. Refuser tout changement éditorial.
        for champ, brut in row.get("original", {}).items():
            ancien = [typographie(t) for t in brut] if isinstance(brut, list) else typographie(brut)
            if ancien == row[champ]:
                row[champ] = brut
        presenter(row)
        brut = row.get("original", {})
        if not brut:
            continue
        compte["fiches"] += 1
        for champ, avant in brut.items():
            apres = row[champ]
            normaliser = lambda x: [nettoyer(t) for t in x] if isinstance(x, list) else nettoyer(x)
            if apres != normaliser(avant) or apres != normaliser(apres):
                raise ValueError(f"{row['id']} : vérifier {champ} avant migration")
            compte[champ] += 1
            if champ == "quote":
                for m in COUPURE.finditer(avant):
                    if m[0] != raccorder(m):
                        compte["composés" if "-" in raccorder(m) else "ressoudés"] += 1
                exemples.append({"id": row["id"], "avant": avant, "apres": apres})
    return compte, exemples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--appliquer", action="store_true")
    parser.add_argument("--journal", type=Path, help="Nouveau fichier JSON des citations modifiées")
    args = parser.parse_args()
    dossier = Path(__file__).resolve().parent / "donnees"
    fichier = dossier / "donnees_interface_2027.json"
    initial = fichier.read_bytes()
    export = json.loads(initial)
    codes = {r["id"]: r.get("rp") for r in export["proposals"]}
    compte, exemples = bilan(export)
    lu = sujets.lire_tout(dossier, export)
    if lu and any(sujets.codes_de(r, lu) != codes[r["id"]] for r in export["proposals"]):
        raise ValueError("Écart de réponses par sujet. Export inchangé.")
    print(dict(compte))
    print("Réponses conservées", sum(bool(v) for v in codes.values()))
    for r in export["proposals"]:
        restes = [m[0] for m in COUPURE.finditer(r.get("quote") or "")]
        if restes:
            print(r["id"], restes)
    if args.journal:
        with args.journal.open("x", encoding="utf-8") as f:
            json.dump(exemples, f, ensure_ascii=False, indent=1)
    if args.appliquer:
        with tempfile.TemporaryDirectory(dir=dossier) as tmp:
            sortie = Path(tmp) / fichier.name
            sortie.write_text(json.dumps(export, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            if fichier.read_bytes() != initial:
                raise RuntimeError("Export modifié pendant le contrôle.")
            sortie.replace(fichier)


if __name__ == "__main__":
    main()
