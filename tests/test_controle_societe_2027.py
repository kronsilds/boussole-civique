import unittest

import controle_societe_2027 as S
import questionnaire_q2_2027 as Q2


class Controle(unittest.TestCase):
    strates = [k for k, n in S.QUOTAS.items() for _ in range(n)]

    def rep(self, **oui):
        out, i = {}, 0
        for k, n in S.QUOTAS.items():
            for j in range(n):
                i += 1
                out[i] = ("o", "L") if j < oui.get(k, 0) else ("n", "")
        return out

    def test_strates(self):
        self.assertIsNone(S.strate(.4, .4, False))
        self.assertEqual([S.strate(.2, .9, True), S.strate(.9, .2, True), S.strate(.6, .9, True), S.strate(.7, .9, True), S.strate(.9, .9, False)],
                         ["jev_seul", "pplx_seul", "deux_faibles", "deux_forts", "refusee"])

    def test_regle(self):
        d = lambda **k: S.decider(self.strates, self.rep(**k))["decision"]  # noqa: E731
        self.assertEqual(d(deux_forts=6, deux_faibles=5, jev_seul=11), {"un_seul_lecteur": "retirer", "deux_faibles": "garder"})
        self.assertEqual(d(deux_forts=4, deux_faibles=4, jev_seul=12), {"un_seul_lecteur": "garder", "deux_faibles": "retirer"})
        self.assertEqual(d(deux_forts=3, jev_seul=12), "revoir la question")
        self.assertEqual(d(deux_forts=6, refusee=4), "revoir la question")

    def test_reponses_incompletes_ou_incertaines(self):
        r = self.rep(deux_forts=6)
        for i in range(1, 6):
            r[i] = ("?", "")
        self.assertIsNone(S.decider(self.strates, r)["decision"]["un_seul_lecteur"])
        del r[7]
        self.assertEqual(S.decider(self.strates, r)["manque"], [7])

    def test_lecture_du_texte_colle(self):
        self.assertEqual(S.lire_reponses("Contrôle Société : 1:oL 2:n 3:? 12:oO 40:o0"),
                         {1: ("o", "L"), 2: ("n", ""), 3: ("?", ""), 12: ("o", "O"), 40: ("o", "0")})

    def test_un_commentaire_ne_change_pas_une_reponse(self):
        self.assertEqual(S.lire_reponses("Contrôle Société : 1:oL 2:n\nCommentaires\nCas 2 : plutôt 2:oL"), {1: ("o", "L"), 2: ("n", "")})


class DeuxLecteurs(unittest.TestCase):
    def test_un_seul_lecteur_ne_note_pas_la_societe(self):
        a, b = {"soc_autorite": "renforce", "soc_libertes": "restreint", "soc_egalite": "non"}, {"soc_autorite": None, "soc_libertes": None}
        self.assertEqual(Q2.un_seul_lecteur(a, b), ["soc"])
        self.assertEqual(Q2.un_seul_lecteur(b, a), ["soc"])
        self.assertEqual(Q2.un_seul_lecteur(a, a), [])
        self.assertEqual(Q2.un_seul_lecteur(b, b), [])

    def test_les_reponses_restent_et_une_correction_humaine_l_emporte(self):
        r = {"soc_autorite": "renforce", "soc_libertes": "restreint", "soc_egalite": "non", "soc_domaine": "penal_police", "ouv_sens": "fermeture"}
        an = {"reponses": dict(r), "axes_un_lecteur": ["soc"]}
        self.assertEqual(Q2.reponses_retenues(an, {}), {**r, **{k: None for k in r if k.startswith("soc_")}})
        self.assertEqual(an["reponses"], r)
        self.assertEqual(Q2.reponses_retenues(an, {"soc_autorite": "allege"}), {**r, "soc_autorite": "allege"})
        self.assertEqual(Q2.reponses_retenues({"reponses": r}, {}), r)


if __name__ == "__main__":
    unittest.main()
