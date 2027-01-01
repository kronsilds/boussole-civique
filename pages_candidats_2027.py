"""Pages fixes par candidat de la constellation, construites depuis l'export, lisibles sans script et par les moteurs.

    /candidats/                  liste des candidats
    /candidats/<id>              un candidat : documents lus, propositions les plus importantes par theme
    /candidats/<id>/<theme>      toutes ses propositions sur un theme
    /themes/                     liste des themes
    /themes/<theme>              un theme chez tous les candidats (citations, ordre alphabetique)
    /themes/<theme>/<sous-theme> un sujet precis chez tous les candidats (seulement avec assez de candidats et de propositions)

Le serveur les fabrique en memoire a chaque nouvel export ; le paquet les inscrit dans le plan du site. Bibliotheque standard
seulement (le module part sur le VPS). Aucune position sur les axes n'est recalculee ici : la carte reste la seule a le faire.
"""
from __future__ import annotations

from functools import cached_property
import html
import json
import math
import re
import unicodedata

RACINE = "/candidats/"
THEMES = "/themes/"
PAR_CANDIDAT = 3  # propositions montrees par candidat sur la page d'un theme
PAR_THEME = 5  # propositions montrees par theme sur la page d'un candidat
SCRIPT_SUJET = "/web/constellation/pages_sujet.js"
# Sites ou agit l'extension de navigateur (extension_2027.py), sans « www. ». Ici parce que sa page de confidentialite les nomme tous.
CONFIDENTIALITE = "/extension/confidentialite"
SITES_EXTENSION = ("attalpresident.fr", "budget2027.fr", "debout-la-france.fr", "edouardphilippe.fr", "horizonsleparti.fr", "lafrancehumaniste.fr", "lcp.fr",
                   "les-ecologistes-mei.org", "lutte-ouvriere.org", "melenchon2027.fr", "nouspresident.fr", "parti-animaliste.fr", "parti-renaissance.fr",
                   "rassemblementnational.fr", "republicains.fr", "revolutionpermanente.fr", "ruches.org", "unenouvelleenergie.fr", "upr.fr")
# Sites qui publient les programmes en PDF que l'extension sait lire, sans « www. ».
HOTES_PDF = ("assets.ericzemmour.fr", "assets.nationbuilder.com", "back.deputes-rn.fr", "doc.parti.re", "dupontaignan.fr", "glucks2027.fr", "lesecologistes.fr",
             "les-patriotes.fr", "lutte-ouvriere.org", "melenchon2027.fr", "nouspresident.fr", "nouvelle-energie-media-prod.s3.fr-par.scw.cloud", "place-publique.eu",
             "rassemblementnational.fr", "republicains.fr", "solutiondemocratique.fr", "static1.squarespace.com", "unenouvelleenergie.fr")
# Rapprochement des reponses a la question d'un sujet (export : `q` et `rp`), avec les regles de web/constellation/reponses.js.
RELATIONS = (("meme", "=", "Même catégorie de réponse"), ("oppose", "≠", "Catégorie de réponse opposée"),
             ("categorie", "≈", "Même catégorie descriptive"), ("autre", "·", "Autre catégorie"))  # mêmes mots que reponses.js
BADGES = {"non_relue": "Analyse par IA", "en_revision": "en révision", "non_reprise": "non reprise dans la dernière lecture"}
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")

# Habillage « encre et papier » de la constellation : l'interface n'a pas de couleur a elle, seules les donnees (les
# candidats : etoile, filet des citations, barres) en ont. L'ancrage en haut est fait en CSS (sticky).
# Couleurs et bandeau servent aussi a la page d'un programme annote (programmes_site_2027.py), qui prend le reste a la carte.
COULEURS = """
:root{color-scheme:light;--fond:#f2eee4;--carte:#fbf9f3;--creux:#ebe6d9;--encre:#1d1b17;--texte:#4f4b43;--gris:#6f6a5f;--trait:#d6cebd;
--ombre:0 6px 20px rgb(40 30 10/.08);--titre:"Spectral",Georgia,serif;--haut:54px;--logo-bleu:#2a4fc4;--logo-rouge:#dc3540;--logo-contour:#55544f}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){color-scheme:dark;--fond:#161412;--carte:#1e1b18;--creux:#29251f;--encre:#efe9dd;--texte:#c5bdae;
--gris:#978f81;--trait:#3a352d;--ombre:0 8px 24px rgb(0 0 0/.3);--logo-bleu:#6f8ff0;--logo-rouge:#f06470;--logo-contour:#978f81}}
:root[data-theme=dark]{color-scheme:dark;--fond:#161412;--carte:#1e1b18;--creux:#29251f;--encre:#efe9dd;--texte:#c5bdae;
--gris:#978f81;--trait:#3a352d;--ombre:0 8px 24px rgb(0 0 0/.3);--logo-bleu:#6f8ff0;--logo-rouge:#f06470;--logo-contour:#978f81}
"""
BANDEAU = """/* Bandeau du site, le même que sur la carte : logo et titre, menu des pages, bouton clair ou sombre au bout. */
.site{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px 16px;padding:12px clamp(12px,1.8vw,28px)}
.site-titre{display:flex;align-items:center;gap:10px;min-width:0;text-decoration:none;font:600 clamp(22px,1.85vw,27px)/1.2 var(--titre);letter-spacing:-.01em}
.logo{flex:none;overflow:visible}.logo-trait{fill:none;stroke:var(--gris);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.logo-bleu{fill:var(--logo-bleu)}.logo-rouge{fill:var(--logo-rouge)}.logo-blanc{fill:#fff;stroke:var(--logo-contour);stroke-width:1.3;stroke-linejoin:round}
.site-nav{display:flex;align-items:center;gap:2px;font-size:13px}
.site-nav a{padding:6px clamp(5px,.6vw,11px);border-radius:9px;color:var(--texte);text-decoration:none;white-space:nowrap}
.site-nav a:hover{background:var(--creux);color:var(--encre)}.site-nav a[aria-current]{background:var(--creux);color:var(--encre)}
button.theme-btn{display:inline-flex;align-items:center;justify-content:center;flex:none;width:32px;height:30px;margin-left:4px;padding:0;font:inherit;
color:var(--texte);background:transparent;border:0;border-radius:9px;cursor:pointer}button.theme-btn:hover{background:var(--creux);color:var(--encre)}
button.theme-btn:focus-visible{outline:2px solid var(--encre);outline-offset:2px}
@media (max-width:1000px){.site{flex-direction:column;align-items:flex-start;padding-bottom:6px}
.site-nav{flex-wrap:wrap;width:100%}.site-nav button.theme-btn{margin-left:auto}}
.nav-plus{display:none}
@media (max-width:760px){
.site-nav{font-size:12.5px}.site-nav a{padding-inline:clamp(4px,1.5vw,9px)}
.nav-plus{display:inline-flex;align-items:center;font:inherit;color:inherit;padding:5px 7px;background:transparent;border:0;min-height:34px}
.nav-plus[aria-expanded=false]~a{display:none}.nav-plus~a{order:2}}
@media(max-width:370px){.site-nav>a:first-child{font-size:0}.site-nav>a:first-child::before{content:"Atlas";font-size:12px}}
@media (max-width:760px){.site-titre{font-size:clamp(18px,4.9vw,22px)}.logo{width:30px}}
"""
STYLE = COULEURS + """*{box-sizing:border-box}html{scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--fond);color:var(--encre);font:16px/1.6 "Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,sans-serif}
.coul{--cc:var(--c,#8a8376)}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .coul{--cc:var(--cs,var(--c,#8a8376))}}
:root[data-theme=dark] .coul{--cc:var(--cs,var(--c,#8a8376))}
main,.cadre{max-width:820px;margin:0 auto;padding:0 18px}main{padding-bottom:48px}
a{color:inherit;text-underline-offset:3px;text-decoration-color:var(--trait)}a:hover{text-decoration-color:currentColor}
a:focus-visible,summary:focus-visible{outline:2px solid var(--encre);outline-offset:2px;border-radius:4px}
b,strong,th,h4,h5{font-weight:560}h1,h2,h3{font-family:var(--titre);font-weight:600;line-height:1.25;text-wrap:balance}
.muted{color:var(--gris);font-size:14px}
.etoile{width:1em;height:1em;flex:none;fill:var(--cc);vertical-align:-.12em}
.pi{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.haut{position:sticky;top:0;z-index:5;height:var(--haut);background:var(--carte);border-bottom:1px solid var(--trait)}
.haut .cadre{display:flex;align-items:center;gap:12px;height:100%}
.haut a{font-size:14px;text-decoration:none;white-space:nowrap}
.fil{flex:1;min-width:0;display:flex;align-items:center;gap:8px;margin:0;padding:0;list-style:none;white-space:nowrap;font-size:14px;color:var(--gris)}
.fil li{display:flex;align-items:center;gap:8px;min-width:0}.fil li>*{min-width:0;overflow:hidden;text-overflow:ellipsis}
.fil li+li::before{content:"›"}.haut .fil a{text-decoration:underline}.fil [aria-current]{color:var(--encre);font-weight:520}.fil .etoile{margin-right:4px}
.bouton{border:1px solid var(--trait);border-radius:999px;padding:3px 13px}.bouton:hover{background:var(--creux)}
""" + BANDEAU + """.tete{padding:20px 0 4px;text-align:center}.tete h1{font-size:clamp(26px,4vw,36px);margin:6px 0 0}
.tete>.etoile,.tete>.pi{font-size:52px}.tete>.pi{width:44px;height:44px}.tete p{margin:4px 0;color:var(--texte)}
.chiffres{display:flex;justify-content:center;flex-wrap:wrap;gap:8px 34px;margin:18px 0 4px;padding:0;list-style:none}
.chiffres b{display:block;font:600 28px/1.1 var(--titre)}.chiffres span{font-size:13px;color:var(--gris)}
.retrait{border:1px solid var(--trait);border-radius:12px;padding:8px 14px;background:var(--creux);font-size:14px}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:22px 0;padding:0;list-style:none;scroll-margin-top:70px}
.grille a{display:grid;grid-template-columns:20px 1fr auto;gap:6px 10px;align-items:center;height:100%;padding:11px 14px;background:var(--carte);
border:1px solid var(--trait);border-radius:12px;text-decoration:none;font-size:14px;line-height:1.35;transition:box-shadow .15s,transform .15s}
.grille a:hover{box-shadow:var(--ombre);transform:translateY(-2px)}
.grille .n{font-family:var(--titre);font-weight:600;font-size:17px}
.jauge{grid-column:1/-1;height:4px;border-radius:2px;background:var(--creux);overflow:hidden}.jauge i{display:block;height:100%;background:var(--cc)}
.candidats a{grid-template-columns:auto 1fr auto;font-size:15px}.candidats .etoile{font-size:24px}
.candidats b{display:block;font-family:var(--titre);font-size:17px}
.declares{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:14px 0 22px;padding:0;list-style:none}
.declares li{display:flex;flex-direction:column;padding:11px 14px;border:1px dashed var(--trait);border-radius:12px;font-size:14px;line-height:1.4}
.declares b{font-family:var(--titre);font-size:17px}.declares .liens{margin-top:4px;font-size:13px}
h2{font-size:21px;display:flex;align-items:center;gap:10px;margin:34px 0 10px}
section>h2{position:sticky;top:var(--haut);z-index:3;background:var(--fond);margin:26px 0 0;padding:12px 0 10px;border-bottom:1px solid var(--trait)}
section>h2 .retour{margin-left:auto;font:13px/1.4 system-ui,sans-serif;color:var(--gris);text-decoration:none;white-space:nowrap}
section{scroll-margin-top:var(--haut)}
.themes{display:flex;flex-wrap:wrap;gap:8px;padding:0;list-style:none}
.themes a{display:flex;align-items:center;gap:7px;border:1px solid var(--trait);background:var(--carte);border-radius:999px;padding:4px 13px;font-size:14px;text-decoration:none}
.themes a:hover{background:var(--creux)}.themes .pi{width:16px;height:16px}
article{background:var(--carte);border:1px solid var(--trait);border-radius:16px;padding:18px 22px;margin:14px 0;scroll-margin-top:126px}
article:target{border-color:var(--cc);box-shadow:0 0 0 2px var(--cc)}
article h3{font-size:19px;margin:0}
blockquote{margin:12px 0;padding:2px 0 2px 16px;border-left:3px solid var(--cc);font-family:var(--titre);font-style:italic;font-size:17px;color:var(--texte)}
blockquote::before{content:"« "}blockquote::after{content:" »"}
.tab{margin:12px 0;font-size:14px;line-height:1.4}.tab figcaption{margin-bottom:6px;color:var(--gris)}.tab figcaption b{color:var(--texte)}
/* trop large : il defile seul, et une ombre au bord dit qu'il reste des colonnes */
.tab-cadre{overflow-x:auto;background:linear-gradient(90deg,var(--carte) 30%,transparent) 0/28px 100% no-repeat local,linear-gradient(270deg,var(--carte) 30%,transparent) 100%/28px 100% no-repeat local,
linear-gradient(90deg,var(--trait),transparent) 0/12px 100% no-repeat,linear-gradient(270deg,var(--trait),transparent) 100%/12px 100% no-repeat}
.tab table{border-collapse:collapse;font-variant-numeric:tabular-nums}.tab th,.tab td{padding:5px 8px;border-bottom:1px solid var(--trait);text-align:left;vertical-align:baseline;font-weight:400;overflow-wrap:break-word}
.tab tbody th{min-width:110px}.tab .val{text-align:right}.tab td.val{white-space:nowrap}.tab thead .val{vertical-align:bottom}.tab .total>*,.tab .citee>th,.tab .citee>.val{font-weight:600}.tab .citee>:first-child{box-shadow:inset 3px 0 0 var(--cc)}
.pied{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 16px;margin:8px 0 0;font-size:13px;color:var(--gris)}
.pied .source{flex:1;min-width:220px}.pied .bouton{color:var(--encre);text-decoration:none}
.badge{display:inline-block;border:1px solid var(--trait);border-radius:6px;padding:0 7px;font-size:12px;margin-left:6px}
details{margin-top:12px;border-top:1px solid var(--trait);padding-top:10px;font-size:14px}
summary{cursor:pointer;color:var(--texte)}
main>ul:not([class]){margin:10px 0;padding-left:22px}main>ul:not([class])>li{margin:6px 0}
details ul{list-style:none;margin:8px 0;padding:0;display:grid;gap:6px}
details li{display:flex;gap:8px;align-items:baseline;background:var(--creux);border-radius:10px;padding:7px 12px}
details li span{color:var(--gris);font-size:12px;display:block}
.docs{list-style:none;padding:0}.docs li{padding:9px 0;border-bottom:1px solid var(--trait)}
.note{margin-top:36px;color:var(--gris);font-size:13px;border-top:1px solid var(--trait);padding-top:14px}
@media (max-width:560px){.haut .cadre{padding:0 12px;gap:8px}.fil{flex-direction:column;align-items:flex-start;justify-content:center;gap:0;line-height:1.3}.fil li{max-width:100%}
.fil li:not(:nth-last-child(-n+2)){display:none}.fil li:nth-last-child(2){font-size:12px}.fil li:nth-last-child(2)::before{content:"‹"}.fil li:last-child::before{content:none}
article{padding:15px 16px}.tab{font-size:12px}.tab th,.tab td{padding:4px 3px}.tab tbody th{min-width:80px}.repli>.tab{margin-left:0}blockquote{font-size:16px}.grille{grid-template-columns:1fr 1fr}.candidats{grid-template-columns:1fr}
.grille:not(.candidats) a{padding:9px 10px;font-size:13px;gap:5px 7px}section>h2{font-size:18px}section>h2 .pi{display:none}}
@media (prefers-reduced-motion:no-preference){@view-transition{navigation:auto}}
.rep{margin-top:12px;border-top:1px solid var(--trait);padding-top:10px}
.rep-r{margin:0 0 8px}.rep-r a{display:block;width:fit-content;font-size:13px;color:var(--gris);line-height:1.4}
.rep-r a:hover{color:var(--encre)}.rep-r b{font-family:var(--titre);font-size:17px}
.rep details{margin-top:4px;border-top:0;padding-top:0}
.repli>summary{display:flex;gap:9px;list-style:none}.repli>summary::-webkit-details-marker{display:none}
.repli>summary::before{content:"";flex:none;width:7px;height:9px;margin-top:calc(.8em - 4.5px);background:currentColor;
clip-path:polygon(0 0,100% 50%,0 100%);transition:transform .15s}.repli[open]>summary::before{transform:rotate(90deg)}
.repli-t{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 18px}
.comptes{display:flex;flex-wrap:wrap;gap:2px 14px;color:var(--gris)}.comptes b{font-weight:520;color:var(--encre)}
.rep h4{margin:14px 0 6px;font:520 14px/1.4 system-ui,sans-serif}
.rep details li{display:grid;grid-template-columns:16px minmax(0,1fr);gap:8px}.rep details li.eteint{opacity:.5}
.rep details li a.titre{display:block}.rep .plus{font-size:12px;color:var(--gris)}
.rep-non,.rep-regle{margin:8px 0 0;font-size:13px;color:var(--gris)}
.rep-alerte{font-size:13px;border:1px dashed var(--trait);border-radius:10px;padding:8px 12px}
/* tout le repli s'aligne sur le texte de son titre : le triangle reste seul dans la marge */
.passages{list-style:none;padding:0}.passages li{display:block;scroll-margin-top:126px;background:none;border-radius:0;padding:10px 0;border-bottom:1px solid var(--trait)}.passages blockquote{margin:4px 0;font-size:15px}
.repli>:not(summary),.rep-r,.rep-r~.rep-non{margin-left:16px}
.ciel{margin:14px 0 6px}.ciel svg.cadran{width:100%;max-width:700px;height:auto;display:block;margin:0 auto}
.cadran text{font:14.5px system-ui,sans-serif;fill:var(--encre)}.cadran .n{fill:var(--gris);font-size:12.5px}
.cadran .centre{font:600 19px var(--titre)}.cadran .brin{stroke:var(--trait);stroke-width:1}
.cadran .grain{fill:var(--cc)}.cadran a:hover .grain{stroke:var(--encre);stroke-width:1.5}
.cadran a:focus-visible{outline:2px solid var(--encre)}.cadran .astre{fill:var(--cc)}
.cadran g.retire .astre,.cadran g.retire .grain{fill:none;stroke:var(--cc);stroke-width:1.2}.cadran g.retire text{fill:var(--gris)}
.cadran g.eteint{opacity:.18}
.rangees{display:none;list-style:none;margin:0;padding:0}.rangees li.eteint{opacity:.3}
.rangees a{display:grid;grid-template-columns:18px 1fr auto;gap:2px 8px;align-items:center;padding:8px 0;border-bottom:1px solid var(--trait);text-decoration:none}
.rangees .grains{grid-column:2/-1;display:flex;flex-wrap:wrap;align-items:center;gap:2px}.rangees .grains i{display:block;border-radius:50%;background:var(--cc)}
.legende{font-size:13px;color:var(--gris);text-align:center;margin:6px 0 0}
@media (max-width:620px){.ciel svg.cadran{display:none}.rangees{display:block}}
.croiser{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin:14px 0 0;padding:0}
.croiser button{display:flex;align-items:center;gap:6px;font:inherit;font-size:13px;color:var(--encre);background:var(--carte);border:1px solid var(--trait);
border-radius:999px;padding:3px 11px;cursor:pointer}.croiser button[aria-pressed="true"]{border-color:var(--encre);box-shadow:inset 0 0 0 1px var(--encre)}
.croiser .titre{width:100%;text-align:center;font-size:13px;color:var(--gris)}
.retour-carte{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:8px 14px;margin:14px 0 0;font-size:14px}
.retour-carte a.bouton{text-decoration:none}
button.theme-btn{border:1px solid var(--trait)}
.bouton,.chercher button,.chercher input{display:inline-flex;align-items:center;justify-content:center;min-height:34px;border-radius:10px;
font:500 13px/1.35 "Segoe UI",system-ui,sans-serif;background:var(--carte);color:var(--encre);border:1px solid var(--trait);padding:6px 11px;text-decoration:none}
.chercher button{cursor:pointer}.chercher button:hover,.chercher button[aria-pressed=true]{background:var(--encre);color:var(--carte)}
.recherche-site{border:0;padding:0;scroll-margin-top:var(--haut)}
.recherche-site summary{font-weight:520;font-size:13px;width:fit-content;margin-left:auto}
.chercher{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.chercher input[type=search]{flex:1;min-width:115px;font-size:15px}
.chercher p{width:100%;margin:0;color:var(--texte);font-size:13px}
.haut{background:var(--fond);border-top:1px solid var(--trait)}.haut .fil,.haut .fil a,.haut .bouton{font-size:13px}
section>h2{border-top:1px solid var(--trait);background:var(--carte);border-radius:12px 12px 0 0;padding:10px 12px;font-size:19px}
section>h2 .muted{margin-left:auto;font:500 13px/1.4 "Segoe UI",system-ui,sans-serif;text-align:right}
.grille a,main{overflow-wrap:anywhere}.grille li,.grille a,.grille a span{min-width:0}
article h3{display:flex;gap:10px;align-items:baseline}article h3::before{content:"";flex:none;width:8px;height:8px;border-radius:50%;background:var(--cc)}
article:target{scroll-margin-top:calc(var(--haut) + 82px)}
.tete .muted{max-width:62ch;margin:6px auto}.rep-alerte{border:0;background:var(--creux);text-align:center;margin:8px 0}
main>h2,.croiser .titre,.resultats .theme{background:var(--creux);border-radius:7px;padding:7px 10px;
font:600 12px/1.35 "Segoe UI",system-ui,sans-serif;letter-spacing:.045em;text-transform:uppercase;color:var(--encre)}
@media(max-width:560px){.grille{grid-template-columns:repeat(2,minmax(0,1fr))}.grille.candidats{grid-template-columns:1fr}
.grille:not(.candidats) a{grid-template-columns:20px minmax(0,1fr)}.grille:not(.candidats) .n{grid-column:2}
.pied .source{min-width:min(100%,180px)}.haut .cadre{gap:6px}.haut .bouton{padding-inline:8px}
 .chercher input[type=search]{font-size:16px}.chercher button,.chercher input{min-height:44px}.tete{padding-top:10px}.tete>.pi{width:32px;height:32px}.tete h1{margin-top:0}}
@media(prefers-reduced-motion:no-preference){.bouton,button,.site-nav a,.themes a{transition:background-color .15s,border-color .15s}
.cadran g,.rangees li{transition:opacity .2s}}
@media(prefers-reduced-motion:reduce){.grille a,.grille a:hover{transition:none;transform:none}}
/* Une branche par proposition. Le dernier coude clôt la liste, même dépliée. */
section:has(>article){--racine:15px;--retrait:48px;--coude:30px;--lien:color-mix(in srgb,var(--cc) 44%,var(--trait))}
section:has(>article)>h2{border:0;border-radius:0;background:var(--fond);padding:12px 0;gap:12px;font-size:22px}
section:has(>article)>h2 :is(.pi,.etoile){display:block;width:calc(2 * var(--racine));height:calc(2 * var(--racine))}
section:has(>article)>h2 .pi{border-radius:50%;padding:5px;background:var(--cc);color:var(--carte)}
section:has(>article)>h2 a:not(.retour){text-decoration:none}
section:has(>article)>h2 a:hover{text-decoration:underline}
section:has(>article)>h2::before{content:"";position:absolute;left:var(--racine);top:calc(50% + var(--racine));bottom:0;border-left:1.5px solid var(--lien)}
section:has(>article) article{position:relative;margin:0 0 14px var(--retrait);font-size:16px}
section:has(>article) article::before,section:has(>article)>details::before{content:"";position:absolute;pointer-events:none;
left:calc(var(--racine) - var(--retrait) - 1px);width:calc(var(--retrait) - var(--racine));top:-1px;height:var(--coude);
border:solid var(--lien);border-width:0 0 1.5px 1.5px;border-bottom-left-radius:15px}
section:has(>article) article:has(~article,~details)::after{content:"";position:absolute;top:-1px;bottom:-16px;
left:calc(var(--racine) - var(--retrait) - 1px);border-left:1.5px solid var(--lien);pointer-events:none}
section:has(>article) article h3::before{position:absolute;top:calc(var(--coude) - 4px);left:-6px;width:10px;height:10px;box-shadow:0 0 0 3px var(--carte)}
section:has(>article) article:is(:hover,:focus-within,:target)::before{border-color:var(--cc)}
section:has(>article)>details{margin:0;padding:0;border:0;position:relative}
section:has(>article)>details>summary{margin-left:var(--retrait);display:list-item;padding:10px 0}
section:has(>article)>details::before{top:0;left:var(--racine);width:calc(var(--retrait) - var(--racine) - 7px);height:21px}
section:has(>article)>details[open]>summary{position:relative}
section:has(>article)>details[open]>summary::after{content:"";position:absolute;top:0;bottom:0;left:calc(var(--racine) - var(--retrait));border-left:1.5px solid var(--lien)}
section:has(>article)>p:last-child{margin-left:var(--retrait)}
/* Le même sujet chez les autres candidats */
.rep-r{margin-left:0}.rep-r b{display:block;margin-top:3px}
article .repli:has(.comptes){margin-top:12px;padding:0;border:1px solid var(--trait);border-radius:12px;overflow:clip}
article .repli:has(.comptes)>summary{align-items:center;padding:11px 14px;gap:12px;background:color-mix(in srgb,var(--creux) 50%,var(--carte))}
article .repli:has(.comptes)>summary:hover{background:var(--creux)}
article .repli:has(.comptes)>summary::before{order:2;margin:0 2px 0 auto}
article .repli:has(.comptes) .repli-t{display:grid;gap:7px;min-width:0}
article .repli:has(.comptes) .repli-t>span:first-child{font-weight:600;color:var(--encre)}
.comptes{gap:6px 16px;font-size:13px;line-height:1.35}
.comptes>span{display:inline-flex;align-items:center;gap:5px;flex-wrap:wrap}
.comptes .astres{display:inline-flex;align-items:center;gap:1px}
.astres .etoile{display:block;width:14px;height:14px}
article .repli:has(.comptes)>:not(summary){margin:10px 14px}
article .repli:has(.comptes) h4{font-size:13px;color:var(--texte);margin-top:16px}
article .repli:has(.comptes) ul{gap:0}
article .repli:has(.comptes) li{display:grid;grid-template-columns:20px minmax(0,1fr);align-items:start;gap:9px;padding:10px 0;background:none;border-radius:0;border-top:1px solid var(--trait)}
article .repli:has(.comptes) li .etoile{width:20px;height:20px}
article .repli:has(.comptes) li span{font-size:14px;color:var(--encre);font-weight:600;line-height:1.4}
article .repli:has(.comptes) li a:not(.plus){display:block;position:relative;margin-top:4px;color:var(--texte);line-height:1.45}
article .repli:has(.comptes) li a:not(.plus)::before{content:"";position:absolute;left:-19px;top:-4px;height:13px;width:13px;border:solid var(--cc);border-width:0 0 1px 1px;border-radius:0 0 0 8px;opacity:.65}
@media(max-width:560px){
section:has(>article){--racine:11px;--retrait:26px;--coude:26px}
section:has(>article)>h2{font-size:19px;gap:7px}
section:has(>article)>h2 .pi{padding:3px}
section:has(>article)>h2 .muted{font-size:12px}
section:has(>article) article{padding:14px 12px 14px 15px}
article .repli:has(.comptes)>summary{gap:4px;padding:10px}
article .repli:has(.comptes)>:not(summary){margin-inline:10px}
.comptes>span{font-size:12px}
}
"""


# Theme clair ou sombre choisi sur la carte (localStorage « atlas-theme ») : repris avant l'affichage, et un bouton pour en
# changer ici aussi. Sans script, la page suit le reglage du systeme.
THEME_TETE = ('<script>function appliquerTheme(){try{var t=localStorage.getItem("atlas-theme");'
              'if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}};appliquerTheme();addEventListener("pageshow",appliquerTheme);addEventListener("storage",appliquerTheme)</script>')
THEME_BOUTON = ('<button type="button" class="theme-btn" aria-label="Clair / sombre" title="Basculer clair / sombre" '
                'onclick="var r=document.documentElement,d=r.dataset.theme?r.dataset.theme===\'dark\''
                ':matchMedia(\'(prefers-color-scheme: dark)\').matches,t=d?\'light\':\'dark\';r.dataset.theme=t;'
                'try{localStorage.setItem(\'atlas-theme\',t)}catch(e){}">'
                '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" '
                'aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor"/>'
                '</svg></button>')


def adresse_canonique(page: str) -> str | None:
    """Adresse canonique HTTPS, terminée par /, ou None."""
    m = re.search(r'<link rel="canonical" href="(https://[\w.-]+/)"', page)
    return m.group(1) if m else None


def e(x) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def nb(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def pluriel(n: int, mot: str = "proposition") -> str:
    return f"{nb(n)} {mot}{'s' if n > 1 else ''}"


def date_fr(s) -> str:
    """Date en toutes lettres ; une date partielle (« 2026-10 », « 2026 ») reste partielle."""
    try:
        a, *reste = (int(x) for x in str(s)[:10].split("-"))
        if not reste:
            return str(a)
        m, j = reste[0], reste[1] if len(reste) > 1 else None
        return f"{'' if j is None else '1er ' if j == 1 else f'{j} '}{MOIS[m - 1]} {a}"
    except (ValueError, IndexError):
        return ""


def lien(url, texte: str) -> str:
    """Lien si l'adresse est une page web ; sinon le texte seul."""
    if not str(url or "").lower().startswith(("http://", "https://")):
        return texte
    return f'<a href="{e(url)}" rel="noopener noreferrer">{texte}</a>'


def importance(p: dict) -> float:
    try:
        return float(p.get("imp") or 0)
    except (TypeError, ValueError):
        return 0.0


def sans_accents(texte: str) -> str:
    return "".join(x for x in unicodedata.normalize("NFD", texte.casefold()) if not unicodedata.combining(x))


def cle_nom(c: dict) -> str:
    nom = str(c.get("last_name") or c.get("name") or c["id"])
    for debut in ("de ", "d'", "d’"):
        nom = nom.removeprefix(debut)
    return sans_accents(nom)


# Etoile a cinq branches de la constellation (rayons des pointes et des creux).
ETOILE = "M" + "L".join(f"{(10 if i % 2 == 0 else 4.4) * math.cos(-math.pi / 2 + i * math.pi / 5):.2f} "
                        f"{(10 if i % 2 == 0 else 4.4) * math.sin(-math.pi / 2 + i * math.pi / 5):.2f}" for i in range(10)) + "Z"


def pictos(page: str) -> dict[str, str]:
    """Pictos des themes (symboles #pi-<theme>) lus dans la page de la constellation : theme -> contenu du symbole."""
    return dict(re.findall(r'<symbol id="pi-([a-z_]+)" viewBox="0 0 24 24">(.*?)</symbol>', page, re.S))


def etoile() -> str:
    return f'<svg class="etoile" viewBox="-10.5 -10.5 21 21" aria-hidden="true"><path d="{ETOILE}"/></svg>'


def teinte(c: dict) -> str:
    """Attributs qui donnent a un element la couleur d'un candidat (claire et sombre) ; rien d'autre qu'un code #rrggbb."""
    css = "".join(f"{nom}:{c[k]};" for nom, k in (("--c", "color"), ("--cs", "color_sombre"))
                  if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c.get(k) or "")))
    return f'class="coul" style="{css}"' if css else 'class="coul"'


def picto(corpus: "Corpus", t: str) -> str:
    if t not in corpus.pictos:
        return '<svg class="pi" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/></svg>'
    return f'<svg class="pi" viewBox="0 0 24 24" aria-hidden="true">{corpus.pictos[t]}</svg>'


class Corpus:
    """L'export range par candidat et par theme."""

    def __init__(self, export: dict, dessins: dict[str, str] | None = None):
        self.pictos = dessins or {}
        self.programmes: dict[str, list[str]] = {}   # proposition -> documents ou la lire (programmes_site_2027) ; vide si la rubrique est fermee
        self.lisibles: dict[str, str] = {}           # adresse d'un document -> sa cle dans cette rubrique
        self.genere = date_fr((export.get("meta") or {}).get("genere_le"))
        self.themes = {t["id"]: t.get("label") or t["id"] for t in export.get("themes") or []}
        self.sources = export.get("sources") or []
        self.tableaux = export.get("tableaux") or {}
        par: dict[str, dict[str, list[dict]]] = {}
        # `ro` (roles_2027.py) : reprise, incluse, sans mesure ou pas encore classee. Ces fiches ne sont comptees nulle part ;
        # une reprise ou une fiche incluse se lit sous la fiche qui la porte, les autres sur la page du candidat.
        self.tous = {p.get("id"): p for p in export.get("proposals") or []}
        self.rattachees: dict[str, list[dict]] = {}
        self.a_part: dict[str, dict[str, list[dict]]] = {}
        for p in self.tous.values():
            if p.get("ro"):
                vers = self.porteuse(p.get("id"))
                if vers:
                    self.rattachees.setdefault(vers["id"], []).append(p)
                else:
                    role = "a_classer" if p["ro"] == "a_classer" else "sans_mesure"
                    self.a_part.setdefault(p["c"], {}).setdefault(role, []).append(p)
            elif p.get("c") and p.get("t") in self.themes:
                par.setdefault(p["c"], {}).setdefault(p["t"], []).append(p)
        for themes in par.values():
            for liste in themes.values():
                liste.sort(key=lambda p: (-importance(p), str(p.get("id"))))
        self.props = par
        self.par_id = {p.get("id"): p for themes in par.values() for liste in themes.values() for p in liste}
        self.candidats = {c["id"]: c for c in sorted(export.get("candidates") or [], key=cle_nom) if c.get("id") in par}
        # sous-themes publiables (seuils appliques a l'export) ; leurs propositions peuvent venir d'un autre theme
        self.sous = {s["id"]: s for s in export.get("sous_themes") or [] if s.get("page") and s.get("t") in self.themes}
        self.par_sous: dict[str, dict[str, list[dict]]] = {}
        for p in self.par_id.values():
            if p.get("st") in self.sous:
                self.par_sous.setdefault(p["st"], {}).setdefault(p["c"], []).append(p)
        for groupes in self.par_sous.values():
            for liste in groupes.values():
                liste.sort(key=lambda p: (-importance(p), str(p.get("id"))))
        # declares dont aucune proposition n'est publiee : listes sur la page Candidats, sans page propre ni place sur la carte
        self.sans = sorted((d for d in export.get("declares") or [] if d.get("id") not in self.candidats and d.get("name")),
                           key=lambda d: cle_nom({**d, "id": d["name"]}))

    @cached_property
    def textes_recherche(self) -> dict[str, str]:
        """Même périmètre que dans la carte, une seule préparation par version de l’export."""
        return {uid: sans_accents(" ".join((fiche.get("title") or "") + " " + phrase(fiche)
                                           for fiche in [p, *self.rattachees.get(uid, [])]))
                for uid, p in self.par_id.items()}

    def porteuse(self, uid: str | None) -> dict | None:
        """La proposition qui compte, depuis l'identifiant de n'importe quelle fiche publiee."""
        p = self.tous.get(uid)
        for _ in range(10):
            if not p or not p.get("ro"):
                return p
            p = self.tous.get(p.get("rv"))
        return None

    def total(self, cid: str) -> int:
        return sum(len(x) for x in self.props[cid].values())

    def themes_de(self, cid: str) -> list[str]:
        return [t for t in self.themes if t in self.props[cid]]

    def themes_traites(self) -> list[str]:
        """Themes sur lesquels au moins un candidat a une proposition."""
        return [t for t in self.themes if any(t in self.props[c] for c in self.candidats)]

    def sous_de(self, t: str) -> list[str]:
        return [s for s, x in self.sous.items() if x["t"] == t and s in self.par_sous]

    def adresse_sous(self, s: str) -> str:
        return f"{THEMES}{self.sous[s]['t']}/{s}"

    def redirection(self, chemin: str) -> str | None:
        """Page qui remplace une adresse sans page : un candidat qui n'a plus de proposition dans ce theme, un sujet
        remplace, sous le seuil ou passe dans un autre theme. None si rien n'y correspond."""
        existantes = set(self.chemins())
        parties = chemin.strip("/").split("/")
        if len(parties) != 3 or chemin in existantes:
            return None
        racine, a, b = parties
        if racine == "candidats":
            vers = [RACINE + a] if b in self.themes else []
        else:
            vers = [self.adresse_sous(b)] if b in self.sous else []
            vers += [THEMES + a] if a in self.themes else []
        return next((v for v in vers if v in existantes), None)

    def chemins(self) -> list[str]:
        return ([RACINE] + [x for cid in self.candidats
                            for x in (RACINE + cid, *(f"{RACINE}{cid}/{t}" for t in self.themes_de(cid)))]
                + [THEMES] + [THEMES + t for t in self.themes_traites()]
                + [self.adresse_sous(s) for t in self.themes_traites() for s in self.sous_de(t)])


SUJETS_ACCUEIL = (
    ("age-depart", "À quel âge partir à la retraite ?"),
    ("nucleaire", "Quel avenir pour le nucléaire ?"),
    ("salaires-smic", "Quelles mesures pour les salaires et le SMIC ?"),
    ("loyers", "Faut-il encadrer les loyers ?"),
    ("hopital-acces-soins", "Comment améliorer l’accès aux soins ?"),
    ("dette-deficit", "Comment réduire la dette publique ?"),
)


def accueil(page: str, corpus: Corpus, export: dict, adresse: str | None) -> str:
    """Sommaire HTML et listes JSON-LD issus des mêmes pages que le plan du site."""
    if "<!-- liens-accueil -->" not in page:
        return page
    actifs, retraits = [], []
    for cid, c in corpus.candidats.items():
        groupe = retraits if c.get("status") == "retire" else actifs
        groupe.append((RACINE + cid, c.get("name") or cid))
    sujets, liens = [], []
    themes = corpus.themes_traites()
    for sid, question in SUJETS_ACCUEIL:
        if sid not in corpus.par_sous or corpus.sous[sid]["t"] not in themes:
            continue
        url, t = corpus.adresse_sous(sid), corpus.sous[sid]["t"]
        sujets.append((url, question))
        liens.append(f'<li><a href="{e(url)}">{picto(corpus, t)}<span>{e(question)}</span></a></li>')

    def noms(groupe: list) -> str:
        return "".join(f'<li><a href="{e(url)}">{e(nom)}</a></li>' for url, nom in groupe)

    blocs = ""
    if themes:
        liste = f'<ul>{"".join(liens)}</ul>' if liens else ""
        tous = f"Voir les {len(themes)} thèmes" if len(themes) > 1 else "Voir le thème"
        blocs += ('<div class="sommaire-sujets"><h3>Explorer les programmes par sujet</h3>'
                  f'{liste}<a href="{THEMES}">{tous} →</a></div>')
    if corpus.candidats:
        blocs += ('<div class="sommaire-noms"><h3>Les programmes des candidats</h3>'
                  f'<ul>{noms(actifs)}</ul>')
        if retraits:
            blocs += f'<h4>Candidatures retirées</h4><ul>{noms(retraits)}</ul>'
        blocs += f'<a href="{RACINE}">Consulter la liste des candidats →</a></div>'

    chiffres = [pluriel(sum(not p.get("ro") for p in export.get("proposals") or [])), pluriel(len(actifs), "candidat")]
    if retraits:
        chiffres.append(pluriel(len(retraits), "retrait"))
    docs = len({s["id"] for s in corpus.sources if (s.get("ext") or 0) > 0 and s.get("id")})
    if docs:
        chiffres.append(pluriel(docs, "document"))
    if corpus.genere:
        chiffres.append(corpus.genere)
    page = page.replace("<!-- chiffres-accueil -->", "".join(f"<span>{x}</span>" for x in chiffres))
    page = page.replace("<!-- liens-accueil -->", blocs)

    balise = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    if not adresse or not balise:
        return page
    schema = json.loads(balise[1])
    graphe = schema["@graph"]
    collection = {"@type": "CollectionPage", "@id": adresse + "#accueil", "url": adresse,
                  "name": "Programmes des candidats à la présidentielle 2027", "inLanguage": "fr-FR",
                  "isPartOf": {"@id": adresse + "#site"}, "mainEntity": []}
    graphe.append(collection)
    date = str((export.get("meta") or {}).get("genere_le") or "")[:10]
    if corpus.genere and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        for objet in graphe:
            if objet["@type"] in ("Dataset", "CollectionPage"):
                objet["dateModified"] = date
    for titre, items in (("Sujets", sujets), ("Programmes des candidats", actifs), ("Candidatures retirées", retraits)):
        if items:
            collection["mainEntity"].append({
                "@type": "ItemList", "name": titre, "numberOfItems": len(items),
                "itemListElement": [{"@type": "ListItem", "position": i, "name": nom, "url": adresse + url.lstrip("/")}
                                    for i, (url, nom) in enumerate(items, 1)]})
    donnees = json.dumps(schema, ensure_ascii=False).replace("<", r"\u003c")
    return page[:balise.start(1)] + donnees + page[balise.end(1):]


def est_page(chemin: str) -> bool:
    """Chemin d'une page fixe construite ici (candidats, themes, confidentialite de l'extension)."""
    return chemin.startswith((RACINE, THEMES)) or chemin == CONFIDENTIALITE


LOGO = ('<svg class="logo" viewBox="0 0 40 28" width="40" height="28" aria-hidden="true" focusable="false">'
        '<path class="logo-trait" d="M7 19.5L20 8L33 17.5"/>'
        '<path class="logo-bleu" d="M7.00 13.50L8.47 17.48L12.71 17.65L9.38 20.27L10.53 24.35L7.00 22.00L3.47 24.35L4.62 20.27L1.29 17.65L5.53 17.48Z"/>'
        '<path class="logo-blanc" d="M20.00 1.00L21.70 5.65L26.66 5.84L22.76 8.90L24.11 13.66L20.00 10.90L15.89 13.66L17.24 8.90L13.34 5.84L18.30 5.65Z"/>'
        '<path class="logo-rouge" d="M33.00 11.50L34.47 15.48L38.71 15.65L35.38 18.27L36.53 22.35L33.00 20.00L29.47 22.35L30.62 18.27L27.29 15.65L31.53 15.48Z"/></svg>')
PAGES_SITE = [("/", "Constellation"), (RACINE, "Candidats"), (THEMES, "Thèmes"), ("/#methode", "Méthode"), ("/#coulisses", "Coulisses"),
              ("/#journal", "Journal"), ("/#sources", "Sources"), ("/#contribuer", "Contribuer"), ("/#mentions", "Mentions légales")]


def bandeau(chemin: str) -> str:
    """Le bandeau de la carte (logo, titre, pages du site, clair ou sombre) : ces pages font partie du même site."""
    ici = THEMES if chemin.startswith(THEMES) else RACINE if chemin.startswith(RACINE) else chemin
    courant = ' aria-current="page"'
    liens = "".join(f'<a href="{url}"{courant if url == ici else ""}>{texte}</a>' for url, texte in PAGES_SITE)
    plus = ('<button type="button" class="nav-plus" aria-expanded="false" '
            'onclick="this.setAttribute(&quot;aria-expanded&quot;,this.getAttribute(&quot;aria-expanded&quot;)!==&quot;true&quot;)">Plus ▾</button>')
    liens = liens.replace('<a href="/#methode"', plus + '<a href="/#methode"', 1)
    return (f'<header class="site"><a class="site-titre" href="/">{LOGO}<span>Constellation des programmes 2027</span></a>'
            f'<nav class="site-nav" aria-label="Pages du site">{liens}{THEME_BOUTON}</nav></header>')


def gabarit(titre: str, description: str, chemin: str, adresse: str | None, barre: str, corps: str, genere: str,
            couleur: str = 'class="coul"') -> str:
    canonique = ""
    if adresse:
        url = e(adresse.rstrip("/") + chemin)
        canonique = f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n' \
                    f'<meta property="og:image" content="{e(adresse)}web/partage_2027.png">\n' \
                    '<meta name="twitter:card" content="summary_large_image">\n'
    famille, *suite = chemin.strip("/").split("/")
    filtres = [("affichage", "sujet")]
    if suite:
        filtres.append(("candidats" if famille == "candidats" else "themes", suite[0]))
    if len(suite) > 1:
        if famille == "themes":
            filtres = [("affichage", "sujet"), ("sujet", suite[1])]
        else:
            filtres.append(("themes", suite[1]))
    champs = "".join(f'<input type="hidden" name="{k}" value="{e(v)}">' for k, v in filtres)
    maj = f" Données du {e(genere)}." if genere else ""
    if 'class="rep"' in corps:
        avertissement = ('<p class="rep-alerte">Rapprochements automatiques non vérifiés. '
                         'Consultez les citations et les <a href="/#methode-reponses">règles de comparaison</a>.</p>')
        corps = corps.replace("</div>", "</div>" + avertissement, 1)
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(description)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
{canonique}{THEME_TETE}
<link rel="stylesheet" href="/web/constellation/polices.css">
<style>{STYLE}</style>
</head>
<body {couleur}>
{bandeau(chemin)}
<div class="haut"><nav class="cadre" aria-label="Fil d’Ariane">{barre}</nav></div>
<main>
<details class="recherche-site"><summary>Chercher une proposition</summary>
<form class="chercher" action="/" method="get" role="search">{champs}
<input type="search" id="chercher" name="recherche" required maxlength="200" placeholder="Titre ou citation" aria-label="Mots à rechercher">
<button type="submit">Chercher</button></form></details>
{corps}
<p class="note">Propositions tirées automatiquement des documents publiés, résumées par des modèles, en grande partie sans relecture humaine : la citation et le document font foi. <a href="/#avertissement">Avertissement</a> · <a href="/#methode">Méthode</a> · <a href="/#mentions">Mentions légales</a>.{maj} Ce site n’est pas une consigne de vote.</p>
</main>
</body>
</html>
"""


def fil(*etapes: tuple[str | None, str]) -> str:
    """Fil d'Ariane du bandeau, comme sur la carte : chaque niveau mene au sien, le dernier dit ou l'on est."""
    lignes = "".join(f'<li><a href="{url}">{texte}</a></li>' for url, texte in etapes[:-1])
    return f'<ol class="fil">{lignes}<li aria-current="page"><span>{etapes[-1][1]}</span></li></ol>'


def barre(corpus: Corpus, cid: str, t: str | None = None) -> str:
    """Bandeau fixe en haut : le nom du candidat (et le theme) reste sous les yeux pendant la lecture."""
    nom = etoile() + e(corpus.candidats[cid]["name"])
    etapes = [("/", "Constellation"), (RACINE, "Candidats")]
    etapes += [(None, nom)] if t is None else [(f"{RACINE}{e(cid)}", nom), (None, e(corpus.themes[t]))]
    vue = f"etoile={e(cid)}:{e(t)}" if t else f"fiche={e(cid)}"
    return f'{fil(*etapes)}<a class="bouton" href="/#carte?{vue}">Sur la carte</a>'


def astres(candidats) -> str:
    """Aperçu compact. Les noms et les liens complets restent dans le dépliable."""
    signes = "".join(f'<i {teinte(c)} title="{e(c["name"])}">{etoile()}</i>' for c in candidats[:5])
    return f'<span class="astres" aria-hidden="true">{signes}</span>'


def repli(comptes: str, corps: str) -> str:
    """Repli « Le meme sujet chez d'autres candidats », le meme sous une fiche avec ou sans question : triangle, titre,
    puis les nombres, qui passent sous le titre (et non sous le triangle) quand la ligne est trop courte."""
    return (f'<details class="repli"><summary><span class="repli-t"><span>Le même sujet chez d’autres candidats</span>'
            f'<span class="comptes">{comptes}</span></span></summary>{corps}</details>')


def voisins(corpus: Corpus, p: dict) -> str:
    """Le meme sujet chez d'autres candidats (`px` de l'export), replie : liens vers leur page de theme."""
    lignes, candidats = [], []
    for q in filter(None, map(corpus.par_id.get, p.get("px") or [])):
        c = corpus.candidats.get(q["c"]) or {}
        if c.get("name"):
            candidats.append(c)
            lignes.append(f'<li {teinte(c)}>{etoile()}<div><span>{e(c["name"])}</span>'
                          f'<a href="{RACINE}{e(q["c"])}/{e(q["t"])}#{e(q["id"])}">{e(q.get("title"))}</a></div></li>')
    if not lignes:
        return ""
    return repli(f'<span>{astres(candidats)}<b>{len(lignes)}</b> candidat{"s" if len(lignes) > 1 else ""}</span>',
                 f'<ul>{"".join(lignes)}</ul><p class="muted">Rapprochement automatique par le sens : le même sujet, pas forcément '
                 'le même avis.</p>')


def relation(qs: list[dict], a, b) -> str:
    """Sur la carte, aucun signe unique si les comparaisons divergent. Les fiches comparent question par question."""
    vus = set()
    for q, x, y in zip(qs, a or [], b or []):
        if x not in q["options"] or y not in q["options"]:
            continue
        camps = q.get("camps") or []
        cx, cy = (next((i for i, c in enumerate(camps) if code in c), -1) for code in (x, y))
        if x == y:
            vus.add("meme" if cx >= 0 and len(camps) >= 2 else "categorie")
        else:
            vus.add("oppose" if cx >= 0 and cy >= 0 and cx != cy else "autre")
    return next(iter(vus)) if len(vus) == 1 else ("mixte" if vus else "sans")


def camps_en_mots(q: dict) -> str:
    return " contre ".join(" ou ".join(f"« {q['options'][k].lower()} »" for k in camp if k in q["options"]) for camp in q["camps"])


def reponses(corpus: Corpus, p: dict) -> str | None:
    """Sujet a question : la reponse de la proposition, puis les autres candidats classes (meme reponse, opposee, autre),
    replies. None quand il n'y a rien a dire (pas de question, ou proposition pas encore lue : ce n'est pas « ne repond
    pas »)."""
    s = p.get("st")
    qs = (corpus.sous.get(s) or {}).get("q")
    if not qs or "rp" not in p or s not in corpus.par_sous:
        return None
    codes = list(zip(p["rp"], range(len(qs)), qs))
    donnees = [(i, q) for code, i, q in codes if code in q["options"]] + [(i, q) for code, i, q in codes if code == "N"]
    ailleurs = [q for code, _, q in codes if code == "X"]
    if not donnees and ailleurs:  # memes mots que la fiche de la carte (reponses.js : SILENCES)
        return (f'<div class="rep"><p class="rep-non">Ne touche pas {"aux questions" if len(ailleurs) > 1 else "à la question"} du sujet : '
                'la proposition porte sur un autre aspect. Ce n’est ni un accord, ni un désaccord.</p></div>')
    return "".join(reponses_question(corpus, p, s, q, i, len(qs)) for i, q in donnees) or None


def reponses_question(corpus: Corpus, p: dict, s: str, question: dict, indice: int, nombre: int) -> str:
    cle = f'&amp;question={e(question["cle"])}' if nombre > 1 and question.get("cle") else ""
    vue = f'/#carte?sujet={e(s)}&amp;affichage=sujet&amp;proposition={e(p.get("id"))}{cle}'
    choix = p["rp"][indice]
    rep = "Réponse non déterminée d’après l’extrait" if choix == "N" else question["options"][choix]
    haut = (f'<p class="rep-r"><a href="{vue}" title="Qui répond quoi, sur la carte">{e(question["question"])}</a>'
            f'<b>{e(rep)}</b></p>')
    if choix == "N":
        return f'<div class="rep">{haut}</div>'
    groupes: dict[str, dict[str, list[dict]]] = {r: {} for r, _, _ in RELATIONS}
    for cid, liste in corpus.par_sous[s].items():
        if cid == p.get("c") or cid not in corpus.candidats or corpus.candidats[cid].get("status") == "retire":
            continue
        for autre in liste:
            r = relation([question], p["rp"][indice:indice+1], (autre.get("rp") or [])[indice:indice+1])
            if r in groupes:
                groupes[r].setdefault(cid, []).append(autre)
    if not any(groupes.values()):
        return f'<div class="rep">{haut}<p class="rep-non">Aucun autre candidat n’a répondu à cette question.</p></div>'
    page, proches, sommaire, corps = corpus.adresse_sous(s), set(p.get("px") or []), "", ""
    for r, signe, titre in RELATIONS:
        g = groupes[r]
        if not g:
            continue
        sommaire += f'<span class="{r}">{astres([corpus.candidats[cid] for cid in g])}{signe} {titre.lower()} : <b>{len(g)}</b></span>'
        lignes = ""
        for cid in (c for c in corpus.candidats if c in g):
            liste, c = g[cid], corpus.candidats[cid]
            q = next((x for x in liste if x.get("id") in proches), liste[0])  # la plus proche par le sens, sinon la mieux placee
            plus = (f'<a class="plus" href="{e(page)}#c-{e(cid)}">et {len(liste) - 1} autre{"s" if len(liste) > 2 else ""}</a>'
                    if len(liste) > 1 else "")
            lignes += (f'<li data-c="{e(cid)}" {teinte(c)}>{etoile()}<div><span>{e(c["name"])}</span>'
                       f'<a class="titre" href="{e(page)}#{e(q.get("id"))}">{e(q.get("title"))}</a>{plus}</div></li>')
        corps += f'<h4>{signe} {titre} · {pluriel(len(g), "candidat")}</h4><ul>{lignes}</ul>'
    regles = (f'<p class="rep-regle">Les catégories opposées sont {e(camps_en_mots(question))}.</p>'
              if len(question.get("camps") or []) >= 2 else "")
    if groupes["categorie"]:
        regles += '<p class="rep-regle">Une même catégorie ne suffit pas à établir un accord.</p>'
    return (f'<div class="rep">{haut}' + repli(sommaire, f'{corps}{regles}'
            '<p class="rep-regle">Codage par un modèle, non vérifié : la citation et le document font foi.</p>'
            f'<p class="rep-regle"><a href="{vue}">Voir qui répond quoi, colonne par colonne →</a></p>') + '</div>')


def tableau(t: dict, cites: list[str], seules: bool = False) -> str:
    """Tableau du document (export : `tableaux`). `seules` : les lignes citees ; sinon toutes, celles-la marquees."""
    def val(v: str | None) -> bool:
        return bool(v and len(v) < 16 and re.match(r"[\s(+−–~≈-]*\d", v))
    n = len(t["r"][0]["c"]) if t["r"] else 0
    groupes = max([len(t.get("hg") or [])] + [len(r.get("g") or []) for r in t["r"]])
    droite = {False: "", True: ' class="val"'}
    tete, lignes = "", ""
    if t["h"]:
        titres = [*(t.get("hg") or [""] * groupes), *t["h"]]
        chiffree = [False] * (len(titres) - n) + [sum(val(r["c"][j]) for r in t["r"]) > len(t["r"]) / 2 for j in range(n)]
        tete = "<thead><tr>" + "".join(f'<th scope="col"{droite[v]}>{e(h)}</th>' if h else "<td></td>" for h, v in zip(titres, chiffree)) + "</tr></thead>"
    for r in t["r"]:
        if seules and r["i"] not in cites:
            continue
        classes = ["total"] * (r.get("k") in ("total", "sous_total")) + ["citee"] * (r["i"] in cites)
        classes, retrait_px = " ".join(classes), 8 + 14 * min(r.get("n", 0), 3)
        lignes += (f'<tr class="{classes}">' + "".join(f"<td>{e(g)}</td>" for g in (r.get("g") or [""] * groupes))
                   + f'<th scope="row" style="padding-left:{retrait_px}px">{e(r["l"] or "Sous-total")}</th>'
                   + "".join(f'<td{droite[val(c)]}>{e(c or "")}</td>' for c in r["c"]) + "</tr>")
    titre = e(t.get("titre") or "Tableau du document")
    mentions = [t.get("sous"), t.get("u") if not t["h"] or t.get("u") != t["h"][0] else None, "titre lu sur l’image de la page" if t.get("image") else None]
    legende = " · ".join([f"<b>{titre}</b>", *(e(x) for x in mentions if x)])
    return (f'<figure class="tab"><figcaption>{legende}</figcaption>'
            f'<div class="tab-cadre" tabindex="0" role="region" aria-label="{titre}"><table>{tete}<tbody>{lignes}</tbody></table></div></figure>')


def phrase(p: dict) -> str:
    """La citation, avec le debut (`qd`) ou la fin (`qs`) de sa phrase quand un changement de page la coupe."""
    texte = ""
    for bout in ((p.get("qd") or [""])[0], p.get("quote") or "", (p.get("qs") or [""])[0]):
        bout = bout.strip()
        texte += (" " if texte and bout and bout[0] not in ",.…)" else "") + bout
    return texte


def pages_de(p: dict) -> str:
    n = [x for x in ((p.get("qd") or [0, 0])[1], p.get("page"), (p.get("qs") or [0, 0])[1]) if x]
    return "" if not p.get("page") else f", p. {e(n[0])}" + (f"-{e(n[-1])}" if len(n) > 1 else "")


def citer(corpus: Corpus, p: dict) -> str:
    """La citation ; prise dans un tableau : ses lignes, avec colonnes et unite, et le tableau entier a deplier."""
    if not p.get("quote"):
        return ""
    ref = next((x for x in p.get("tb") or [] if x["r"] == "citation" and x.get("l") and x["t"] in corpus.tableaux), None)
    if ref is None:
        return f"<blockquote>{e(phrase(p))}</blockquote>"
    t = corpus.tableaux[ref["t"]]
    if len(ref["l"]) >= len(t["r"]):
        return tableau(t, ref["l"])
    return (tableau(t, ref["l"], seules=True) + f'<details class="repli"><summary><span class="repli-t">Tout le tableau ({len(t["r"])} lignes)</span></summary>'
            + tableau(t, ref["l"]) + "</details>")


def passage(corpus: Corpus, p: dict) -> str:
    """Une fiche qui ne compte pas seule : titre, citation, document. Son ancienne adresse (#identifiant) y mene encore."""
    page, jour = pages_de(p), e(date_fr(p.get("date")) or "")
    citation = citer(corpus, p)
    return (f'<li id="{e(p.get("id"))}"><b>{e(p.get("title"))}</b>{citation}'
            f'<span class="muted">{lien(p.get("url"), e(p.get("src") or "Source"))}{page}{f", {jour}" if jour else ""}</span></li>')


def rattachees(corpus: Corpus, p: dict) -> str:
    toutes, corps = corpus.rattachees.get(p.get("id"), []), ""
    for titre, liste in (("La même mesure", [q for q in toutes if q["ro"] == "reprise"]),
                         ("Comprises dans cette mesure", [q for q in toutes if q["ro"] != "reprise"])):
        if liste:
            corps += f'<h4>{titre}</h4><ul class="passages">{"".join(passage(corpus, q) for q in liste)}</ul>'
    if not corps:
        return ""
    return (f'<details class="repli"><summary><span class="repli-t"><span>Autres passages de ses documents</span><span class="comptes">'
            f'<span><b>{len(toutes)}</b></span></span></span></summary>{corps}'
            '<p class="muted">Comptés une seule fois, avec cette proposition.</p></details>')


def dans_document(corpus: Corpus, p: dict) -> str:
    """Bouton vers le document ou la citation est entouree : celui que cite la fiche, sinon le premier qui la porte."""
    cles = corpus.programmes.get(p.get("id")) or []
    cle = next((c for c in cles if corpus.lisibles.get(str(p.get("url") or "").split("#")[0]) == c), cles[0] if cles else None)
    return f'<a class="bouton" href="/programme/{e(cle)}?proposition={e(p["id"])}">Dans le document</a>' if cle else ""


def fiche(corpus: Corpus, p: dict, sujet: bool = True, sur: str | None = None) -> str:
    """`sur` : sous-theme de la page qui montre la fiche, pour que « Voir sur la carte » garde ce sujet."""
    badge = BADGES.get(p.get("badge"))
    if p.get("badge") == "non_relue":
        if (p.get("lec") or {}).get("val"):
            badge = "Validation humaine enregistrée"
        elif p.get("dv"):
            badge = "Résumé validé"
    source = lien(p.get("url"), e(p.get("src") or "Source"))
    page = pages_de(p)
    jour = date_fr(p.get("date"))
    marque = f'<span class="badge">{e(badge)}</span>' if badge else ""
    details = f"{source}{page}{f', {e(jour)}' if jour else ''}{marque}"
    s = p.get("st")
    if sujet and s in corpus.par_sous:
        details += f' · Sujet : <a href="{e(corpus.adresse_sous(s))}">{e(corpus.sous[s]["label"])}</a>'
    citation = citer(corpus, p)
    resume = (p.get("desc") or "").strip()

    def normalise(t):
        return " ".join((t or "").casefold().replace("’", "'").split()).strip(' «»“".;:')

    identique = resume and normalise(resume) == normalise(phrase(p)) != normalise(p.get("title"))
    if citation and not identique:
        citation = f'<details class="repli"><summary><span class="repli-t">Lire la citation</span></summary>{citation}</details>'
    if resume and not identique and normalise(resume) != normalise(p.get("title")):
        origine = {"modele": "Résumé automatique", "campagne": "Résumé de la campagne"}.get(p.get("ds"), "Résumé")
        if p.get("dv"):
            origine += ", revu par une personne"
        citation = f'<p><span class="muted">{origine}</span><br>{e(resume)}</p>{citation}'
    carte = f'data-prop="{e(p.get("id"))}" href="/#carte?sujet={e(sur)}&amp;proposition={e(p.get("id"))}"' if sur else f'href="/#carte?proposition={e(p.get("id"))}"'
    suite = reponses(corpus, p)
    return (f"<article id=\"{e(p.get('id'))}\"><h3>{e(p.get('title'))}</h3>{citation}<p class=\"pied\">"
            f'<span class="source">{details}</span>{dans_document(corpus, p)}<a class="bouton" {carte}>Voir sur la carte</a>'
            f"</p>{rattachees(corpus, p)}{voisins(corpus, p) if suite is None else suite}</article>")


def retrait(corpus: Corpus, cid: str) -> str:
    c = corpus.candidats[cid]
    if c.get("status") != "retire":
        return ""
    r = c.get("retrait") or {}
    jour = date_fr(r.get("date"))
    soutien = corpus.candidats.get(r.get("soutien"), {}).get("name")
    texte = "Candidature retirée" + (f" le {jour}" if jour else "") + (f", en soutien à {soutien}" if soutien else "")
    return f'<p class="retrait">{lien(r.get("source_url"), e(texte))}. Ses propositions restent consultables.</p>'


def entete(corpus: Corpus, cid: str, chiffres: list[tuple[int, str]]) -> str:
    c = corpus.candidats[cid]
    parti = c.get("movement") or c.get("party_short") or ""
    out = f'<div class="tete">{etoile()}<h1>{e(c["name"])}</h1>'
    if parti:
        out += f"<p>{e(parti)}</p>"
    out += '<ul class="chiffres">' + "".join(
        f'<li><b>{nb(n)}</b><span>{mot}{"s" if n > 1 else ""}</span></li>' for n, mot in chiffres) + "</ul></div>"
    return out + retrait(corpus, cid)


def carte_declare(d: dict) -> str:
    """Candidat declare sans proposition publiee : nom, parti, texte repere et source de la declaration. Ni etoile ni
    couleur : l'etoile designe un candidat place sur la carte."""
    liens = []
    if d.get("programme"):
        texte = (f"Programme de {d['ancien']}" if d.get("ancien")
                 else "Communiqué de candidature" if d.get("nature") == "communique" else "Programme")
        liens.append(lien(d["programme"], e(texte)))
    r = d.get("retrait")
    if r:
        jour = date_fr(r.get("date"))
        liens.append(lien(r.get("source_url"), e("Candidature retirée" + (f" le {jour}" if jour else ""))))
    elif d.get("source"):
        liens.append(lien(d["source"], "Source de la candidature"))
    return (f'<li><b>{e(d["name"])}</b><span class="muted">{e(d.get("party"))}</span>'
            f'<span class="liens">{" · ".join(liens)}</span></li>')


def sans_proposition(declares: list[dict]) -> str:
    """Deux listes : texte repere mais pas encore lu, et aucun programme trouve."""
    out = ""
    reperes = [d for d in declares if d.get("programme")]
    rien = [d for d in declares if not d.get("programme")]
    if reperes:
        out += (f'<h2>Programme repéré, pas encore lu ({len(reperes)})</h2><p class="muted">Ces candidats déclarés ont publié '
                'un programme ou un texte de campagne que nous n’avons pas encore lu : ils ne sont pas sur la carte.</p>'
                f'<ul class="declares">{"".join(map(carte_declare, reperes))}</ul>')
    if rien:
        jour = date_fr(max((d.get("verifie_le") or "" for d in rien), default=""))
        out += (f'<h2>Aucun programme trouvé ({len(rien)})</h2><p class="muted">Candidats déclarés pour lesquels nous n’avons '
                f'trouvé aucun texte de programme{f" (recherche du {e(jour)})" if jour else ""}. Vous en connaissez un ? '
                '<a href="/#contribuer">Signalez-le-nous</a>.</p>'
                f'<ul class="declares">{"".join(map(carte_declare, rien))}</ul>')
    return out


def page_liste(corpus: Corpus, adresse: str | None) -> str:
    def ligne(cid: str) -> str:
        c = corpus.candidats[cid]
        jauge = "" if cid in retires else f'<span class="jauge"><i style="width:{100 * corpus.total(cid) / plus:.0f}%"></i></span>'
        return (f'<li {teinte(c)}><a href="{RACINE}{e(cid)}">{etoile()}<span><b>{e(c["name"])}</b>'
                f'<span class="muted">{e(c.get("party_short"))}</span></span><span class="muted">{nb(corpus.total(cid))}</span>'
                f'{jauge}</a></li>')
    en_lice = [i for i, c in corpus.candidats.items() if c.get("status") != "retire"]
    retires = [i for i in corpus.candidats if i not in en_lice]
    # jauge a l'echelle des candidats en lice : une candidature retiree tres fournie ecraserait toutes les autres
    plus = max(map(corpus.total, en_lice), default=1)
    corps = ('<div class="tete"><h1>Les programmes des candidats à la présidentielle 2027</h1>'
             '<p>Candidats par ordre alphabétique, avec le nombre de propositions tirées de leurs documents. Chacune est citée '
             'mot pour mot.</p></div>'
             f'<ul class="grille candidats">{"".join(map(ligne, en_lice))}</ul>')
    corps += f'<p><a class="bouton" href="{THEMES}">Voir les propositions thème par thème →</a></p>'
    corps += sans_proposition([d for d in corpus.sans if not d.get("retrait")])
    partis = [d for d in corpus.sans if d.get("retrait")]
    if retires or partis:
        corps += '<h2>Candidatures retirées</h2>'
        if retires:
            corps += f'<ul class="grille candidats">{"".join(map(ligne, retires))}</ul>'
        if partis:
            corps += f'<ul class="declares">{"".join(map(carte_declare, partis))}</ul>'
    haut = fil(("/", "Constellation"), (None, "Candidats")) + '<a class="bouton" href="/">Sur la carte</a>'
    return gabarit("Programmes des candidats à la présidentielle 2027, candidat par candidat",
                   f"Les propositions de {len(corpus.candidats)} candidats à la présidentielle 2027, citées depuis leurs programmes "
                   "avec le lien vers la source.", RACINE, adresse, haut, corps, corpus.genere)


def page_candidat(corpus: Corpus, cid: str, adresse: str | None) -> str:
    c, themes, total = corpus.candidats[cid], corpus.themes_de(cid), corpus.total(cid)
    docs = sorted((s for s in corpus.sources if s.get("c") == cid and s.get("n")), key=lambda s: -s["n"])
    chiffres = [(total, "proposition"), (len(themes), "thème")] + ([(len(docs), "document")] if docs else [])
    plus = max(len(corpus.props[cid][t]) for t in themes)
    corps = entete(corpus, cid, chiffres)
    corps += '<ul class="grille" id="themes">' + "".join(
        f'<li><a href="#{e(t)}">{picto(corpus, t)}<span>{e(corpus.themes[t])}</span>'
        f'<span class="n">{nb(len(corpus.props[cid][t]))}</span>'
        f'<span class="jauge"><i style="width:{100 * len(corpus.props[cid][t]) / plus:.0f}%"></i></span></a></li>'
        for t in themes) + "</ul>"
    for t in themes:
        liste = corpus.props[cid][t]
        corps += (f'<section id="{e(t)}"><h2>{picto(corpus, t)}{e(corpus.themes[t])}<a class="retour" href="#themes">↑ Thèmes</a></h2>'
                  + "".join(fiche(corpus, p) for p in liste[:PAR_THEME]))
        tout = f"Les {nb(len(liste))} propositions" if len(liste) > PAR_THEME else "La page du thème"
        corps += f'<p><a class="bouton" href="{RACINE}{e(cid)}/{e(t)}">{tout} : {e(corpus.themes[t])} →</a></p></section>'
    for role, titre, note in (
            ("a_classer", "Propositions pas encore classées", "Elles rejoindront un thème, la carte et les positions après leur classement."),
            ("sans_mesure", "Passages sans mesure précise", "Principes, constats ou objectifs sans mesure : ni sur la carte, ni dans les positions.")):
        liste = corpus.a_part.get(cid, {}).get(role)
        if liste:
            corps += (f'<details class="repli" id="{role.replace("_", "-")}"><summary><span class="repli-t"><span>{titre}</span>'
                      f'<span class="comptes"><span><b>{len(liste)}</b></span></span></span></summary><p class="muted">{note}</p>'
                      f'<ul class="passages">{"".join(passage(corpus, q) for q in liste)}</ul></details>')
    if docs:
        def lire(s: dict) -> str:
            cle = corpus.lisibles.get(str(s.get("url") or "").split("#")[0])
            return f' <a href="/programme/{e(cle)}">Lire avec ses propositions</a>' if cle else ""
        corps += f'<h2>Documents lus ({nb(len(docs))})</h2><ul class="docs">' + "".join(
            f'<li>{lien(s.get("url"), e(s.get("titre") or s.get("url") or "Document sans titre"))} <span class="muted">'
            f'{e(date_fr(s.get("date")))}{" · " if date_fr(s.get("date")) else ""}{pluriel(s["n"])}</span>{lire(s)}</li>'
            for s in docs) + "</ul>"
    return gabarit(f"Programme de {c['name']} pour la présidentielle 2027",
                   f"{pluriel(total)} de {c['name']}, citées mot pour mot avec le lien vers la source, sur {pluriel(len(themes), 'thème')}.",
                   RACINE + cid, adresse, barre(corpus, cid), corps, corpus.genere, teinte(c))


def page_theme(corpus: Corpus, cid: str, t: str, adresse: str | None) -> str:
    c, liste, theme = corpus.candidats[cid], corpus.props[cid][t], corpus.themes[t]
    corps = (f'<div class="tete">{picto(corpus, t)}<h1>{e(theme)}</h1>'
             '<p class="muted">Rangées d’après leur place dans le programme : titre de mise en avant (« priorités », « mesure phare »…), répétitions, précision. Poids à valider, <a href="/#methode">voir la méthode</a>.</p></div>'
             + retrait(corpus, cid))
    corps += f'<section><h2>{etoile()}<a href="{RACINE}{e(cid)}">{e(c["name"])}</a><span class="muted">{pluriel(len(liste))}</span></h2>'
    corps += "".join(fiche(corpus, p) for p in liste) + "</section>"
    corps += f'<p><a class="bouton" href="{THEMES}{e(t)}">{e(theme)} : ce que proposent les autres candidats →</a></p>'
    autres = [x for x in corpus.themes_de(cid) if x != t]
    if autres:
        corps += '<h2>Autres thèmes</h2><ul class="themes">' + "".join(
            f'<li><a href="{RACINE}{e(cid)}/{e(x)}">{picto(corpus, x)}{e(corpus.themes[x])}</a></li>' for x in autres) + "</ul>"
    return gabarit(f"{theme} : les propositions de {c['name']} (présidentielle 2027)",
                   f"{pluriel(len(liste))} de {c['name']} sur le thème « {theme} », citées mot pour mot avec leur source.",
                   f"{RACINE}{cid}/{t}", adresse, barre(corpus, cid, t), corps, corpus.genere, teinte(c))


def barre_theme(corpus: Corpus, t: str | None = None) -> str:
    etapes = [("/", "Constellation")]
    etapes += [(None, "Thèmes")] if t is None else [(THEMES, "Thèmes"), (None, e(corpus.themes[t]))]
    carte = "/" if t is None else f"/#carte?themes={e(t)}"
    return f'{fil(*etapes)}<a class="bouton" href="{carte}">Sur la carte</a>'


def page_themes(corpus: Corpus, adresse: str | None) -> str:
    lignes = []
    for t in corpus.themes_traites():
        qui = [c for c in corpus.candidats if t in corpus.props[c]]
        n = sum(len(corpus.props[c][t]) for c in qui)
        lignes.append(f'<li><a href="{THEMES}{e(t)}">{picto(corpus, t)}<span>{e(corpus.themes[t])}</span>'
                      f'<span class="n">{nb(n)}</span></a></li>')
    corps = ('<div class="tete"><h1>Les thèmes de la présidentielle 2027</h1><p>Chaque thème rassemble ce que proposent les '
             'candidats, cité mot pour mot depuis leurs programmes.</p></div>'
             f'<ul class="grille">{"".join(lignes)}</ul>')
    return gabarit("Les thèmes de la présidentielle 2027 : que proposent les candidats ?",
                   f"{len(lignes)} thèmes (économie, retraites, immigration, écologie…) : ce que proposent les candidats à la "
                   "présidentielle 2027, cité depuis leurs programmes avec le lien vers la source.",
                   THEMES, adresse, barre_theme(corpus), corps, corpus.genere)


def page_theme_commun(corpus: Corpus, t: str, adresse: str | None) -> str:
    """Un theme chez tous les candidats : ordre alphabetique, les candidatures retirees a la fin. Aucune position."""
    theme = corpus.themes[t]
    qui = [c for c in corpus.candidats if t in corpus.props[c]]
    en_lice = [c for c in qui if corpus.candidats[c].get("status") != "retire"]
    retires = [c for c in qui if c not in en_lice]

    def bloc(cid: str) -> str:
        c, liste = corpus.candidats[cid], corpus.props[cid][t]
        reste = len(liste) - PAR_CANDIDAT
        plus = (f'<p><a class="bouton" href="{RACINE}{e(cid)}/{e(t)}">Les {nb(len(liste))} propositions de {e(c["name"])} sur ce thème →</a></p>'
                if reste > 0 else f'<p><a href="{RACINE}{e(cid)}/{e(t)}">La page de {e(c["name"])} sur ce thème →</a></p>')
        return (f'<section {teinte(c)}><h2>{etoile()}<a href="{RACINE}{e(cid)}">{e(c["name"])}</a>'
                f'<span class="muted">{pluriel(len(liste))}</span></h2>'
                + "".join(fiche(corpus, p) for p in liste[:PAR_CANDIDAT]) + plus + "</section>")
    total = sum(len(corpus.props[c][t]) for c in qui)
    corps = (f'<div class="tete">{picto(corpus, t)}<h1>{e(theme)}</h1>'
             f'<p>{pluriel(total)} de {pluriel(len(qui), "candidat")}, citées mot pour mot</p>'
             f'<p class="muted">Jusqu’à {PAR_CANDIDAT} propositions par candidat, selon leur place dans les documents lus. '
             '<a href="/#methode">Comment sont-elles classées ?</a>'
             ' Une absence ne veut pas dire que le candidat n’a rien proposé : seuls les documents lus sont pris en compte.</p></div>')
    sujets = corpus.sous_de(t)
    if sujets:
        corps += f'<h2>Sujets précis</h2><ul class="themes">{liens_sujets(corpus, sujets)}</ul>'
    corps += "".join(map(bloc, en_lice))
    if retires:
        corps += '<h2>Candidatures retirées</h2>' + "".join(map(bloc, retires))
    autres = [x for x in corpus.themes_traites() if x != t]
    if autres:
        corps += '<h2>Autres thèmes</h2><ul class="themes">' + "".join(
            f'<li><a href="{THEMES}{e(x)}">{picto(corpus, x)}{e(corpus.themes[x])}</a></li>' for x in autres) + "</ul>"
    return gabarit(f"{theme} : que proposent les candidats à la présidentielle 2027 ?",
                   f"{pluriel(total)} sur le thème « {theme} » de {pluriel(len(qui), 'candidat')} à la présidentielle 2027, "
                   "citées mot pour mot avec le lien vers la source.",
                   THEMES + t, adresse, barre_theme(corpus, t), corps, corpus.genere)


def liens_sujets(corpus: Corpus, sujets: list[str]) -> str:
    return "".join(f'<li><a href="{e(corpus.adresse_sous(s))}">{e(corpus.sous[s]["label"])} '
                   f'<span class="muted">{nb(sum(map(len, corpus.par_sous[s].values())))}</span></a></li>' for s in sujets)


def rayon(p: dict, pas: float) -> float:
    return max(1.3, pas * (0.45 + 0.45 * min(importance(p), 100) / 100))


def cadran(corpus: Corpus, s: str) -> str:
    """Qui parle du sujet : une etoile par candidat sur un cercle, dans l'ordre alphabetique, un point par proposition. La
    place ne dit rien. Sur petit ecran, les memes en rangees."""
    groupes = corpus.par_sous[s]
    qui = [c for c in corpus.candidats if c in groupes]
    qui.sort(key=lambda c: corpus.candidats[c].get("status") == "retire")  # tri stable : retires a la fin
    n, nmax = len(qui), max(len(groupes[c]) for c in qui)
    R, cx, cy = 235, 400, 340
    amas = min(64.0, math.pi * R / n * 1.08)  # place disponible par candidat, la meme pour tous
    pas = min(7.5, max(2.2, (amas - 14) / math.sqrt(nmax)))
    etoiles, rangees = "", ""
    for i, cid in enumerate(qui):
        c, liste = corpus.candidats[cid], groupes[cid]
        a = -math.pi / 2 + 2 * math.pi * i / n
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        dehors = 14 + pas * math.sqrt(len(liste)) + 12
        tx, ty = cx + (R + dehors) * math.cos(a), cy + (R + dehors) * math.sin(a)
        ancre = "middle" if abs(math.cos(a)) < .3 else "start" if math.cos(a) > 0 else "end"
        grains = ""
        for j, p in enumerate(liste):
            d, b = 13 + pas * math.sqrt(j + .6), j * 2.39996  # en spirale autour de l'etoile (angle d'or)
            grains += (f'<a href="#{e(p.get("id"))}"><circle class="grain" cx="{x + d * math.cos(b):.1f}" cy="{y + d * math.sin(b):.1f}" '
                       f'r="{rayon(p, pas):.1f}"><title>{e(p.get("title"))}</title></circle></a>')
        retire = c.get("status") == "retire"
        nom = e(c.get("last_name") or c["name"]) + (" (retrait)" if retire else "")
        couleur = teinte(c).replace('class="coul"', 'class="coul retire"', 1) if retire else teinte(c)
        etoiles += (f'<g data-c="{e(cid)}" {couleur}>'
                    f'<line class="brin" x1="{cx + 70 * math.cos(a):.1f}" y1="{cy + 70 * math.sin(a):.1f}" '
                    f'x2="{x - 12 * math.cos(a):.1f}" y2="{y - 12 * math.sin(a):.1f}"/>{grains}'
                    f'<a href="#c-{e(cid)}" aria-label="{e(c["name"])}, {pluriel(len(liste))}">'
                    f'<path class="astre" transform="translate({x:.1f} {y:.1f})" d="{ETOILE}"/>'
                    f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{ancre}">{nom} <tspan class="n">{len(liste)}</tspan></text></a></g>')
        petits = "".join(f'<i style="width:{2 * rayon(p, 5.5):.1f}px;height:{2 * rayon(p, 5.5):.1f}px"></i>' for p in liste)
        rangees += (f'<li data-c="{e(cid)}" {teinte(c)}><a href="#c-{e(cid)}">{etoile()}<span>{e(c["name"])}</span>'
                    f'<span class="muted">{len(liste)}</span><span class="grains">{petits}</span></a></li>')
    lignes = [""]
    for mot in corpus.sous[s]["label"].split():
        if len(lignes[-1]) + len(mot) > 16 and lignes[-1]:
            lignes.append("")
        lignes[-1] = (lignes[-1] + " " + mot).strip()
    centre = "".join(f'<text class="centre" x="{cx}" y="{cy + (i - (len(lignes) - 1) / 2) * 23 + 6:.0f}" text-anchor="middle">{e(x)}</text>'
                     for i, x in enumerate(lignes))
    return (f'<div class="ciel" data-sujet="{e(s)}"><svg class="cadran" viewBox="-50 0 900 680" role="group" aria-label="Qui parle de ce sujet">'
            f'{etoiles}{centre}</svg><ul class="rangees">{rangees}</ul>'
            '<p class="legende">Une étoile par candidat, un point par proposition, plus gros selon sa place dans le programme. '
            'L’ordre autour du sujet est alphabétique : la position ne veut rien dire.</p></div>')


def page_sous_theme(corpus: Corpus, s: str, adresse: str | None) -> str:
    """Un sujet chez tous les candidats : memes regles que la page d'un theme ; le reste des propositions est replie."""
    t, nom, groupes = corpus.sous[s]["t"], corpus.sous[s]["label"], corpus.par_sous[s]
    qui = [c for c in corpus.candidats if c in groupes]
    en_lice = [c for c in qui if corpus.candidats[c].get("status") != "retire"]
    retires = [c for c in qui if c not in en_lice]

    def bloc(cid: str) -> str:
        c, liste = corpus.candidats[cid], groupes[cid]
        reste = liste[PAR_CANDIDAT:]
        plus = (f'<details><summary>{"L’autre proposition" if len(reste) == 1 else f"Les {nb(len(reste))} autres propositions"} '
                f'de {e(c["name"])}</summary>{"".join(fiche(corpus, p, False, s) for p in reste)}</details>' if reste else "")
        return (f'<section id="c-{e(cid)}" data-c="{e(cid)}" {teinte(c)}><h2>{etoile()}<a href="{RACINE}{e(cid)}">{e(c["name"])}</a>'
                f'<span class="muted">{pluriel(len(liste))}</span></h2>'
                + "".join(fiche(corpus, p, False, s) for p in liste[:PAR_CANDIDAT]) + plus + "</section>")
    total = sum(map(len, groupes.values()))
    theme = corpus.themes[t]
    corps = (f'<div class="tete">{picto(corpus, t)}<h1>{e(nom)}</h1>'
             f'<p>{pluriel(total)} de {pluriel(len(qui), "candidat")}, citées mot pour mot · thème '
             f'<a href="{THEMES}{e(t)}">{e(theme)}</a></p>'
             '<p class="muted">Le classement par sujet est automatique. Les chiffres indiquent le nombre de propositions '
             'dans les documents lus, quel que soit l’avis exprimé.'
             ' Une absence ne veut pas dire que le candidat n’a rien proposé : seuls les documents lus sont pris en compte.</p></div>')
    corps += cadran(corpus, s)
    corps += "".join(map(bloc, en_lice))
    if retires:
        corps += '<h2>Candidatures retirées</h2>' + "".join(map(bloc, retires))
    autres = [x for x in corpus.sous_de(t) if x != s]
    if autres:
        corps += f'<h2>Autres sujets du thème</h2><ul class="themes">{liens_sujets(corpus, autres)}</ul>'
    barre_haut = (fil(("/", "Constellation"), (THEMES, "Thèmes"), (f"{THEMES}{e(t)}", e(theme)), (None, e(nom)))
                  + f'<a class="bouton" href="/#carte?sujet={e(s)}">Sur la carte</a>')
    corps += f'<script src="{SCRIPT_SUJET}" defer></script>'  # revenir a sa carte, croiser des candidats
    return gabarit(f"{nom} : que proposent les candidats à la présidentielle 2027 ?",
                   f"{pluriel(total)} sur « {nom} » de {pluriel(len(qui), 'candidat')} à la présidentielle 2027, "
                   "citées mot pour mot avec le lien vers la source.",
                   corpus.adresse_sous(s), adresse, barre_haut, corps, corpus.genere)


def page_confidentialite(adresse: str | None) -> str:
    """Page de confidentialite de l'extension de navigateur (extension_2027.py), que les magasins demandent. Chaque phrase dit ce que le code fait :
    la relire avant toute permission, tout site ou tout envoi ajoute a l'extension. Ni recherche, ni mesure d'audience, ni entree au plan du site."""
    sites = ", ".join(s for s in SITES_EXTENSION if s != "lcp.fr")
    pdf = ", ".join(HOTES_PDF)
    canonique = f'<link rel="canonical" href="{e(adresse.rstrip("/") + CONFIDENTIALITE)}">\n' if adresse else ""
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Confidentialité de l’extension de navigateur | Atlas des programmes 2027</title>
<meta name="description" content="Ce que l’extension de navigateur de l’Atlas des programmes lit, et ce qu’elle ne fait pas : elle n’envoie rien de ce que vous faites.">
<meta name="robots" content="noindex">
{canonique}{THEME_TETE}
<link rel="stylesheet" href="/web/constellation/polices.css">
<style>{STYLE}</style>
</head>
<body>
{bandeau(CONFIDENTIALITE)}
<main>
<div class="tete"><h1>Confidentialité de l’extension de navigateur</h1><p>« Atlas des programmes 2027 ». Version du 1er janvier 2027.</p></div>
<p><b>En bref : l’extension n’envoie rien de ce que vous lisez ou faites, n’en garde rien et ne vous suit pas.</b> Elle travaille avec des données de l’Atlas rangées sur votre appareil, les mêmes pour tout le monde.</p>
<h2>À quoi elle sert</h2>
<p>À une seule chose : lire les programmes sur les sites des candidats à l’élection présidentielle de 2027, avec les repères de l’Atlas. Sur une page qu’elle connaît, elle entoure les propositions déjà relevées par l’Atlas ; un clic ouvre leur fiche dans le panneau latéral du navigateur.</p>
<h2>Votre choix d’activation</h2><p>À partir de la version 1.2.2, l’analyse locale des pages et la vérification des données distantes restent désactivées tant que vous n’avez pas donné votre accord explicite dans le menu de l’extension. Vous pouvez retirer cet accord à tout moment au même endroit ; ce choix reste sur votre appareil. Les versions bêta antérieures ne comportaient pas cette étape supplémentaire.</p><h2>Ce qu’elle lit</h2>
<ul>
<li><b>L’adresse et le texte des pages de ces sites seulement :</b> {sites}, et une page de lcp.fr. L’adresse lui dit si la page est connue. Le texte lui sert à y retrouver les citations. Si la page n’est pas connue, son texte n’est pas lu.</li>
<li><b>Vos gestes sur les passages entourés</b> (pointer, cliquer, choisir au clavier), pour savoir quelle fiche montrer.</li>
<li><b>Les programmes en PDF que vous ouvrez dans l’extension,</b> chez ceux qui les publient : {pdf}. Votre navigateur demande le document directement à ce site, comme si vous l’ouvriez vous-même : ce site voit cette demande, l’Atlas non.</li>
</ul>
<p>Tout cela reste dans la mémoire du navigateur, le temps d’afficher la page et le panneau. Rien n’est transmis à l’Atlas, au candidat ni à personne d’autre.</p>
<h2>Ce qu’elle télécharge</h2>
<p>Les données publiques de l’Atlas (propositions, citations, sujets, axes) changent plus souvent que l’extension. Après activation (à partir de la version 1.2.2), elle demande donc à atlasdesprogrammes.fr s’il y en a de nouvelles : au démarrage du navigateur, toutes les six heures quand il est ouvert, et quand vous cliquez sur « Actualiser ».</p>
<ul>
<li><b>C’est toujours la même demande,</b> à deux adresses fixes : un petit fichier qui donne la date des données, puis, si elles ont changé, toutes les données d’un coup, pour tous les candidats.</li>
<li><b>Elle ne dépend jamais d’une page que vous ouvrez,</b> et ne dit ni quel site, ni quel candidat, ni quel programme vous consultez. Elle part sans cookie, sans identifiant et sans adresse de page.</li>
<li><b>Comme pour toute visite d’un site,</b> notre serveur reçoit l’adresse IP et les informations techniques que le navigateur joint à une demande, dont l’identifiant public de l’extension, le même pour tous. Des journaux techniques ordinaires peuvent en garder la trace. Elles ne servent pas à vous suivre.</li>
<li><b>Ces données restent sur votre appareil,</b> avec la date de la dernière vérification. Elles sont contrôlées avant d’être utilisées et ne contiennent aucun programme à exécuter. Elles disparaissent avec l’extension.</li>
</ul>
<h2>Ce qu’elle ne fait pas</h2>
<ul>
<li>Elle n’envoie aucune donnée sur vous ou sur ce que vous lisez. Sa politique de sécurité ne lui permet de joindre que l’adresse des données de l’Atlas et les sites des PDF nommés plus haut.</li>
<li>Elle n’enregistre aucun historique de lecture, aucune préférence politique, aucun cookie ni identifiant personnel. Seul votre choix local d’activation est conservé comme préférence.</li>
<li>Elle ne mesure pas son usage et n’affiche aucune publicité.</li>
<li>Elle ne lit pas ce que vous écrivez dans les formulaires et ne répond pas aux demandes de cookies à votre place.</li>
<li>Elle n’agit sur aucun autre site, et ne connaît ni votre historique ni l’adresse de vos autres onglets.</li>
</ul>
<h2>Ce que votre navigateur annonce</h2>
<p>À l’installation, il prévient que l’extension peut lire et modifier les données de ces sites. C’est exact : il faut lire le texte pour y retrouver une citation, et ajouter un contour pour l’entourer. Les mots et les balises du site ne sont pas changés. Sur ces sites et sur atlasdesprogrammes.fr, les liens vers un PDF déjà connu de l’Atlas peuvent ouvrir son lecteur annoté, dans l’onglet demandé ; aucun lien inconnu ni téléchargement n’est intercepté. Deux autres autorisations servent à ouvrir le panneau latéral et à vérifier les données à heure fixe. Pour un PDF, il vous demande votre accord la première fois, site par site ; vous pouvez le retirer dans les réglages de l’extension.</p>
<h2>Les liens que vous ouvrez</h2>
<p>Un lien ne s’ouvre que si vous cliquez. Vous êtes alors sur un site ordinaire, avec ses propres règles : celui du candidat, ou l’Atlas, dont les règles sont dans les <a href="/#mentions">mentions légales</a>. Le miroir ouvre de la même façon la page d’un second candidat que vous avez choisi.</p>
<h2>Installation et mises à jour</h2>
<p>Les versions bêta peuvent être installées manuellement ; les versions distribuées par le magasin d’extensions de votre navigateur suivent ses règles. Il nous donne des nombres globaux, comme le nombre d’installations, sans dire qui l’utilise. Les données de l’Atlas, elles, se mettent à jour entre deux versions ; ajouter un site à la liste demande une nouvelle version.</p>
<h2>Usage limité des données</h2>
<p>L’usage des informations auxquelles l’extension accède respecte le règlement du Chrome Web Store sur les données des utilisateurs, y compris ses exigences d’usage limité. Elles ne sont ni vendues, ni transmises, ni utilisées pour autre chose que l’affichage décrit ci-dessus.</p>
<h2>Qui en répond</h2>
<p>L’éditeur de l’Atlas des programmes : <a href="mailto:contact@atlasdesprogrammes.fr">contact@atlasdesprogrammes.fr</a>, <a href="/#mentions">mentions légales</a>. L’Atlas est un projet indépendant, sans lien avec un candidat, un parti, un média ou une institution. Les sites des candidats ne participent pas à cette extension. Si elle devait un jour lire ou envoyer autre chose, cette page serait changée et datée avant.</p>
<h2 lang="en">In English</h2>
<p lang="en">This extension outlines, on the listed French presidential candidates’ websites, the proposals already recorded by the Atlas, and shows their details in the browser side panel. Starting with version 1.2.2, local analysis and remote data checks are disabled until you explicitly opt in through the extension menu. You can withdraw that choice at any time using the same menu; it is stored only on your device. Prior beta versions did not have this additional step. It reads the address and text of those pages locally, only to find the quotations. On the listed websites and atlasdesprogrammes.fr, only clicks on already catalogued PDF programme links may be redirected to the extension viewer, preserving the requested tab. Unknown links and downloads are untouched. When you open a PDF programme, your browser requests it directly from its publisher, after asking for your permission. After activation (version 1.2.2 onwards), at browser start-up and every six hours, never because of a page you visit, it checks atlasdesprogrammes.fr for a newer copy of the Atlas public data: one identical file for all users, requested without cookies or identifiers. Ordinary server logs may record that request, with your IP address. No reading history, page content, political preference, cookies or personal identifiers are stored, transmitted, shared or sold by the extension. The local activation choice is the only preference stored. The use of information it accesses complies with the Chrome Web Store User Data Policy, including the Limited Use requirements.</p>
</main>
</body>
</html>
"""


def pages(export: dict, adresse: str | None = None, dessins: dict[str, str] | None = None, corpus: Corpus | None = None) -> dict[str, str]:
    """Toutes les pages : chemin publie -> HTML. `adresse` : adresse canonique du site, terminee par /.
    `dessins` : pictos des themes (`pictos(page)`). `corpus` : celui de l'export s'il est deja construit."""
    corpus = corpus or Corpus(export, dessins)
    if not corpus.candidats:
        return {}
    out = {RACINE: page_liste(corpus, adresse)}
    for cid in corpus.candidats:
        out[RACINE + cid] = page_candidat(corpus, cid, adresse)
        for t in corpus.themes_de(cid):
            out[f"{RACINE}{cid}/{t}"] = page_theme(corpus, cid, t, adresse)
    out[THEMES] = page_themes(corpus, adresse)
    for t in corpus.themes_traites():
        out[THEMES + t] = page_theme_commun(corpus, t, adresse)
        for s in corpus.sous_de(t):
            out[corpus.adresse_sous(s)] = page_sous_theme(corpus, s, adresse)
    return out


def chemins(export: dict) -> list[str]:
    corpus = Corpus(export)
    return corpus.chemins() if corpus.candidats else []
