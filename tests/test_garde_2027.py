"""Garde des simulations. Tout se passe dans deux dossiers temporaires : « dedans » (permis) et « dehors » (interdit, jamais modifié)."""
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

import garde_2027 as G


def lien(cible: Path, nom: Path) -> None:
    """Jonction sous Windows (sans droit particulier), lien symbolique ailleurs."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(cible), str(nom))
    else:
        nom.symlink_to(cible, target_is_directory=True)


class GardeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        racine = Path(self.tmp.name)
        self.dedans, self.dehors = racine / "dedans", racine / "dehors"
        for d in (self.dedans, self.dehors):
            d.mkdir()
        (self.dehors / "temoin.txt").write_text("intact", encoding="utf-8")

    def tearDown(self):
        self.assertEqual({p.name: p.read_text(encoding="utf-8") for p in self.dehors.iterdir()}, {"temoin.txt": "intact"})
        for p in self.dedans.iterdir():   # une jonction se retire, elle ne se parcourt pas
            if G.canonique(p) != os.path.normcase(os.path.abspath(p)) and p.is_dir():
                os.rmdir(p) if os.name == "nt" else p.unlink()
        self.tmp.cleanup()

    def refuse(self, action, *a, **k):
        with G.Garde(self.dedans) as g, self.assertRaises(G.Interdit):
            action(*a, **k)
        self.assertEqual(len(g.refus), 1)

    def test_ecritures_permises_dans_le_dossier(self):
        d = self.dedans
        with G.Garde(d) as g:
            (d / "sous").mkdir()
            (d / "a.txt").write_text("x", encoding="utf-8")
            shutil.copy2(d / "a.txt", d / "b.txt")
            os.replace(d / "b.txt", d / "sous" / "c.txt")
            with tempfile.NamedTemporaryFile("w", dir=d) as f:   # passe par un descripteur
                f.write("x")
            c = sqlite3.connect(d / "s.sqlite")
            c.execute("CREATE TABLE t(a)")
            c.close()
            (d / "a.txt").unlink()
        self.assertEqual(g.refus, [])

    def test_ecritures_refusees_dehors(self):
        t = self.dehors / "temoin.txt"
        for action in (lambda: t.write_text("x"), t.unlink, lambda: t.rename(self.dedans / "pris"), lambda: os.replace(t, self.dedans / "pris"),
                       lambda: (self.dehors / "d").mkdir(), lambda: os.open(self.dehors / "n", os.O_CREAT | os.O_WRONLY), lambda: os.utime(t),
                       lambda: os.truncate(t, 0), lambda: shutil.rmtree(self.dehors), lambda: os.chmod(t, 0o400)):
            self.refuse(action)

    def test_copie_vers_le_dehors_refusee(self):
        """`shutil.copy2` n'émet sous Windows qu'un événement du système (_winapi.CopyFile2) : la première garde ne le voyait pas."""
        (self.dedans / "a").write_text("x", encoding="utf-8")
        for copie in (shutil.copy2, shutil.copyfile, shutil.copy):
            self.refuse(copie, self.dedans / "a", self.dehors / "a")

    def test_descripteur_herite_refuse(self):
        """Contre-exemple de Dot : `permis(3)` acceptait n'importe quel descripteur déjà ouvert."""
        fd = os.open(self.dehors / "temoin.txt", os.O_RDWR)
        try:
            g = G.Garde(self.dedans)
            self.assertFalse(g.permis(fd))
            self.refuse(os.fdopen, fd, "r+", closefd=False)
            r, w = os.pipe()
            self.assertFalse(g.permis(w))        # ni fichier connu, ni flux standard
            os.close(r), os.close(w)
            self.assertFalse(g.permis(987654))   # descripteur fermé
            self.assertTrue(g.permis(2))
        finally:
            os.close(fd)
        dedans = os.open(self.dedans / "x", os.O_CREAT | os.O_RDWR)
        self.assertTrue(G.Garde(self.dedans).permis(dedans))
        os.close(dedans)

    def test_jonction_et_remontee_refusees(self):
        lien(self.dehors, self.dedans / "porte")
        self.assertFalse(G.Garde(self.dedans).permis(self.dedans / "porte" / "neuf.txt"))
        self.refuse(lambda: (self.dedans / "porte" / "neuf.txt").write_text("x"))
        self.refuse(lambda: (self.dedans / "porte" / "temoin.txt").unlink())
        self.refuse(lambda: (self.dedans / ".." / "dehors" / "neuf.txt").write_text("x"))
        self.refuse(sqlite3.connect, self.dedans / "porte" / "s.sqlite")
        with self.assertRaises(G.Interdit):
            G.sortie_isolee(self.dedans / "porte" / "sortie", self.dedans)

    @unittest.skipUnless(os.name == "nt", "casse sans effet hors de Windows")
    def test_casse_de_windows(self):
        g = G.Garde(Path(str(self.dedans).upper()))
        self.assertTrue(g.permis(str(self.dedans / "Fichier.TXT").lower()))
        self.assertFalse(g.permis(str(self.dehors).upper() + "\\X"))
        self.assertFalse(g.permis(str(self.dedans) + "2\\x"))   # un nom qui commence pareil n'est pas dedans
        self.assertFalse(g.permis("NUL"))

    def test_sortie_isolee(self):
        self.assertTrue(G.sortie_isolee(self.dedans / "a" / "b", self.dedans).is_dir())
        for dehors in (self.dehors, self.dedans / "..", Path(tempfile.gettempdir())):
            with self.assertRaises(G.Interdit):
                G.sortie_isolee(dehors, self.dedans)

    def test_reseau_et_processus_refuses(self):
        """Aucune adresse extérieure : la garde lève avant toute résolution."""
        self.refuse(urllib.request.urlopen, "http://127.0.0.1:9/", timeout=1)
        self.refuse(subprocess.run, [sys.executable, "-c", "pass"])
        self.refuse(os.system, "exit")
        s = socket.socket()
        self.refuse(s.connect, ("127.0.0.1", 9))
        s.close()
        vus = []

        def dans_un_fil():
            try:
                socket.getaddrinfo("localhost", 80)
            except G.Interdit:
                vus.append(1)
        with G.Garde(self.dedans):   # la garde vaut pour tous les fils du processus
            f = threading.Thread(target=dans_un_fil)
            f.start()
            f.join()
        self.assertEqual(vus, [1])

    def test_secrets_et_donnees_reservees_jamais_ouverts(self):
        (self.dedans / ".env").write_text("faux", encoding="utf-8")
        reserve = self.dedans / "Prive_Ne_Pas_Ouvrir"
        reserve.mkdir()
        (reserve / "r.json").write_text("{}", encoding="utf-8")
        self.refuse((self.dedans / ".env").read_text)
        self.refuse((reserve / "r.json").read_text) if os.name == "nt" else None
        lien(reserve, self.dedans / "autre") if os.name == "nt" else None
        self.refuse((self.dedans / "autre" / "r.json").read_text) if os.name == "nt" else None
        (self.dedans / ".env.example").write_text("x", encoding="utf-8")
        with G.Garde(self.dedans):
            (self.dedans / ".env.example").read_text(encoding="utf-8")

    def test_sqlite_dehors_et_uri_refuses(self):
        self.refuse(sqlite3.connect, self.dehors / "s.sqlite")
        self.refuse(sqlite3.connect, f"file:{(self.dedans / 's.sqlite').as_posix()}?mode=rwc", uri=True)

    def test_la_garde_se_leve_a_la_sortie_et_s_emboite(self):
        with G.Garde(self.dedans) as g:
            with G.Garde(self.dehors) as h:
                self.assertIs(G.Garde.active, h)
            self.assertIs(G.Garde.active, g)
        self.assertIsNone(G.Garde.active)

    def test_limite_connue_un_descripteur_deja_ouvert_s_ecrit_encore(self):
        """Dit la limite au lieu de la cacher : `os.write` n'émet aucun événement. Fichier de test seulement."""
        f = self.dedans / "deja_ouvert"
        fd = os.open(f, os.O_CREAT | os.O_WRONLY)
        with G.Garde(self.dehors / "aucun") as g:
            os.write(fd, b"x")
        os.close(fd)
        self.assertEqual((f.read_bytes(), g.refus), (b"x", []))


if __name__ == "__main__":
    unittest.main()
