"""Portage Firefox de la version Store Atlas, sans nouvelle notation ni copie de site.
Usage : python extension_firefox_2027.py --chromium ZIP --sortie DOSSIER
La source Chromium est une archive scellée ; seuls les adaptateurs navigateur sont modifiés.
"""
from __future__ import annotations
import argparse, hashlib, json, re, zipfile
from pathlib import Path
ID = "atlas-des-programmes@atlasdesprogrammes.fr"


def archiver(cible: Path, contenus: dict[str, bytes]) -> None:
    # Même archive déterministe que le générateur Chromium, sans dépendance de construction externe.
    with zipfile.ZipFile(cible, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nom, brut in sorted(contenus.items()):
            z.writestr(zipfile.ZipInfo(nom, (2027, 1, 1, 0, 0, 0)), brut, zipfile.ZIP_DEFLATED)


def ecrire(dossier: Path, contenus: dict[str, bytes]) -> None:
    if dossier.exists() and any(dossier.iterdir()):
        raise ValueError(f"Dossier de sortie non vide, choisir un autre : {dossier}")
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, brut in contenus.items():
        f = dossier / nom
        if not f.resolve().is_relative_to(dossier.resolve()):
            raise ValueError(f"Chemin d'archive invalide : {nom}")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(brut)


def remplacer(s, avant, apres):
    if avant not in s:
        raise ValueError(f"Adaptateur à revoir : {avant[:100]}")
    return s.replace(avant, apres)


def adapter(fichiers: dict[str, bytes]) -> dict[str, bytes]:
    p = dict(fichiers)
    m = json.loads(p["manifest.json"])
    assert m["manifest_version"] == 3 and m["version"] in ("1.2.2", "1.2.3", "1.2.4")
    m.pop("minimum_chrome_version")
    m["permissions"] = [x for x in m["permissions"] if x != "sidePanel"]
    m.pop("side_panel")
    m["sidebar_action"] = {"default_title": "Atlas des programmes", "default_panel": "panneau.html", "default_icon": m["icons"], "open_at_install": False}
    m["background"] = {"scripts": ["adresse.js", "coffre.js", "lot.js", "navigation.js", "fond.js"], "persistent": False}
    # Même domaine déjà présent dans content_scripts. Firefox exige une permission d'origine pour fetch en arrière-plan.
    m["host_permissions"] = ["https://atlasdesprogrammes.fr/*"]
    m["browser_specific_settings"] = {"gecko": {"id": ID, "strict_min_version": "140.0", "data_collection_permissions": {"required": ["none"]}}}
    p["manifest.json"] = json.dumps(m, ensure_ascii=False, indent=1).encode()
    for nom, brut in list(p.items()):
        if nom.endswith(".js") and not nom.startswith("pdfjs/"):
            s = re.sub(r"\bchrome\.", "browser.", brut.decode())
            p[nom] = s.encode()
    s = p["fond.js"].decode()
    s = remplacer(s, 'importScripts("adresse.js", "coffre.js", "lot.js", "navigation.js");', '// Scripts MV3 Firefox chargés dans l’ordre du manifeste.')
    s = remplacer(s, 'browser.sidePanel.setOptions({ enabled: true, path: "panneau.html" }).catch(console.warn);', '// La barre latérale native Firefox est permanente à la fenêtre.')
    s = remplacer(s, 'if (m?.quoi === "panneau") return void browser.sidePanel.open({ windowId: de.tab.windowId }).catch(() => {});', 'if (m?.quoi === "panneau") return void browser.sidebarAction.open().catch(() => {});')
    p["fond.js"] = s.encode()
    s = p["pages.js"].decode()
    s = remplacer(s, 'document.body.append(Activation.desactiver());', 'const panneau = document.createElement("button"); panneau.type = "button"; panneau.textContent = "Ouvrir le panneau Atlas";\n  panneau.addEventListener("click", () => browser.sidebarAction.open().catch(console.warn));\n  document.querySelector("h1").after(panneau); document.body.append(Activation.desactiver());')
    p["pages.js"] = s.encode()
    for nom in ("contenu.js", "porte.js"):
        s = p[nom].decode()
        # Dans Firefox, une action du contenu ne transmet pas nécessairement le geste au background.
        s = remplacer(s, 'const montrerPanneau = () => { if (!canal) browser.runtime.sendMessage({ quoi: "panneau" }).catch(() => {}); };', 'const montrerPanneau = () => { if (!canal) { mots.textContent = "Ouvrir le panneau via l’icône Atlas du navigateur"; languette.title = "Ouvrir le panneau Atlas depuis le menu de l’extension"; browser.runtime.sendMessage({ quoi: "panneau" }).catch(() => {}); } };')
        p[nom] = s.encode()
    # Gecko returns absolute moz-extension:// URLs in getManifest().content_scripts[].js.
    # Match the exact packaged script, not all scripts (PDF interception must not broaden HTML annotation scope).
    s = p["coffre.js"].decode()
    s = remplacer(s, 'c.js.includes("contenu.js")', 'c.js.some(f => f === "contenu.js" || f === browser.runtime.getURL("contenu.js"))')
    p["coffre.js"] = s.encode()
    # Gecko Xray wrappers do not make URLSearchParams.keys() iterable in a content script.
    # Copy names via forEach before deleting, preserving exactly the Chromium matching semantics.
    s = p["navigation.js"].decode()
    s = remplacer(s, 'for (const k of [...params.keys()]) if (suivi.test(k)) params.delete(k);', 'const noms = []; params.forEach((_, k) => noms.push(k)); for (const k of noms) if (suivi.test(k)) params.delete(k);')
    p["navigation.js"] = s.encode()
    # Additional URL scheme is rejected in public JSON just as in Chromium.
    s = p["lot.js"].decode().replace("|about):", "|moz-extension|about):")
    p["lot.js"] = s.encode()
    return p


def main():
    a = argparse.ArgumentParser(description=__doc__); a.add_argument("--chromium",type=Path,required=True); a.add_argument("--sortie",type=Path,required=True); args=a.parse_args()
    with zipfile.ZipFile(args.chromium) as z:
        assert z.testzip() is None
        original={n:z.read(n) for n in z.namelist()}
    p=adapter(original); out=args.sortie; out.mkdir(parents=True,exist_ok=True)
    ecrire(out/"extension",p); xpi=out/f"Atlas-des-programmes-{json.loads(p['manifest.json'])['version']}-Firefox-pilote.xpi";archiver(xpi,p)
    assert p["donnees/lot.json.gz"]==original["donnees/lot.json.gz"]
    print(xpi,hashlib.sha256(xpi.read_bytes()).hexdigest())

if __name__ == "__main__": main()
