"""Orchestrateur du pipeline unifie (spec_pipeline_unifie_2027.md). Phase 1 : etapes gratuites.

  python .\\boussole_2027.py plan                         # etat, file, etapes a venir (gratuit)
  python .\\boussole_2027.py migrer --input export.json [--selection selection.json]   # creation initiale de la base
  python .\\boussole_2027.py mise-a-jour                  # calculs -> file -> export -> controle -> bilan (gratuit)
  python .\\boussole_2027.py sujets [--max-cost 0.5]      # sous-themes et reponses des nouveautes, puis export (plan sans plafond)
  python .\\boussole_2027.py integrer --input nouvel_export.json [--plan] [--max-cost 0.1 | --sans-arbitrage]
  python .\\boussole_2027.py etape calculs|file|export|controle|bilan
  python .\\boussole_2027.py decision --uid m-roussel-0001 --type validation
  python .\\boussole_2027.py file [--motif nouvelle_mesure] [--limit 20]

  python .\\boussole_2027.py tableau-de-bord [--port 8765]   # http://127.0.0.1:8765
  python .\\boussole_2027.py votes plan|chercher|votant|importer   # votes parlementaires (gratuit)
  python .\\boussole_2027.py registre plan|importer|reprendre|ecarter|ajouter|retrait   # candidats et themes locaux, veille de l'amont
  python .\\boussole_2027.py veille plan|decouvrir|relever|ignorer   # flux des sites et chaines, file de tri (gratuit)
  python .\\boussole_2027.py sauvegarder [--destination DOSSIER --memoriser] [--essai | --lister | --verifier ARCHIVE]

Verrou contre deux runs simultanes, ecriture atomique, 5 sauvegardes de la base. Aucun appel reseau (sauf `votes importer` : archive officielle).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import types
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import base_2027 as B
import pages_visibles_2027 as PV
import suites_citations_2027 as SC

ETAPES_GRATUITES = ("calculs", "file", "export", "controle", "bilan")
A_VENIR = {"sources et extraction": "mise-a-jour --complet (sources ajoutees au tableau de bord comprises)",
           "rapprochement": "fait : boussole_2027.py integrer --input <export>", "annotation": "boussole_2027.py annoter (questionnaire q1)",
           "sous-themes et reponses": "mise-a-jour --complet, ou boussole_2027.py sujets [--max-cost <dollars>]"}


class Verrou:
    def __init__(self, path: Path, force: bool = False):
        self.path, self.force = path, force

    def __enter__(self):
        if self.path.exists() and not self.force:
            age = (time.time() - self.path.stat().st_mtime) / 3600
            raise RuntimeError(f"Un run semble en cours ({self.path}, {age:.1f} h). --force-verrou si ce n'est pas le cas.")
        self.path.write_text(str(os.getpid()), encoding="utf-8")
        return self

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


DONNEES = "donnees"  # sous-dossier des donnees du pipeline (entrees versionnees et sorties non versionnees)


def chemins(args: argparse.Namespace) -> dict[str, Path]:
    """Tous les chemins du pipeline, relatifs a --racine : donnees dans donnees/, dossiers de travail a la racine."""
    racine = Path(args.racine)
    d = racine / DONNEES
    return {"donnees": d, "base": d / "base_2027.json", "decisions": d / "decisions_2027.json",
            "export": d / "donnees_interface_2027.json", "nouveautes": d / "nouveautes_2027.json",
            "sources": d / "sources_2027.json", "surcharges": d / "sources_surcharges.json",
            "candidats": d / "candidats_2027.json", "themes": d / "themes_2027.json",
            "veille_amont": d / "veille_amont_2027.json", "veille": d / "veille_2027.json",
            "contributions": d / "contributions_2027.json", "signalements": d / "signalements_2027.json",
            "propositions": d / "propositions_programmes_2027.json", "export_nouveautes": d / "export_nouveautes_2027.json",
            "budget": d / "budget_2027.json", "cache_rapprochement": d / "cache_rapprochement_2027.json",
            "cache_annotation": d / "cache_annotation_2027.json", "batch_annotation": d / "annotation_batch_2027.json",
            "cache_complements": d / "cache_complements_2027.json", "cache_contexte": d / "cache_contexte_2027.json",
            "batch_contexte": d / "contexte_batch_2027.json",
            "cache_lecture_q2": d / "cache_lecture_q2_2027.json", "batch_lecture_q2": d / "lecture_q2_batch_2027.json",
            "batch_arbitrage_q2": d / "arbitrage_q2_batch_2027.json",
            "cache_essai_q2": d / "cache_essai_q2_2027.json",
            "cache_destination_q2": d / "cache_destination_q2_2027.json",
            "cache_essai_destination": d / "cache_essai_destination_2027.json",
            "lexique": d / "lexique_2027.json", "tableaux": d / "tableaux_2027.json",
            "relecture_aleatoire": d / "relecture_aleatoire_q2_2027.json",
            "runs": racine / "runs", "sauvegardes": racine / "sauvegardes", "logs": racine / "logs",
            "corpus": racine / "corpus_programmes", "amont": racine / "upstream_repo",
            "controle": d / "controle_base_2027.json",   # cas vus au dernier controle
            "verrou": racine / ".boussole.lock", "verrou_chaine": racine / ".boussole_chaine.lock"}


def charger_base(c: dict[str, Path]) -> dict[str, Any]:
    base = B.lire_json(c["base"])
    if base is None:
        raise ValueError(f"{c['base']} absent : lancer d'abord « migrer ».")
    return base


def export_precedent(c: dict[str, Path], base: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Lignes du dernier export, indexees par uid (un export d'avant la migration utilise les identifiants corpus)."""
    data = B.lire_json(c["export"], {"proposals": []})
    uid_de = {m["historique"]["corpus_id"]: m["uid"] for m in base["mesures"]}
    return {uid_de.get(r["id"], r["id"]): {**r, "id": uid_de.get(r["id"], r["id"])} for r in data.get("proposals", [])}


def executer(c: dict[str, Path], etapes: list[str], rapport_migration: dict[str, int] | None = None,
             changement_methode: bool = False, depuis_controle: str | None = None,
             lire_reponses: Any = None) -> dict[str, Any]:
    """`lire_reponses(export)` : appele sur l'export avant d'y poser les reponses aux questions des sujets (il lit les
    propositions nouvelles, sous plafond, et les range dans son cache)."""
    base = charger_base(c)
    decisions = B.lire_json(c["decisions"], [])
    precedent = export_precedent(c, base)
    vues = B.calculer(base, decisions)  # toujours recalcule : gratuit et necessaire aux etapes suivantes
    base["meta"]["calcule_le"] = B.maintenant()  # decisions posterieures = pas encore appliquees
    file: Counter = Counter()
    nouv = None
    if "file" in etapes or "export" in etapes or "bilan" in etapes:
        file = B.construire_file(base, vues, precedent, changement_methode=changement_methode)
    if "export" in etapes:
        import votes_2027
        liens = votes_2027.Donnees(c).pour_export({m["uid"]: m for m in base["mesures"]})
        if c["candidats"].exists():
            B.statuts_du_registre(base, B.lire_json(c["candidats"], {}))
        export = B.exporter(base, vues, precedent, liens, manifeste=B.lire_json(c["corpus"] / "manifest.json", {}),
                            ajouts=B.lire_json(c["sources"], {}).get("ajouts"), textes=c["corpus"] / "texts",
                            registre=B.lire_json(c["candidats"]), pages=PV.charger(c["donnees"]))
        if c["candidats"].exists():   # page Candidats : tous les declares, y compris sans proposition
            export["declares"] = B.declares_du_registre(B.lire_json(c["candidats"], {}))
        alea = B.lire_json(c["relecture_aleatoire"])   # taux de la relecture au hasard (page Coulisses, § 6.3)
        if (alea or {}).get("publiable"):   # pas de taux provisoires dans un export public
            export["meta"]["relecture_aleatoire"] = alea
        import roles_2027 as RO   # reprises, incluses, sans mesure ; sans effet tant que son fichier n'est pas dans donnees/
        migre = RO.poser_roles(export, base, c["donnees"])
        import recherche_semantique_2027 as RS  # « meme sujet chez d'autres candidats » : sans appel, facultatif
        rapproches = RS.completer_export(export, base, c["donnees"])
        import sous_themes_2027 as ST   # sous-theme de chaque proposition : lu du classement applique, sans appel
        ST.completer_export(export, base, c["donnees"])
        roles = RO.poser_categories(export, base) if migre else None   # `t` devient la categorie du sujet
        import reponses_sujets_2027 as RP   # question de chaque sujet et reponse de chaque proposition : sans appel, apres ST
        lues = lire_reponses(export) if lire_reponses else None
        RP.completer_export(export, c["donnees"])
        import tableaux_affichage_2027 as TA   # tableaux des passages publies ; reglage « affichage » eteint au depart
        import tableaux_corpus_2027 as TC
        tables = TA.completer_export(export, base, c["corpus"], TC.charger(c["tableaux"]))
        SC.completer_export(export, base, c["donnees"])   # apres les tableaux : une citation de tableau n'est pas une phrase
        nouv = B.nouveautes(precedent, export)
        B.ecrire_json(c["export"], export, compact=True)
        B.ecrire_json(c["nouveautes"], nouv)
    B.ecrire_json(c["base"], base, c["sauvegardes"])
    resume = {"file": dict(file), "nouveautes": {k: len(v) for k, v in (nouv or {}).items() if isinstance(v, list)}}
    if "export" in etapes and lues:
        resume["reponses"] = lues
    if "export" in etapes and roles:
        resume["roles"] = roles
    if "export" in etapes and tables:
        resume["tableaux"] = tables
    if "export" in etapes and rapproches:
        resume["rapprochements"] = rapproches
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    controle = None
    if "controle" in etapes:   # sans appel ; signale, ne modifie rien
        import controle_2027
        controle = controle_2027.passer(base, c["controle"], c["runs"] / f"controle_{stamp}.md", depuis=depuis_controle)
        # nombres seulement a l'ecran : les textes des cas (« ’ », « → ») ne passent pas sur une console Windows
        resume["controle"] = {k: controle[k] for k in ("cas", "total", "nouveaux", "rapport")}
    if "bilan" in etapes:
        data, md = B.bilan(base, file, nouv, etapes, 0.0, rapport_migration, controle)
        B.ecrire_json(c["runs"] / f"{stamp}.json", data)
        (c["runs"] / f"{stamp}.md").write_text(md, encoding="utf-8")
        resume["bilan"] = str(c["runs"] / f"{stamp}.md")
    return resume


def classer_sous_themes(c: dict[str, Path], max_cost: float) -> dict[str, Any] | None:
    """Sous-themes des mesures nouvelles ou modifiees (sous_themes_2027.completer_classement) ; plan sans plafond."""
    import sous_themes_2027 as ST
    stats = ST.completer_classement(c["donnees"].parent, charger_base(c), max_cost)
    if stats is not None:
        print(f"   Sous-themes : {json.dumps(stats, ensure_ascii=False)}")
    return stats


def lecteur_reponses(c: dict[str, Path], max_cost: float) -> Any:
    """Pour executer(lire_reponses=...) : reponses aux questions des sujets des propositions pas encore lues."""
    def lire(export: dict[str, Any]) -> dict[str, Any] | None:
        import reponses_sujets_2027 as RP
        stats = RP.completer_reponses(export, c["donnees"].parent, max_cost)
        if stats is not None:
            print(f"   Reponses aux questions : {json.dumps(stats, ensure_ascii=False)}")
        return stats
    return lire


def cmd_sujets(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Sous-themes et reponses des nouveautes puis export, sans le reste de la chaine. Plan sans --max-cost."""
    with Verrou(c["verrou"], args.force_verrou):
        cout = (classer_sous_themes(c, args.max_cost) or {}).get("cout", 0.0)
        resume = executer(c, list(ETAPES_GRATUITES), lire_reponses=lecteur_reponses(c, max(0.0, args.max_cost - cout)))
        print(json.dumps(resume, ensure_ascii=False, indent=1))
    if args.max_cost <= 0:
        print("Plan : aucun appel (--max-cost <dollars> pour classer et lire les nouveautes).")
    return 0


def a_completer_sujets(c: dict[str, Path], base: dict[str, Any]) -> str | None:
    """Ligne du plan : ce qui attend un sous-theme ou une reponse (lecture des fichiers seulement)."""
    import reponses_sujets_2027 as RP
    import sous_themes_2027 as ST
    racine = c["donnees"].parent
    if not ST.fichier_liste(racine).exists():
        return None
    lu, export = RP.lire_tout(c["donnees"]), B.lire_json(c["export"])
    mesures = len(ST.a_completer(base, B.lire_json(ST.fichier_classement(racine), {}) or {}, export))
    reponses = len(RP.a_lire(export, lu)) if lu and export else 0
    return (f"Sujets : {mesures} mesure(s) sans sous-theme a jour, {reponses} proposition(s) de sujets a question sans reponse "
            "lue (boussole_2027.py sujets, ou mise-a-jour --complet, avec --max-cost).")


def cmd_plan(c: dict[str, Path], args: argparse.Namespace) -> int:
    base = B.lire_json(c["base"])
    if base is None:
        print("Base absente : « migrer » d'abord.")
        return 0
    statuts = Counter(m["statut"] for m in base["mesures"])
    file = Counter(f["motif"] for m in base["mesures"] for f in m.get("file") or [])
    print(f"Base : {len(base['mesures'])} mesures ({dict(statuts)}), mise a jour {base['meta'].get('mis_a_jour_le')}.")
    print(f"File (dernier calcul) : {dict(file) or 'vide'}.")
    print(f"Decisions : {len(B.lire_json(c['decisions'], []))}.")
    manifeste = B.lire_json(c["corpus"] / "manifest.json")
    if manifeste:
        import programme_corpus_2027 as pc
        _, exclues = pc.load_source_overrides(c["surcharges"])
        for ligne in pc.lignes_sous_pages(pc.sous_pages_non_collectees(c["corpus"], manifeste, exclues)):
            print(ligne)
        if any(d.get("fiche") for d in manifeste["documents"].values()):
            import fiches_2027 as F
            print("Fiches detaillees : " + F.resume(F.charger(c)[2]) + " (fiches_2027.py)")
    for nom in [c["batch_annotation"], *sorted(c["donnees"].glob("complement_*_batch_2027.json"))]:
        batch = B.lire_json(nom)
        if batch and not batch.get("collected_at"):
            print(f"Batch {nom.name} : {batch.get('batch_id')} - {batch.get('status')} (a recuperer : --batch-collect).")
    ligne = a_completer_sujets(c, base)
    if ligne:
        print(ligne)
    pdf = PV.a_controler(base, c["donnees"])
    if pdf:
        print(f"Pages des citations : {pdf} PDF a comparer (gratuit : pages_visibles_2027.py --ecrire).")
    pdf = SC.a_controler(base, c["donnees"])
    if pdf:
        print(f"Phrases coupees par un changement de page : {pdf} PDF a controler (gratuit : suites_citations_2027.py --ecrire).")
    print("Etapes gratuites (mise-a-jour) : " + " -> ".join(ETAPES_GRATUITES) + ". Cout : 0 $.")
    for etape, quand in A_VENIR.items():
        print(f"  {etape} : {quand}")
    return 0


def cmd_migrer(c: dict[str, Path], args: argparse.Namespace) -> int:
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    marqueurs = {s["id"]: s for s in json.loads(Path(args.selection).read_text(encoding="utf-8"))["selected"]} \
        if args.selection else {}
    with Verrou(c["verrou"], args.force_verrou):
        base, rapport = B.migrer(data, marqueurs, B.lire_json(c["base"]))
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Migration : {json.dumps(rapport, ensure_ascii=False)}")
        if not args.sans_mise_a_jour:
            print(json.dumps(executer(c, list(ETAPES_GRATUITES), rapport, args.changement_methode), ensure_ascii=False, indent=1))
    return 0


def cmd_integrer(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Integre un nouvel export (complet ou partiel) avec rapprochement ; arbitrage payant seulement sous plafond."""
    import os

    import pipeline_scoring_2027 as ps
    import rapprochement_2027 as R
    from commun_2027 import blind_names
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    marqueurs = {s["id"]: s for s in json.loads(Path(args.selection).read_text(encoding="utf-8"))["selected"]} \
        if args.selection else {}
    remplacements = dict(r.split("=", 1) for r in args.remplace or [])
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        noms = blind_names(data.get("candidates") or base.get("candidates") or [])
        pre = R.plan(base, data, noms)
        compte = Counter(r["verdict"] for r in pre.values())
        cache = B.lire_json(c["cache_rapprochement"], {})
        paires = {cid: r["paire"] for cid, r in pre.items() if r["verdict"] == "a_arbitrer" and r.get("paire")}
        a_faire = [cid for cid, pr in paires.items() if R.cle_paire(args.modele, pr) not in cache]
        print(f"Plan : {len(data['proposals'])} propositions, {len(data['proposals']) - len(pre)} deja connues ; "
              f"inconnues : meme {compte['meme']}, nouvelles {compte['nouvelle']}, a arbitrer {compte['a_arbitrer']} "
              f"({len(paires) - len(a_faire)} en cache, {len(a_faire)} a faire, estimation "
              f"{len(a_faire) * R.COUT_PAR_PAIRE:.3f} $, modele {args.modele}).")
        if args.plan:
            return 0
        if a_faire and args.max_cost <= 0 and not args.sans_arbitrage:
            print("Aucun appel lance. --max-cost <dollars> pour arbitrer, ou --sans-arbitrage : les paires douteuses "
                  "deviennent des mesures « rapprochement incertain », non publiees avant validation.")
            return 0
        cout = 0.0
        if a_faire and args.max_cost > 0:
            ps.load_env_file(Path(__file__).with_name(".env"))
            cle = os.getenv("OPENROUTER_API_KEY", "").strip()
            if not cle:
                raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
            journal = LLMJournal(secrets=(cle,))
            try:
                R.arbitrer(paires, args.modele, cle, journal, cache, args.max_cost, effort=args.effort)
                cout = journal_cost(journal.path)
            finally:
                journal.close()
            B.ecrire_json(c["cache_rapprochement"], cache)
        verdicts = {cid: cache[R.cle_paire(args.modele, pr)] for cid, pr in paires.items()
                    if R.cle_paire(args.modele, pr) in cache}
        rapport = R.integrer(base, data, pre, verdicts, marqueurs, remplacements,
                             adopter_textes=getattr(args, "adopter_textes", False))
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Integration : {json.dumps(rapport, ensure_ascii=False)} ; cout {cout:.4f} $")
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), {**rapport, "cout_arbitrage": round(cout, 4)}),
                         ensure_ascii=False, indent=1))
    return 0


def cmd_complement(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Question ajoutee apres coup (questionnaire_2027.COMPLEMENTS), posee aux seules mesures concernees."""
    import os

    import annotation_2027 as A
    import pipeline_scoring_2027 as ps
    import questionnaire_2027 as Q
    import commun_2027 as rc
    from commun_2027 import blind_names
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    qs =Q.GROUPES_COMPLEMENT.get(args.complement, (args.complement,))
    etat_batch = c["donnees"] / f"complement_{args.complement}_batch_2027.json"
    cache_path = c["cache_complements"]
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        uids = set(args.uid or []) or None
        mesures = A.a_completer(base, args.complement, uids)[:args.limit or None]
        noms = blind_names(base.get("candidates") or [])
        items = [A.item(m, noms) for m in mesures]
        cache = B.lire_json(cache_path, {})
        todo = [i for i in items if A.cle_complement(args.modele, i, qs, args.effort) not in cache]
        lots = [todo[s:s + A.TAILLE_LOT_COMPLEMENT] for s in range(0, len(todo), A.TAILLE_LOT_COMPLEMENT)]
        print(f"Plan complement {args.complement} : {len(items)} mesures concernees, {len(items) - len(todo)} en cache, "
              f"{len(todo)} a faire en {len(lots)} lots ; estimation directe {len(todo) * A.cout_par_mesure(qs):.2f} $, "
              f"batch {len(todo) * A.cout_par_mesure(qs) / 2:.2f} $ ; modele {args.modele}, raisonnement {args.effort}.")
        cout = 0.0
        if args.batch_submit or args.batch_collect or (todo and args.max_cost > 0):
            ps.load_env_file(Path(__file__).with_name(".env"))
            cle = os.getenv("OPENROUTER_API_KEY", "").strip()
            if not cle:
                raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
            journal = LLMJournal(secrets=(cle,))
            try:
                if args.batch_collect:
                    effort_batch = (B.lire_json(etat_batch) or {}).get("effort", args.effort)
                    print(json.dumps(rc.batch_collect(
                        etat_batch, cle, cache, cache_path, journal, etat_batch.with_name(etat_batch.stem + "_resultats.json"),
                        parse=lambda corps, lot: A.lire_complement(corps, lot, qs),
                        key_fn=lambda mod, it: A.cle_complement(mod, it, qs, effort_batch)), ensure_ascii=False, indent=1))
                elif args.batch_submit:
                    if args.max_cost <= 0 or not lots:
                        raise ValueError("--batch-submit demande --max-cost et des mesures a completer.")
                    etat = rc.batch_submit(etat_batch, args.modele, args.effort, cle, lots, args.max_cost, A.cout_par_mesure(qs) / 2,
                                           journal, make_body=lambda lot: A.requete_complement(args.modele, lot, args.effort, qs))
                    print(f"Batch envoye : {etat['batch_id']}, {len(etat['lots'])} requetes. Recuperer avec --batch-collect.")
                    return 0
                else:
                    stats = A.completer_direct(lots, args.modele, args.effort, qs, cle, journal, cache, args.max_cost)
                    B.ecrire_json(cache_path, cache)
                    print(f"Complement direct : {json.dumps(stats)}")
                cout = journal_cost(journal.path)
            finally:
                journal.close()
        elif todo:
            print("Aucun appel lance. --max-cost <dollars> (appel direct) ou --batch-submit --max-cost <dollars>.")
        date, appliquees = B.maintenant(), 0
        for m, it in zip(mesures, items):
            r = cache.get(A.cle_complement(args.modele, it, qs, args.effort))
            if r:
                A.appliquer_complement(m, r, args.modele, args.effort, date)
                appliquees += 1
        if not appliquees:
            return 0
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Complements appliques : {appliquees} ; cout {cout:.4f} $")
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), {"complement": args.complement, "appliques": appliquees,
                                                               "cout": round(cout, 4)}, changement_methode=True),
                         ensure_ascii=False, indent=1))
    return 0


def cmd_annoter(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Questionnaire q1 : plan gratuit ; appel direct (--max-cost) ou batch (--batch-submit / --batch-collect).
    --q2 : lecture du questionnaire q2 (lecture_q2_2027.py). Une base passee en q2 refuse les lectures q1."""
    if getattr(args, "q2", False):
        return cmd_destination_q2(c, args) if getattr(args, "destination", False) else cmd_lecture_q2(c, args)
    base_q2 = ((B.lire_json(c["base"], {}) or {}).get("meta") or {}).get("questionnaire") == "q2"
    if base_q2 and not getattr(args, "comparer", None):
        print("Base passee au questionnaire q2 : les lectures q1 (annotation, contexte, complements) sont arretees. "
              "Utiliser « annoter --q2 ».")
        return 0
    if getattr(args, "contexte", False):
        return cmd_contexte(c, args)
    if args.complement:
        return cmd_complement(c, args)
    import math
    import os

    import annotation_2027 as A
    import pipeline_scoring_2027 as ps
    import commun_2027 as rc
    from commun_2027 import blind_names
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    etat_batch = c["batch_annotation"]
    cache_path = c["cache_annotation"]
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        decisions = B.lire_json(c["decisions"], [])
        uids = set(args.uid or []) or None
        if args.pilote:
            par_corpus = {m["historique"]["corpus_id"]: m["uid"] for m in base["mesures"]}
            pilote = json.loads(Path(args.pilote).read_text(encoding="utf-8"))["mesures"]
            uids = {par_corpus[r["id"]] for r in pilote if r["id"] in par_corpus}
        mesures = A.a_annoter(base, decisions, uids)[:args.limit or None]
        noms = blind_names(base.get("candidates") or [])
        items = [A.item(m, noms, A.reprises(m, decisions)) for m in mesures]
        if len({i["id"] for i in items}) != len(items):
            raise ValueError("Identifiants courts en collision.")
        cache = B.lire_json(cache_path, {})
        todo = [i for i in items if A.cle(args.modele, i, args.effort) not in cache]
        lots = [todo[s:s + A.TAILLE_LOT] for s in range(0, len(todo), A.TAILLE_LOT)]
        print(f"Plan : {len(items)} mesures a annoter (questionnaire {A.Q.VERSION}), {len(items) - len(todo)} en cache, "
              f"{len(todo)} a faire en {len(lots)} lots ; estimation directe {len(todo) * A.COUT_DIRECT:.2f} $, "
              f"batch {len(todo) * A.COUT_DIRECT / 2:.2f} $ ; modele {args.modele}, raisonnement {args.effort}.")
        cout = 0.0
        if args.batch_submit or args.batch_collect or (todo and args.max_cost > 0):
            ps.load_env_file(Path(__file__).with_name(".env"))
            cle = os.getenv("OPENROUTER_API_KEY", "").strip()
            if not cle:
                raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
            journal = LLMJournal(secrets=(cle,))
            try:
                if args.batch_collect:
                    effort_batch = (B.lire_json(etat_batch) or {}).get("effort", args.effort)
                    rapport = rc.batch_collect(etat_batch, cle, cache, cache_path, journal,
                                               etat_batch.with_name(etat_batch.stem + "_resultats.json"),
                                               parse=A.lire, key_fn=lambda mod, it: A.cle(mod, it, effort_batch))
                    print(json.dumps(rapport, ensure_ascii=False, indent=1))
                elif args.batch_submit:
                    if args.max_cost <= 0 or not lots:
                        raise ValueError("--batch-submit demande --max-cost et des mesures a annoter.")
                    etat = rc.batch_submit(etat_batch, args.modele, args.effort, cle, lots, args.max_cost,
                                           A.COUT_DIRECT / 2, journal,
                                           make_body=lambda lot: A.requete(args.modele, lot, args.effort))
                    print(f"Batch envoye : {etat['batch_id']}, {len(etat['lots'])} requetes. Recuperer avec --batch-collect.")
                    return 0
                else:
                    stats = A.annoter_direct(lots, args.modele, args.effort, cle, journal, cache, args.max_cost)
                    B.ecrire_json(cache_path, cache)
                    print(f"Annotation directe : {json.dumps(stats)}")
                cout = journal_cost(journal.path)
            finally:
                journal.close()
        elif todo:
            print("Aucun appel lance. --max-cost <dollars> (appel direct) ou --batch-submit --max-cost <dollars>.")
        if args.comparer:  # comparaison avec une autre lecture en cache ; rien n'est applique a la base
            rapport = A.comparer(mesures, items, cache, args.modele, args.effort, args.comparer, cout)
            sortie = c["runs"] / f"comparaison_{args.effort}_{args.comparer}.json"
            B.ecrire_json(sortie, rapport)
            print(json.dumps({k: v for k, v in rapport.items() if k != "mesures"}, ensure_ascii=False, indent=1))
            print(f"Rapport : {sortie}")
            return 0
        date = B.maintenant()
        appliquees = 0
        for m, it in zip(mesures, items):
            r = cache.get(A.cle(args.modele, it, args.effort))
            if r:
                A.appliquer(m, r, args.modele, date)
                appliquees += 1
        if not appliquees:
            return 0
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Annotations appliquees : {appliquees} ; cout {cout:.4f} $")
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), {"annotees": appliquees, "cout_annotation": round(cout, 4)},
                                  changement_methode=True), ensure_ascii=False, indent=1))
    return 0


def cmd_contexte(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Lecture avec contexte (passage du document, lexique en source secondaire) : mesures en confiance basse, ou toutes
    (--tous) ; appel direct (--max-cost) ou batch (--batch-submit / --batch-collect)."""
    import os

    import annotation_2027 as A
    import commun_2027 as rc
    import contexte_2027 as CX
    import pipeline_scoring_2027 as ps
    from commun_2027 import blind_names
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    cache_path = c["cache_contexte"]
    etat_batch = c["batch_contexte"]
    tous = getattr(args, "tous", False)
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        decisions = B.lire_json(c["decisions"], [])
        mesures = CX.a_relire(base, decisions, tous)[:args.limit or None]
        noms = blind_names(base.get("candidates") or [])
        lexique = B.lire_json(c["lexique"], {})
        masque = CX.masqueur(noms)
        items = [CX.item(m, noms, c["corpus"] / "texts", lexique, masque, A.reprises(m, decisions)) for m in mesures]
        if len({i["id"] for i in items}) != len(items):
            raise ValueError("Identifiants courts en collision.")
        cache = B.lire_json(cache_path, {})
        todo = [i for i in items if CX.cle(args.modele, i, args.effort) not in cache]
        lots = [todo[s:s + A_TAILLE_LOT] for s in range(0, len(todo), A_TAILLE_LOT)]
        print(f"Plan lecture avec contexte : {len(items)} mesures ({'toutes celles a lire' if tous else 'confiance basse (sens)'}), "
              f"{len(items) - len(todo)} en cache, {len(todo)} a lire en {len(lots)} lots "
              f"({sum('lexique' in i for i in items)} avec lexique) ; estimation directe {len(todo) * CX.COUT_ESTIME:.2f} $, "
              f"batch {len(todo) * CX.COUT_ESTIME / 2:.2f} $ ; modele {args.modele}, raisonnement {args.effort}.")
        cout = 0.0
        batch_submit, batch_collect = getattr(args, "batch_submit", False), getattr(args, "batch_collect", False)
        if batch_submit or batch_collect or (todo and args.max_cost > 0):
            ps.load_env_file(Path(__file__).with_name(".env"))
            cle = os.getenv("OPENROUTER_API_KEY", "").strip()
            if not cle:
                raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
            journal = LLMJournal(secrets=(cle,))
            try:
                if batch_collect:
                    effort_batch = (B.lire_json(etat_batch) or {}).get("effort", args.effort)
                    print(json.dumps(rc.batch_collect(etat_batch, cle, cache, cache_path, journal,
                                                      etat_batch.with_name(etat_batch.stem + "_resultats.json"),
                                                      parse=CX.lire, key_fn=lambda mod, it: CX.cle(mod, it, effort_batch)),
                                     ensure_ascii=False, indent=1))
                elif batch_submit:
                    if args.max_cost <= 0 or not lots:
                        raise ValueError("--batch-submit demande --max-cost et des mesures a lire.")
                    etat = rc.batch_submit(etat_batch, args.modele, args.effort, cle, lots, args.max_cost, CX.COUT_ESTIME / 2,
                                           journal, make_body=lambda lot: CX.requete(args.modele, lot, args.effort))
                    print(f"Batch envoye : {etat['batch_id']}, {len(etat['lots'])} requetes. Recuperer avec --batch-collect.")
                    return 0
                else:
                    stats = CX.relire_direct(lots, args.modele, args.effort, cle, journal, cache, args.max_cost,
                                             ecrire=lambda ca: B.ecrire_json(cache_path, ca))
                    print(f"Lecture directe : {json.dumps(stats)}")
                cout = journal_cost(journal.path)
            finally:
                journal.close()
        elif todo:
            print("Aucun appel lance. --max-cost <dollars> (appel direct) ou --batch-submit --max-cost <dollars>.")
        date = B.maintenant()
        appliquees = 0
        for m, it in zip(mesures, items):
            r = cache.get(CX.cle(args.modele, it, args.effort))
            if r:
                CX.appliquer(m, r, args.modele, date)
                appliquees += 1
        if not appliquees:
            return 0
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Relectures appliquees : {appliquees} ; cout {cout:.4f} $")
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), {"relecture_contexte": appliquees, "cout": round(cout, 4)},
                                  changement_methode=True), ensure_ascii=False, indent=1))
    return 0


A_TAILLE_LOT = 10  # mesures par requete (comme l'annotation q1)


class EcritureEspacee:
    """Cache des lectures ecrit au plus toutes les `delai` secondes, puis par `vider` a la fin du run. Le fichier est reecrit en
    entier (343 Mo le 2026-12-13, 25 a 30 s) : l'ecrire apres chaque mesure prenait dix fois le temps des appels."""

    def __init__(self, cache: dict[str, Any], ecrire: Any, delai: float = 300.0):
        self.cache, self.ecrire, self.delai = cache, ecrire, delai
        self.dernier, self.en_attente = time.monotonic(), False

    def __call__(self, nouveau: dict[str, Any]) -> None:
        if nouveau is not self.cache:
            self.cache.update(nouveau)
        self.en_attente = True
        if time.monotonic() - self.dernier >= self.delai:
            self.vider()

    def vider(self) -> None:
        if self.en_attente:
            self.ecrire()
            self.dernier, self.en_attente = time.monotonic(), False


def cmd_lecture_q2(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Lecture q2 : lecteur 1, lecteur 2 (modeles de decision, appels directs), puis arbitre sur la file des motifs
    (direct, ou --batch-submit / --batch-collect). Plan gratuit sans --max-cost. Les mesures dont toutes les lectures
    necessaires sont la sont appliquees ; la base passe alors en q2 (les lectures q1 s'arretent)."""
    import os

    import annotation_2027 as A
    import commun_2027 as rc
    import contexte_2027 as CX
    import essai_q2_2027 as E
    import lecture_q2_2027 as L
    import pipeline_scoring_2027 as ps
    from commun_2027 import blind_names
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    cache_path, etat_batch = c["cache_lecture_q2"], c["batch_lecture_q2"]
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        decisions = B.lire_json(c["decisions"], [])
        uids = set(args.uid or [])
        if getattr(args, "uids", None):   # fichier : un uid par ligne
            uids |= {x.strip() for x in Path(args.uids).read_text(encoding="utf-8").splitlines() if x.strip()}
        mesures = L.a_lire(base, decisions, uids or None,
                           relues=getattr(args, "appliquer", False) and args.max_cost <= 0)[:args.limit or None]
        noms = blind_names(base.get("candidates") or [])
        lexique, masque = B.lire_json(c["lexique"], {}), CX.masqueur(noms)
        items = [CX.item(m, noms, c["corpus"] / "texts", lexique, masque, A.reprises(m, decisions)) for m in mesures]
        if len({i["id"] for i in items}) != len(items):
            raise ValueError("Identifiants courts en collision.")
        cache = B.lire_json(cache_path, {})
        caches = [cache, B.lire_json(c["cache_essai_q2"], {})]   # lectures de l'essai reprises, jamais reecrites
        et = L.etat(items, caches)
        print(f"Plan lecture q2 ({L.METHODE}) : {json.dumps(L.plan(items, et), ensure_ascii=False)}")
        import modeles_2027 as M
        print(f"  lecteurs : {L.LECTEUR1} ({M.fournisseur(L.LECTEUR1)}), puis {L.LECTEUR2} ({M.fournisseur(L.LECTEUR2)}) ; "
              f"arbitre : {L.ARBITRE} "
              f"({L.EFFORT_ARBITRE}) sur les litiges.")
        import arbitrage_q2_2027 as ARB
        etat_arb = c["batch_arbitrage_q2"]
        batch_submit, batch_collect = getattr(args, "batch_submit", False), getattr(args, "batch_collect", False)
        cout = 0.0
        if batch_submit or batch_collect or (items and args.max_cost > 0):
            import modeles_2027 as M
            ps.load_env_file(Path(__file__).with_name(".env"))
            cle = M.cle(L.ARBITRE)   # l'arbitre est un appel de chat OpenRouter ; un lecteur ci/... a sa propre cle (CHEAPER_API_KEY)
            cles = {cle, *(os.getenv(M.variable_cle(x), "").strip() for x in L.LECTEURS)} - {""}
            journal = LLMJournal(secrets=tuple(cles))

            ecrire = EcritureEspacee(cache, lambda: B.ecrire_json(cache_path, cache))

            try:
                arb = types.SimpleNamespace(requete=ARB.requete, lire=ARB.lire, cle=ARB.cle, ETAPE="arbitrage_q2")
                if batch_collect:
                    # batch de l'arbitre ; un batch de l'ancien arbitre (relecture complete, avant le 2026-11-16) non
                    # recupere se range sous la cle de la v5
                    ancien = etat_batch.exists() and not B.lire_json(etat_batch, {}).get("collected_at")
                    chemin = etat_batch if ancien else etat_arb
                    print(json.dumps(rc.batch_collect(chemin, cle, cache, cache_path, journal,
                                                      chemin.with_name(chemin.stem + "_resultats.json"),
                                                      parse=E.lire if ancien else ARB.lire,
                                                      key_fn=(lambda mod, it: E.cle_v5_chat(mod, it, L.EFFORT_ARBITRE)) if ancien
                                                      else (lambda mod, it: ARB.cle(mod, it, L.EFFORT_ARBITRE))),
                                     ensure_ascii=False, indent=1))
                    et = L.etat(items, caches)
                elif batch_submit:
                    file = et["file"]
                    if args.max_cost <= 0 or not file:
                        raise ValueError("--batch-submit demande --max-cost et des mesures dans la file de l'arbitre "
                                         "(lecteurs 1 et 2 lus d'abord, en direct).")
                    lots = [file[i:i + L.TAILLE_LOT] for i in range(0, len(file), L.TAILLE_LOT)]
                    etat = rc.batch_submit(etat_arb, L.ARBITRE, L.EFFORT_ARBITRE, cle, lots, args.max_cost,
                                           L.COUTS[L.ARBITRE] / 2, journal,
                                           make_body=lambda lot: ARB.requete(L.ARBITRE, lot, L.EFFORT_ARBITRE))
                    print(f"Batch envoye : {etat['batch_id']}, {len(etat['lots'])} requetes. Recuperer avec --batch-collect.")
                    return 0
                else:
                    # le plafond est celui du run : lire_direct et relire_direct comptent deja toute la depense du
                    # journal (lecteurs precedents compris), il ne faut pas leur passer le reste
                    for lecteur in L.LECTEURS:
                        stats = L.lire_decisions(et, lecteur, M.cle(lecteur), journal, args.max_cost, ecrire)
                        print(f"  {lecteur} : {json.dumps(stats)}")
                    et = L.etat(items, caches)
                    file = et["file"]
                    reste = args.max_cost - journal_cost(journal.path)
                    if file and getattr(args, "lecteurs_seuls", False):
                        print(f"  arbitre non lance (--lecteurs-seuls) : {len(file)} mesures en file ; "
                              "--batch-submit --max-cost <dollars> pour l'arbitre en batch.")
                    elif file and reste > 0:
                        lots = [file[i:i + L.TAILLE_LOT] for i in range(0, len(file), L.TAILLE_LOT)]
                        stats = CX.relire_direct(lots, L.ARBITRE, L.EFFORT_ARBITRE, cle, journal, cache, args.max_cost,
                                                 ecrire=ecrire,
                                                 cout_estime=L.COUTS[L.ARBITRE], methode=arb)
                        print(f"  {L.ARBITRE} (arbitre, {len(file)} mesures en file) : {json.dumps(stats)}")
                        et = L.etat(items, caches)
                cout = journal_cost(journal.path)
            finally:
                ecrire.vider()   # erreur ou interruption comprise : aucune lecture payee perdue
                journal.close()
        elif items:
            print("Aucun appel lance. --max-cost <dollars> (lecteurs puis arbitre en direct), ou, les lecteurs lus, "
                  "--batch-submit --max-cost <dollars> pour l'arbitre en batch.")
        res = L.resultats(items, et)
        if not (args.max_cost > 0 or batch_collect or getattr(args, "appliquer", False)):
            if res:
                print(f"{len(res)} mesures ont toutes leurs lectures en cache : appliquees au prochain run payant, ou avec "
                      "--appliquer (la base passe alors en q2).")
            return 0
        date = B.maintenant()
        for m, it in zip(mesures, items):
            if it["id"] in res:
                L.appliquer(m, res[it["id"]], date)
        if not res:
            return 0
        base["meta"]["questionnaire"] = "q2"
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Lectures q2 appliquees : {len(res)} (en attente : {len(items) - len(res)}) ; cout {cout:.4f} $ ; "
              f"base : {json.dumps(L.resume(base), ensure_ascii=False)}")
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), {"lecture_q2": len(res), "cout": round(cout, 4)},
                                  changement_methode=True), ensure_ascii=False, indent=1))
    return 0


def cmd_destination_q2(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Passe ciblee A12 (destination_q2_2027.py) : la destination de l'argent, lue seule sur les mesures dont le budget
    public augmente ou reduit. Plan gratuit sans option ; --appliquer range sans appel les lectures deja en cache (celles
    de l'essai comprises) ; --max-cost X lit (lecteurs puis arbitre, en direct) et applique."""
    import os

    import destination_q2_2027 as DE
    import lecture_q2_2027 as L
    import modeles_2027 as M
    import pipeline_scoring_2027 as ps
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        decisions = B.lire_json(c["decisions"], [])
        uids = set(args.uid or [])
        if getattr(args, "uids", None):
            uids |= {x.strip() for x in Path(args.uids).read_text(encoding="utf-8").splitlines() if x.strip()}
        mesures = DE.a_lire(base, decisions, uids or None)[:args.limit or None]
        its = DE.items(c, base, decisions, mesures)
        cache = B.lire_json(c["cache_destination_q2"], {})
        caches = [cache, B.lire_json(c["cache_essai_destination"], {})]   # lectures de l'essai reprises, jamais reecrites
        lecteurs, arbitre, effort = L.LECTEURS, L.ARBITRE, L.EFFORT_ARBITRE
        et = DE.etat(its, caches, lecteurs, arbitre, effort)
        print(f"Plan destination A12 ({DE.METHODE}) : {json.dumps(DE.plan(its, et, lecteurs, arbitre), ensure_ascii=False)}")
        print(f"  lecteurs : {', '.join(lecteurs)} ; arbitre : {arbitre} ({effort}) sur les litiges.")
        cout = 0.0
        if its and args.max_cost > 0:
            ps.load_env_file(Path(__file__).with_name(".env"))
            cles = {x: M.cle(x) for x in (*lecteurs, arbitre)}
            journal = LLMJournal(secrets=tuple({v for v in cles.values() if v}))
            ecrire = EcritureEspacee(cache, lambda: B.ecrire_json(c["cache_destination_q2"], cache))
            try:
                stats = DE.lire(its, caches, ecrire, lambda x: cles[x], journal, args.max_cost, lecteurs, arbitre, effort)
                for modele, s in stats.items():
                    print(f"  {modele} : {json.dumps(s)}")
                cout = journal_cost(journal.path)
            finally:
                ecrire.vider()   # erreur ou interruption comprise : aucune lecture payee perdue
                journal.close()
            et = DE.etat(its, caches, lecteurs, arbitre, effort)
        elif its:
            print("Aucun appel lance. --max-cost <dollars> pour lire, --appliquer pour ranger les lectures deja en cache.")
        if not (args.max_cost > 0 or getattr(args, "appliquer", False)):
            return 0
        date, appliquees = B.maintenant(), 0
        for m, it in zip(mesures, its):
            if it["id"] in et["finales"]:
                DE.appliquer(m, et["finales"][it["id"]], lecteurs, arbitre, date)
                appliquees += 1
        if not appliquees:
            return 0
        B.ecrire_json(c["base"], base, c["sauvegardes"])
        print(f"Destinations appliquees : {appliquees} (en attente : {len(its) - appliquees}) ; cout {cout:.4f} $ ; "
              f"base : {json.dumps(DE.resume(base), ensure_ascii=False)}")
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), {"destination_q2": appliquees, "cout": round(cout, 4)},
                                  changement_methode=True), ensure_ascii=False, indent=1))
    return 0


def cmd_mise_a_jour(c: dict[str, Path], args: argparse.Namespace) -> int:
    if args.complet:  # chaine complete : sources -> extraction -> integration -> annotation -> complements -> calculs
        import chaine_2027
        return chaine_2027.chaine(c, args, sys.modules[__name__])
    if args.max_cost:
        print("Sans --complet, seules les etapes gratuites tournent ; --max-cost ignore.")
    with Verrou(c["verrou"], args.force_verrou):
        print(json.dumps(executer(c, list(ETAPES_GRATUITES), changement_methode=args.changement_methode), ensure_ascii=False, indent=1))
    return 0


def cmd_etape(c: dict[str, Path], args: argparse.Namespace) -> int:
    with Verrou(c["verrou"], args.force_verrou):
        print(json.dumps(executer(c, [args.nom], changement_methode=args.changement_methode), ensure_ascii=False, indent=1))
    return 0


def cmd_decision(c: dict[str, Path], args: argparse.Namespace) -> int:
    with Verrou(c["verrou"], args.force_verrou):
        base = charger_base(c)
        decisions = B.lire_json(c["decisions"], [])
        valeur = None if args.valeur == "null" else args.valeur
        d = B.nouvelle_decision(decisions, base, args.uid, args.type, args.champ, valeur, args.cible, args.motif)
        B.ecrire_json(c["decisions"], decisions)
        print(f"Decision {d['id']} enregistree ({d['type']} sur {d['uid']}, version {d['version']}). "
              f"Effet au prochain calcul (mise-a-jour ou etape calculs).")
    return 0


def cmd_file(c: dict[str, Path], args: argparse.Namespace) -> int:
    base = charger_base(c)
    lignes = [(f["priorite"], f["depuis"], f["motif"], m) for m in base["mesures"] for f in m.get("file") or []
              if not args.motif or f["motif"] == args.motif]
    lignes.sort(key=lambda x: (x[0], x[1]))
    print(f"{len(lignes)} entrees" + (f" (motif {args.motif})" if args.motif else "") + ".")
    for prio, depuis, motif, m in lignes[:args.limit]:
        print(f"  [{prio}] {motif:22} {m['uid']:20} {m['versions'][-1]['title'][:70]}")
    return 0


def cmd_modeles(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Modele de chaque role de la chaine et son origine, sans appel."""
    import modeles_2027 as M
    import programme_corpus_2027 as pc
    manifeste = pc.load_manifest(c["corpus"]) if (c["corpus"] / "manifest.json").exists() else {"documents": {}}
    print(f"{'role':<17}{'modele':<34}{'fournisseur (cle)':<52}origine")
    for ligne in M.tableau(manifeste):
        print(ligne)
    reels = Counter((d.get("extraction") or {}).get("model") for d in manifeste["documents"].values())
    reels.pop(None, None)
    print("Extraction du corpus : " + (", ".join(f"{m} ({n} documents)" for m, n in reels.most_common()) or "aucune"))
    print("Un modele « ci/<nom> » est lu chez cheaperinference (lecteurs q2 seulement) ; changer un modele change les cles "
          "de cache : un plan gratuit chiffre la relecture avant tout appel.")
    return 0


def cmd_planifier(c: dict[str, Path], args: argparse.Namespace) -> int:
    """Prepare le script de la mise a jour hebdomadaire et affiche la commande Windows a lancer (non executee)."""
    racine = Path(args.racine).resolve()
    script = racine / "planification" / "boussole_hebdo.cmd"
    script.parent.mkdir(exist_ok=True)
    lignes = ["@echo off", f'cd /d "{racine}"',
              f'"{sys.executable}" boussole_2027.py mise-a-jour --complet --max-cost {args.max_cost} --mensuel {args.mensuel}'
              r' >> runs\planifie.log 2>&1', ""]
    script.write_bytes("\r\n".join(lignes).encode("utf-8"))  # fins de ligne Windows pour un .cmd
    jour = {"lundi": "MON", "mardi": "TUE", "mercredi": "WED", "jeudi": "THU", "vendredi": "FRI", "samedi": "SAT",
            "dimanche": "SUN"}[args.jour]
    commande = f'schtasks /Create /TN "Boussole 2027 - mise a jour" /TR "\\"{script}\\"" /SC WEEKLY /D {jour} /ST {args.heure} /F'
    print(f"Script ecrit : {script}")
    print(f"Plafonds : {args.max_cost} $ par run, {args.mensuel} $ par mois.")
    print("Pour creer la tache planifiee Windows (a lancer soi-meme, dans PowerShell) :")
    print("  " + commande)
    print('Pour la supprimer : schtasks /Delete /TN "Boussole 2027 - mise a jour" /F')
    return 0


def cmd_tableau(c: dict[str, Path], args: argparse.Namespace) -> int:
    import tableau_de_bord_2027 as TB  # import tardif : le serveur n'est utile qu'ici
    TB.servir(Path(args.racine), args.port, args.reseau, args.nouveau_jeton)
    return 0


def cmd_votes(c: dict[str, Path], args: argparse.Namespace) -> int:
    import votes_2027
    return votes_2027.executer(c, args)


def cmd_registre(c: dict[str, Path], args: argparse.Namespace) -> int:
    import registre_2027
    return registre_2027.executer(c, args)


def cmd_veille(c: dict[str, Path], args: argparse.Namespace) -> int:
    import veille_2027
    return veille_2027.executer(c, args)


def cmd_sauvegarder(c: dict[str, Path], args: argparse.Namespace) -> int:
    import sauvegarde_2027
    return sauvegarde_2027.executer(c, args, Verrou)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", default=".", help="Dossier du projet (tests)")
    parser.add_argument("--force-verrou", action="store_true")
    sub = parser.add_subparsers(dest="commande", required=True)
    sub.add_parser("plan")
    p = sub.add_parser("migrer")
    p.add_argument("--input", required=True)
    p.add_argument("--selection")
    p.add_argument("--sans-mise-a-jour", action="store_true")
    p.add_argument("--changement-methode", action="store_true", help="Renotation voulue : deplacements non signales")
    p = sub.add_parser("integrer", help="Nouvel export (complet ou partiel) avec rapprochement des mesures")
    p.add_argument("--input", required=True)
    p.add_argument("--selection")
    p.add_argument("--plan", action="store_true", help="Pre-tri seul, rien n'est ecrit")
    p.add_argument("--max-cost", type=float, default=0.0, help="Plafond de l'arbitrage en dollars")
    p.add_argument("--sans-arbitrage", action="store_true")
    p.add_argument("--modele", help="Essai ponctuel ; defaut : BOUSSOLE_MODELE_NOTATION du .env (modeles_2027.py)")
    p.add_argument("--effort", choices=["low", "medium", "high"],
                   help="Essai ponctuel ; defaut : BOUSSOLE_EFFORT_NOTATION du .env")
    p.add_argument("--remplace", action="append", metavar="ANCIEN_DOC=NOUVEAU_DOC",
                   help="Document remplace : ses mesures non retrouvees passent en non reprise")
    p.add_argument("--adopter-textes", action="store_true",
                   help="Reextraction a nouvelles consignes : une mesure retrouvee prend le titre et la description du "
                        "nouvel export (nouvelle version, a reannoter) ; sans l'option, seul le cadre `context` est repris")
    p = sub.add_parser("annoter", help="Questionnaire q1 (plan gratuit sans --max-cost)")
    p.add_argument("--pilote", help="Rapport de pilote dont les mesures forment l'echantillon (ex. archives/pilotes/pilote_descripteurs_2027.json)")
    p.add_argument("--uid", action="append")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--max-cost", type=float, default=0.0)
    p.add_argument("--batch-submit", action="store_true")
    p.add_argument("--batch-collect", action="store_true")
    p.add_argument("--modele", help="Essai ponctuel ; defaut : BOUSSOLE_MODELE_NOTATION du .env (modeles_2027.py)")
    p.add_argument("--effort", choices=["low", "medium", "high"],
                   help="Effort de raisonnement, essai ponctuel ; defaut : BOUSSOLE_EFFORT_NOTATION du .env (low, celui de la methode standard)")
    p.add_argument("--contexte", action="store_true",
                   help="Lit avec le passage du document et le lexique (contexte_2027.py) les mesures en confiance basse")
    p.add_argument("--tous", action="store_true",
                   help="Avec --contexte : toutes les mesures pas encore lues avec le contexte pour leur version")
    p.add_argument("--appliquer", action="store_true",
                   help="Avec --q2 : applique sans appel les lectures deja en cache, et recombine celles des mesures deja lues "
                        "(apres un changement de regle) ; la base passe en q2")
    p.add_argument("--lecteurs-seuls", action="store_true",
                   help="Avec --q2 --max-cost : lecteurs 1 et 2 seulement (l'arbitre ensuite en batch, moitie prix)")
    p.add_argument("--q2", action="store_true",
                   help="Questionnaire q2 : drex-max et pplx-decider lisent, Terra arbitre les litiges (lecture_q2_2027.py)")
    p.add_argument("--destination", action="store_true",
                   help="Avec --q2 : passe ciblee A12, la destination de l'argent des mesures dont le budget public augmente "
                        "ou reduit (destination_q2_2027.py)")
    p.add_argument("--uids", metavar="FICHIER",
                   help="Avec --q2 : seulement les mesures de ce fichier (un uid par ligne), par exemple celles d'une relecture")
    p.add_argument("--complement", choices=["soc_finalite", "degre_rupture", "niveau_revenu"],
                   help="Question ajoutee apres coup, posee aux seules mesures concernees (ex. soc_finalite)")
    p.add_argument("--comparer", choices=["low", "medium", "high"],
                   help="Compare a la lecture en cache de cet effort ; n'applique rien a la base")
    p = sub.add_parser("mise-a-jour", help="Etapes gratuites ; --complet : chaine complete (plan sans --max-cost)")
    p.add_argument("--complet", action="store_true", help="Sources, extraction, integration, annotation, complements, calculs")
    p.add_argument("--max-cost", type=float, default=0.0, help="Plafond de toute la chaine (avec --complet)")
    p.add_argument("--mensuel", type=float, default=0.0, help="Plafond mensuel (budget_2027.json)")
    p.add_argument("--no-pull", action="store_true", help="Ne pas mettre a jour le depot amont (veille seulement : ses ecarts sont listes, pas appliques)")
    p.add_argument("--candidate", action="append", help="Limiter la collecte a un candidat (repetable)")
    p.add_argument("--forcer", action="store_true", help="Passer l'arret de securite (trop de nouvelles propositions)")
    p.add_argument("--modele-extraction", help="Changer de modele d'extraction (reextrait tout le corpus, payant) ; "
                   "defaut : BOUSSOLE_MODELE_EXTRACTION du .env, sinon celui du corpus")
    p.add_argument("--changement-methode", action="store_true")
    p.add_argument("--sans-annotation", action="store_true",
                   help="Avec --complet : sources, extraction et integration seulement (pas d'annotation ni de complements)")
    p.add_argument("--sans-sauvegarde", action="store_true",
                   help="Avec --complet : pas de sauvegarde en fin de chaine (faite sinon si une destination est memorisee)")
    sub.add_parser("modeles", help="Modele de chaque role de la chaine et son origine (.env, defaut, corpus) ; gratuit")
    p = sub.add_parser("sujets", help="Sous-themes et reponses aux questions des propositions nouvelles, puis export")
    p.add_argument("--max-cost", type=float, default=0.0, help="Plafond en dollars ; sans lui, plan : aucun appel")
    p = sub.add_parser("etape")
    p.add_argument("nom", choices=ETAPES_GRATUITES)
    p.add_argument("--changement-methode", action="store_true")
    p = sub.add_parser("decision")
    p.add_argument("--uid", required=True)
    p.add_argument("--type", required=True, choices=B.TYPES_DECISION)
    p.add_argument("--champ")
    p.add_argument("--valeur")
    p.add_argument("--cible")
    p.add_argument("--motif")
    p = sub.add_parser("file")
    p.add_argument("--motif")
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("planifier", help="Prepare la mise a jour hebdomadaire (affiche la commande schtasks)")
    p.add_argument("--jour", choices=["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"], default="lundi")
    p.add_argument("--heure", default="07:00")
    p.add_argument("--max-cost", type=float, default=1.0)
    p.add_argument("--mensuel", type=float, default=5.0)
    p = sub.add_parser("votes", help="Votes parlementaires (phase 1 : import des scrutins officiels, gratuit ; docs/spec_votes_2027.md)")
    va = p.add_subparsers(dest="action", required=True)
    va.add_parser("plan", help="Votants, scrutins importes, couverture (lecture locale)")
    q = va.add_parser("chercher", help="Identifiant officiel d'un acteur dans le fichier AMO de l'Assemblee (local)")
    q.add_argument("nom")
    q.add_argument("--acteurs", help="Archive AMO30 (acteurs, mandats, organes) ; defaut : corpus_programmes/votes/AMO30_acteurs.json.zip")
    q = va.add_parser("votant", help="Declare l'identifiant d'acteur d'un candidat (a confirmer : homonymes)")
    q.add_argument("--candidat", required=True)
    q.add_argument("--an-acteur", required=True, help="Identifiant PA... de l'Assemblee nationale")
    q.add_argument("--note")
    q = va.add_parser("importer", help="Scrutins d'une legislature (telecharge l'archive officielle sauf --archive / --hors-ligne)")
    q.add_argument("--legislature", type=int, default=17)
    q.add_argument("--archive", help="Archive Scrutins.json.zip locale : aucun telechargement")
    q.add_argument("--hors-ligne", action="store_true", help="Relit l'archive deja stockee dans corpus_programmes/votes/")
    p = sub.add_parser("registre", help="Registre local des candidats et des themes ; ecarts avec le depot amont (gratuit)")
    ra = p.add_subparsers(dest="action", required=True)
    q = ra.add_parser("plan", help="Etat du registre et ecarts avec le depot amont (copie locale sauf --pull)")
    q.add_argument("--pull", action="store_true", help="Met d'abord a jour le clone amont (git pull --ff-only)")
    q.add_argument("--tout", action="store_true", help="Affiche aussi les ecarts deja ecartes")
    q = ra.add_parser("importer", help="Amorce le registre depuis upstream_repo/public-data/data-v2.json (sans reseau)")
    q.add_argument("--remplacer", action="store_true", help="Ecrase le registre existant (modifications locales perdues)")
    q = ra.add_parser("reprendre", help="Reprend des ecarts de l'amont dans le registre")
    q.add_argument("ids", nargs="*", metavar="ID")
    q.add_argument("--tous-liens", action="store_true", help="Reprend aussi tous les liens nouveaux non ecartes")
    q = ra.add_parser("ecarter", help="Ne plus signaler ces ecarts")
    q.add_argument("ids", nargs="+", metavar="ID")
    q.add_argument("--motif")
    q = ra.add_parser("ajouter", help="Ajoute des candidats tenus a la main (fiches JSON au format du registre ; gratuit)")
    q.add_argument("fichier", metavar="FICHES.json", help="Une fiche ou une liste de fiches")
    q.add_argument("--source", help="URL ou note qui justifie l'ajout (journal)")
    q = ra.add_parser("retrait", help="Candidat retire (annonce officielle ou decision du parti) ; ses flux ne sont plus releves")
    q.add_argument("id", metavar="CANDIDAT")
    q.add_argument("--date", help="Date du retrait (AAAA-MM-JJ)")
    q.add_argument("--source", help="URL qui atteste le retrait")
    q.add_argument("--soutien", metavar="CANDIDAT", help="Candidat soutenu (identifiant du registre)")
    q.add_argument("--note")
    q.add_argument("--annuler", action="store_true", help="Retablit le statut d'avant le retrait")
    p = sub.add_parser("veille", help="Veille des sites et chaines des candidats, file de tri (gratuit, sans LLM)")
    va = p.add_subparsers(dest="action", required=True)
    va.add_parser("plan", help="Flux declares et file de tri (sans reseau)")
    q = va.add_parser("decouvrir", help="Cherche les flux RSS, sitemaps et chaines YouTube des candidats")
    q.add_argument("ids", nargs="*", metavar="CANDIDAT")
    q.add_argument("--ecrire", action="store_true", help="Ajoute les flux trouves au registre")
    q = va.add_parser("relever", help="Releve les flux et ajoute les nouveautes a la file de tri")
    q.add_argument("ids", nargs="*", metavar="CANDIDAT")
    q.add_argument("--jours", type=int, default=14, help="Premier releve d'un flux : nouveautes des N derniers jours (defaut 14)")
    q = va.add_parser("ignorer", help="Retire des elements de la file de tri")
    q.add_argument("ids", nargs="+", metavar="ID")
    q.add_argument("--motif", required=True, choices=["hors sujet", "sans proposition", "doublon", "autre"])
    import tableaux_commandes_2027 as TB
    TB.options(sub)
    p = sub.add_parser("sauvegarder", help="Archive zip verifiee des donnees non versionnees (donnees, corpus, runs)")
    p.add_argument("--destination", action="append", help="Dossier des archives, de preference sur un autre disque ; "
                   "repetable : la premiere recoit l'archive, les suivantes une copie verifiee")
    p.add_argument("--memoriser", action="store_true", help="Garder la destination (donnees/sauvegarde_2027.json) "
                   "pour les sauvegardes suivantes et la fin de mise-a-jour --complet")
    p.add_argument("--garder", type=int, help="Nombre d'archives conservees (defaut : 8)")
    p.add_argument("--journaux", action="store_true", help="Inclure logs/ (journaux des appels, volumineux)")
    p.add_argument("--archives", action="store_true", help="Inclure archives/donnees/ (anciens resultats)")
    p.add_argument("--essai", action="store_true", help="Liste et taille seulement, rien n'est ecrit")
    p.add_argument("--lister", action="store_true", help="Archives presentes dans la destination")
    p.add_argument("--verifier", metavar="ARCHIVE", help="Relit une archive (CRC, liste et tailles)")
    p = sub.add_parser("tableau-de-bord", help="Serveur local http://127.0.0.1:8765")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--reseau", action="store_true", help="Ecoute aussi sur le reseau local (lien avec jeton)")
    p.add_argument("--nouveau-jeton", action="store_true", help="Change le jeton (deconnecte les telephones)")
    args = parser.parse_args()
    c = chemins(args)
    commandes = {"plan": cmd_plan, "migrer": cmd_migrer, "integrer": cmd_integrer, "annoter": cmd_annoter, "mise-a-jour": cmd_mise_a_jour, "etape": cmd_etape,
                 "decision": cmd_decision, "file": cmd_file, "tableau-de-bord": cmd_tableau, "votes": cmd_votes,
                 "planifier": cmd_planifier, "sauvegarder": cmd_sauvegarder, "registre": cmd_registre,
                 "veille": cmd_veille, "modeles": cmd_modeles, "sujets": cmd_sujets, "tableaux": TB.cmd}
    try:
        import modeles_2027 as M
        if args.commande in ("integrer", "annoter", "mise-a-jour", "modeles"):
            M.charger_env()  # les modeles viennent du .env, meme pour un plan gratuit
        if hasattr(args, "modele"):
            args.modele = M.choisir("notation", args.modele)
        if hasattr(args, "effort"):
            args.effort = M.choisir("effort_notation", args.effort)
        return commandes[args.commande](c, args)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f"Erreur boussole: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
