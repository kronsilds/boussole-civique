"use strict";
// ---------- Deux propositions en regard : relation, comparaison, jauges, absences ----------
// Un seul code pour la page de lecture (programme.js) et pour l'extension de navigateur (web/extension/panneau.js). Les règles de comparaison
// sont celles de la carte (`relation`, reponses.js), et les blocs ceux de sa fiche : rien n'est recopié. Une couleur dit la relation entre
// deux réponses, jamais une position ; elle est toujours doublée d'un signe et de ses mots.
const Miroir = (() => {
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
  const lettre = p => { const e = creer("span", "pg-lettre", p.cote); e.title = `Document ${p.cote}`; return e; };
  function verdict(rel, petit) {
    const { signe, mots } = REL.get(rel), e = creer("div", "sj-rel pg-verdict" + (petit ? " petit" : "")), b = creer("b"); e.dataset.rel = rel;
    b.append(creer("span", "pg-signe-mot", signe), " " + mots); e.append(b); return e;
  }

  // `entre` : ce que celui qui montre les deux documents sait d'eux. `A` et `B` ont une `cote` ; `c(p)`, leur candidat ; `propositions(p)`, ce qui y
  // est situé ; `lue(x)`, la proposition qui compte pour un passage (null s'il n'est comparé à rien) ; `ligne(x)` et `ficheDe(x)`, celles de l'export ;
  // `total(c, s)`, combien ce candidat en a sur ce sujet dans tous ses textes ; `carte(a)`, `entiere(p)`, `dansA(x)` : où mènent les liens.
  function entre({ A, B, lue, c, propositions, ligne, ficheDe, total, carte, entiere, dansA, lieu, apercu = (box, q) => extraitDetail(box, q) }) {
    const sujetDe = p => { const s = p && lue(p)?.st; return s && sujets().has(s) ? s : null; };
    function relationDe(a, b) {
      const s = sujetDe(a);
      if (!s || s !== sujetDe(b)) return null;
      return questionsDe(s) ? relation(lue(a), lue(b)) : "noq";
    }
    // Dans le document B, la relation de chaque passage à la proposition lue dans A ; sans elle, les contours restent ceux du candidat.
    function etats(a) {
      const s = sujetDe(a);
      return x => {
        const rel = a && relationDe(a, x), R = REL.get(rel);
        return { sans: !lue(x), ailleurs: !!s && !rel, ...(R ? { rel, signe: R.signe } : {}), mots: x.title + (R ? `. ${R.mots}` : "") };
      };
    }
    // Ce que B dit du sujet lu dans A, par relation : une touche y mène, puis passe à la suivante. `garde` : ce qui est gardé dans B.
    function cles(box, a, garde, aller) {
      const s = sujetDe(a);
      box.replaceChildren();
      if (!a) return void box.append(creer("span", "muted", "Choisissez une proposition dans A : celles du même sujet ressortent ici."));
      if (!s) return void box.append(creer("span", "muted", lue(a) ? "Cette proposition n’est rangée dans aucun sujet." : "Ce passage de A n’est pas une mesure : rien à comparer."));
      const par = new Map();
      for (const x of propositions(B)) { const r = relationDe(a, x); if (r) (par.get(r) || par.set(r, []).get(r)).push(x); }
      if (!par.size) return void box.append(creer("span", "pg-rel vide", `Aucune proposition sur ce sujet dans ${lieu}`));
      for (const [r, { signe, mots }] of REL) if (par.has(r)) {
        const l = par.get(r), b = bouton("", () => aller(l[(l.findIndex(x => x.id === garde) + 1) % l.length].id), "pg-rel");
        b.dataset.rel = r; b.append(creer("b", "", signe), `${mots} · ${l.length}`); b.title = l.length > 1 ? "Aller à la suivante" : "Y aller"; box.append(b);
      }
    }
    function comparer(box, a, b) {
      const s = sujetDe(a), su = s && sujets().get(s), rel = relationDe(a, b), ref = ligne(a || b);
      enteteFiche(box, { c: c(A), t: su?.t || ref.t, st: "", titre: su ? su.label : a ? "Passage sans sujet" : "Choisissez une proposition dans A" });
      // l'en-tête de la fiche, avec ses deux auteurs
      const qui = box.head.querySelector(".fil-qui"), autre = { head: creer("div") };
      enteteFiche(autre, { c: c(B), t: su?.t || ref.t, titre: "B" });
      const nomB = creer("p", "fil-titre fil-haut fil-qui"); nomB.append(lettre(B), autre.head.querySelector(".fil-qui > *"));
      qui.prepend(lettre(A)); qui.after(nomB);
      if (rel) questions(box, ficheDe(a), ficheDe(b), rel);
      for (const [p, x] of [[A, a], [B, b]]) {
        const abs = p === B && !x && s && absence(s);
        if (abs) { box.append(abs); continue; }
        const d = creer("div", "pg-cote"), h = creer("h4", "fiche-groupe"), q = ligne(x);
        h.append(lettre(p), etoileEl(c(p)), candName(c(p))); d.append(h); couleurFiche(d, c(p));
        if (q) { const t = creer("p", "fiche-texte"); t.append(creer("b", "", q.title)); d.append(t); apercu(d, q, p, x, rel); d.append(bouton("Lire la fiche entière", () => entiere(p), "linkbtn contexte")); }
        else d.append(creer("p", "muted", "Aucune proposition choisie."));
        box.append(d);
      }
      if (b && s !== sujetDe(b)) {
        const t = sujetDe(b), x = t && propositions(A).find(x => x.f.length && sujetDe(x) === t);
        box.append(creer("p", "muted", t ? `${a ? "Autre sujet dans B" : "Sujet choisi dans B"} : ${sujets().get(t).label}. ${x ? "Rien n’est comparé." : `Aucune proposition sur ce sujet dans ${lieu} A : rien n’est comparé.`}` : "Le passage de B n’a pas de sujet : rien n’est comparé."));
        if (x) box.append(bouton("Suivre ce sujet dans A", () => dansA(x), "sj-btn"));
      }
      if (rel) jauges(box, ficheDe(a), ficheDe(b));
      if (!s) return;
      const actions = creer("div", "sj-actions"), tous = creer("a", "sj-btn", "Comparer les candidats sur ce sujet"), page = lienPage(su);
      tous.href = carte(a); actions.append(...[tous, page].filter(Boolean)); box.append(actions);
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
        for (const [p, x] of [[A, a], [B, b]]) { const e = creer(x.rp?.[i] in Q.options ? "b" : "span", "pg-rep"); e.append(lettre(p), creer("span", "", mot(x, Q, i))); d.append(e); }
        box.append(d);
        if (qs.length > 1) box.append(verdict(r, true));
        if (Q.camps?.length >= 2) regles.append(creer("p", "muted sj-regle", (Q.court || Q.question) + " · " + texteCamps(Q) + "."));
      });
      if (regles.childNodes.length) box.append(replie("regles", "Comment lire les rapprochements ?", regles));
    }
    // La jauge de la fiche (slider), avec les deux propositions sur la même piste : chacune un rond, de la couleur de son candidat.
    function jauges(box, a, b) {
      const zone = creer("div"), reste = creer("div"), autres = [], notes = k => [[A, a], [B, b]].map(([p, x]) => [p, x, AXES[k].get(x)]);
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
      for (const [p, x] of [[A, a], [B, b]]) { const e = creer("span"), r = creer("span", "sl-rond"); r.style.setProperty("--cand", candColor(x.c)); e.append(r, `${p.cote}, ${candShort(x.c)}`); cle.append(e); }
      box.append(creer("h4", "fiche-groupe", "Où elles se placent"), zone, cle);
      if (autres.length) box.append(repliAnalyse("axes", "Autres axes", autres.join(" · "), reste));
    }
    // Trois absences différentes : pas dans ce document, pas dans les documents lus, et jamais « pas de position ».
    function absence(s) {
      const qui = c(B), nom = CANDS.get(qui).name, n = total(qui, s), su = sujets().get(s);
      if (propositions(B).some(x => sujetDe(x) === s)) return null;
      const d = creer("div", "pg-absence"), h = creer("h4", "fiche-groupe");
      h.append(lettre(B), etoileEl(qui), nom); d.append(h, creer("p", "fiche-texte", `Aucune proposition sur ce sujet dans ${lieu}.`));
      if (n) {
        d.append(creer("p", "muted", `Dans l’ensemble des textes de ${nom} lus par l’Atlas : ${nbProps(n)}.`));
        if (su.page) { const a = creer("a", "", "Les lire"); a.href = `/themes/${su.t}/${s}#c-${qui}`; d.lastChild.append(" ", a); }
      } else d.append(creer("p", "muted", `Aucune non plus dans les autres textes de ${nom} lus par l’Atlas. Cela ne dit pas que ${nom} n’a pas de position : elle peut être ailleurs.`));
      return d;
    }
    return { sujetDe, relationDe, etats, cles, comparer };
  }
  return { REL, lettre, verdict, entre };
})();
