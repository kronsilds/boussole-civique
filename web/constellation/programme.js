"use strict";
// ---------- /programme/<document> : lire un programme avec ses propositions en contour, seul ou en miroir ----------
// La fiche, les règles de comparaison (relation, camps, silences) et les mots des axes sont ceux de la carte : ses scripts et ses
// feuilles de style sont chargés tels quels, rien n'est recopié ici. Une couleur dit la relation entre deux
// réponses, jamais une position ; elle est toujours doublée d'un signe et de ses mots.
(() => {
  const main = $("programme");
  if (!main) return;
  const DOUX = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  const PETIT = matchMedia("(max-width: 860px)"), TELEPHONE = PETIT.matches;
  // Un iPhone peut perdre un défilement animé lancé juste après un saut, ou quand la zone reçoit le focus (défauts WebKit 263808 et 239605) :
  // au doigt, on va droit à la place, puis on vérifie qu'on y est.
  const AU_DOIGT = TELEPHONE || matchMedia("(pointer: coarse)").matches, GLISSE = AU_DOIGT ? "auto" : DOUX;
  const ZOOMS = [50, 75, 100, 125, 150, 200, 250];
  // Signes et mots : ceux de RELATIONS (reponses.js), et les cas que la carte dit par l'absence de trait.
  const REL = new Map([...RELATIONS.map(([k, mots, signe]) => [k, { signe, mots }]),
    ["mixte", { signe: "±", mots: "Résultat différent selon la question" }],
    ["sans", { signe: "?", mots: "Même sujet, réponses non comparables" }],
    ["noq", { signe: "?", mots: "Même sujet, sans question commune" }]]);
  const SENS = { sans: "L’une des deux propositions au moins n’a pas de réponse classée sur une question commune. Ce n’est ni un accord, ni un désaccord.",
    noq: "L’Atlas ne pose pas de question sur ce sujet : il ne dit pas si les deux propositions s’accordent.",
    categorie: "Une catégorie descriptive n’a pas de catégorie opposée : la partager ne suffit pas à établir un accord.",
    meme: "Une même catégorie ne veut pas dire une même mesure : lisez les deux extraits.",
    mixte: "Le sujet a plusieurs questions, et les réponses ne se rapprochent pas de la même façon : voyez chacune." };
  const RAISONS = { lu_sur_image: "texte lu sur l’image de la page, sans place exacte", texte_different: "document lu autrement que le texte collecté",
    cachee: "présent dans le fichier, mais invisible sur la page", hors_page: "dans le titre de la page, pas dans son contenu", page_pivotee: "page tournée",
    citation_absente: "citation introuvable à la place notée",
    decoupe: "les mêmes lettres y sont, mais pas les mêmes mots", absent: "citation introuvable dans le texte affiché", modifie: "le passage a changé : ce qui l’entoure est là, pas ses mots",
    ambigu: "les mêmes mots figurent plusieurs fois, sans rien autour qui les distingue", sans_texte: "page sans texte lisible, sans doute une image", incline: "texte incliné",
    sans_trace: "le PDF contient ces mots, mais un contrôle automatique n’en voit pas trace sur la page dessinée",
    repliee: "dans une partie que le site garde fermée ou cachée", autre_version: "un passage d’une version précédente, absent de celle-ci" };
  // Essai « en direct » (web/programme_direct/, ouvert par --programmes-direct) : les citations sont situées ici, dans le texte affiché,
  // et le PDF d'origine se dessine sur place, au choix du lecteur (`p.pdf`) et sur ordinateur seulement ; sinon, un PDF garde ses images
  // et ses places préparées. Sans ces scripts, rien de ce qui suit ne sert. `d.direct` : ce document en profite.
  const DIRECT = typeof Ancrage !== "undefined" && typeof LecteurPDF !== "undefined", SECOURS = new Set();
  // Page réelle (relais_site_2027.py, ouvert par --programmes-reels) : le site du candidat, avec ses scripts, dans un cadre sans accès à
  // rien d'ici ; son agent (programme_direct/agent.js) y dessine les contours. `SANS_SITE` : ceux qui n'ont pas répondu.
  const SANS_SITE = new Set();
  const MARGE = 900;   // ce qui est préparé au-delà de l'écran

  let INDEX;
  const DOCS = new Map(), TEXTES = new Map();
  const lire = async url => { const r = await fetch(url); if (!r.ok) throw new Error(r.status); return r.json(); };
  // Deux panneaux, A et B, pour toute la visite : ce qui se lit dans l'adresse (REGLAGES), et leurs éléments.
  const REGLAGES = { doc: null, prop: null, page: 1, zoom: 0, vue: "", pdf: false };
  const pan = cote => ({ cote, ...REGLAGES, survol: null, jeton: 0, fiche: null });
  const V = { A: pan("A"), B: pan("B"), miroir: false, suivre: true, lu: "", contours: true, carte: "", cote: "A", feuille: false, versions: {} };
  const nbProps = n => `${n}\u00a0proposition${n > 1 ? "s" : ""}`;
  const fiche = p => p.fiche, enMiroir = () => V.miroir && !!V.B.doc;
  const de = (p, id) => (id && fiche(p)?.par.get(id)) || null;
  const vu = p => de(p, p.survol) || de(p, p.prop);
  // Une reprise ou une fiche incluse se lit avec l'analyse de sa fiche de référence, comme partout sur le site. Un passage sans
  // mesure, ou pas encore classé, n'est comparé à rien.
  const lue = p => (p.ro ? p.ref || null : p);
  const sujetDe = p => { const s = p && lue(p)?.st; return s && sujets().has(s) ? s : null; };
  const jour = d => dateFr((d || "").slice(0, 10));
  const nomDoc = d => (d.ancienne ? `Version du ${jour(d.collecte)} : ` : "") + d.titre.replace(/\s*\(.*$/, "").slice(0, 70);
  const docs = () => INDEX.documents;

  function relationDe(a, b) {
    const s = sujetDe(a);
    if (!s || s !== sujetDe(b)) return null;
    return questionsDe(s) ? relation(lue(a), lue(b)) : "noq";
  }

  // ---------- données ----------
  async function ouvrirFiche(cle) {
    if (!DOCS.has(cle)) DOCS.set(cle, Promise.all([lire(`/programme/${DIRECT ? "direct/citations" : "donnees"}/${cle}.json`),
      DIRECT && docs().find(d => d.cle === cle)?.format === "pdf" ? lire(`/programme/donnees/${cle}.json`) : null]).then(([d, prepare]) => {
      d.direct = DIRECT;
      if (prepare) {   // les places d'un PDF sur ses images : celles de la page ordinaire, dans le même ordre
        const par = new Map(prepare.propositions.map(p => [p.id, [...p.f, ...(p.x || [])]]));
        for (const p of d.propositions) p.f.forEach((f, k) => { const { b, raison, i, d: de, f: a } = par.get(p.id)?.[k] || {}; if (b) f.b = b; if (raison) f.raison = raison; f.place = { i, d: de, f: a }; });
      }
      d.par = new Map(d.propositions.map((p, i) => [p.id, Object.assign(p, { i })]));
      return d;
    }).catch(e => { DOCS.delete(cle); throw e; }));
    return DOCS.get(cle);
  }
  const texteDe = (cle, n) => TEXTES.get(cle + n) || TEXTES.set(cle + n, lire(`/programme/donnees/${cle}/${n}.json`)).get(cle + n);

  // ---------- adresse : tout l'état, pour revenir, partager, et retrouver la carte ----------
  // `carte` est la vue quittée, gardée telle quelle : elle n'est jamais qu'un fragment de « /#carte? ».
  // Au téléphone, une page A4 entière donne des lettres de 6 pixels : on commence par le texte, la page reste à un toucher.
  const peutSite = p => DIRECT && !!INDEX.reels?.[p.doc] && !SANS_SITE.has(p.doc);
  const vueParDefaut = p => (peutSite(p) ? "site" : TELEPHONE || fiche(p)?.rendu.etat === "partiel" ? "texte" : "original");
  const vueDe = p => (p.vue && (p.vue !== "site" || peutSite(p)) ? p.vue : vueParDefaut(p));
  const peutDessiner = p => DIRECT && !TELEPHONE && fiche(p)?.format === "pdf" && !SECOURS.has(p.doc);
  const dessine = p => p.pdf && vueDe(p) === "original" && peutDessiner(p);
  // Ce qui a situé les passages à l'écran : la page web ou le texte affiché, le PDF dessiné, ou les places préparées.
  const mode = p => (!fiche(p)?.direct ? "prepare" : ["texte", "site"].includes(vueDe(p)) ? vueDe(p) : fiche(p).format !== "pdf" ? "original" : dessine(p) ? "pdf" : "prepare");
  const boitesPdf = (p, f) => (dessine(p) ? f.dessin : f.b), pageDe = (p, f) => (dessine(p) && f.pdf) || f.p;
  // Zoom non choisi (0) : la largeur du panneau, sauf pour un PDF en double page, dont on montre une page à la fois.
  const zoomDe = p => p.zoom || (vueDe(p) === "original" && fiche(p)?.format === "pdf" && fiche(p).pages.filter(x => x.l > x.h * 1.2).length > fiche(p).pages.length / 2
    ? (p.el.clientWidth < 760 ? 200 : 150) : 100);
  function adresse() {
    const q = new URLSearchParams();
    const cote = (p, s) => {
      if (p.prop) q.set("proposition" + s, p.prop);
      if (p.page > 1) q.set("page" + s, p.page);
      if (p.vue && p.vue !== vueParDefaut(p)) q.set("vue" + s, p.vue);
      if (p.zoom) q.set("zoom" + s, p.zoom);
      if (DIRECT && p.pdf) q.set("pdf" + s, "original");
      if (fiche(p)) q.set("v" + s, fiche(p).version.slice(0, 8));
    };
    cote(V.A, "");
    if (V.B.doc) { q.set(V.miroir ? "miroir" : "dernier", V.B.doc); if (V.miroir) cote(V.B, "B"); }
    if (!V.suivre) q.set("suivre", "0");
    if (!V.contours) q.set("contours", "0");
    if (INDEX.direct && !DIRECT) q.set("moteur", "prepare");
    if (DIRECT && document.documentElement.dataset.finition !== "filet") q.set("finition", document.documentElement.dataset.finition);
    if (V.carte) q.set("carte", V.carte);
    return `/programme/${V.A.doc}?${q}`;
  }
  function lireAdresse() {
    const q = new URLSearchParams(location.search), connu = c => (docs().some(d => d.cle === c) ? c : null);
    const v = { suivre: q.get("suivre") !== "0", contours: q.get("contours") !== "0", miroir: !!connu(q.get("miroir")),
      carte: lisible(new URLSearchParams(q.get("carte") || "")), versions: {} };
    const cote = (doc, s) => {
      const prop = q.get("proposition" + s) || "", zoom = +q.get("zoom" + s), vue = q.get("vue" + s);
      return { doc, prop: /^m-[\w-]+$/.test(prop) ? prop : null, page: Math.max(1, parseInt(q.get("page" + s), 10) || 1),
        zoom: ZOOMS.includes(zoom) ? zoom : 0, vue: ["texte", "original", "site"].includes(vue) ? vue : "", pdf: DIRECT && q.get("pdf" + s) === "original" };
    };
    v.A = cote(connu(location.pathname.split("/")[2]) || main.dataset.cle, ""); v.versions.A = q.get("v");
    v.B = cote(connu(q.get("miroir")) || connu(q.get("dernier")), "B"); v.versions.B = q.get("vB");
    return v;
  }
  function poser({ A, B, ...reste }) {
    Object.assign(V, reste); Object.assign(V.A, A, { survol: null }); Object.assign(V.B, B, { survol: null });
  }
  let URL_T = 0;
  function ecrire(pas) {
    clearTimeout(URL_T);
    const url = adresse();
    if (url !== location.pathname + location.search) history[pas ? "pushState" : "replaceState"](null, "", url);
    try { sessionStorage.setItem("atlas-programme", url); } catch {}   // la carte propose d'y revenir (programme_liens.js)
    majActions();
  }
  const ecrireTard = () => { clearTimeout(URL_T); URL_T = setTimeout(ecrire, 250); };

  const lisible = q => q.toString().replace(/%2C/g, ",").replace(/%3A/g, ":").replace(/%2F/g, "/");
  // Vers la carte : la vue quittée, avec cette proposition. Sans vue quittée, le sujet et tous les candidats.
  function versCarte(p, sujetSeul) {
    const q = new URLSearchParams(V.carte), r = p && lue(p) || p, st = sujetDe(p);
    for (const k of ["fiche", "etoile", "cadre", "question", "noms", "vue"]) q.delete(k);   // le document dit déjà de qui il est
    if (r) q.set("proposition", r.id);
    if (sujetSeul || !V.carte) { if (st) { q.set("sujet", st); q.set("affichage", "sujet"); } }
    else if (q.get("sujet") && st && !q.get("sujet").split(",").includes(st)) q.set("sujet", st);
    const choisis = q.get("candidats");
    if (enMiroir() && choisis && choisis !== "tous") q.set("candidats", [...new Set([...choisis.split(","), fiche(V.A).c, fiche(V.B).c].filter(c => c !== "aucun"))].join(","));
    return "/#carte?" + lisible(q);
  }

  // ---------- ossature ----------
  const bouton2 = (texte, action, titre) => { const b = bouton(texte, action, "pg-btn"); if (titre) b.title = titre; return b; };
  const icones = {};
  let PLAN, FICHE, POIGNEE, BARRE, SUITE, DIRE, RUBAN, REGLES, COTES, PLUS;
  function construire() {
    const fil = main.querySelector(".pg-fil"), actions = creer("div", "pg-actions");
    main.replaceChildren();
    const tete = creer("div", "pg-tete"); tete.append(fil, actions);
    icones.retour = creer("a", "pg-btn pg-retour", "← Ma vue"); icones.retour.title = "Revenir à la carte telle que vous l’avez quittée";
    icones.miroir = bouton2("Miroir", () => basculerMiroir(!V.miroir), "Mettre un autre programme en regard");
    icones.suivre = bouton2("Suivre le sujet", () => { V.suivre = !V.suivre; if (V.suivre) aligner(true); toutRedire(); ecrire(); }, "Le document B va à la proposition du même sujet");
    icones.contours = bouton2("Contours", () => { V.contours = !V.contours; main.classList.toggle("sans-contours", !V.contours); for (const p of [V.A, V.B]) if (p.site) colorer(p); ecrire(); }, "Montrer toutes les propositions");
    icones.inverser = bouton2("Inverser", inverser, "Échanger les documents A et B");
    icones.carte = creer("a", "pg-btn", "Sur la carte");
    actions.append(icones.retour, icones.miroir, icones.suivre, icones.inverser, icones.contours, icones.carte);
    for (const k of ["suivre", "inverser", "contours"]) icones[k].classList.add("pg-second");
    COTES = creer("div", "pg-cotes"); COTES.setAttribute("role", "group"); COTES.setAttribute("aria-label", "Document affiché");
    for (const c of ["A", "B"]) { icones["cote" + c] = bouton2("", () => montrerCote(c)); COTES.append(icones["cote" + c]); }
    // La même ossature que sur la carte (#app .side .detail) : c'est elle que visent les styles et le code de la fiche.
    PLAN = creer("div", "pg-plan"); PLAN.id = "app";
    FICHE = creer("aside", "side pg-fiche"); FICHE.setAttribute("aria-label", "Proposition et comparaison");
    const detail = creer("div", "card detail"), corps = creer("div"), bulle = creer("div"), vides = creer("input");
    detail.id = "detail"; detail.tabIndex = -1; corps.id = "detailCorps"; corps.tabIndex = 0; corps.setAttribute("role", "region"); corps.setAttribute("aria-label", "Contenu de la fiche");
    detail.append(corps); bulle.id = "tooltip"; bulle.setAttribute("role", "status");
    vides.type = "checkbox"; vides.id = "axesVides"; vides.hidden = true;   // réglage que « Les montrer à leur place » coche
    POIGNEE = bouton("", () => { if (POIGNEE.tiree) POIGNEE.tiree = false; else tiroir(!V.feuille); }, "pg-poignee"); tirer(POIGNEE);
    BARRE = creer("div", "pg-barre"); SUITE = creer("div", "card pg-suite");
    FICHE.append(POIGNEE, BARRE, detail, SUITE);
    DIRE = creer("p", "sr"); DIRE.setAttribute("aria-live", "polite");
    for (const p of [V.A, V.B]) monter(p);
    PLAN.append(V.A.el, FICHE, V.B.el);
    RUBAN = creer("div", "pg-ruban"); REGLES = creer("div", "pg-reglages"); REGLES.id = "pgReglages";
    PLUS = petit("⋯", "Présentation, comparaison et pages du site", () => reglages(!main.classList.contains("regle"))); PLUS.setAttribute("aria-expanded", "false"); PLUS.setAttribute("aria-controls", REGLES.id);
    main.append(RUBAN, REGLES, tete, PLAN, DIRE, vides); document.body.append(bulle);
    main.dataset.cote = "A";
    // Au téléphone, tout ce qui n'est pas le document se range derrière « ⋯ » : le bandeau du site, les commandes et l'en-tête du document.
    const bandeau = document.querySelector(".pg-corps > .site"), place = creer("span"); place.hidden = true; bandeau?.before(place);
    const ranger = () => {
      if (PETIT.matches) REGLES.append(V.A.tete, V.B.tete, tete, ...(bandeau ? [bandeau] : []));
      else { if (bandeau) place.after(bandeau); main.insertBefore(tete, PLAN); for (const p of [V.A, V.B]) p.el.prepend(p.tete); reglages(false); pleinEcran(false); }
      for (const p of [V.A, V.B]) if (fiche(p)) entete(p);
    };
    ranger(); PETIT.addEventListener("change", () => { ranger(); dessinerFiche(); });
    document.addEventListener("pointerdown", e => {
      for (const p of [V.A, V.B]) if (p.menu && !p.menu.contains(e.target) && !p.liste.contains(e.target) && !p.choix.contains(e.target)) fermerListe(p);
      if (!REGLES.contains(e.target) && !PLUS.contains(e.target)) reglages(false);
    });
    addEventListener("blur", () => { if (document.activeElement?.localName === "iframe") { for (const p of [V.A, V.B]) fermerListe(p); reglages(false); } });   // un clic dans la page du candidat
    document.addEventListener("keydown", e => {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      if (V.A.menu || V.B.menu) return void [V.A, V.B].forEach(p => fermerListe(p, true));
      if (main.classList.contains("regle")) { reglages(false); return void PLUS.focus({ preventScroll: true }); }
      if (V.feuille && PETIT.matches) return tiroir(false);
      if (V.A.prop || V.B.prop) detacher();
    });
  }
  // ---------- au téléphone : une seule chose défile, et elle prend l'écran ----------
  // Une barre fine en haut ; le document dessous, en entier ; un tiroir en bas pour la proposition gardée, qui s'ouvre en grand et se
  // referme. Tant qu'on descend, la barre et le tiroir s'effacent ; remonter un peu ramène la barre, s'arrêter ramène le tiroir.
  const TIROIR = 64;
  let ARRET = 0;
  function ruban() {
    RUBAN.replaceChildren();
    const p = V[V.cote], d = fiche(V.A);
    if (!PETIT.matches || !d) return;
    const r = creer("a", "pg-btn pg-petit", "‹"), mots = V.carte ? "Revenir à la carte telle que vous l’avez quittée" : `Page de ${CANDS.get(d.c).name}`;
    r.href = V.carte ? "/#carte?" + V.carte : `/candidats/${d.c}`; r.title = mots; r.setAttribute("aria-label", mots);
    RUBAN.append(r);
    if (enMiroir()) RUBAN.append(COTES); else if (p.choix) RUBAN.append(p.choix);
    if (fiche(p)) RUBAN.append(p.liste);
    RUBAN.append(PLUS);
    if (!enMiroir() && p.choix && !p.choix.querySelector(".fiche-etoile")) p.choix.prepend(etoileEl(d.c));
  }
  function reglages(oui) {
    if (oui) { for (const p of [V.A, V.B]) fermerListe(p); pleinEcran(false); }
    main.classList.toggle("regle", oui && PETIT.matches); PLUS.setAttribute("aria-expanded", String(oui && PETIT.matches));
  }
  function pleinEcran(oui) { main.classList.toggle("plein", oui && PETIT.matches); }
  // Hauteur défilée par le visiteur (jamais par nous : aller à une proposition ne cache rien).
  function defiler(p, y) {
    if (!PETIT.matches) return;
    const avant = p.y ?? y, sens = Math.sign(y - avant); p.y = y;
    if (!sens) return;
    if (sens !== p.sens) { p.sens = sens; p.depart = avant; }
    if (y < 8 || p.depart - y > 36) pleinEcran(false); else if (y - p.depart > 24) { pleinEcran(true); reglages(false); }
    main.classList.add("defile"); clearTimeout(ARRET); ARRET = setTimeout(() => main.classList.remove("defile"), 550);
  }
  function tiroir(ouvert) {
    V.feuille = ouvert; reglages(false); dessinerFiche();
    if (!ouvert) { main.classList.remove("defile"); pleinEcran(false); }
  }
  // Le tiroir suit le doigt : vers le haut il s'ouvre, vers le bas il se referme, et fermé il s'en va.
  function tirer(b) {
    let y0 = null, dy = 0, base = 0;
    b.addEventListener("pointerdown", e => { if (PETIT.matches && e.isPrimary) { y0 = e.clientY; dy = 0; base = V.feuille ? 0 : FICHE.offsetHeight - TIROIR; b.tiree = false; b.setPointerCapture(e.pointerId); } });
    b.addEventListener("pointermove", e => { if (y0 === null) return; dy = e.clientY - y0; if (Math.abs(dy) > 6) { b.tiree = true; FICHE.classList.add("tire"); FICHE.style.transform = `translateY(${clamp(base + dy, 0, FICHE.offsetHeight)}px)`; } });
    const lacher = () => {
      if (y0 === null) return; y0 = null; FICHE.classList.remove("tire"); FICHE.style.transform = "";
      if (V.feuille ? dy > 70 : dy < -36) tiroir(!V.feuille); else if (!V.feuille && dy > 24) detacher();
    };
    b.addEventListener("pointerup", lacher); b.addEventListener("pointercancel", lacher);
  }
  // Au téléphone un seul document est à l'écran : celui qu'on ramène se remet à sa proposition, qu'il n'a pas pu viser caché.
  function montrerCote(c) {
    V.cote = c; main.dataset.cote = c; for (const p of [V.A, V.B]) fermerListe(p); majActions(); ruban();
    if (V[c].prop) montrer(V[c], V[c].prop, "auto");
  }
  function monter(p) {
    const el = p.el = creer("section", "pg-doc"); el.dataset.cote = p.cote;
    p.tete = creer("div", "pg-doc-tete"); p.defile = creer("div", "pg-defile"); p.pied = creer("div", "pg-pied");
    p.defile.tabIndex = 0; p.defile.setAttribute("role", "region");
    el.append(p.tete, p.defile, p.pied);
    p.voir = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { if (e.target.eteinte) repeindre(p, e.target); else remplir(p, e.target); } }), { root: p.defile, rootMargin: MARGE + "px 0px" });
    p.taille = new ResizeObserver(es => es.forEach(({ target: b }) => { if (b.dessinee !== `${b.clientWidth}x${b.clientHeight}`) calquer(p, b); }));
    let T = 0;
    p.defile.addEventListener("scroll", () => { if (!T) T = requestAnimationFrame(() => { T = 0; pageCourante(p); if (p.geste) defiler(p, p.defile.scrollTop); }); }, { passive: true });
    for (const t of ["touchmove", "wheel"]) p.defile.addEventListener(t, () => { p.geste = true; }, { passive: true });
    // un seul écouteur par document : les contours se redessinent sans rien perdre
    const forme = e => e.target.closest?.(".pg-forme") || (e.target.closest?.(".pg-mots") && document.elementsFromPoint(e.clientX, e.clientY).find(x => x.matches(".pg-forme"))) || null;
    // Les mots d'un PDF en direct sont au-dessus des contours, pour être sélectionnés : le contour se cherche sous le pointeur.
    if (DIRECT) p.defile.addEventListener("pointermove", e => {
      if (e.pointerType === "touch" || e.buttons || !e.target.closest(".pg-mots")) return;
      const id = sous(p, e)[0] || null; p.defile.classList.toggle("sur-contour", !!id); apercevoir(p, id);
    }, { passive: true });
    p.defile.addEventListener("pointerover", e => { const f = forme(e); if (f && e.pointerType !== "touch") apercevoir(p, sous(p, e)[0]); });
    p.defile.addEventListener("pointerout", e => { if (forme(e) && e.pointerType !== "touch" && !e.relatedTarget?.closest?.(".pg-forme")) apercevoir(p, null); });
    p.defile.addEventListener("focusin", e => { const f = forme(e); if (f && f.matches(":focus-visible")) apercevoir(p, f.dataset.id); });
    p.defile.addEventListener("focusout", e => { if (forme(e)) apercevoir(p, null); });
    p.defile.addEventListener("click", e => {
      if (e.target.closest(".pg-mots") && getSelection().toString()) return;   // on vient de sélectionner des mots
      if (!forme(e)) { if (e.target.closest(".pg-page") && !getSelection().toString() && p.prop && p === V.A && !enMiroir()) detacher(); return; }
      toucher(p, sous(p, e));
    });
    p.defile.addEventListener("keydown", e => {
      const f = forme(e), pas = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      if (!f) return;
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); epingler(p, f.dataset.id); }
      else if (pas) { e.preventDefault(); voisine(p, f.dataset.id, pas, true); }
    });
  }
  // Passages superposés : un clic de plus passe au suivant. Au téléphone, retoucher la proposition gardée ouvre sa fiche.
  function toucher(p, ids) {
    if (!ids.length) return;
    if (PETIT.matches && ids.length === 1 && ids[0] === p.prop) return tiroir(true);
    epingler(p, ids[(ids.indexOf(p.prop) + 1) % ids.length]);
  }
  // Propositions sous le pointeur, la plus courte d'abord (elle est dessinée au-dessus).
  const sous = (p, e) => [...new Set(document.elementsFromPoint(e.clientX, e.clientY).filter(x => x.matches?.(".pg-forme") && p.el.contains(x)).map(x => x.dataset.id))];

  // ---------- un document ----------
  async function charger(p, viser = true) {
    const jeton = ++p.jeton, cle = p.doc;
    p.fiche = null; p.defile.replaceChildren(creer("p", "pg-attente", "Chargement du document…"));
    let d;
    try { d = await ouvrirFiche(cle); } catch (e) {
      console.error(e);
      if (p.jeton === jeton) p.defile.replaceChildren(creer("p", "pg-attente", "Document indisponible. Rechargez la page ou choisissez-en un autre."));
      return false;
    }
    if (p.jeton !== jeton) return false;   // un autre document a été demandé depuis
    p.fiche = d; p.page = Math.min(p.page, d.pages.length); p.absente = p.prop && !d.par.get(p.prop)?.f.length ? p.prop : null;
    if (p.absente && !d.par.has(p.prop)) p.prop = null;
    p.el.style.setProperty("--cc", candColor(d.c));
    if (d.direct) p.el.style.setProperty("--cc-clair", CANDS.get(d.c).color);
    entete(p); feuilles(p);
    if (viser) { if (p.prop && !p.absente) await montrer(p, p.prop, "auto"); else if (p.page > 1) allerPage(p, p.page, "auto"); }
    return p.jeton === jeton;
  }
  function entete(p) {
    const d = fiche(p), t = p.tete;
    t.replaceChildren();
    const l1 = creer("div", "pg-l1");
    if (enMiroir()) { const m = creer("span", "pg-lettre", p.cote); m.title = `Document ${p.cote}`; l1.append(m); }
    l1.append(etoileEl(d.c), creer("b", "", CANDS.get(d.c).name), boutonDocs(p), boutonListe(p));
    const l2 = creer("p", "pg-l2"), o = creer("a", "", "Document d’origine");
    o.href = d.url; o.target = "_blank"; o.rel = "noopener noreferrer"; o.title = d.url;
    l2.append([d.format === "pdf" ? `PDF, ${d.pages.length} page${d.pages.length > 1 ? "s" : ""}` : "Page web", d.date && jour(d.date), d.collecte && `archivé le ${jour(d.collecte)}`].filter(Boolean).join(" · ") + " · ", o);
    const l3 = creer("div", "pg-l3");
    if (d.pages.length > 1) {
      const sel = p.selPage = creer("select"); sel.setAttribute("aria-label", "Page");
      for (const x of d.pages) sel.append(new Option(`p. ${x.n} / ${d.pages.length}`, x.n));
      sel.value = p.page; sel.addEventListener("change", () => allerPage(p, +sel.value));
      const pas = [petit("‹", "Page précédente", () => allerPage(p, p.page - 1)), petit("›", "Page suivante", () => allerPage(p, p.page + 1))];
      for (const b of pas) b.classList.add("pg-pas-page");
      l3.append(pas[0], sel, pas[1]);
    } else p.selPage = null;
    const vues = creer("div", "pg-seg"); vues.setAttribute("role", "group"); vues.setAttribute("aria-label", "Présentation");
    const site = peutSite(p), partielle = d.format !== "pdf" && d.rendu.etat === "partiel";
    for (const [k, mot, titre] of [...(site ? [["site", "Site", "La page du candidat telle que son site la sert aujourd’hui, avec ses scripts"]] : []),
      ["original", site ? "Archive" : partielle ? "Page (partielle)" : "Page", site ? "La page telle que l’Atlas l’a lue, sans script" : ""], ["texte", "Texte"]]) {
      const b = bouton2(mot, () => { p.pdf = false; changerVue(p, k); }, titre); b.setAttribute("aria-pressed", String(vueDe(p) === k && !dessine(p))); b.dataset.vue = k; vues.append(b);
    }
    if (peutDessiner(p)) {
      const b = bouton2("PDF d’origine", () => { p.pdf = true; changerVue(p, "original"); }, "Le fichier archivé, dessiné ici : net à tous les zooms, mots à sélectionner. Plus long à afficher que l’image.");
      b.setAttribute("aria-pressed", String(dessine(p))); b.dataset.vue = "pdf"; vues.append(b);
    }
    const zoom = creer("div", "pg-zoom"); p.motZoom = creer("output", "", zoomDe(p) + " %");
    zoom.append(petit("−", "Réduire", () => zoomer(p, -1)), p.motZoom, petit("+", "Agrandir", () => zoomer(p, 1)));
    l3.append(vues, zoom);
    t.append(l1, l2, l3);
    for (const texte of avis(p)) t.append(creer("p", "pg-avis", texte));
    if (p === V.B && enMiroir()) { p.cles = creer("div", "pg-cles"); t.append(p.cles); }
    p.defile.setAttribute("aria-label", `${d.titre}, ${CANDS.get(d.c).name}`);
    pied(p); ruban();
  }
  // En direct, on ne sait ce qui manque qu'après avoir cherché : le pied se récrit alors.
  function pied(p) {
    const d = fiche(p), n = d.propositions.length, sans = d.propositions.filter(x => sansContour(p, x)).length;
    const signe = el("svg", { class: "pg-signature", viewBox: "-7 -7 14 14", "aria-hidden": "true" }); el("path", { d: ETOILE }, signe);
    p.pied.replaceChildren(signe, "Contours ajoutés par l’Atlas · " + nbProps(n) + (sans ? `, dont ${sans} sans contour ici` : "") + ` · ${PETIT.matches ? "toucher pour lire" : "survoler pour lire, cliquer pour garder"}`);
  }
  const petit = (signe, nom, action) => { const b = bouton2(signe, action, nom); b.classList.add("pg-petit"); b.setAttribute("aria-label", nom); return b; };
  // Ce qu'on regarde n'est pas toujours le document tel qu'il était : le dire là où on le lit.
  function avis(p) {
    const d = fiche(p), v = V.versions[p.cote], out = [];
    if (vueDe(p) === "site") {
      const l = d.propositions.flatMap(x => x.f), non = l.filter(f => f.r?.site).length;
      out.push((PETIT.matches ? "Le site actuel. Vidéos, formulaires et liens coupés." : "Le site tel qu’il est aujourd’hui, avec ses scripts. Vidéos, formulaires et mesure d’audience sont coupés ; ses liens ne s’ouvrent pas ici.")
        + (non ? ` ${non} passage${non > 1 ? "s" : ""} sur ${l.length} ne s’y retrouve${non > 1 ? "nt" : ""} pas : voir « Archive ».` : ""));
      return out;
    }
    if (SANS_SITE.has(d.cle)) out.push("Le site du candidat n’a pas répondu : voici la page archivée par l’Atlas.");
    if (d.suivante) out.push(`Ancienne version, archivée le ${jour(d.collecte)}. Seules y figurent les propositions que la version suivante ne contient plus mot pour mot.`);
    else if (d.remplace) out.push(`Version archivée le ${jour(d.collecte)} : la page a changé depuis sur le site du candidat.`);
    if (v && !d.version.startsWith(v)) out.push("Ce lien visait une autre version du document : la page et les contours peuvent différer.");
    if (SECOURS.has(d.cle)) out.push("Le PDF d’origine n’a pas pu être dessiné dans ce navigateur : images et places préparées à l’avance.");
    if (vueDe(p) === "texte") out.push(d.format === "pdf" ? "Texte lu dans le PDF : l’ordre peut différer de la page."
      : d.rendu.etat === "partiel" ? "Texte restitué : la mise en page du site n’est pas archivée en entier." : "Texte restitué, sans la mise en page.");
    else if (d.rendu.etat === "partiel") {
      const r = d.rendu, m = r.feuilles.externes - r.feuilles.reprises, manque = [
        m && `${m} feuille${m > 1 ? "s" : ""} de style sur ${r.feuilles.externes + r.feuilles.internes} non archivée${m > 1 ? "s" : ""}`,
        r.style_par_script && "une partie des styles vient d’un script, non exécuté ici", r.images_absentes && "images absentes", r.polices_absentes && "polices et icônes d’origine absentes"].filter(Boolean);
      out.push(`Mise en page partielle : ${manque.join(", ")}. Liens et formulaires sont inactifs.`);
    }
    return out;
  }
  function feuilles(p) {
    const d = fiche(p);
    p.voir.disconnect(); p.taille.disconnect(); p.blocs = []; p.invisibles = null; fermerSite(p); p.el.classList.toggle("pg-reel", vueDe(p) === "site");
    p.defile.replaceChildren(); p.defile.scrollTop = 0;
    p.el.style.setProperty("--z", zoomDe(p) / 100);
    for (const x of d.pages) {
      const b = creer("div", "pg-page"); b.dataset.n = x.n; b.dataset.vue = vueDe(p);
      if (vueDe(p) === "original" && d.format === "pdf") b.style.aspectRatio = `${x.l} / ${x.h}`;
      b.dataset.doc = d.cle; p.blocs.push(b); p.defile.append(b);
    }
    // En direct, une page de PDF se dessine : aller d'abord à celle qu'on demande, pour ne pas dessiner les premières en passant.
    const x = dessine(p) && (p.prop ? de(p, p.prop)?.f[0]?.p : p.page);
    if (x > 1 && p.blocs[x - 1]) p.defile.scrollTop = p.blocs[x - 1].offsetTop;
    for (const b of p.blocs) p.voir.observe(b);
  }
  // Le contenu d'une page arrive quand elle approche de l'écran, ou quand on y va.
  function remplir(p, b) {
    return b.pret || (b.pret = (async () => {
      const d = fiche(p), n = +b.dataset.n, jeton = p.jeton, x = d.pages[n - 1];
      p.voir.unobserve(b);
      if (b.dataset.vue === "site") return void await ouvrirSite(p, b, d, jeton);
      if (b.dataset.vue === "texte") {
        const segs = await texteDe(d.cle, n), art = creer("article", "pg-texte");
        if (p.jeton !== jeton || !b.isConnected) return;
        if (d.pages.length > 1) art.append(creer("p", "pg-num", `Page ${n}`));
        for (const s of segs) art.append(paragraphe(d, s));
        if (!segs.some(s => s.t)) art.append(creer("p", "muted", "Aucun texte dans cette page."));
        const haut = b.offsetTop, avant = b.offsetHeight;
        b.append(art); b.source = art;
        if (haut + avant <= p.defile.scrollTop) p.defile.scrollTop += b.offsetHeight - avant;   // une page prend sa vraie hauteur au-dessus de l'écran : ce qu'on lit ne bouge pas
        if (d.direct) ancrer(p, b, art);
      } else if (dessine(p)) {
        await pagePdf(p, b, d, n, jeton);
        if (p.jeton !== jeton || !b.isConnected) return;
      } else if (d.format === "pdf") {
        const img = creer("img"), f = x.l > x.h ? 1.5 : 1;
        img.alt = `Page ${n} du PDF d’origine. Son texte se lit avec « Texte ».`; img.decoding = "async";
        img.width = Math.round(1100 * f); img.height = Math.round(1100 * f * x.h / x.l);
        img.srcset = [1100, 2200].map(l => `/programme/images/${d.cle}/${n}-${l}.webp ${l * f}w`).join(", ");
        img.sizes = b.clientWidth + "px"; img.src = `/programme/images/${d.cle}/${n}-1100.webp`;
        b.append(img);
      } else {
        await cadre(p, b, d);
        if (p.jeton !== jeton || !b.isConnected) return;
      }
      b.append(el("svg", { class: "pg-calque", role: "group", "aria-label": "Propositions relevées dans cette page. Flèches pour passer de l’une à l’autre, Entrée pour garder." }));
      calquer(p, b); p.taille.observe(b); if (d.direct) pied(p);
    })().catch(e => {
      b.pret = null;
      if (e?.site) return sansSite(e.site);
      if (e?.secours) return secourir(b.dataset.doc); if (!b.querySelector(".pg-attente")) b.append(creer("p", "pg-attente", "Page indisponible.")); }));
  }
  // Un segment du texte collecté, coupé là où commence et finit chaque citation (places comptées en caractères, comme dans la base).
  function paragraphe(d, s) {
    const e = creer(s.h ? "h3" : "p"), t = Array.from(s.t);
    const ici = d.propositions.flatMap(p => p.f.filter(f => f.i === s.i).map(f => [f.d, f.f, p.i]));
    const bornes = [...new Set([0, t.length, ...ici.flatMap(x => [x[0], x[1]])])].sort((a, b) => a - b);
    for (let i = 1; i < bornes.length; i++) {
      const [a, b] = [bornes[i - 1], bornes[i]], qui = ici.filter(x => x[0] <= a && b <= x[1]).map(x => x[2]), mots = t.slice(a, b).join("");
      if (!qui.length) { e.append(mots); continue; }
      const m = creer("span", "", mots); m.dataset.ancre = qui.join(" "); e.append(m);
    }
    return e;
  }
  // La page archivée : un cadre sans script, dont on ne lit que la place des phrases. Les contours sont dessinés par-dessus, ici.
  function cadre(p, b, d) {
    return new Promise((fini, rate) => {
      const boite = creer("div", "pg-cadre"), f = creer("iframe");
      f.setAttribute("sandbox", "allow-same-origin"); f.setAttribute("scrolling", "no"); f.tabIndex = -1;
      f.title = `${d.titre} : page archivée, sans script ni lien actif`;
      f.addEventListener("load", () => {
        const doc = f.contentDocument;
        if (!doc?.body) return rate(new Error("cadre"));
        b.source = doc;
        if (d.direct) reveler(doc, () => ancrer(p, b, doc.body)); else reveler(doc);
        b.cadre = f; ajusterCadre(p, b); fini();
      }, { once: true });
      f.src = `/programme/${d.direct ? "direct/" : ""}instantane/${d.cle}`;
      boite.append(f); b.append(boite);
    });
  }
  // Des blocs attendent un script pour paraître, ou un clic pour s'ouvrir : sans script, on les montre.
  function reveler(doc, situer) {
    const style = e => doc.defaultView.getComputedStyle(e);
    for (const e of doc.body.querySelectorAll("*")) { const c = style(e); if ((+c.opacity < .05 || c.visibility === "hidden") && e.textContent.trim()) e.setAttribute("data-atlas-vu", ""); }
    const ancres = situer ? situer() : doc.querySelectorAll("[data-ancre]");
    for (const a of ancres) {
      if (a.getClientRects().length) continue;
      for (let e = a; e && e !== doc.body; e = e.parentElement) if (style(e).display === "none") e.setAttribute("data-atlas-deplie", "");
    }
    for (const a of ancres) for (let e = a.parentElement; e && e !== doc.body; e = e.parentElement) {
      const c = style(e); if (c.overflowY !== "visible" && e.clientHeight + 2 < e.scrollHeight) e.setAttribute("data-atlas-deplie", "");
    }
    // Un texte clair dont le fond manque (feuille ou image absente) serait blanc sur blanc.
    for (const a of ancres) if (contraste(a, style) < 2) a.setAttribute("data-atlas-lisible", "");
  }
  const canaux = c => (c.match(/[\d.]+/g) || []).map(Number);
  const clarte = c => canaux(c).slice(0, 3).map(v => (v / 255 <= .04045 ? v / 255 / 12.92 : ((v / 255 + .055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0);
  function contraste(a, style) {
    let fond = "rgb(255, 255, 255)";
    for (let e = a; e; e = e.parentElement) {
      const c = style(e);
      if (c.backgroundImage !== "none") return 21;   // un dégradé ou une image archivée : on ne juge pas
      if ((canaux(c.backgroundColor)[3] ?? 1) > .5) { fond = c.backgroundColor; break; }
    }
    const [x, y] = [clarte(style(a).color), clarte(fond)].sort((m, n) => n - m);
    return (x + .05) / (y + .05);
  }
  // Les mots d'un passage se voient-ils vraiment ? Coupés ou recouverts, ils n'ont pas de contour, et la fiche le dit.
  const seVoit = (doc, m, q) => doc.defaultView.getComputedStyle(m).pointerEvents === "none"
    || doc.elementsFromPoint((q.left + q.right) / 2, (q.top + q.bottom) / 2)[0] === m;
  function ajusterCadre(p, b) {
    const f = b.cadre, z = zoomDe(p) / 100, l = Math.max(320, b.clientWidth / z);
    if (f.largeur === l && f.z === z) return;
    f.largeur = l; f.z = z; f.style.width = l + "px"; f.style.height = "0"; f.style.transform = `scale(${z})`;
    const h = Math.ceil(Math.max(b.source.documentElement.scrollHeight, b.source.body.scrollHeight, 200));
    f.style.height = h + "px"; f.parentElement.style.height = Math.ceil(h * z) + "px";
  }

  // ---------- en direct : situer les citations dans ce qui est affiché ----------
  const manqueEnDirect = (p, f) => { const m = mode(p); return m === "prepare" ? (f.raison === "citation_absente" ? f.raison : null) : f.r?.[m] || null; };
  const sansPlace = (p, x) => !x.f.length || x.f.every(f => manqueEnDirect(p, f));
  // Ou bien il a une place, mais pas sur la page qu'on montre : une image de PDF n'a que ce qui s'y voit.
  const sansContour = (p, x) => sansPlace(p, x) || (vueDe(p) === "original" && fiche(p).format === "pdf" && !dessine(p) && !x.f.some(f => boitesPdf(p, f)));
  const noter = (f, vue, raison, ou, r) => { (f.r ||= {})[vue] = raison; if (ou) (f.ou ||= {})[vue] = ou; if (r) (f.lu ||= {})[vue] = { egalite: r.egalite, entourage: r.entourage }; };
  // Page web ou texte : une passe sur les nœuds qui se voient, puis, pour ce qui manque, sur ceux d'un bloc replié. Rend les éléments touchés.
  function ancrer(p, b, racine) {
    const d = fiche(p), n = +b.dataset.n, vue = b.dataset.vue, touches = new Set(), t = performance.now();
    b.ancres = new Map();
    let reste = d.propositions.flatMap(x => x.f.filter(f => d.pages.length === 1 || f.p === n).map(f => [x, f]));
    const visible = e => (e.checkVisibility ? e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) : !!e.getClientRects().length);
    for (const garder of vue === "original" ? [visible, null] : [null]) {
      if (!reste.length) break;
      const index = Ancrage.indexNoeuds(Ancrage.noeuds(racine, garder)), echecs = [];
      for (const [x, f] of reste) {
        const r = Ancrage.chercher(index, f);
        if (r.de === undefined) { noter(f, vue, r.etat); if (r.etat !== "ambigu") echecs.push([x, f]); continue; }   // plusieurs fois à l'écran : chercher dans les replis n'y changerait rien
        const l = Ancrage.intervalles(index, r);
        noter(f, vue, null, [n, r.de, r.a, !garder], r);
        (b.ancres.get(x.id) || b.ancres.set(x.id, []).get(x.id)).push(l);
        for (const i of l) touches.add(i.startContainer.parentElement);
      }
      reste = echecs;
    }
    d.temps = performance.now() - t;
    return touches;
  }
  // PDF : les mots de la page viennent du fichier, sans la dessiner. Une citation absente de sa page est cherchée dans les autres.
  async function situerPage(d, n) {
    const pg = await LecteurPDF.page(d.cle, n), t = performance.now();
    if (!(d.lues ||= new Set()).has(n)) {
      d.lues.add(n);
      for (const x of d.propositions) for (const f of x.f) if (f.p === n && !f.trouve) {
        const r = Ancrage.chercher(pg.index, f);
        if (r.de === undefined) noter(f, "pdf", pg.lignes.some(l => l.str.trim()) ? r.etat : "sans_texte"); else { f.trouve = r; f.pdf = n; noter(f, "pdf", null, [n, r.de, r.a], r); }
      }
      d.temps = (d.temps || 0) + performance.now() - t;
    }
    return pg;
  }
  async function situerTout(d) {
    if (d.toutes) return; d.toutes = true;
    for (const x of d.pages) await situerPage(d, x.n);
    for (const x of d.propositions) for (const f of x.f) if (["absent", "modifie", "decoupe", "sans_texte"].includes(f.r?.pdf)) {
      const la = [];
      for (const y of d.pages) if (y.n !== f.p) { const r = Ancrage.chercher((await LecteurPDF.page(d.cle, y.n)).index, f); if (r.de !== undefined || r.etat === "ambigu") la.push([y.n, r]); }
      if (la.length !== 1 || la[0][1].de === undefined) { if (la.length) noter(f, "pdf", "ambigu"); continue; }
      const [n, r] = la[0];
      f.pdf = n; f.trouve = r; noter(f, "pdf", null, [n, r.de, r.a], r);
    }
    for (const p of [V.A, V.B]) if (fiche(p) === d && dessine(p)) { for (const b of p.blocs) if (b.peinte && LecteurPDF.dessinee(b)) { poserBoites(d, b); calquer(p, b); } entete(p); }
    toutRedire();
  }
  async function pagePdf(p, b, d, n, jeton) {
    let pg;
    try { pg = await situerPage(d, n); } catch (e) { throw Object.assign(new Error("pdf"), { secours: true, cause: e }); }
    if (p.jeton !== jeton || !b.isConnected) return;
    b.pg = pg;
    try { await LecteurPDF.peindre(b, pg); } catch (e) { throw Object.assign(new Error("pdf"), { secours: true, cause: e }); }
    if (p.jeton !== jeton || !b.isConnected) return;
    b.append(await LecteurPDF.mots(b, pg)); poserBoites(d, b); b.peinte = true; allumees(p, b);
    (window.requestIdleCallback || setTimeout)(() => situerTout(d).catch(console.error));
  }
  function poserBoites(d, b) {
    const voit = LecteurPDF.visibles(b);
    for (const x of d.propositions) for (const f of x.f) if (f.pdf === +b.dataset.n && f.trouve) {
      const l = LecteurPDF.boites(b.pg, f.trouve), vus = l?.filter(voit);
      f.dessin = vus?.length ? vus : undefined; noter(f, "pdf", !l ? "incline" : vus.length ? null : "sans_trace");
    }
  }
  // Une page dessinée pèse plusieurs mégaoctets : les plus anciennes s'éteignent, sauf près de l'écran, et se redessinent si l'on y revient.
  function allumees(p, b) {
    const l = p.allumees = (p.allumees || []).filter(x => x !== b && x.isConnected && !x.eteinte); l.push(b);
    const loin = x => { const d = p.defile, h = x.offsetTop - d.scrollTop; return h > d.clientHeight + MARGE + 200 || h + x.offsetHeight < -MARGE - 200; };
    for (const x of l.filter(loin).slice(0, Math.max(0, l.length - 6))) { LecteurPDF.eteindre(x); x.eteinte = true; p.voir.observe(x); l.splice(l.indexOf(x), 1); }
  }
  async function repeindre(p, b) {
    p.voir.unobserve(b); b.eteinte = false;
    try { await LecteurPDF.peindre(b, b.pg); allumees(p, b); } catch (e) { if (e?.name !== "RenderingCancelledException") console.error(e); }
  }
  // Le navigateur n'a pas su lire ce PDF : retour aux images et à leurs places préparées, et on le dit.
  function secourir(cle) {
    if (SECOURS.has(cle)) return;
    SECOURS.add(cle);
    for (const p of [V.A, V.B]) if (p.doc === cle && fiche(p)) charger(p).then(toutRedire);
  }

  // ---------- la page réelle ----------
  // Le cadre n'a pas d'origine : ses scripts ne lisent rien d'ici, et rien d'ici ne lit la page. Tout passe par le canal de l'agent, dont
  // chaque message est relu comme celui d'un inconnu : une proposition que ce document n'a pas est ignorée, un lien n'est jamais suivi seul.
  function fermerSite(p) { p.site?.fermer(); p.site = null; p.lien?.remove(); p.lien = null; }
  function ouvrirSite(p, b, d, jeton) {
    return new Promise((fini, rate) => {
      const u = new URL(d.url), f = creer("iframe", "pg-site"), attente = creer("p", "pg-attente", `Chargement de ${u.hostname}…`);
      const dire = (quoi, plus) => canal?.postMessage({ quoi, ...plus });
      let canal = null, fois = 0;
      const repondre = e => {
        if (e.source !== f.contentWindow) return;
        if (e.data?.atlas === "echec") return rate({ site: d.cle });   // le relais n'a pas obtenu la page
        if (e.data?.atlas !== 1 || ++fois > 5) return;   // la page peut se recharger elle-même, pas en boucle
        const c = new MessageChannel(); canal?.close(); canal = c.port1; canal.onmessage = m => p.jeton === jeton && p.site === moi && entendre(m.data);
        f.contentWindow.postMessage({ atlas: 1 }, "*", [c.port2]);
        dire("regle", { citations: d.propositions.map(x => ({ id: x.id, f: x.f.map(({ q, av, ap }) => ({ q, av, ap })) })), etats: etatsDe(p), voulue: p.prop, contours: V.contours,
          teinte: CANDS.get(d.c).color, nuit: CANDS.get(d.c).color_sombre, etoile: ETOILE, doux: DOUX !== "auto", ouverture: !p.prop && !OUVERTS.has(d.cle) && !!OUVERTS.add(d.cle), site: u.origin });
      };
      const moi = p.site = { dire, fermer: () => { removeEventListener("message", repondre); clearTimeout(tard); canal?.close(); fini(); } };
      const tard = setTimeout(() => rate({ site: d.cle }), 25000);
      const connue = id => (d.par.has(id) ? id : null);
      function entendre(m) {
        if (m?.quoi === "places" && Array.isArray(m.l)) {
          for (const [id, k, raison, ou, lu] of m.l) { const x = d.par.get(id)?.f[k]; if (x) noter(x, "site", raison in RAISONS ? raison : raison ? "absent" : null, ou, lu && { egalite: lu[0], entourage: lu[1] }); }
          clearTimeout(tard); attente.remove(); moi.pret = true; fini();
          if (enMiroir() || p === V.A) { entete(p); toutRedire(); }
        } else if (m?.quoi === "vus" && Array.isArray(m.ids)) {
          const vus = new Set(m.ids); p.invisibles = new Set(d.propositions.filter(x => !vus.has(x.id) && x.f.some(f => f.r?.site === null)).map(x => x.id)); dessinerFiche();
        } else if (m?.quoi === "survol") apercevoir(p, connue(m.id));
        else if (m?.quoi === "clic") { fermerListe(p); reglages(false); toucher(p, (Array.isArray(m.ids) ? m.ids : []).filter(connue)); }
        else if (m?.quoi === "defile" && Number.isFinite(m.y)) defiler(p, m.y);
        else if (m?.quoi === "pas" && connue(m.id)) voisine(p, m.id, m.pas < 0 ? -1 : 1, true);
        else if (m?.quoi === "echap") { if (V.A.prop || V.B.prop) detacher(); }
        else if (m?.quoi === "lien") proposerLien(p, m.url);
      }
      addEventListener("message", repondre);
      f.setAttribute("sandbox", "allow-scripts"); f.referrerPolicy = "no-referrer"; f.title = `${d.titre} : page du site ${u.hostname}, avec les contours de l’Atlas`;
      f.src = `http://${location.hostname}:${INDEX.reels[d.cle]}${u.pathname}${u.search}`;
      b.append(attente, f);
    });
  }
  function sansSite(cle) {
    if (SANS_SITE.has(cle)) return;
    SANS_SITE.add(cle);
    for (const p of [V.A, V.B]) if (p.doc === cle && fiche(p)) charger(p).then(toutRedire);
  }
  // Un lien touché dans la page du candidat : s'il mène à un document de la liste, il s'ouvre ici. Sinon, le montrer avec son adresse, et
  // laisser le visiteur l'ouvrir hors de l'Atlas.
  const adresseNue = u => u.replace(/[#?].*$/, "").replace(/\/$/, "").replace(/^https?:\/\/(www\.)?/, "");
  function proposerLien(p, url) {
    let u; try { u = new URL(url); } catch { return; }
    if (!/^https?:$/.test(u.protocol)) return;
    const la = docs().find(d => !d.ancienne && adresseNue(d.url) === adresseNue(u.href));
    if (la) return void (la.cle !== p.doc && changerDocument(p, la.cle));
    const a = creer("a", "", (u.hostname + u.pathname).replace(/\/$/, "").slice(0, 80)), f = petit("×", "Fermer", () => { l.remove(); }), l = creer("p", "pg-lien");
    a.href = u.href; a.target = "_blank"; a.rel = "noopener noreferrer"; l.append(creer("span", "", "Ce lien quitte l’Atlas : "), a, f);
    p.lien?.remove(); p.lien = l; p.el.append(l);
  }

  // ---------- deux listes : les propositions du document, et les documents de chaque candidat ----------
  const lettres = t => foldText(t).replace(/’/g, "'");
  function boutonListe(p) {
    const n = fiche(p).propositions.length, b = p.liste = bouton2("", () => ouvrirMenu(p, "liste"), "Voir les titres de toutes les propositions de ce document");
    b.classList.add("pg-ouvre-liste"); b.append(String(n), creer("span", "", `proposition${n > 1 ? "s" : ""}`)); b.setAttribute("aria-expanded", String(p.menu?.genre === "liste")); b.setAttribute("aria-label", nbProps(n) + " de ce document"); return b;
  }
  function boutonDocs(p) {
    const b = p.choix = bouton2("", () => ouvrirMenu(p, "docs"), "Choisir un autre document, de ce candidat ou d’un autre");
    b.classList.add("pg-choix"); b.append(creer("span", "", nomDoc(fiche(p)))); b.setAttribute("aria-expanded", String(p.menu?.genre === "docs")); b.setAttribute("aria-label", `Document${enMiroir() ? " " + p.cote : ""} : ${nomDoc(fiche(p))}. En choisir un autre`); return b;
  }
  const commande = p => (p.menu?.genre === "docs" ? p.choix : p.liste);
  function fermerListe(p, rendre) {
    if (!p.menu) return;
    const b = commande(p);
    p.menu.remove(); p.menu = null; b.setAttribute("aria-expanded", "false"); apercevoir(p, null);
    if (rendre) b.focus({ preventScroll: true });
  }
  // La boite : un champ pour filtrer, une liste, les flèches du clavier. `remplir(ul)` l'écrit ; `filtrer(mots)` rend le nombre de lignes montrées.
  function ouvrirMenu(p, genre) {
    const deja = p.menu?.genre === genre;
    for (const q of [V.A, V.B]) fermerListe(q);
    if (deja) return void commandeDe(p, genre).focus({ preventScroll: true });
    pleinEcran(false); reglages(false);
    const box = p.menu = creer("div", "pg-menu"), ul = creer("ul"), docsVoulus = genre === "docs"; box.genre = genre;
    box.setAttribute("role", "group"); box.setAttribute("aria-label", docsVoulus ? "Documents de chaque candidat" : "Propositions de ce document"); ul.tabIndex = -1;
    const filtrer = (docsVoulus ? listeDocs : listeProps)(p, ul), invite = docsVoulus ? "Chercher un candidat ou un document" : "Filtrer les titres";
    if (docsVoulus || fiche(p).propositions.length > 12) {
      const q = creer("input"), rien = creer("p", "muted", docsVoulus ? "Aucun document ne correspond." : "Aucun titre ne contient ces mots."); rien.hidden = true;
      q.type = "search"; q.placeholder = invite; q.setAttribute("aria-label", invite); q.autocomplete = "off";
      q.addEventListener("input", () => { rien.hidden = !!filtrer(lettres(q.value).split(/\s+/).filter(Boolean)); ul.scrollTop = 0; });
      box.append(q, ul, rien);
    } else box.append(ul);
    box.addEventListener("keydown", e => {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); return fermerListe(p, true); }
      const pas = { ArrowDown: 1, ArrowUp: -1 }[e.key], l = [...ul.querySelectorAll("li:not([hidden])>button")].filter(b => b.offsetParent); if (!pas || !l.length) return;
      e.preventDefault(); const i = l.indexOf(document.activeElement); (i + pas < 0 ? box.querySelector("input") || l[0] : l[Math.min(l.length - 1, i + pas)]).focus();
    });
    const b = commandeDe(p, genre);
    if (!PETIT.matches) { box.style.top = b.offsetTop + b.offsetHeight + 4 + "px"; box.style.setProperty("--haut", box.style.top); }
    p.el.append(box); b.setAttribute("aria-expanded", "true");
    const ici = ul.querySelector("[aria-current]"); for (let i = 0; ici && i < 2; i++) ul.scrollTop = ici.offsetTop - ul.clientHeight / 3;   // deux fois : les lignes hors de l'écran n'ont leur vraie hauteur qu'à l'approche
    (TELEPHONE ? ul : box.querySelector("input") || ici || ul.querySelector("button"))?.focus({ preventScroll: true });
  }
  const commandeDe = (p, genre) => (genre === "docs" ? p.choix : p.liste);
  function listeProps(p, ul) {
    const d = fiche(p), a = enMiroir() && p === V.B ? vu(V.A) : null, plusieurs = d.pages.length > 1;
    ul.classList.toggle("longue", d.propositions.length > 400);   // deux mille lignes : celles hors de l'écran attendent leur tour
    for (const x of d.propositions) {
      const li = creer("li"), sans = sansContour(p, x), R = a && REL.get(relationDe(a, x));
      const b = bouton("", () => { fermerListe(p); (p.site ? p.el.querySelector("iframe") : p.defile)?.focus({ preventScroll: true }); epingler(p, x.id, { viser: true }); }, "");
      b.dataset.id = x.id; b.dataset.mots = lettres(x.title); b.append(creer("span", "", x.title));
      if (R) { const r = creer("b", "", R.signe); r.title = R.mots; b.dataset.rel = relationDe(a, x); b.append(r); }
      if (sans) { b.append(creer("small", "", "sans contour")); b.title = raison(x, p); } else if (plusieurs) b.append(creer("small", "", `p. ${pageDe(p, x.f[0])}`));
      if (x.id === p.prop) b.setAttribute("aria-current", "true");
      if (!sans) { b.addEventListener("pointerenter", e => { if (e.pointerType !== "touch") apercevoir(p, x.id); }); b.addEventListener("focus", () => { if (b.matches(":focus-visible")) apercevoir(p, x.id); }); }
      li.append(b); ul.append(li);
    }
    ul.addEventListener("pointerleave", () => apercevoir(p, null));
    return mots => { let n = 0; for (const b of ul.querySelectorAll("button")) n += !(b.parentElement.hidden = !mots.every(m => b.dataset.mots.includes(m))); return n; };
  }
  // Un candidat, ses documents ; les plus fournis d'abord, sur le sujet lu dans A quand on choisit B. Un seul candidat déplié à la fois.
  const PREMIERS = 12;
  function listeDocs(p, ul) {
    const s = p === V.B ? sujetDe(vu(V.A)) : null, n = d => (s ? d.sujets[s] || 0 : d.n), somme = l => l.reduce((t, d) => t + n(d), 0);
    let ouvert = fiche(p).c, mots = [], tout = "";
    const compte = d => (s ? (n(d) ? `${n(d)} sur ce sujet` : "rien sur ce sujet") : [d.format === "pdf" ? `PDF, ${d.pages} p.` : "", nbProps(d.n)].filter(Boolean).join(" · "));
    function ecrire() {
      ul.replaceChildren(); let vus = 0;
      for (const c of new Set(docs().map(d => d.c))) {
        const siens = docs().filter(d => d.c === c), nom = CANDS.get(c).name, qui = lettres(nom), entier = mots.length > 0 && mots.every(m => qui.includes(m));
        const l = (entier || !mots.length ? siens : siens.filter(d => mots.every(m => (qui + " " + lettres(d.titre)).includes(m)))).slice().sort((x, y) => !!x.ancienne - !!y.ancienne || n(y) - n(x));
        if (!l.length) continue;
        const deplie = mots.length ? !entier || l.length < 6 || ouvert === c : ouvert === c, t = creer("li", "pg-qui"), b = bouton("", () => { ouvert = deplie ? "" : c; tout = ""; ecrire(); ul.querySelector(`[data-c="${c}"]`)?.focus({ preventScroll: true }); }, "");
        b.dataset.c = c; b.append(etoileEl(c), creer("span", "", nom), creer("small", "", `${l.length} document${l.length > 1 ? "s" : ""}` + (s && !somme(l) ? " · rien sur ce sujet" : ""))); b.setAttribute("aria-expanded", String(deplie));
        t.append(b); ul.append(t); vus++;
        if (!deplie) continue;
        for (const d of tout === c ? l : l.slice(0, PREMIERS)) {
          const li = creer("li", "pg-un"), x = bouton("", () => { fermerListe(p); if (d.cle !== p.doc) changerDocument(p, d.cle); }, "");
          x.dataset.cle = d.cle; x.append(creer("span", "", d.titre.replace(/\s*\(.*$/, "") + (d.ancienne ? `, version du ${jour(d.collecte)}` : "")), creer("small", "", compte(d))); x.title = d.titre;
          if (d.cle === p.doc) x.setAttribute("aria-current", "true"); li.append(x); ul.append(li);
        }
        if (tout !== c && l.length > PREMIERS) { const li = creer("li", "pg-un pg-plus"); li.append(bouton(`Voir les ${l.length - PREMIERS} autres`, () => { tout = c; const y = ul.scrollTop; ecrire(); ul.scrollTop = y; }, "")); ul.append(li); }
      }
      return vus;
    }
    ecrire();
    return m => { mots = m; return ecrire(); };
  }

  // ---------- contours ----------
  function boitesDe(p, b, x) {
    const n = +b.dataset.n, d = fiche(p), l = b.clientWidth, h = b.clientHeight;
    if (b.dataset.vue === "original" && d.format === "pdf")
      return x.f.filter(f => boitesPdf(p, f) && pageDe(p, f) === n).map(f => boitesPdf(p, f).map(([a, c, e, g]) => [a * l / 100, c * h / 100, e * l / 100, g * h / 100]));
    if (!b.source) return [];
    if (b.ancres) return ancresDe(b, x);
    const o = b.cadre ? { left: 0, top: 0 } : b.getBoundingClientRect(), z = b.cadre ? b.cadre.z : 1;
    const boites = [];
    for (const m of b.source.querySelectorAll(`[data-ancre~="${x.i}"]`)) for (const q of m.getClientRects()) if (!b.cadre || seVoit(b.source, m, q))
      boites.push([(q.left - o.left) * z, (q.top - o.top) * z, (q.right - o.left) * z, (q.bottom - o.top) * z]);
    return boites.length ? [boites] : [];
  }
  // Même calcul que ci-dessus, sur les intervalles trouvés en direct au lieu des repères préparés. Une citation, un passage : ce qui
  // sépare deux citations d'une même proposition n'est pas d'elle, et la finition des contours ne doit pas le combler.
  function ancresDe(b, x) {
    const o = b.cadre ? { left: 0, top: 0 } : b.getBoundingClientRect(), z = b.cadre ? b.cadre.z : 1;
    return (b.ancres.get(x.id) || []).map(citation => citation.flatMap(i => [...i.getClientRects()].filter(q => q.width && (!b.cadre || seVoit(b.source, i.startContainer.parentElement, q)))
      .map(q => [(q.left - o.left) * z, (q.top - o.top) * z, (q.right - o.left) * z, (q.bottom - o.top) * z]))).filter(boites => boites.length);
  }
  function calquer(p, b) {
    const svg = b.querySelector(".pg-calque"), d = fiche(p);
    if (b.dataset.vue === "site") return colorer(p);
    if (!svg || !d || !b.clientWidth) return;   // document caché : dessiné quand il reprend sa place
    if (b.cadre) ajusterCadre(p, b);
    if (b.pg) { LecteurPDF.ajuster(b); if (!b.eteinte && LecteurPDF.floue(b)) { clearTimeout(b.tard); b.tard = setTimeout(() => repeindre(p, b), 140); } }
    const img = b.querySelector("img"); if (img) img.sizes = b.clientWidth + "px";
    const l = b.clientWidth, h = b.clientHeight, actif = document.activeElement?.closest?.(".pg-forme")?.dataset.id;
    svg.setAttribute("viewBox", `0 0 ${l} ${h}`); b.dessinee = `${b.clientWidth}x${b.clientHeight}`;
    const toutes = d.propositions.map(x => ({ x, boites: boitesDe(p, b, x) })), ici = toutes.filter(o => o.boites.length);
    if (b.cadre) p.invisibles = new Set(toutes.filter(o => !o.boites.length && o.x.f.some(f => f.n || (mode(p) === "original" && f.r?.original === null))).map(o => o.x.id));
    const page = b.dataset.vue === "original" && d.format === "pdf";
    Formes.calque(svg, ici.map(o => ({ id: o.x.id, boites: o.boites })), { marge: page ? Math.max(1.5, l / 330) : 2, coule: !page, lisere: d.direct, etoile: ETOILE });
    colorer(p);
    ouverture(p, b);
    if (actif) svg.querySelector(`.pg-forme[data-id="${CSS.escape(actif)}"]`)?.focus({ preventScroll: true });
  }
  // La signature de l'Atlas : l'étoile creuse du logo, à l'encre (pleine et en couleur, c'est l'étoile d'un candidat). Elle est posée
  // au coin du contour qu'on lit, et le trace quand on le garde : ce trait vient de l'Atlas, pas du document. Un seul contour à la
  // fois, une fois ; sans mouvement si le système le demande. Dans B, le signe de la relation tient lieu d'étoile.
  const ETOILE = etoileBranches(5.6, 2.3);
  function signer(p, id, retard = 0) {
    clearTimeout(p.main);
    if (DOUX === "auto") return;
    if (p.site) return p.site.dire("signer", { id });
    p.main = setTimeout(() => Formes.signer(p.defile.querySelectorAll(`.pg-trace[data-id="${CSS.escape(id)}"]`)), retard);
  }
  // Première ouverture d'un document sans proposition demandée : les contours à l'écran s'écrivent, une seule fois.
  const OUVERTS = new Set();
  function ouverture(p, b) {
    if (DOUX === "auto" || p.prop || OUVERTS.has(p.doc)) return;
    const vue = p.defile.getBoundingClientRect(), ici = [...b.querySelectorAll(".pg-trace:not(.sans-mesure)>.pg-forme")].map(f => [f, f.getBoundingClientRect()])
      .filter(([, r]) => r.bottom > vue.top && r.top < vue.bottom).sort(([, a], [, c]) => a.top - c.top || a.left - c.left);
    if (!ici.length) return;
    OUVERTS.add(p.doc);
    Formes.ecrire(ici.map(([f]) => f));
  }
  // États des contours : gardé, aperçu, et dans le document B la relation à la proposition lue dans A.
  function etatDe(p) {
    const a = enMiroir() && p === V.B ? vu(V.A) : null, s = sujetDe(a);
    return id => {
      const x = de(p, id), rel = a && x && relationDe(a, x), R = REL.get(rel);
      return x && { garde: x.id === p.prop, vu: x.id === p.survol, sans: !lue(x), ailleurs: !!s && !rel, ...(R ? { rel, signe: R.signe } : {}), mots: x.title + (R ? `. ${R.mots}` : ""), rang: x.i };
    };
  }
  const etatsDe = p => { const etat = etatDe(p); return Object.fromEntries(fiche(p).propositions.map(x => [x.id, etat(x.id)])); };
  function colorer(p) {
    if (p.site && fiche(p)) return p.site.dire("etats", { etats: etatsDe(p), contours: V.contours });
    Formes.peindre(p.defile.querySelectorAll(".pg-trace"), etatDe(p), fiche(p)?.direct ? g => g.closest(".pg-page").dataset.n : null);
  }
  function cles() {
    const box = V.B.cles, a = vu(V.A), s = sujetDe(a);
    if (!box || !fiche(V.B)) return;
    box.replaceChildren();
    if (!a) return void box.append(creer("span", "muted", "Choisissez une proposition dans A : celles du même sujet ressortent ici."));
    if (!s) return void box.append(creer("span", "muted", lue(a) ? "Cette proposition n’est rangée dans aucun sujet." : "Ce passage de A n’est pas une mesure : rien à comparer."));
    const par = new Map();
    for (const x of fiche(V.B).propositions) { const r = relationDe(a, x); if (r) (par.get(r) || par.set(r, []).get(r)).push(x); }
    if (!par.size) return void box.append(creer("span", "pg-rel vide", "Aucune proposition sur ce sujet dans ce document"));
    for (const [r, { signe, mots }] of REL) if (par.has(r)) {
      const l = par.get(r), b = bouton("", () => epingler(V.B, l[(l.findIndex(x => x.id === V.B.prop) + 1) % l.length].id, { viser: true }), "pg-rel");
      b.dataset.rel = r; b.append(creer("b", "", signe), `${mots} · ${l.length}`); b.title = l.length > 1 ? "Aller à la suivante" : "Y aller"; box.append(b);
    }
  }

  // ---------- lire, garder, suivre ----------
  let APERCU_T = 0;
  function apercevoir(p, id) {
    if (p.survol === id) return;
    p.survol = id; colorer(p);
    clearTimeout(APERCU_T);
    APERCU_T = setTimeout(toutRedire, id ? 60 : 140);   // passer d'un contour au voisin ne fait pas clignoter la fiche
  }
  function toutRedire() {
    if (enMiroir()) { colorer(V.B); cles(); }
    dessinerFiche(); majActions();
  }
  async function epingler(p, id, { viser = false, pas = true, suivre = true } = {}) {
    p.prop = id; p.survol = null; p.absente = null;
    colorer(p);
    const x = de(p, id);
    if (x?.f.length) p.page = pageDe(p, placeDe(p, x));
    if (viser) await montrer(p, id); else { signer(p, id); if (PETIT.matches) montrer(p, id, GLISSE, { reste: TIROIR + 12 }); }   // seulement si le tiroir le cacherait
    if (p === V.A && enMiroir() && V.suivre && suivre) await aligner();
    if (p === V.A && enMiroir()) entete(V.B);
    toutRedire(); ecrire(pas);
    DIRE.textContent = x ? `Proposition gardée : ${x.title}.` + (enMiroir() && REL.get(relationDe(vu(V.A), vu(V.B))) ? ` ${REL.get(relationDe(vu(V.A), vu(V.B))).mots}.` : "") : "";
  }
  function detacher() {
    const ici = document.activeElement?.closest?.(".pg-forme");
    V.A.prop = V.B.prop = V.A.survol = V.B.survol = null;
    for (const p of [V.A, V.B]) if (fiche(p)) colorer(p);
    if (enMiroir()) entete(V.B);
    toutRedire(); ecrire(true);
    ici?.focus({ preventScroll: true });
  }
  // La première place utile dans la présentation affichée ; sur la page d'origine, une phrase sans place exacte n'y est pas.
  const placeDe = (p, x) => (vueDe(p) === "original" ? x.f.find(f => boitesPdf(p, f) || f.n) : null) || x.f[0];
  const nouvelleVisee = p => (p.visee = (p.visee || 0) + 1);   // une autre place est demandée : rien à corriger pour la précédente
  async function montrer(p, id, comment = GLISSE, plus) {
    const x = de(p, id);
    if (!x?.f.length) return;
    p.geste = false; const moi = nouvelleVisee(p);
    if (vueDe(p) === "site") {   // sans attendre le site : la fiche et l'autre document n'ont pas à le faire
      if (!p.site?.pret) p.site?.dire("montrer", { id, ...plus });   // pas encore chargée, la page y va dès que son texte est là
      if (p.blocs[0]) remplir(p, p.blocs[0]).then(() => { if (p.prop === id || plus?.focus) p.site?.dire("montrer", { id, doux: comment === "smooth", ...plus }); });
      return;
    }
    const b = p.blocs[pageDe(p, placeDe(p, x)) - 1], jeton = p.jeton;
    if (!b || !p.defile.clientWidth) return;
    await jusqua(p, b);
    if (p.jeton !== jeton || p.visee !== moi) return;
    const f = b.querySelector(`.pg-forme[data-id="${CSS.escape(id)}"]`);
    if (!f) return void p.defile.scrollTo({ top: b.offsetTop, behavior: comment });
    if (plus?.reste) { const r = f.getBoundingClientRect(), z = p.defile.getBoundingClientRect(), trop = Math.min(r.bottom - z.bottom + plus.reste, r.top - z.top - 12); if (trop > 0) p.defile.scrollTo({ top: p.defile.scrollTop + trop, behavior: comment }); return; }   // sans faire sortir le début par le haut
    const r = f.getBBox(), haut = b.offsetTop + r.y - Math.min(140, p.defile.clientHeight * .28);
    const gauche = Math.max(0, b.offsetLeft + r.x + r.width / 2 - p.defile.clientWidth / 2);
    const depuis = p.defile.scrollTop, ecran = p.defile.clientHeight;
    if (comment === "smooth" && Math.abs(haut - depuis) > 4 * ecran) p.defile.scrollTo({ top: haut - Math.sign(haut - depuis) * 1.2 * ecran, behavior: "instant" });   // cent pages ne se traversent pas : on s'approche, puis on glisse
    p.defile.scrollTo({ top: Math.max(0, haut), left: gauche, behavior: comment });
    signer(p, id, comment === "smooth" && Math.abs(haut - depuis) > 40 ? 380 : 0);
    if (b.dataset.vue !== "texte" && !AU_DOIGT) return;
    // des pages écrites en chemin, une police ou une image ont pu pousser le texte : une correction, sauf si le visiteur a pris la main
    for (const ms of AU_DOIGT ? [150, 900] : [900]) setTimeout(() => {
      const g = b.querySelector(`.pg-forme[data-id="${CSS.escape(id)}"]`); if (p.visee !== moi || p.jeton !== jeton || p.geste || !g) return;
      const but = Math.max(0, b.offsetTop + g.getBBox().y - Math.min(140, p.defile.clientHeight * .28));
      if (Math.abs(but - p.defile.scrollTop) > 40) p.defile.scrollTo({ top: but, behavior: "instant" });
    }, ms);
  }
  // Une page de texte n'a sa hauteur qu'une fois écrite : celles qui entourent la place visée arrivent d'abord. Pas toutes les précédentes :
  // un programme de deux cents pages, écrit d'un coup, fait planter un téléphone.
  const jusqua = (p, b) => { const n = +b.dataset.n - 1; return Promise.all((b.dataset.vue === "texte" ? p.blocs.slice(Math.max(0, n - 5), n + 2) : [b]).map(x => remplir(p, x))); };
  function voisine(p, id, pas, focus) {
    const l = fiche(p).propositions.filter(x => x.f.length), i = l.findIndex(x => x.id === id), x = l[clamp(i + pas, 0, l.length - 1)];
    if (!x) return;
    if (!focus) return epingler(p, x.id, { viser: true });
    if (vueDe(p) === "site") return void montrer(p, x.id, GLISSE, { focus: true });
    montrer(p, x.id).then(() => p.defile.querySelector(`.pg-forme[data-id="${CSS.escape(x.id)}"]`)?.focus({ preventScroll: true }));
  }
  // B suit le sujet de A : la première proposition comparable, à défaut la première du sujet, sinon aucune (et on le dit).
  async function aligner(force) {
    const a = de(V.A, V.A.prop), s = sujetDe(a), b = de(V.B, V.B.prop);
    if (!a || !fiche(V.B) || (!force && s && sujetDe(b) === s)) return;
    const l = fiche(V.B).propositions.filter(x => x.f.length && relationDe(a, x));
    const x = l.find(x => !["sans", "noq"].includes(relationDe(a, x))) || l[0];
    V.B.prop = x ? x.id : null; colorer(V.B);
    if (x) await montrer(V.B, x.id);
  }
  function pageCourante(p) {
    const milieu = p.defile.scrollTop + p.defile.clientHeight * .4, b = p.blocs?.filter(b => b.offsetTop <= milieu).at(-1);
    if (!b || +b.dataset.n === p.page) return;
    p.page = +b.dataset.n; if (p.selPage) p.selPage.value = p.page;
    ecrireTard();
  }
  async function allerPage(p, n, comment = GLISSE) {
    const b = p.blocs[clamp(n, 1, p.blocs.length) - 1], jeton = p.jeton; nouvelleVisee(p);
    await jusqua(p, b); if (p.jeton === jeton) p.defile.scrollTo({ top: b.offsetTop, behavior: comment });
  }
  // Même endroit sous les yeux après un changement d'échelle ou de présentation.
  function zoomer(p, sens) {
    const i = ZOOMS.indexOf(zoomDe(p)) + sens;
    if (!ZOOMS[i]) return;
    const d = p.defile, b = p.blocs[p.page - 1], part = (d.scrollTop + d.clientHeight / 2 - b.offsetTop) / b.offsetHeight, travers = (d.scrollLeft + d.clientWidth / 2) / d.scrollWidth;
    if (vueDe(p) === "site") { p.zoom = ZOOMS[i]; p.motZoom.textContent = p.zoom + " %"; p.el.style.setProperty("--z", p.zoom / 100); return ecrire(); }
    p.zoom = ZOOMS[i]; p.motZoom.textContent = p.zoom + " %"; p.el.style.setProperty("--z", zoomDe(p) / 100);
    if (b.cadre) calquer(p, b);
    d.scrollTo({ top: b.offsetTop + part * b.offsetHeight - d.clientHeight / 2, left: travers * d.scrollWidth - d.clientWidth / 2, behavior: "auto" });
    ecrire();
  }
  async function changerVue(p, vue) {
    p.vue = vue; const n = p.page;
    entete(p); feuilles(p);
    if (p.prop) await montrer(p, p.prop, "auto"); else allerPage(p, n, "auto");
    if (p === V.B) cles();
    dessinerFiche(); ecrire();
    p.tete.querySelector("[data-vue][aria-pressed=true]")?.focus({ preventScroll: true });
  }
  async function changerDocument(p, cle) {
    const s = sujetDe(de(V.A, V.A.prop));
    Object.assign(p, { doc: cle, prop: null, page: 1, vue: "", pdf: false, zoom: 0, survol: null }); V.versions[p.cote] = null;
    if (!await charger(p)) return;
    if (p === V.B && V.suivre && s) await aligner(true);
    if (p === V.A) { filAriane(); if (enMiroir()) { V.B.prop = null; entete(V.B); } }
    toutRedire(); ecrire(true);
    p.tete.querySelector(".pg-choix")?.focus({ preventScroll: true });
  }
  // Le document en regard : un autre candidat qui parle de ce sujet, d'abord parmi ceux de la vue quittée ; à défaut, le plus fourni.
  function enRegard(s) {
    const vus = new Set((new URLSearchParams(V.carte).get("candidats") || "").split(",")), prefere = d => +(vus.has(d.c) && (!s || n(d) > 0));
    const autres = docs().filter(d => d.c !== fiche(V.A).c), n = d => (s ? d.sujets[s] || 0 : 0);
    return (autres.length ? autres : docs().filter(d => d.cle !== V.A.doc)).sort((a, b) => prefere(b) - prefere(a) || n(b) - n(a) || b.n - a.n || a.cle.localeCompare(b.cle))[0]?.cle || null;
  }
  async function basculerMiroir(ouvert, cle, prop) {
    const s = sujetDe(de(V.A, V.A.prop)), garde = V.B.doc && (!s || docs().find(d => d.cle === V.B.doc)?.sujets[s]) ? V.B.doc : null;
    V.miroir = ouvert; V.cote = "A"; main.dataset.cote = "A"; reglages(false);
    if (ouvert) {
      const vise = cle || garde || enRegard(s);
      if (!vise) { V.miroir = false; return; }
      V.B.survol = null;
      if (vise !== V.B.doc || !fiche(V.B)) { Object.assign(V.B, { doc: vise, prop: prop || null, page: 1, zoom: 0, vue: "", pdf: false }); poserMiroir(); if (!await charger(V.B)) return; }
      else if (prop) V.B.prop = prop;
      poserMiroir(); entete(V.A); entete(V.B);
      if (V.suivre && !prop) await aligner();
    } else { poserMiroir(); entete(V.A); }
    V.A.el.style.setProperty("--z", zoomDe(V.A) / 100);   // la colonne a changé de largeur
    if (V.A.prop) await montrer(V.A, V.A.prop, "auto");
    toutRedire(); ecrire(true);
  }
  const poserMiroir = () => { main.classList.toggle("miroir", enMiroir()); V.B.el.hidden = !enMiroir(); main.dataset.cote = V.cote; ruban(); };
  async function inverser() {
    const cles = ["doc", "prop", "page", "zoom", "vue", "pdf"], a = cles.map(k => V.A[k]), b = cles.map(k => V.B[k]);
    cles.forEach((k, i) => { V.A[k] = b[i]; V.B[k] = a[i]; });
    [V.versions.A, V.versions.B] = [V.versions.B, V.versions.A];
    await Promise.all([charger(V.A), charger(V.B)]);
    filAriane(); toutRedire(); ecrire(true);
  }

  // ---------- la fiche : celle de la carte ----------
  // propDetail (fiche.js) écrit la fiche, avec les données de la carte : aucune copie ici. Autour d'elle, dans leurs propres cadres,
  // ce que seule cette page sait dire : le pas à pas du document (BARRE), et la place du passage (SUITE).
  let PRET = false;   // l'export complet est lu ; les contours, eux, ne l'attendent pas
  const lignePubliee = x => (x ? PAR_UID.get(x.id) || null : null);
  const ficheDe = x => porteuse(lignePubliee(x));   // une reprise ouvre la fiche de sa référence, comme sur la carte
  const lettre = p => { const e = creer("span", "pg-lettre", p.cote); e.title = `Document ${p.cote}`; return e; };
  const LU = new Map();   // où on en était dans chaque fiche : survoler un contour puis revenir ne fait pas perdre sa ligne
  function dessinerFiche() {
    const a = vu(V.A), b = enMiroir() ? vu(V.B) : null, lu = enMiroir() ? V.lu : "A", x = lu === "B" ? b : a, box = $("detail"), corps = $("detailCorps");
    const cle = [V.A.doc, a?.id, b?.id, V.miroir, lu].join("|"), ici = FICHE.contains(document.activeElement) ? document.activeElement : null;
    const nom = e => e.getAttribute("aria-label") || e.textContent, quoi = ici && nom(ici);
    if (FICHE.dataset.cle) LU.set(FICHE.dataset.cle, corps.scrollTop);
    hideTip();
    if (PETIT.matches && !a && !b) V.feuille = false;   // rien de choisi : pas de tiroir, le document a tout l'écran
    FICHE.classList.toggle("vide", !a && !b);
    box.replaceChildren(); box.classList.remove("guide", "a-cand"); box.style.removeProperty("--cand"); box.head = null;
    if (a || b) { box.head = creer("div", "detail-head"); box.append(box.head); }
    if (!a && !b) { if (!PETIT.matches) sommaire(box); }
    else if (!PRET || (enMiroir() && !fiche(V.B))) box.append(creer("p", "muted", "Chargement de la fiche…"));
    else if (!lu) comparer(box, a, b);
    else if (x) lireProposition(box, x);
    else box.append(creer("p", "muted", `Aucune proposition choisie dans ${lu}.`));
    corps.replaceChildren(...[...box.childNodes].filter(n => n !== box.head)); box.append(corps);
    if (PETIT.matches && box.head) corps.prepend(box.head);   // dans le tiroir, l'en-tête défile avec le reste
    // une rubrique du site citée par la fiche (« Comprendre ce classement ») est sur la page de la carte
    for (const l of box.querySelectorAll('a[href^="#"]')) l.href = "/" + l.getAttribute("href");
    barre(a, b, lu); suite(a, b, lu); poignee(a, b);
    (PETIT.matches ? corps : FICHE).append(SUITE);
    // La fiche se redessine entière : qui est dedans au clavier garde la même commande, à défaut le titre.
    if (ici && !ici.isConnected) {
      const meme = [...FICHE.querySelectorAll("a, button, summary")].find(e => nom(e) === quoi), titre = box.querySelector("h3, h2");
      if (titre) titre.tabIndex = -1;
      (meme || titre)?.focus({ preventScroll: true });
    }
    FICHE.classList.toggle("ouverte", V.feuille);
    corps.scrollTop = LU.get(cle) || 0; FICHE.dataset.cle = cle;
  }
  function poignee(a, b) {
    const rel = b && REL.get(relationDe(a, b)), dit = rel ? `${rel.signe} ${rel.mots}` : enMiroir() && sujetDe(a) ? (b ? "Autre sujet en face" : "Rien sur ce sujet en face") : "";
    POIGNEE.replaceChildren(creer("b", "", V.feuille ? "Revenir au programme" : (a || b)?.title || ""), creer("span", "muted", V.feuille ? "" : dit));
    POIGNEE.setAttribute("aria-expanded", String(V.feuille)); POIGNEE.setAttribute("aria-label", V.feuille ? "Refermer la fiche et revenir au programme" : `${(a || b)?.title || ""}${dit ? ". " + dit : ""}. Ouvrir la fiche`);
  }
  // Principe, constat, passage pas encore classé : la carte n'en a pas de fiche. Les mêmes blocs, sans ce que l'Atlas n'en dit pas.
  function lireProposition(box, x) {
    const p = ficheDe(x), q = lignePubliee(x);
    if (p) return propDetail(box, p);
    if (!q) return void box.append(creer("p", "muted", "Cette proposition n’est plus publiée."));
    enteteFiche(box, { c: q.c, t: q.t, st: "", titre: q.title }); couleurFiche(box, q.c);
    resumeDetail(box, q); extraitDetail(box, q);
    const d = creer("p", "fiche-statut"), [mot, sens] = q.ro === "a_classer" ? ["Pas encore classé.", "L’Atlas ne place ni ne compare ce passage pour l’instant."]
      : ["Sans mesure précise.", "Principe, constat ou objectif : l’Atlas ne le place pas et ne le compare pas."];
    d.append(creer("b", "", mot), " " + sens); box.append(d);
  }
  // Au-dessus de la fiche : où l'on en est dans le document et, en miroir, la comparaison ou l'une des deux fiches entières.
  function barre(a, b, lu) {
    const p = lu === "B" ? V.B : V.A, x = lu === "B" ? b : a;
    BARRE.replaceChildren(); BARRE.hidden = !a && !b;
    if (enMiroir()) {
      const s = creer("span", "seg"); s.setAttribute("role", "group"); s.setAttribute("aria-label", "Fiche affichée");
      for (const [k, mot, titre] of [["", "Comparer", "Comparer les deux passages"], ...[V.A, V.B].map(q => [q.cote, q.cote, `Fiche entière : ${CANDS.get(docs().find(d => d.cle === q.doc).c).name}`])]) {
        const t = bouton(mot, () => { V.lu = k; dessinerFiche(); }, ""); t.title = titre; if (k) t.setAttribute("aria-label", titre);
        t.setAttribute("aria-pressed", String(k === lu)); s.append(t);
      }
      BARRE.append(s);
    }
    const etat = p.survol || (!lu && V.B.survol) ? "Aperçu" : enMiroir() ? "" : "Proposition gardée";
    BARRE.append(creer("span", "pg-etat", etat));
    if (!x) return;
    const l = fiche(p).propositions.filter(y => y.f.length), i = l.findIndex(y => y.id === x.id), n = creer("span", "pg-pas");
    n.append(petit("‹", "Proposition précédente", () => voisine(p, x.id, -1)), creer("span", "muted", i < 0 ? "–" : `${i + 1} / ${l.length}`), petit("›", "Proposition suivante", () => voisine(p, x.id, 1)));
    if (PETIT.matches && !V.feuille) { const f = petit("×", "Ne plus garder cette proposition", detacher); f.classList.add("pg-lacher"); n.append(f); }
    BARRE.append(n);
  }
  // Sous la fiche : ce que le document ajoute à la proposition (passage redit, place incomplète, mêmes mots, autres documents).
  function suite(a, b, lu) {
    const l = [];
    for (const [p, x] of [[V.A, a], [V.B, b]]) if (x && (!lu || lu === p.cote)) l.push(...notes(p, x, !lu));
    // un document par candidat, celui qui en dit le plus sur ce sujet
    const s = sujetDe(a), par = new Map();
    for (const d of s ? docs() : []) if (d.sujets[s] && d.c !== fiche(V.A).c && !(enMiroir() && d.c === fiche(V.B)?.c) && !(par.get(d.c)?.sujets[s] >= d.sujets[s])) par.set(d.c, d);
    const autres = [...par.values()];
    if (autres.length) {
      const m = creer("p", "pg-ailleurs", "Même sujet, en miroir : ");
      for (const d of autres) {
        const t = bouton("", () => basculerMiroir(true, d.cle), "sj-btn"); t.append(etoileEl(d.c), candShort(d.c), creer("span", "muted", String(d.sujets[s])));
        t.title = `${CANDS.get(d.c).name}, ${nomDoc(d)} : ${nbProps(d.sujets[s])}`; m.append(t);
      }
      l.push(m);
    }
    SUITE.hidden = !l.length || !PRET;
    if (l.length) SUITE.replaceChildren(voix("Dans ce document"), ...l);
  }
  const raison = (x, p = V.A) => (x.perimee ? "sa citation a changé depuis la préparation du document" : RAISONS[(fiche(p).direct && manqueEnDirect(p, x.f[0] || {})) || [...x.f, ...(x.x || [])].find(f => f.raison)?.raison] || "place inconnue");
  function notes(p, x, court) {
    const l = [], d = fiche(p), ligne = (...quoi) => { const e = creer("p"); if (enMiroir() && court) e.append(lettre(p), " "); e.append(...quoi); l.push(e); };
    const suivre = (mots, action) => bouton(mots, action), liste = es => es.flatMap((e, i) => (i ? [", ", e] : [e]));
    if (x.lu) ligne(`Relevée le ${jour(x.lu)} dans une version précédente, et retrouvée mot pour mot dans celle-ci.`);
    if (x.ref) ligne(`${x.ro === "reprise" ? "Ce passage redit" : "Ce passage fait partie de"} « ${x.ref.title} ». L’Atlas compte cette proposition une seule fois : la fiche est la sienne.`);
    const manques = [...(x.x || []), ...(mode(p) !== "prepare" ? x.f.filter(f => manqueEnDirect(p, f)).map(f => ({ raison: manqueEnDirect(p, f) })) : vueDe(p) === "original" ? x.f.filter(f => f.raison) : [])];
    if (["original", "site"].includes(vueDe(p)) && p.invisibles?.has(x.id)) manques.push({ raison: vueDe(p) === "site" ? "repliee" : "cachee" });
    if (x.perimee) ligne("La citation a changé depuis la préparation de ce document : son contour n’est pas montré.");
    else if (manques.length) ligne(`${x.f.length > manques.length || (x.x && x.f.length) ? "Contour partiel" : "Sans contour sur cette page"} : ${[...new Set(manques.map(f => RAISONS[f.raison]))].join(" ; ")}.`);
    for (const f of x.f) {
      const lu = f.lu?.[mode(p)];
      if (dessine(p) && f.pdf && f.pdf !== f.p) ligne(`Citation notée p. ${f.p}, retrouvée p. ${f.pdf} seulement.`);
      if (lu?.egalite === "typographie") ligne("Mêmes mots que la citation, écrits un peu autrement ici (apostrophe, tiret, coupure de ligne ou espace).");
      if (lu?.entourage === false) ligne("La citation est retrouvée, mais ce qui l’entoure a changé.");
    }
    if (court) return l;
    if (x.f.length > 1) ligne(`Une proposition, ${x.f.length} passages : `, ...liste(x.f.map((f, i) => suivre(d.pages.length > 1 ? `p. ${f.p}` : String(i + 1), () => allerFragment(p, x, f)))));
    // D'autres propositions portent les mêmes mots : y donner accès sans viser un contour caché.
    const memes = d.propositions.filter(y => y.id !== x.id && y.f.some(g => x.f.some(f => {
      if (mode(p) === "prepare") { const s = f.place || f, t = g.place || g; return s.i === t.i && s.d < t.f && t.d < s.f; }
      const u = f.ou?.[mode(p)], v = g.ou?.[mode(p)];
      return u && v && u[0] === v[0] && u[3] === v[3] && u[1] < v[2] && v[1] < u[2];
    })));
    if (memes.length) ligne("Aussi sur ces mots : ", ...liste(memes.map(y => suivre(y.title, () => epingler(p, y.id, { viser: true })))));
    const ailleurs = (INDEX.propositions[x.id] || []).filter(c => c !== p.doc);
    if (ailleurs.length) ligne("Aussi dans : ", ...liste(ailleurs.map(c => suivre(nomDoc(docs().find(y => y.cle === c)), async () => { await changerDocument(p, c); epingler(p, x.id, { viser: true, pas: false }); }))));
    return l;
  }
  async function allerFragment(p, x, f) {
    if (vueDe(p) === "site") return montrer(p, x.id, GLISSE, { k: x.f.indexOf(f) });
    const b = p.blocs[pageDe(p, f) - 1]; nouvelleVisee(p); await jusqua(p, b);
    if (b.ancres) { const q = ancresDe(b, x)[0]?.[0]; p.defile.scrollTo({ top: Math.max(0, b.offsetTop + (q ? q[1] : 0) - 120), behavior: GLISSE }); return; }
    const r = vueDe(p) === "original" && boitesPdf(p, f) ? boitesPdf(p, f)[0][1] * b.offsetHeight / 100 : [...b.querySelectorAll(`[data-ancre~="${x.i}"]`)][0]?.offsetTop || 0;
    p.defile.scrollTo({ top: Math.max(0, b.offsetTop + r - 120), behavior: GLISSE });
  }
  // Rien de choisi : le guide de la carte, pour cette page, puis toutes les propositions dans l'ordre du document.
  function sommaire(box) {
    const d = fiche(V.A);
    if (!d) return;
    box.classList.add("guide");
    if (V.A.absente) box.append(creer("p", "pg-avis", "La proposition demandée n’a pas de place connue dans ce document."));
    const pas = creer("ol", "guide-pas");
    for (const [mot, sens] of [["Un contour, une proposition.", "L’Atlas le trace à la place exacte du passage ; le document lui-même n’est pas modifié."],
      ["Survoler pour lire, cliquer pour garder.", "La fiche est la même que sur la carte."],
      ["« Miroir » pour comparer.", "Un autre programme se met en regard, sur le même sujet."]]) { const li = creer("li"); li.append(creer("b", "", mot), " " + sens); pas.append(li); }
    const sans = d.propositions.filter(x => sansPlace(V.A, x)), liste = creer("div", "axlist pg-liste");
    let page = null, ul = null;
    for (const x of d.propositions) if (!sans.includes(x)) {
      if (!ul || (d.pages.length > 1 && x.f[0].p !== page)) { page = x.f[0].p; if (d.pages.length > 1) liste.append(creer("h4", "", `Page ${page}`)); liste.append(ul = creer("ul")); }
      ul.append(ligneProp(x));
    }
    box.append(creer("h2", "guide-titre", "Lire ce programme"), pas, creer("h4", "fiche-groupe", nbProps(d.propositions.length - sans.length) + ", dans l’ordre du document"), liste);
    if (sans.length) { const u = creer("ul"); for (const x of sans) u.append(creer("li", "", `${x.title} : ${raison(x)}`)); box.append(replie("sans-place", `${nbProps(sans.length)} sans place connue`, u)); }
  }

  // ---------- deux passages en regard, avec les blocs de la même fiche ----------
  function verdict(rel, petit) {
    const { signe, mots } = REL.get(rel), e = creer("div", "sj-rel pg-verdict" + (petit ? " petit" : "")), b = creer("b"); e.dataset.rel = rel;
    b.append(creer("span", "pg-signe-mot", signe), " " + mots); e.append(b); return e;
  }
  function comparer(box, a, b) {
    const s = sujetDe(a), su = s && sujets().get(s), rel = relationDe(a, b), c = p => fiche(p).c, ref = lignePubliee(a || b);
    enteteFiche(box, { c: c(V.A), t: su?.t || ref.t, st: "", titre: su ? su.label : a ? "Passage sans sujet" : "Choisissez une proposition dans A" });
    // l'en-tête de la fiche, avec ses deux auteurs
    const qui = box.head.querySelector(".fil-qui"), autre = { head: creer("div") };
    enteteFiche(autre, { c: c(V.B), t: su?.t || ref.t, titre: "B" });
    const nomB = creer("p", "fil-titre fil-haut fil-qui"); nomB.append(lettre(V.B), autre.head.querySelector(".fil-qui > *"));
    qui.prepend(lettre(V.A)); qui.after(nomB);
    if (rel) questions(box, ficheDe(a), ficheDe(b), rel);
    for (const [p, x] of [[V.A, a], [V.B, b]]) {
      const abs = p === V.B && !x && s && absence(s);
      if (abs) { box.append(abs); continue; }
      const d = creer("div", "pg-cote"), h = creer("h4", "fiche-groupe"), q = lignePubliee(x);
      h.append(lettre(p), etoileEl(c(p)), candName(c(p))); d.append(h); couleurFiche(d, c(p));
      if (q) { const t = creer("p", "fiche-texte"); t.append(creer("b", "", q.title)); d.append(t); extraitDetail(d, q); d.append(bouton("Lire la fiche entière", () => { V.lu = p.cote; dessinerFiche(); }, "linkbtn contexte")); }
      else d.append(creer("p", "muted", "Aucune proposition choisie."));
      box.append(d);
    }
    if (a && b && s !== sujetDe(b)) {
      const t = sujetDe(b), x = t && fiche(V.A).propositions.find(x => x.f.length && sujetDe(x) === t);
      box.append(creer("p", "muted", t ? `Autre sujet dans B : ${sujets().get(t).label}. Rien n’est comparé.` : "Le passage de B n’a pas de sujet : rien n’est comparé."));
      if (x) box.append(bouton("Suivre ce sujet dans A", () => epingler(V.A, x.id, { viser: true, suivre: false }), "sj-btn"));
    }
    if (rel) jauges(box, ficheDe(a), ficheDe(b));
    if (!s) return;
    const actions = creer("div", "sj-actions"), tous = creer("a", "sj-btn", "Comparer les candidats sur ce sujet"), page = lienPage(su);
    tous.href = versCarte(a, true); actions.append(...[tous, page].filter(Boolean)); box.append(actions);
  }
  // Question par question, comme dans la fiche d'une proposition. Un silence n'est pas une réponse : il garde ses mots.
  function questions(box, a, b, rel) {
    const qs = questionsDe(a.st) || [], regles = creer("div");
    box.append(creer("h4", "fiche-groupe", qs.length ? "Classement par l’Atlas" : "Le même sujet"));
    if (qs.length) box.append(noteCodage());
    box.append(verdict(rel), creer("p", "muted sj-regle", SENS[rel] || "Le même sujet, pas forcément le même avis."));
    const mot = (x, Q, i) => Q.options[x.rp?.[i]] || { N: SILENCES.indeterminees[0](), X: "Ne touche pas à cette question" }[x.rp?.[i]] || SILENCES.nonLues[0]();
    qs.forEach((Q, i) => {
      const r = relation(a, b, Q.cle || String(i + 1)), d = creer("div", "sj-reponse");
      d.append(creer("span", "", Q.question));
      for (const [p, x] of [[V.A, a], [V.B, b]]) { const e = creer(x.rp?.[i] in Q.options ? "b" : "span", "pg-rep"); e.append(lettre(p), creer("span", "", mot(x, Q, i))); d.append(e); }
      box.append(d);
      if (qs.length > 1) box.append(verdict(r, true));
      if (Q.camps?.length >= 2) regles.append(creer("p", "muted sj-regle", (Q.court || Q.question) + " · " + texteCamps(Q) + "."));
    });
    if (regles.childNodes.length) box.append(replie("regles", "Comment lire les rapprochements ?", regles));
  }
  // La jauge de la fiche (slider), avec les deux propositions sur la même piste : chacune un rond, de la couleur de son candidat.
  function jauges(box, a, b) {
    const zone = creer("div"), reste = creer("div"), autres = [], notes = k => [[V.A, a], [V.B, b]].map(([p, x]) => [p, x, AXES[k].get(x)]);
    for (const k of tousLesAxes([])) {
      const l = notes(k), [premier, second] = l.filter(([, , v]) => v != null);
      if (!premier) continue;
      const s = slider(k, { value: premier[2], p: premier[1] }), mots = l.map(([p, , v]) => `${p.cote} ${v == null ? "sans note" : motAxe(k, v)}`);
      if (second) s.querySelector(".sl-track").append(slider(k, { value: second[2], p: second[1] }).querySelector(".sl-mark"));
      [premier, second].filter(Boolean).forEach(([p, x], i) => { const m = s.querySelectorAll(".sl-mark")[i]; m.style.setProperty("--cand", candColor(x.c)); m.dataset.cote = p.cote; });
      s.querySelector(".sl-val").textContent = mots.join(" · ");
      s.setAttribute("aria-label", `${uiOf(k).title}, de « ${uiOf(k).poles[0]} » à « ${uiOf(k).poles[1]} ». ${mots.join(". ")}`);
      if (AXES_RANGEES.includes(k)) zone.append(s); else { reste.append(s); autres.push(uiOf(k).title); }
    }
    if (!zone.childNodes.length && !autres.length) return;
    if (!zone.childNodes.length) zone.append(creer("p", "muted", "Aucune note d’orientation. Une absence de note n’est pas une position neutre."));
    const cle = creer("p", "sl-cle");
    for (const [p, x] of [[V.A, a], [V.B, b]]) { const e = creer("span"), r = creer("span", "sl-rond"); r.style.setProperty("--cand", candColor(x.c)); e.append(r, `${p.cote}, ${candShort(x.c)}`); cle.append(e); }
    box.append(creer("h4", "fiche-groupe", "Où elles se placent"), zone, cle);
    if (autres.length) box.append(repliAnalyse("axes", "Autres axes", autres.join(" · "), reste));
  }
  // Trois absences différentes : pas dans ce document, pas dans les documents lus, et jamais « pas de position ».
  function absence(s) {
    const c = fiche(V.B).c, nom = CANDS.get(c).name, total = INDEX.sujets[c]?.[s] || 0, su = sujets().get(s);
    if (fiche(V.B).propositions.some(x => sujetDe(x) === s)) return null;
    const d = creer("div", "pg-absence"), h = creer("h4", "fiche-groupe");
    h.append(lettre(V.B), etoileEl(c), nom); d.append(h, creer("p", "fiche-texte", "Aucune proposition sur ce sujet dans ce document."));
    if (total) {
      d.append(creer("p", "muted", `Dans l’ensemble des textes de ${nom} lus par l’Atlas : ${nbProps(total)}.`));
      if (su.page) { const a = creer("a", "", "Les lire"); a.href = `/themes/${su.t}/${s}#c-${c}`; d.lastChild.append(" ", a); }
    } else d.append(creer("p", "muted", `Aucune non plus dans les autres textes de ${nom} lus par l’Atlas. Cela ne dit pas que ${nom} n’a pas de position : elle peut être ailleurs.`));
    return d;
  }

  // ---------- les commandes de la fiche, ici ----------
  // La fiche appelle ces fonctions de la carte par leur nom. Sans carte à l'écran, elles mènent au document, ou à la vue quittée.
  function surLaCarte(ecarts) {
    const q = new URLSearchParams(V.carte);
    for (const k of ["fiche", "etoile", "proposition", "themeOuvert", "cadre", "question", "noms", "vue", "sujet", "affichage"]) q.delete(k);
    for (const [k, v] of Object.entries(ecarts)) q.set(k, v);
    location.href = "/#carte?" + lisible(q);
  }
  function brancherFiche() {
    render = renderDetail = dessinerFiche;
    planUrl = revealDetail = () => {};
    ecrireUrl = () => ecrire();   // la page d'un sujet propose de revenir à cette adresse
    fermerFiche = detacher;
    selectCand = c => surLaCarte({ fiche: c });
    allerTheme = t => surLaCarte({ themeOuvert: t });
    ouvrirSujet = id => surLaCarte({ sujet: id, affichage: "sujet" });
    allerAffichage = () => { const x = V.lu === "B" ? vu(V.B) : vu(V.A), p = ficheDe(x); surLaCarte(p ? { proposition: p.id } : {}); };
    // une autre proposition : dans un document à l'écran, sinon dans un document à mettre en regard, sinon sur la carte
    goToProp = async (_, p) => {
      const memes = [p, ...(RATTACHEES.get(p.id) || [])], ici = [V.A, V.B].filter(q => fiche(q) && (q === V.A || enMiroir()));
      for (const q of ici) { const x = memes.find(m => fiche(q).par.get(m.id)?.f.length); if (x) return epingler(q, x.id, { viser: true }); }
      const x = memes.find(m => INDEX.propositions[m.id]);
      if (!x) return surLaCarte({ proposition: p.id });
      if (p.c !== fiche(V.A).c) return basculerMiroir(true, INDEX.propositions[x.id][0], x.id);
      await changerDocument(V.A, INDEX.propositions[x.id][0]); epingler(V.A, x.id, { viser: true, pas: false });
    };
    initSurvol();
  }

  // ---------- barre ----------
  function majActions() {
    const m = enMiroir(), etat = (b, v) => b.setAttribute("aria-pressed", String(v));
    icones.miroir.textContent = m ? "Lecture simple" : "Miroir";
    icones.miroir.title = m ? "Revenir à un seul document" : "Mettre un autre programme en regard";
    etat(icones.suivre, V.suivre); etat(icones.contours, V.contours);
    icones.suivre.hidden = icones.inverser.hidden = !m;
    const garde = de(V.A, V.A.prop);
    icones.carte.href = versCarte(garde && lue(garde) ? garde : null); icones.carte.hidden = !garde;   // sans proposition, « Constellation » est déjà dans le bandeau et le fil
    icones.retour.hidden = !V.carte;
    icones.retour.href = "/#carte?" + V.carte;
    for (const p of [V.A, V.B]) { const b = icones["cote" + p.cote]; b.textContent = fiche(p) ? `${p.cote} · ${candShort(fiche(p).c)}` : p.cote; etat(b, V.cote === p.cote); }
    main.classList.toggle("sans-contours", !V.contours); if (!RUBAN.childNodes.length) ruban();
  }
  function filAriane() {
    const d = fiche(V.A), li = main.querySelectorAll(".pg-fil li"), a = li[2]?.querySelector("a");
    if (a) { a.href = `/candidats/${d.c}`; a.replaceChildren(etoileEl(d.c), CANDS.get(d.c).name); }
    document.title = `${d.titre} · ${CANDS.get(d.c).name}`;
  }
  // Retour du navigateur : on relit l'adresse, et seul ce qui a changé de document ou de présentation est rechargé.
  async function revenir() {
    const avant = [V.A, V.B].map(p => fiche(p) && p.doc + vueDe(p) + dessine(p));
    poser(lireAdresse()); poserMiroir();
    await Promise.all([V.A, V.B].map(async (p, i) => {
      if (p === V.B && !V.miroir) return;
      if (!fiche(p) || p.doc + vueDe(p) + dessine(p) !== avant[i]) return charger(p);
      p.el.style.setProperty("--z", zoomDe(p) / 100); p.absente = null;
      entete(p); for (const b of p.blocs) if (b.pret) calquer(p, b);
      if (p.prop) await montrer(p, p.prop, "auto"); else allerPage(p, p.page, "auto");
    }));
    if (fiche(V.A)) filAriane();
    if (enMiroir() && fiche(V.B)) entete(V.B);
    main.dataset.cote = V.cote;
    toutRedire(); ecrire();
  }

  (async () => {
    try { INDEX = await lire("/programme/donnees/index.json"); } catch { return; }   // sans données : la liste écrite par le serveur reste
    D = { proposals: [], sous_themes: Object.entries(INDEX.fiches_sujets).map(([id, s]) => ({ id, ...s })), themes: [], meta: {} };
    CANDS = new Map(Object.entries(INDEX.candidats).map(([id, c]) => [id, { id, ...c }]));
    THEMES = new Map();
    state.affichage = "sujet";   // comme dans cette vue, aucun axe n'est à l'écran : la fiche choisit ceux où la proposition est notée
    poser(lireAdresse());
    if (DIRECT && !TELEPHONE) for (const p of V.miroir ? [V.A, V.B] : [V.A]) if (p.pdf && p.vue !== "texte" && docs().find(d => d.cle === p.doc)?.format === "pdf") LecteurPDF.ouvrir(p.doc).catch(() => {});   // sans attendre les citations
    construire(); poserMiroir(); theme(); brancherFiche();
    // La fiche lit l'export entier, comme la carte (déjà dans le navigateur si l'on en vient) ; les contours n'attendent pas.
    lire(DATA_URL).then(data => { poserDonnees(data); DEPART = copieVue(state); PRET = true; toutRedire(); }).catch(e => { console.error(e); if ($("detailCorps")) $("detailCorps").append(creer("p", "pg-avis", "Fiche indisponible : les données de l’Atlas n’ont pas pu être lues.")); });
    await Promise.all([charger(V.A), V.miroir ? charger(V.B) : null]);
    if (fiche(V.A)) filAriane();
    if (enMiroir() && V.suivre && V.A.prop && !V.B.prop) await aligner();
    if (enMiroir() && fiche(V.B)) entete(V.B);
    toutRedire(); ecrire();
    main.classList.add("pret");
    addEventListener("popstate", revenir);
  })();
  // etoileEl choisit la couleur claire ou sombre d'un candidat d'après data-dark (donnees.js) : le bouton du bandeau change le thème.
  function theme() {
    const r = document.documentElement, sombre = matchMedia("(prefers-color-scheme: dark)");
    const suivre = () => { const n = (r.dataset.theme ? r.dataset.theme === "dark" : sombre.matches) ? "1" : "0"; if (r.dataset.dark === n) return; r.dataset.dark = n; if (V.A.fiche) { for (const p of [V.A, V.B]) if (fiche(p)) { p.el.style.setProperty("--cc", candColor(fiche(p).c)); entete(p); } filAriane(); toutRedire(); } };
    new MutationObserver(suivre).observe(r, { attributes: true, attributeFilter: ["data-theme"] }); sombre.addEventListener("change", suivre); suivre();
  }
})();
