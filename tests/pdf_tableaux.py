"""PDF d'essai ecrits a la main (aucune dependance) : textes, traits et fonds places au point pres, comme dans un programme."""
from __future__ import annotations


class Page:
    """Coordonnees depuis le haut a gauche, en points. Le texte est ecrit dans l'ordre des appels : c'est celui que rend pypdf."""

    def __init__(self, largeur: int = 595, hauteur: int = 842):
        self.l, self.h, self.ops = largeur, hauteur, []

    def texte(self, x, y, t, taille=10, gras=False):
        brut = t.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
        self.ops.append(b"BT /%s %g Tf %g %g Td (%s) Tj ET" % (b"F2" if gras else b"F1", taille, x, self.h - y, brut))

    def trait(self, x0, y0, x1, y1):
        self.ops.append(b"0.5 w %g %g m %g %g l S" % (x0, self.h - y0, x1, self.h - y1))

    def fond(self, x0, y0, x1, y1, couleur):
        self.ops.append(b"q %g %g %g rg %g %g %g %g re f Q" % (*couleur, x0, self.h - y1, x1 - x0, y1 - y0))

    def courbe(self, x, y):
        h = self.h - y
        self.ops.append(b"%g %g m %g %g %g %g %g %g c f" % (x, h, x + 2, h + 6, x + 4, h + 6, x + 6, h))

    def grille(self, x, y, largeurs, lignes, *, hauteur=20, gras=(0,), fonds=None, verticaux=True):
        """`lignes` : textes des cases, `None` quand la case prolonge celle de gauche. Rend l'ordonnee du bas."""
        droite = x + sum(largeurs)
        for i, ligne in enumerate(lignes):
            haut = y + i * hauteur
            if fonds and fonds.get(i):
                self.fond(x, haut, droite, haut + hauteur, fonds[i])
        for i, ligne in enumerate(lignes):
            haut, gauche = y + i * hauteur, x
            self.trait(x, haut, droite, haut)
            for j, (t, w) in enumerate(zip(ligne, largeurs)):
                if t is not None:
                    if verticaux:
                        self.trait(gauche, haut, gauche, haut + hauteur)
                    if t:
                        self.texte(gauche + 4, haut + 14, t, 9, i in gras)
                gauche += w
            if verticaux:
                self.trait(droite, haut, droite, haut + hauteur)
        bas = y + len(lignes) * hauteur
        self.trait(x, bas, droite, bas)
        return bas


def pdf(*pages: Page) -> bytes:
    objets = [b"<< /Type /Catalog /Pages 2 0 R >>", b"",
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    enfants = []
    for p in pages:
        contenu = b"\n".join(p.ops)
        objets.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(contenu), contenu))
        objets.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>"
                      % (p.l, p.h, len(objets)))
        enfants.append(len(objets))
    objets[1] = b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(enfants), b" ".join(b"%d 0 R" % n for n in enfants))
    sortie, places = b"%PDF-1.4\n", []
    for n, o in enumerate(objets, 1):
        places.append(len(sortie))
        sortie += b"%d 0 obj\n%s\nendobj\n" % (n, o)
    table = len(sortie)
    sortie += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objets) + 1) + b"".join(b"%010d 00000 n \n" % x for x in places)
    return sortie + b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objets) + 1, table)


ANS = ["2027\u201328", "2028\u201329", "2029\u201330", "2030\u201331", "2031\u201332"]
RECETTES = [["En milliards d\u2019euros", *ANS],
            ["Recettes supplémentaires totales", "20", "32", "40", "40", "40"],
            ["Lutter contre la grande fraude", "10", "14", "20", "20", "20"],
            ["Escroqueries à la TVA", "5", "7", "10", "10", "10"],
            ["Grande fraude fiscale", "5", "7", "10", "10", "10"],
            ["Bénéfice consolidé des multinationales", "6", "10", "10", "10", "10"],
            ["Taxe anti-dumping", "2", "3", "5", "5", "5"],
            ["Taxe sur les données", "2", "5", "5", "5", "5"]]
PROSE = "nous avons pour objectif de récupérer à terme 20 milliards d\u2019euros par an sur les 40 à 60 milliards perdus"
VERT, PALE = (0, .44, .21), (.88, .97, .92)


def page_recettes(lignes=None, prose=True, titre_dessine=True) -> Page:
    """La page du cas signale : un titre dessine, un tableau a sous-lignes, puis la phrase citee."""
    p = Page()
    if titre_dessine:
        for k in range(12):
            p.courbe(60 + 9 * k, 60)
    p.texte(40, 92, "GARANTIR LES RESSOURCES DE L\u2019ÉTAT", 14, True)
    bas = p.grille(40, 104, [215, 58, 58, 58, 58, 58], lignes or RECETTES, gras=(0, 1), fonds={0: VERT, 1: VERT, 2: PALE, 5: PALE, 6: PALE, 7: PALE})
    if prose:
        p.texte(40, bas + 24, "Les recettes proviennent principalement de : La lutte contre la fraude :")
        p.texte(40, bas + 38, PROSE + ".")
        p.texte(40, bas + 52, "La taxe sur les données rapportera 1 milliard dès 2027 et 5 milliards à terme.")
    return p
