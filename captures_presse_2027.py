"""Refait les visuels et la vidéo de l'espace presse à partir du site en fonctionnement.

  python captures_presse_2027.py visuels           # images HD, aperçus de la page et image de partage
  python captures_presse_2027.py video             # démonstration enregistrée (une minute et demie, plus l'encodage)
  python captures_presse_2027.py tout
  Options : --recherche-de DOSSIER (index de la recherche par le sens, pour montrer « Sens » comme en ligne ; jamais utilisée)
            --chromium CHEMIN (sinon PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH, sinon celui de Playwright)

La vidéo est une vraie prise : le script démarre le serveur du site sur ce PC avec l'export du dossier, ouvre la page dans un
Chromium sans fenêtre et s'en sert avec la souris et le clavier du navigateur. Les images viennent du navigateur, avec leur
heure ; rien n'est rejoué ni accéléré. Le navigateur sans fenêtre ne dessine pas de pointeur : une flèche suit, dans la page,
les mouvements de souris que la page reçoit réellement. Les légendes sont dans un bandeau ajouté sous la page, jamais dessus.

Rien d'autre que cette page n'est filmé (ni bureau, ni micro). Mesure d'audience fermée, aucun envoi, aucune adresse hors de ce
PC : toute autre requête est refusée et fait échouer la prise. Besoins : Playwright et un Chromium, ffmpeg dans le PATH."""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DOSSIER = RACINE / "visuels-presse"
FICHE = DOSSIER / "captures.json"
EXPORT = RACINE / "donnees/donnees_interface_2027.json"

# ---------- Ce qui est montré ----------
# Sujet : l'un de ceux dont les réponses se partagent le plus également entre candidats (4, 2 et 4). Fiches : une par colonne de réponse,
# regardées de la même façon. Comparaison : les trois mêmes candidats et deux autres, de familles politiques différentes.
SUJET, SUJET_NOM = "temps-de-travail", "Temps de travail"
FICHES = ("m-melenchon-0844", "m-le-pen-0130", "m-lisnard-0067")
RELIEES = (("m-attal-0055", "Trait plein : une réponse de même catégorie"),
           ("m-melenchon-0844", "Trait barré : une réponse de catégorie opposée"))
COMPARES = ("Attal", "Glucksmann", "Le Pen", "Lisnard", "Mélenchon")
VUES = {  # nom du fichier -> adresse de la vue
    "constellation": "",
    "sujet": f"?x=eco&y=culturel&sujet={SUJET}&affichage=sujet",
    "rangees": f"?x=eco&y=culturel&sujet={SUJET}&affichage=rangees",
    "rapprochements": f"?proposition={FICHES[2]}&x=eco&y=culturel&sujet={SUJET}&affichage=carte",
}

# ---------- Format de la vidéo ----------
LARGEUR, HAUTEUR, ECHELLE, IPS = 1920, 1080, 1.5, 60
BANDEAU = 84                                             # légendes, sous la page
PAGE_L, PAGE_H = round(LARGEUR / ECHELLE), round((HAUTEUR - BANDEAU) / ECHELLE)   # 1280 x 664 : texte lisible sur un téléphone
FONDU = .3

POINTEUR = """(() => {
  const poser = () => {
    const hote = document.createElement("div"), ombre = hote.attachShadow({ mode: "closed" });
    hote.setAttribute("aria-hidden", "true");
    hote.style.cssText = "position:fixed;left:0;top:0;width:0;height:0;z-index:2147483647;pointer-events:none;will-change:transform;transform:translate(-60px,-60px)";
    ombre.innerHTML = '<svg width="26" height="30" viewBox="0 0 26 30" style="position:absolute;left:-3px;top:-2px;transform-origin:3px 2px;transition:transform .09s;filter:drop-shadow(0 1px 2px rgb(0 0 0/.35))"><path d="M3 2v20.5l5.1-4.7 3.4 8 3.7-1.6-3.4-7.8h7z" fill="#1d1b17" stroke="#fff" stroke-width="1.7" stroke-linejoin="round"/></svg>';
    document.documentElement.append(hote);
    const dessin = ombre.firstChild;
    addEventListener("mousemove", e => { hote.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; }, true);
    addEventListener("mousedown", () => { dessin.style.transform = "scale(.82)"; }, true);
    addEventListener("mouseup", () => { dessin.style.transform = ""; }, true);
  };
  document.documentElement ? poser() : addEventListener("DOMContentLoaded", poser, { once: true });
})()"""


def port_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextmanager
def site(recherche_de: str | None):
    """Le serveur du site, sans mesure d'audience, avec l'export de ce dossier."""
    port = port_libre()
    commande = [sys.executable, "-X", "utf8", "-B", "serveur_constellation_2027.py", "--port", str(port)]
    if recherche_de:
        commande += ["--recherche-de", recherche_de]
    serveur = subprocess.Popen(commande, cwd=RACINE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    adresse = f"http://127.0.0.1:{port}/"
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(adresse, timeout=2).close()
                break
            except OSError:
                if serveur.poll() is not None:
                    raise SystemExit("Le serveur du site ne démarre pas : python serveur_constellation_2027.py")
                time.sleep(.25)
        yield adresse
    finally:
        serveur.terminate()
        serveur.wait(10)


def surveiller(contexte, adresse: str) -> list[str]:
    """Refuse et note toute requête vers un autre hôte et tout envoi."""
    refus: list[str] = []

    def filtrer(route):
        r = route.request
        if r.method == "GET" and r.url.startswith((adresse, "data:", "blob:")):
            return route.continue_()
        refus.append(f"{r.method} {r.url[:120]}")
        return route.abort()

    contexte.route("**/*", filtrer)
    contexte.add_init_script("localStorage.setItem('constellation-accueil-vu', '1')")
    return refus


def chromium(pw, chemin: str | None, *options: str):
    return pw.chromium.launch(executable_path=chemin or os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH") or None, args=list(options))


def ffmpeg(*options: str, **kw):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *options], check=True, **kw)


def noter(**valeurs) -> None:
    """Date des captures et corpus montré, repris par la page presse (les images ne changent pas quand le corpus change)."""
    fiche = json.loads(FICHE.read_text(encoding="utf-8")) if FICHE.is_file() else {}
    fiche.update(captures_le=date.today().isoformat(), corpus=json.loads(EXPORT.read_bytes())["meta"]["genere_le"], **valeurs)
    FICHE.write_text(json.dumps(fiche, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


# ---------- Images ----------
def visuels(pw, adresse: str, chemin: str | None) -> None:
    navigateur = chromium(pw, chemin)
    try:
        # 2 880 x 1 800 pixels ; les rapprochements dans une page plus petite, pour que les traits occupent l'image. Partage : 1200 x 630.
        formats = {"rapprochements": (1280, 800, 2.25), "partage": (1280, 672, .9375)}
        for nom, vue in (*VUES.items(), ("partage", "")):
            largeur, hauteur, echelle = formats.get(nom, (1440, 900, 2))
            contexte = navigateur.new_context(viewport={"width": largeur, "height": hauteur}, device_scale_factor=echelle,
                                              locale="fr-FR", color_scheme="light")
            refus = surveiller(contexte, adresse)
            page = contexte.new_page()
            page.goto(adresse + vue, wait_until="networkidle")
            page.wait_for_timeout(1800)
            if nom == "rapprochements":
                page.keyboard.press("v")                 # recadre sur la proposition et celles qui lui sont reliées
                page.wait_for_timeout(1800)
            if refus:
                raise SystemExit("Requête inattendue : " + ", ".join(refus))
            if nom == "partage":
                page.screenshot(path=DOSSIER / "partage.jpg", type="jpeg", quality=88)
            else:
                page.screenshot(path=DOSSIER / f"{nom}.png")
                ffmpeg("-i", str(DOSSIER / f"{nom}.png"), "-vf", "scale=1280:-1:flags=lanczos", "-c:v", "libwebp", "-quality", "84",
                       str(DOSSIER / f"{nom}-apercu.webp"))
            contexte.close()
            print("Image :", nom)
    finally:
        navigateur.close()
    noter()


# ---------- Vidéo ----------
class Prise:
    """La page filmée, la main qui s'en sert et les légendes, sur la même horloge."""

    def __init__(self, page, session, dossier: Path):
        self.page, self.session, self.dossier = page, session, dossier
        self.images: list[tuple[float, Path]] = []
        self.legendes: list[tuple[float, str]] = []
        self.x, self.y = 900.0, 560.0
        session.on("Page.screencastFrame", self._image)

    def _image(self, e: dict) -> None:
        fichier = self.dossier / f"{len(self.images):06}.jpg"
        fichier.write_bytes(base64.b64decode(e["data"]))
        self.images.append((e["metadata"]["timestamp"], fichier))
        self.session.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})

    def tourner(self) -> None:
        self.page.mouse.move(self.x, self.y)
        self.session.send("Page.startScreencast", {"format": "jpeg", "quality": 95, "everyNthFrame": 1,
                                                   "maxWidth": 2 * LARGEUR, "maxHeight": 2 * HAUTEUR})
        self.debut = time.time()

    def couper(self) -> None:
        self.fin = time.time()
        self.session.send("Page.stopScreencast")

    def attendre(self, secondes: float) -> None:
        self.page.wait_for_timeout(secondes * 1000)

    def legende(self, texte: str) -> None:
        self.legendes.append((time.time(), texte))

    def aller(self, x: float, y: float, duree: float | None = None) -> None:
        """Un geste : départ et arrivée en douceur, trajet légèrement courbe."""
        x0, y0, longueur = self.x, self.y, math.hypot(x - self.x, y - self.y) or 1
        duree = duree or min(1.15, .4 + longueur / 1000)
        nx, ny, t0 = -(y - y0) / longueur, (x - x0) / longueur, time.perf_counter()
        while True:
            u = min(1, (time.perf_counter() - t0) / duree)
            k, courbe = u * u * u * (u * (6 * u - 15) + 10), math.sin(math.pi * u) * longueur * .05
            self.page.mouse.move(x0 + (x - x0) * k + nx * courbe, y0 + (y - y0) * k + ny * courbe)
            if u >= 1:
                break
            self.page.wait_for_timeout(5)
        self.x, self.y = x, y

    def viser(self, cible, dx: float = 0, dy: float = 0) -> None:
        boite = cible.bounding_box()
        if not boite:
            raise SystemExit(f"Introuvable à l'écran : {cible}")
        x, y = boite["x"] + boite["width"] / 2 + dx, boite["y"] + boite["height"] / 2 + dy
        if not (0 < x < PAGE_L and 0 < y < PAGE_H):
            raise SystemExit(f"Hors de l'écran ({x:.0f}, {y:.0f}) : {cible}")
        self.aller(x, y)

    def presser(self) -> None:
        self.attendre(.18)
        self.page.mouse.down()
        self.attendre(.09)
        self.page.mouse.up()

    def cliquer(self, cible, dx: float = 0, dy: float = 0) -> None:
        self.viser(cible, dx, dy)
        self.presser()

    def rouler(self, distance: float, duree: float) -> None:
        """La molette, par petits crans : le texte reste lisible en défilant."""
        fait, t0 = 0.0, time.perf_counter()
        while fait < abs(distance):
            u = min(1, (time.perf_counter() - t0) / duree)
            cran = abs(distance) * (u * u * (3 - 2 * u)) - fait
            if cran >= 1 or u >= 1:
                self.page.mouse.wheel(0, math.copysign(cran, distance))
                fait = abs(distance) if u >= 1 else fait + cran
            self.page.wait_for_timeout(12)


def scenario(p: Prise) -> None:
    page = p.page
    affichage = lambda nom: page.locator("#niveauChoix button", has_text=nom)
    proposition = lambda uid: page.locator(f"#reponsesView [data-item='p:{uid}'], #reponsesView [data-id='{uid}']").first

    # 1. La carte
    p.legende("Chaque étoile est un candidat, placé d’après ses propositions")
    p.attendre(2.6)
    p.viser(page.locator("#chart .centre[data-c='retailleau']").first)
    p.legende("Autour de lui, les thèmes de son programme")
    p.attendre(2.8)
    p.aller(872, 300, .7)                               # contourner la marge du bas, qui s'ouvre au passage du pointeur
    p.aller(872, 632, .7)
    p.legende("Les deux axes sont au choix")
    p.cliquer(page.locator("#chart").get_by_text("Économie", exact=True).last)
    p.attendre(1.1)
    p.cliquer(page.get_by_role("button", name="Environnement").first)
    p.attendre(.4)
    p.aller(890, 480, .7)
    p.attendre(2.2)

    # 2. Un sujet
    p.legende("On peut aussi partir d’un sujet précis")
    p.cliquer(affichage("Sujet"))
    p.attendre(1)
    p.cliquer(page.get_by_placeholder("Filtrer les sujets"), dx=-90)
    p.attendre(.2)
    page.keyboard.type("travail", delay=100)
    p.attendre(.8)
    p.cliquer(page.locator(f"#reponsesView [data-sujet='{SUJET}']").first)
    p.legende("Les propositions sont rangées par réponse. Ce classement est automatique")
    p.attendre(.9)
    p.aller(442, 560, .9)
    p.attendre(3.2)

    # 3. Une fiche par colonne, regardée de la même façon : la fiche, l'extrait, la source
    p.legende("Chaque fiche montre l’extrait du document et sa source")
    for n, uid in enumerate(FICHES):
        p.cliquer(proposition(uid))
        p.attendre(1.4)
        p.viser(page.locator("#detailCorps blockquote").first, dy=-10)
        lien = page.locator("#detailCorps a[href^='http']").first
        bas = lien.bounding_box()
        if bas and bas["y"] + bas["height"] > PAGE_H - 60:      # amener la source à l'écran
            p.rouler(bas["y"] + bas["height"] - PAGE_H + 90, 1.2)
        p.attendre(1.3)
        p.viser(lien, dx=-30)
        p.attendre(1.2)
        if n == 0:
            p.legende("Une fiche par colonne de réponse, lue de la même façon")

    # 4. Les traits de la carte
    p.legende("Sur la carte, des traits relient cette proposition aux autres réponses")
    p.cliquer(affichage("Carte"))
    p.attendre(.8)
    p.aller(625, 236, .8)                               # près de la légende des traits, dans la page
    p.presser()                                         # clic sur le fond de l'en-tête : rien à ouvrir, le clavier quitte le bouton
    page.keyboard.press("v")                            # « voir l'ensemble » : recadre sur les propositions reliées
    p.attendre(1.9)
    for uid, texte in RELIEES:
        p.legende(texte)
        p.viser(page.locator(f"#chart .sj-point[data-id='{uid}']").first)
        p.attendre(2.4)

    # 5. Les rangées
    p.aller(872, 300, .7)
    p.legende("Les rangées comparent les candidats choisis sur un même axe")
    p.cliquer(affichage("Rangées"))
    p.attendre(.8)
    p.cliquer(page.get_by_role("button", name="Fermer la fiche").first)
    p.attendre(1)
    for nom in COMPARES:
        p.cliquer(page.locator("#detail button").filter(has_text=nom).first)
        p.attendre(.15)
    p.aller(872, 645, .7)
    p.attendre(2.6)

    # 6. Retour à la carte
    p.legende("Les cinq mêmes candidats sur la carte, tous thèmes réunis")
    p.cliquer(affichage("Carte"))
    p.attendre(.5)
    p.cliquer(page.get_by_role("button", name="Vue d’ensemble").first)
    p.attendre(2.2)
    p.cliquer(page.get_by_text("Tout afficher", exact=True).locator("visible=true").first)
    p.legende("Analyse automatique, partiellement relue : vérifier la source avant de citer")
    p.aller(872, 300, .9)
    p.attendre(4)


def bandeaux(pw, chemin: str | None, textes: list[str], dossier: Path) -> tuple[Path, list[Path]]:
    """Le bandeau et ses légendes, dessinés avec les polices et les couleurs du site."""
    polices = (RACINE / "web/constellation/polices.css").read_text(encoding="utf-8")
    navigateur = chromium(pw, chemin)
    try:
        page = navigateur.new_page(viewport={"width": LARGEUR, "height": BANDEAU})
        page.set_content(f"""<style>{polices}
          *{{margin:0;box-sizing:border-box}} body{{height:{BANDEAU}px;display:flex;align-items:center;justify-content:space-between;
          padding:0 52px;color:#fbf9f3;font:600 37px/1 Spectral,Georgia,serif}} .fond{{background:#1d1b17}}
          small{{font:400 25px/1 "Segoe UI",sans-serif;color:#c5bdae}}</style><p></p><small></small>""")
        page.evaluate("document.fonts.ready")
        sorties = []
        for n, texte in enumerate(["", *textes]):
            page.evaluate("""([t, site]) => { document.querySelector("p").textContent = t; document.querySelector("small").textContent = site;
                document.body.className = site ? "fond" : ""; }""", [texte, "" if n else "atlasdesprogrammes.fr"])
            if page.evaluate("document.querySelector('p').getBoundingClientRect().right") > LARGEUR - 380:
                raise SystemExit("Légende trop longue : " + texte)
            page.wait_for_timeout(60)
            sorties.append(dossier / f"legende-{n:02}.png")
            page.screenshot(path=sorties[-1], omit_background=True)
        return sorties[0], sorties[1:]
    finally:
        navigateur.close()


def monter(prise: Prise, fond: Path, legendes: list[Path], sortie: Path, brouillon: bool) -> float:
    """Une image par 1/60 s : la dernière que le navigateur avait affichée à cet instant. Ni coupe, ni ralenti, ni accéléré."""
    duree = prise.fin - prise.debut
    entrees = ["-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(IPS), "-i", "-", "-loop", "1", "-framerate", str(IPS), "-i", str(fond)]
    # le bandeau se monte seul (84 lignes à calculer, pas 1080), puis se colle sous la page
    filtres = [f"[0:v]crop={LARGEUR}:{HAUTEUR - BANDEAU}:0:0,scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,"
               "format=yuv420p,setsar=1[page]", "[1:v]format=rgb24[b0]"]
    instants = [max(0, t - prise.debut) for t, _ in prise.legendes] + [duree]
    for n, image in enumerate(legendes):
        d = instants[n + 1] - instants[n]
        entrees += ["-loop", "1", "-framerate", str(IPS), "-t", f"{d:.3f}", "-i", str(image)]
        filtres += [f"[{n + 2}:v]format=rgba,fade=in:st=0:d={FONDU}:alpha=1,fade=out:st={d - FONDU:.3f}:d={FONDU}:alpha=1,"
                    f"setpts=PTS+{instants[n]:.3f}/TB[l{n}]", f"[b{n}][l{n}]overlay=0:0:eof_action=pass:format=rgb[b{n + 1}]"]
    filtres.append(f"[b{len(legendes)}]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[bas];[page][bas]vstack=shortest=1[s]")
    tube = subprocess.Popen(["ffmpeg", "-v", "error", "-y", *entrees, "-filter_complex", ";".join(filtres), "-map", "[s]", "-an",
                             "-c:v", "libx264", "-preset", "ultrafast" if brouillon else "slow", "-crf", "21", "-maxrate", "5M", "-bufsize", "10M", "-profile:v", "high",
                             "-level", "4.2", "-g", str(IPS * 2), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                             "-color_range", "tv", "-movflags", "+faststart", "-map_metadata", "-1",
                             "-metadata", "title=Atlas des programmes, démonstration", str(sortie)], stdin=subprocess.PIPE)
    n, lu, octets = 0, -1, b""
    for k in range(int(duree * IPS)):
        while n + 1 < len(prise.images) and prise.images[n + 1][0] <= prise.debut + k / IPS:
            n += 1
        if n != lu:
            octets, lu = prise.images[n][1].read_bytes(), n
        tube.stdin.write(octets)
    tube.stdin.close()
    if tube.wait():
        raise SystemExit("Encodage impossible.")
    return duree


def video(pw, adresse: str, chemin: str | None, garder: Path | None, brouillon: Path | None) -> None:
    dossier = Path(tempfile.mkdtemp(prefix="atlas-prise-"))
    navigateur = chromium(pw, chemin, f"--force-device-scale-factor={ECHELLE}", f"--window-size={PAGE_L + 16},{PAGE_H + 95}",
                          "--hide-scrollbars", "--use-angle=d3d11" if os.name == "nt" else "--use-angle=default")
    try:
        contexte = navigateur.new_context(no_viewport=True, locale="fr-FR", color_scheme="light")
        refus = surveiller(contexte, adresse)
        contexte.add_init_script(POINTEUR)
        page = contexte.new_page()
        page.set_default_timeout(5000)
        erreurs: list[str] = []
        page.on("pageerror", lambda e: erreurs.append(str(e)))
        session = contexte.new_cdp_session(page)
        fenetre = session.send("Browser.getWindowForTarget")
        for _ in range(4):                               # la fenêtre a des bords : viser la taille utile de la page
            l, h = page.evaluate("[innerWidth, innerHeight]")
            if l == PAGE_L and 0 <= h - PAGE_H <= 1:     # une ligne de trop (arrondi de l'échelle) : rognée au montage
                break
            b = session.send("Browser.getWindowForTarget")["bounds"]
            session.send("Browser.setWindowBounds", {"windowId": fenetre["windowId"],
                                                     "bounds": {"width": b["width"] + PAGE_L - l, "height": b["height"] + PAGE_H - h}})
            page.wait_for_timeout(200)
        else:
            raise SystemExit(f"Page de {l} x {h} au lieu de {PAGE_L} x {PAGE_H}")
        page.goto(adresse, wait_until="networkidle")
        page.wait_for_timeout(1500)
        prise = Prise(page, session, dossier)
        prise.tourner()
        try:
            scenario(prise)
        except BaseException:
            page.screenshot(path=dossier / "echec.png")
            print("Prise interrompue, dernière image :", dossier / "echec.png")
            raise
        prise.couper()
        if refus or erreurs:
            raise SystemExit("Prise refusée : " + " ; ".join([*refus, *erreurs]))
    finally:
        navigateur.close()
    taille = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(prise.images[0][1])],
                            check=True, capture_output=True, text=True).stdout.strip()
    if tuple(map(int, taille.split(",")))[0] != LARGEUR or int(taille.split(",")[1]) < HAUTEUR - BANDEAU:
        raise SystemExit(f"Images de {taille} : la prise n'est pas en {LARGEUR} pixels de large")
    ecarts = sorted(b[0] - a[0] for a, b in zip(prise.images, prise.images[1:]))
    mobiles = [e for e in ecarts if e < .1]
    print(f"{len(prise.images)} images du navigateur, écart médian en mouvement {1000 * mobiles[len(mobiles) // 2]:.0f} ms, "
          f"9 sur 10 sous {1000 * mobiles[len(mobiles) * 9 // 10]:.0f} ms")
    fond, images = bandeaux(pw, chemin, [t for _, t in prise.legendes], dossier)
    sortie = brouillon or DOSSIER / "atlas.mp4"
    debut = time.time()
    duree = monter(prise, fond, images, sortie, bool(brouillon))
    print(f"Encodage : {time.time() - debut:.0f} s")
    if brouillon:
        for t, texte in prise.legendes:
            print(f"  {t - prise.debut:5.1f}  {texte}")
    if not brouillon:
        publier_video(prise, sortie, duree)
    if garder:
        shutil.copytree(dossier, garder, dirs_exist_ok=True)
    shutil.rmtree(dossier)
    print(f"Vidéo : {duree:.0f} s, {sortie.stat().st_size / 1e6:.1f} Mo")


def publier_video(prise: Prise, sortie: Path, duree: float) -> None:
    noter(video={"secondes": round(duree), "legendes": [[round(max(0, t - prise.debut), 1), x] for t, x in prise.legendes]})
    # image d'attente : la vue « Sujet », prise dans la vidéo elle-même
    instant = next(t for t, x in prise.legendes if x.startswith("Les propositions")) - prise.debut + 3.5
    ffmpeg("-ss", f"{instant:.2f}", "-i", str(sortie), "-frames:v", "1", "-q:v", "3", str(DOSSIER / "atlas-attente.jpg"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("quoi", choices=("visuels", "video", "tout"))
    parser.add_argument("--recherche-de", metavar="DOSSIER")
    parser.add_argument("--chromium", metavar="CHEMIN")
    parser.add_argument("--garder", type=Path, metavar="DOSSIER", help="Garde les images d'origine de la prise")
    parser.add_argument("--brouillon", type=Path, metavar="FICHIER", help="Vidéo d'essai, encodée vite et ailleurs que dans visuels-presse/")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright
    DOSSIER.mkdir(exist_ok=True)
    with site(args.recherche_de) as adresse, sync_playwright() as pw:
        if args.quoi != "video":
            visuels(pw, adresse, args.chromium)
        if args.quoi != "visuels":
            video(pw, adresse, args.chromium, args.garder, args.brouillon)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
