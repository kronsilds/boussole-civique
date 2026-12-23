"""Tableaux des documents : lecture sure ou signalee, texte et caches intacts, requete d'extraction et reponses verifiees.

Aucun appel : les reponses du modele sont simulees. Les tests de PDF sont sautes sans pdfplumber (dependance de cette etape)."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import programme_corpus_2027 as pc
import tableaux_2027 as T
import tableaux_affichage_2027 as TA
import tableaux_corpus_2027 as TC
import tableaux_extraction_2027 as TX
from pdf_tableaux import ANS, PALE, PROSE, RECETTES, Page, page_recettes, pdf

SANS_PDF = not T.disponible()
THEMES = {"fiscalite": "Fiscalité"}
ALLUME = {"collecte": True, "extraction": "tous", "affichage": True, "verifications": []}


def segments_de(payload, mime="application/pdf"):
    kind, segments = pc.extract_text(payload, mime, None, accept_ocr_pending=True)
    for i, s in enumerate(segments):
        s["id"] = f"s{i:05d}"
    return segments


def lire(payload, mime="application/pdf"):
    segments = segments_de(payload, mime)
    avant = copy.deepcopy(segments)
    lu = T.lire_document(payload, segments)
    assert segments == avant, "la lecture ne doit jamais toucher aux segments"
    TC.controler(lu["tableaux"], segments)
    return lu["tableaux"], lu["signalements"], segments


def html(corps):
    return ("<!doctype html><html><body><p>" + "Un programme assez long pour être lu. " * 4 + "</p>" + corps + "</body></html>").encode("utf-8")


@unittest.skipIf(SANS_PDF, "pdfplumber absent")
class LecturePdf(unittest.TestCase):
    def test_le_cas_signale(self):
        (t,), _, segments = lire(pdf(page_recettes()))
        self.assertEqual((t["etat"], t["page"], t["entetes"][1:], t["unite"]["texte"]), (T.SUR, 1, ANS, "En milliards d\u2019euros"))
        self.assertEqual([[x["libelle"], *(c["texte"] for c in x["cellules"])] for x in t["lignes"]], RECETTES[1:])
        self.assertEqual({x["id"]: x["composantes"] for x in t["lignes"] if x.get("composantes")},
                         {"L1": ["L2", "L5", "L6", "L7"], "L2": ["L3", "L4"]})
        self.assertIn("titre_dessine", t["motifs"])
        # chaque case renvoie au texte brut, et la phrase citee reste hors du tableau
        texte = segments[0]["text"]
        self.assertEqual(texte[t["lignes"][1]["cellules"][0]["debut"]:t["lignes"][1]["cellules"][0]["fin"]], "10")
        self.assertGreater(texte.index(PROSE), t["places"][0]["fin"])

    def test_signes_decimales_cases_vides_et_notes(self):
        p = Page()
        p.grille(40, 100, [200, 80, 80], [["Mesure (en Md€)", "2027", "2028"], ["Suppression des EPCI", "-0,250", "+1,5"], ["Fret", "", "3,50"],
                                         ["Péage", "n.d.", "~2"], ["* hors effet de la croissance", None, None]])
        (t,), _, _ = lire(pdf(p))
        self.assertEqual([[c["texte"] for c in x["cellules"]] for x in t["lignes"]], [["-0,250", "+1,5"], ["", "3,50"], ["n.d.", "~2"]])
        self.assertEqual((t["etat"], t["notes"]), (T.SUR, ["* hors effet de la croissance"]))

    def test_une_somme_fausse_n_est_ni_corrigee_ni_affirmee(self):
        lignes = copy.deepcopy(RECETTES)
        lignes[2][1] = "15"
        (t,), _, _ = lire(pdf(page_recettes(lignes)))
        self.assertEqual(t["lignes"][1]["cellules"][0]["texte"], "15")
        self.assertFalse(any(x.get("composantes") for x in t["lignes"]))
        lignes[2][1] = "11"   # un de trop sur dix : possible par arrondi, et dit comme tel au modele
        (t,), _, _ = lire(pdf(page_recettes(lignes)))
        self.assertEqual(T.relations(t), ["L1 additionne L2, L5, L6, L7 (aux arrondis pres)", "L2 additionne L3, L4 (aux arrondis pres)"])

    def test_les_cas_ambigus_vont_au_controle(self):
        deux = Page()
        deux.grille(40, 100, [200, 160], [["Mesure", "2027 2028"], ["Fret", "10 14"], ["Rail", "5 7"]])
        sans_tete = Page()
        sans_tete.grille(40, 100, [200, 60, 60], [["Fret", "10", "14"], ["Rail", "5", "7"], ["Route", "4", "9"]], gras=())
        for nom, page, motif in (("deux nombres par case", deux, "plusieurs_nombres_par_cellule"), ("sans en-tête", sans_tete, "sans_entete")):
            with self.subTest(nom):
                (t,), _, _ = lire(pdf(page))
                self.assertEqual(t["etat"], T.A_VERIFIER)
                self.assertIn(motif, t["motifs"])

    def test_un_texte_qui_differe_n_est_jamais_sur(self):
        payload = pdf(page_recettes())
        segments = segments_de(payload)
        segments[0]["text"] = segments[0]["text"].replace("10 14 20 20 20", "10 14 20 20")
        (t,) = T.lire_document(payload, segments)["tableaux"]
        self.assertEqual((t["etat"], t["places"]), (T.A_VERIFIER, []))
        self.assertIn("texte_different", t["motifs"])

    def test_colonnes_sans_traits_signalees_sans_etre_reconstituees(self):
        p = Page()
        p.texte(40, 80, "Tableau 1 : Les principales dépenses (M€)", 11, True)
        p.grille(40, 100, [240, 80, 80, 80], [["Mesure", "2027", "2028", "2029"]] + [[f"Dépense {k}", str(10 + k), str(20 + k), str(30 + k)] for k in range(6)],
                 verticaux=False)
        tableaux, signalements, _ = lire(pdf(p))
        self.assertFalse([t for t in tableaux if t["etat"] == T.SUR])
        self.assertIn("colonnes_sans_traits", [m for s in signalements for m in s["motifs"]])

    def test_faux_positifs(self):
        sommaire, contact, encadre, prose = Page(), Page(), Page(), Page()
        for k in range(8):
            sommaire.texte(40, 100 + 20 * k, f"Chapitre {k} ........ {4 + 3 * k}")
        contact.texte(40, 100, "Imprimé par nos soins. Téléphone 06 17 61 40 02. RCS Compiègne 351 66 7 035 et bien d'autres mentions.")
        encadre.grille(40, 100, [500], [["LE PROGRAMME POUR LA FRANCE"], ["Une vision claire et un cap pour le pays"]])
        prose.texte(40, 100, "En 2027 nous investirons 10 milliards, puis 20 milliards en 2028 et 30 milliards en 2029 pour la transition.")
        for nom, page in (("sommaire", sommaire), ("contact", contact), ("encadré", encadre), ("prose", prose)):
            with self.subTest(nom):
                tableaux, signalements, _ = lire(pdf(page))
                self.assertEqual([t for t in tableaux if t["etat"] != T.ECARTE], [])
                self.assertFalse([s for s in signalements if s["genre"] == T.TABLEAU])

    def test_suite_sur_la_page_suivante(self):
        un, deux = Page(), Page()
        un.grille(40, 500, [240, 80], [["Mesure (en Md€)", "2027"], ["Fret ferroviaire", "10"], ["Canaux", "4"]])
        deux.grille(40, 40, [240, 80], [["Ports", "3"], ["Routes", "7"], ["Ponts", "1"]], gras=())
        a, b = lire(pdf(un, deux))[0]
        self.assertEqual((b["entetes"], b["unite"], b["etat"]), (a["entetes"], a["unite"], T.SUR))
        self.assertIn("suite", b["motifs"])

    def test_page_lue_par_ocr_et_page_illisible(self):
        payload = pdf(page_recettes())
        segments = segments_de(payload)
        segments[0]["source_method"] = "openrouter:mistral-ocr"
        lu = T.lire_document(payload, segments)
        self.assertEqual((lu["tableaux"], [s["motifs"] for s in lu["signalements"]]), ([], [["page_sans_texte"]]))
        with mock.patch.object(T, "tableaux_page", side_effect=RuntimeError("police")):
            lu = T.lire_document(payload, segments_de(payload))
        self.assertEqual([s["motifs"] for s in lu["signalements"]], [["lecture_impossible"]])


class LectureHtml(unittest.TestCase):
    def test_cellules_fusionnees_sans_montant_repete(self):
        (t,), _, segments = lire(html(
            "<table><caption>Budget</caption><thead><tr><th>Poste</th><th>2027</th><th>2028</th></tr></thead><tbody>"
            "<tr><td>École &amp; lycée</td><td colspan=2>3,5 Md€</td></tr><tr><td>Santé</td><td></td><td>-2 Md€</td></tr></tbody></table>"), "text/html")
        self.assertEqual((t["methode"], t["etat"], t["titre"]["texte"]), ("html-table", T.SUR, "Budget"))
        self.assertEqual([[c["texte"] for c in x["cellules"]] for x in t["lignes"]], [["3,5 Md€", "3,5 Md€"], ["", "-2 Md€"]])
        self.assertEqual([bool(c.get("reprise")) for c in t["lignes"][0]["cellules"]], [False, True])
        self.assertEqual(TA.compact(t, None)["r"][0]["c"], ["3,5 Md€", None])
        self.assertTrue(any("École & lycée" in s["text"] for s in segments))

    def test_rowspan(self):
        (t,), _, _ = lire(html("<table><tr><th>Axe</th><th>Mesure</th><th>Coût</th></tr><tr><td rowspan=2>Rail</td><td>Fret</td><td>10 Md€</td></tr>"
                               "<tr><td>Nuit</td><td>2 Md€</td></tr></table>"), "text/html")
        self.assertEqual([(x.get("groupes"), x["libelle"], x["cellules"][0]["texte"]) for x in t["lignes"]],
                         [(["Rail"], "Fret", "10 Md€"), (["Rail"], "Nuit", "2 Md€")])

    def test_tableau_echappe(self):
        (t,), _, _ = lire(html("<p>&lt;table&gt;&lt;tr&gt;&lt;th&gt;Mesure&lt;/th&gt;&lt;th&gt;Coût&lt;/th&gt;&lt;/tr&gt;&lt;tr&gt;&lt;td&gt;Fret&lt;/td&gt;"
                               "&lt;td&gt;10 Md€&lt;/td&gt;&lt;/tr&gt;&lt;/table&gt;</p>"), "text/html")
        self.assertEqual((t["methode"], t["lignes"][0]["libelle"], t["lignes"][0]["cellules"][0]["texte"]), ("html-echappe", "Fret", "10 Md€"))

    def test_menu_en_tableau_ignore_et_contenu_jamais_execute(self):
        tableaux, _, _ = lire(html("<nav><table><tr><td>1</td><td>2</td></tr><tr><td>3</td><td>4</td></tr></table></nav>"
                                   "<table><tr><th>Mesure</th><th>Coût</th></tr><tr><td>a | b &lt;script&gt;</td><td>1 Md€</td></tr></table>"), "text/html")
        self.assertEqual(len(tableaux), 1)
        self.assertIn("a \\| b &lt;script>", T.markdown(tableaux[0]))


class Corpus(unittest.TestCase):
    """Un corpus d'un ou deux documents, lu par les fonctions de la chaine."""

    def setUp(self):
        if SANS_PDF:
            self.skipTest("pdfplumber absent")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.manifest = {"version": 1, "documents": {}}
        self.doc = self.ajouter("d1", pdf(page_recettes()))

    def ajouter(self, i, payload, format_="pdf"):
        h = pc.hashlib.sha256(payload).hexdigest()
        (self.root / "documents").mkdir(exist_ok=True)
        (self.root / "documents" / f"{h}.bin").write_bytes(payload)
        doc = {"id": i, "url": f"https://exemple.test/{i}.pdf", "content_hash": h, "raw_path": f"documents/{h}.bin", "downloaded_at": "2026-12-01",
               "bindings": [{"candidate_id": "a", "candidate_name": "Ada Alpha", "title": "Programme", "published_date": None, "role": "programme"}]}
        kind, segments = pc.extract_text(payload, "application/pdf" if format_ == "pdf" else "text/html", None)
        pc.store_text(self.root, doc, kind, segments)
        self.manifest["documents"][i] = doc
        pc.save_json(self.root / "manifest.json", self.manifest)
        return doc

    def texte(self, doc=None):
        return json.loads(pc.corpus_path(self.root, (doc or self.doc)["text_path"]).read_text(encoding="utf-8"))

    def envoi(self, doc=None):
        chunks = pc.document_chunks(self.texte(doc))
        return chunks, TX.preparer(chunks, TC.lire(self.root, doc or self.doc))


class Rangement(Corpus):
    def test_a_blanc_puis_ecrit_sans_toucher_au_corpus(self):
        from tableaux_commandes_2027 import invariants
        avant = invariants(self.root, self.manifest)
        bilan = TC.lire_corpus(self.root, self.manifest, ["d1"], ecrire=False)
        self.assertEqual((bilan["lus"], (self.root / "tableaux").exists()), (1, False))
        TC.lire_corpus(self.root, self.manifest, ["d1"])
        self.assertEqual(len(list((self.root / "tableaux").iterdir())), 1)
        self.assertEqual(invariants(self.root, self.manifest), avant)
        self.assertEqual(TC.documents_a_lire(self.root, self.manifest, ["d1"]), [])   # deja lu : rien a refaire

    def test_une_lecture_d_un_autre_texte_ou_d_une_autre_version_ne_sert_pas(self):
        TC.lire_corpus(self.root, self.manifest, ["d1"])
        self.assertIsNotNone(TC.lire(self.root, self.doc))
        self.assertIsNone(TC.lire(self.root, {**self.doc, "text_hash": "autre"}))
        with mock.patch.object(T, "VERSION", T.VERSION + 1):
            self.assertIsNone(TC.lire(self.root, self.doc))

    def test_sans_pdfplumber_la_chaine_continue_et_le_dit(self):
        with mock.patch.object(T, "disponible", return_value=False):
            bilan = TC.lire_corpus(self.root, self.manifest, ["d1"])
        self.assertEqual((bilan["lus"], bilan["sans_outil"]), (0, [self.doc["url"]]))

    def test_verification_humaine_liee_au_contenu(self):
        TC.lire_corpus(self.root, self.manifest, ["d1"])
        t = TC.lire(self.root, self.doc)["tableaux"][0]
        v = {"content_hash": self.doc["content_hash"], "tableau": t["id"], "empreinte": T.empreinte(t), "par": "x", "le": "2026-12-23"}
        lu = TC.lire(self.root, self.doc, [{**v, "titre": "40 milliards de recettes supplémentaires"}])["tableaux"][0]
        self.assertEqual((lu["titre"]["origine"], lu["sous_titre"]), ("lu sur l'image de la page", "GARANTIR LES RESSOURCES DE L\u2019ÉTAT"))
        self.assertEqual(TC.lire(self.root, self.doc, [{**v, "decision": "ecarte"}])["tableaux"][0]["etat"], T.ECARTE)
        record = TC.lire(self.root, self.doc, [{**v, "empreinte": "vieille", "decision": "ecarte"}])
        self.assertEqual((record["tableaux"][0]["etat"], len(record["perimees"])), (T.SUR, 1))

    def test_reglages(self):
        f = self.root / "tableaux_2027.json"
        self.assertEqual({k: v for k, v in TC.charger(f).items() if k != "verifications"}, {"collecte": False, "extraction": "non", "affichage": False})
        for faux in ({"extraction": "oui"}, {"collect": True}, {"extraction": "tous"}):   # valeur, nom, et extraction sans collecte
            f.write_text(json.dumps({"reglages": faux}), encoding="utf-8")
            with self.assertRaises(ValueError):
                TC.charger(f)

    def test_etape_de_la_collecte(self):
        import update_corpus_2027 as uc
        f = self.root / "tableaux_2027.json"
        self.assertIsNone(uc.lire_tableaux(self.root, self.manifest, ["d1"], f))
        self.assertFalse((self.root / "tableaux").exists())
        f.write_text(json.dumps({"reglages": {"collecte": True, "extraction": "nouveaux"}}), encoding="utf-8")
        self.assertEqual(uc.lire_tableaux(self.root, self.manifest, ["d1"], f)["extraction"], "nouveaux")
        self.assertIsNotNone(TC.lire(self.root, self.doc))


class Envoi(Corpus):
    def setUp(self):
        super().setUp()
        self.autre = self.ajouter("d2", html("<p>Nous voulons construire 100 000 logements par an.</p>"), "html")
        TC.lire_corpus(self.root, self.manifest, ["d1", "d2"])

    def test_seuls_les_morceaux_a_tableau_changent(self):
        for doc in (self.doc, self.autre):
            chunks = pc.document_chunks(self.texte(doc))
            eteint, allume = (pc.extraction_plan(self.root, doc, chunks, "m", THEMES, r) for r in (None, ALLUME))
            for (chunk, cle, envoi), (_, cle2, envoi2) in zip(eteint, allume):
                self.assertEqual(cle, pc.extraction_key(doc, chunk, "m", THEMES))
                self.assertIsNone(envoi)
                self.assertEqual(cle == cle2, doc is self.autre)
                requetes = [pc.extraction_payload(doc, chunk, "m", THEMES, [], 100, e) for e in (None, envoi2)]
                self.assertEqual(requetes[0] == requetes[1], doc is self.autre)

    def test_cle_et_requete_d_avant_les_tableaux(self):
        """Figees : si elles bougent, tout le corpus serait a reextraire."""
        doc = {"content_hash": "h", "url": "https://exemple.test/", "bindings": [{"candidate_id": "a", "candidate_name": "A"}]}
        chunk = {"id": "chunk-0000", "segments": [{"id": "s00000:0", "page": 1, "heading": None, "text": "Texte.", "offset": 0}]}
        with mock.patch.object(pc, "EXTRACTION_INSTRUCTIONS", "Consigne"):
            self.assertEqual(pc.extraction_key(doc, chunk, "m", THEMES), pc.digest({
                "version": 2, "content_hash": "h", "chunk": chunk, "model": "m", "themes": THEMES, "bindings": doc["bindings"], "instructions": "Consigne"}))
            self.assertEqual(pc.extraction_payload(doc, chunk, "m", THEMES, ["Titre"], 9)["messages"][0]["content"], "Consigne\n" + json.dumps({
                "document_url": doc["url"], "candidates": {"a": "A"}, "themes": THEMES, "document_outline": ["Titre"], "chunk": chunk}, ensure_ascii=False))

    def test_nouveaux_garde_ce_qui_est_paye(self):
        chunks = pc.document_chunks(self.texte())
        ancienne = pc.extraction_key(self.doc, chunks[0], "m", THEMES)
        nouveaux = {**ALLUME, "extraction": "nouveaux"}
        self.assertNotEqual(pc.extraction_plan(self.root, self.doc, chunks, "m", THEMES, nouveaux)[0][1], ancienne)
        pc.save_json(self.root / "extractions" / f"{ancienne}.json", {"key": ancienne, "proposals": []})
        self.assertEqual(pc.extraction_plan(self.root, self.doc, chunks, "m", THEMES, nouveaux)[0][1], ancienne)
        self.assertNotEqual(pc.extraction_plan(self.root, self.doc, chunks, "m", THEMES, ALLUME)[0][1], ancienne)

    def test_la_requete_dit_colonnes_unite_et_relations_sans_doublon(self):
        chunks, envois = self.envoi()
        e = envois["chunk-0000"]
        contenu = pc.extraction_payload(self.doc, chunks[0], "m", THEMES, [], 100, e)["messages"][0]["content"]
        self.assertTrue(contenu.startswith(pc.EXTRACTION_INSTRUCTIONS + "\n" + TX.INSTRUCTIONS))
        self.assertNotIn("10 14 20 20 20", contenu)
        self.assertIn("[[TABLEAU s00000-t1]]", contenu)
        self.assertIn("| L2 | Lutter contre la grande fraude | 10 | 14 | 20 | 20 | 20 |", contenu)
        self.assertIn("Unité : En milliards d\u2019euros", contenu)
        self.assertEqual(e["tables"][0]["relations"], ["L1 additionne L2, L5, L6, L7", "L2 additionne L3, L4"])
        self.assertIn(PROSE, contenu)

    def test_un_long_tableau_part_en_parties_et_chaque_ligne_une_seule_fois(self):
        pages = []
        for n in range(12):
            p = Page()
            p.grille(30, 30, [470, 60], [["Mesure (en Md€)", "2027"]] + [[f"Mesure {n}-{k} : " + "réforme utile et chiffrée " * 3, f"{n},{k:02d}"] for k in range(52)], hauteur=15)
            pages.append(p)
        doc = self.ajouter("d3", pdf(*pages))
        TC.lire_corpus(self.root, self.manifest, ["d3"])
        chunks, envois = self.envoi(doc)
        self.assertGreater(len(chunks), 2)
        tables = [t for e in envois.values() for t in e["tables"]]
        lignes = [li for t in tables for li in t["markdown"].splitlines() if li.startswith("| L")]
        noms = [li.split("|")[2].split(":")[0].strip() for li in lignes if not li.startswith("| Ligne")]
        self.assertEqual(sorted(noms), sorted(f"Mesure {n}-{k}" for n in range(12) for k in range(52)))
        self.assertTrue(all("Mesure (en Md€) | 2027 |" in t["markdown"] and "Unité : " in t["markdown"] for t in tables))
        self.assertTrue(any(t.get("part") for t in tables))
        self.assertLess(max(len(t["markdown"]) for t in tables), TX.MAX_MARKDOWN + 400)


class Reponses(Corpus):
    def setUp(self):
        super().setUp()
        TC.lire_corpus(self.root, self.manifest, ["d1"])
        self.chunks, envois = self.envoi()
        self.e = envois["chunk-0000"]

    def proposition(self, ligne="L6", cases=(("2027\u201328", "2"),), unite="En milliards d\u2019euros", **champs):
        libelle = RECETTES[int(ligne[1:])][0] if ligne else ""
        p = {"candidate_id": "a", "theme_id": "fiscalite", "title": libelle or "Lutter contre la fraude", "segment_id": "s00000:0", "quote": libelle, "context": "",
             "description": "Créer une taxe anti-dumping rapportant 2 milliards d'euros en 2027-2028.",
             "table_ref": {"table_id": "s00000-t1", "row": ligne, "cells": [{"column": c, "value": v} for c, v in cases], "unit": unite}}
        p.update(champs)
        return {k: v for k, v in p.items() if v is not None}

    def valider(self, *propositions):
        rejets = []
        gardees = pc.validate_proposals({"proposals": list(propositions)}, self.doc, self.chunks[0], THEMES, rejets, self.e)
        return gardees, rejets

    def test_une_ligne_attestee_est_gardee_avec_sa_citation_brute(self):
        (p,), rejets = self.valider(self.proposition())
        self.assertEqual(rejets, [])
        ev, texte = p["evidence"], self.texte()["segments"][0]["text"]
        self.assertEqual((ev["quote"], ev["quote"]), ("Taxe anti-dumping 2 3 5 5 5", texte[ev["start"]:ev["end"]]))
        t = ev["tableau"]
        self.assertEqual((t["ligne"], t["page"], t["parent"]), ("L6", 1, "L1"))
        self.assertEqual([(c["colonne"], c["texte"], c["unite"], texte[c["debut"]:c["fin"]]) for c in t["cellules"]], [(ANS[0], "2", "En milliards d\u2019euros", "2")])
        # elle passe ensuite par l'export du corpus comme toute autre preuve
        self.assertEqual(pc.source_evidence(self.root, self.doc, p)["tableau"], t)

    def test_les_attributions_fausses_sont_ecartees_avec_leur_motif(self):
        d = "Créer une taxe anti-dumping rapportant {} en {}."
        cas = {
            "valeur differente de la case": self.proposition(cases=((ANS[0], "3"),)),
            "colonne inconnue": self.proposition(cases=(("2026–27", "2"),)),
            "montant d'une autre annee": self.proposition(cases=((ANS[0], "2"), (ANS[2], "5")), description=d.format("5 milliards d'euros", "2027-2028")),
            "montant d'une autre case": self.proposition(description=d.format("3 milliards d'euros", "2027-2028")),
            "montant non atteste": self.proposition(description=d.format("9 milliards d'euros", "2027-2028")),
            "montant non atteste ": self.proposition(description=d.format("9Md€", "2027-2028")),   # colle a son unite
            "unite differente": self.proposition(description=d.format("2 millions d'euros", "2027-2028")),
            "annee non attestee": self.proposition(description=d.format("2 milliards d'euros", "2035")),
            "ligne inconnue": self.proposition(table_ref={"table_id": "s00000-t1", "row": "L99", "cells": [], "unit": None}),
            "ligne de total": self.proposition("L1", ((ANS[0], "20"),), description=d.format("20 milliards d'euros", "2027-2028")),
            "reference illisible": self.proposition(table_ref={"table_id": "s00000-t1", "ligne": 6}),
            "montant sans reference de cellule": self.proposition(table_ref=None, quote=PROSE, description="Récupérer 14 milliards d'euros."),
            "citation prise dans un tableau sans sa ligne": self.proposition("L5", table_ref=None, description="Imposer les multinationales."),
        }
        for motif, p in cas.items():
            with self.subTest(motif):
                gardees, rejets = self.valider(p)
                self.assertEqual((gardees, [r["reason"] for r in rejets]), ([], [TX.MOTIF + motif.strip()]))
                with self.assertRaises(ValueError):   # sans file de rejets, tout le morceau est refuse
                    pc.validate_proposals({"proposals": [p]}, self.doc, self.chunks[0], THEMES, None, self.e)
        self.assertEqual(self.valider(self.proposition(unite="En millions d\u2019euros"))[1][0]["reason"], TX.MOTIF + "unite differente")

    def test_unite_absente_de_la_source(self):
        p = Page()
        p.grille(40, 100, [240, 80, 80], [["Mesure", "2027", "2028"], ["Créer un fonds pour le fret", "10", "14"], ["Rouvrir des canaux", "5", "7"]])
        p.texte(40, 220, "Ces mesures seront financées par une réforme de la fiscalité des grandes entreprises du pays.")
        doc = self.ajouter("d4", pdf(p))
        TC.lire_corpus(self.root, self.manifest, ["d4"])
        chunks, envois = self.envoi(doc)
        base = {"candidate_id": "a", "theme_id": "fiscalite", "title": "Fonds fret", "segment_id": "s00000:0", "quote": "Créer un fonds pour le fret",
                "table_ref": {"table_id": "s00000-t1", "row": "L1", "cells": [{"column": "2027", "value": "10"}], "unit": None}}
        rejets = []
        gardees = pc.validate_proposals({"proposals": [{**base, "description": "Créer un fonds doté de 10 milliards en 2027."},
                                                       {**base, "description": "Créer un fonds doté de 10 en 2027 (unité non précisée)."}]}, doc, chunks[0], THEMES, rejets, envois["chunk-0000"])
        self.assertEqual(([r["reason"] for r in rejets], len(gardees), gardees[0]["evidence"]["tableau"]["cellules"][0]["unite"]),
                         ([TX.MOTIF + "unite absente de la source"], 1, None))

    def test_la_somme_et_ses_composantes_ne_comptent_pas_deux_fois(self):
        d = "Mesure rapportant {} milliards d'euros en 2027-2028."
        gardees, rejets = self.valider(self.proposition("L2", ((ANS[0], "10"),), description=d.format(10)), self.proposition("L3", ((ANS[0], "5"),), description=d.format(5)),
                                       self.proposition("L4", ((ANS[0], "5"),), description=d.format(5)))
        self.assertEqual([p["evidence"]["tableau"]["ligne"] for p in gardees], ["L3", "L4"])
        self.assertEqual([(r["reason"], r["tableau"]["composantes"]) for r in rejets], [(TX.MOTIF + "ligne citee avec ses composantes", ["L3", "L4"])])
        self.assertEqual(len(self.valider(self.proposition("L2", ((ANS[0], "10"),), description=d.format(10)))[0]), 1)   # seule, la ligne qui additionne passe

    def test_citation_de_prose(self):
        prose = self.proposition("L2", ((ANS[4], "20"),), quote=PROSE, description="Récupérer 20 milliards d'euros par an à terme, dont 20 en 2031-2032.")
        sans = self.proposition(None, quote=PROSE, table_ref=None, description="Récupérer 20 milliards d'euros par an sur les 40 à 60 milliards perdus.")
        gardees, rejets = self.valider(prose, sans)
        self.assertEqual(rejets, [])
        self.assertEqual([p["evidence"]["quote"] for p in gardees], [PROSE, PROSE])
        self.assertEqual((gardees[0]["evidence"]["tableau"]["ligne"], "tableau" in gardees[1]["evidence"]), ("L2", False))

    def test_un_tableau_incertain_envoie_sa_citation_au_controle(self):
        p = Page()
        p.grille(40, 100, [240, 60, 60], [["Fret ferroviaire et canaux du pays", "10", "14"], ["Rail de nuit dans tout le pays", "5", "7"], ["Routes", "4", "9"]], gras=())
        p.texte(40, 220, "Nous voulons remettre le pays en mouvement en investissant dans les transports publics du quotidien.")
        doc = self.ajouter("d5", pdf(p))
        TC.lire_corpus(self.root, self.manifest, ["d5"])
        chunks, envois = self.envoi(doc)
        e = envois["chunk-0000"]
        self.assertFalse(e["change"])   # requete et cle d'avant
        base = {"candidate_id": "a", "theme_id": "fiscalite", "title": "Transports", "description": "Investir.", "segment_id": "s00000:0"}
        rejets = []
        gardees = pc.validate_proposals({"proposals": [{**base, "quote": "Fret ferroviaire et canaux du pays 10 14"},
                                                       {**base, "quote": "Nous voulons remettre le pays en mouvement en investissant"}]}, doc, chunks[0], THEMES, rejets, e)
        self.assertEqual((len(gardees), [r["reason"] for r in rejets]), (1, [TX.MOTIF + "a verifier, colonnes incertaines"]))

    def test_de_la_reponse_simulee_a_l_export(self):
        bonne, fausse = self.proposition(), self.proposition(cases=((ANS[0], "3"),), title="Fausse")
        reponse = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"proposals": [bonne, fausse]}, ensure_ascii=False)}}]}
        recues = []

        def appel(request, *a, **k):
            recues.append(json.loads(request.data))
            return reponse
        journal = mock.Mock()
        with mock.patch.object(pc, "request_json", side_effect=appel):
            for attendu in ({"calls": 1, "rejected_proposals": 1}, {"calls": 0, "reused_chunks": 1}):   # la seconde fois, le cache suffit
                n = pc.extract_proposals(self.root, self.manifest, ["d1"], THEMES, "m", "cle", 5, journal, tableaux=ALLUME)
                self.assertEqual({k: n[k] for k in attendu}, attendu)
        self.assertIn("[[TABLEAU s00000-t1]]", recues[0]["messages"][0]["content"])
        from tableaux_commandes_2027 import rejets
        (r,) = rejets({"corpus": self.root}, self.manifest)
        self.assertEqual((r["title"], r["tableau"]["attendu"], r["tableau"]["recu"]), ("Fausse", "2", "3"))


class Affichage(Corpus):
    def setUp(self):
        super().setUp()
        TC.lire_corpus(self.root, self.manifest, ["d1"])
        self.segments = self.texte()["segments"]
        self.tables = TC.lire(self.root, self.doc)["tableaux"]

    def source(self, citation):
        d = self.segments[0]["text"].index(citation)
        return {"content_hash": self.doc["content_hash"], "segment_id": "s00000", "start": d, "end": d + len(citation), "quote": citation, "page": 1}

    def export(self, citation, reglages=ALLUME, **champs):
        import point_programme_2027 as PP
        src = self.source(citation)
        m = {"uid": "m-a-1", "versions": [{"sources": [src]}]}
        c = PP.point_de_mesure(m, self.root / "texts", 500, 200)
        row = {"id": "m-a-1", "quote": citation, **({"ctx": [c["avant"], c["apres"]]} if c and c["repere"] else {}), **champs}
        e = {"proposals": [row]}
        TA.completer_export(e, {"mesures": [m]}, self.root, reglages)
        return e, row

    def test_citation_de_prose_intacte_et_tableau_une_seule_fois(self):
        _, avant = self.export(PROSE, {**ALLUME, "affichage": False})
        e, row = self.export(PROSE)
        self.assertRegex(avant["ctx"][0], r"5 5 5")
        self.assertEqual((row["quote"], row["tb"][0]["r"], "".join(row["ctx"]).count(TA.REPERE)), (PROSE, "avant", 1))
        self.assertNotRegex(" ".join(row["ctx"]), r"\d+ \d+ \d+")
        self.assertIn("proviennent principalement de", row["ctx"][0])
        t = e["tableaux"][row["tb"][0]["t"]]
        self.assertEqual([[x["l"], *x["c"]] for x in t["r"]], RECETTES[1:])
        self.assertEqual([x.get("n", 0) for x in t["r"]], [0, 0, 1, 1, 0, 0, 0])

    def test_citation_dans_le_tableau_et_a_cheval(self):
        _, row = self.export("Taxe anti-dumping 2 3 5 5 5")
        self.assertEqual([(x["r"], x["l"]) for x in row["tb"]], [("citation", ["L6"])])
        texte = self.segments[0]["text"]
        d = texte.index("Taxe sur les données 2")
        _, row = self.export(texte[d:d + 60])
        self.assertEqual([(x["r"], x["l"]) for x in row["tb"]], [("page", ["L7"])])
        self.assertEqual(row["quote"], texte[d:d + 60])

    def test_tableau_incertain_ou_eteint(self):
        _, row = self.export("Taxe anti-dumping 2 3 5 5 5", {**ALLUME, "affichage": False})
        self.assertNotIn("tb", row)
        self.tables[0]["etat"] = T.A_VERIFIER
        self.assertEqual(TA.passage(self.segments, self.source("Taxe anti-dumping 2 3 5 5 5"), self.tables), {"tbv": 1})
        self.assertIsNone(TA.passage(self.segments, self.source(PROSE), self.tables))

    def test_pas_de_tableau_d_une_autre_page_que_celle_du_lien(self):
        """La citation se voit page 2, le tableau est page 1 : la fiche reste celle d'avant les tableaux."""
        eteint = {**ALLUME, "affichage": False}
        self.assertIn("tb", self.export(PROSE, page=1)[1])
        e, row = self.export(PROSE, page=2)
        self.assertEqual(e, self.export(PROSE, eteint, page=2)[0])
        self.assertNotIn("tableaux", e)
        self.assertNotIn("tb", row)

    def test_ligne_en_revision_gardee_d_un_export_a_l_autre(self):
        """Elle arrive avec le passage de l'export precedent : allumer deux fois ne change rien, eteindre rend celui d'avant."""
        eteint = {**ALLUME, "affichage": False}
        for citation, ancienne in ((PROSE, False), (PROSE, True), ("Taxe anti-dumping 2 3 5 5 5", False), ("Grande fraude fiscale 5 7 10 10 10 Bénéfice", False)):
            with self.subTest(citation, ancienne=ancienne):
                avant = self.export(citation, eteint)[0]
                if ancienne:   # publiee avant que l'export n'ait des passages
                    del avant["proposals"][0]["ctx"]
                base = {"mesures": [{"uid": "m-a-1", "versions": [{"sources": [self.source(citation)]}]}]}
                e = copy.deepcopy(avant)
                TA.completer_export(e, base, self.root, ALLUME)
                allume = copy.deepcopy(e)
                self.assertIn("tableaux", allume)
                TA.completer_export(e, base, self.root, ALLUME)
                self.assertEqual(e, allume)
                TA.completer_export(e, base, self.root, eteint)
                self.assertEqual(e, avant)

    def test_pages_fixes(self):
        import pages_candidats_2027 as PCA
        e, row = self.export("Taxe anti-dumping 2 3 5 5 5")
        corpus = PCA.Corpus({"tableaux": e["tableaux"], "proposals": []})
        rendu = PCA.citer(corpus, row)
        self.assertNotIn("<blockquote>", rendu)
        self.assertEqual((rendu.count("<table>"), rendu.count("Taxe anti-dumping")), (2, 2))   # ses lignes, puis tout le tableau a deplier
        self.assertIn('<th scope="col" class="val">2027–28</th>', rendu)
        self.assertEqual(PCA.citer(PCA.Corpus({}), row), "<blockquote>Taxe anti-dumping 2 3 5 5 5</blockquote>")
        mechant = {"h": ["<b>x</b>", "2027"], "r": [{"i": "L1", "l": "<script>alert(1)</script>", "c": ["1"]}]}
        self.assertNotIn("<script>", PCA.tableau(mechant, []))

    def test_echantillon_q2(self):
        import contexte_2027 as CX
        from tableaux_commandes_2027 import variantes
        m = {"versions": [{"sources": [self.source(PROSE)]}]}
        v = variantes(m, self.segments, TC.lire(self.root, self.doc), self.root / "texts")
        self.assertEqual(v["A"], CX.passage(m, self.root / "texts", lambda t: t))   # A est mot pour mot ce que les lecteurs recoivent
        mots = lambda t: sorted("".join(c if c.isalnum() else " " for c in t).split())
        self.assertEqual(mots(v["B"]), mots(v["A"]))      # B : les memes mots, en colonnes
        self.assertIn("Unité : En milliards d\u2019euros", v["C"])
        self.assertIn("| Taxe anti-dumping | 2 | 3 | 5 | 5 | 5 |", v["C"])


class LigneDeCommande(Corpus):
    """De bout en bout par boussole_2027.py, sur une racine d'essai : la base, le corpus et l'export y sont de vrais fichiers."""

    def setUp(self):
        super().setUp()
        import base_2027 as B
        from test_base_2027 import data, prop
        self.racine, corpus = self.root, self.root / "corpus_programmes"
        corpus.mkdir()
        for nom in ("documents", "texts", "manifest.json"):
            (self.root / nom).rename(corpus / nom)
        texte = json.loads(next((corpus / "texts").iterdir()).read_text(encoding="utf-8"))["segments"][0]["text"]
        mesures = []
        for n, citation in enumerate((PROSE, "Taxe anti-dumping 2 3 5 5 5"), 1):
            d = texte.index(citation)
            mesures.append(prop(n))
            mesures[-1]["source_evidence"] = [{"quote": citation, "page": 1, "content_hash": self.doc["content_hash"], "document_id": "d1", "segment_id": "s00000",
                                               "start": d, "end": d + len(citation), "url": self.doc["url"], "source_url": self.doc["url"],
                                               "position": {"segment_index": 0, "segment_total": 1}}]
        B.ecrire_json(self.root / "in.json", data(*mesures))
        self.assertEqual(self.cli("migrer", "--input", str(self.root / "in.json")), 0)

    def cli(self, *args):
        import sys
        import boussole_2027 as BO
        with mock.patch.object(sys, "argv", ["x", "--racine", str(self.racine), *args]), mock.patch("builtins.print") as p, \
                mock.patch.object(pc, "request_json", side_effect=AssertionError("aucun appel")):
            code = BO.main()
        self.sortie = "\n".join(str(c.args[0]) for c in p.call_args_list if c.args)
        return code

    def lignes(self):
        e = json.loads((self.racine / "donnees" / "donnees_interface_2027.json").read_text(encoding="utf-8"))
        return e, e["proposals"]

    def test_du_plan_a_l_export_et_retour(self):
        rangement, base = self.racine / "corpus_programmes" / "tableaux", self.racine / "donnees" / "base_2027.json"
        reglages = self.racine / "donnees" / "tableaux_2027.json"
        _, avant = self.lignes()
        intacts = {f: f.read_bytes() for f in (self.racine / "corpus_programmes").rglob("*") if f.is_file()} | {base: base.read_bytes()}
        for args in (("plan",), ("migrer",), ("payload", "d1"), ("controle",), ("audit",)):
            self.assertEqual(self.cli("tableaux", *args), 0, args)
            self.assertFalse(rangement.exists(), args)   # a blanc
        self.assertEqual(self.cli("tableaux", "migrer", "--ecrire"), 0)
        self.assertEqual(len(list(rangement.iterdir())), 1)
        self.assertEqual({f: f.read_bytes() for f in intacts}, intacts)
        self.assertEqual(self.cli("etape", "export"), 0)      # reglages absents : rien ne change
        self.assertEqual(self.lignes()[1], avant)
        reglages.write_text(json.dumps({"version": 1, "reglages": {"affichage": True}, "verifications": []}), encoding="utf-8")
        self.assertEqual(self.cli("tableaux", "valider", "d1", "s00000-t1", "--titre", "40 milliards", "--par", "essai"), 0)
        self.assertEqual(self.cli("etape", "export"), 0)
        e, apres = self.lignes()
        self.assertEqual([[(x["r"], x.get("l")) for x in r["tb"]] for r in apres], [[("avant", None)], [("citation", ["L6"])]])
        self.assertEqual([t["titre"] for t in e["tableaux"].values()], ["40 milliards"])
        for a, b in zip(avant, apres):   # seul le passage change
            self.assertEqual({k: v for k, v in a.items() if k not in ("ctx", "original")}, {k: v for k, v in b.items() if k not in ("ctx", "original", "tb")})
        reglages.unlink()
        self.assertEqual(self.cli("etape", "export"), 0)      # eteint : retour exact a l'export d'avant
        self.assertEqual(self.lignes()[1], avant)
        self.assertEqual(json.loads(base.read_text(encoding="utf-8"))["mesures"], json.loads(intacts[base])["mesures"])


if __name__ == "__main__":
    unittest.main()
