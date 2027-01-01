# Atlas des programmes — pilote Firefox 1.2.2
**Non signé, non soumis à AMO.** Compatible avec le lot public Q3 `2027-01-01-b1cb0fe360ee`, sans changement de note, sans requête aux modèles.

## Installation de test
Sur Firefox, ouvrir `about:debugging#/runtime/this-firefox`, choisir « Charger un module complémentaire temporaire », puis sélectionner le XPI. L'installation temporaire disparaît au prochain redémarrage. Ouvrir le menu de l'extension et autoriser l'analyse locale ; ensuite cliquer « Ouvrir le panneau Atlas ». Ne tester qu'en profil distinct. Pour installation permanente chez les bêta-testeurs, il faut une archive signée par Mozilla (AMO public ou non listé).

## Vérifications réellement effectuées
Firefox 162.0.2 (Windows, binaire Mozilla signé), sans modifier le navigateur par défaut (Chrome), sans importer de profil. Profil jetable, télémétrie facultative désactivée. Les traces techniques normales de téléchargement/installation Mozilla ne peuvent pas être exclues.
- Activation préalable : aucune augmentation avant consentement ; liste de 22 candidats après activation ; choix conservé au redémarrage du profil.
- Catalogue Q3 : 459 documents (380 pages HTML et 79 PDF).
- Pages réelles : contours du programme de Villepin, panneau natif, navigation vers la proposition sélectionnée, fiche Q3.
- Miroir HTML final : Villepin / Dupont-Aignan, deuxième fenêtre avec le programme économie-travail, contours et relation visibles ; navigation indépendante sur un troisième onglet, retour au miroir sans détourner B.
- PDF direct sur le vrai Atlas : lien source depuis la page Dupont-Aignan intercepté par le lecteur local, 5 pages avec 14 contours, navigation avec numéro de page conservé.
- Miroir PDF : prototype préalable de la même branche (avant deux corrections Gecko du catalogue/routage) a rendu 15 pages et 41 contours, avec demande d'autorisation d'origine Firefox et sélection B répercutée dans A.
- Mise à jour des données publiques : lot Q3 distant reçu et contrôlé.
- Régression Chrome/Edge : leurs ZIP 1.2.2 scellés n'ont pas changé ; aucune modification de leur branche ni déploiement.

## Différences Firefox
Le panneau natif est propre à une fenêtre. L'ouverture automatique depuis une page peut être refusée par Firefox si le geste utilisateur n'est pas transmis au fond : utiliser le bouton « Ouvrir le panneau Atlas » dans le menu. Le miroir fonctionne en deux fenêtres côte à côte (A possède le panneau ; B partage la paire). Pas de split natif `tabs.createSplit` disponible dans Firefox testé. Relancer le panneau ou patienter quelques secondes si nécessaire. Les sources sans ancrage vérifié restent listées sans contour.
Seule la version 162.0.2 a été exercée en navigateur ; minimum déclaré 140, à confirmer en test ESR avant diffusion large. Pas de test mobile ou macOS/Linux. Aucun verdict AMO avant examen Mozilla.

## Données et droits
Code et PDF.js embarqués ; mise à jour par JSON public, sans code distant. Origines des PDF optionnelles demandées à l'utilisateur. L'origine explicite Atlas est requise pour le téléchargement du lot public. Les URLs consultées, sélections et contexte restent locaux. Pas de collecte de données utilisateur déclarée à Mozilla (`required: [none]`).
Politique : https://atlasdesprogrammes.fr/extension/confidentialite
Documentation : https://extensionworkshop.com/documentation/develop/temporary-installation-in-firefox/
