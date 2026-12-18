## V7.2.1934 — Scores historiques après 10 tours valides

- Perf. Live dès 2 tours valides : aucun changement de réactivité.
- Meilleur score Velocity historique : admissible après 10 tours valides attribués au même KV physique et une référence commune issue d’au moins 3 KV confirmés à 10 tours.
- Aucun record basé sur une note provisoire ; maintien des meilleurs historiques précédemment enregistrés, sans migration destructive.
- Moteur des scores uniquement, sans changement des invitations, droits, liens ni stockage des autorisations.

## V7.2.1933 — Orientation des messages pilote en Focus Endurance
- La messagerie plein écran suit la rotation de Focus Endurance, y compris l’orientation iPhone paysage virtuel.
- La bascule et la restauration de l’orientation sont synchronisées immédiatement ; retour au sens normal à la fermeture de Focus Endurance.
- Mise à jour limitée à l’affichage client, la version et les métadonnées PWA : aucun changement de jetons, invitations, révocations, endpoints, base de données ou moteur Apex.

## V7.2.1932 — Spotter : séparation des karts attribués et vue Analyzer unifiée
- En vue inversée, la ligne de sortie sépare les karts disponibles (au-dessus) des karts déjà attribués (en dessous).
- Les karts attribués restent visibles pendant le PIT IN, puis disparaissent de la zone Quick Change après la sortie détectée par Apex (logique existante conservée).
- Le module Spotter dans Analyzer réutilise le même rendu que Spotter : bouton d'inversion, lignes de sortie, ordre des files et titres en bas en vue inversée.
- Orientation commune aux deux vues sur le même appareil, mémorisée localement. Pas de modification des attributions, des données KV, des invitations ni du moteur Apex.

## V7.2.1931 — Spotter Quick Change : inversion du sens de sortie

- Bouton ↻ à gauche du bloc des files (Spotter), choix mémorisé par appareil.
- Inversion visuelle uniquement : état partagé, autorisations, identifiants KV et files inchangés.
- V7.2.1930 et sa messagerie pilote intégralement conservées.

## V7.2.1929 — Consignes de sortie de stands en Focus Endurance

- Pendant PIT IN, afficher au centre « Départ pied sur le frein » avec icône pied/frein et « Attention ligne blanche de sortie » avec icône warning, séparés par un trait.
- Conserver sans décalage le compte à rebours Apex en bas à droite.
- Au PIT OUT, retirer immédiatement les consignes ; conserver l’écran de durée officielle de l’arrêt déjà en place, y compris son attente d’historique Apex.
- Aucun changement des temps, de la logique de calcul ni des autres modes.

## V7.2.1928 — Analyzer mobile
Dans le classement Live en portrait sur téléphone, la colonne KV est masquée pour agrandir les chronos et les écarts. La version ordinateur et le mode paysage conservent les colonnes d'origine.

## V7.2.1927 — Optimisation Analyzer mobile

La Heat Map en plein écran sur smartphone place le radar au-dessus des rythmes de tous les pilotes, consultables par défilement vertical. Les classements Live/stands/secteurs en portrait sont compactés, et les boutons STATS n’y sont plus affichés. La version PC ne change pas.

## V7.2.1925 — Spotter : ligne de sortie et couleurs

Les karts réservés sont affichés au-dessus de la ligne de sortie, les disponibles en dessous. Toutes les cartes disponibles conservent leur couleur de score KV ; la première reste bordée de blanc. Le panneau Opportunité de Quick Change a été retiré d’Analyzer. Aucune modification du live Apex, des accès ou du registre KV.

## V7.2.1924 — Audit accès invités et stabilité (12/12/2026)

- Accès invités vérifié une fois par requête HTTP, décision jamais conservée entre requêtes ; révocation et expiration toujours contrôlées côté serveur.
- Résilience aux erreurs réseau temporaires lors du contrôle des autorisations, sans prolonger un accès expiré ou révoqué.
- Spotter invité en lecture seule : pas de boucle de monitoring, bail, écriture ou seed KV en arrière-plan ; lecture uniquement lorsque le mode Spotter est visible.
- Boucle chronos Apex et polling 250 ms conservés sans ralentissement.
- Sécurité Gmail administrateur et liens privés conservés, aucune révocation globale automatique.
- Ce correctif n'est pas une garantie contre les incidents réseau/Render ; tests multi-appareils et métriques production restent indispensables.

## V7.2.1923 — Connexions privées, sortie Spotter, Focus réversible

Le site nécessite à nouveau le compte Google autorisé ou un lien d’accès universel valide ; accès public d’urgence retiré. Les invités sont limités aux modes accordés et ne peuvent pas modifier les données serveur. La sortie de stands Spotter peut être confirmée malgré un ancien marqueur `inPit` si le live fournit un statut piste et un tour supplémentaire. Le Focus Endurance/Sprint peut être pivoté de 180° par le bouton ⟳, sans changer l’orientation du téléphone.

## V7.2.1923 — Noms et notes KV dans les deux tableaux Analyzer
- Le Classement Live lit les mêmes notes serveur que KARTS et réconcilie le KV provisoire par l’identifiant stable de ligne Apex unique.
- Correspondance limitée au registre SQL et à la même session; jamais de rapprochement à partir du numéro physique du kart Apex.
- Rafraîchissement du registre disponible même si la carte de droite affiche un autre onglet.
- Corrections des noms historiques de V7.2.1921, accès public temporaire conservé.

## V7.2.1921 — Noms des équipes dans le registre KARTS
- Les KV créés avec « Ligne Apex N » récupèrent les vrais noms dès que le live Apex transmet « Équipage ».
- Rattrapage serveur limité à l’affectation initiale provisoire portant exactement la même ligne Apex.
- Affichage immédiat de la bonne étiquette dans KARTS par identifiant de ligne unique ; aucun transfert, changement de score ou recalcul.
- Les historiques de transferts confirmés restent inchangés ; les accès publics temporaires sont conservés.

## V7.2.1920 — Sélection des circuits en accès public
- Autorise uniquement les POST de préférence locale `/api/circuit` et `/api/follow` sans Gmail dans le mode course public, avec limite de taille.
- Isole le contexte de chaque visiteur dans une session Flask signée afin que deux téléphones ne changent pas mutuellement de circuit.
- Garde le rôle consultation, les API d’administration/SQL et les mutations KV protégées.
- Le choix de circuit ne déclenche pas d’enregistrement autonome ou de Recorder.
- Synchronise le scope du workspace dans `/api/state` et dans le modèle HTML.
- Revalidation en production après déploiement nécessaire.

## V7.2.1919 — Correctif noms Équipage Ligue Karting IDF

Le libellé de colonne Apex `Équipage` est maintenant décodé comme `name`, ce qui élimine le repli `Ligne Apex N` une fois les noms transmis par Apex. Ne change pas le flux ni l’identité des karts. Accès public temporaire maintenu : à refermer après la course.

## V7.2.1918 — RKO Anthoine Hubert (Ligue Karting IDF)

Live : https://live.apex-timing.com/ligue-karting-idf/ ; WebSocket : `wss://live-data.apex-timing.com:7363/` (HTTP 101 sur capture du 12/12/2026). Identifiant historique du circuit conserve. Verification des chronos a effectuer pendant la session. Mode public temporaire de V7.2.1917 toujours actif.

## V7.2.1917 — MODE COURSE PUBLIC TEMPORAIRE

- Mode public d'urgence **activé par défaut dans cette archive**, sans connexion Gmail pour consulter le live. Attention : l'URL est accessible publiquement.
- Routes sensibles (administration, base de données, sessions, exports, enregistrements et changements d'accès) toujours protégées par le compte administrateur Google.
- Liens d'invitation et anciens cookies d'accès désactivés immédiatement ; révocation persistante des invitations et liens réalisée dans une tâche séparée après démarrage, uniquement si PostgreSQL répond.
- Chronos Apex prioritaires ; aucun nouveau Recorder lancé pour les visiteurs publics. Pas de modification des algorithmes Velocity.
- Le mode public ne fournit PAS l'accès administrateur, la création de Sessions Course, la configuration ou la gestion des transferts de KV. Les visiteurs ont un accès de consultation du live.
- Pour revenir au privé : déployer la version privée précédente V7.2.1915 (ou remplacer VELOCITY_EMERGENCY_PUBLIC par 0 sur Render). **Les liens révoqués resteront révoqués** et devront être recréés.
- AVERTISSEMENT : le mode public ne corrige pas la cause du timeout TCP Render, qui nécessite un diagnostic indépendant.

## V7.2.1917 — Notes KV cohérentes entre les deux tableaux

La carte KARTS et le classement Live peuvent désormais partager le snapshot SQL actif sur correspondance unique de l’équipe, sans déduire le KV du numéro Apex.

## V7.2.1914 — Palette Apex Timing (10 décembre 2026)

Harmonisation visuelle des chronos (vert / jaune / rose) dans les classements et de la couleur verte des notes Velocity. Aucun changement de calcul.

## V7.2.1913 — Correction KV par sélection Apex (9 décembre 2026)

- Remplacement de la saisie manuelle du numéro de ligne par un menu déroulant natif alimenté par les équipes du live Apex (state.drivers).
- Menu CORRIGER au niveau de l’affectation actuelle, à droite du nom, sans débordement.
- Validation explicite avant mutation serveur ; l’identifiant apex:row est envoyé comme auparavant à /api/spotter-registry/confirm-transfer.
- Anciennes affectations en lecture seule. Pas de modification des scores, des calculs ni du fonctionnement du Recorder.
- Les options indisponibles lorsque le live Apex est vide ne sont pas inventées.

## V7.2.1913 — Correction colonne TPS EN PISTE et action KV (9 décembre 2026)

- Tableau KARTS : correction des largeurs et de la cellule historique colspan=6, afin de rendre réellement visible la sixième colonne TPS EN PISTE.
- Dans le détail, bouton CORRIGER compact (28 px), à droite de la dernière affectation (équipe actuelle). Les affectations historiques sont en lecture seule : l’API de correction actuelle ne modifie que l’affectation courante.
- Conservation de tous les moteurs de calcul/score et de la collecte Apex.

## V7.2.1913 — Historique KV compact et TPS EN PISTE (9 décembre 2026)

- Vue Analyzer > Karts : historique KV affiché dans une sous-ligne indépendante pleine largeur, jamais imbriqué dans la colonne KV.
- Bouton « Corriger un transfert » compact de 28 px, sans débordement sur le kart suivant.
- Colonne « TPS EN PISTE » à droite d’« ÉQUIPE / PILOTE » : chronomètre du relais actuel en provenance d’Apex, ou tiret si absent ou aux stands.
- Conservation de l’ouverture des historiques et du défilement lors des rafraîchissements Apex. Aucun changement de calcul des notes ou du registre serveur.
- Version, cache PWA et manifeste synchronisés.

### V7.2.1913 — Karting Philippe Lavilledieu (9 décembre 2026)

- Ajout de Karting Philippe Lavilledieu dans le catalogue alphabétique des circuits Velocity (Grande Piste 1 300 m).
- Site Apex : `https://live.apex-timing.com/karting-lavilledieu/`.
- WebSocket relevé dans Chrome DevTools : `wss://live-data.apex-timing.com:10163/` (handshake HTTP 101).
- Statut `testing` : bonne négociation WebSocket, mais réception effective des tours et événements non encore validée avec une course active.
- Aucune modification du moteur live, Recorder, Analyzer ou Spotter ; KV et données de course isolés par identifiant de circuit.
- Version harmonisée (backend, fenêtre, pied de page, cache PWA et manifeste).

### V7.2.1908 — Recorder et classement Stands (6 décembre 2026)

- Recorder : progression historique équipe par équipe (équipes traitées, historiques complets, tours, PITS), et écriture des tours (40) et secteurs (60) historiques par lots sans modifier le live.
- Analyzer : arrêts terminés uniquement pour STANDS, référence des écarts projetés et calcul des durées. Entrées ouvertes affichées comme non clôturées dans STATS.

### V7.2.1907 — Gran Canaria WebSocket (5 décembre 2026)

Endpoint Apex confirmé dans Chrome : `wss://live-data.apex-timing.com:9183/` (HTTP 101). Connexion directement configurée ; vérifier les données lors d’un live actif.

### V7.2.1907 — Gran Canaria Karting (5 décembre 2026)

Circuit ajouté au catalogue depuis le lien Apex fourni ; connexion live en attente du port WebSocket Apex. Configurable via `VELOCITY_GRANCANARIA_WEBSOCKET_URL` dans Render.

### V7.2.1907 — Couleurs des notes KV unifiées (3 décembre 2026)

- Rétablissement du code couleur Spotter (or ≥98, vert ≥90, orange ≥80, rouge <80 et gris si absent) pour PERF. LIVE et VELOCITY dans les deux tableaux Analyzer.
- Notes provisoires toujours signalées par un astérisque ; aucune modification des seuils ni des calculs.
- Inclus : corrections V7.2.1896 Historique KV dans Velocity Lab.

### V7.2.1896 — Correction de l’onglet Historique KV (3 décembre 2026)

- Synchronisation du template Flask et du fichier HTML racine : quatrième onglet **HISTORIQUE KV** réellement affiché.
- Les collecteurs techniques `KV_TRACK_...` sont masqués dans les listes de courses de Velocity Lab, sans suppression des données.
- Consultation des archives KV en lecture seule, sans démarrer de Recorder.
- Aucun changement du moteur de notation, de Spotter ou de la collecte Apex.

### V7.2.1895 — Historique KV dans Velocity Lab

- Consultation en lecture seule des analyses KV par circuit et date.
- Liste des registres archivés et registres courants enregistrés, classement VELOCITY et PERF. LIVE, historiques des affectations et Quick Changes.
- Aucun Recorder Lab lancé par la consultation des archives, aucune rotation de registre.

### V7.2.1894 — État du Suivi Karts
Le bouton Analyzer → KARTS interroge le registre serveur ; vert uniquement si le Recorder lié reçoit des messages Apex récents. L’absence de nouveaux tours laisse l’analyse en marche, mais affiche « En attente de nouveaux tours exploitables ». Un flux interrompu désactive le vert.

V7.2.1893 — Suivi Karts multi-circuits : consultation d'un autre circuit sans rotation du registre, clé SQL KV isolée par circuit et espace, migration non destructive du suivi V1892 en cours, conservation des liaisons Recorder pour continuer les notes en arrière-plan. Spotter et Analyzer envoient le circuit explicitement, même après navigation A→B→A. Démarrer contacte toujours le serveur ; aucun court-circuit local silencieux. Le calcul PERF. LIVE / VELOCITY et les transferts Spotter ne sont pas modifiés.

V7.2.1892 : le Suivi Karts peut utiliser un Recorder Velocity Lab lancé volontairement sur le même circuit ; arrêter Karts ne stoppe pas Lab. Aucun deuxième flux Apex créé.

V7.2.1891 — Suivi KV : unification du cycle Démarrer/Terminer avec archivage de chaque registre, nouvelle analyse vierge, calcul KV soumis à la liaison explicite du Recorder (y compris Session Course), transfert Spotter/Analyzer conservé. Aucune modification du moteur mathématique.

V7.2.1890 — Velocity Lab : création de Recorder uniquement après action manuelle explicite, reprise des seules collectes encore actives, fin automatique après 30 s de fin de course observée et vérifiée pour les nouveaux Recorders Lab. Historique préservé ; Sessions Course et suivi KV inchangés.

V7.2.1889 — KARTS Analyzer : défilement vertical tactile / trackpad, passage naturel au défilement de la page aux extrémités, en-tête fixe et position de défilement conservée pendant les rafraîchissements. 15 lignes visibles au maximum sur bureau, limite adaptée sur mobile ; aucune modification des notes KV ni du live Apex.

V7.2.1888 — Carte KARTS : colonnes Kart et KV de même largeur (12 %), Équipe/Pilote élargie (46 %), Velocity et Perf. Live à 15 % chacune. Aucun changement de calcul ni de collecte Apex.

V7.2.1888 — Analyzer : colonnes PERF. LIVE et VELOCITY (5,2 % chacune), ÉQUIPE / PILOTE élargie à 24,6 %, libellés harmonisés dans les tableaux KARTS. Aucun changement de calcul des notes ni de collecte Apex.

V7.2.1886 — Correction de largeur du classement Analyzer : KV compact (4,8 %), ÉQUIPE / PILOTE élargie (22 %), largeur stable des 16 colonnes et défilement horizontal uniquement sur écran étroit. Aucune modification du live Apex ni de la notation KV.

V7.2.1886 — Amélioration Analyzer : deux notes KV dans le classement, temps en piste à la place du prévisionnel, carte Karts triée par meilleure note, 15 lignes visibles avec défilement. Calculs KV inchangés.
V7.2.1884 — Interface KV simplifiée : Note actuelle, Meilleure note historique mémorisée côté serveur, historique par affectation ; calcul mathématique inchangé. Les KV initiaux sont automatiques ; les transferts ambigus nécessitent une correction humaine.

V7.2.1883 — Suivi KV : démarrage explicite de la collecte, transfert physique confirmé (CAS serveur), historique des affectations visible en Analyzer. Les calculs KV existants sont conservés sans changement.

V7.2.1882 — Durées officielles des arrêts Apex Timing persistées côté serveur lors des Sessions Course, puis exportées dans 04_PITS_RELAIS.csv (pit_time_ms, pit_in_ms, pit_out_ms, track_time_ms, relay_laps, driver_id, driver_total_ms). Les anciens IN/OUT et le live restent inchangés. Un temps absent reste vide, il n’est pas estimé.

V7.2.1881 — Focus Sprint et Endurance : a chaque nouveau tour valide du pilote suivi, delta de 10 secondes par rapport au P1 (ou P2 si premier), puis retour automatique au chrono. Aucun changement du classement LIVE ni du moteur serveur.

V7.2.1880 — Focus Qualification/Sprint/Endurance : auto-sélection de Red Kronos et Brice N’Guessan (onze variantes) lors de l’arrivée des données LIVE, y compris si Focus est ouvert avant le départ. Sélection manuelle prioritaire, aucun changement des moteurs Apex, PIT, KV ou Recorder.

V7.2.1879 — Analyzer > Karts : le potentiel déjà calculé par le moteur KV serveur est affiché avec * si l’identité physique est provisoire. Les filtres et fenêtres de calcul restent inchangés ; aucun potentiel qualifié = aucune note kart. Base V7.2.1878.

V7.2.1878 — Karts : nettoyage des anciens Recorders VVCE (toutes générations) au démarrage et à l’activation KV. Un autre Recorder Session/KV/Lab ne sera pas interrompu automatiquement ; l’API fournit une explication pour le libérer. Aucun nouveau WebSocket concurrent ni modification du moteur KV.

V7.2.1877 — Suppression complète du classement virtuel VVCE. Collecte KV via Analyzer > Karts, sans VVCE; réutilisation d’un Recorder de Session Course si actif. Redémarrage Render : arrêt des anciens recorders VVCE, sans supprimer les archives SQL.

## V7.2.1876 — Note relais KV provisoire à partir de 2 tours propres
- Le moteur KV côté serveur exige désormais deux tours valides attribués au même relais avant de publier un rythme récent provisoire.
- Le potentiel kart qualifié conserve ses exigences de fenêtre >= 8 tours et la formule de score existante.
- L’onglet Analyzer Karts explicite le seuil et distingue collecte inactive, attente de tours et notes disponibles.
- La collecte et la traçabilité KV doivent déjà fonctionner : le changement de seuil ne crée pas de tours artificiels.
- Classement LIVE, VVCE, Focus Endurance, Spotter PIT et autres scores relais inchangés.

V7.2.1874 — VVCE HYBRIDE : estimation secondaire des pertes nettes aux stands depuis les tours/PIT du Recorder, vérification obligatoire des positions sur le LIVE Apex. Le résultat peut rester indisponible lorsque les tours individuels ou les écarts officiels ne peuvent pas être réconciliés. Les données du Recorder ne prouvent pas un temps absolu commun. Cache persistant SQL, calcul hors flux LIVE. Focus Endurance et Spotter inchangés.

V7.2.1871 — Garde-fou VVCE : interdiction d’attribuer le tour du leader aux équipes dont le numéro de tour est inconnu, invalidation des résultats v1870 et suspension explicite du classement lorsque les écarts Apex ne permettent pas une comparaison fiable. LIVE, PIT, KV et Spotter inchangés.

V7.2.1870 — VVCE LIVE initialisé au clic, projection basée sur les snapshots live et non sur la somme de tours historiques ; coût d’arrêt provisoire de 110 secondes tant que non mesuré, positions indicatives. Tableau à défilement stable, sans reconstruction du conteneur.

V7.2.1868 : base intégrale V7.2.1865. Unique changement fonctionnel : Spotter utilise exclusivement le compteur PIT Apex déjà partagé avec Focus Endurance, sans repli sur une estimation locale. VVCE, classement LIVE et autres modules restent ceux de la V1865.

V7.2.1865 — VVCE SERVEUR : sélectionner Analyzer → CLASSEMENT VIRTUEL pour initialiser automatiquement la collecte secondaire. Le premier classement peut nécessiter un chargement historique ; les suivantes lisent immédiatement le dernier snapshot SQL. Affichage NON CERTIFIÉ si les tours ne sont pas horodatés sur une chronologie commune. Si aucune session Apex n'est identifiée, le classement ne démarre pas. Une collecte dédiée VVCE ne commence que sur action explicite, reste limitée à 30 h et s'arrête si le live ne fournit plus de messages pendant 15 minutes. Sur Render, DATABASE_URL est nécessaire à la persistance. Les résultats ne doivent pas être utilisés pour des décisions critiques avant validation sur plusieurs courses.

V7.2.1863 : le diagnostic VVCE apparaît sous le classement Analyzer (résultat ou raison de refus), sans altérer le LIVE.

## V7.2.1860

Classement virtuel sur maximum d’arrêts observés et minimum probable déduit des PITS Apex ; compteur PIT sans accélération visible. Voir CHANGELOG.md.

## V7.2.1860 — Stockage local Spotter non bloquant

Le navigateur peut atteindre son quota après la sauvegarde de volumineux historiques KV dans `velocity_spotter_v7_foundation`. Le cache local est maintenant allégé : les événements historiques du registre KV restent côté serveur. En cas de quota rempli, Spotter fonctionne et se synchronise avec Render sans dépendre d’une sauvegarde locale réussie. Les identités physiques et les historiques SQL ne sont ni réinitialisés ni effacés.


## V7.2.1857 — Spotter : lancement des files et choix du mode
- Protection de la configuration des files contre les lectures serveur antérieures au lancement.
- En cas de conflit initial avec un état vierge, la configuration est renvoyée avec la révision serveur, sans effacer les files.
- Message d'erreur explicite si la construction de l'écran Spotter échoue.
- Retrait du bouton « Nouvelle course · Réinitialiser les notes » de la boîte de choix Kart fixe / Quick Change.
- Formules KV, scores relais et flux live Apex inchangés.

## V7.2.1856 : isolation Spotter multi-circuits

- Les états Quick Change sont isolés par circuit, dans le même espace Velocity.
- Les anciens états SQL sont migrés sans suppression uniquement si leur circuit correspond.
- La sélection d’une autre piste invalide l’état local temporaire et recharge ce circuit.
- Une écriture issue de l’ancien circuit est refusée ; le moteur KV et Apex restent inchangés.


## V7.2.1855 — Orchestration Suivi Karts résiliente (7 novembre 2026)

- Activation et relance KV envoyées directement à `POST /api/spotter-kv-tracking` : une lecture GET momentanément indisponible ne bloque plus la commande. Le serveur reste seul responsable de la détermination du run/circuit et de la création du Recorder.
- Synchronisation SQL du registre séparée de la collecte : dernier état conservé, statut SYNCHRONISÉ/EN RECONNEXION et relecture avec temporisation exponentielle jusqu'à 30 s en cas de panne.
- L'arrêt KV stoppe uniquement la collecte dédiée ; les traces physiques KV et leurs historiques ne passent plus automatiquement en TRACE INTERROMPUE. Une interruption de collecte ne prouve pas un changement de kart.
- Retour visible sur la commande serveur et nombre de notes calculées. Les formules de notation et le live Apex sont inchangés.
- Tests : 58 Python réussis / 8 ignorés. Les 5 échecs JS historiques de la V1853 restent inchangés. Tests ciblés de POST sans GET et d'arrêt sans destruction des traces passés. Vérification sur Render encore nécessaire.

## V7.2.1853 — Suivi KV : affichage état réel et commandes simplifiées

Dans le registre Karts, les actions Exporter historique KV, Archives KV et Nouvelle Course KV sont retirées de l’interface, sans supprimer leurs données ni les routes sous-jacentes. RELANCER LES NOTES confirme désormais explicitement la réponse du Recorder côté serveur et le nombre de notes KV existantes : aucune nouvelle note n’est promise si les tours du Recorder sont insuffisants ou non attribuables à un kart physique. Aucune formule KV, aucun mécanisme d’identité KV, aucun traitement des chronos live Apex modifié.

## V7.2.1852 — Relance notes KV sans relecture bloquante du registre

Le bouton RELANCER LES NOTES fonctionne quand le suivi est déjà actif, même si un GET du registre est momentanément indisponible. Le serveur sélectionne le registre courant. Ni reset KV, ni formule, ni moteur Apex modifiés. Ne pas changer le préfixe interne KV_TRACK_V1851 utilisé pour retrouver les Recorders démarrés sous V1851.


## V7.2.1851 — Suivi KV volontaire sans Session Course ni mode obligatoire

- Le bouton ACTIVER LE SUIVI lance explicitement un Recorder KV léger déjà existant sur le serveur (réutilisation du moteur Recorder Apex), sans créer de Session Course.
- Aucune sélection Kart fixe / Quick Change obligatoire. Les formules `spotter_kv_scores.py` restent inchangées.
- Les chronos historiques backfill sans horodatage de passage ne servent pas à attribuer des notes KV.
- Les affectations provisoires restent marquées comme provisoires et les historiques restent intacts.
- Un arrêt du suivi arrête le Recorder KV dédié mais jamais une Session Course.
- Démarrage refusé si un autre Recorder utilise déjà le même circuit, pour éviter un double flux.
- Collecte limitée à la durée de sécurité `VELOCITY_RECORDER_MAX_HOURS` (30 heures par défaut).
- Sur Render, PostgreSQL persistant reste nécessaire. Pas de calcul KV autonome sans activation explicite.

## V7.2.1850 — Trois circuits Apex supplémentaires

- MRK Agadir (8023), Actua Karting (7933), Fun Kart Brissac (8753).
- Configuration et catalogue trié alphabétiquement. Aucun changement du flux live ni du moteur KV.
- Important : la suppression de la dépendance du calcul KV à la Session Course demande un collecteur de tours live horodatés, indépendant et explicitement activé. Non incluse dans cette version pour éviter d’altérer les notes et le Recorder.

## V7.2.1849 — Commande à distance des Focus invités

- **Aucun nouveau lien à émettre** : réutilise les accès universels existants (identifiant de l'invitation, droits et date d'expiration inchangés).
- Dans **Analyzer → GÉRER LES ACCÈS**, section **FOCUS À DISTANCE**, affiche les utilisateurs ayant un Focus **Qualification** ou **Endurance** actif ; indique circuit et équipe suivie.
- L'administrateur choisit une équipe parmi celles remontées par **le classement Apex du téléphone de l'invité**, puis clique **CHANGER LE FOCUS**. Un ordre ponctuel arrive sur l'écran Focus déjà ouvert (polling indépendant ~2,5 s) ; le pilote reste libre de choisir ensuite une autre équipe.
- Un utilisateur ne peut recevoir que les ordres concernant **son propre appareil** et **son Focus ouvert**, sur **son circuit actuel**. Un nouvel accès, la révocation, l'expiration ou la fermeture du Focus invalident les commandes précédentes.
- **V1849 n'associe les liens ni à un circuit ni à une Session Course**. Elle ne change pas le flux live Apex ni le calcul de ses temps. La présence est enregistrée toutes les ~12 secondes **uniquement pendant un Focus actif**, dans une table SQL dédiée, jamais dans le JSON partagé des Sessions Course.
- Sur un appareil sans connexion ou sorti du Focus, la commande n'est pas applicable ; la liste des Focus se périme après 40 secondes sans signal. Le succès du bouton indique que la commande a été enregistrée, pas une garantie de réception si le téléphone est hors ligne.
- **Service worker V1849** : l'app installée récupère les scripts actualisés après son prochain rechargement. Les liens existants restent valables, mais les téléphones doivent avoir chargé V1849 pour accepter les commandes à distance.

## V7.2.1847 — Accès universels (remplace Velocity Pilote)

Depuis **Analyzer → GÉRER LES ACCÈS** (administrateur Google), choisir un nom stable
pour le destinataire, les cinq modes à autoriser, la durée et une équipe éventuelle.
Cliquer **GÉNÉRER LE LIEN** puis partager l'invitation. Un deuxième lien créé pour
le même nom dans le même workspace révoque le premier et **remplace** les modes.

Le destinataire ouvre le lien `/access/<token>`, puis **ACTIVER MON ACCÈS**. Une
seule PWA Velocity (`/static/manifest.json`) suffit, iPhone et Android. L'installation
est manuelle si le navigateur ne propose pas l'invite native. Selon le navigateur,
l'ouverture automatique de la PWA depuis WhatsApp/Safari/Chrome n'est pas garantie.
Si la PWA possède un stockage/cookie séparé (iOS) ou si le précédent lien a expiré,
ouvrir la PWA puis **ACTIVER UN LIEN**, ou la page de connexion, et coller le nouveau
lien. Aucune réinstallation n'est requise.

Invités : lecture seule, droits vérifiés côté serveur sur chaque requête, état
live `/api/state` sans accès aux APIs administratives. Anciennes URLs `/join/*`
invalidées et page « Velocity Pilote » supprimée. Les appairages d'anciens membres
restent conservés pour les Sessions Course, mais ne contournent pas la nouvelle
politique : un accès universel est nécessaire pour consulter le live.

IMPORTANT : test iOS/Android après déploiement recommandé. Des déclenchements
POST depuis certaines cartes (Spotter/Analyzer) peuvent être réservés aux administrateurs.

Velocity V7.2.1818 — registre LIVE dès ouverture et NOTE KART physique dans Analyzer.

Velocity V7.2.1818 — registre LIVE dès ouverture et NOTE KART physique dans Analyzer.

## Velocity V7.2.1797 — Scores Relais persistants sur Render

- Une Session Course active déclenche **un seul** Recorder partagé (jamais un collecteur par téléphone).
- Le moteur Score Relais serveur `score_compute()` est maintenant utilisé aussi par le Recorder à partir des tours et arrêts Apex réellement capturés : chaque relais reçoit sa propre cellule persistante, avec critères, poids et deltas, et les mini-relais non notés ne décalent pas les colonnes.
- L'ancien **Velocity Score** du Recorder continue d'être sauvegardé séparément, sans écraser la matrice Score Relais.
- À la réouverture d'Analyzer → SCORE RELAIS, lecture directe de l'ensemble des cellules depuis PostgreSQL, sans reconstruction du navigateur ni deuxième collecte STATS. Un ETag HTTP évite les transferts 4G lorsque rien n'a changé.
- Le calcul des scores est effectué dans un worker séparé du WebSocket Apex. Une mise à jour réelle peut arriver avant le prochain calcul de score (cadence 15 secondes), mais le live Apex n'attend jamais le moteur des notes.
- Les données de tours et de relais sont réhydratées après redémarrage Render, y compris si les compteurs persistés étaient momentanément en retard. Les impulsions `llp` sont prises en charge même si `laps=0` et même si deux tours consécutifs sont identiques.
- Une Session Course terminée arrête les calculs autonomes. Les scores enregistrés restent lisibles par le serveur avec l'identifiant de session (`/api/race-session/score-snapshot?session_id=...`) pour son workspace.
- **PostgreSQL obligatoire sur Render** (`DATABASE_URL`) : une session est refusée clairement si la base durable n'est pas configurée. Le fallback SQLite est réservé au développement local.
- Les nouvelles notes **Potentiel / Vitesse récente par KV** restent séparées et dépendent encore du client : cette mise à jour porte sur Velocity Score et Score Relais complet.
- Les résultats sont aussi fiables que les tours, stands et pilotes effectivement fournis par Apex ; si STATS est incomplet, le serveur ne peut pas inventer les relais manquants.

## Velocity V7.2.1796 — Mobile 4G et Session Course

- La création **explicite** d’une Session Course démarre son Data Recorder partagé sur Render.
- La fin de session demande l’arrêt immédiat ; watchdog automatique au bout de 30 heures (configurable).
- PostgreSQL (`DATABASE_URL`) est nécessaire sur Render. La table partagée des Sessions Course est également sauvegardée en base pour supporter les redémarrages Render. Sans base persistante, la création refuse de démarrer et affiche une erreur claire.
- Les derniers scores enregistrés sont disponibles dans Analyzer → SCORE RELAIS, sans reconstruire les STATS à la reconnexion.
- La cadence du live Apex n’est **pas ralentie** (250 ms, une seule requête en vol). ETag 304 sur réponses inchangées et gzip rapide pour mobile.
- Les tableaux invisibles ne sont plus reconstruits à chaque polling sur téléphone. Ils sont rendus à l’ouverture du mode.
- Les scores historiques du Recorder et le calcul navigateur des nouveaux scores KARTS ne sont **pas encore le même moteur**. Le Potentiel / Vitesse récente des KV reste calculé dans le navigateur avec partage de potentiel par Spotter ; on ne prétend pas avoir un score KV calculé hors navigateur.
- Les appareils partageant une Session Course ne créent pas d'autre collecteur. Le Lab Recorder ne peut plus être lancé indépendamment d'une Session Course.

# Velocity V7.2.1790 — Position du chrono live

## V7.2.1789

- Focus Endurance : à la sortie des stands, la durée de l’arrêt est désormais affichée au millième (`MM:SS.mmm`).
- La durée finale est calculée entre les transitions Apex d’entrée et de sortie afin de ne plus être tronquée par la valeur STANDS Apex lorsqu’elle ne fournit que la seconde entière.
- Exemple : un arrêt de 1 min 2 s 357 ms s’affiche désormais `01:02.357` au lieu de `01:02.000`.
- Aucun changement sur la logique Spotter, Analyzer ou Quick Change.

# Velocity V7.2.1788 — Numéro et nom d’équipe Spotter

## V7.2.1788

- Spotter et cartes Spotter de l’Analyzer : numéro d’équipe affiché au-dessus du nom.
- Le nom affiché reste le nom d’équipe mémorisé par `apex_row` et n’est plus remplacé par le nom du pilote.
- En l’absence d’un numéro d’équipe Apex dédié, Velocity mémorise le numéro de kart présent lors de la création de l’identité équipe comme numéro stable.

## V7.2.1787

Le Spotter propose désormais, pour chaque kart entrant, les choix `FILE 1`, `FILE 2`, `FILE 3` selon la configuration, plus `✕`. Le choix `✕` permet de signaler qu’une équipe effectue son arrêt sans Quick Change : elle est retirée de la zone des entrants sans réserver de kart ni modifier les files, puis reste aux stands jusqu’à sa sortie Apex réelle. Le bouton Warning Méca reste disponible à droite de Valider.

---

# Velocity V7.2.1786 — Identité Spotter par ligne Apex

## V7.2.1786

Le Spotter identifie désormais une équipe par son `apex_row` stable au lieu du libellé affiché par Apex. Un changement d'affichage entre nom d'équipe et nom du pilote ne peut donc plus créer deux Quick Changes ni réserver deux karts pour la même équipe. Les états locaux hérités sont normalisés au premier flux live : doublons entrants fusionnés et doubles réservations libérées.

## Historique précédent

# Velocity V7.2.1785 — Spotter sortie pits autoritaire

## V7.2.1785

- Une transition Apex `pit -> track` retire toujours l'équipe de **Karts entrants**.
- Si un kart est réservé, le Quick Change est finalisé normalement.
- Si aucun kart n'a été validé, l'équipe quitte simplement les entrants et repasse en piste sans modifier les files.

## V7.2.1784

Cette version empêche une mise à jour Velocity de réinitialiser une course Spotter en cours. Les files et affectations compatibles sont migrées localement vers la nouvelle release. Les transitions live Apex piste → stands restent détectées même si le statut global de session est momentanément ambigu.


## V7.2.1783

Dans Analyzer, la carte **ÉQUIPE SUIVIE** classe désormais le dernier chrono de l'équipe suivie par rapport aux chronos réalisés par le reste de la grille sur le **même numéro de tour**. Une équipe déjà passée au tour suivant reste donc prise en compte grâce à un historique léger côté navigateur. Les équipes qui n'ont pas encore réalisé ce tour ne sont intégrées qu'une fois leur chrono disponible.

## V7.2.1782

Analyzer exploite directement les STATS Apex déjà récupérés côté serveur par Score Relais pour alimenter les meilleurs secteurs du relais, les meilleurs secteurs équipe, le théorique relais et le Classement secteurs. Le relais courant est remis à zéro après un passage aux stands ; les records équipe restent conservés. Aucune requête Apex supplémentaire n'est ajoutée côté navigateur.

# Velocity V7.2.1781 — Cache STATS partagé pour les secteurs

## Correction V7.2.1781

Le cache STATS déjà chargé par SCORE RELAIS alimente désormais directement les records secteurs d’Analyzer (`MEILLEUR DU RELAIS`, `MEILLEUR ÉQUIPE`, `THÉORIQUE RELAIS`, `CLASSEMENT SECTEURS`) sans lancer un second pipeline de requêtes Apex. Le tour en cours reste alimenté par les cellules chrono S1/S2/S3 live.

## Correction V7.2.1780

- Analyzer lit les chronos S1/S2/S3 depuis les cellules Apex `data-type=s1/s2/s3`.
- Le mapping de colonnes reste dynamique à chaque GRID.
- Les événements `* / *i1 / *i2` restent réservés au tracking TRAFIC / Heat Map et ne servent plus de chronos.
- TOUR EN COURS, MEILLEUR DU RELAIS, MEILLEUR ÉQUIPE et CLASSEMENT SECTEURS partagent la même source timing live.
- Le state backend `sector_1/2/3` sert de secours après reconnexion.

Analyzer reconstruit désormais à chaque `grid||` le mapping réel des colonnes Apex à partir des attributs `data-type` (`s1`, `s2`, `s3`, `llp`, `blp`, etc.). Les numéros `c7`, `c8`, `c9`… ne sont plus supposés fixes entre deux sessions.

Les mises à jour incrémentales `rXXXXXcY|...|...` des cellules S1/S2/S3 alimentent directement le même cache LIVE que les impulsions `*`, `*i1`, `*i2`. Le TOUR EN COURS et le CLASSEMENT SECTEURS restent donc mis à jour au passage de chaque secteur, sans attendre la fin du tour.

# Velocity V7.2.1778 — Cache secteurs LIVE autonome

## Correction V7.2.1778

Le **Classement secteurs** utilise directement les impulsions Apex `*`, `*i1`, `*i2`, exactement comme la ligne **TOUR EN COURS** de la carte ÉQUIPE SUIVIE. S1, S2 et S3 apparaissent et peuvent modifier le classement immédiatement au passage de chaque secteur, sans attendre la fin du tour et sans relancer l’ancien pipeline STATS.

# Velocity V7.2.1768 — Delta Focus Sprint aligné sur Focus Endurance

## Correction V7.2.1768

Le **delta du Focus Sprint** reprend désormais exactement les mêmes tailles que le **Focus Endurance**, y compris sur smartphone et sur iPhone en paysage virtuel. Aucun autre élément du layout Sprint, Qualification ou Endurance n'est modifié.

## Version précédente V7.2.1767 — Correction header Focus Sprint & Qualification

## Correction V7.2.1767

Sur iPhone en paysage virtuel, les barres de titre **Sprint** et **Qualifications** restent désormais en haut de l'écran, comme le Focus Endurance. La règle qui étirait par erreur ces headers sur toute la hauteur a été supprimée.


## Évolution V7.2.1766

- Le `grid||` HTML complet reçu d'Apex devient la source de vérité pour les concurrents actuellement affichés dans le **classement général live**.
- Les anciennes rows Apex absentes du nouveau GRID sont purgées de l'état live afin d'éviter les karts fantômes et les doublons.
- La correction s'applique aux vues **Analyzer, Qualification, Sprint et Endurance** qui consomment `state.drivers`.
- Aucun historique, tour enregistré, Data Recorder, Velocity Score, classement virtuel, classement secteurs ou Spotter n'est supprimé/modifié.

Cette version sécurise le cycle **REC → ARRÊTER → EXPORTER** du Data Recorder. L’arrêt devient durable dans Render Postgres et un verrou/lease empêche deux instances Render de piloter simultanément le même Recorder pendant un déploiement. Le rattrapage historique Apex de la V7.2.1763 est conservé.

Une réconciliation courte est relancée toutes les 5 minutes et après chaque reconnexion Apex. Le REC ne s’arrête jamais automatiquement sur silence ou coupure Apex : l’arrêt reste manuel depuis Velocity Lab.


Cette version conserve le **Data Recorder autonome Render/Postgres** et finalise l’identité visuelle de Velocity Lab : wordmark **VELOCITY LAB** unifié et Erlenmeyer rouge dans la même direction artistique que les icônes de la Home.

Pour un enregistrement longue durée sur Render, configurez impérativement `DATABASE_URL` vers une base **Render Postgres** et vérifiez le badge de stockage persistant dans Velocity Lab avant de lancer REC.

La Home est à nouveau épurée : la gestion des Sessions Velocity est déplacée dans Analyzer et un bouton **DÉCONNEXION** retire l’accès Velocity de l’ordinateur.

# Velocity V7.2.29 — Cartes Spotter dans Analyzer

Cette version corrige le décodage des courses Apex au nombre de tours à partir de `dyn1|text|Giro X/Y`.

- Synchronisation serveur de la file FIFO entre Spotter et Analyzer.
- Score et confiance affichés dans Spotter depuis le moteur Velocity existant, sans nouvel algorithme.
- Dernière équipe utilisatrice et identifiant KV partagés.
- Analyzer affiche l’ordre, la disponibilité, les attributions et la maintenance en temps réel.

## V7.1.9 — Mode Auto et messagerie pilote

- Le glisser-déposer conserve désormais l’écran **RECALER LA FILE**.
- Le suivi Apex est suspendu durant le recalage.
- **VALIDER LE RECALAGE** reste visible au-dessus de **Karts entrants**.

Le module Spotter peut poursuivre les attributions FIFO en mode estimé pendant une absence, puis imposer un recalage manuel de la file avant le retour au suivi confirmé.

# Velocity V7.0.0 — Spotter Foundation

Cette version ajoute la fondation portrait du module Spotter Quick Change à une file FIFO.

# Velocity V6.13.6

## Diagnostic du décodeur Apex

Le footer de l’Analyzer contient un bouton `🐞 DIAGNOSTIC DÉCODEUR` qui exporte les dernières trames Apex et le détail de la dernière erreur de décodage.


Cette version agrandit le radar de 25 %, ajoute une ligne de chronométrage en damier et améliore la lisibilité du menu des rythmes.


## Météo

Les prévisions sont fournies par **MET Norway Locationforecast 2.0** à partir des coordonnées GPS du circuit. Le service exige un User-Agent identifiable. Pour un déploiement public, vous pouvez définir la variable d’environnement `MET_NO_USER_AGENT` avec un contact valide, par exemple `Velocity/6.10.0 contact@example.com`.

# Velocity V6.9.3

## Prévisions météo horaires locales

La carte météo affiche 6 créneaux horaires issus directement de l’API Open-Meteo, sans interpolation. Avant la demi-heure, le premier créneau est l’heure locale en cours ; à partir de la demi-heure, le premier créneau est l’heure suivante.


### Frise météo locale sur 6 heures (V6.9.2)

La carte météo affiche les 12 prochains créneaux de 30 minutes sur une seule ligne. Chaque créneau utilise l’heure locale du circuit et présente l’état du ciel, la probabilité de pluie et la température.
## Météo dynamique (V6.9.2)

La carte météo de l’Analyzer utilise les coordonnées enregistrées du circuit ou, à défaut, la recherche géographique Open-Meteo. Les données sont actualisées automatiquement toutes les cinq minutes et affichent l’état du ciel, la température, le vent, les précipitations et la prochaine période pluvieuse détectée.

# Velocity V6.3.3 — Analyzer Relais — compteur Apex

Cette version corrige le décodage des tours Apex et conserve la page Analyzer avec deux nouvelles fonctions :

- un bouton **TOURS** sur chaque équipe pour consulter ses chronos depuis le début de la session ;
- un menu **HISTORIQUE APEX** pour afficher les anciennes sessions et consulter les tours d’une équipe dans celles-ci.

La consultation des anciennes sessions fonctionne en lecture seule et ne coupe pas la connexion live de la course.

## Déploiement

Déposez le contenu de ce dossier à la racine du dépôt GitHub puis redéployez le dernier commit sur Render.

## V7.2.1791 — Persistance SCORE RELAIS Analyzer

Pour les endurances longues (12H/24H), Analyzer conserve désormais son cache de reconstruction SCORE RELAIS dans PostgreSQL lorsque `DATABASE_URL` est configurée. La clé inclut la Session Analyzer active, le circuit et la session Apex. Les refresh/reconnexions/redéploiements peuvent ainsi reprendre l'historique déjà calculé au lieu de repartir d'un cache serveur éphémère. La formule du score n'est pas modifiée.

## V7.2.1794 — Nouvelle notation de vitesse kart (en validation)

1. Sélectionnez le circuit sur la Home, puis ouvrez **Spotter → MODE KARTS** pour choisir **Kart fixe** ou **Quick Change**. Le mode est commun à la Session Velocity sur le serveur actif. Après une autre course sur le même circuit, utilisez **NOUVELLE COURSE · RÉINITIALISER LES NOTES** depuis cette fenêtre Spotter.
2. **Kart fixe** : chaque équipe conserve sa machine ; à chaque nouveau relais, sa vitesse récente repart à zéro, mais son potentiel déjà démontré est conservé.
3. **Quick Change** : configurez Spotter, activez **SUIVI KARTS** et validez les attributions KV. Le numéro Apex est le numéro affiché de l'équipe : il peut rester identique malgré un échange de machine. Une association KV incertaine n'alimente pas les notes.
4. Ouvrez **Analyzer → KARTS** : le **Potentiel** est la meilleure fenêtre connue (10 tours, au moins 8 exploitables, moyenne des 6 meilleurs), **RÉC.** représente le relais actuel, **Δ** l'écart chronométrique avec la meilleure référence, **PREUVE** indique provisoire/confirmé (deux fenêtres indépendantes proches à 0,3 %). Dans un nouveau relais, **RÉC.** est provisoire à partir de 4 tours valides, puis calculé sur la fenêtre de 10 tours.
5. La notation /100 est relative au meilleur potentiel du circuit dans la course (10 points par 1 % de chrono). **Elle ne contient aucune pénalité de régularité et n'est pas une prédiction de potentiel mécanique intrinsèque.** Un kart lent jamais exploité vite ne peut pas être révélé sans autre source de données.
6. La vue historique **VELOCITY**, **SCORE RELAIS** et le moteur du classement « Position du chrono » de Focus Endurance / Équipe suivie sont conservés.

Les tours sont ajoutés sur nouvelles impulsions Apex `llp` reçues par le navigateur (le premier tour de sortie de stands est ignoré). L'historique de score local est conservé lors d'un rechargement sur le même appareil, isolé par course/circuit/Session Velocity. En Quick Change, la meilleure référence d'un KV peut aussi être récupérée depuis le registre partagé sur un autre appareil ; la vitesse récente ne se transmet pas entre pilotes. Les données historiques antérieures à l'ouverture de l'application ne sont pas automatiquement rétro-importées.

**Validation nécessaire avant usage stratégique :** recontrôler le suivi KV en conditions réelles, les transitions IN/OUT sur chaque layout Apex, et la disponibilité du score sur un appareil qui rejoint une course déjà démarrée.


### V7.2.1844 — Accès pilote temporaire (sans mail)

Depuis **Analyzer → 🔗 ACCÈS PILOTE**, choisir une équipe visible dans le live Apex puis une durée (1, 3, 6, 12 ou 24 h), et cliquer **GÉNÉRER LE LIEN**. Copier le lien et l'envoyer au pilote. Le téléphone affiche le **Focus Endurance** existant, sans connexion Google et sans association permanente. Le lien est en lecture seule : aucune commande Team Management, Spotter ou Data Recorder n'est autorisée. Le Team Manager peut révoquer le lien immédiatement depuis le même écran.

Sans Session Course, l'accès reste attaché au circuit et à l'équipe choisis ; changer de circuit révoque sa validité. Avec une Session Course, il se termine également à la fin de celle-ci. Les jetons sont stockés hachés dans le document SQL des Sessions. Chaque pilote doit garder son lien privé ; son détenteur peut le réutiliser jusqu'à expiration.

### V7.2.1844 — Aspirer une course depuis Velocity Lab

**Analyzer → Velocity Lab → ASPIRER UNE COURSE** (onglet ouvert par défaut). Saisir un nom facultatif, sélectionner **n'importe quel circuit Apex configuré**, puis cliquer **ASPIRER LA COURSE**. Pas besoin de créer une Session Course : le Data Recorder autonome récupère les tours et arrêts historiques encore exposés par Apex, puis poursuit le live. Il est arrêté manuellement via **ARRÊTER** (ou automatiquement par le plafond de sécurité du Recorder) et exporté au format ZIP. Il n'y a jamais deux collecteurs simultanés sur le même circuit ; si une Session Course enregistre déjà ce circuit, son Recorder est la source à exporter. Le mode manuel n'ouvre pas une nouvelle Session Course et ne lance aucun suivi KV autonome. Une course passée indisponible dans l'historique Apex ne peut pas être inventée ou récupérée sans source valide.


## V7.2.1848 — accès universels sans circuit imposé

Un accès invité autorise uniquement les modes sélectionnés, indépendamment d'une session ou d'un circuit. Le pilote choisit son circuit sur l'accueil et peut consulter le classement Endurance intégral ; il sélectionne librement l'équipe à suivre en Focus. L'invitation ne propose plus d'équipe prédéfinie. L'option « Activer un nouveau lien » n'apparaît que sur l'accueil (bouton ☰), pas sur l'écran de course. Les changements de circuit et le choix de l'équipe sont confinés à l'espace en mémoire de l'invitation ; ils ne modifient pas le workspace de l'administrateur, ni la Session Course, ni le registre Spotter. Le WebSocket Apex de l'invité alimente uniquement son propre classement, sans Recorder automatique.


### V7.2.1855 — Dépose contrôlée des anciennes interfaces KV
Les vues Suivi Karts (Spotter/Analyzer) et KARTS (Analyzer) ne sont plus accessibles. Les calculs, le stockage et les affectations partagés restent intacts pour la refonte ultérieure. Il ne s’agit pas encore de la nouvelle interface prévue par le cahier des charges.
