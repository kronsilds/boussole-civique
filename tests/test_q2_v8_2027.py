import json
import unittest
from pathlib import Path

import arbitrage_q2_2027 as ARB
import base_2027 as B
import essai_q2_2027 as E
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
from scoring_context_2027 import digest

RACINE = Path(__file__).resolve().parents[1]
CLE_V7 = "af697cca664ef754cb7fd21ad8da306cc92089c021972b5e56e83ea1812f244b"
CLE_V8 = "4aa43e0bb63ea8d845608a9fc0317716fe72090d7e153fe56abedd1476e06e15"          # relevees avant A15
CLE_V8_UN_APPEL = "0b88a11e9bcc237fb537297c2c02b88cf6237183d5980bd84bc807d77747d886"
ITEM = {"id": "m1", "title": "Le RN propose", "description": "Créer une aide.", "quote": "Nous créerons une aide."}


def rep(**r):
    return {**{k: None for k in Q2.QUESTIONS}, "chiffree": "non", "degre": "notable", "levier": "depense_ou_service", **r}


def brut(textes, ouvertes, valeurs):
    """Reponses brutes simulees de l'API aux questions figees d'une redaction precedente."""
    out = {c: {"type": "noul", "noul": .9 if c in ouvertes else .1} for c in textes["conditions"]}
    for k, q in textes["questions_decision"].items():
        if k in out:
            continue
        options = list(textes["questions"][k]["options"])
        val = valeurs.get(k) or options[0]
        if q["type"] == "noul":
            out[k] = {"type": "noul", "noul": .9 if val == Q2.OUI else .2}
        elif q["type"] == "score":
            i = options.index(val)
            out[k] = {"type": "score", "score": float(i), "confidence": .7, "probabilities": {str(i): .8}}
        else:
            out[k] = {"type": "choice", "choice": val, "confidence": .7, "probabilities": {val: .8}}
    return out


class TextesTests(unittest.TestCase):
    def test_les_textes_du_code_sont_ceux_du_brouillon_valide(self):
        v8 = json.loads((RACINE / "donnees" / "questions_q2_v8_2027.json").read_text(encoding="utf-8"))
        for k, d in v8["conditions"].items():
            self.assertEqual(Q2.CONDITIONS[k], {c: d[c] for c in ("question", "oui", "non")}, k)
        for k, d in v8["questions"].items():
            q = Q2.QUESTIONS[k]
            self.assertEqual((q["question"], q["type"], q["condition"], list(q["options"].items())),
                             (d["question"], d["type"], d.get("condition"), list(d["options"].items())), k)
        self.assertEqual((len(Q2.CONDITIONS) + len(Q2.QUESTIONS), [len(x) for x in E.LOTS]), (48, [16, 16, 16]))

    def test_cles_des_lectures_v7_figees(self):
        g = E.gel_v7()
        self.assertEqual((g["methode"], len(g["conditions"]), len(g["questions"])), ("essai-q2-v7", 11, 27))
        # empreinte relevee avant l'ecriture de la v8 : une lecture payee en v7 reste retrouvable
        self.assertEqual(E.cle_v7_decision("m", {"id": "x", "title": "t"}), CLE_V7)
        self.assertNotEqual(E.methode_decision().cle("m", {"id": "x", "title": "t"}), CLE_V7)

    def test_cles_des_lectures_v8_d_origine_figees(self):
        it = {"id": "x", "title": "t"}
        self.assertEqual((E.gel_v8()["methode"], E.cle_v8_decision("m", it), E.cle_v8_decision("m", it, un_appel=True)),
                         ("essai-q2-v8", CLE_V8, CLE_V8_UN_APPEL))
        self.assertFalse({CLE_V8, CLE_V8_UN_APPEL} & {E.methode_decision().cle("m", it), E.methode_decision(un_appel=True).cle("m", it)})


class CalculTests(unittest.TestCase):
    def test_portee_calculee(self):
        self.assertIsNone(Q2.portee(rep()))
        self.assertEqual(Q2.portee(rep(taille_particuliers="petit_groupe")), "individuelle")
        self.assertEqual(Q2.portee(rep(taille_particuliers="petit_groupe", taille_professionnels="plusieurs_filieres")), "large")
        self.assertEqual(Q2.portee({"portee": "ciblee"}), "ciblee")     # lecture d'avant la v8
        # memes portees calculees depuis des tailles differentes : rien a arbitrer
        a, b = rep(taille_particuliers="groupe"), rep(taille_professionnels="filiere")
        self.assertNotIn("portee", Q2.motifs_arbitrage(a, b))
        self.assertIn("portee", Q2.motifs_arbitrage(a, rep()))

    def test_champs_descriptifs_et_indicateurs(self):
        r = rep(inst_objet="pouvoir", inst_controle="renforce", inst_domaine="collectivites", sov_niveau="vers_national",
                sov_objet="commerce", env_sens="protege", ecolo_voie="equipements", etendue_geo="nationale")
        v = Q2.calculer(r)[0]
        self.assertEqual((v["decentralisation"], v["mode_scrutin"], v["protection_commerciale"]), (1, 0, 1))
        self.assertEqual((v["inst_domaine"], v["sov_objet"], v["ecolo_voie"], v["etendue_geo"]),
                         ("collectivites", "commerce", "equipements", "nationale"))
        self.assertIsNone(v["statut_menages"])
        v = Q2.calculer(rep(soc_domaine="penal_police"))[0]            # sans la question de sens : pas de domaine
        self.assertEqual((v["soc_domaine"], v["decentralisation"], v["protection_commerciale"]), (None, None, None))
        f = Q2.frequences([{"mode_scrutin": 1}, {"mode_scrutin": 0}, {}], 4)
        self.assertEqual((f["mode_scrutin"], f["decentralisation"]), (250.0, None))

    def test_export_d_une_lecture_v8_et_d_une_lecture_v7(self):
        p = {"id": "p", "axes": {}}
        a = {"reponses": rep(inst_objet="pouvoir", inst_controle="affaiblit", inst_domaine="collectivites",
                             taille_professionnels="filiere", age_vise="jeunes")}
        q = B.appliquer_q2(p, a, {})
        self.assertEqual(q["rights_income"], 50)
        self.assertEqual(q["indicateurs"], ["-decentralisation"])
        self.assertEqual(q["profil"], {"inst": "collectivites", "age": "jeunes", "tr": "filiere"})
        g = E.gel_v7()
        ancienne = {**{k: None for k in g["questions"]}, "portee": "large", "degre": "notable"}
        q = B.appliquer_q2(p, {"reponses": ancienne}, {})
        self.assertEqual((q["rights_income"], q["profil"], q["indicateurs"]), (100, None, None))


class AnciennesLecturesTests(unittest.TestCase):
    def test_v7_en_cache_ou_v5_completee_par_la_passe_ciblee(self):
        g = E.gel_v7()
        lu = L.item_lu(ITEM)
        v7 = {"assessments": {"degre": {"value": "rupture", "confidence": .9}}}
        self.assertEqual(L.ancienne([{E.cle_v7_decision("m", lu): v7}], "m", ITEM), v7)
        ouvertes = ("a_dispositif", "a_menages")
        v5 = {"brut": brut(g, ouvertes, {"degre": "ajustement", "levier": "incitation"})}
        cible = {"brut": {k: x for k, x in brut(g, ouvertes, {"degre": "notable"}).items() if k in g["questions_cible"]}}
        cle = digest({"methode": L.METHODE_CIBLE, "modele": "m", "item": lu, "regles": g["regles"],
                      "questions": {k: g["questions_decision"][k] for k in g["questions_cible"]}})
        cache = {E.cle_v5_decision("m", ITEM): v5}
        self.assertIsNone(L.ancienne([cache], "m", ITEM))      # v5 seule : lecture incomplete
        x = L.ancienne([cache, {cle: cible}], "m", ITEM)
        self.assertEqual((E.reponses(x)["degre"], E.reponses(x)["levier"]), ("notable", "incitation"))
        self.assertNotIn("etendue_geo", x["assessments"])      # textes figes : aucune question de la v8


if __name__ == "__main__":
    unittest.main()
