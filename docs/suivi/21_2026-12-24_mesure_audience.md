# Suivi : mesure d'audience sans identifiant, prête et fermée (2026-12-24)

[Chantiers ouverts](../../SUIVI_PROJET.md) · [Précédent · 20](20_2026-12-23_pages_des_citations.md) · [Suivant · 22](22_2026-12-24_espace_presse_video.md)

> Journal daté. Les statuts et les actions ci-dessous correspondent au moment de chaque entrée.

**Fait sur la branche `worktree-atlas-analytics`, partie de `pipeline-unifie` (`e7aa21d`), puis fusionné dans `pipeline-unifie`, poussé et publié sur Atlas
(2026-12-24, 10 h 56, `3603ee5`) **sans ouvrir la mesure** : service sans `--mesure`, `/api/mesure` en 404, notice d'origine ; aucun service souscrit ni installé, aucun appel payant.** Rapport complet (options comparées, cadre CNIL, dictionnaire
des événements, ouverture et retour arrière, validé et à faire) : [mesure_audience_2027.md](../notes/mesure_audience_2027.md).

## Demande

Mesurer l'audience de l'Atlas en respectant la vie privée et savoir quels choix d'interface servent vraiment, sans jamais
collecter de préférence politique (candidat, thème, sujet, proposition, axes, texte tapé, adresse, référent, identifiant,
cookie, empreinte, parcours) ; respecter DNT et GPC, opposition facile, notice, données agrégées, conservation limitée ; rien
d'activé en production.

## Constat

- VPS IONOS 2 Go, Caddy sans journal d'accès, serveur Python maison limité à 700 Mo ; aucune statistique existante ; la page
  promet « ne mesure pas l'audience ».
- Matomo (PHP, MySQL) et Plausible CE (ClickHouse) demandent une seconde pile et plus de mémoire que le VPS n'en a de libre, et
  collectent d'office l'adresse des pages, qui désigne ici le candidat et la proposition regardés. Retenu : un compteur agrégé
  dans le serveur existant, sans redondance (même limite de débit, même dossier, même synchronisation).
- CNIL (pages du 27 janvier 2020, du 29 septembre 2020 et du 4 juillet 2025, outil d'auto-évaluation de juillet 2025) : au plus
  trois types d'événements, référent limité au domaine, pas d'UTM, rapports à la dizaine, bouton d'opposition dans la politique
  de confidentialité, conservation de 25 mois au plus. Aucune solution n'est « certifiée » : rien sur le site ne revendique de
  conformité.

## Fait

- [mesure_2027.py](../../mesure_2027.py) : liste fermée de 12 événements à valeurs écrites d'avance (page d'entrée en catégorie,
  provenance en famille, affichage choisi, fiche, source, recherche, filtre, partage, noms masqués, rubrique, outils, portes de
  l'accueil), plus la famille d'appareil ; tout le reste est refusé. Totaux par jour en mémoire, écrits toutes les 60 s et à
  l'arrêt dans `donnees/mesure_2027.json` (ignoré par git), jours de plus de 395 jours effacés ; ni paquet, ni heure, ni IP gardés.
- [serveur_constellation_2027.py](../../serveur_constellation_2027.py) : `--mesure` (fermé par défaut), `POST /api/mesure`
  (404 sans l'option ; 400 hors liste ; 204 sans compter avec `DNT: 1` ou `Sec-GPC: 1` ; 60 paquets par minute et par adresse,
  adresse oubliée une heure après son dernier envoi : le nettoyage périodique vaut aussi pour les formulaires),
  balise d'activation et `mesure.js` ajoutés aux pages, notice échangée, totaux écrits à l'arrêt (SIGTERM). `--mesure-hote` et
  `--mesure-automates` pour les essais seulement.
- [web/constellation/mesure.js](../../web/constellation/mesure.js) : inerte sans la balise, hors de l'hôte canonique, dans un
  navigateur piloté, avec DNT ou GPC, après un refus. Une action compte si elle vient d'un geste et change ce qui est affiché,
  une fois par geste (comparaison d'état après `ecrireUrl`, en mémoire du navigateur) ; référent réduit à une famille dans le
  navigateur ; paquets toutes les 5 s au plus et à la fermeture, sans référent ni cookie ; échecs ignorés. Accroches d'une ligne
  dans `adresse-vue.js`, `sens.js`, `aide.js`, `visite.js`.
- Page : notice « avec mesure » dans l'Avertissement et les Mentions légales (ce qui est compté, ce qui ne l'est jamais, 13 mois,
  DNT et GPC, bouton « Ne pas compter mes visites », refus gardé en stockage local) ; servie seulement quand la mesure est
  ouverte, sinon la phrase actuelle reste.
- [rapport_mesure_2027.py](../../rapport_mesure_2027.py) : tableau de bord privé, dans l'onglet « Audience » du tableau de bord
  général (`/audience`) ou en page HTML dans `runs/` ; nombres exacts (Olivier, 2026-12-24 : pas d'arrondi à la dizaine,
  critère de l'outil CNIL donc non suivi, la page restant privée) ; chiffres clés, chargements par jour, entrées, provenance, appareils, usages avec taux pour 100 chargements de la carte,
  limites ; `--demo` sur des données fictives. Regardé en clair, en sombre et sur téléphone.
- Paquet et déploiement : `mesure_2027.py` dans le paquet et les fichiers essentiels de l'installateur, qui refuse un paquet
  contenant les totaux ; `synchroniser.ps1` rapporte les totaux sur le PC. Le service en ligne reste sans `--mesure`.
- Tests : `tests/test_mesure_2027.py` (19) et `tests/test_mesure_interface_2027.py` (8, Chromium sur un vrai serveur, toutes
  les requêtes interceptées : aucun nom, uid, thème, sujet, texte, adresse, référent ou cookie dans un envoi ; chaque geste compte
  une fois ; rien sans `--mesure`, avec DNT, GPC, refus, navigateur piloté ou autre hôte). Tests du paquet et du serveur mis à
  jour. Suite complète au vert.

## Ouverture en ligne (2026-12-24, 10 h 59)

- À la demande d'Olivier : `--mesure` ajouté à `ExecStart` sur le VPS (copie de l'ancien fichier dans
  `/root/boussole-constellation.service.avant-mesure`), `daemon-reload`, redémarrage. Le fichier du dépôt reste sans l'option.
- Contrôlé en ligne : balise `atlas-mesure` (hôte `atlasdesprogrammes.fr`) sur la carte et les pages fixes, notice et bouton
  de refus servis, « ne mesure pas l'audience » retiré ; `/api/mesure` répond 400 hors liste et 204 sans compter avec DNT ;
  Caddy sans journal d'accès, journaux de Caddy et du service sans aucune adresse ni trace de `/api/mesure`. Une visite depuis
  le navigateur intégré a écrit `donnees/mesure_2027.json` avec quatre compteurs (accueil, porte « Rangées », affichage carte,
  provenance directe), rien d'autre ; ces quelques unités du 24 décembre sont donc un essai.
- Défaut trouvé à cette occasion : l'écriture n'avait lieu qu'au premier envoi suivant l'intervalle, pas toutes les 60 s ; sur
  un site calme, un arrêt brutal (manque de mémoire) aurait perdu les totaux. Corrigé (fil d'écriture, `Compteur.demarrer`),
  publié à 11 h 09 (`14138c7`) ; `--mesure` gardé par l'installateur.
- Retour arrière : `cp /root/boussole-constellation.service.avant-mesure /etc/systemd/system/boussole-constellation.service`,
  `daemon-reload`, redémarrage.

## Reste à faire

- Vérifier un envoi réel depuis Safari iOS et Firefox (envoi à la fermeture d'onglet, navigateurs intégrés des applications) ;
  vérifier l'absence de journaux de flux côté IONOS.
- Ajuster après quelques semaines les listes de domaines (presse, assistants) si « autre site » pèse lourd.
- Relecture juridique facultative du tableau CNIL (§ 3 du rapport).
