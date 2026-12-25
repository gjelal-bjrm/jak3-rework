# Démarrer le jeu au bon endroit

À lire **avant** de lancer le jeu, d'ajouter un lieu ou de prendre des captures. Écrit le 23/12/2026 après que Jak
tombait dans le vide à chaque lancement de l'intro.

## Règles

1. **Lancer par les lieux du lanceur** (`lanceur.pyw`, liste `PLACES`), jamais par des coordonnées inventées ni une
   caméra libre. En ligne de commande : `python launch.py remaster --replace --scene <lieu>`.
2. **Un lieu n'est validé qu'après deux contrôles** : `python qa_demarrages.py <lieu>` répond `OK`, **et** l'image
   `qa/live-demarrage-<lieu>-00.png` a été regardée. Le chiffre seul ne suffit pas : à la cascade, Jak tenait debout
   mais à l'intérieur de la chute d'eau.
3. Si le journal affiche `ECHEC PLACEMENT`, ne pas prendre de captures : corriger le lieu d'abord.
4. **Un seul jeu de test à la fois.** Avant de lancer : `fermer-jeu-de-test.ps1` (code 2 = partie de Gjelal en cours,
   attendre), puis `nettoyer-goalc.ps1`.

   Les scripts `qa_*.py` et `installer_moteur.py` se réservent le jeu (`qa/jeu-de-test.lock`) et attendent leur tour.
5. Une comparaison ne vaut rien si la commande a été refusée : `qa_live.py` s'arrête maintenant sur `COMMANDE REFUSEE`.

## Ce qui n'allait pas

| Symptôme | Cause | Correction |
|---|---|---|
| Intro : Jak tombe dans le noir, meurt, recommence | Le point du jeu `wasintro-start` (2,5 ; 0 ; −13,1) sert aux cinématiques. Il est hors du sol solide, qui commence vers x > 0 et z > 0 | Arrivée en (60 ; 110), dans les dunes |
| Grande cascade : chute à −69 m | Jak était téléporté à 520 m du point d'arrivée, avant que le décor soit chargé : pas encore de sol | Jak est maintenu en l'air jusqu'à ce que le sol existe ; point déplacé sur la berge (2250 ; 1698), face à la chute |
| Le script annonçait « Jak est placé » pendant la chute | Aucune vérification de la hauteur | Trois relevés de hauteur ; sinon `ECHEC PLACEMENT` |
| Lancement bloqué ou piloté par le mauvais compilateur | Un ancien `goalc.exe` (le compilateur du jeu) gardait le port 8189 | `nettoyer-goalc.ps1` |

## Comment le placement fonctionne

`launch.py`, fonction `put_on_ground` : aller au point de reprise du jeu, tenir Jak au point voulu, chercher le sol avec
la fonction du jeu `find-collision-below`, le poser, puis vérifier qu'il ne descend pas.

Lieu où Jak doit **nager** (côte) : il n'y a pas de fond solide. Mettre `'water': hauteur` dans `CITY_SCENES` ; le contrôle
vérifie alors qu'il flotte à cette hauteur.

État au 23/12/2026 : les 24 lieux du lanceur contrôlés un par un, mesure et image, tous bons.

État au 25/12/2026 : une quarantaine de lieux ajoutés dans `lieux_suite.py` (mines, égouts, Haven, ruines, ville des Metal Heads, tour,
forêt, usine, noyau des Précurseurs). Contrôlés, sauf `egoutsf`, `egoutsh`, `egoutsj`, `egoutsl`, `egoutsm`, `egoutso` et `usinec`.

`fermea` et `fermeb` (champs de Haven) n'ont pas de point de reprise dans le jeu : `SUITE_POSES` détourne celui du port. Dans une
commande `setup`, écrire les positions en unités du jeu : `meters` et `set-vector!` n'existent pas dans la console neuve.

Points de reprise à ne pas utiliser :
- `forestb-start` : le jeu quitte (0xc0000094), aussi dans la version originale. Utiliser `foresta-statue-4`.
- `factoryb-start` : extérieur de l'usine, sans sol, on n'y arrive qu'en vol.
- le premier point de `ctygenb` met Jak dans l'eau. Utiliser `ctygenb-bbush-3`.

## Ajouter ou corriger un lieu

1. Trouver un point de reprise (`continue-point`) dans `engine-src/goal_src/jak3/engine/level/level-info.gc`.
   Attention : `trans` est en unités du jeu, 4096 = 1 mètre. Un point avec `y` absent (donc 0) est suspect.
2. Jeu ouvert dans la zone, sonder le sol : `python qa_sol.py X,Z --grille 40,4` (pas de 40 m, 4 pas de chaque côté).
3. Choisir un point dégagé, l'écrire dans `CITY_SCENES` de `launch.py` (`viewpoint` en mètres, `face` = point regardé).
4. Contrôler avec les deux vérifications de la règle 2.

Résultats de tous les contrôles : `qa/demarrages.txt`.

## Faire marcher Jak pendant un test

`python qa_marche.py <lieu> <nom> [--dir 160] [--force 0.5] [--duree 3] [--hour 22] [--ouvert]` lance le lieu, tient le stick
dans le moteur (ni clavier, ni focus de fenêtre) et prend deux images : pendant et après la marche.

Pour regarder autour de Jak sans caméra libre : `python qa_marche.py <lieu> <nom> --ouvert --force 0 --regard=-1,0 --duree .7`
(stick droit : x gauche/droite, y négatif = lever les yeux). `--ouvert` garde l'heure de la partie : relancer pour changer d'heure.
