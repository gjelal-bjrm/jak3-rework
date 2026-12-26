# Journal du remaster — travail pendant ton absence

Ce fichier liste tout ce que je fais, dans l'ordre, avec ce qui a été vérifié et comment. À ton retour :
lance **LANCEUR-DE-TESTS.cmd** et regarde les lieux indiqués. Les captures de contrôle sont dans `qa/`.

Règles suivies (tes consignes du 26/09) : histoire dans l'ordre, le plus voyant d'abord, textures Codex
intégrées au fur et à mesure et **vérifiées à l'affichage**, chaque changement testé en jeu avant de passer
à la suite, rien d'éteint.

---

## 26/09 — avant ton départ (déjà vu avec toi)

- **Arène, falaises** : grès sculpté en couches sur toutes les falaises (2,5 millions de triangles).
- **Arène, textures** : les 76 textures Codex en version « Genshin » ; plaquage refait sans étirement
  (plus d'effet « tordu ») sur 140 000 faces ; roches plaquées selon le monde.
- **Éclairage moderne** : occlusion ambiante + ombres portées du soleil (décor et personnages), partout.
- **Feu** : refait de zéro, remplacé partout (palais, ville, arène, et automatiquement ailleurs).
- **Eau du palais** : claire au lieu de laiteuse.
- **Arène, brume** : fumée et chaleur de la lave, permanente.

## 26/09 — après ton départ

### 1. Braseros de l'arène (tes deux signalements)
- **Feu qui dépassait sous la vasque** : ma vasque remodelée avait la hauteur et le rayon inversés (cône
  étroit au lieu de la coupe large d'origine). Corrigé ; profil comparé point par point à l'original.
- **Braseros des tribunes** : ce sont des copies réduites (×0,66). Mon remodelage les avait faits en grand
  (vasque trop large, rebord qui cachait le feu). Chaque brasero a maintenant sa taille d'origine.
- **Feu effacé devant le ciel** : le ciel, la mer, les spectateurs et la brume étaient dessinés après le
  feu. Le feu est maintenant dessiné en dernier.
- **Contrôle** : nouvel outil `qa_fires.py` qui photographie **chacun** des 18 braseros avec une caméra libre
  (`qa_live.py --freecam`), + vues de dessous. Planche : `qa/fires-arena.png`. Tous corrects.

### 2. Chaîne générale des textures (pour intégrer Codex au fur et à mesure)
- Codex avance dans l'ordre de l'histoire (désert de l'intro, train aérien, ville de Spargus…).
- Découverte : une même texture existe souvent **en copie dans plusieurs niveaux** (les textures de l'arène
  sont aussi dans GAME, les cinématiques de l'arène et les niveaux du temple). C'est ce qui s'était passé
  dans l'arène. La nouvelle chaîne (`remaster-build/build.py`) pose chaque texture dans **tous** les niveaux
  qui la contiennent et vérifie le nombre remplacé.
- Contrôle d'affichage : le moteur peut noter chaque texture réellement liée sur la carte graphique
  (variable `REMASTER_TEXTURE_AUDIT=1`), dans tous les lieux.
- Le choix « Textures de l'arène » a été retiré du lanceur : la version Genshin est retenue partout.
- **Construction du 26/09 (44 textures Codex + 76 de l'arène)** : 30 niveaux reconstruits (arène, ville,
  palais, désert de l'intro et ses cinématiques, désert, temple, hangars…), chacun avec exactement le nombre
  de textures attendu.
- **Vérifié en jeu** (`qa_textures.py`, contrôle d'affichage) : arène — 45 + 18 textures HD affichées,
  aucune restée en basse définition ; ville — 13 HD affichées, aucune manquante. Captures : `qa/tx-city-sheet.png`.

### 3. Ville de Spargus — les montagnes (le plus voyant)
- Mesure des surfaces : les montagnes de roche autour de la ville (niveau waswide) font **1,18 million de m²**,
  dix fois plus que tout le reste ; puis le sol (270 000 m²) et les rochers du rivage (168 000 m²).
- Sculpture en couches de grès, comme l'arène, mais avec des couches **deux fois plus épaisses et plus
  profondes** (à cette échelle, les couches fines de l'arène ressemblaient à du bois). Aperçus Blender :
  `arena-remaster/rocks/preview/city-cmp2.png`.
- **Installé et vérifié en jeu** : 179 blocs, 3,6 millions de triangles ; **60 images/s** constantes dans la
  ville (mesure `REMASTER_PERF=1`). Comparaison jeu d'origine / remaster aux mêmes cadrages :
  `qa/mt-compare.png` et `qa/mt-compare2.png`.
- **Réglage de l'éclairage** : la roche devenait trop sombre (ombre des faces dos au soleil, en plus de
  l'ombrage déjà peint dans les couleurs du jeu). Ombre propre modérée : l'ocre chaud d'origine revient, les
  ombres portées restent nettes. Vaut pour tout le jeu (arène comprise).

### ⚠️ Réparé : le mode « Jeu d'origine » du lanceur ne démarrait plus
Chaque nouveau fichier du remaster (shaders d'éclairage, du feu…) était ajouté à la liste vérifiée par le
lanceur, mais pas à la version d'origine : le lanceur refusait de la démarrer. Corrigé, et `sync_variant.py`
complète désormais automatiquement les autres versions. Les deux modes démarrent (vérifié).

### 4. Ville de Spargus — textures Codex et rivage
- **Textures** : 143 textures Codex intégrées (désert de l'intro, train aérien, ville, palais…). Dans la
  ville : 75 + 62 textures HD posées. **Vérifié en jeu** : 109 textures HD affichées, aucune restée en basse
  définition (le contrôle en avait trouvé 2 dans waswide lors d'un premier passage — cause : deux
  constructions lancées en même temps ; corrigé et verrou ajouté pour que ça n'arrive plus).
- **Rochers du rivage** (168 000 m²) : sculptés en couches (couches ×1,4). 6 448 → 847 000 triangles.
  60 images/s. Comparaison : `qa/sh-compare.png`.

### 5. Ville de Spargus — plaquage sans étirement (effet « tordu »)
- Même méthode que l'arène : chaque surface est « dépliée » à plat, puis la texture y est reposée à sa taille
  réelle. Les motifs réguliers (panneaux, tôles, toits) gardent leur alignement.
- 10 matériaux, 203 000 faces (murs de tôle extérieurs, toits, route, pièces de métal…). Étirement typique :
  tôle des remparts **2,6 → 1,1**, pièces de métal **7,1 → 1,2**, route **1,8 → 1,0** (1,0 = parfait).
- Essayé puis retiré : les bidons de feu (le résultat était pire qu'avant).
- Rochers du rivage plaqués selon le monde, comme les montagnes.
- **Vérifié en jeu** : textures HD toutes affichées (contrôle d'affichage : 54 + 6 + 3, aucune manquante).
  Captures : `qa/uv-city-compare.png`, éclairage moderne coupé / actif : `qa/wall-shadow.png`.

### 6. Textures Codex — 2ᵉ série (palais, train aérien, désert) et contrôle de chaque texture
- 104 nouvelles textures Codex intégrées (palais de Damas, toits et intérieurs du train aérien, désert, vaisseau
  des KG). Avant d'installer, chaque texture est comparée à son original (planches `qa/codex-new-*.png`,
  `qa/codex-pairs-a.png`, tri automatique des plus grands changements de couleur `qa/codex-colorshift.png`).
- **6 textures refusées** (le jeu garde l'original) : braises du palais devenues turquoise, feuilles de palmier
  transformées en dalle de bassin ou en aplat orange, pierre grise des totems devenue terre orange, gravier à
  paillettes sur une montagne lointaine. Liste et consigne pour les faire refaire par Codex :
  `textures-remaster/codex/TEXTURES-A-REFAIRE.md` (refus notés dans `textures-remaster/rejets.json`).
- **Vérifié en jeu** : palais — 56 textures HD affichées, aucune manquante ; désert — toutes affichées.
  Comparaison jeu d'origine / remaster du palais : `qa/palx-compare.png` (l'identité du palais est gardée).

### 7. Outils de contrôle
- `qa_compare.py` : lance le remaster puis le jeu d'origine, prend les mêmes vues avec la caméra libre, fait la
  planche côte à côte, le contrôle des textures affichées et la mesure de fluidité, en une commande.
- Nouvelles scènes de test dans le lanceur : `desert` (grand désert devant la porte de Spargus), `wasdoors`
  (porte du désert), `intro` (désert du début de l'histoire).
- **Météo des captures** : la météo de départ est tirée au hasard ; un orage au démarrage laissait le ciel gris et
  des flaques pendant les captures (faux « avant/après »). Les tests démarrent maintenant directement par beau
  temps (le jeu normal garde sa météo au hasard).

### 8. Désert — les montagnes (le plus voyant du désert)
- Mesure : les roches font **85 % de la surface** du désert. Les grandes montagnes (niveau `desert`) :
  12,8 millions de m² dessinés avec seulement 61 000 triangles, soit ~260 m² par facette : c'est ce qui donne
  l'aspect « vieux jeu » (grandes facettes plates).
- Sculpture en couches de grès adaptée à l'échelle : couches de 4 à 11 m creusées jusqu'à 4 m pour les grandes
  montagnes, couches de 2,5 à 7 m pour les rochers du désert. Les pointes restent pointues (premier essai :
  arrondi trop fort, pointes fondues en « bougies » — corrigé avant installation, aperçus
  `arena-remaster/rocks/preview/desert*-cmp*.png`) ; creusement limité selon l'épaisseur des aiguilles.
- Textures des roches plaquées selon le monde (échelle d'origine mesurée : `desert-remaster/rocks/measure_tiles.py`).
- **Installé et vérifié en jeu** : grandes montagnes 63 828 → 3,0 millions de triangles ; rochers devant la porte
  (desertb) 99 224 → 1,6 million. **60 images/s**, pire image 32 ms (comme avant). Comparaison aux mêmes
  cadrages : `qa/desm-compare.png`.

### 9. Désert — teinte des textures (sol jaune criard corrigé)
- Constat en jeu, au pied de la porte : sol jaune vif à taches orange, rien à voir avec l'original. Diagnostic
  (bascules une par une, `qa/sand-diag.png`, puis tir de rayons sur la géométrie) : ce n'est pas le sable du
  désert mais deux sols texturés (`wascity-ground-01`, `des-beach-01`). Les textures d'origine sont gris-vert ;
  le jeu les colore par l'éclairage des sommets (orangé dans le désert). Codex les avait faites orange :
  orange × orange = jaune criard.
- Mesure sur toutes les textures Codex : Codex réchauffe et éclaircit presque tout. Correction automatique
  dans la préparation : quand la teinte moyenne s'écarte franchement de l'original, elle y est ramenée à 80 %
  (dessin de Codex intact, pas de flou). 37 textures concernées (sols du désert, pierres bleues du palais, œufs,
  ruines…). La ville (déjà validée) n'est presque pas touchée.
- Vu en jeu ensuite : la 1ʳᵉ version de cette correction bleuissait les parties sombres (stries bleues sur les
  troncs de palmiers). Remplacée par une correction « balance des blancs » (chaque couleur multipliée) : plus
  aucune teinte opposée. Planche de contrôle des 37 textures : `qa/hue-back-v3.png`.
- 3ᵉ série Codex (167 textures : temple, ruines, Haven, marcheur précurseur, volcan) contrôlée ; 26 refusées de
  plus (cartes de reflets redessinées, halos devenus granuleux, lave ajoutée sur des roches du volcan qui n'en
  ont pas…). Liste à jour : `textures-remaster/codex/TEXTURES-A-REFAIRE.md` (32 textures).

### 10. Désert — toutes les zones, palmiers et herbe (végétation refaite en modèles)
- **Roches des 8 zones du désert** sculptées (mêmes réglages que devant la porte) : de 58 000 à 103 000
  triangles d'origine par zone → 0,65 à 1,66 million.
- **Palmiers** (oasis) : dans le désert, un palmier est un assemblage (tronc + dizaines de palmes posées une à
  une). Chaque palme d'origine = tige plate + deux cartes « plume » transparentes. Remplacée par une vraie palme :
  tige ronde, rachis qui s'affine, 48 folioles séparées (pliées, arquées, retombantes) qui suivent exactement la
  silhouette d'origine. Troncs : section ronde qui suit la courbe d'origine, bourrelets, relief, pied évasé.
  Construits une fois par modèle, posés sur chaque exemplaire (les couronnes gardent leur disposition).
  Aperçus : `desert-remaster/palms/preview/palms-cmp*.png`. Script : `desert-remaster/palms/author_palms.py`.
- **Herbe sèche** : touffes de cartes croisées remplacées par de vrais brins (effilés, courbés, hauteurs variées),
  couleur de l'herbe d'origine. Aperçu : `desert-remaster/plants/preview/grass-cmp.png`.
- **Occlusion ambiante** : en jeu, elle noircissait les touffes d'herbe (brins fins et serrés). Vérifié en
  coupant les effets un par un (`qa/grass-light.png`). Les plantes sont maintenant exclues de l'assombrissement
  (le sol autour garde son ombre de contact).
- Test par zone : `qa_zones.py <zone>` (scènes `desa`…`desh`, `oasis` ajoutées au lanceur) → `qa/zone-*.png`.
- **Vérifié en jeu (zones D et E)** : 60 images/s constantes, textures toutes affichées. Herbe : paille dorée
  comme l'original mais en vrais brins ; troncs sans stries bleues ; roches en couches. `qa/zone-dese-compare.png`,
  `qa/zone-desd-compare.png`.
- **Sable du désert** (rendu « hfrag », tout le sol des grandes étendues) : vérifié actif (mode test magenta).
  Les rides étaient trop discrètes sous un soleil haut ; relief stylisé renforcé : fines rides de vent visibles
  de près, qui s'effacent au loin, teinte légèrement variée. Effet réel mais modeste (`qa/sand-zoom2.png`).
  Les ombres des roches tombent maintenant aussi sur ce sable.
- **Dalles plates du désert** : ressortaient en « biscuits » orange vif sur le sable pâle. Leur texture
  (`des-rock-01`) reprend la teinte d'origine (sable kaki) ; les montagnes gardent leur grès chaud.

### 11. Temple précurseur — falaises extérieures
- Mesure : l'extérieur du temple (`temple_sandstone_out_01`) = 4,6 millions de m², le reste est de
  l'architecture en blocs (textures Codex déjà posées). Falaises sculptées en couches : 52 000 → 792 000
  triangles. Scènes de test `temple` (ravin d'entrée) et `templea` (entrée intérieure).
- Correction : l'empaquetage des sommets du moteur refusait les nouveaux sommets au-delà de x = 4 096 m
  (contrôle de précision fait en flottants simples) ; calcul passé en double. Temple reconstruit sans erreur.

### 12. Volcan — entrée
- Roches volcaniques sculptées dans un style propre (bosses et fissures, pas de couches de grès) :
  13 854 → 191 876 triangles.
- **Trop sombre en jeu** (luminosité moyenne 16 contre 30 pour l'original). Mesuré en coupant les effets un par
  un : l'ombre du soleil s'ajoutait à l'ombre déjà peinte dans l'éclairage du jeu (canyon encaissé = double
  ombre). L'ombre du soleil n'agit maintenant pleinement que sur les surfaces que le jeu éclaire au soleil :
  volcan revenu à 25 (original 30), ombres du désert intactes (`qa/volcano-fix.png`, `qa/shadow-check.png`).
- Outil de test : les coordonnées négatives (volcan) étaient lues comme des options ; corrigé.

### 13. Contrôle de luminosité par zone (nouveau réflexe) et corrections
- Mesure systématique de la luminosité remaster / original aux mêmes cadrages. Désert et ville : 1,0 (identique).
  **Lieux encaissés trop sombres** : temple 0,76, intérieur du volcan 0,77 (ombre du soleil + occlusion
  ambiante qui s'ajoutent à l'ombre déjà peinte par le jeu).
- Corrections (valables partout) : ombre du soleil un peu plus claire ; occlusion ambiante plafonnée à -40 %
  et sa petite échelle allégée (elle faisait des **traits noirs « en épines »** là où des plaques de roche se
  croisent, vus au volcan) ; au volcan, éclairé surtout par la lave dans le jeu, l'ombre du soleil est discrète.
  Résultat : temple 1,01, volcan 0,84 à 0,95 ; désert et ville inchangés (vérifié `qa/cityl-compare.png`).
- **Sol de mousse du volcan** : la texture Codex l'avait changé en pavés bruns ; teinte verte d'origine
  remise (le dessin de Codex reste).
- Outil : les captures attendent maintenant 30 s le chargement complet du lieu (au volcan, la 1ʳᵉ vue était
  prise avant l'affichage).

## 26/09 (soir) — tes retours en direct

### 14. Désert — sable « façon Genshin » (ton retour : « catastrophique, on ne voit rien de loin »)
- Mes premières retouches (rides fines, sable HD posé en léger détail) ne se voyaient que de près. Refait sur
  un autre principe : ce qui fait un désert à la Genshin, c'est la **lumière et la forme**, pas la texture.
- Relief des dunes éclairé au pixel (pente tirée de la carte des hauteurs du terrain) avec une rampe douce façon
  dessin animé : flanc au soleil doré et lumineux, flanc à l'ombre orangé-violet ; **grandes rides de vent**
  (1,2 m) visibles à moyenne distance et fines rides tout près ; bandes de vent et traces claires / rousses
  visibles de loin ; sable chaud et saturé ; **paillettes** qui scintillent ; sable HD peint en détail.
- **Brume chaude du désert** : les lointains se fondent dans une lumière dorée (profondeur).
- Ton verdict : « c'est mieux, là on voit clairement une différence ». Planche : `qa/gs1-compare.png`.
- Le vrai sable du désert n'était pas dans le kit Codex (le sol du désert est un atlas de petits carreaux) :
  entrée prioritaire ajoutée en tête du kit (`des-sand-hd-v1`, voir `codex/PRIORITE-SABLE.md`). En attendant,
  c'est le sable de la plage de Spargus qui sert de détail peint.

### 15. Désert — l'eau (ton retour : mer, rivière et cascades pas refaites)
- **Mer et rivière du désert** : la nouvelle eau (celle de Spargus, un peu plus turquoise) couvre maintenant
  toute la carte d'eau du désert (mer autour, lac de l'oasis de la zone E, rivière qui traverse le désert) —
  masque de côte généré depuis les tables d'origine (`models-v2/build_ocean_coast_mask_desert.py`, aperçu
  `models-v2/ocean-coast-mask-desert.png`).
- **Grande cascade** (zone D) — *FAUX, voir §31* : ce n'était pas un objet mais la pente du terrain peinte en vert sombre. Cette
  peinture est maintenant rendue comme de l'eau vive : filets blanc-turquoise qui tombent vite, écume au pied.
  Planches `qa/casc10-compare.png`. Scène de test « Désert : grande cascade et rivière » dans le lanceur.

### 16. Ville de Spargus — ton retour : « très peu de différence au sol, aux maisons, aux textures »
- Mesuré : dans la ville, le remaster était même **plus sombre** que l'original (0,87 à 1,0). Deux causes :
  1. ma correction de teinte des textures (faite pour le sable du désert) avait ramené une partie de la ville
     (sol, bas des murs, supports) au gris-vert d'origine alors que Codex l'avait faite en grès chaud ;
  2. aucun éclairage moderne sur les murs et le sol de la ville, seulement l'ombre et l'occlusion (qui assombrissent).
- Corrections : couleurs de Codex rétablies pour toute la ville (sans correction de teinte) ; **nouveau rendu du
  décor « façon Genshin »** : la lumière précalculée du jeu garde sa force mais perd sa teinte orangée (plus de
  « jaune criard »), soleil stylisé (faces au soleil chaudes et lumineuses, faces à l'ombre bleu-violet clair),
  couleurs plus vives, plantes comprises. Suite de cette entrée après contrôle en jeu.
- Codex : 202 nouvelles textures (Haven, port, fermes) contrôlées et intégrées ; 2 refusées (la photo de l'équipe
  de Naughty Dog cachée dans une fenêtre du port, un halo devenu granuleux).
- **Contrôlé en jeu** (4 cadrages, près et loin, `qa/cityD-cmp.png`) : ville nettement plus claire que l'original
  (1,04 à 1,21), grès chaud au lieu du gris-bleu, ombres claires lavande, roches vives, brume de profondeur vue
  de loin. Premier essai trop jaune (« sable jaune citron ») : jaunes et oranges moins poussés, soleil plus blanc.
- Le même rendu s'applique aux roches du désert (plus chaudes, cohérentes avec le sable) : `qa/gs2-3way.png`.
  Corrigé au passage : de fausses taches d'eau turquoise au pied des rochers (ombres bleutées prises pour la
  cascade peinte) — `qa/water-threshold.png`.
- Pour comparer toi-même : le rendu se coupe en test avec `pc-remaster-lighting 263` (256 = rendu Genshin coupé).

### 17. Désert — les lointains et l'air (ton retour : « de loin il redevient moche », « il manque une ambiance aérienne »)
- **Pourquoi le sable redevenait « l'ancien » au loin** : le carreau de sable d'origine (8 m, sans version réduite
  pour la distance) donnait au loin un texel au hasard par pixel. Ce grésillement, c'est exactement l'aspect de
  l'ancien sol. Au loin, le carreau est remplacé par sa couleur moyenne (calculée au chargement).
- **Taches sombres sur le sable au loin** : ce n'étaient ni les ombres du soleil ni les couleurs d'origine
  (vérifié en les coupant une à une). C'était mon éclairage des bosses moyennes du terrain (15 à 40 m), qui
  basculaient d'un coup dans l'ombre. Maintenant, l'ombre franche est réservée aux grandes dunes et aux rides, et
  les bosses moyennes ont un modelé doux. Les ombres à l'ombre sont aussi plus claires et plus fraîches (plus
  d'aspect « sale »).
- **Le sable garde son dessin plus loin** :
  - les grandes ondulations de 47 m restent visibles jusqu'à ~400 m au ras du sol ;
  - des paillettes lointaines, d'un pixel, restent des points même en vue rasante ;
  - un éclat du soleil sur le sable face au soleil ;
  - du sable qui court au ras du sol avec le vent, par bouffées, autour du joueur.
- **L'air du désert** :
  - **ciel dégagé** : moitié moins de nuages au-dessus du désert, azur franc en haut, blanc-bleuté lumineux à
    l'horizon. La bande gris-brun d'origine au-dessus de l'horizon a disparu. La fumée du volcan reste intacte,
    avec une frange grise et non un halo bleu. Tout cela uniquement en plein jour : l'aube et le couchant gardent
    leurs couleurs ;
  - **air chaud** : au ras de l'horizon, les lointains ondulent comme au-dessus du sable brûlant (discret sur une
    image fixe, visible en jeu). Le haut des montagnes et les objets proches restent nets ;
  - **brume** : poussière chaude et lumineuse jusqu'à ~1 km, qui dérive avec le vent. Très loin, elle rejoint le
    blanc-bleuté du bas du ciel, sans bande à l'horizon.
- **Ombres des nuages** : grandes taches douces (plusieurs centaines de mètres), plus légères. Les petites taches
  nettes ressemblaient à des salissures.
- **Corrigé au passage** : au couchant, le sable à l'ombre bleuissait et devenait de l'« eau » par taches (repérage
  de la cascade peinte fait sur la couleur du moment). L'eau est maintenant repérée une fois pour toutes, avec
  l'éclairage de 13 h relevé en jeu. La cascade est intacte de jour, et il n'y a plus d'eau parasite au couchant.
- Contrôlé :
  - 6 cadrages près et loin, jeu d'origine / version testée / maintenant (`qa/desert-air-3way.png`) ;
  - aube, matinée et couchant (`qa/gs-hours.png`, `qa/casc14-dusk.png`) ;
  - cascade (`qa/casc15.png`) ;
  - 60 images/s.

## 07/10 — textures Codex (tout le reste du jeu)

### 18. Intégration des ~1 190 textures arrivées depuis le 26/09
- Préparées (découpe de la répétition, raccords, teinte) : **1 790 textures Codex au total dans le jeu**.
- **Contrôle de chacune** (planches original | nouveau, les plus suspectes d'abord, nouvel outil
  `textures-remaster/review.py`). **107 nouveaux refus**, le jeu garde l'original :
  - lumières, halos et faisceaux (dégradés doux) transformés en objets ou en peinture granuleuse ;
  - surfaces unies couvertes d'un **camouflage** ou d'un motif inventé ;
  - couleurs recolorées d'après le nom (dégradés violets du Hip Hog devenus bleu, rouge, or) ;
  - décors lointains basse définition (gris, teintés par l'éclairage du jeu) peints en couleurs criardes ;
  - textures entièrement transparentes dans le jeu (écrans, œufs, marches invisibles) ;
  - traits lumineux sur fond noir (effet additif) devenus de la roche : le fond se serait affiché.
- **Musée** : ses textures sont celles des personnages exposés (Blady, Flut Flut, le fermier…) : exclues, on ne
  touche jamais aux personnages.
- **Stade de Haven** : beau dessin de Codex, mais pierre et métal gris devenus beige-ocre : couleur d'origine
  rendue à toute la famille (le dessin de Codex reste). Idem pour 3 textures des ruines et de la tour.
- Liste des textures à redemander à Codex, avec la consigne à ajouter :
  `textures-remaster/codex/TEXTURES-A-REFAIRE.md` (52 à refaire ; 89 à laisser telles quelles).
- Niveaux reconstruits : **133 niveaux, aucun échec** (contrôle du nombre de textures remplacées par niveau).
- **Vérifié à l'affichage** au port de Haven : 64 textures HD affichées, aucune manquante ; 60 images/s
  (`qa/zone-port-compare.png`). Au nid des Metal Heads : 22 affichées, aucune manquante (`qa/zone-nest-compare.png`).

### 19. Suite de l'histoire : nouveaux lieux dans le lanceur
- Ordre des missions du jeu (liste des tâches du code) après le volcan : nid des Metal Heads (œufs), temple
  (oracle, épreuves), défense de l'oasis, catacombes, mines, égouts, puis Haven.
- Ajoutés au lanceur : nid (entrée et caverne du fond), salles de l'oracle du temple, catacombes, mines.
- **Nid** : essai de sculpture des parois en strates (comme les falaises du désert) — refusé à l'aperçu :
  les piliers organiques du nid devenaient des « pattes d'insecte » segmentées, sans gain lisible dans la
  pénombre (`qa/nsta-rocks-preview.png`). Le nid garde ses formes ; il bénéficie des textures et de l'éclairage
  moderne (plus clair et plus détaillé que l'original, voir la planche).
- **Haven, essai du rendu « façon Genshin »** (celui de la ville de Spargus) au port : quais un peu plus clairs et
  plus chauds, reste presque identique (`qa/haven-genshin-test.png`) : pas activé, l'effet est trop discret pour
  valoir le changement d'ambiance. Option de test gardée (`pc-remaster-lighting 519`).

## 14/10 — lumières (tes retours : « ce n'est pas le composant qui brille », « clignotements incessants »)

### 20. Intérieurs : éclairage et rayonnement des lampes
- Catacombes, mines, nid, salles du temple, égouts : lumière des lampes plus chaude et plus franche, pénombre
  fraîche ; **les lampes rayonnent** (cœur lumineux, halo qui déborde), halo lissé dans le temps (plus de
  vacillement). Les lumières bleues gardent leur bleu foncé d'origine (halo doux seulement, jamais de blanc).
- **Clignotement des catacombes** : trouvé dans le code du jeu (`comb-mood.gc`) : les lumières pulsaient
  **12 fois par seconde** et le chenillard bleu tournait en 0,4 s. Remplacé par une respiration lente (1 s,
  jamais sous 55 %) et un chenillard de 5 s dont les segments éteints gardent 30 %. Variation mesurée sur les
  lumières bleues : 5,9 → 2,8, et lente. Script : `models-v2/interiors/apply_calm_lights.py`.
- Essai d'un rayonnement en extérieur : refusé (le sable clair du désert et l'armure bleue des gardes
  rayonnaient). Les **lampes des véhicules** (phares `light01` des voitures de Haven, voyants) brillent
  maintenant par elles-mêmes (sans ombre ni éclairage, centre presque blanc).
- **Retour du 14/10 (soir)** : « trop calme, on perd l'ambiance », « couleur bleue dénaturée », « voiture
  éblouissante ». Corrigé :
  - rythme d'origine rendu (pulsation pleine, chenillard qui s'éteint), mais 2,5 pulsations/s au lieu de 12 ;
  - la couleur des vitres bleues était assombrie par l'**occlusion ambiante** (mesuré : 114 au lieu de 152 en
    bleu) : les sources de lumière ne sont plus assombries ; lampe ronde de Codex (granuleuse, bleu plus clair)
    refusée ;
  - vitres `comb-temp-glass` : lumière au fond d'un verre épais (elle glisse quand on bouge), reflet de bord ;
  - halo des lampes et phares des véhicules adoucis (pas d'éblouissement). `qa/vitre-zoom3.png`, `qa/vitres4-cmp.png`.

## 18/11 — catacombes : matériaux recréés (ton retour : « des nouvelles textures, des nouveaux matériaux »)

### 21. Matériaux v2 des catacombes
Ton retour : les réglages sur l'existant (teintes, halos) étaient « moins beaux qu'avant » ; il fallait recréer
les matières. C'est une nouvelle méthode, appliquée à toute l'entrée des catacombes (`comba`), puis arrêt comme
demandé (« arrête-toi dès que tu as fini ces catacombes v2 »).

- **Ce qui est recréé, texture par texture (20 matières)** :
  - la **couleur** en haute définition, redessinée en suivant le dessin de la texture d'origine (plaques,
    persiennes, colliers des tuyaux, alvéoles du sol, grille) : rien n'est étiré ni déplacé ;
  - le **relief** (« carte de normales » : une image qui dit à la lumière dans quel sens penche chaque point,
    ce qui fait ressortir joints, rainures et rivets sans ajouter de polygones) ;
  - la **matière** : rugosité (mat ou poli), métal ou non, creux assombris ;
  - un **grain** et une **patine** posés dans l'espace du monde (ils ne se répètent pas d'une plaque à l'autre).
- **Vraies sources de lumière** : les 206 lampes de la salle (bandes, arches, dômes, plafonniers, disques sous
  les grilles) éclairent maintenant le métal autour d'elles et s'y reflètent. Elles pulsent avec le rythme du
  jeu (celui réglé le 14/10 : forme d'origine, 2,5 pulsations/s). Le métal reflète aussi la salle (plafond chaud,
  lueurs bleues), donc il ne paraît plus plat loin des lampes.
- **Lampes** : ce sont des vitres, la lumière est 7 cm derrière le verre (elle glisse quand on bouge), fines
  nervures visibles de près, reflets discrets sur le verre. Le dessin et la couleur d'origine sont gardés :
  bleu mesuré sur les bandes 37/92/211 à l'origine, 40/85/210 maintenant ; lampe jaune segmentée à centre orangé.
  Le halo d'écran entoure la lampe sans la recouvrir (c'était lui qui rendait les dômes bleus cyan).
- **Auto-validation** (6 passes, planches `qa/m1…m4`, `qa/v2-compare.png`, `qa/catacombes-v2-avant-apres.png`) :
  patine trop tachée, puis lampes ratées (barre blanche sur les dômes, jaune délavé), puis sol trop bleu
  « mouillé », puis dômes cyan, puis vitre pâle sous la grille : corrigés un par un. 60 images/s (16,7 ms,
  pire image 35 ms). Le lieu se charge en 1 à 2 s (fichier du lieu : 7 Mo à l'origine, 78 Mo maintenant).
- **Où ça s'applique** : la famille de matières vaut pour les lieux dont le nom commence par `comb` ou `rail`
  (pas le temple ni les ruines, qui partagent quelques textures). Les autres salles des catacombes utilisent
  les mêmes textures `comb-*` et en profitent donc ; seule l'entrée a été regardée en détail.
- **Limites, dites franchement** :
  - Blender sert ici de moteur de calcul (son Python et ses outils d'image) : les matières sont fabriquées par
    script, pas encore sculptées ni « cuites » (calcul de l'éclairage dans Blender) à partir de modèles ;
  - les textures propres au tunnel des rails (`rail-*`) n'ont pas encore leurs matières v2 (elles gardent
    celles de Codex) ; leurs lampes sont déjà de vraies sources de lumière ;
  - le reste du jeu n'est pas touché par cette méthode.
- **Pour comparer en jeu** : `(pc-remaster-lighting 2055)` coupe les matériaux v2, `(pc-remaster-lighting 7)`
  les remet.
- **Salle de la statue** (`combn`, vérifiée aussi) : à hauteur de Jak, le sol scintillait en bleu pâle le long
  des bandes lumineuses, comme du métal mouillé (`qa/v2n-zoom.png`). Corrigé : en vue rasante, une matière
  rugueuse ne devient plus un miroir et le grain compte moins (`qa/v2n2-grid.png`). Revérifié ensuite sur toutes
  les vues de l'entrée (`qa/v2f-compare.png`).
- **Lanceur** : un lieu de test ajouté, « Catacombes (salle de la statue) ». Le « tunnel des rails » n'a pas pu
  être ajouté : son point de départ ne répond pas (c'est une séquence en véhicule), écran noir dans l'original
  comme dans le remaster.
- Fichiers : `materials-v2/author_comb.py` (fabrique les matières), `materials-v2/mv2lib.py` (outils),
  `materials-v2/lights/build_lights.py` (sources de lumière à partir des lampes du décor),
  `remaster-build/build.py` (pose les matières dans les lieux), moteur : `shaders/materials_v2.glsl`,
  `InteriorLights.h`, `background/PalaceMaterials.h`. Nettoyage : l'ancien rendu des vitres (14/10) est retiré.
- Outil de contrôle : `qa_compare.py` partait parfois avant l'arrivée dans le lieu (première vue sur l'océan de
  Spargus) quand un ancien lanceur écrivait encore dans le journal de lancement : corrigé.

### 22. Démarrage au bon endroit (23/12, ton retour : Jak tombait dans le vide)

- Intro et grande cascade : Jak était posé là où il n'y a pas de sol (ou pas encore chargé). Corrigé ; le lancement cherche
  maintenant le sol et vérifie que Jak tient debout, sinon il annonce un échec.
- Les 24 lieux du lanceur contrôlés un par un. Règles et méthode : `DEMARRAGE-DES-LIEUX.md`.

### 22 bis. Nouvelle lumière, première étape (23/12)

- Image HDR : les lumières plus fortes que le blanc sont gardées, puis adoucies à l'écran. Exposition qui s'adapte
  lentement comme l'œil, halo réservé aux vraies sources. Dégradés du ciel sans bandes.
- Vraie nuit : dehors, les zones sombres prennent la couleur de la lune et les lampes restent chaudes. Avant, les shaders
  prenaient la lune pour le soleil : paillettes et éclairage de midi en pleine nuit.
- Le sable et les murs clairs ne brûlent plus à midi.
- Contrôlé : désert et marché (13 h, 18 h 30, 20 h, 22 h), intro (13 h, 22 h), 60 images/s. Arène vue sans défaut, mais
  la comparaison avant/après de ce jour-là n'était pas valable (interrupteur de test inactif).
- Reste : aube, ciel et nuages, personnages, autres lieux ; bande sombre à l'horizon de l'intro (déjà dans l'original).

### 23. À venir (23/12, tes retours pendant les essais de lumière)

Ordre retenu : lumière (en cours), puis ces chantiers.

1. **Sable vivant** (désert et partout où il y en a). De loin c'est du sable, de près un rocher immobile. But : sentir qu'on
   marche dedans, comme dans le désert de Genshin Impact : traces de pas qui restent puis s'effacent, bourrelets autour
   des pieds, grains soulevés, traces des véhicules, grain visible de près.
2. **Ville de Spargus** : pierre, sol et bâtiments grésillent, paraissent faux, « jouet ». But : supprimer le petit motif
   contrasté répété partout, matières à la bonne échelle, grandes variations (usure, sable au pied des murs), relief vrai.
   Le sol y mélange grès, sable et pierre : les trois sont mal faits et à **refaire entièrement**. Le sable vivant du
   chantier 1 doit aussi fonctionner en ville, pas seulement dans le désert.
3. **Intérieurs ajoutés aux maisons** : l'idée est bonne mais on dirait des figurines. But : bonnes dimensions des
   personnages, des meubles et des pièces, profondeur, lumière chaude crédible.
4. **Formes et structures** : échafaudages de l'arène d'abord, puis le reste de l'arène, puis les autres lieux. Remodeler
   en mieux (logique, propre, beau) sans dénaturer le jeu ; les textures seules ne suffisent pas.

### 24. Sable vivant (23/12)

- Rides basses et douces à la place des lignes de 20 cm « gravées dans la roche ». Grumeaux et grains visibles de près.
- **Empreintes** de Jak : creux et bourrelet, posées au moment où le pied s'arrête, effacées par le vent en 75 s. Grains et
  petit nuage soulevés. Vu dans l'intro, le grand désert et la ville, de jour ; en ville aussi de nuit.
- Paillettes : points d'un pixel au lieu de gros losanges blancs.
- Le jeu déclare une partie du sable du désert « métal » : c'est le shader du sable qui décide où une empreinte se voit.
- Intro : la mer d'origine flottait à l'horizon, au-dessus du sable (la fameuse bande vert sombre). Retirée. Ciel de jour en
  dégradé d'azur, désert prolongé jusqu'à l'horizon.
- Reste : traces des véhicules, empreintes des autres personnages, intro de nuit, cailloux d'origine trop colorés sous les pas.

### 25. Ville de Spargus : sol, murs, dalles, roche rouge (23/12)

- Les textures « HD » du sol et des murs étaient celles de 2004 agrandies (pixels visibles, motif répété). Remplacées par des
  matières calculées en mètres, sans répétition : sable, enduit écaillé sur maçonnerie, dalles usées, grès rouge en strates.
- Fichiers : `sand_city.glsl`, `stone_city.glsl`, liste des textures concernées dans `PalaceMaterials.h` (`city_ground`).
- Charge graphique au marché : 71 % avant, 80 % après (fréquence maximale de la carte).
- Comparaison en jeu : `pc-remaster-lighting 24583` = anciens sable et murs, `7` = nouveaux.
- Reste : métaux et bois de la ville, toits, contrôle de nuit des nouveaux murs, puis intérieurs des maisons.

### 26. Intérieurs des maisons, ombres sans grain (23/12)

- **Échelle** : habitants et meubles agrandis ensemble (+25 % ; pièce d'angle de l'entrée : habitants seuls, +20 %). Les
  ouvertures font 3 m de haut : à l'échelle 1, les habitants avaient l'air de figurines. Modèles et textures intacts.
- **Lumière** (`city_interior.frag`) : la fenêtre éclaire selon l'heure, la lampe à huile éclaire la pièce, les habitants
  portent une ombre. Lampe de la pièce d'angle déplacée à l'écart des têtes (`move_corner_lamp.py`).
- Couple de la pièce étroite du marché : 1,35 m entre les deux personnes.
- **Ombres du soleil** : le tramage orange/bleu des faces rasantes et des bords d'ombre (partout dans le jeu) venait
  d'échantillons tournés au hasard à chaque pixel. Ils sont fixes et suivent l'inclinaison de la face.
- Pierraille du sol en traînées au lieu d'un semis de points ; strates rouges continues d'une face à l'autre.
- Contrôlé : entrée de ville et marché (jour, nuit), désert, arène. Chambres et cuisines pas encore vues de près.

### 27. Échafaudages de l'arène redessinés (23/12)

- Les 14 pièces de `wasstadb` (1 990 exemplaires) sont **remodelées** aux mêmes appuis et encombrements : poteaux équarris
  cerclés de fer, faisceaux liés par des cordages, contreventements boulonnés, toles ondulées en vraie géométrie sur cadre,
  parois en plaques rivetées, piles gainées, plancher en tôle striée, passerelles en madriers. Collisions inchangées.
- Fichiers : `arena-remaster/scaffolds/` (`kit.py` atelier, `pieces.py` dessins, `apply.py` pose, `views.py` aperçu).
  Refaire : `apply.py` (Python de Blender) puis `python remaster-build/build.py wasstadb`.
- Matières neuves : `materials-v2/author_arena.py` (bois, tôle, acier peint, rouille, tôle striée, fer, corde) ; elles
  reçoivent maintenant le soleil et les ombres (`mv2_outdoor`).
- Pont : format compact `add_bin` (1,5 million de triangles en 79 Mo au lieu de plusieurs Go de texte).
- **Carte d'ombre redessinée seulement si nécessaire** (caméra 6 m, soleil 0,1 degré, niveau chargé) au lieu de chaque image.
  Charge graphique : arène 90 -> 57 %, marché 80 -> 61 %. Mesure : `python qa/gpu.py`.
- Seul le niveau de détail 0 (celui du jeu par défaut) est refait. Lances et échelles gardées d'origine.
- Reste dans l'arène : tribunes, trône, trappes, lave, colonnes turquoise mal plaquées au loin.

### 28. Tribunes, trône et lave de l'arène (23/12)

- **Tribunes et trône** (`wasstada`, niveau de détail 0) : mêmes silhouettes et appuis, rhabillés en tôlerie (cornières,
  couvre-joints rivetés, bancs en madriers). `arena-remaster/stands/` (`local.py` puis `apply.py`). Grandes surfaces : matière
  `arn-hull` posée sur 20 m (la tôle de 3 m répétait sa tache de rouille). Plafonds alignés sur leur plus long bord.
- **Lave v2** (`lava_v2.glsl`, cartes de `author_liquids.py`) : croûte en relief au-dessus de la lave liquide, fissures fines ou
  chenaux ouverts selon les zones, respiration de 18 s, pas de scintillement. Ancienne lave : `pc-remaster-lighting` bit 32768.
- Rochers au ras de la lave noircis, éclairés par dessous. Encore un peu roses : à reprendre avec les rochers.
- **Construction de `wasstada` : 3 min 24 -> 8 s.** `build.py` : `first` = rochers et braseros, appliqués une fois et gardés dans
  `bases/` ; `patches` = le reste, retrouvé par position. Un échec affiche son code et sort en erreur (avant : silencieux).
- **À surveiller** : deux constructions lourdes ont échoué puis réussi avec les mêmes fichiers (cause inconnue ; fichiers intacts,
  aucune erreur matérielle dans Windows). La base a été recalculée deux fois : identique à l'octet près.
- Essais : `qa_marche.py --regard x,y` = stick droit (caméra du joueur). `--hour` est ignoré avec `--ouvert`.
- Reste dans l'arène : dessous des plateaux du trône, arches de pierre, plateformes `wasstadc`.
- **Suite : liquides** : eau et cascades du palais, océans, rivière, pluie.

### 29. Eau et chutes du palais (23/12)

- **Bassins** (`water_v2.glsl`, réglages communs `WaterV2.h`) : vagues à cinq échelles, fond qui ondule, clair au bord et bleu
  profond au milieu, filets de lumière au fond, reflets affinés des rochers et des feux, écume en dentelle au pied des chutes.
  Ancienne eau : `pc-remaster-lighting` bit 65536.
- **Piège** : les bassins sont dessinés par `merc2.frag` (objets animés), pas par `tfrag3.frag`. Une eau modifiée doit être
  branchée dans les trois programmes (`tfrag3`, `merc2`, `generic`) ; toujours comparer avec l'ancien bit avant de conclure.
- **Quatre grandes chutes** (`fountain.vert/.frag`) : vitesse de chute réaliste (2,2 s), nappe claire en haut, filets blancs en bas.
- Vérifié jour et nuit au départ « palace ». Pas revus de près : petites cascades entre les pierres, vue sous l'eau.
- Suite : mer (large trop lisse, reflets de nuit découpés, ligne d'horizon dure), rivière, grande cascade, pluie.

### 30. Mer refaite, Jak porte par les vagues (23/12)

- **Vagues** (`modern_ocean_surface.vert/.frag`) : directions croisées (avant : toutes presque parallèles, d'où les longues
  bandes), clapot de vent à quatre échelles, crêtes traversées par la lumière, reflet rugueux au large (pas de scintillement).
- **Écume** en dentelle, bord de plage irrégulier. **Nuit** : bleu profond et traînée de lune ; les plaques pâles et la ligne
  blanche à l'horizon venaient d'un ciel de secours toujours en plein jour.
- **Jak flotte sur la vague affichée** : `OceanWave.h` recalcule la même houle côté processeur, `get-height` la lui donne
  (`liquids-v3/apply_ocean_ride.py`). Contrôle `qa/ocean_ride.py` : 2,00 m d'enfoncement constant, calme et orage.
  **Toute modification de la houle dans les shaders doit être reportée dans `OceanWave.h`.**
- **Haven** : reflets ouverts, bleu gardé ; vue de haut, l'eau reste assez unie (à reprendre).

**À surveiller, mémoire du PC** : le 23/12, `wascitya.fr3` puis `wasstada.fr3` ont été lus abîmés (un plantage au
démarrage, « ZSTD error ») alors que le disque était intact quelques minutes après. RAM suspecte, non prouvée : un test de
48 Go n'a rien trouvé. `lecture_sure.py` (utilisé par `launch.py`) relit le disque, revérifie et note tout nouvel incident
dans `qa/memoire-log.txt`.

### 31. Grande cascade du désert et montagnes (23/12)

- **Erreur corrigée** (elle datait du §15) : les pentes « peintes en bleu-vert » du terrain ne sont pas de l'eau. C'est la
  **montagne** (15 % du terrain du désert, presque toutes les pentes raides). Tout le flanc était transformé en eau, d'où une eau
  « qui part dans tous les sens » et sans source (retour de l'utilisateur).
- La **vraie cascade** est un maillage de la zone D (`desertd`, matière `des-waterfall-dest`), dessiné par `tfrag3.frag`
  (`shadeWaterfall`). Le lieu de test ne chargeait pas cette zone : il part maintenant de `desert-db-start`.
- Montagnes : roche HD des falaises voisines en trois plans du monde, bancs de grès, mousse (`terrainRock` dans `hfrag.frag`).
- Cascade : eau blanche et bleutée, bords effilochés (`fluid_edge`), écume et embruns aux deux vrais pieds de chute
  (`plungeAmount`, `modern_ocean_surface.frag`), arc-en-ciel trois fois plus discret (`liquids-v3/apply_desert_falls.py`).
- Vu de jour et de nuit, 0 erreur de shader ; zones A, G et H vues sans eau parasite. **Pas encore vue** : la cascade du temple
  (gorge extérieure de `templex`), qui utilise le même dessin.
- Leçon : avant de réinterpréter une couleur du jeu, regarder l'original au même endroit, avec les bonnes zones chargées.
- Ligne blanche à l'horizon de la mer : corrigée, voir §33.

### 32. Pluie et flaques (23/12)

- Gouttes plus longues, plus épaisses, tête brillante ; visibles la nuit (avant : presque invisibles, plus sombres que le décor).
- Flaques : sable saturé d'eau autour, bord progressif, sol visible au travers, jamais noires la nuit ; impacts sur tout le sol mouillé.
- Reste à voir pour les liquides : cascades du temple et des grottes, petites cascades du palais de près, vue sous l'eau,
  eau de Haven vue de haut.

### 33. Mer autour du temple, horizon, pierre près des feux (23/12)

- La nouvelle mer s'affiche aussi autour de l'île du temple (`templex`, `ModernOcean.h`).
- L'ancienne mer lointaine n'est plus dessinée sous la nouvelle (`OceanMidAndFar.cpp`) : elle dépassait au-dessus de l'horizon
  et coupait la montagne du volcan en deux.
- Brume au loin : moyenne large du ciel au lieu d'une seule direction, qui recopiait chaque nuage en colonne.
- Ligne bleu pâle à l'horizon de Spargus : c'était le voile de brume (`modern_weather_fog.frag`) posé par-dessus la mer.
- Nageur : plus d'écume de crête ni de voile laiteux sur le corps immergé de Jak.
- Lieux fermés : la pierre près des feux n'est plus brûlée (`tfrag3.frag`). Nouveau lieu du lanceur : « Temple : corniche et cascade ».
- Vu : plage (jour, soir, nuit), nage, temple ; port de Haven avant la retouche du voile. 0 erreur de shader.
- **Reste** : mer sous l'orage à revoir ; cascade du temple toujours pas vue en jeu.

### 34. Eau vue de loin et de haut, port d'Abriville, lumière du planeur (23/12)

- Retour de l'utilisateur : « vue de très haut ou de très loin, on dirait de l'eau de l'époque, il n'y a pas de lumière dessus » ;
  à Abriville, « on dirait encore l'ancienne eau ».
- Cause : les vaguelettes plus petites qu'un pixel étaient effacées sans remplacer la lumière qu'elles renvoient.
- `modern_ocean_surface.frag` : miroitement du soleil et de la lune selon la rugosité moyenne (Cox et Munk, `oceanRoughGlint`),
  éclats groupés et lents (`oceanSparkle`), houle visible de haut (`oceanMacroSlope`), risées (`oceanGusts`), quelques moutons.
- L'étoile du jour (astre violet) se reflète dans l'eau, jour et nuit (`ocean_star`).
- Abriville = bassin abrité : miroir plus lisse, reflets des quais, tours et projecteurs jusqu'à 600 m, eau plus sombre.
- Brume du large calculée dans le vertex shader (plus de rideaux) ; bas du ciel fondu dans l'horizon ; trous noirs au loin comblés.
- **Lumière qui s'éteignait en planeur** : défaut du jeu d'origine. `templex-mood.gc` posait au-dessus de la mer la brume sombre de
  l'intérieur du temple. `liquids-v3/apply_glider_light.py` garde la lumière du désert en vol (TEMX.DGO).
- **Lumière étrange au lancement** : l'heure choisie est posée avant l'arrivée (`launch.py`), et l'exposition n'est plus déréglée
  par l'écran noir de chargement (`modern_tone.frag`).
- Pierre éclairée par un feu : arrondie aussi dans la passe de lumière des flammes (`modern_fire_light.frag`).

### 35. Orage cohérent et rochers de lave (23/12)

- **Orage** : cailloux, plantes, palmiers et personnages restaient en plein soleil. Ils sont maintenant mouillés donc plus sombres
  (`weather_wet` dans `shrub`, `tie_wind`, `merc2`), et toute la scène baisse avec le ciel (`wx_gloom`, `modern_weather_fog.frag`) ;
  flammes et lampes percent la grisaille. Vérifié à la plage, 14 h.
- **Rochers posés sur la lave de l'arène** : pierre rose lisse remplacée par du basalte poreux, pied rougi et fissures
  incandescentes (`lava_rock.glsl`, dans `shrub` et `tfrag3`). Vérifié à 14 h.
- **Arches et ossature des tribunes** : fer martelé étiré remplacé par `arn-girder` (acier noirci, vert-de-gris, plaques
  rivetées). `author_arena.py girder` ne refait que la matière demandée (secondes au lieu de 83 s).
- **Roche rouge de la ville** (`strata`, `stone_city.glsl`) : les couches d'un mètre arrondies faisaient des « boudins ».
  Remplacées par des bancs de grès de 15 à 70 cm, cassés, plus ou moins en retrait, couleurs moins vives. Vu entrée et marché.
- **Rectangles clairs autour des pointes et des impacts** (murs de la ville) : les taches passent par le programme des plantes,
  que l'ombrage de contact épargne (bit 0x80 du stencil). `is_decal` (`PalaceMaterials.h`) les en exclut.

### 36. Sol de Spargus refait en entier (23/12)

- Retour de l'utilisateur : sol « catastrophique, travail à moitié fait » (sable différent d'une zone à l'autre, pierres bizarres,
  détail irrégulier). Je l'avais jugé sur des images réduites. **Toujours juger le sol en taille réelle.**
- **Carte de hauteur du sable** (`GroundMap.h`, `GroundState.h`, unité de texture 19) : le sable vu d'en haut, 144 m autour de la
  caméra. Elle dit à chaque pierre et à chaque mur où se trouve le sable voisin.
- `ground_city.glsl` : sable accumulé au pied des murs et des dalles (`sandCover`), bords de terrasse effrités
  (`terraceEdge`), teinte de lumière commune (`groundLight`) : plus de plaques jaunes, brunes ou roses.
- `sand_city.glsl` : un seul sable partout, relief net à toutes les distances, gravillons ; rides de vent aux endroits calmes.
- `stone_city.glsl` : dalles en pierre piquetée, fissurée et ensablée. `shrub.frag` (`cityPebble`) : cailloux en grès.
- **Métaux et bois de la ville** (`cityMetal`, `cityWood`) : peinture usée et rouille au lieu de l'aspect plastique.
- Hasard précalculé (`noise_map`, unité 18). Marché, 11 h : carte graphique à 85 % contre 74 % avec l'ancien sol.
- Piège : ne jamais projeter avec une direction qui varie par pixel (coordonnées de centaines de mètres : grésillement).
- Piège : une capture ratée laissait l'ancienne image en place. `qa/sol.sh` efface les siennes avant de commencer.

### 37. Murs de Spargus refaits, grésillement de près supprimé (23/12)

- **Maçonnerie** : joints noirs et profonds (effet « gaufre ») remplacés par du mortier de terre presque à fleur, tombé par endroits ;
  pierres de longueurs inégales (`masonry`, `stone_city.glsl`).
- **Enduit** : deux couches, sous-couche brune puis chaux. Il tombe par grandes plaques groupées et non par miettes ;
  fissures fines, badigeons successifs (`plasterMask`, `stonePlane`).
- **Grésillement des surfaces proches, dans tous les lieux** : l'orientation des surfaces était calculée avec des positions de
  plusieurs centaines de mètres, trop peu précises de près. Elle l'est maintenant par rapport à la caméra (`eye_rel`, `tfrag3.vert`).
- Vérifié au marché, 11 h et 22 h, en taille réelle.
- **Plage** : la bande de sable jaune étirée (`wascity-beach-wet-01/02`) devient le même sable, humide vers l'eau (matière 3).
- **Grès** : lits et cassures interrompus, sans liseré clair ; plus de sable coupé en ligne droite sous les surplombs.
- Vérifié à la plage, 14 h et 22 h. Piège : pas de recherche dans tout le dossier du projet (plusieurs minutes).
- **Gravats jaunes au pied des murs** : morceaux d'enduit dessinés par le programme des plantes ; recréés (`cityPebble`, matière 10).
- Pointes peintes, marches rouges, cheminées, gaine d'ascenseur, sas : passés en métal peint usé.
- Carte graphique au marché, face aux murs : 80 à 96 % avant allègement, 79 % après, image inchangée (`groundNear`). Entrée : 49 %.
- Vérifié marché 11 h et entrée 15 h. Reste à Spargus : traces des véhicules et des habitants dans le sable, portes d'ascenseur.

### 38. Porte du garage et cailloux du désert, premier essai (24/12)

- **Taches « camouflage » des métaux** : créées par l'agrandissement des textures de 2004. `cityMetal` n'en garde que le dessin, lissé.
- **Cailloux du désert** (`des-shrub-pebbles`, `des-rock-shrub-01`) : grès doré des montagnes au lieu de gris-bleu et jaune vif (matière 8).
- Vu à la porte, 14 h, sans erreur de shader. **À reprendre** : bordures du rail trop lisses, bandes jaune vif du rail,
  sol jaunâtre à pierres plates devant la porte, ponton du port d'Abriville (mêmes taches).

### Demande de Gjelal (24/12) : tout refaire comme Spargus, sans oublier un détail

Même méthode que pour la ville : vraies matières recréées, jugées en taille réelle, de près, de loin, de jour et de nuit.

- [x] Désert : sable et raccords, dessus de falaises, plage, boue
- [x] Désert : montagnes et rochers (toutes les zones), rochers bas et cailloux
- [x] Désert : végétation (herbes, cactus, palmiers, pins, buissons, roseaux)
- [x] Désert : constructions (corral, ponts, ruines, temple, totems, métaux, maison des maraudeurs)
- [x] Spargus : végétation et feuillages (palmiers, cactus, arbustes, fleurs) ; reste le palais
- [ ] TOUTE la végétation, partout : herbe, fleurs, cactus, arbres, et les petites plantes ou fleurs accrochées aux maisons
- [x] Garage du désert : murs, sol, porte, rail, objets
- [x] Garage du désert : véhicules (tous)
- [x] Ciel : petits nuages flous du beau temps

### 39. Désert : sable d'un seul tenant et montagnes en grès (24/12)

- **Sol verdâtre devant la porte** : `des-beach-01`, remplacé par le vrai sable (matière 4), qui prend peu à peu le ton des dunes.
- **Montagnes, falaises, dalles** : textures répétées remplacées par `rock_desert.glsl` (matière 5), des bancs de grès de trois
  tailles, vernis sombre, dessus ensablés. **Sable au pied des rochers** partout, d'après la carte des dunes (`desert_height`).
- **Porte** : tôles rivetées, plus de bandes jaune vif (`metalPlates`, `cityMetal`).
- Piège : l'unité de texture 20 sert déjà aux empreintes ; `desert_height` est sur la 17. Un doublon fait de grandes ombres noires.
- Vérifié à la porte, 14 h. Carte graphique : 56 à 67 %. Reste : cailloux en pyramide, herbe trop jaune, nuages.

### 40. Véhicules, vraies ombres et appartements à la bonne taille (25/12)

- **Véhicules** (`vehicle.glsl`, `MercSmooth.h`) : tôle peinte écaillée, chrome, caoutchouc, os ; roues et tubes arrondis au
  chargement. Les 8 voitures vues dans le désert à 14 h (`qa_voitures.py`), sans erreur. Nouveaux lieux du lanceur « Désert au volant ».
- **Ombres vraies** de Jak, des passants, des véhicules et des objets sur le décor (`DynShadows.h`).
- **Cailloux du désert** (`ShrubSmooth.h`) : pyramides d'origine retaillées en éclats de grès, au même endroit.
- **Garage** : 111 touffes rousses refaites brin par brin (`author_grass.py`, variables HERBE / BRIN).
- **Appartements habités, version 3** (`interiors/homes-v3/`). Les passants mesurent 3 m dans le jeu ; mes habitants n'en faisaient
  que 2,4, d'où l'effet « jouet » que Gjelal signalait. Pièces, meubles et habitants sont à la taille des passants. Vraie fenêtre
  (châssis, claustra, volets, rideau), appui à hauteur de taille, habitants près de l'ouverture, pose accoudée nouvelle (modèles et
  textures intacts). Lumière du jour et de la lampe calculée par rayons, matières dans `city_interior.frag`.
  L'appartement d'angle garde son couple. Un terrain ou un mur d'origine qui traversait une pièce y est masqué (`room_clip.glsl`).
- Outil : `python qa_fenetres.py <nom> [filtre] --lieu city|market [--hour 22]` photographie toutes les fenêtres.
- Vérifié : 12 fenêtres de jour, 5 de nuit, 0 erreur de shader. Carte graphique : 40 % au garage.
  Pas encore vu : marché de nuit, scènes cinématiques avec les nouvelles ombres.

### 41. Végétation et cailloux de Spargus, mémoire vive défectueuse (25/12)

- **Végétation** (`city-remaster/environment/plants-v3/`) : 1 551 touffes d'herbe brin par brin avec épis, cactus ronds à côtes,
  épines et fleurs, grand cactus mobile (écailles, épines, pétales, `cactusSurface` dans `vehicle.glsl`). Vus de jour et de nuit.
- **Cailloux** (`stones-v3/author.py`, 2 832 pierres ; `ShrubSmooth.h` pour les petits) : coins de pyramide retaillés en grès érodé.
  La nuit, ils avaient une lumière presque nulle (noirs sur sable clair) : plancher dans `cityPebble`.
- **Sable vu de très près** : les grains devenaient des taches de camouflage ; détail plus fin ajouté (`sand_city.glsl`).
- **Mer** : carte graphique de 80 à 54 % au marché. L'eau cachée derrière les maisons était calculée pour rien (le shader écrit
  sa profondeur) ; rejet manuel ajouté. Mesure par étape : variable `REMASTER_GPU=1`, lignes « GPU » de `remaster-runtime.log`.
- **Plantages au lancement** : mon erreur (tableau lu hors limites dans `PalaceMaterials.h`), corrigée. Boîte noire ajoutée :
  `remaster-crash.log`, à lire avec `python qa_plantage.py`.
- **Mémoire vive défectueuse sur le PC de Gjelal** : un bit reste collé à 1 (`test_memoire.py`, 5 passes sur 5). C'est la cause très
  probable des échecs au hasard de `palace_mesh_bridge`. `garde_memoire.py` trouve la page abîmée et la garde occupée tant qu'il
  tourne : **à relancer après chaque démarrage du PC, avant toute construction**, et vérifier `PROTEGE` dans `qa/garde-memoire.txt`.
  Avec lui : trois constructions identiques sur trois. Vraie réparation : trouver et remplacer la barrette.
- Construction (`remaster-build/build.py`) : géométrie gardée en cache, textures à part, deux niveaux à la fois.

### 42. Désert : constructions, feux, argile et roseaux (25/12)

- **Constructions** : ruines (enduit bleu passé et chaux dorée tombant sur la brique), temple et totems (pierres de taille,
  1,7 et 2,9 fois les moellons de la ville), grottes, ponts et camp des maraudeurs (planches de 72 cm avec clous et jours),
  tôles et torches (métal peint rouillé). Tout est calculé dans le monde, sans image répétée. Table : `PalaceMaterials.h`.
- **Feux** : 363 feux fixes (désert, temple) dessinaient l'image « explosion-nebula » avec un halo qui naissait et mourait
  toutes les 0,2 s (éblouissant et clignotant). Remplacés par ModernFire : table `WorldFireSources.inc`, faite par
  `fire-v1/world_fires.py` ; rayons mesurés sur les vasques. Un feu ne brûle que si le jeu dessine encore le sien. De jour la
  flamme masque le fond (avant : blanche sur le sable) ; dans les grottes et le temple elle éclaire comme la nuit.
  Reste à faire : feux de Haven (barils, décombres), qui n'ont pas la même forme.
- **Argile sèche** (matière 6) à la place des flaques orange « camouflage » de la zone B.
- **Végétation** : palmiers éventail, roseaux à massettes, pieds des troncs enterrés. **Pierres rouges** de la zone B refaites.
- **Sable** : ombre neutre (l'ancienne, rose, faisait des bandes mauves) ; fin liseré noir des rives supprimé (mer et rivières).
- Nouveau lieu du lanceur : **zone F (camp des maraudeurs)**. Charge mesurée à la rivière (zone D) : 7,2 ms par image.
- Plantage : la version **originale** (exécutable officiel v0.3.6) quitte en c0000005 quand on pilote la caméra libre en zone H,
  2 fois sur 2. Un plantage du **remaster** a été noté à 02:44, avant le garde-mémoire ; cause non lue (moteur recompilé depuis).
- Vu en passant, à reprendre : palais, voile clair vertical à bord net à droite du trône ; murs « camouflage » du temple.

### 43. Tous les autres niveaux : matières du monde, feux et textures fidèles (25/12)

- **Matières du monde** (`rock_world.glsl`, matière 7, 16 variantes) : nid, temple, volcan, mines, égouts, Haven, ruines, ville des
  Metal Heads, tour, forêt, usine, noyau des Précurseurs. Environ 1 230 textures classées par `materials-v3/classer.py` (roche,
  pierre taillée, béton, métal peint, rouillé ou propre, bois, organique...). Laissées exprès : lumières, écrans, lave, verre, végétation.
- **Lieux du lanceur** : une quarantaine de nouveaux lieux (`lieux_suite.py`), des mines au noyau des Précurseurs.
- **Lumière des feux** plus douce : plus de rectangles orange saturés autour des torches.
- **Feux de Haven** : barils (mèches de 1,8 m) et décombres (trois petits foyers par tas) avec les flammes modernes.
- **Textures fidèles** : les images Codex avaient changé des murs discrets en camouflage (`city-slumwall-01`) et les teintes de Haven.
  Hors Spargus et désert, `textures-remaster/prepare.py` (`faithful`) garde maintenant les couleurs et les formes du jeu
  d'origine, et n'ajoute de Codex que les détails plus fins que les pixels d'origine. 1 162 textures refaites.
- **Plantage de l'original** : `forestb-start` quitte en 0xc0000094 aussi dans la version d'origine (il faut passer par foresta).
- À reprendre : petit triangle blanc au départ du volcan, éboulis des ruines très bosselés, vues lointaines de Haven, lampes et vitres.
- **Feuillages hors du désert** (`plants-v4/textures.py`) : 38 images redessinées feuille par feuille (érables, fougères, herbes, mousses,
  lianes), même silhouette et mêmes couleurs que l'original. Contrôlé en jeu : forêt, volcan, nouveau quartier de Haven.
- **Objets à reflets** : ils utilisent maintenant le même shader que le reste du décor (`etie_base` = `tfrag3.frag`), donc nouvelles
  matières, ombres du soleil et pluie.
- **Pluie sous un toit** : il pleuvait dans l'usine et dans la tour des Metal Heads. Lieux couverts ajoutés dans `ModernWeather.h`. Pour
  tester : `REMASTER_WEATHER_START=pluie` (noms français, un nom inconnu est ignoré sans message). La mine C est à ciel ouvert.
- **Registre des variantes** : verrou dans `sync_variant.py`. L'installation du moteur et la construction des niveaux, lancées ensemble,
  effaçaient les empreintes l'une de l'autre et le lanceur refusait de démarrer.
- **Herbes en vrais brins** (`plants-v4/herbes.py`) : les herbes en grands polygones plats sont remplacées par des touffes de brins dans
  8 niveaux (bidonville, fermes, nouveau quartier, ville des Metal Heads, mine C). Contrôlé au bidonville, à la mine C et à la ferme.
- **Lieux « ferme »** : le jeu n'a pas de point de reprise aux champs. `lieux_suite.py` (`_ferme`) détourne celui du port le temps de la session.
- **Bord de l'eau** : fin pointillé blanc le long des berges supprimé. Cause : la taille d'un pixel était mesurée après un `discard`,
  donc nulle sur les bords. Règle : dans un shader, faire tous les `dFdx`/`dFdy` avant le premier `discard`.

## 44. Textures nettoyées, trous du volcan, eau du monde (25/12/2026, arrêt demandé en cours de route)

- **Fait, 126 niveaux reconstruits** : textures sans grain « écailles »/hachures (`textures-remaster/prepare.py`, `monde-2`), sol du volcan reclassé
  (`materials-v3/classer.py`), doublure derrière les roches sculptées (volcanox, volcanoa, templex). **Pas encore revu en jeu** (templea, volcano).
- **Eau du monde** (`water_world.glsl`, `fluid_kind` 4 = eau, 5 = rubans d'écume) : Haven, forêt, égouts, ruines, temple, petites cascades du palais.
  Liste des eaux : `python materials-v3/inventaire_eaux.py <dossier temporaire>` → `qa/eaux.txt`.
- **Moteur** : `MAX_LEVEL` des textures animées était bloqué à 1 (pas de vraie moyenne, grésillement au loin) ; pentes lissées par sommet pour l'eau
  (`PalaceRockNormals.h`) ; vraie transparence entre couches empilées.
- **Regardé** : égouts sewc (bon), petites cascades du palais (vue avant les derniers réglages). **À reprendre** : fontaines de Haven encore trop
  blanches et bassin trop laiteux ; triangles visibles en haut des chutes (sewm). **Jamais regardé** : forêt, ruines, temple, goo de mhcity, nuit.
- Correctif moteur : 0083. Les doublures de roche (`*-rocks-doublure.json`) restent locales (géométrie du jeu) : `remodel_rocks.py … -- config.json doublure` les refait.

## 45. Nouveau critère : « un jeu d'aujourd'hui » (26/12/2026)

- Retour de l'utilisateur : fontaines et cascades validées à tort. **On ne valide plus « mieux que l'original », mais « digne d'un jeu récent »** (repère : Genshin Impact).
- **Revue générale à faire** après les fontaines et les cascades, région par région et dans l'ordre de l'histoire : sols, pierres, murs, plantes, eaux. Tout ce qui échoue est refait.
- Échecs déjà vus à Haven : fleurs jaunes en cônes, pelouse peinte à plat, buissons en boules, grain brouillé des murs.
- Le critère vaut pour **tout le jeu**, même ce qui n'est pas cité : arbres, cactus, buissons, balcons, immeubles, mobilier, petits objets (personnages exclus).

## 46. Fontaines, jardins de Haven et toutes les cascades refaits (26/12/2026)

- **Fontaines de Haven** (`CityFountains.h`, `city_fountain.*`, pierre : `fontaines/pierre.py`) : vraie nappe qui déborde, jet, écume, gouttes, brume ;
  vasques en pierre remodelées. Vues de jour et de nuit (nouveaub, nouveauc). Copie de la cinématique (slumbset) pas encore regardée.
- **Jardins de Haven** (`jardins/jardins.py`) : pelouse en vrais brins, fleurs avec pétales, massifs. Le vent passe en rafales et chaque brin est
  ombré du pied à la pointe (`shrub.vert/.frag`), partout dans le jeu. **À regarder** : même herbe à Spargus et dans le désert ; Jak qui écarte l'herbe hors de Spargus.
- **Cascades de tout le jeu** (`WorldFalls.h`, `world_run.*` = eau qui tombe, `world_fall.*` = pied) : les rubans plats d'origine sont cachés sur les pentes et
  remplacés par des coulées calculées à partir de la géométrie du jeu (une fois par niveau), déchirées sur les bords, avec relief. Au pied : écume, gouttes, brume.
  Les anciennes particules blanches y sont cachées, sauf à moins de 5 m de Jak (ses propres éclaboussures) ; l'arc-en-ciel natif est caché la nuit.
  Le journal du jeu donne les coordonnées des plus hautes chutes (« pied (x, y, z) chute … »), pratique pour placer une vue.
- **Regardé** : cascade du désert (jour, nuit), forêt (jour), égouts sewc et sewj, palais, templea (en partie). **Pas regardé** : foretb, les autres égouts, vue du hangar, forêt la nuit.
- **Bug du moteur corrigé** : `interp_time_of_day` oubliait les 3 dernières couleurs de chaque palette ; des objets ajoutés sortaient noirs.
- Vu au passage, pour la revue générale : bords de roche en dents de scie près de la cascade du désert.
- Correctif moteur : 0084.

## 47. Sable refait, ciel de l'intro (26/12/2026)

- **Nouvelle matière de sable** (`sable/matiere.py` → `data/custom_assets/jak3/sable/matiere.rgba`) : rides de vent simulées, sable tassé, grandes vagues
  (3 couches). Lue par `sand_matter.glsl` dans le désert (`hfrag.frag`), la ville et la plage (`sand_city.glsl`). Le fichier se régénère avec le script, il n'est pas sur GitHub.
- **Désert** : rides, vagues de 19 m et dunes de 260 m ; versants raides sans étirement ; plus de taches brunes (l'éclairage ne bascule plus dans l'ombre sur un détail) ;
  la nuit, les rides se lisent sous la lune et le sable est accordé aux rochers.
- **Intro** : horizon noyé dans la brume, plus de trait noir pointillé ; nuages éclairés par le ciel bleu.
- **Coût** : 0,7 ms par image pour tout le sable du désert (les roches : 6,7 ms, prochain chantier).
- **Regardé** : intro 14 h, desd 15 h, porte de Spargus 15 h, desb 22 h, plage 16 h. Pas regardé : les autres zones du désert avec ce sable.
- Correctif moteur : 0085.

## 48. Roches, murs, tôles et cailloux : vraies matières (26/12/2026)

- **Le défaut** : roches et murs étaient calculés par des formules ; cela donnait des briques dessinées, des taches « camouflage », des blocs lisses.
- **La méthode** (`roche/matiere.py` → `data/custom_assets/jak3/roche/matiere.rgba`, non publié, se régénère) : les images photoréalistes déjà générées pour Spargus
  (`city-remaster/environment/masters`) deviennent huit matières : falaise, roche massive, dalle, enduit écaillé, moellons, grès en bancs, métal usé, terre.
  Raccords sans couture, lumière peinte retirée, relief et creux retrouvés. `rock_matter.glsl` les pose en mètres dans le monde, à deux tailles, sans répétition visible.
- **Appliqué à** : falaises et montagnes du désert, côte, murets, murs et dalles de Spargus, ruines, totems, tôles, tous les cailloux (`stone_city.glsl`, `rock_desert.glsl`, `shrub.frag`).
- **Coût** : l'image passe de 12-13 ms à 8 ms devant la porte de Spargus ou au bord de l'eau (lecture d'image au lieu de calculs).
- **Installation** : un fichier de données nouveau doit être dans `data/` AVANT l'installateur, sinon l'exécutable n'est pas copié.
- **Regardé** : Spargus 14 h et 22 h, marché 11 h, côte 15 h, desb 15 h et 23 h. **À refaire, vu au passage** : palmiers du marché (7 palmes, vert fluo).
- Correctif moteur : 0086.

## 49. Palais de Spargus : salle du trône entièrement refaite (26/12/2026)

- **Pourquoi** : « tout est à refaire » (travail de ChatGPT). Le niveau repart de la géométrie du jeu, puis tout est remodelé en mieux.
- **Formes** (`palais/remodeler.py`, Blender, ~6 min) : arêtes biseautées partout (tôles, colonnes, arcs, marches, plafond), rochers sculptés, chaînes à vrais
  maillons, braseros sur pied (cannelures, pattes de lion), vasques murales et suspendues, trône à couronne solaire, statue lissée, jarres et pots tournés.
- **Plantes** : palmiers éventail, fougères, grandes feuilles et lianes modelés feuille par feuille ; la lumière traverse les feuilles.
- **Matières et lumière** (`palace_room.glsl`) : 12 matières vraies, 10 motifs sculptés et dorés (`palais/motifs.py`), vitrail au plomb, braises ;
  les 24 feux et les deux verrières éclairent réellement la salle, jour et nuit.
- **Feu** (`feu/simuler.py`, `feu/atlas.py`) : vraie simulation de combustion dans Blender, rejouée en boucle dans tout le jeu. Au palais il est dessiné avant l'eau : on le voit à travers les jets.
- **Eau** : les quatre jets utilisent les coulées des cascades (`WorldFalls.h`, `palace_jets`) ; plus de tirets blancs au bord des bassins.
- **Objets** : roue, ascenseur et jarres accordés à la pénombre ; **orbes précurseurs** en bronze doré gravé, partout dans le jeu.
- **Coût** : 11 ms par image (90 images/s). Leçon : un tableau de constantes lu en boucle dans un shader coûtait 20 ms ; le passer en paramètre (`room_fires`).
  La profondeur est dessinée d'abord (`depth_only`), avec le même réglage de vent que la vraie passe (sinon les feuilles sont trouées).
- **Données** : `palais/geo/` contient la géométrie du jeu, jamais sur GitHub.
- **Regardé** : 14 h et 23 h, neuf points de vue. Nouveau feu regardé aussi à l'arène (21 h) et au temple (puits, 14 h). **Pas encore regardé** : nouveau feu au désert et à Haven.
- **Orbes** : œuf gravé (volutes, joncs, godrons), calculé dans `vehicle.glsl` (`orbRelief`) ; le halo rouge du jeu, qui en faisait une bulle, est devenu une lueur dorée discrète.
- **Gouffres des chutes** : le jeu y posait un plan noir ; c'est une eau sombre qui remue (`palaceAbyss`).
- Correctifs moteur : 0087, 0088.

## 50. Revue générale, Spargus : métal qui grésillait, taches de la nuit (26/12/2026)

- **Métal de la ville** (volets, portes, poutres, tôles) : points blancs et noirs de loin. `cityMetal` lisait la matière sans la taille du pixel
  (`rm_dx`, `rm_dy` non donnés). **Règle** : toujours les donner avant `rmTile`.
- **Nuit, partout** (`modern_tone.frag`) : le passage du clair de lune à la lumière chaude avait un seuil net, chaque caillou basculait du bleu à l'orange. Il est progressif et jugé sur une zone plus large.
- **Lumière des feux** (`modern_fire_light.frag`) : elle respire doucement (±8 %) au lieu de vaciller vite (±24 %).
- **Dalles au sol** : flancs moins étirés. **Regardé** : ville 14 h et 21 h, arène 21 h. Reste : fumées sombres devant la falaise, bords des dalles.
- Correctifs moteur : 0089, 0090.

## 51. Marché de Spargus : palmiers et fumées des cheminées (26/12/2026)

- **Palmiers** (`plants-v4/palmiers.py`) : 27 palmes par arbre au lieu de 7, chacune avec 80 folioles pliées, et une jupe de palmes sèches. Le vent du jeu les anime toujours (exemplaires `tie_wind` conservés, doublons retirés). `build.py` transmet maintenant l'empreinte du fichier de départ, exigée pour les plantes au vent.
- **Fumées** : les taches bleu-noir devant la falaise étaient la fumée des cheminées (`topglow`, teinte bleue). C'est une fumée grise et douce, plus sombre la nuit (`sprite3_3d.frag`, `chimney_smoke`).
- **Outils** : `REMASTER_SPRITES=1` liste les petites images du jeu (particules) à l'écran ; `installer_moteur.py` prévient quand un shader modifié n'est pas inscrit (il restait alors l'ancien en jeu, sans message).
- **Regardé** : marché 11 h et 21 h. Coût : 6,5 ms par image. Reste : rochers en planches à arêtes vives, étals.
- Correctif moteur : 0091.

## 52. Spargus : terrasses, dalles, rivage et murs (26/12/2026)

- **Terrasses rocheuses** (`rochers/terrasses.py`, ville et marché) : c'étaient des boîtes à arêtes vives. Roche en bancs, arêtes usées, et le sable s'arrête
  de façon irrégulière au bord. Le dessus bouge de quelques centimètres seulement : les collisions du jeu restent justes.
- **Marches de terrain** : une roche en relief est posée devant les bandes plates, sa crête déborde sur le sable. **Rivage** : blocs de transition et grande corne sculptés ; ils restent fixes là où ils touchent la falaise déjà sculptée.
- **Dalles du chemin** : pierres bombées et usées au lieu de carrés tranchants. (Les petites pierres du sol étaient déjà bonnes : laissées.)
- **Murs** (`stone_city.glsl`) : l'écaillage était partout pareil, donc fatigant. Grandes zones d'enduit lisse, écaillage par plaques.
- **Fruits du marché** : ils brillaient comme des néons la nuit ; éclairés selon l'heure.
- **Outils** : `outil_viser.py oeil cible px py fichier.fr3` dit quelle matière se trouve sous un pixel (à quelques pixels près). `build.py` : une refonte de forme (`-terrasses-`) l'emporte sur la retouche `uv-patch` des mêmes faces.
- **Regardé** : marché 11 h et 21 h, côte 11 h, ville 14 h. Coût : 10 ms par image. **Pas encore testé à la manette** : la marche sur les bords arrondis.
- **Marches basses vues de près** : la matière s'étirait sur le bord arrondi (projection choisie d'après la normale lissée) et le bord se voyait ; la vraie face décide maintenant, et la roche s'ensable au bord. Revu au marché à 11 h (9,5 ms).
- Correctifs moteur : 0092, 0093.

## 53. Ombres du soleil et lumière des personnages (26/12/2026)

- **Ombres des maisons au sol** : elles n'assombrissaient que de 20 % et tiraient vers le bleu, donc roses sur le sable orange (« taches rougeâtres »).
  Ombre franche et presque neutre, bord un peu plus doux (`applySunShadow`, `tfrag3.frag`) ; plus légère et plus chaude quand le soleil est bas.
- **Personnages et objets mobiles** : à 18 h, ils restaient orange vif même à l'ombre. Leur lumière est adoucie au soleil et presque neutre à l'ombre
  (`merc2.vert`, `merc2.frag`). Modèles et textures inchangés.
- **Regardé** : ville 8 h, 14 h, 18 h, 21 h ; marché 11 h et désert 15 h (ombres seules). Grands cactus revus à 4 m : bons, laissés tels quels.
- Correctif moteur : 0094.

## 54. Porte du désert (26/12/2026)

- **Dalles et rochers** de `wasdoors` : même refonte que la ville (`rochers/terrasses.py wasdoors`).
- **Remparts de métal** : l'image d'origine agrandie faisait une trame de tissu. Lecture bicubique (`cubicLod`), grandes tôles rivetées de 5,8 x 3,6 m,
  teinte propre à chaque tôle, rouille qui coule sous les joints ; motif en croix gardé (`cityMetal`, réglage 15 + 48).
- **Regardé** : porte à 14 h et 21 h, vue du désert à 14 h. Nouveaux feux du désert vus de jour : bons.
- Correctif moteur : 0095.

## 55. Désert : grande cascade et roche (26/12/2026)

- **Pourquoi** : revue au critère « jeu d'aujourd'hui ». La cascade avait des traits de pinceau tous pareils, des bords droits, une plaque d'écume
  grise et des disques plats sur les rebords ; la roche était aussi cassée partout, donc grésillante.
- **Matière de l'eau** (`chute/matiere.py`, nouvelle) : des milliers de paquets d'eau en forme de comètes, de cinq tailles, rangés dans une image
  de 6 m x 14 m sans couture (`chute/matiere.rgba`, non versionnée, à recalculer avec le script ; unité 12 pendant le dessin des chutes).
- **Coulées** (`world_run.*`) : deux tirages qui se dépassent, relief éclairé (blanc au soleil, bleu à l'ombre), bords effilochés qui avancent et
  reculent, voile d'embruns autour. Commun à toutes les cascades du jeu : désert, forêt, égouts, palais (jets de la coupe compris).
- **Pied** : la mer dessine un vrai bouillon troué (`plungeBoil`, `modern_ocean_surface.frag`) ; même idée pour les autres bassins (`boil`, `foam_cells.glsl`).
- **Roche du désert** (`rock_desert.glsl`) : zones lissées par le vent entre les zones cassées ; projection choisie d'après la vraie face (plus de matière étirée).
- **Regardé** : cascade du désert 14 h et 21 h, palais 14 h et 22 h, égouts sewj, petite chute de la forêt. 0 erreur de shader, 11,5 ms par image à la cascade.
- **Reste** : morceaux de coulées courts en haut de la petite chute de la forêt, grande chute de la forêt (caméra dans le mur), templea, foretb.
- Correctif moteur : 0096.

## 56. Désert : herbe dessinée par la carte graphique, sable accordé aux rochers (26/12)

- **Herbe refaite** (`GrassField.h`, `shaders/grass_field.vert`) : les anciens brins étaient de grands rubans plats pliés une
  fois. Chacun devient une gerbe d'une dizaine de brins fins, courbes, de hauteurs et de teintes variées, avec quelques épis. Même
  place, même hauteur, même lumière, même vent, même passage de Jak. Détail selon la distance (carreaux de 12 m), sans saut : les
  brins rentrent peu à peu dans le sol et les restants s'élargissent, jamais plus fins qu'un pixel.
  Concerne les textures `des-grass-blade*` et `herbe-*`. Vent et contact partagés avec les autres plantes : `blade_motion.glsl`.
- **Rochers au soleil** : contraste réduit (creux moins noirs, crêtes moins brûlées, moins de taches floues de près).
- **Buttes de sable au pied des rochers** : elles avaient une autre lumière et une autre teinte que le sol. La carte des hauteurs
  du terrain porte maintenant aussi la couleur du sol à l'heure en cours ; `driftSand` (rock_desert.glsl) reprend les règles de
  `hfrag.frag`. Écart mesuré à l'image (zone F, 14 h) : moins de 8 % de clarté, teinte à 3 % près.
- **Sable délavé en plein soleil** (zone G) : `duneKnee` arrondit la clarté peinte au-dessus de 0,40, les rides restent visibles.
- Contrôlé : zones C, D, E, F, G, H à 14 h, C à 22 h ; 0 erreur de shader ; 7,3 ms (C) et 9,7 ms (D) de carte graphique par image.
- À reprendre : cactus de la zone G (citron, feuilles plates), troncs de palmiers trop lisses, plaques de béton des ruines de H.

## 57. Désert : tapis de cactus de la zone G refaits (26/12)

- L'ancien modèle (`des-cactus-obstacle`, objet mobile) : boules citron, bosses plates, bandes d'épines en carton. Refait en volume au
  chargement (`CactusModel.h`) : cactus boules et tonneaux à côtes, figuiers de Barbarie avec fruits, coussins de petits cactus
  serrés, vraies épines, fleurs. Mêmes places, mêmes tailles, mêmes paquets écrasables par la voiture.
- Deux niveaux de détail par pièce (`MercDraw::lod_*`, bascule à 42 m) : possibilité nouvelle pour tous les objets mobiles.
- Matière : `plantV4` (`vehicle.glsl`). Pieds prolongés sous le sable (le modèle est plat, le terrain en pente).
- Outil : `REMASTER_DUMP_MERC=<début du nom>` écrit un modèle mobile dans `qa/merc-<nom>.txt` (non versionné).
- Contrôlé à 14 h et 22 h, de près et de loin ; 7,3 ms de carte graphique. **Pas encore essayé** : écraser un paquet en voiture.

## 58. Désert : palmiers, ruines, cailloux, dalles, pont (26/12)

- **Palmiers entiers** (zones B, E, H ; `desert-remaster/palms/troncs.py`, `shaders/palm_bark.glsl`) : troncs à texture étirée, pieds
  déchirés et racines de dessin animé remplacés. Bases de palmes coupées qui se recouvrent en spirale, tête renflée hérissée de
  moignons, 26 à 60 vraies racines par arbre qui suivent l'envergure d'origine et plongent dans le sable, tiges de palmes fibreuses.
  Même axe, même grosseur, même hauteur. Les anciennes racines sont retirées face par face : l'option `drop` de l'outil ne
  marche que pour les buissons.
- **Ruines** : fronton de béton gris de la zone H → **pierre de taille** (`ashlar`, `stone_city.glsl`, matière 12 + 48) : gros blocs,
  joints creusés, arêtes ébréchées. Aussi sur `des-totem-stone-trim` (encadrements, tours).
- **Dessus des rochers plats** (`slabTop`, `rock_desert.glsl`) : l'image tachée étirée devient une dalle de grès fracturée, sable dans les creux.
- **Cailloux** (`ShrubSmooth.h`) : les coquilles de 3 triangles deviennent de vraies pierres taillées, à moitié enfoncées (31 000 pour la
  zone E). Rangées par cases de 40 m : seules les cases visibles sont dessinées (3 ms → 0,4 ms).
- **Bug corrigé** : `palace_eye` (position de la caméra) n'était donné qu'aux plantes ; les pierres des buissons étaient éclairées à
  l'envers une fois sur deux (d'où les cailloux noirs, en ville aussi).
- **Pont de la zone F** : parquet neuf → gros madriers grisés, sable entre les planches ; nappes de sable aux bords minces et
  irréguliers (`desert-remaster/sand/bords.py`).
- **Construction** : une géométrie écrite en texte ne doit pas dépasser 2 Go (échec de la zone B) ; format compact `add_bin` utilisé.
- **Mesuré** à 14 h, 0 erreur de shader : zone H 12,0 ms puis zone B 7,7 ms de carte graphique (une vue chacune). Zone F : 17,1 ms avant
  l'allègement de la pierre de taille, **pas remesurée depuis**.
- **Reste à faire** :
  - grand palmier penché de la zone H : posé au sol maintenant, mais ses racines sont presque toutes enterrées (`floor`, troncs.py) ;
  - village de la zone G : la pierre des piliers est bonne, mais les murs sont coupés en grands carreaux gris-bleu et ocre aux bords nets ;
  - oasis : les vues du circuit tombent contre une paroi noire veinée (objet du jeu ou caméra mal placée : pas encore cherché) ;
  - pas revus : cailloux de la ville après ces changements, palmiers de la zone B de près, ruine de nuit, cactus écrasés en voiture.
- Correctif moteur : 0099. Arrêt demandé par l'utilisateur après ce test.
