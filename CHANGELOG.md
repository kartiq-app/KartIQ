## V7.2.1941 — Temps pilotes Apex : jauges réglementaires et accès aux relais
- Carte Temps pilotes : progression vers le minimum, temps restant en piste et état minimum atteint, à partir de `driver_total_time` officiel Apex uniquement (aucun temps de stand ajouté).
- Bouton « DÉTAIL RELAIS » : ouverture de la vue PILOTES de l’historique Apex pour l’équipe suivie.
- Actualisation plafonnée des cumuls officiels toutes les 15 s par équipe (requête secondaire, hors chronos live).
- Aucun changement des invitations, droits, sessions ni des KV/Quick Change.

## V7.2.1940 — Configuration Quick Change sans attente du registre SQL

- Supprime le blocage « Registre KV en cours de chargement » au lancement des files.
- Attribue immédiatement des KV différents aux karts Apex en piste et aux nouveaux karts de réserve, sans solliciter SQL avant d'afficher les files.
- À la première synchronisation SQL réussie, résout les doublons potentiels sur les cartes initiales encore disponibles ; les karts déjà engagés ne sont jamais renumérotés silencieusement.
- Signale explicitement tout conflit sur une carte déjà réservée, sans toucher au registre KV historique.
- Aucun changement des API, de la gestion des invitations, du moteur de scores ou de la messagerie.

## V7.2.1939 — Qualification Velocity sur 10 tours propres cumulés

- Conserve Perf. Live dès 2 tours exploitables.
- Qualifie l'historique seulement à partir de 10 tours propres cumulés et attribuables au KV (plus 3 KV qualifiés comme référence).
- Un tour atypique dans les 10 derniers tours bruts ne bloque plus artificiellement la première note historique.
- Ajoute au diagnostic du score le nombre de tours observés en plus des tours propres.
- Conserve la réaffectation manuelle du Quick Change V7.2.1938.
- Aucun changement des routes, invitations ou droits.

## V7.2.1938 — Réaffectation manuelle des KV au Quick Change

- Clic court sur le numéro KV d’un kart réservé : menu des KV disponibles (toutes les files de Quick Change).
- Choix d’un autre KV : les deux cartes conservent leurs emplacements physiques ; l’ancien KV redevient disponible et le nouveau KV est réservé pour la même équipe.
- Conservation du FIFO automatique, du temps PIT, des identités physiques, des scores, des historiques et du glisser-déposer par appui prolongé.
- Refus des corrections après sortie du kart ou en l’absence de réservation active.
- Aucun changement des API ou des autorisations d’invitation ; la persistance serveur reste celle de Spotter.

## V7.2.1937 — Isolation du GRID Apex et motifs de validation Velocity

- Sur chaque GRID complet d'Apex, les cellules et valeurs live sont **remplacées intégralement** : une ligne conservée avec les tours et chronos désormais vides ne reprend plus les valeurs d'une course précédente (cas GRÈG LA CHICANNE).
- Les trames partielles continuent de mettre à jour le flux sans purge, afin de préserver la fraîcheur des chronos.
- Ajoute au diagnostic serveur de chaque KV le nombre de tours propres et un motif de validation historique (`not_enough_clean_laps`, `identity_unconfirmed`, `fleet_reference_pending`, `validated`).
- L'interface Analyzer affiche ce motif dans l'infobulle de la note du tableau KARTS, sans colonne supplémentaire.
- Aucune modification du seuil de 10 tours ni de la formule ; pas d'effacement des historiques KV/Recorder ; pas de modification des invitations ou de leur persistance.

## V7.2.1936 — Notes historiques dès dix tours sur les KV initiaux

- Corrige le blocage des meilleurs scores : un KV attribué automatiquement à un seul identifiant Apex, sans changement de relais, peut qualifier son score après 10 tours valides, avec au moins 3 KV qualifiés comme référence commune.
- Les identités provisoires restent signalées comme telles : l'évaluation du premier relais n'est pas une preuve d'identité physique après une sortie de stands.
- Une affectation initiale ambiguë, un doublon de propriétaire Apex ou un changement de relais non confirmé ne qualifie aucun record historique ; les tours backfill restent exclus.
- Perf. Live dès deux tours, records déjà stockés, corrections KV uniques du Quick Change V1935, messages et accès invités conservés.
- Aucune modification du serveur HTTP, des routes d'invitation ou du schéma PostgreSQL.

## V7.2.1935 — KV uniques lors de la configuration Quick Change

- Attribution des KV aux équipes déjà en piste avant la création des karts de réserve du Quick Change.
- Réutilisation des KV existants du registre de la Session Course lorsque leur identité est vérifiée ; exclusion de tous les KV existants du registre, des files, de la maintenance et des affectations partagées pour les nouveaux KV.
- Karts ajoutés à la configuration initiale et ajoutés manuellement : couleur neutre et score masqué jusqu'au premier passage en piste ; aucune note artificiellement empruntée à un KV déjà utilisé.
- L'identité des karts configurés suit la carte lors du Quick Change ; retrait de l'indicateur initial une fois le kart affecté et sorti des stands.
- Dans l'écran de configuration, affichage « NOUVEAU » plutôt qu'un numéro KV provisoire qui pourrait déjà être pris.
- Sécurité : si le registre d'une session existe mais n'a pas terminé son chargement, l'initialisation est bloquée plutôt que d'attribuer des KV à l'aveugle.
- Aucune modification du serveur, de PostgreSQL, des invitations, droits, liens ou révocations.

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

## V7.2.1931 — Spotter : inversion visuelle des files Quick Change
- Nouveau bouton ↻ à gauche des files pour inverser / rétablir leur orientation.
- Ordre des colonnes inversé (File 2 à gauche de File 1), cartes présentées en sens opposé, ligne de sortie au-dessous des karts et intitulés des files en bas.
- Orientation mémorisée localement par espace de travail ; aucune mutation des files, affectations, KV, ni de la session sur Render.
- Correspondance des glisser-déposer avec l'ordre logique des files préservée dans les deux orientations.
- Version, manifest et cache PWA synchronisés ; messagerie V7.2.1930 conservée.

## V7.2.1930 — Messagerie pilote entre Analyzer et invités Focus Endurance

- Canal SQL indépendant par espace propriétaire, circuit et nom exact d'équipe (insensible à la casse) : un administrateur et un appareil invité peuvent communiquer malgré leurs runtimes isolés.
- Contrôle serveur des autorisations invitées existantes à chaque lecture ; aucun changement des jetons, dates d'expiration, association appareil ou règles de révocation.
- Messages urgents immédiatement, messages normaux au franchissement de la ligne suivi ; 15 secondes d'affichage, aucune exposition au reste du plateau.
- Récupération séparée toutes les 1,5 s en Focus Endurance, sans requête SQL ni ralentissement sur /api/state ou sur Apex Timing.
- Persistance PostgreSQL en table dédiée, sans mutation de la table des invitations ou de la Session Course.

## V7.2.1929 — Consignes de sortie de stands en Focus Endurance

- Pendant PIT IN, afficher au centre « Départ pied sur le frein » avec icône pied/frein et « Attention ligne blanche de sortie » avec icône warning, séparés par un trait.
- Conserver sans décalage le compte à rebours Apex en bas à droite.
- Au PIT OUT, retirer immédiatement les consignes ; conserver l’écran de durée officielle de l’arrêt déjà en place, y compris son attente d’historique Apex.
- Aucun changement des temps, de la logique de calcul ni des autres modes.

## V7.2.1928 — Classement mobile plus lisible
- Analyzer portrait uniquement : colonne KV masquée (elle reste disponible sur PC et en paysage).
- Répartition du tableau sur 10 colonnes, avec caractères agrandis pour Dernier, Meilleur et Écart.
- Velocity et Live conservés, sans changement du moteur de scores ni de la collecte Apex.
- Version applicative, cache PWA et manifeste synchronisés.

## V7.2.1927 — Analyzer mobile : informations, météo, scores

- Tableau Pénalités et informations compact, sans chevauchement sur iPhone.
- Météo masquée uniquement dans Analyzer mobile portrait.
- Colonnes VELOCITY et LIVE rétablies dans le classement Live mobile, en réutilisant les notes existantes et sans changer le calcul.
- Le rendu desktop et les moteurs Apex/Spotter/KV restent inchangés.

## V7.2.1927 — Analyzer mobile : radar et classement compact (12/12/2026)

- Radar plein écran mobile repositionné en haut et liste des rythmes rendue visible sous le radar avec défilement vertical.
- Classement Live portrait : boutons STATS masqués, lignes réduites, colonnes essentielles compactées sans défilement horizontal.
- Classements stands et secteurs adaptés au portrait sans forcer une largeur minimale.
- Styles limités à l’affichage mobile : données Apex, calculs, classement desktop et historique restent inchangés.

## V7.2.1925 — Spotter : couleurs KV et ligne de sortie (12/12/2026)

- Suppression du bloc Opportunité de Quick Change dans Analyzer et des accès DOM associés.
- Couleurs des notes Gold / Vert / Orange / Rouge restaurées sur tous les karts disponibles, avec absence de note en neutre.
- Séparateur damier « LIGNE DE SORTIE » entre réservés (pit en cours) et disponibles pour chaque file.
- Ordre de stockage, transferts KV, Drag & Drop, live Apex et accès Gmail/invités inchangés.

## V7.2.1924 — Audit accès invités et stabilité (12/12/2026)

- Accès invités vérifié une fois par requête HTTP, décision jamais conservée entre requêtes ; révocation et expiration toujours contrôlées côté serveur.
- Résilience aux erreurs réseau temporaires lors du contrôle des autorisations, sans prolonger un accès expiré ou révoqué.
- Spotter invité en lecture seule : pas de boucle de monitoring, bail, écriture ou seed KV en arrière-plan ; lecture uniquement lorsque le mode Spotter est visible.
- Boucle chronos Apex et polling 250 ms conservés sans ralentissement.
- Sécurité Gmail administrateur et liens privés conservés, aucune révocation globale automatique.
- Ce correctif n'est pas une garantie contre les incidents réseau/Render ; tests multi-appareils et métriques production restent indispensables.

## V7.2.1923 — Retour à Gmail, Spotter sortie stands, Focus 180°

- Mode public d’urgence désactivé dans le code (même si Render conserve une ancienne variable). Connexion Google via `VELOCITY_ALLOWED_EMAILS` rétablie ; les invitations révoquées restent révoquées, création de nouveaux liens nécessaire.
- Invités : les permissions sont contrôlées côté serveur, les espaces d’exécution restent isolés par invitation ; aucune mutation administrateur ou du registre KV autorisée par les liens invités. La panne Render `i/o timeout` n’a pas été attribuée de façon certaine aux invitations ; vérifier en charge réelle.
- Spotter : en cas de marqueur MAP IN périmé, une progression de tour après entrée, associée à un statut piste explicite, permet de confirmer la sortie et de libérer la carte réservée. Aucune attribution de kart non confirmée.
- Focus Endurance/Sprint : bouton de rotation 180° dans le coin supérieur gauche à la place du titre, préférence sauvegardée localement. Compatible avec l’orientation iPhone paysage virtuel.
- Aucun changement de fréquence de rafraîchissement du live Apex ni de formule Velocity.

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

## V7.2.1919 — Reconnaissance des noms « Équipage » sur le live Ligue Karting IDF
- Le décodeur Apex interprète maintenant les intitulés « Équipage », « Équipe », « Team » et « Crew » comme identités des équipes, y compris si le type de colonne est personnalisé.
- Corrige le repli « Ligne Apex N » dans Analyzer, Spotter et les cartes de suivi lorsque le championnat utilise « Équipage ».
- Préserve séparément les colonnes pilote lorsqu’elles existent et les numéros physiques des karts.
- Aucun changement des chronos, des scores, des transferts KV ni des autorisations temporaires.
- La réception du live et le retour effectif des noms restent à valider après déploiement.

## V7.2.1918 — RKO Anthoine Hubert : flux Ligue Karting IDF
- Met a jour le live RKO depuis `crkart` vers `https://live.apex-timing.com/ligue-karting-idf/`.
- WebSocket remplace : port 7803 vers 7363, observe en HTTP 101 dans les DevTools fournis par utilisateur le 12/12/2026.
- ID du circuit `rko-anthoine-hubert` conserve ; aucun changement des enregistrements, scores, invitations, ou droits.
- Acces public temporaire de V7.2.1917 conserve, a desactiver apres la course.
- Le port est confirme par la capture mais la reception effective de chronos depuis Render reste a tester.

## V7.2.1917 — Accès public après révocation (urgence)
- Corrige le schéma `/api/access/me` pour le mode public.
- Désactive l’écran de vérification des invitations pour les visiteurs publics.
- Redirige les anciens liens `/invite/` et `/join/` vers l’accueil public.
- Force la mise à jour du Service Worker/PWA depuis la version 1916.
- Préserve les API administratives, les courses et la base de données.

## V7.2.1916 — MODE COURSE PUBLIC TEMPORAIRE

- Mode public d'urgence **activé par défaut dans cette archive**, sans connexion Gmail pour consulter le live. Attention : l'URL est accessible publiquement.
- Routes sensibles (administration, base de données, sessions, exports, enregistrements et changements d'accès) toujours protégées par le compte administrateur Google.
- Liens d'invitation et anciens cookies d'accès désactivés immédiatement ; révocation persistante des invitations et liens réalisée dans une tâche séparée après démarrage, uniquement si PostgreSQL répond.
- Chronos Apex prioritaires ; aucun nouveau Recorder lancé pour les visiteurs publics. Pas de modification des algorithmes Velocity.
- Le mode public ne fournit PAS l'accès administrateur, la création de Sessions Course, la configuration ou la gestion des transferts de KV. Les visiteurs ont un accès de consultation du live.
- Pour revenir au privé : déployer la version privée précédente V7.2.1915 (ou remplacer VELOCITY_EMERGENCY_PUBLIC par 0 sur Render). **Les liens révoqués resteront révoqués** et devront être recréés.
- AVERTISSEMENT : le mode public ne corrige pas la cause du timeout TCP Render, qui nécessite un diagnostic indépendant.

## V7.2.1916 — Association des notes KV entre KARTS et Classement Live (10 décembre 2026)

- Le classement Live utilise aussi le snapshot SQL récent servant à la carte KARTS.
- Contrôles de circuit, epoch/run, fraicheur (15 s), identité exacte et unicité du nom actuel.
- Aucun KV déduit du seul numéro Apex; aucune modification des transferts Quick Change ou des calculs de score.

## V7.2.1914 — Couleurs chronos et notes alignées sur Apex Timing (10 décembre 2026)

- Dernier tour amélioré : vert Apex #00FF00 ; dernier tour non amélioré : jaune Apex #F7F700.
- Record absolu de session : rose Apex #FB00FA ; autres meilleurs personnels : blanc neutre.
- Notes Velocity dans la plage verte : même vert Apex ; autres catégories inchangées.
- CSS uniquement, aucun changement des calculs ou du live.

## V7.2.1913 — Notes KV à 5 tours et correspondance Analyzer
- Note KV stabilisée après 5 tours propres : 3 meilleurs des 5 derniers (serveur Recorder et fenêtre client alignés).
- Notes provisoires dès 2 tours attribuables ; pas de note calculée avec un seul tour.
- Résolution KV du classement Live limitée au run SQL actif ; secours par nom unique exact lorsque Apex ne fournit pas de ligne stable, sans inférence par numéro de kart.
- Notes affichées avec vérification de leur époque de calcul ; historiques du registre conservés.
- Aucun changement des lectures WebSocket Apex ni de la logique de Quick Change.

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

## V7.2.1913 — Karting Philippe Lavilledieu (9 décembre 2026)

- Ajout de Karting Philippe Lavilledieu dans le catalogue alphabétique des circuits Velocity (Grande Piste 1 300 m).
- Site Apex : `https://live.apex-timing.com/karting-lavilledieu/`.
- WebSocket relevé dans Chrome DevTools : `wss://live-data.apex-timing.com:10163/` (handshake HTTP 101).
- Statut `testing` : bonne négociation WebSocket, mais réception effective des tours et événements non encore validée avec une course active.
- Aucune modification du moteur live, Recorder, Analyzer ou Spotter ; KV et données de course isolés par identifiant de circuit.
- Version harmonisée (backend, fenêtre, pied de page, cache PWA et manifeste).

## V7.2.1908 — Recorder : progression historique et classements PITS terminés (6 décembre 2026)

- Recorder : suivi de l’avancement Apex après chaque équipe (traitées / détectées, historiques complets, tours, PITS), état `partial` si la récupération est incomplète ; insertion SQL par lots de 40 tours et 60 secteurs historiques. Aucun accès navigateur nécessaire pour poursuivre la collecte.
- Analyzer > CLASSEMENT STANDS : `STANDS` compte les arrêts avec entrée et sortie Apex ; les entrées non clôturées restent dans STATS mais sont exclues des moyennes, du meilleur/dernier et des projections.
- Référence ÉCART PROJETÉ : maximum des arrêts terminés dans le plateau, distinct des durées exploitables ; reconstitutions exclusivement sur arrêts terminés.
- Pas de changement du protocole WebSocket live ni du calcul des Velocity Scores.

## V7.2.1907 — PITS reconstitués à partir des tours (5 décembre 2026)

- Classement Stands : mode **officiel Apex** par défaut ; option « Inclure PITS reconstitués fiables ».
- Pour les durées manquantes uniquement, consultation séquentielle des tours historiques Apex.
- Reconstitution par médiane de la différence (tour de stand suivant moins durée PIT officielle) sur au moins cinq arrêts comparables de la même équipe, et contrôle de dispersion.
- Provenance conservée : durée officielle inchangée, estimation distincte avec marque ≈ et commentaire de confiance.
- Estimations atypiques montrées dans STATS mais non ajoutées automatiquement au classement.
- Écart projeté et moyenne recalculés uniquement sur les durées incluses selon le mode choisi.
- Pas de ralentissement du live : récupération historique séquentielle et uniquement si des PITS sans durée existent.

## V7.2.1906 — Classement Stands : passages et arrêts chronométrés (5 décembre 2026)
- STANDS reste le compteur de passages Apex, indépendamment de la présence d'une durée.
- Dernier, meilleur et moyenne excluent les PITS sans durée officielle ; DERNIER vaut `—` si le dernier passage n'a pas de durée.
- ÉCART PROJETÉ : référence = nombre maximal de PITS avec durée officielle, et non le nombre maximal de passages aux stands.
- Écart = Nref × (moyenne équipe − meilleure moyenne du plateau), uniquement à partir des durées Apex officielles.
- Indicateur ⚠ et infobulle mentionnant les passages et durées connues/inconnues, y compris si aucune durée n'est disponible.
- Bandeau Analyzer précise la convention et les données manquantes.
- Aucune estimation d'une durée absente à partir des horaires d'entrée/sortie ; aucun changement au live Apex ni au calcul des notes Velocity.
- Version, titre, métadonnées et cache PWA synchronisés.

## V7.2.1906 — PITS : NE PAS INVENTER DE DURÉE OFFICIELLE (5 décembre 2026)
- Correctif de provenance : plus de temps PIT extrapolé à partir de `pitOutMs - pitInMs` lorsque `pitTimeMs` est absent dans Apex.
- Onglet STATS/PITS : `—` pour une durée absente, conformément à Apex Timing.
- Classement Stands : seules les durées PIT officielles positives entrent dans la moyenne et l'écart projeté.
- STANDS conserve le nombre d'arrêts observés ; symbole ⚠ pour signaler des durées manquantes et une moyenne/projection provisoire (détail au survol).
- DERNIER est le dernier arrêt chronologique réel : `—` si sa durée officielle manque (pas le dernier arrêt valide antérieur).
- Exemples : PF Racing arrêt 7 affiché 1:07.629 par déduction alors qu'Apex n'affiche aucun PIT ; suppression de cette durée déduite.
- Version et cache PWA synchronisés.

## V7.2.1906 — CLASSEMENT STANDS : ÉCART PROJETÉ EN MINUTES (5 décembre 2026)
- La colonne ÉCART PROJETÉ conserve son calcul sur le maximum d'arrêts du plateau ; seule la présentation évolue.
- Moins d'une minute : `+14.8 s` ; à partir d'une minute : `+1:00.0`, `+2:16.8` (minutes:secondes.dixièmes).
- Arrondi au dixième avant la conversion en minutes pour éviter `+0:60.0`.
- Les arrêts Apex atypiquement courts restent inclus et ne sont pas corrigés sans preuve de leur invalidité.
- Versions fenêtre, accueil, PWA et documentation synchronisées.

## V7.2.1906 — CLASSEMENT STANDS : ÉCART PROJETÉ (5 décembre 2026)
- La colonne ÉCART est renommée ÉCART PROJETÉ (N), avec N égal au plus grand nombre d'arrêts Apex actuellement signalés pour une équipe.
- Chaque équipe est extrapolée à N arrêts : cumul des arrêts officiels connus + (N − arrêts connus) × moyenne cumulée de ses arrêts. Équivalent à N × temps moyen.
- L'écart, en secondes et dixièmes, est mesuré face au meilleur cumul projeté du plateau. La référence et les écarts sont actualisés à chaque nouvel arrêt et chargement d'historique.
- Le classement POS reste trié par le temps moyen ; tous les arrêts officiels, y compris les historiques, restent utilisés. Pas de changement au moteur Apex, au suivi KV, à Spotter ou à Velocity Lab.
- Sans arrêt officiel disponible pour une équipe, affichage « — » (aucune projection inventée).
- Si des équipes finissent avec le même nombre d'arrêts, l'écart projeté devient l'écart réel cumulé.

## V7.2.1906 — CLASSEMENT STANDS : ÉCART CUMULÉ
- La colonne ÉCART compare désormais la somme de toutes les durées des arrêts Apex de l’équipe avec la plus petite somme observée sur le plateau : Δ = cumul équipe − cumul minimal.
- Affichage en secondes et dixièmes, signe +, — pour l’équipe ayant le plus petit cumul.
- POS reste trié par le temps moyen aux stands ; DERNIER, MEILLEUR, T.MOYEN et STATS sont inchangés.
- Attention : les cumuls sont bruts et peuvent comparer des équipes ayant effectué un nombre d’arrêts différent ; lire STANDS en parallèle.
- Le chargement rétroactif des PITS Apex depuis le début de la course reste identique.

## V7.2.1906 — CLASSEMENT STANDS (Analyzer)
- Troisième onglet CLASSEMENT STANDS, trié automatiquement par moyenne des temps de pits Apex officiels.
- Colonnes POS, IN, KART, ÉQUIPE/PILOTE, CHRONOS STATS, STANDS, DERNIER, MEILLEUR, T.MOYEN, ÉCART au P1 en secondes et dixièmes.
- STATS ouvre directement PITS dans l’historique Apex existant ; pas de duplication du lecteur historique.
- Récupération des arrêts antérieurs au démarrage Analyzer lors de la première ouverture du classement, puis mise à jour lors de nouveaux arrêts.
- Requêtes de backfill séquentielles, uniquement lorsque ce classement est affiché, pour préserver la fraîcheur du live.
- Équipes sans arrêt placées en fin de tableau et non classées, durées officielles formatées au millième.

## V7.2.1906 — Gran Canaria : WebSocket 9183 (5 décembre 2026)

- Port confirmé par l’utilisateur depuis Chrome DevTools : `wss://live-data.apex-timing.com:9183/`, handshake HTTP 101.
- Endpoint enregistré directement dans le catalogue centralisé ; statut du circuit « testing » jusqu’à validation de la réception des données de course.
- Surcharge Render facultative conservée si le port change.
- Version et cache PWA synchronisés.

## V7.2.1899 — Gran Canaria Karting (5 décembre 2026)

- Ajout du circuit « Gran Canaria Karting » dans le catalogue centralisé, URL Apex fournie, fuseau `Atlantic/Canary`.
- Port WebSocket du live Apex non vérifiable depuis les sources disponibles : URL de connexion laissée vide intentionnellement. Le circuit est affiché dans le sélecteur mais affiche CONFIG INCOMPLÈTE jusqu'à configuration, afin de ne pas faire croire à un live fonctionnel.
- Déblocage sans nouveau déploiement : variable Render `VELOCITY_GRANCANARIA_WEBSOCKET_URL` avec l'adresse wss Apex vérifiée depuis les outils réseau du navigateur.
- Version 7.2.1899 synchronisée avec manifest, service worker, pied de page et titre via `APP_VERSION`.

## V7.2.1898 — Ordre des notes Analyzer

- Inversion de VELOCITY et PERF. LIVE dans le classement principal Analyzer, comme dans la carte KARTS.
- Largeurs maintenues à 5,2 % chacune ; couleurs, calculs et données inchangés.

## V7.2.1898 — Couleurs des notes KV unifiées (3 décembre 2026)

- Rétablissement du code couleur Spotter (or ≥98, vert ≥90, orange ≥80, rouge <80 et gris si absent) pour PERF. LIVE et VELOCITY dans les deux tableaux Analyzer.
- Notes provisoires toujours signalées par un astérisque ; aucune modification des seuils ni des calculs.
- Inclus : corrections V7.2.1896 Historique KV dans Velocity Lab.

## V7.2.1896 — Correction de l’onglet Historique KV (3 décembre 2026)

- Synchronisation du template Flask et du fichier HTML racine : quatrième onglet **HISTORIQUE KV** réellement affiché.
- Les collecteurs techniques `KV_TRACK_...` sont masqués dans les listes de courses de Velocity Lab, sans suppression des données.
- Consultation des archives KV en lecture seule, sans démarrer de Recorder.
- Aucun changement du moteur de notation, de Spotter ou de la collecte Apex.

## V7.2.1895 — Historique KV Velocity Lab (3 décembre 2026)

- Quatrième onglet HISTORIQUE KV dans Velocity Lab.
- Routes GET de listing/détail en lecture seule, filtrées par espace de travail, toutes pistes confondues.
- Consultation du classement des karts et du registre des affectations sans activer de collecte.
- Version et cache PWA alignés.

## V7.2.1894 — Santé du suivi KV (3 décembre 2026)

- Bouton Analyzer KARTS vert « ANALYSE EN COURS » uniquement lorsque le serveur confirme un Recorder actif recevant des messages Apex récents.
- Affichage DÉMARRAGE, ANALYSE INTERROMPUE, et état d’attente de nouveaux tours.
- Le GET existant du registre expose la santé de la collecte, sans créer de Recorder.
- Le retour sur un circuit rétablit l’état serveur automatiquement. Aucun changement de formule KV ni du live Apex.

V7.2.1893 — Suivi Karts multi-circuits : consultation d'un autre circuit sans rotation du registre, clé SQL KV isolée par circuit et espace, migration non destructive du suivi V1892 en cours, conservation des liaisons Recorder pour continuer les notes en arrière-plan. Spotter et Analyzer envoient le circuit explicitement, même après navigation A→B→A. Démarrer contacte toujours le serveur ; aucun court-circuit local silencieux. Le calcul PERF. LIVE / VELOCITY et les transferts Spotter ne sont pas modifiés.

V7.2.1892 — Suivi Karts partage le Recorder Lab ou Session Course déjà actif sur le même circuit sans ouvrir un deuxième flux Apex ; activation explicite de la notation KV, liaison SQL au run courant, arrêt Karts sans arrêter Lab, conservation du registre Spotter et rotation vierge des anciens runs. Refus de rattacher une collecte inconnue ou liée à un autre espace. Moteur de notation inchangé.

V7.2.1891 — Suivi KV : unification du cycle Démarrer/Terminer avec archivage de chaque registre, nouvelle analyse vierge, calcul KV soumis à la liaison explicite du Recorder (y compris Session Course), transfert Spotter/Analyzer conservé. Aucune modification du moteur mathématique.

V7.2.1890 — Velocity Lab : création de Recorder uniquement après action manuelle explicite, reprise des seules collectes encore actives, fin automatique après 30 s de fin de course observée et vérifiée pour les nouveaux Recorders Lab. Historique préservé ; Sessions Course et suivi KV inchangés.

V7.2.1889 — KARTS Analyzer : défilement vertical tactile / trackpad, passage naturel au défilement de la page aux extrémités, en-tête fixe et position de défilement conservée pendant les rafraîchissements. 15 lignes visibles au maximum sur bureau, limite adaptée sur mobile ; aucune modification des notes KV ni du live Apex.

V7.2.1888 — Carte KARTS : colonnes Kart et KV de même largeur (12 %), Équipe/Pilote élargie (46 %), Velocity et Perf. Live à 15 % chacune. Aucun changement de calcul ni de collecte Apex.

V7.2.1888 — Analyzer : colonnes PERF. LIVE et VELOCITY (5,2 % chacune), ÉQUIPE / PILOTE élargie à 24,6 %, libellés harmonisés dans les tableaux KARTS. Aucun changement de calcul des notes ni de collecte Apex.

V7.2.1886 — Correction de largeur du classement Analyzer : KV compact (4,8 %), ÉQUIPE / PILOTE élargie (22 %), largeur stable des 16 colonnes et défilement horizontal uniquement sur écran étroit. Aucune modification du live Apex ni de la notation KV.

V7.2.1886 — Analyzer : réorganisation du classement (POS, IN, KART, KV, NOTE ACTUELLE, NOTE, ÉQUIPE / PILOTE), durée réelle en piste au lieu de l’arrêt prévu ; classement KARTS sur meilleure note historique décroissante (15 lignes visibles, défilement), note actuelle, kart Apex, KV et équipe. Même registre de notes KV ; moteur de calcul inchangé.

## V7.2.1884 — NOTES ACTUELLES ET MEILLEUR SCORE HISTORIQUE
- Calcul KV de référence inchangé : note actuelle = score du rythme récent, meilleure note = maximum de scores observés pendant la collecte.
- Maximum conservé côté serveur avec horodatage et référence utilisée ; notes d’affectation conservées dans le registre.
- Spotter et Analyzer affichent les mêmes deux indicateurs et l’historique ; confirmation non obligatoire au démarrage.
- Correction manuelle des transferts ambigus disponible ; jamais de transfert physique inventé.
- Cache PWA et métadonnées mis à jour.

## V7.2.1883 — REGISTRE KV : CONFIRMATION DES TRANSFERTS
- Bouton explicite de lancement/arrêt de collecte dans Analyzer Karts ; ouverture en lecture seule.
- Endpoint de confirmation d’affectation avec isolation par course, contrôle de révision et prévention des conflits d’identité.
- Conservation chronologique des relais et affichage de l’historique KV ; aucun changement de formule.
- PWA et version actualisées.

## V7.2.1882 — HISTORIQUE TEMPS STANDS APEX
- Migration additive de la table velocity_recorder_pits (SQLite/Postgres).
- Sauvegarde des champs officiels D[row].P d’Apex Timing sur les passages IN et OUT lors du backfill de Session Course.
- Synchronisation de ces champs sur les événements déjà présents sans écraser leurs timestamps live; export 04_PITS_RELAIS.csv enrichi.
- Aucune estimation à partir des tours longs et aucune requête supplémentaire sur le chemin critique WebSocket.
- Version, cache PWA et manifest d’exécution alignés sur 7.2.1882.

## V7.2.1881 — Delta de tour temporaire dans Focus Sprint et Endurance
- Comparaison avec les derniers chronos valides du classement des tours (même référence que la position P1/P2).
- Après chaque nouveau tour valide du pilote suivi, afficher 10 s le delta avec P2 si P1 (vert, négatif), sinon avec P1 (orange, positif), puis revenir au temps normal.
- Nouvel événement avant expiration : nouveau delta et nouveau délai. Aucune référence valide : conserver le chrono.
- Aucun changement du flux Apex, du moteur KV, du classement LIVE ou de Focus Qualification.

## V7.2.1880 — Cible Focus automatique
- Reconnaissance des onze variantes Red Kronos / Brice N’Guessan sur le classement LIVE.
- Détection dès la première apparition après ouverture anticipée de Focus Qualification, Sprint ou Endurance.
- Conservation du choix manuel et des accès invités pilotés à distance.
- Pas d’ajout de traitement serveur ou de collecte.

## V7.2.1879 — Affichage du potentiel kart provisoire
- Analyzer > Karts : affichage d’un potentiel serveur qualifié même si le KV physique reste provisoire ; suffixe * pour éviter de le présenter comme confirmé.
- Conserve — pour un potentiel absent, une traçabilité interrompue ou une donnée d’une autre session.
- Aucun changement aux formules, à la collecte, au LIVE Apex, à Focus Endurance, à Spotter ou au stockage des scores.

## V7.2.1878 — Libération des anciens Recorders VVCE bloquant Karts
- Nettoyage de toute collecte dont le nom commence par `VVCE_V`, notamment les anciennes V1864/V1865 oubliées par V1877.
- Nettoyage ciblé au clic Karts si une ancienne collecte VVCE est encore active sur le circuit.
- Préservation absolue des Recorders Session, KV et Lab non VVCE ; message d’action si un autre Recorder actif occupe toujours le circuit.
- Moteur KV, LIVE Apex, PIT Focus et Spotter inchangés.

## V7.2.1877 — Suppression du classement virtuel, priorité collecte KV
- Retrait du moteur VVCE serveur, du worker de calcul, des routes API et de son interface Analyzer.
- Anciens Recorders VVCE explicitement arrêtés lors du redémarrage Render. Pas d’effacement des données historiques SQL.
- Collecte KV V1876 accessible par l’onglet Karts, indépendante de VVCE.
- LIVE Apex, Focus Endurance, Spotter et les formules KV inchangés.

## V7.2.1876 — Karts : activation de la collecte KV à l’ouverture
- Déclenchement explicite par onglet Karts, sans Session Course et sans mode kart requis.
- Réutilisation d’un Recorder VVCE/Session déjà actif sur le même circuit et workspace, sans deuxième connexion Apex.
- Liaison SQL entre collecte et identité de run KV; invalidation automatique par changement de run.
- Traitement KV dans le thread secondaire des scores et non dans le live Apex.
- Correction du statut Collecte KV inactive et maintien des seuils de deux/huit tours.

## V7.2.1875 — Note relais KV provisoire à partir de 2 tours propres
- Le moteur KV côté serveur exige désormais deux tours valides attribués au même relais avant de publier un rythme récent provisoire.
- Le potentiel kart qualifié conserve ses exigences de fenêtre >= 8 tours et la formule de score existante.
- L’onglet Analyzer Karts explicite le seuil et distingue collecte inactive, attente de tours et notes disponibles.
- La collecte et la traçabilité KV doivent déjà fonctionner : le changement de seuil ne crée pas de tours artificiels.
- Classement LIVE, VVCE, Focus Endurance, Spotter PIT et autres scores relais inchangés.

## V7.2.1874 — Correctif retour vers Karts
- Invalide le cache d’interface lors des changements entre Velocity, Score Relais et Karts.
- Ne saute plus le rendu Karts si le panneau partagé contient encore l’ancienne vue.
- Aucun changement du moteur KV, de VVCE ou du live Apex.

## V7.2.1873 — Vue KARTS en direct dans Analyzer
- Troisième onglet KARTS à côté de VELOCITY et SCORE RELAIS.
- Lecture du registre KV SQL existant et de ses notes `server-recorder` ; aucune modification du moteur mathématique.
- Affichage séparé des notes kart qualifiées, notes relais et identités provisoires.
- Actualisation de la vue toutes les 5 secondes uniquement lorsqu’elle est sélectionnée.
- Accès lecture seule au registre KV autorisé pour les invités Analyzer.
- Traitement live Apex, Focus Endurance, Spotter, VVCE inchangés.

## V7.2.1872 — VVCE hybride historique + vérification LIVE
- Rétablit l’utilisation des tours historiques pour estimer le coût net des arrêts (échantillons PIT identifiés).
- Conserve le classement LIVE officiel comme référence de position, de tours et d’écarts. Refuse les tours synthétiques comme tours officiels.
- Vérifie que les écarts reconstitués, avant neutralisation des arrêts, respectent l’ordre LIVE ; suspend le classement en cas d’ambiguïté.
- Collecte secondaire côté serveur : étalonnage maximum toutes les deux minutes, lecture des derniers 6000 tours et 1000 événements PIT sur un périmètre de six heures après activation ; aucune charge ajoutée au flux Apex prioritaire.
- Le coût reste explicitement « provisoire » si moins de six arrêts historiques correctement associés sont disponibles.
- Maintien du scroll et des modules Focus Endurance / Spotter, sans modification de leur code.
- Ancien cache VVCE invalidé avec un nouvel espace de stockage versionné ; aucun classement V1871 réutilisé.
- Méthode non certifiée en l’absence d’horodatages communs ou de tours LIVE individuels exploitables.

V7.2.1871 — Garde-fou VVCE : interdiction d’attribuer le tour du leader aux équipes dont le numéro de tour est inconnu, invalidation des résultats v1870 et suspension explicite du classement lorsque les écarts Apex ne permettent pas une comparaison fiable. LIVE, PIT, KV et Spotter inchangés.

## V7.2.1870 — VVCE photographie LIVE et scroll stable
- Classement virtuel à partir des snapshots synchrones de la grille Apex du Recorder (aucune reconstruction des tours synthétiques historiques).
- Démarrage de référence à l’activation ; suivi des évolutions de tours et arrêts. Rejet des grilles/gaps incohérents.
- Coût net provisoire explicitement estimé à 110 s ; projection en tours indicatifs non certifiée.
- Tableau scrollable, élément DOM conservé ; en-tête figé.
- Moteur LIVE et compteurs PIT Focus/Spotter préservés.

## V7.2.1869 — PIT Focus/Spotter : référence Apex V1854
- Rétablit strictement le code PIT IN de Focus Endurance de la V1854 : `pit_timer` direct, sans horloge lissée.
- Spotter affiche le même `pit_timer` officiel formaté; si absent, « — » sans calcul local.
- VVCE, son moteur serveur, ses routes et l’interface du classement virtuel sont inchangés.
- Version et cache client incrémentés pour éviter les anciens scripts en cache.

## V7.2.1868 — Base intégrale V1865, PIT Spotter sur le compteur Apex Focus Endurance
- Référence complète : V7.2.1865 fournie par l’utilisateur, sans importer de modules V1866/V1867.
- Spotter lit `velocityPitClockForDriver`, exactement comme Focus Endurance.
- Suppression du fallback `Date.now()` pour les durées des arrêts Spotter : affichage `—` si absent.
- Actualisation des cartes avec le compteur Apex, sans changer les temps du LIVE ou du moteur VVCE.
- Version et cache navigateur mis à jour pour garantir le chargement du correctif.

## V7.2.1865 — Ajustements module Classement virtuel
- Remplace le titre "VVCE Serveur · Classement disponible" par "Classement virtuel".
- Supprime la mention "Détails des positions (xx équipes)" et affiche le tableau directement.
- Renomme la colonne "VVCE" en "Virtuel" et place "Live" juste après.
- Déplace la colonne "Tours" après "Stands" pour mieux lire les noms d’équipe.
- Conserve la position de scroll dans le tableau VVCE pendant les rafraîchissements automatiques.

## V7.2.1864 — VVCE serveur à ouverture directe (validation en direct)

- Analyzer : « Classement virtuel » lit le dernier snapshot VVCE disponible sur Render ; suppression du bouton de test et des récupérations historiques séquentielles dans le navigateur.
- Au premier clic, une collecte explicite démarre via un Recorder serveur si aucun n'est déjà actif sur le circuit ; recalcul secondaire seulement quand les compteurs de tours enregistrés changent.
- Stockage SQL persistant par espace/circuit/session Apex ; reprise des workers après redémarrage Render, limite de durée 30 h et arrêt si plus de messages pendant 15 minutes.
- Dernier résultat conservé mais marqué non actualisé si le calcul échoue ou s'arrête ; aucune position inventée en l'absence d'historiques complets.
- Classement LIVE et moteur KV/Spotter/Focus inchangés. VVCE reste une projection historique non certifiée temporellement ; le premier chargement peut durer selon la disponibilité des historiques.
- Les installations où un Recorder Apex est déjà actif le réutilisent afin d'éviter un deuxième WebSocket.

## V7.2.1863 — Diagnostic et compte-rendu VVCE

- Affichage visible du résultat final (calcul terminé ou erreur) sous les commandes Analyzer ; le message n'est plus envoyé uniquement vers un élément absent.
- Détail des 34 équipes calculées : position VVCE, position LIVE au départ, tours historiques, arrêts, arrêts virtuels, tours projetés, temps ajouté, total projeté et écart.
- En cas de données Apex incomplètes : raison précise et noms des équipes en échec ; pas de positions artificiellement validées.
- Résultats figés jusqu'à un recalcul volontaire, bouton explicite « Recalculer VVCE » ; aucun déclenchement automatique.
- Algorithme expérimental VVCE inchangé, classement LIVE et moteurs KV inchangés.

## V7.2.1862 — VVCE test expérimental dans Analyzer

- Ajout d’un bouton « CALCULER VVCE (TEST) » dans Classement virtuel.
- Portage du prototype Agadir : temps cumulés des tours complets, projection des tours manquants par médiane des 30 derniers tours propres, coût NET des stands estimé par médiane des tours post-IN moins le tour propre typique, égalisation au maximum d’arrêts du plateau.
- Chargement Apex uniquement sur action explicite, séquentiel afin de préserver le live ; aucun recalcul permanent.
- Calcul figé après collecte : il ne s’agit PAS d’un classement live synchronisé ni d’un classement certifié ; les différentes équipes peuvent être interrogées à des instants différents.
- Si une équipe manque de données, aucun classement virtuel partiel trompeur n’est calculé.
- Classement LIVE, scores KV, scores relais, Quick Change et logique des compteurs PIT inchangés.

## V7.2.1862 — Correction du classement virtuel (Agadir)
- Correction de la valeur Apex « Tour 302 » du leader : indicateur de tour courant, jamais retard de 302 tours.
- Correction des cas Apex avec `laps=0` : les écarts « N Tours » restent exploitables, zéro tour n’est pas une référence fiable.
- Refus de projeter un écart absent au lieu de l’assimiler à zéro.
- Aucun changement du live Apex, du moteur KV ou de la cadence des compteurs de stands V1860.
- Validation sur l’export Agadir : EIRIZ PRO 301 tours, SKART GOATS 288 tours dans le CSV. L’export de snapshots ne contient pas les écarts live détaillés ; validation live recommandée.

## V7.2.1860 — Classement virtuel recalculé et PIT à cadence stable

- Classement virtuel : maximum d'arrêts réellement observé sur le plateau conservé comme référence, sans règlement obligatoire.
- Écarts live Apex préservés lorsqu'ils sont des durées ; retards exprimés en tours convertis avec une cadence médiane de plateau disponible. Une information inexploitable ne devient jamais un déficit de zéro seconde.
- Coût commun d'un arrêt estimé à partir des durées *Pit time* historiques Apex des équipes : minimum probable arrondi à un palier inférieur de 15 secondes (ex. 2:31–2:33 ⇒ 2:30), sous réserve d'au moins trois valeurs cohérentes. Pas de coût fictif si les données sont absentes.
- Colonnes du classement virtuel : arrêts réels inchangés, arrêts virtuels ajoutés séparément, écart virtuel recalculé. Les lignes non calculables restent marquées « Données insuffisantes » et ne reçoivent pas de position simulée.
- Compteurs de stands Spotter/Focus : même horloge visuelle, pas de saut ou de progression accélérée pour rattraper une trame Apex. Recalage interne et cadence bornée à une seconde par pas d'au moins 950 ms ; signal d'obsolescence des trames au-delà de trois secondes. Durée finale officielle d'Apex inchangée.
- Traitement live, Quick Change, moteur de notes KV, scores relais et affichages LIVE conservés.

## V7.2.1859 — Synchronisation des chronometres PIT et suppression des alertes Top 8

- Compteurs Spotter des karts entrants/reserves recales sur le compteur Apex `otr|to` / `otr|*in` en direct, sans appel reseau supplementaire.
- Focus Endurance utilise la meme reference temporielle pour les secondes affichees au PIT IN. La duree officielle du PIT OUT reste exclusivement issue de l historique Apex.
- Prise en compte du schema GRID courant (colonne `otr` mobile) et isolation par circuit/ligne Apex.
- Si le compteur n est pas frais, signalisation visuelle ; pas de millisecondes inventees.
- Suppression des popups Top 8/bon kart aux stands de la generation serveur, de l interface Analyzer et des outils de test. Les autres alertes ne sont pas modifiees.
- Aucun changement du live, du decodage du classement, du moteur KV ou des scores de relais.

## V7.2.1858 — Correction quota localStorage Spotter

- Diagnostic établi : `localStorage.setItem(velocity_spotter_v7_foundation)` bloque `LANCER LE SPOTTER` lorsque le quota navigateur est atteint.
- Le cache navigateur est limité aux données utiles Quick Change ; les historiques et le registre KV restent exclusivement autoritaires côté serveur.
- Les écritures de cache deviennent facultatives et ne bloquent plus le lancement en cas de `QuotaExceededError`.
- Remplacement de l’ancienne copie locale du registre par un cache allégé sur la même clé, sans effacer les autres données du navigateur.
- Suppression des sauvegardes locales périodiques à chaque rafraîchissement des métriques.
- Préservation de l'isolation par circuit, de la synchronisation serveur et des formules de calcul KV.


## V7.2.1857 — Spotter : lancement des files et choix du mode
- Protection de la configuration des files contre les lectures serveur antérieures au lancement.
- En cas de conflit initial avec un état vierge, la configuration est renvoyée avec la révision serveur, sans effacer les files.
- Message d'erreur explicite si la construction de l'écran Spotter échoue.
- Retrait du bouton « Nouvelle course · Réinitialiser les notes » de la boîte de choix Kart fixe / Quick Change.
- Formules KV, scores relais et flux live Apex inchangés.

## V7.2.1856 — Contexte Spotter par circuit

- Les états Quick Change sont isolés par circuit, dans le même espace Velocity.
- Les anciens états SQL sont migrés sans suppression uniquement si leur circuit correspond.
- La sélection d’une autre piste invalide l’état local temporaire et recharge ce circuit.
- Une écriture issue de l’ancien circuit est refusée ; le moteur KV et Apex restent inchangés.

## V7.2.1855 — Dépose des interfaces historiques Suivi Karts / Karts Analyzer
- Retrait du bouton Suivi Karts dans Spotter et Analyzer.
- Suppression de la carte Karts Analyzer et de son rendu JavaScript.
- Velocity et Score Relais restent disponibles.
- Aucune modification des moteurs de score KV et relais ni des données KV.
- Le registre et ses dépendances transversales sont conservés pour éviter de casser Quick Change et les affectations; leur extraction définitive est une étape distincte.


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

## V7.2.1849 — contrôle à distance des Focus invités
- Ajout d'une commande de sélection d'équipe sur les Focus Endurance/Qualification des invités déjà appairés, sans toucher aux liens, modes, circuits ou Session Course.
- Séparation SQL `velocity_access_focus_control` : présence et commande propres à chaque invitation, vérifiées côté serveur ; aucune modification du live Apex.
- Admin : liste des Focus connectés et des équipes du circuit de chaque téléphone dans « GÉRER LES ACCÈS ».
- Invité : activation ponctuelle du Focus à distance via canal indépendant, fréquence réduite ; garde-fous contre les commandes périmées ou destinées à un autre mode/circuit/appareil.
- MàJ de version/cache à 1849.

## V7.2.1848 — accès aux modes et circuits indépendants

- Suppression du bouton rouge flottant « ACTIVER UN LIEN » ; activation dans le menu d'accueil (☰).
- Le lien donne accès à des modes Velocity sans affecter un circuit, une course ou une équipe.
- Le circuit est librement sélectionnable par l'invité ; classement Endurance ouvert avant le Focus, équipe choisie via un clic sur le classement.
- Chaque invité utilise un runtime Apex isolé pour éviter tout effet sur le circuit de l'administrateur ou celui d'un autre invité.
- Autorisation serveur de quatre actions strictement limitées au runtime de l'invité : sélectionner le circuit, choisir le suivi, recevoir les trames Apex, mise à jour de statut live. Autres mutations et API admin interdites.
- Aucun Recorder automatique ou historique Apex enregistré sur disque pour les invités.

# V7.2.1847 — Gestion universelle des accès
- Suppression de Velocity Pilote (routes /join, manifest dédié, page et interface).
- Invitation par nom, cinq modes indépendants, durée 1 h à 7 jours, équipe Apex facultative.
- Nouveau lien pour le même nom : révocation atomique des anciens droits.
- Association persistante du lien à un navigateur/appareil et vérification de chaque requête côté serveur.
- Accès invité lecture seule et cloisonné par workspace ; Live Apex inchangé.
- PWA Velocity unique ; activation du lien via invitation, ou saisie dans la PWA quand le système n'ouvre pas directement l'application.
- Les anciennes associations de rôles n'accordent plus un accès implicite aux APIs de course : nouvelle invitation requise.

## V7.2.1846 — Correction du bouton Installer Velocity Pilote (iPhone / Android)
- Corrige le bouton visible par erreur malgré `hidden` (surcharge de `display:block` CSS).
- Le bouton est désormais toujours actionnable : invite native Android si disponible, instructions détaillées sinon.
- Instructions Safari sur iPhone, Chrome sur Android, et aide pour les navigateurs intégrés aux messageries.
- Ajoute une action de copie du lien temporaire vers Safari/Chrome en cas de navigateur intégré.
- Aucune modification des droits d'accès temporaires, du Focus Endurance, du Recorder ou du moteur Apex.
- Bascule des métadonnées de version et du cache de l'application vers V7.2.1846.

## V7.2.1845 — Accès pilote : installation iPhone et Android

- Le lien temporaire ouvre désormais une page d’installation Velocity Pilote, sans mail ni compte.
- Parcours iOS Safari : Partager → Sur l’écran d’accueil, puis lancement automatique du Focus Endurance.
- Parcours Android Chrome : installation PWA avec manifeste associé au jeton temporaire ; le raccourci démarre directement sur le Focus Endurance.
- Service worker d’installation limité à /join/ et sans cache des données live.
- Bouton « Ouvrir le Focus sans installer » si nécessaire.
- Expiration, révocation, lecture seule et équipe choisie inchangées ; aucun recalcul Apex.

## V7.2.1844 — Liens pilote temporaires et Velocity Lab manuel
- Liens d'accès pilote sans email (1/3/6/12/24 h), générés depuis Analyzer pour une équipe du live, même sans Session Course. Expiration à l'échéance ou dès la fin de la Session Course si le lien y est rattaché ; révocation immédiate à la demande. Jeton aléatoire conservé uniquement sous forme de SHA-256 dans le stockage partagé.
- Accès via /join/<token> : Focus Endurance existant, aucune association permanente d'appareil, aucune connexion Google. Une invitation hors Session Course reste liée au circuit et à l'équipe d'origine. Lecture seule imposée sur le serveur : uniquement flux live et ressources d'affichage accessibles ; mutations Analyzer/Spotter/Recorder interdites.
- Pas de connexion WebSocket Apex supplémentaire depuis le téléphone invité : il reçoit les données Velocity existantes. Sélection du pilote en priorité par ligne Apex suivie dans Session Course.
- Velocity Lab s'ouvre par défaut sur « ASPIRER UNE COURSE », le Recorder manuel déjà indépendant de la Session Course. Les autres onglets du Lab restent disponibles. Collecte des données historiques disponibles dans Apex puis du live, uniquement après clic manuel et jusqu'à STOP (ou limite de sécurité).

## Velocity V7.2.1842 — PIT IN officiel et PIT OUT sans chrono provisoire

- En PIT IN, suppression de l'animation locale des millièmes : seul le compteur Apex à la seconde est affiché, sans extrapolation.
- À la sortie, écran noir pendant la récupération asynchrone du passage historique Apex ; aucun premier temps `03:01` n'est montré.
- À réception de la durée finale Apex en millisecondes (`03:01.019`), elle s'affiche directement pendant 8 secondes complètes à partir de son apparition.
- Attente plafonnée à 20 secondes : si Apex ne répond pas, retour au Focus sans valeur inventée.
- Lecture de l'historique bornée et indépendante du flux live ; isolation des équipes et annulation à la fermeture du Focus.
- Versions Render et cache iPhone actualisés.

## V7.2.1841 — PIT IN animé et PIT OUT 8 secondes
- Le panneau PIT OUT reste visible huit secondes après la sortie des stands, simulation comprise (au lieu de cinq).
- PIT IN : compteur visuel à trois décimales animé à 25 images/s. Les secondes entières restent strictement autoritaires Apex ; seule la fraction est interpolée dans la seconde confirmée. Ainsi, `00:35.853` peut s'afficher sans devancer Apex à `00:36`.
- L'ancre d'animation n'est pas réinitialisée par des actualisations identiques, ni transmise aux autres équipes ou à un nouvel arrêt.
- L'animation ne déclenche aucune requête : mise à jour du texte uniquement lorsque le panneau PIT IN est visible. Pas de modification du moteur de classement, du Recorder ou de la réception Apex.
- Les millisecondes animées pendant l'arrêt ne sont pas des millièmes officiels : la durée définitive reste celle de l'historique Apex à la sortie des stands.


## V7.2.1840 — PIT officiel Apex et affichage HH:MM
- Focus Endurance : le chrono PIT IN provient exclusivement de la cellule `otr|to` du live Apex, sans comptage avec l’horloge du navigateur.
- PIT OUT : conservation de la dernière durée live Apex, avec lecture non bloquante du dernier arrêt terminé depuis l’historique Apex (`D#.P`) pour récupérer la durée en millisecondes lorsque publiée. Aucun millième n’est inventé si Apex ne transmet qu’une valeur à la seconde.
- Réinitialisation des données PIT lors du changement d’équipe suivie pour éviter la contamination entre équipes.
- Format d’affichage du temps en piste en `HH:MM` dans le Focus Endurance et les cartes équipe suivie Analyzer ; les valeurs brutes Apex utilisées par les calculs restent inchangées.
- Aucun changement du classement des derniers chronos ni des calculs KV.

## V7.2.1839 — Badge arrêts Focus Endurance (maquette validée)
- Remplacement du libellé bleu `Arrêts : X` par le chiffre seul, noir sur fond bleu arrondi.
- Badge centré sous la position du dernier chrono, aux proportions et espacements de la maquette fournie (58 % de la zone interne).
- Largeur proportionnelle au chrono, sans agrandissement du bloc ni modification des polices existantes.
- Donnée inchangée : compteur `pit_stops` Apex de l’équipe suivie.
- Version applicative et cache iPhone mis à jour pour rendre le nouveau style visible après déploiement.

## V7.2.1837 — Ajout KCE Misanino Kart Circuit (Italie)

- Nouveau circuit dans `config/circuits.json` : page Apex officielle `https://www.apex-timing.com/live-timing/misanino-kart/` et WebSocket fourni `wss://live-data.apex-timing.com:8043/`.
- Fuseau Europe/Rome et coordonnées géographiques publiées par Misanino pour la météo.
- Statut `testing` : réception des trames live à confirmer pendant une session active.
- Aucun changement aux moteurs Apex, Spotter, KV, Recorder et notation.
- Cache service worker et version applicative incrémentés.

## V7.2.1836 — Consolidation structurelle Spotter / KV, notation Recorder serveur

- **Audit poussé** et documentation dans `AUDIT_SPOTTER_V1836.md` ; couches de score navigateur retirées, résultat SQL de Recorder seul officiel.
- **Une seule identité de course** : `run_id` SQL sert aussi d'epoch pour toutes les notes. Le mode kart survit au redémarrage Render via `velocity_kart_scoring_scope`.
- **Nouvelle course KV** : rotation atomique du registre, de la portée de notation et archivage ; suppression du risque de restituer une note de la course précédente.
- **Scores KV côté Render** : calcul hors live WebSocket, seulement sur Session Course active, stockés par KV et relais dans SQL, préservés contre les mises à jour concurrentes des navigateurs.
- **Backfill Apex sécurisé** : ajout idempotent de la provenance `origin` des tours ; un tour historique sans horodatage de passage n'est jamais affecté à un nouveau relais physique d'après son heure de téléchargement.
- **UI Spotter** : lecture des scores SQL, chronologie persistante, nombre de tours du relais issu du Recorder et message diagnostique si le moteur attend mode/session/tours.
- **Tests** : 48 Python verts ; 5 scripts JavaScript verts et 5 tests historiques JavaScript encore à reprendre. Validation Render + Apex réel indispensable avant course.

## V7.2.1835 — Première consolidation sans changement fonctionnel

- Suppression de l'écriture des notes de relais depuis le rendu HTML du registre : la synchronisation reste assurée par le cycle dédié de 2 secondes, y compris quand le tableau est fermé.
- Regroupement et nommage des tâches périodiques du Spotter pour faciliter leur audit. Fréquences préservées (750 ms, 1 s, 2 s, 3 s).
- Aucune modification du décodage Apex, des formules de notation, du schéma SQL, des routes de nouvelle course ou des identités KV.
- Cette consolidation **ne corrige pas encore** la perte des notes après une nouvelle course KV ; ce diagnostic doit faire l'objet d'une correction distincte et testée.

## V7.2.1834 — Transparence de la chronologie des relais KV

- Les observations initiales sont signalées comme provisoires : elles ne constituent pas la preuve d'un premier relais physique.
- Le dernier relais n'est marqué actif que s'il correspond à l'équipe live ; sinon un avertissement indique qu'une affectation doit être vérifiée, sans inventer de Quick Change ni réécrire l'historique SQL.
- Un compteur TOURS à zéro sans preuve de tours Apex est affiché « — » plutôt que comme une mesure certaine (le flux de Cormeilles n'expose pas de colonne Tours).
- Aucun changement au parseur Apex, à la réception WebSocket, aux scores ou à la persistance SQL.

## V7.2.1833 — Préservation des équipes face aux mises à jour `drteam` Apex

- Le `grid` initial fournit le nom de l'équipe dans la colonne Équipe (`c4`).
- Les messages `drteam` suivants contiennent le pilote courant et son temps de relais dans cette même cellule.
- Le parseur conserve désormais `name` (équipe) et actualise uniquement `pilot` et, si nécessaire, le compteur de relais.
- Aucun changement à la réception WebSocket, aux chronos ou au classement Apex.
- Version applicative synchronisée avec le correctif.

## V7.2.1832 — Stabilité des noms des équipes dans le registre

- Mémorise le dernier nom fiable par identifiant d’équipe Apex pendant la course active.
- Une trame Apex sans libellé ne remplace plus le nom par un tiret.
- Le relais actif récupère son nom depuis l’identité live ou son historique correspondant.
- Les relais terminés et les calculs des scores restent inchangés.

## V7.2.1831 — Notes de relais indépendantes

- NOTE KART conserve son potentiel historique.
- La note du relais actif utilise exclusivement le rythme récent de ce relais et la même référence de comparaison que les karts.
- Les relais terminés ne sont pas modifiés par les actualisations suivantes.
- Nouveau relais : aucune note héritée de la machine précédente ; attente de nouveaux tours.
- Palette et défilement horizontal conservés.

## V7.2.1830 — Palette unifiée des notes de relais
- Notes RELAIS : mêmes seuils et couleurs que NOTE KART (or ≥98, vert ≥90, orange ≥80, rouge <80, gris sans note).
- Défilement horizontal du registre et conservation de la position au rafraîchissement inchangés.
- Aucun changement du moteur de score ni de la collecte Apex.

## V7.2.1829 — Notes des relais en temps réel

- RELAIS actif : mise à jour de la note depuis la même évaluation de kart que NOTE KART, avec statut provisoire.
- Un relais terminé conserve sa dernière note ; aucun écrasement des anciens relais par les scores Velocity des équipes.
- Aucun changement des formules de calcul, des routes ni du schéma SQL.

## V7.2.1828 — Chronologie KV et relais confirmés

- Lors d’un pit-out confirmé, une observation initial-live devenue obsolète pour cette même équipe est remplacée par le relais réel en fin d’historique.
- Les fusions SQL concurrentes empêchent le retour d’une observation initiale supplantée.
- Aucun reclassement automatique en l’absence d’un événement de transfert confirmé.
- Aucun changement au moteur de calcul des chronos, notes ou statistiques Analyzer.

## V7.2.1827 — RELAIS 1 dès la première observation KV (18 octobre 2026)
- Initialisation atomique SQL du premier relais avec l’équipe live, sans inférer de relais antérieurs depuis STATS.
- Rattrapage des KV provisoires existants dont l’historique est vide, sans toucher aux historiques déjà renseignés.
- Fermeture/réouverture : historique conservé ; Nouvelle course KV : nouvelle séquence.
- Aucun changement des moteurs de calcul, des routes ou des données Apex.

## V7.2.1826 — Stabilisation des identites KV et notes (18 octobre 2026)

- Registre Spotter, classement Analyzer et tableau Karts : resolution du KV et de la note via le registre partage de la course en cours.
- Tableau Karts : equipe courante issue de l'affectation live KV ; exclusion des KV non actifs de la vue Quick Change.
- Registre actif : masquage des KV sans affectation live, sans suppression de leur historique archive.
- Moteurs de calcul, routes backend, SQL et STATS Apex inchanges.
- Cache navigateur et numero de version mis a jour.
- A valider en conditions live : quick changes, plusieurs appareils, redemarrage de course.

## V7.2.1825 — Initialisation STATS du registre
- A l'ouverture du registre et apres Nouvelle course KV, prechargement non bloquant des 30 derniers tours Apex STATS de chaque equipe (2 requetes simultanees maximum).
- Chrono POT./REC. : le moteur KV reste prioritaire; en l'absence de reference KV, affichage provisoire des statistiques historiques de l'equipe.
- Les tours anterieurs ne sont jamais attribues retroactivement a un kart physique, ni injectes dans son score : les changements de machine restent fiables.
- Aucun changement aux formules de calcul, aux routes backend ni a la persistence SQL.

## V7.2.1824 — Source KV unique par course
- Identité KV Analyzer/Spotter : lecture du registre SQL actif, sans KV issu de cache hors course.
- Attribution KV au redémarrage explicite d’une course depuis les équipes live.
- Rafraîchissement du registre lorsque sa fenêtre est ouverte.
- Aucun changement aux formules de chrono, de notes ou au moteur de score.

## V7.2.1821 — KV Analyzer et couleurs notes

- Analyzer affiche le KV provisoire déjà attribué dans le registre SQL Spotter, sans le considérer comme une identité physique vérifiée.
- Le moteur de scores continue de traiter ces associations comme LIVE non vérifiées : aucun transfert vers un profil de kart physique.
- Les notes provisoires conservent leur astérisque mais prennent les couleurs des seuils du registre (or/vert/orange/rouge), dans Analyzer et Spotter.
- Aucun changement des formules de chrono, de score, des routes ni du schéma SQL.

## V7.2.1819 — Registre : live prioritaire (18 octobre 2026)

- Correction de l’ordre d’affichage : les équipes Apex actives sont affichées avant les KV historiques sans équipe active.
- Les données Apex (kart, équipe, tours, en piste, dernier) sont immédiatement visibles, même sans KV physique vérifié.
- Conservation des historiques, des scores et de la logique de vérification physique KV ; aucun changement aux moteurs Analyzer ou Spotter.
- Test de non-régression : anciennes lignes KV ne masquent plus les équipes live.

## V7.2.1818 — Registre LIVE et NOTE KART (18 octobre 2026)

- Le registre affiche dès son ouverture les équipes du live Apex, leurs numéros Apex, tours, durée du relais en piste et dernier chrono, **sans attendre un enregistrement historique ni une réponse PostgreSQL**.
- Les lignes d'équipes sans KV vérifié sont **temporaires en lecture seule** (KV `—`) ; aucune nouvelle machine physique n'est créée, aucune attribution artificielle ni écriture dans l'historique.
- Les vrais KV confirmés fusionnent dans la même ligne les mesures Apex et le potentiel du registre ; l'historique par course existant est préservé. Tri et défilement horizontal global inchangés.
- L'estimation REC est calculée provisoirement dès le premier tour valide reçu. La fenêtre POT officielle existante reste celle des **8 tours valides et 6 meilleurs** ; aucune formule de note confirmée n'a été changée.
- Les estimations précoces sont marquées `*` et affichées neutres, jamais enregistrées comme potentiel confirmé.
- Dans le classement général Analyzer, `KART V.` devient `KV` (identification physique vérifiée, sinon tiret), `NOTE` devient `NOTE KART` (potentiel physique officiel ou estimation provisoire signalée). Le Velocity Score demeure dans ses cartes dédiées.
- Note du kart : seuils Gold 98+, vert 90+, orange #FF7300 80+, rouge en-dessous. Les tris « Note » d'Analyzer suivent le potentiel affiché.
- Conserve les protections de concurrence, routes HTTP, FIFO, Recorder et moteur Score Relais V1817, aucune modification de base SQL.
- Tests: `tests/test_live_kart_registry_v1818.js` et suite historique, test de démarrage des routes, comparaison des moteurs inchangés.
- Limite: si le KV physique n'est pas encore établi par Spotter, Velocity peut afficher l'équipe Apex mais ne lui attribue pas de note de kart physique. Les notes sur premier tour restent provisoires et relatives aux profils réellement disponibles.

## V7.2.1817 — Consolidation des écritures KV et du référentiel Analyzer (18 octobre 2026)

- Registre KV : lorsqu’un second appareil travaille sur une révision périmée, le serveur peut désormais conserver les **nouveaux passages historiques** et les **KV créés indépendamment**, sans écraser les notes, chronos, statuts ou passages déjà enregistrés. Mise à jour atomique SQL par identifiant de course et révision.
- Synchronisation du navigateur : en cas de fusion limitée des historiques, Velocity adopte l’état canonique retourné par le serveur ; les passages ajoutés localement pendant la requête et les observations de vitesse plus récentes du seul observateur Apex sont conservés pour nouvel envoi. Retour explicite `history_merge_only`.
- Analyzer Quick Change : pendant le chargement du registre partagé, un profil KV local déjà connu peut encore apparaître avec le libellé **RÉF. EN CHARGEMENT** et un astérisque. Cette estimation est **provisoire et non autoritaire**, n’est pas utilisée comme NOTE officielle ou couleur des karts Spotter. Dès réception du registre, le classement partagé redevient la source de référence.
- Formule POT./RÉC. inchangée ; paramètres Quick Change, FIFO, données du Recorder, calcul de Score Relais et décodage Apex inchangés.
- Tests : écritures concurrentes sur KV différents avec et sans relais, ajout sur un KV existant sans écraser un score récent, dédoublonnage d’événements, séparation stricte des courses, comportement provisoire Analyzer, mise à jour du navigateur pendant un POST.
- Validation de non-régression : inventaire des routes V1814/V1816/V1817, comparaison octet à octet des principaux moteurs, tests Python/JavaScript, simulation du démarrage de Home et des API stratégiques, registre, Spotter et configuration karts.
- Aucun changement de schéma SQL ni suppression des archives. Révision/cache V1817.

**Reste à valider avant usage course :** vrais clients ordinateur/iPhone avec PostgreSQL Render ; collisions métier autres que passages KV ; persistance intégrale des fenêtres Analyzer ; grille complète Recorder ; compensation temporelle des Score Relais.

## V7.2.1816 — Correctif critique HTTP 500 au lancement (18 octobre 2026)

- Correction d’une régression introduite dans `app.py` en V1815 : environ 200 lignes de routes et fonctions Flask avaient été supprimées par erreur. La fonction de stratégie Analyzer contenait accidentellement le code de synchronisation Spotter.
- Restauration depuis V1814 de l’initialisation du stockage partagé, des endpoints Analyzer-strategy, configuration kart, registre KV (lecture/écriture/nouvelle course/archives), arbitrage Apex et état Spotter.
- Conservation des corrections V1815 sur les snapshots Quick Change (invariants métier) et le verrouillage des révisions du registre KV. Le contrat client `registry_updated_at_ms` / `base_updated_at_ms` est bien servi par les API rétablies.
- Version, service worker et cache web actualisés. **Aucune migration ou suppression SQL**.
- Validation supplémentaire : test d’import et des fonctions de l’application avec simulation de Flask, rendu réel du template Jinja, appels réels des méthodes Python et stockage SQLite temporaire. Ce contrôle échouait sur V1815 avec `NameError: _spotter_persistent_store` et réussit sur V1816. Test statique de non-régression des routes.
- Limite : environnement sans Flask installé ; test HTTP Flask/Gunicorn et Render de production non exécutés. Un test sur le Web Service Render reste nécessaire après déploiement.

## V7.2.1815 — Stabilisation prioritaire Analyzer / Spotter (18 octobre 2026)

- Registre KV : révision SQL compare-and-swap via `registry_updated_at_ms` et `base_updated_at_ms`. Un navigateur avec état périmé reçoit 409 et doit se resynchroniser ; copie locale conservée en cas de conflit. Pas de migration destructrice ni de table supprimée.
- Historique KV : conservation des passages au-delà des 80 premiers (limite UI indépendante de la sauvegarde). Le serveur n'applique plus de troncature lors des POST.
- Quick Change : contrôle serveur des invariants sur snapshot (une seule réservation par équipe ; une carte/KV ne peut figurer à deux emplacements ; refus des entrées encore présentes après validation ; pas de KV simultanément en piste et disponible).
- Quick Change : protection de la réconciliation multi-appareils ; deux validations du même entrant vers deux files différentes ne sont plus fusionnées silencieusement. Le second client reprend l'état serveur et doit recommencer son action si nécessaire.
- Pas de Quick Change : statut `pit` restauré en `track` à la sortie Apex, sans mobiliser un autre kart.
- Analyzer Quick Change : la NOTE physique KV utilise comme référence l'ensemble des profils KV du registre SQL de la course, synchronisé entre navigateurs. Les profils LIVE non vérifiés restent visibles à part, sans influencer la note des KV physiques. Formule du score inchangée.
- Un seul détenteur du bail Apex publie la preuve de vitesse dans le registre. Réception des notes du registre toutes les 3 s quand le suivi est actif.
- Tests supplémentaires : concurrence de réservation, révision KV périmée, parcours sans Quick Change, référence physique commune, conservation de 140 passages.

**Limites restantes :** ceci sécurise le protocole existant à base de snapshots, mais ne le remplace pas par les commandes métier atomiques envisagées dans l'audit. Pas de test sur Render de production / iPhone réel ; les chantiers Recorder, datation des Score Relais, persistance complète des profils Analyzer et journal métier append-only sont reportés.

## V7.2.1814 — Nouvelle course KV fiable, sans création de KV fantômes (17 octobre 2026)

- Correctif ciblé du bouton « NOUVELLE COURSE KV » : sa réponse de succès est appliquée immédiatement au navigateur, même si une ancienne requête de lecture est encore en vol.
- Retour utilisateur clair : confirmation de création d’une nouvelle course, compteur 0 KV, rappel que les files Quick Change ne sont pas réinitialisées ; erreur visible si le serveur refuse l’opération.
- Le potentiel Analyzer ne crée plus de KV dans un registre neuf. Une machine n’apparaît qu’après une véritable affectation ou un mouvement Spotter suivi.
- Le bouton est désactivé pendant la requête pour éviter deux créations accidentelles.
- Conservation des archives de courses et du stockage SQL existant ; aucun changement aux notes, au calcul Analyzer, au Quick Change ou aux autres API.
- Tests de non-régression du bouton, des anciennes réponses en vol et de l’absence de KV fantômes inclus.

## V7.2.1813 — Registre KV stable, présentation simple (17 octobre 2026)

- Lecture SQL du registre **passive** : aucun changement de course déclenché par les `GET` ou sauvegardes de fond, même si deux workers Render ont des états Apex différents.
- Les changements de circuit sont effectifs uniquement via une sélection explicite ; une nouvelle Session Course ou « NOUVELLE COURSE KV » démarre explicitement un historique séparé.
- Affichage robuste inspiré de la V1799 : les 14 KV restent visibles en cas de réponse vide transitoire ou d'erreur réseau ; vérification d'un changement réel d'identifiant de course avant remplacement.
- Rafraîchissement en place : les cellules changées sont mises à jour sans reconstruire tout le tableau ni déplacer le défilement global.
- Aucun changement au potentiel Analyzer, aux notes, au FIFO, au registre PostgreSQL existant ni aux archives.

## V7.2.1812 — Stabilisation du registre des karts (17 octobre 2026)

- Le titre Apex `title1` / `title2` est une métadonnée d’affichage, plus un déclencheur de nouvelle course. Empêche le registre KV de basculer entre 14/14 et 0/0 lors de l’alternance des intitulés.
- Seul un changement de circuit, une nouvelle Session Course ou une action explicite « NOUVELLE COURSE KV » ouvre un registre neuf.
- Une réinitialisation du Quick Change, locale ou reçue d’un autre appareil, ne vide plus l’historique KV de la course : sauvegarde SQL et affichage restent indépendants des files.
- Les archives KV antérieures ne sont ni supprimées ni fusionnées automatiquement ; aucune modification du moteur de notation, de la FIFO ou des chronos.
- Tests ajoutés sur alternance de titres, maintien des historiques et protection face aux snapshots Quick Change.

## V7.2.1811 — Isolation du registre KV par course (correction de contamination)

- Origine corrigée : V1810 conservait le registre sous `workspace_id` uniquement, puis fusionnait les KV de plusieurs courses. Deux « KV03 » de courses différentes pouvaient être confondus.
- Nouvelles tables SQL `velocity_spotter_registry_runs` et `velocity_spotter_registry_archive`, sans suppression de l’ancienne table ni altération du Recorder.
- Première connexion : copie du registre V1810 potentiellement mélangé dans une archive « HISTORIQUE ANCIEN — COURSE NON IDENTIFIÉE ». **Aucune réattribution automatique de cette archive à la nouvelle course.** L'ancien enregistrement PostgreSQL reste lui-même inchangé.
- Un identifiant unique accompagne le registre actif ; séparation automatique lors du changement de circuit, de Session Course ou du titre de session Apex. Les métadonnées temporairement absentes ne déclenchent aucune réinitialisation.
- Même circuit et même titre Apex répétés : commande manuelle **NOUVELLE COURSE KV** pour archiver et ouvrir un registre vide. Le bouton existant « Nouvelle course » du calcul de kart ouvre également un nouveau registre.
- Refus HTTP 409 des écritures d’anciens navigateurs/anciennes courses : impossible de fusionner leur historique dans le nouvel événement ; rechargement par le client.
- Le navigateur conserve une sauvegarde locale temporaire de son ancien registre avant migration, puis recharge seulement le run actif depuis SQL. Les anciennes affectations KV ne sont pas recopiées automatiquement dans la nouvelle course.
- Export `ARCHIVES KV` : ZIP distinct pour chaque course terminée, plus index de contexte, sans mélanger avec le live.
- Aucun changement aux calculs POT. Analyzer, aux formules Score Relais, au FIFO ni à la présentation horizontale V1810.
- Tests ajoutés : migration non destructive, courses successives sur le même circuit, changement de circuit/session, absence de contexte temporaire, séparation des espaces, refus d’une ancienne écriture et comportement navigateur.
- Limites : si Apex réutilise exactement le même intitulé sans Session Course, utiliser « NOUVELLE COURSE KV » au départ ; une ancienne archive déjà contaminée ne peut pas être démêlée sans source de référence. Test réel sur Render non effectué.

## V7.2.1810 — Registre en direct, tri et lisibilité

- Un seul tableau KV global, une ligne par kart, défilement horizontal commun : disposition préservée.
- NOTE immédiatement après KV, ÉQUIPE ACTUELLE et durée EN PISTE fournie par Apex dans la même cellule, sans confondre avec la durée totale de course.
- CHRONO POT., CHRONO RÉC., DERNIER au format minutes:secondes.millièmes ; FIABILITÉ remplace STATUT.
- Tri Par défaut (KV numérique croissant), Note (décroissant), Durée de relais (décroissante), sans modifier les machines ni leur historique.
- Actualisation toutes les deux secondes du registre ouvert, préservant défilements horizontal/vertical et tri choisi.
- Capture et résolution du vrai nom d'équipe dans chaque nouvel enregistrement de relais, en conservant la clé Apex en interne et sans inventer de nom pour les anciens identifiants non résolubles.
- POT. et RÉC. de l'Analyzer utilisent les mêmes seuils de couleur que NOTE (Gold ≥98, vert ≥90, orange ≥80, rouge en dessous).
- Aucun changement dans les formules de performance, le classement statistique, l'affectation physique KV ou le stockage Render.

## V7.2.1809 — Registre KV : tableau horizontal unifié et NOTE visible

- Affichage compact : une ligne par machine KV, colonnes fixes et historique complet vers la droite.
- Défilement horizontal **global** (un seul mouvement pour toutes les lignes et colonnes) ; suppression du scroll par historique individuel.
- Renommage de « POT. ANALYZER » en « NOTE » dans le registre uniquement ; valeurs issues du moteur Analyzer inchangées.
- NOTE mise en valeur avec les seuils de potentiel déjà utilisés par Spotter (gold 98+, vert 90+, orange 80+, rouge en dessous, gris si indisponible).
- Noms d'équipes actuelles et historiques : cellules de 30 caractères typographiques, centrées ; au-delà de 30 caractères, troncature avec ellipse et nom intégral accessible au survol.
- Historique des relais conservé dans son ordre d'enregistrement, avec score et couleur historiques inchangés.
- Aucun changement aux moteurs de calcul, au stockage Render, au protocole Apex, au Quick Change ni à la synchronisation multi-appareils.

## V7.2.1808 — Synchronisation Spotter multi-appareils : refonte et tests

- **Cause racine** : les téléphones appairés sans Session Course pouvaient utiliser `LEGACY` pendant que le PC connecté utilisait son propre workspace ; chaque appareil écrivait dans une autre ligne SQL.
- Sessions Velocity et membres d'espaces désormais enregistrés et lus depuis le stockage Recorder commun (Postgres Render), avec migration non destructive depuis l'ancien fichier local lorsque la table est vide, cache 2 s et contrôle de révision sur modification.
- Invitations d'appareils : mémorisation permanente du workspace à la création de l'invitation, puis dans la fiche appareil lors de l'appairage ; fonctionne sans Session Course.
- Appareils anciennement appairés : bouton « SYNCHRONISER APPAREILS » sur les fiches de membres Team, rattachant explicitement leurs appareils à l'espace sélectionné.
- État Spotter V1804 à V1807 : migration en lecture quel que soit l'ancien `app_release` ; la version applicative reste vérifiée pour empêcher une ancienne application de publier un format obsolète.
- Synchronisation de `next_kv_number`, `last_driver_status` et `monitor_primed` pour fiabiliser la reprise d'un autre observateur Apex.
- Élection d'un seul observateur Apex par workspace avec bail de 5 secondes persistant, renouvellement toutes les 2 secondes, reprise automatique après expiration.
- Ecriture concurrencée : `409` renvoie l'état serveur courant ; le client réconcilie les changements indépendants et réessaie avec la nouvelle révision, sans réintroduire un entrant validé ni ignorer une remise à zéro.
- Pannes transitoires du stockage : tentative ultérieure au lieu d'une perte silencieuse de l'écriture ; diagnostic des erreurs.
- Badge ESPACE/R visible sur ordinateur et mobile ; le stockage local SQLite est identifié et le décalage de circuit annoncé clairement.
- Service worker et script bootstrap versionnés 1808 pour invalider les caches iPhone.
- Quatre tests SQL/identité et tests JavaScript du rebase inclus dans `tests/`.
- **Limites** : le journal d'historique KV reste distinct de l'état opérationnel ; pas de validation en production sur deux appareils dans cet environnement ; les anciens appareils appairés doivent être rattachés explicitement via le bouton ci-dessus ; PostgreSQL Render et VELOCITY_SESSION_SECRET stable requis pour un usage multi-appareils fiable.

## V7.2.1807 — Synchronisation Spotter multi-appareils
- Snapshot serveur autoritaire par révision : suppression des fusions locales pour files, entrants et maintenance.
- Une modification distante est appliquée même si le client est sur un écran interactif ; le rendu des formulaires en édition est préservé.
- Diagnostic visible de l’espace de travail serveur et révision, pour comparer mobile et ordinateur.
- Affichage des erreurs réseau et des conflits de synchronisation.
- Conserve les fonctionnalités de V1806, notamment registre KV et scores POT Analyzer.

## V7.2.1806 — Réinitialisation Quick Change synchronisée
- Une remise à zéro distante est appliquée même quand le client était sur un écran de configuration ou possède des écritures locales récentes.
- Effacement sans fusion des files, entrants, maintenance et protections locales au moment du reset.
- Retour automatique de chaque appareil à la configuration des files après reset distant.
- Aucun changement des scores, FIFO et calculs Analyzer.

## V7.2.1805 — Validation Spotter développeur synchronisée
- Ne conserve plus indéfiniment un entrant de simulation local lorsqu’une validation distante l’a supprimé.
- Protège les vrais entrants locaux très récents uniquement s’ils ne sont pas déjà enregistrés dans la file ou la maintenance distante.
- Aucun changement FIFO, couleurs ou calcul Analyzer.

## V7.2.1804 — Potentiel Analyzer sur les cartes, lisibilité et registre KV

- Couleur et note des cartes Spotter basées sur POT. Analyzer du KV, et non sur le score du relais.
- Score numérique seul ; potentiels absents affichés neutres.
- Historique KV en retour à la ligne, sans navigation horizontale.
- Ajustements de lisibilité des cartes.
- Stockage partagé PostgreSQL/SQLite avec révisions atomiques et historique KV fusionné entre appareils.
- Migration prudente du registre local au premier démarrage V1804.
- Potentiel de vitesse du KV partagé par le registre pour cohérence entre appareils.

## V7.2.1803 — synchronisation Spotter, mobile et couleurs
- Contrôle de révision serveur sur toutes les écritures d’état Spotter; rejet 409 d’une écriture obsolète, puis relecture du serveur.
- Suppression de la comparaison d’horloges entre appareils lors de l’application d’une mise à jour.
- Entrants: disposition verticale sur écran mobile, accès aux files et à VALIDER / maintenance.
- Orange RGB(255,115,0), fond Gold brillant pour les karts disponibles notés 98–100.
- Préservation des fonctions de V1802.
- À tester en situation réelle: flux Apex, synchro bidirectionnelle sur deux appareils, conflits simultanés.

## V7.2.1802 — Correctifs groupés (à valider en direct)
- Downloader autonome remis en service avec exclusivité d'un Recorder par circuit.
- Registre KV: scores absents non convertis en zéro; affichage POT. Analyzer via le moteur unique KARTS.
- Carte Spotter: confiance retirée, Score sur une ligne, couleur des disponibles selon score, contours entrants/attente blancs.
- Titres FILE 1/2/3 colorables, sans changer la configuration 1/2/3 files ni le moteur FIFO.
- Recorder: correction collision marqueur de tour / marqueur secteur.
- Confirmation des transitions Apex sur plusieurs lectures ; validations mémorisées localement 12h pour éviter réinjection de l'ancien entrant.

## V7.2.1801 — Historique des notes KV et version affichée
- Enregistrement borné des évolutions POT/RÉC et statut dans le registre KV synchronisé avec Render.
- Export JSON du registre complet (affectations, scores et évolution).
- Mise à jour APP_VERSION et du cache service worker.
- Les historiques antérieurs à cette version ne peuvent pas être recréés si non enregistrés.

## V7.2.1800 — correctifs interface / Spotter (candidat partiel)
- Registre KV : POT, RÉC, DER, kart Apex et équipe sur une seule ligne ; largeur 95 %, historique défilant.
- Radar grand écran : KV, kart Apex, équipe, dernier tour, temps en piste ; défilement vertical conservé.
- Spotter : protection temporaire contre restauration d’une entrée déjà validée par snapshot distant ; déverrouillage au pit-out.
- ATTENTION : récupération des scores relais manquants non corrigée dans ce candidat. Ne pas considérer cette archive comme une version finale validée.

# V7.2.1797 — Persistance Score Relais / Render (mobile 4G)

- Adaptateur vers le **même moteur serveur** de Score Relais (`score_compute`) depuis le Data Recorder.
- Enregistrement idempotent en base d'une cellule par équipe et par relais, incluant score, critères, coefficients et métriques détaillées.
- Conservation des mini-relais sans score, et des anciennes cellules lors des changements de relais.
- Snapshot récupérable depuis Analyzer sans téléchargement ni recalcul des STATS ; requêtes conditionnelles ETag (304).
- Traitement des scores déporté dans un worker distinct du WebSocket Apex pour préserver le live.
- Prise en compte des nouvelles impulsions llp avec `laps=0`, y compris les chronos identiques successifs.
- Reprise robuste des tours en base après redémarrage Render, même avec compteurs partiellement sauvegardés.
- Déclenchement exclusif par Session Course active ; PostgreSQL requis sur Render.
- Aucun changement des règles du classement chrono Focus Endurance / Équipe suivie ni du système Quick Change / KV.
- Les scores Potentiel / Vitesse récente par KV ne font pas partie de cette centralisation.

# V7.2.1796 — Mobile 4G / Collecte Session Course

- Le Recorder Apex/Velocity Score démarre uniquement lors de la création explicite d'une Session Course, et s'arrête à sa clôture.
- Sur Render, PostgreSQL (`DATABASE_URL`) est indispensable avant de créer une Session Course enregistrée ; échec explicite sans démarrage silencieux.
- Les données de Sessions Course sont restaurées depuis la base après redémarrage Render. Une Session Course ne crée jamais plus d'un Recorder pour un circuit : protection contre les collectes concurrentes.
- Sécurité de durée maximale (30 h par défaut, configurable via `VELOCITY_RECORDER_MAX_HOURS` jusqu'à 72 h), y compris après redémarrage du service.
- REST `GET /api/race-session/score-snapshot`: derniers Velocity Scores et Score Relais de chaque équipe depuis le Recorder persistant ; pas de recalcul Apex en consultation.
- HTTP `GET /api/state` conserve la cadence live existante, ajoute ETag/304 exact et compression gzip rapide pour mobile. Jamais de délai artificiel ajouté à la réception d'un chrono.
- Affichage mobile orienté mode actif et chargement des scores persistés à la demande, en restant sur le même moteur Apex.
- Les scores récents de kart KV nécessitent toujours une affectation Spotter confirmée; pas d'attribution de machine depuis le numéro Apex.

> Point de vigilance: le Recorder sauvegarde les Velocity Scores, tours et événements ; les nouveaux scores Potentiel/Vitesse récente KV ne sont pas encore recalculés de manière autonome sur Render dans cette version. Ils restent issus du live navigateur et du registre Spotter. Il faudra centraliser leurs événements KV pour permettre un calcul serveur exact.

# V7.2.1795 — CHOIX KART FIXE / QUICK CHANGE DÉPLACÉ DANS SPOTTER

- Supprime le bloc « Gestion des karts · Endurance » de la Home : retour à l'accueil d'origine, utilisable en Qualification, Sprint et Endurance.
- Ajoute dans Spotter un bouton compact « MODE KARTS » (desktop) et un accès adapté sur mobile.
- Le choix **Kart fixe / Quick Change** et « Nouvelle course » sont regroupés dans une fenêtre de configuration Spotter, sans encombrer la Home.
- Conserve l'API de paramétrage serveur `/api/kart-setup`, la réinitialisation sécurisée des scores et les KV physiques suivis par Spotter.
- Aucun changement au moteur Potentiel / Vitesse récente, au Score Relais, ni à la logique P1/P2/P3 partagée entre Équipe suivie et Focus Endurance.
- Service worker et numéro de version incrémentés pour éviter de conserver l'ancien écran en cache.

# V7.2.1794 — MODES KART FIXE / QUICK CHANGE + VITESSE LIVE KART

- Ajoute sur la Home le mode de course **Kart fixe** / **Quick Change** (choix partagé dans la Session Velocity, enregistré par le serveur actif).
- Les notes de vitesse sont isolées par session Velocity, circuit et identifiant de course. Bouton « Nouvelle course » pour réinitialiser les notes sans supprimer l’historique des affectations Spotter.
- Kart fixe : associe les chronos à la machine de l’équipe pendant la course. Le passage aux stands relance l’analyse de vitesse récente sans effacer le potentiel démontré.
- Quick Change : associe les chronos uniquement au **KV physique confirmé** dans le registre Spotter ; le numéro Apex ne suffit jamais pour identifier une machine. Les passages non confirmés ne sont pas notés.
- Nouvel onglet **KARTS** dans Analyzer, à côté des vues VELOCITY et SCORE RELAIS conservées : **Potentiel démontré** (meilleure fenêtre 10 tours / 6 rapides, au moins 8 exploitables), **Vitesse récente** (relais actuel), écart au meilleur et indicateur provisoire/confirmé.
- Scores de vitesse /100 proportionnels aux écarts chronométriques (10 points par 1 %), sans contribution de la régularité ni du nombre de tours. Indice de confiance indépendant : deuxième fenêtre non chevauchante dans les 0,3 %.
- Les impulsions Apex `llp` alimentent la nouvelle note au fil des tours ; on ignore les tours IN et la première sortie, comme dans le classement de chrono V1793. Filtrage par machine/relais, pas par vitesse globale du plateau.
- Registre KV : mémorise les meilleures références et permet une reprise de potentiel sur un autre appareil (quand l’état du suivi est confirmé et compatible avec la même course). La vitesse récente ne suit pas l’ancien pilote.
- **Équipe suivie** et **Focus Endurance** restent raccordés à `velocityLiveLastLapRanking()` : même position du dernier chrono piste valide, indépendamment du compteur Tours. Équipe suivie n’affiche plus un chrono brut lorsque le classement partagé est indisponible.
- Le moteur historique « SCORE RELAIS » reste inchangé pour comparaison.

**Limites :** nouveau score = vitesse **démontrée**, pas niveau mécanique certain d’un kart qui n’a jamais roulé vite. Pas de correction temporelle fiable lorsque les horodatages de passage Apex ne sont pas disponibles. La collecte live démarre à la réception des événements sur le navigateur ; pas de reconstruction automatique d’une course antérieure.

# V7.2.1793 — CORRECTION CLASSEMENT DERNIER CHRONO ENDURANCE

- Focus Endurance / Analyzer : le renouvellement du dernier chrono ne dépend plus du compteur `laps`.
- Chaque vraie mise à jour Apex `llp` (`Dernier T.`) reçoit désormais un marqueur `last_lap_updated_at`, y compris si deux tours consécutifs ont exactement le même chrono.
- Le classement P1/P2/P3 compare donc bien le dernier tour piste valide connu de chaque équipe sur les layouts Apex sans colonne Tours.
- Conservation de la règle stands : le passage aux stands et le premier tour de sortie ne remplacent pas la dernière référence piste valide.
- Aucun autre comportement de la V7.2.1792 n'est modifié.

# V7.2.1792 — AJOUT KARTING DE SAINTES

- Ajout de Karting de Saintes au catalogue des circuits Velocity.
- Live Apex : https://www.apex-timing.com/live-timing/karting-de-saintes/
- WebSocket Apex : wss://live-data.apex-timing.com:8583/
- Configuration déclarée en test jusqu’à validation pendant un live actif.
- Aucune modification des modules Analyzer, Focus, Spotter ou Velocity Score.

# V7.2.1791 — SCORE RELAIS persistant Analyzer / longues endurances

- Les caches de reconstruction **SCORE RELAIS** ne dépendent plus uniquement d'un fichier JSON éphémère du serveur.
- Sur Render avec `DATABASE_URL`, l'historique calculé est enregistré dans PostgreSQL via `velocity_analyzer_relay_cache`.
- Le cache est rattaché à la **Session Analyzer active** en plus du circuit et de la session Apex, pour éviter tout mélange entre deux courses.
- Après refresh, reconnexion ou redéploiement, Analyzer recharge le cache persistant et ne repart plus systématiquement d'une reconstruction vierge.
- Les données restent incrémentales : le moteur réutilise le cache existant et ne reconstruit que ce que sa signature live impose de rafraîchir.
- Un miroir JSON reste disponible uniquement comme secours/développement local lorsque PostgreSQL n'est pas persistant.
- Aucun changement de formule du Velocity Score.

# V7.2.1790 — Position du chrono live

- Focus Endurance et Analyzer > Équipe suivie utilisent désormais exactement le même calcul.
- Compare le dernier tour piste valide de chaque équipe, indépendamment du numéro de tour.
- Les passages aux stands et le tour de sortie associé ne remplacent pas la dernière référence piste valide.
- Le classement se recalcule en live à chaque mise à jour Apex.

## V7.2.1788 — Numéro et nom d’équipe Spotter

- Affiche le numéro d’équipe au-dessus du nom dans Spotter et Analyzer.
- Verrouille le libellé sur le nom d’équipe canonique par `apex_row` : le pilote ne remplace plus le nom d’équipe.
- Conserve un numéro d’équipe stable pendant les Quick Changes.

# V7.2.1787 — SPOTTER : option Pas de Quick Change

## Correction V7.2.1787

- Ajout d’un choix **✕** à droite des boutons FILE 1 / FILE 2 / FILE 3 sur chaque kart entrant.
- Le choix ✕ signifie **Pas de Quick Change** : après validation, l’équipe disparaît immédiatement de la zone Karts entrants.
- Aucun kart disponible n’est réservé et aucune file Quick Change n’est modifiée.
- L’équipe reste marquée aux stands jusqu’à la véritable transition Apex `pit -> track`.
- Le bouton **WARNING MÉCA** reste inchangé, sous les choix et à droite du bouton VALIDER.
- L’identité canonique `apex_row` de la V7.2.1786 est conservée afin qu’un changement d’affichage équipe/pilote ne fasse pas réapparaître l’entrant.

---

# V7.2.1786 — SPOTTER : identité canonique équipe/pilote

## Correction V7.2.1786

- L'identité opérationnelle du Spotter repose sur `apex_row` lorsqu'il est disponible.
- Un même `apex_row` reste une seule équipe même si Apex alterne entre le nom de l'équipe et le nom du pilote.
- Les `assignments`, `incoming`, `reservedTeam`, `lastDriverStatus`, files et maintenance sont remappés vers cette identité canonique.
- Les doublons d'entrants sont fusionnés.
- Si une ancienne sauvegarde contient deux karts réservés pour la même équipe, une seule réservation est conservée et l'autre kart redevient disponible.
- L'affichage conserve un libellé humain lisible ; la clé `apex:<row>` n'est pas affichée à l'utilisateur.

# V7.2.1785 — SPOTTER : sortie des pits autoritaire

## Correction V7.2.1785

- Une vraie transition Apex **stands → piste** retire désormais toujours l'équipe de `Karts entrants`.
- Si un kart de remplacement avait déjà été réservé, le fonctionnement Quick Change existant est conservé : le kart réservé est affecté à l'équipe.
- Si l'équipe ressort avant validation dans une file, l'entrant est supprimé sans déplacer artificiellement un kart de file.
- La sélection de file éventuelle de cet entrant est nettoyée et l'affectation de l'équipe repasse en état `track`.
- La logique est identique dans Spotter et dans la carte Spotter d'Analyzer puisqu'ils partagent le même état.

# V7.2.1784 — SPOTTER : état conservé entre versions

## Correction V7.2.1784

- Une mise à jour de Velocity ne supprime plus automatiquement la configuration Spotter enregistrée dans le navigateur.
- Les files, affectations, maintenance, entrants et état opérationnel compatibles sont migrés vers la nouvelle release.
- La purge reste réservée aux sauvegardes réellement incompatibles et aux changements de circuit/réinitialisations explicites.
- Une vraie transition Apex **piste → stands** est désormais autoritaire même si le détecteur générique `sessionActive` hésite momentanément.
- Le garde-fou `sessionActive` reste actif lors de l'initialisation afin de ne pas remplir `Karts entrants` avec une ancienne grille Apex laissée intégralement IN après une session terminée.
- Analyzer continue de lire le même état Spotter partagé.

# V7.2.1783 — ANALYZER : Position du chrono au même numéro de tour

## Correction V7.2.1783

- La carte **ÉQUIPE SUIVIE > Position du chrono** ne compare plus uniquement les équipes dont le compteur de tours courant est identique.
- Velocity conserve désormais une archive légère des derniers chronos par numéro de tour pour chaque équipe.
- Si l'équipe suivie termine le tour N, son chrono est comparé aux chronos du **tour N** déjà réalisés par le reste de la grille, même si certaines équipes sont depuis passées au tour N+1 ou au-delà.
- Les équipes qui n'ont pas encore réalisé le tour N ne sont pas intégrées : la position peut donc évoluer à mesure que le plateau termine ce même tour.
- L'historique est automatiquement purgé si un compteur de tours repart en arrière (nouvelle session/run) et limité à 30 tours par équipe.

# V7.2.1782 — ANALYZER : secteurs STATS serveur partagés

## Correction V7.2.1782

- Le moteur serveur **SCORE RELAIS** renvoie désormais aussi les agrégats secteurs calculés depuis les mêmes STATS Apex `.L`.
- Pour chaque équipe : meilleur S1/S2/S3 du **relais courant**, meilleur S1/S2/S3 **équipe**, nombre de secteurs et meilleur tour équipe.
- Le **CLASSEMENT SECTEURS** est reconstruit automatiquement à partir de ces données STATS, sans nouvelle requête Apex côté navigateur.
- `MEILLEUR DU RELAIS`, `MEILLEUR ÉQUIPE` et `THÉORIQUE RELAIS` utilisent la même source.
- Après un passage aux stands, les meilleurs secteurs du relais courant repartent à zéro ; l'historique `MEILLEUR ÉQUIPE` est conservé.
- Le flux S1/S2/S3 live de V7.2.1780 continue d'alimenter `TOUR EN COURS` et peut améliorer immédiatement le relais courant entre deux reconstructions STATS.
- Le cache serveur tient maintenant compte du nombre de tours en plus du nombre d'arrêts afin d'éviter de republier un relais courant obsolète après un refresh.

# V7.2.1781 — ANALYZER : cache STATS partagé pour les secteurs

## Correction V7.2.1781

- Le cache STATS déjà téléchargé par **SCORE RELAIS** est désormais réinjecté directement dans `analyzerLearning`.
- Les données `.L` déjà disponibles alimentent à nouveau :
  - **MEILLEUR DU RELAIS** ;
  - **MEILLEUR ÉQUIPE** ;
  - **THÉORIQUE RELAIS** ;
  - **CLASSEMENT SECTEURS**.
- Aucune seconde requête Apex n'est ajoutée : l'ancien pipeline automatique `analyzerHydrateActiveRelays()` reste désactivé.
- `TOUR EN COURS` conserve la source chrono live S1/S2/S3 introduite en V7.2.1780.
- Les données des sessions historiques `S#...` ne sont jamais mélangées à la course live.

# V7.2.1780 — ANALYZER : secteurs chrono Apex autoritaires

- Corrige la source des secteurs : cellules S1/S2/S3 Apex, et non durées de tracking `* / *i1 / *i2`.
- Alimente en live TOUR EN COURS, records du relais/équipe et classement secteurs.
- Conserve le mapping dynamique `data-type` introduit en 1779.
- Aucun changement sur Score Relais, Velocity Score, Recorder, Spotter ou Focus.

# V7.2.1779 — ANALYZER : mapping dynamique des colonnes secteurs Apex

- Le `grid||` de chaque session devient la source de vérité du mapping `data-type -> cX`.
- Suppression de toute dépendance fonctionnelle à un numéro de colonne fixe pour S1/S2/S3 côté flux navigateur.
- Les cellules live `rXXXXXcY|code|valeur` sont interprétées selon le schéma de la session courante.
- Les updates `s1`, `s2`, `s3` alimentent immédiatement `velocityApexMap.currentSectors`, MEILLEUR DU RELAIS / MEILLEUR ÉQUIPE et le CLASSEMENT SECTEURS.
- Les impulsions Apex natives `*`, `*i1`, `*i2` restent exploitées en parallèle ; aucune attente de fin de tour.
- Le GRID initial n'est pas pris pour un tour en cours : il sert uniquement à reconstruire le schéma.
- Correction ciblée Analyzer ; Score Relais, Recorder, Spotter et Focus inchangés.

# V7.2.1778 — ANALYZER : cache secteurs LIVE autonome

- Le cache des meilleurs secteurs ne dépend plus de la présence immédiate de `state.drivers`.
- Les impulsions Apex LIVE déjà présentes dans `velocityApexMap.currentSectors` alimentent immédiatement MEILLEUR DU RELAIS / MEILLEUR ÉQUIPE et le CLASSEMENT SECTEURS.
- Ajout d’un filet de sécurité dans `analyzerLiveSectorBestFor()` pour promouvoir les secteurs live même si l’événement est arrivé avant le rattachement de la row au pilote.
- Aucun changement du protocole Apex, du Score Relais, du Recorder, du Spotter ou des Focus.

# V7.2.1777 — ANALYZER : classement secteurs Apex LIVE

- Base : V7.2.1776.
- Correction de la régression du **Classement secteurs** après l’optimisation du pipeline STATS / Score Relais.
- Le classement secteurs consomme désormais directement les mêmes impulsions Apex live que **TOUR EN COURS** : `*` → S1, `*i1` → S2, `*i2` → S3.
- Mise à jour du classement **dès le passage de chaque secteur**, sans attendre la fin du tour.
- Les meilleurs S1 / S2 / S3 du relais courant et de l’équipe sont mémorisés incrémentalement côté navigateur, sans requête Apex supplémentaire.
- Le **THÉORIQUE RELAIS** se met à jour dès que tous les secteurs nécessaires ont été reçus.
- Détection dynamique conservée : 3 secteurs confirmés immédiatement par `*i2`; 2 secteurs confirmés au début du tour suivant si le tour précédent contenait S1 + S2 sans S3.
- Avant confirmation, les colonnes live restent visibles pour ne jamais confondre un S3 encore à venir avec une piste à 2 secteurs.
- Garde-fou sur les valeurs secteurs manifestement aberrantes afin qu’une impulsion parasite ne puisse pas prendre la tête du classement.
- Entrée / sortie stands : le cache du relais est remis à zéro au PIT OUT; le meilleur équipe reste conservé.
- Aucun retour de l’ancien second pipeline STATS : **aucune surcharge serveur / Render ajoutée**.
- Score Relais, Velocity Score, Recorder, Spotter et Focus inchangés.

# V7.2.1776 — SCORE RELAIS : cache incrémental 24H

- Base : V7.2.1775.
- Aucun changement de l'algorithme Velocity / Score Relais.
- Nouveau cache serveur persistant par circuit + session + ensemble de lignes Apex.
- Première reconstruction : fonctionnement identique à V7.2.1775.
- Reconnexion avec le même nombre d'arrêts :
  - résultat Score Relais complet servi directement depuis le cache ;
  - aucune nouvelle récupération des milliers de tours Apex ;
  - aucun nouveau calcul global nécessaire.
- Pendant une course Live :
  - une équipe dont le nombre d'arrêts n'a pas changé réutilise son historique déjà reconstruit ;
  - seules les équipes ayant effectué un nouvel arrêt retournent dans STATS Apex ;
  - le calcul Velocity global est ensuite recalculé avec la population complète cache + données fraîches, afin de conserver exactement la même formule.
- Le relais courant continue d'être calculé en Live côté Analyzer et n'est pas figé par le cache.
- Cache final indexé par signature `row Apex : nombre d'arrêts`.
- Cache disque borné aux 12 sessions les plus récentes.
- Changement de circuit/session : namespace de cache distinct, aucune contamination.
- `force=true` permet au moteur de reconstruire intégralement si nécessaire.
- Statut final indique désormais :
  - `cache instantané`, ou
  - nombre d'équipes réutilisées / actualisées.
- UI stable V7.2.1775 conservée.
- Velocity Lab / Data Recorder inchangés.

# V7.2.1775 — SCORE RELAIS : UI stable sans clignotement

- Base : V7.2.1774.
- Aucun changement du moteur serveur ni de l'algorithme Velocity.
- Correction du clignotement de la progression :
  - le polling serveur ne remplace plus le contenu de la carte SCORE RELAIS ;
  - la barre de statut est mise à jour indépendamment du tableau ;
  - `renderAnalyzer()` ne reconstruit plus la structure SCORE RELAIS à chaque rafraîchissement Live.
- Correction des flèches ← / → :
  - l'en-tête et les boutons restent dans le DOM ;
  - plus de disparition/recréation sous la souris ;
  - clics et hover stabilisés ;
  - déplacement toujours de 3 relais par clic.
- Progression corrigée :
  - récupération STATS = 0 à 90 % ;
  - phase calcul = barre animée à 90 % avec `…`, jamais un faux 100 % ;
  - 100 % uniquement lorsque le backend retourne réellement `done`.
- Après traitement terminé, une croix `×` apparaît à droite de 100 %.
  - clic = masque uniquement le bandeau de statut ;
  - scores et tableau restent affichés.
- Un nouveau traitement réaffiche automatiquement le bandeau.
- Velocity Lab / Data Recorder inchangés.

# V7.2.1774 — SCORE RELAIS : progression visible + flèches de navigation

- Base : V7.2.1773 Server Relay Engine.
- Aucun changement du moteur serveur ni de l'algorithme Velocity.
- Indicateur visuel permanent du traitement SCORE RELAIS :
  - TRAITEMENT STATS EN COURS ;
  - progression X / N équipes ;
  - équipe en cours ;
  - barre et pourcentage ;
  - CALCUL DES SCORES RELAIS ;
  - TRAITEMENT TERMINÉ + durée du job ;
  - état d'erreur visible si le serveur échoue.
- Navigation horizontale R1 → dernier relais :
  - boutons ← / → placés à droite de ÉQUIPE / PILOTE ;
  - déplacement de 3 relais par clic ;
  - colonnes TOP / POS / KART / ÉQUIPE-PILOTE restent fixes ;
  - boutons désactivés automatiquement au début / à la fin ;
  - trackpad / tactile restent disponibles.
- Velocity Lab / Data Recorder inchangés.

# V7.2.1773 — SCORE RELAIS serveur pour longues endurances

- Base : V7.2.1772.
- Aucun changement de la formule Velocity / Score Relais.
- Nouvelle architecture pour les 12H / 24H :
  - le navigateur ne récupère plus et ne calcule plus 40 000 à 70 000 tours ;
  - le backend Python récupère les STATS Apex ;
  - le backend découpe les tours avec les PITS ;
  - le backend applique la logique Score Relais ;
  - Chrome reçoit uniquement une matrice compacte R1 / R2 / R3...
- Reconstruction lancée comme job serveur en arrière-plan avec progression pollée par Analyzer.
- Jusqu'à 4 équipes Apex récupérées en parallèle côté serveur.
- 1500 tours par équipe par défaut ; passage à 3000 uniquement si Apex prouve que l'historique est tronqué.
- Qualification historique non recherchée automatiquement : R1 fonctionne sans qualification et cette donnée facultative ne peut plus bloquer une 24H.
- Changement de circuit/session :
  - annulation immédiate du job côté navigateur ;
  - demande d'annulation envoyée au serveur ;
  - une réponse d'un ancien circuit ne peut pas contaminer le circuit courant.
- Le relais courant reste calculé en Live dans le navigateur, tour après tour.
- Aucun fallback vers le calcul massif navigateur si le serveur échoue : priorité à la stabilité de la page.
- Velocity Lab / Data Recorder inchangés.

# V7.2.1772 — SCORE RELAIS : fenêtre STATS 1500 par défaut

- Base : V7.2.1771.
- Aucun changement de l'algorithme Velocity / Score Relais.
- Suppression de l'heuristique qui choisissait 3000 tours à partir du nombre d'arrêts.
- Une endurance sans nombre de tours Live connu démarre désormais directement avec une fenêtre de 1500 tours.
- La fenêtre 3000 n'est utilisée que si une réponse 1500 valide prouve réellement que l'historique est tronqué (`oldestLap > 1`).
- Une requête STATS qui timeout/échoue n'est plus répétée une seconde fois avec la même grosse fenêtre.
- Timeout standard du moteur SCORE RELAIS réduit à 8 secondes par équipe.
- Les logs indiquent maintenant `oldestLap`, `newestLap`, fenêtre, taille de réponse et durée.
- La qualification reste optionnelle/non bloquante comme en V7.2.1771.
- L'annulation au changement de circuit/session reste inchangée.
- Le calcul Live du relais courant et la formule Velocity restent inchangés.

# V7.2.1771 — Qualification non bloquante pour SCORE RELAIS

- Base : V7.2.1770 Clean Engine.
- Aucun changement de l'algorithme Velocity / Score Relais.
- La qualification devient strictement optionnelle et ne peut plus bloquer une reconstruction d'endurance.
- Timeout navigateur ajouté aux requêtes Apex History / Sessions.
- Recherche de qualification : timeout 2,5 s.
- Test unique du snapshot de la qualification avant toute requête équipe.
- Si la session est listée mais son snapshot est vide, inaccessible ou expiré :
  - abandon immédiat de la qualification ;
  - aucune requête qualification par équipe ;
  - calcul des Scores Relais directement avec `qualification = null`.
- Si le snapshot existe mais les détails d'une première équipe sont inaccessibles :
  - arrêt immédiat de la phase qualification pour éviter des dizaines de timeouts identiques.
- Budget global qualification : 8 s maximum ; au-delà, Velocity calcule sans qualification.
- Changement circuit/session continue d'annuler immédiatement le job en cours.
- Le Live et l'algo Velocity restent inchangés.

# V7.2.1770 — SCORE RELAIS : moteur STATS propre

- Base : V7.2.1769.
- Algorithme Velocity / notation des karts et relais STRICTEMENT inchangé.
- Suppression de la plomberie accumulée autour de SCORE RELAIS :
  - plus de double lancement caché dans `renderAnalyzer`;
  - plus de second pipeline STATS pour hydrater le relais ;
  - plus de cascade systématique 30 → 100 → 300 → 750 → 1500 → 3000.
- Nouvelle collecte simple par équipe :
  1. `row Apex`;
  2. UNE requête combinée STATS `.L + .P + .INF`;
  3. parsing des tours et des passages aux stands depuis la même réponse;
  4. découpage R1 / R2 / R3... avec la logique existante;
  5. passage dans `analyzerRelayScoreCompute()` inchangé.
- Fenêtre choisie directement selon la profondeur de la course :
  - petite course : 750 tours;
  - endurance normale : 1500;
  - longue endurance / beaucoup de PITS : 3000.
- Une seule montée de fenêtre possible uniquement si Apex prouve que l'historique retourné est tronqué.
- Reconstruction séquentielle équipe par équipe pour préserver le Live.
- Isolation stricte par circuit/session :
  - changement de circuit/session = annulation immédiate du job précédent;
  - vidage du cache et des résultats SCORE RELAIS de l'ancien circuit;
  - toute réponse STATS tardive de l'ancien circuit est rejetée.
- Correction du bug observé : Kartland ne peut plus continuer la reconstruction `3/44 · BSE RACING` d'Alain Prost A.
- La qualification R1 utilise elle aussi la nouvelle requête combinée propre.
- Le Score du relais en cours reste calculé en Live tour après tour.
- Velocity Lab / Data Recorder non modifiés.

# V7.2.1769 — Score Relais : retour au Live progressif + historique STATS en arrière-plan

- Base STRICTE : V7.2.1768. Velocity Lab / Data Recorder / design Lab conservés.
- Audit V7.2.162 vs V7.2.1768 :
  - `analyzerLearnFromState()` est strictement identique ;
  - `analyzerRelayMetrics()` est strictement identique.
  Le moteur historique sait donc toujours calculer le Score du relais courant tour après tour.
- La surcouche STATS a été introduite en V7.2.107 pour unifier SCORE RELAIS, classement VELOCITY et Velocity Lab.
- V7.2.1769 sépare clairement les responsabilités :
  - RELAIS ACTUEL : Score Live progressif, mis à jour à chaque tour ;
  - RELAIS TERMINÉS / historique : reconstruction canonique depuis STATS Apex.
- Une seule chaîne STATS en arrière-plan ; suppression du second pipeline d'hydratation automatique concurrent.
- Reconstruction automatique de l'historique dès la connexion, sans interrompre le WebSocket Live.
- Après un nouvel arrêt, consolidation STATS du nouvel historique ; les équipes inchangées utilisent le cache.
- Fenêtre STATS choisie directement selon les tours / arrêts connus (ex. 1379 tours → 1500 ; 31 PITS → 100).
- Retries conservés sur les réponses PITS Apex temporairement vides.
- Optimisation des références temporelles du Score Relais par index de tours : même formule, mêmes cohortes, beaucoup moins de rescans.
- Yield navigateur entre les équipes pour laisser le Live, le classement et l'UI respirer.
- Aucun changement de formule du Score Relais.
- Aucun fichier spécifique Velocity Lab / Data Recorder modifié.

# V7.2.1768 — Focus Sprint : delta identique au Focus Endurance

- Le delta avant/arrière du **Focus Sprint** utilise désormais exactement les mêmes dimensions que le **Focus Endurance**.
- Même comportement responsive sur smartphone.
- Même taille dédiée sur iPhone en paysage virtuel.
- Aucun changement sur les calculs de delta, les couleurs, les chronos, les pénalités ou les autres modes Focus.

# V7.2.1767 — Focus Sprint / Qualification : header en haut

- Correction ciblée du paysage virtuel iPhone : les headers **Sprint** et **Qualifications** ne sont plus étirés sur toute la surface du Focus.
- Le titre, le filet coloré et le bouton de fermeture restent désormais dans une barre fixe en haut, avec le même positionnement que **Focus Endurance**.
- Aucun changement métier sur Sprint, Qualification, Endurance, pénalités, chronos ou Analyzer.

# V7.2.1766 — Focus Sprint & Focus Qualification

- Focus Sprint aligné sur la structure du Focus Endurance.
- Bas gauche Sprint : temps restant de la session (ou progression en tours).
- En-tête Sprint avec filet bleu.
- Nouvelle pénalité du pilote/équipe suivi : plein écran noir 4 secondes, nom puis pénalité, depuis la même source PÉNALITÉS ET INFORMATIONS qu’Analyzer.
- Focus Qualification : titre Qualifications + filet rouge.
- Bloc temps restant réduit de 50 % en largeur (25 %), bloc meilleur temps porté à 75 %.
- Correction du nom du détenteur du meilleur temps : calcul direct depuis le GRID live au lieu de dépendre de l’identifiant DOM Apex.
- Chrono du meilleur temps fortement agrandi pour exploiter toute la case.

# V7.2.1765 — Classement Live : purge des rows Apex obsolètes

- Un nouveau `grid||` Apex complet devient la liste autoritaire des concurrents actuellement présents dans le classement général live.
- Purge ciblée des rows absentes du nouveau GRID dans `ApexTable`, `ApexInterpreter` et `ProtocolEngine`.
- Analyzer, Qualification, Sprint et Endurance ne conservent plus les anciens karts sortis de la grille et ne dupliquent plus un kart réapparu avec une nouvelle row Apex.
- Un GRID vide peut désormais vider le classement live précédent.
- Historique, Recorder/Postgres, Velocity Score, classement virtuel, classement secteurs et Spotter restent inchangés.

# V7.2.1764 — Data Recorder : STOP durable et verrou Render

- Correction du Recorder qui pouvait repasser en **REC** après un arrêt/export : l’ordre utilisateur est désormais stocké dans Postgres via `desired_status` et devient la source de vérité.
- Ajout d’un **lease Postgres** avec propriétaire et heartbeat : pendant un déploiement Render avec chevauchement d’instances, une seule instance peut posséder le WebSocket d’un Recorder.
- Ajout d’un superviseur de reprise : si la nouvelle instance Render démarre avant l’expiration du lease de l’ancienne, elle retente automatiquement l’adoption toutes les 3 secondes au lieu d’abandonner le Recorder.
- `ARRÊTER` écrit d’abord l’état **stopped** dans Postgres puis ferme le worker local ; tout worker concurrent perd automatiquement son lease et se coupe.
- Un Recorder stoppé n’est plus repris par `resume_active()` après redémarrage ou redéploiement, même si un ancien worker tente encore d’écrire un statut runtime actif.
- L’interface se base sur l’état durable : une course terminée reste dans **COURSES ENREGISTRÉES** avec **EXPORT COMPLET ZIP** et **SUPPRIMER**.
- Les compteurs sont réalignés sur les lignes réellement présentes en base lors du STOP et avant chaque export, notamment pour éviter l’écart entre tours tentés et tours uniques Postgres.
- Migration Postgres/SQLite automatique : aucune manipulation de base n’est requise au déploiement.
- Aucun changement sur le backfill historique Apex, Velocity Score, secteurs, pits ou les trois modes de Velocity Lab.

# V7.2.1763 — Data Recorder : rattrapage historique Apex

- Au démarrage d’un REC, le Recorder ouvre immédiatement le WebSocket live puis lance en parallèle une **synchronisation historique Apex** pour chaque équipe déjà présente sur la grille.
- Récupération rétroactive des **tours depuis le début de la session active**, avec S1/S2/S3 et arrêts stands disponibles via l’historique Apex, même si le REC est lancé plusieurs heures après le départ.
- Fenêtres historiques adaptatives jusqu’à 3000 tours par équipe afin de retrouver le tour 1 sans charger inutilement Apex sur les sessions courtes.
- Déduplication : un tour/pit/secteur déjà capté en live n’est pas compté deux fois lorsque le backfill le retrouve.
- Réconciliation automatique toutes les 5 minutes et immédiatement après une reconnexion WebSocket afin de réparer les éventuels trous de collecte.
- Le calcul Velocity Score est suspendu pendant la synchronisation initiale puis recalculé sur l’ensemble des tours récupérés avant de reprendre les snapshots live habituels.
- Le Data Recorder affiche désormais l’état **HISTORIQUE APEX** et le nombre d’anciens tours/événements stands récupérés.
- Le Recorder reste volontairement **manuel à l’arrêt** : une absence de données Apex ne termine jamais automatiquement un REC.
- Les trames WebSocket brutes antérieures au démarrage du REC ne peuvent pas être reconstituées ; seuls les historiques structurés qu’Apex expose encore sont rattrapés.

# V7.2.1762 — Identité Velocity Lab : Erlenmeyer

- Remplacement de l’éprouvette du header Velocity Lab par un **Erlenmeyer rouge** en SVG, dessiné dans la même direction artistique que les icônes rouges de la Home.
- Suppression du filet vertical entre **VELOCITY** et **LAB**.
- **LAB** utilise désormais le même wordmark, la même taille et le même poids visuel que **VELOCITY**.
- L’Erlenmeyer est dimensionné à la hauteur du wordmark et reste aligné sur la même ligne.
- Les trois modes **Comparaison**, **Score Sprint — Expérimental** et **Data Recorder** restent inchangés et opérationnels.
- Aucun changement sur les algorithmes, le Data Recorder ou Render Postgres.

# V7.2.1761 — Refonte visuelle Velocity Lab

- Refonte du shell CSS de **Velocity Lab** sur une base dédiée et isolée du header global de Velocity.
- Le header du Lab n’utilise plus la balise globale `header` : suppression définitive du conflit avec la hauteur fixe de l’application.
- Nouvelle identité **Velocity Lab** reprenant le logo Velocity de la Home avec une éprouvette rouge stylisée.
- Navigation des trois modes conservée : **Comparaison**, **Score Sprint — Expérimental** et **Data Recorder**.
- Mise en page desktop/mobile reconstruite : titre, sous-titre et onglets sont désormais dans un flux vertical sans chevauchement.
- Aucun changement sur les algorithmes Velocity, Score Sprint, Data Recorder ou le stockage Render Postgres.

# V7.2.1760 — Correction CSS Velocity Lab

- Correction du chevauchement entre le sous-titre de **Velocity Lab** et les onglets `COMPARAISON / SCORE SPRINT / DATA RECORDER`.
- Le problème venait du sélecteur global `header` qui imposait une hauteur fixe de `72px` au header interne de Velocity Lab.
- Le header du Lab utilise désormais une hauteur automatique, un line-height explicite et une structure verticale stable.
- Renforcement de l’affichage du header Velocity Lab sur smartphone malgré la règle Analyzer qui masque le header principal.
- Aucun changement du Data Recorder, de Postgres, d’Analyzer ou des algorithmes Velocity.

# V7.2.1759 — Velocity Lab Data Recorder autonome

- Home épurée : retrait du bloc de gestion **Session Velocity** et ajout d’un bouton discret **DÉCONNEXION** qui ferme la session mail Velocity sur l’ordinateur.
- Gestion des **Sessions Velocity** déplacée dans Analyzer avec un bouton dédié ; ajout de **SUPPRIMER** pour le propriétaire et **QUITTER** pour un membre.
- Ajout de l’onglet **DATA RECORDER** dans Velocity Lab, indépendant de l’Analyzer et de la Session Velocity affichée.
- Le Recorder ouvre son propre WebSocket Apex côté serveur Render : plusieurs courses peuvent être enregistrées simultanément et la collecte continue navigateur fermé.
- Reconnexion Apex automatique et reprise des Recorders actifs après redémarrage du service ; l’historique tours/pits est rechargé pour conserver le contexte des snapshots Velocity Score.
- Stockage persistant via **Render Postgres** lorsque `DATABASE_URL` est défini ; fallback SQLite local clairement signalé comme non persistant sur Render.
- Collecte des trames Apex brutes, tours, secteurs, pits/relais, événements, snapshots de classement et snapshots Velocity Score.
- Export complet ZIP depuis Velocity Lab : `01_TOURS.csv`, `02_SECTEURS.csv`, `03_VELOCITY_SCORES.csv`, `04_PITS_RELAIS.csv`, `05_CLASSEMENT_SNAPSHOTS.jsonl`, `06_EQUIPES_KARTS.csv`, `07_EVENEMENTS_APEX.csv`, `08_RAW_APEX.jsonl` et `course.json`.
- `render.yaml` aligné sur l’instance **Starter** utilisée pour Velocity et ajout du pilote Postgres `psycopg`.

# V7.2.1758 — Sessions Velocity multi-utilisateurs

- Ajout d'une vraie **Session Velocity** indépendante de l'adresse mail : le mail autorise l'accès, la session isole le travail de course.
- Un compte autorisé reçoit automatiquement une première session personnelle afin de préserver un démarrage immédiat après connexion.
- Depuis la Home, ajout d'un gestionnaire permettant de **créer**, **ouvrir** ou **rejoindre** une session grâce à un code `VK-XXXXXX`.
- Deux mails connectés peuvent désormais travailler sur **deux circuits / deux courses différents** sans mélanger circuit, live Apex, équipe suivie, Analyzer, Spotter, stratégie, messages ou secteurs.
- Deux mails peuvent au contraire rejoindre le **même code de session** et partager le même état Velocity.
- Isolation serveur par session de `STATE`, `RaceStateService`, `ApexTable`, `ProtocolEngine` et `ApexEventStore`.
- Déduplication courte des trames Apex identiques lorsqu'au moins deux appareils sont connectés à la même session, afin de ne pas comptabiliser deux fois le même événement.
- Les Sessions Course / rôles Team Management sont désormais rattachés à la Session Velocity courante : plusieurs Sessions Course peuvent exister simultanément dans des espaces Velocity différents.
- Un appareil Pilote / Spotter associé à une Session Course rejoint automatiquement la même Session Velocity que son Team Manager.
- Changement de circuit verrouillé uniquement par la Session Course du même espace Velocity ; une autre session peut utiliser un autre circuit simultanément.
- Aucun changement de calcul dans Analyzer, Velocity Score, secteurs ou Spotter.

# V7.2.1757 — Synchronisation Spotter ↔ Analyzer

- Correction du canal de synchronisation entre le **mode Spotter** et la carte **Spotter dans Analyzer** sur plusieurs appareils / onglets.
- Suppression du numéro Spotter obsolète `7.2.1749` codé en dur dans `spotter.js`.
- Spotter utilise désormais automatiquement la **même release que Velocity**, injectée par le template (`window.VELOCITY_APP_VERSION`).
- Secours automatique : si la variable globale n'est pas disponible, Spotter récupère la release depuis le paramètre `?v=` de son propre script.
- Les POST `/api/spotter-state` portent donc la release attendue par le backend et ne sont plus rejetés en `409 Version Spotter obsolète`.
- Les snapshots distants de même version sont de nouveau acceptés puis publiés via `velocitySharedSpotterState` / `velocity:spotter-state`, ce qui rafraîchit Analyzer en temps réel.
- Aucun changement sur la logique FIFO, les files, les karts entrants, la maintenance, Auto ou les scores Velocity.

# V7.2.1756 — Analyzer : classement secteurs

- Ajout de **CLASSEMENT SECTEURS** à côté de CLASSEMENT LIVE et CLASSEMENT VIRTUEL.
- Une ligne par équipe, basée uniquement sur le **relais en cours** : kart actuel, numéro de relais, meilleurs S1/S2/S3 et théorique relais.
- Sous chaque meilleur secteur du relais, affichage en plus petit du **meilleur secteur de l’équipe depuis le début de la course**.
- Tri par **S1**, **S2**, **S3** ou **Théorique relais** ; le classement va du plus rapide au moins rapide.
- La colonne Δ suit le critère de tri sélectionné et affiche l’écart avec la meilleure valeur du plateau.
- Gestion dynamique Apex : **aucun secteur**, **2 secteurs** ou **3 secteurs**. S3 et son tri disparaissent automatiquement lorsqu’une session est confirmée à 2 secteurs.
- Aucun nouvel archivage des anciens relais n’est ajouté pour cette vue ; elle réutilise les données déjà apprises par Analyzer.
- Les équipes sans valeur sur le critère choisi restent visibles en bas du tableau avec un rang « — ».

# V7.2.1755 — Analyzer : nombre de secteurs Apex dynamique

- Détection du nombre de secteurs sur les tours TERMINÉS, et non depuis le header S1/S2/S3 de la grille Apex.
- Validation par cohérence : la somme des secteurs disponibles doit reconstituer le temps au tour (tolérance protocolaire serrée).
- Piste à 2 secteurs : `THÉORIQUE RELAIS = meilleur S1 + meilleur S2`, même si les deux meilleurs secteurs viennent de tours différents.
- Piste à 3 secteurs : logique inchangée, `S1 + S2 + S3`.
- Un seul secteur exploitable : pas de temps théorique affiché.
- La colonne S3 est automatiquement masquée lorsqu'un tour terminé confirme une configuration à 2 secteurs.
- Avant cette confirmation, les trois colonnes restent visibles afin de ne pas confondre un S3 encore à venir avec une piste à 2 secteurs.
- `TOUR EN COURS` reste alimenté en direct par les impulsions Apex `*`, `*i1`, `*i2`.

# V7.2.1754 — Analyzer : TOUR EN COURS sur les impulsions secteurs Apex
- Correction de la source de **TOUR EN COURS** : Analyzer lit désormais directement les impulsions de tracking déjà décodées dans `window.velocityApexMap`, conformément au JavaScript Apex Timing.
- Protocole live utilisé : `*` → **S1** via le 4e champ `t[3]`, `*i1` → **S2** via `t[2]`, `*i2` → **S3** via `t[2]`.
- À chaque nouvelle impulsion `*`, Velocity réinitialise le tour secteur courant : S1 est affiché immédiatement, S2/S3 repassent à `—`, puis se remplissent au fur et à mesure de `*i1` et `*i2`.
- Les secteurs utilisés pour l'animation **TRAFIC / Heat Map** restent conservés séparément afin de ne pas dégrader l'interpolation déjà en place.
- Entrée/sortie des stands (`*in` / `*out`) : remise à zéro des secteurs du **TOUR EN COURS**.
- Couleur du **TOUR EN COURS** : violet si meilleur absolu de grille connu, vert si nouveau meilleur du relais, orange sinon.
- Les calculs historiques **MEILLEUR DU RELAIS**, **MEILLEUR ÉQUIPE**, **MEILLEUR EN COURS** et **THÉORIQUE RELAIS** restent alimentés par l'historique Apex `.L`.
- Aucun changement dans **Focus Endurance**.

# V7.2.1753 — Analyzer : secteurs Apex en direct
- Carte **ÉQUIPE SUIVIE** : ajout du bloc **SECTEURS** entre « Position du chrono » et **TRAFIC**, sans modifier le gabarit desktop de la carte.
- **TOUR EN COURS** : S1 / S2 / S3 sont remis à zéro à chaque nouveau tour puis affichés au fur et à mesure des cellules live Apex `s1`, `s2`, `s3`.
- **MEILLEUR DU RELAIS** : meilleurs secteurs du relais actif, même s’ils proviennent de tours différents.
- **MEILLEUR ÉQUIPE** : meilleurs secteurs de l’équipe depuis le début de la course.
- **MEILLEUR EN COURS** : meilleur tour complet du relais actif.
- **THÉORIQUE RELAIS** : somme des meilleurs S1 + S2 + S3 du relais actif.
- **MEILLEUR ÉQUIPE** (chrono) : meilleur tour complet de l’équipe.
- Les historiques `.L` Apex déjà utilisés par Analyzer alimentent les meilleurs secteurs ; le module reste masqué si aucune donnée secteur n’est disponible.
- Couleurs secteurs : violet = meilleur absolu de la grille connu par Velocity, vert = meilleur équipe/relais, orange = secteur live normal.
- **Focus Endurance inchangé** : cette première intégration concerne uniquement Analyzer.

# V7.2.1752 — Focus Endurance : violet = meilleur absolu de la grille

- Restauration de la règle automobile du violet en Focus Endurance.
- Violet : dernier tour égal au meilleur temps absolu de toute la grille.
- Vert / orange inchangés : comparaison avec le meilleur du pilote sur le relais courant.
- Réinitialisation vert / orange toujours effectuée à chaque sortie des stands.

# V7.2.1751 — Focus Endurance : couleur du dernier tour par pilote/relais

- À chaque sortie des stands, le traitement vert/orange du dernier tour est réinitialisé pour le nouveau relais.
- Vert : le pilote actuellement en relais vient d'améliorer son meilleur chrono de ce relais.
- Orange : le pilote actuellement en relais n'améliore pas son meilleur chrono de ce relais.
- Le premier nouveau tour chronométré du relais devient la référence et s'affiche en vert, sauf s'il est violet.
- Violet : le pilote bat ou égale le meilleur temps historique de son équipe depuis le début de la course.
- Le violet n'est plus comparé au meilleur temps absolu de toute la grille en Focus Endurance.
- Aucun changement sur les couleurs Sprint / Qualification.

# V7.2.1750 — Focus Endurance : messages automatiques stands

- Sortie des stands : durée affichée au format `MM:SS.mmm` (ex. `02:34.295`).
- Entrée aux stands : chrono en bas à droite au même format `MM:SS.mmm`.
- Entrée aux stands : taille du chrono augmentée de 50 %, y compris sur l’affichage iPhone Focus.
- Messages automatiques de pénalité désactivés uniquement en Focus Endurance.
- Les pénalités restent disponibles dans les autres vues de Velocity.

# V7.2.1749 — Synchronisation Spotter Desktop / Smartphone / Analyzer

- Corrige l'absence de réplication du Quick Change préparé sur Desktop vers le Spotter smartphone.
- Cause : à l'ouverture du Spotter smartphone, l'écran local `mode` était considéré comme interactif et bloquait précisément le snapshot serveur que `spotterEnterMode()` venait chercher.
- `spotterEnterMode()` force désormais une lecture serveur prioritaire à l'ouverture.
- Les protections anti-écrasement restent actives pendant une vraie édition utilisateur ; seule l'entrée dans le mode force la synchronisation.
- Après un push structurel réussi, l'état partagé local est republié avec le timestamp serveur.
- Analyzer privilégie maintenant l'état Spotter partagé ; le backend reste responsable du reset lors d'un changement de circuit.
- Aucun changement FIFO / Quick Change / Zone Méca / registre KV.

# V7.2.1748 — Correctif réinsertion ZONE MECA

- Corrige le kart remis dans une file qui revenait ensuite en ZONE MECA.
- Cause identifiée : une synchronisation structurelle ancienne pouvait réappliquer l'état précédent après la réinsertion.
- Une réinsertion Méca est maintenant poussée immédiatement au serveur.
- Les anciens snapshots différés sont invalidés lors de la réinsertion.
- Protection de 10 secondes : un snapshot distant obsolète ne peut ni remettre le kart en Méca ni le retirer de la file juste après sa réinsertion.
- Les rafraîchissements Score / Confiance toutes les 2 secondes ne republient plus l'intégralité des files / Méca / entrants : ils restent locaux, ce qui évite les écrasements entre smartphone et desktop.
- Aucun changement au FIFO, Quick Change, Ajouter un kart, registre KV ou Analyzer métier.

# V7.2.1747 — Spotter stable rebuild + corrections synchronisation

- Repart de la V7.2.1742 fournie et fonctionnelle.
- Correction du conflit de synchronisation qui faisait disparaître les menus Spotter.
- Les écrans Mode Quick Change / préparation des files / Ajouter un kart ne sont plus remplacés par le polling distant.
- Protection contre les snapshots distants plus anciens qu'une mutation locale.
- Les entrants DEV sont préservés contre un snapshot distant obsolète.
- Zone Méca smartphone : zone tactile agrandie virtuellement sans augmenter la hauteur physique de la page.
- Numéro affiché au-dessus du nom d'équipe.
- Score / Confiance / identifiant KV sur la même zone ; affichage `KV03` sans préfixe supplémentaire `KV :`.
- MAINTENANCE renommée ZONE MECA.
- MODIFIER LA FILE remplacé par AJOUTER UN KART.
- Ajouter un kart reprend la logique par files du Quick Change, accepte plusieurs karts et les ajoute en dernière position.
- Anti-doublon des karts physiques.
- SUIVI KARTS opt-in avec registre KV → équipe → Score Velocity.
- Registre séparé du polling 750 ms.
- Undo restaure aussi nextKvNumber et le registre.
- Registre borné à 250 KV / 80 passages.

# V7.2.1742 — Correctif icône iPhone / PWA

- Base stricte V7.2.1741 minimal.
- Cause identifiée : la page Google/login ne déclarait aucune apple-touch-icon.
- Les icônes et le manifest PWA étaient aussi protégés par le garde OAuth, ce qui pouvait empêcher iOS de les récupérer.
- `/static/icons/*` et `/static/manifest.json` deviennent publics ; aucun JS/CSS/API Velocity n'est exposé.
- Ajout de l'icône Velocity et du manifest sur la page de connexion.
- Cache-busting `?v=7.2.1742` sur manifest et apple-touch-icon.
- Cache Service Worker porté de `velocity-v7-2-172` à `velocity-v7-2-1742` afin d'évacuer l'ancien cache d'icône.
- Aucun changement Analyzer / Spotter / Focus / OAuth / accès membres / algorithmes.
- Version numérique : 7.2.1742.

# V7.2.1741 — Accès membres sans Google + login Velocity rouge

- Base stricte V7.2.1739.
- L'accès principal / Team Manager reste protégé par Google OAuth + VELOCITY_ALLOWED_EMAILS.
- Les liens et QR Codes `Associer l'appareil` peuvent désormais fonctionner sans compte Google.
- Un token d'invitation valide crée une autorisation temporaire limitée au processus d'association.
- Après association, le cookie/header d'appareil Velocity devient l'autorisation du membre.
- Un appareil membre reconnu peut ouvrir Velocity sans authentification Google.
- Les rôles existants continuent à diriger automatiquement :
  - PILOTE → Focus Endurance ;
  - SPOTTER → Spotter ;
  - TEAM MANAGER associé → Analyzer.
- Un visiteur anonyme sans Google, sans token valide et sans appareil associé reste bloqué.
- `/api/*` et `/static/*` restent refusés aux visiteurs anonymes.
- Protection supplémentaire : une session d'invitation ne peut utiliser qu'un token correspondant.
- Page de connexion : filet et V passent de l'orange au rouge Velocity.
- Aucun changement Analyzer / Spotter / Focus / Mode Performance / algorithmes.
- Version numérique : 7.2.1741.

# V7.2.1741 — PRIVATE ACCESS / Google Authentication

- Base stricte V7.2.1738.
- Nouvelle page de connexion autonome et minimale.
- Authentification Google OAuth 2.0 / OpenID Connect côté serveur.
- Whitelist lue depuis VELOCITY_ALLOWED_EMAILS sur Render.
- Un visiteur non authentifié ne reçoit pas l'application Velocity.
- /api/* et /static/* sont refusés (403) avant authentification.
- Les fichiers JS/CSS Velocity ne sont chargés qu'après autorisation.
- Cookie de session HttpOnly, SameSite=Lax et Secure sur Render.
- Déconnexion via /logout.
- Aucun changement Analyzer / Spotter / Focus / Mode Performance / algorithmes.
- Variables Render requises :
  VELOCITY_ALLOWED_EMAILS
  GOOGLE_CLIENT_ID
  GOOGLE_CLIENT_SECRET
  VELOCITY_SESSION_SECRET
- VELOCITY_PUBLIC_URL est facultative (Render fournit RENDER_EXTERNAL_URL).
- Version numérique : 7.2.1741.

# V7.2.1741 — Suppression membre simplifiée + équipe orange

- Base stricte V7.2.1737.
- Suppression d'un membre : box dédiée sans champ de confirmation du nom de l'équipe.
- La box contient uniquement ANNULER et SUPPRIMER.
- La ligne contenant le nom de l'équipe sélectionnée reçoit un fond orange.
- Les trois boutons membre restent sur une seule ligne.
- Aucun autre changement fonctionnel.
- Version numérique : 7.2.1741.

# V7.2.1741 — Boutons membres sur une seule ligne

- Base stricte V7.2.1736.
- Correction CSS ciblée uniquement.
- ASSOCIER L'APPAREIL | ÉDITER | SUPPRIMER restent désormais strictement côte à côte sur une seule ligne.
- Suppression du comportement responsive V1736 qui autorisait le retour à la ligne sous 760 px.
- Sur smartphone, réduction légère des espacements/paddings pour conserver les trois boutons sur la même ligne.
- Aucun changement fonctionnel.
- Aucun changement Session Course / association appareil / rôles / Analyzer / Focus / Spotter / Performance.
- Version numérique : 7.2.1741.

# V7.2.1741 — Sélection équipe : édition, suppression, association appareils

- Base stricte V7.2.1735.
- Dans CRÉER UNE SESSION > SÉLECTIONNER UNE ÉQUIPE :
  - ÉDITER et SUPPRIMER ajoutés à droite du nom de l'équipe.
  - renommage équipe avec ANNULER / OK orange.
- Pour chaque membre :
  - ASSOCIER L'APPAREIL
  - ÉDITER
  - SUPPRIMER
  sur la même ligne lorsque la largeur le permet.
- ASSOCIER L'APPAREIL réutilise le flux existant d'invitation :
  - PARTAGER
  - COPIER LE LIEN
  - QR CODE
- Taille du texte des rôles : +50 %.
- Statut appareil associé / non associé conservé.
- + AJOUTER UN MEMBRE conservé sous la liste.
- Ajout d'une route PATCH équipe pour renommer proprement la Team et synchroniser appareils/invitations/session active.
- Aucun changement Mode Performance / Analyzer / Focus / Spotter.
- Version numérique : 7.2.1741.

# V7.2.1741 — Gestion membres équipe existante

- Base stricte V7.2.1734.
- Dans CRÉER UNE SESSION > SÉLECTIONNER UNE ÉQUIPE :
  - chaque membre conserve le bouton ÉDITER ;
  - ajout d'un bouton SUPPRIMER à côté de ÉDITER ;
  - ajout d'un bouton + AJOUTER UN MEMBRE sous le dernier membre.
- AJOUTER UN MEMBRE ouvre un formulaire inline :
  - nom ;
  - rôles PILOTE / SPOTTER / TEAM MANAGER ;
  - ANNULER / OK.
- Les suppressions réutilisent la confirmation existante.
- Les ajouts et modifications mettent à jour la sauvegarde locale du navigateur TM.
- Aucun changement Session Active / Mode Performance / Focus / Spotter / Analyzer.
- Version numérique : 7.2.1741.

# V7.2.1741 — Correctifs Session Course UX

- Base stricte V7.2.1733.
- Correction du bouton Session Active qui apparaissait puis disparaissait :
  - un navigateur Team Manager non associé ne peut plus écraser l'état de session chargé par Team Management.
  - le nom de session + point vert restent affichés après création.
- Fin de session :
  - suppression de l'ancienne box générique avec champ NOM DE LA TEAM.
  - nouvelle confirmation dédiée : ANNULER / TERMINER LA SESSION uniquement.
- Sélection d'une équipe existante :
  - bouton ÉDITER ajouté sur chaque membre.
  - édition du nom et des rôles directement dans la fiche membre.
  - validation par bouton OK orange.
  - sauvegarde navigateur Team Manager actualisée après modification.
- Mode Performance, Focus pilote lié au nom d'équipe et sauvegarde profils conservés.
- Version numérique : 7.2.1741.

# V7.2.1741 — Session Course UX + équipe source du Focus pilote

- Base stricte V7.2.1732.
- Premier écran : SÉLECTIONNER UNE ÉQUIPE / CRÉER UNE ÉQUIPE.
- Suppression de l'ancien onglet SESSION COURSE.
- Sélection d'équipe via menu déroulant.
- Création d'équipe : nom + membres + rôles, puis CRÉER UNE SESSION.
- Création de session : Circuit → Équipe → Nom de session → rôles → DÉMARRER LA SESSION.
- Le Focus pilote suit automatiquement le nom de l'équipe de la Session Course.
- Aucune vérification Apex lors de la création.
- SESSION ACTIVE : ÉDITER / OK pour nom d'équipe et nom de session.
- OK orange pendant l'édition.
- Bas d'écran : VALIDER LES CHANGEMENTS / TERMINER LA SESSION.
- Mode Performance et sauvegarde navigateur V1732 conservés.
- Version numérique 7.2.1741.

# V7.2.1741 — Session Course Performance + profils persistants navigateur

- Base stricte V7.2.1731.
- Nouveau bouton Session Course en haut à droite d'Analyzer.
- Avant course : `CRÉER UNE SESSION`.
- Session active : point vert + nom de session + `SESSION ACTIVE`.
- Le bouton du footer reste disponible comme accès de secours et reflète le même état.
- Sauvegarde gratuite des Teams / membres / rôles / appareils associés dans le localStorage du navigateur Team Manager.
- Si Render redémarre après une MAJ avec une base Team vide, le navigateur TM restaure automatiquement les profils avec leurs IDs et associations appareils.
- Une ancienne Session Course n'est jamais restaurée automatiquement après un redéploiement.
- Mode Performance Session Course :
  - PILOTE : rendu Focus Endurance + messages + stands uniquement ; Analyzer/Qualification/Sprint/Map/Filets non rendus en arrière-plan.
  - SPOTTER : moteur Spotter conservé ; Analyzer/Qualification/Sprint non rendus en arrière-plan.
  - TEAM MANAGER : comportement Analyzer complet conservé pour ne sacrifier aucun calcul stratégique.
- Polling `/api/state` et moteur Apex inchangés dans cette première passe.
- Aucun changement des algorithmes Velocity / stratégie / Spotter.
- Version numérique 7.2.1741.

# V7.2.1741 — Focus Endurance iPhone : stands en paysage virtuel

- Base stricte V7.2.1730.
- Le temps aux stands reste dans `#enduranceFocus` et hérite donc de la rotation paysage 90° existante.
- L'overlay IN stands est explicitement dimensionné sur tout le Focus paysage.
- Le message de sortie des stands est explicitement dimensionné sur tout le Focus paysage.
- Typographie et espacements IN/OUT recalibrés avec les unités du paysage virtuel.
- Message pilote V1730 conservé en paysage.
- Aucun changement de logique IN/OUT, chronométrage, détection stands ou auto-hide.
- Android inchangé.
- Aucun changement Analyzer / Spotter / timing / calculs.
- Version numérique 7.2.1741.

# V7.2.1741 — Messages pilote en paysage Focus iPhone

- Base stricte V7.2.1729 stable.
- Le conteneur global `driverMessageOverlay` rejoint la règle source existante du paysage virtuel iPhone.
- Tous les messages pilote affichés pendant un Focus utilisent désormais la même rotation 90° et les mêmes dimensions que le Focus.
- Messages urgents et messages différés concernés, puisqu'ils utilisent le même overlay.
- Animation d'entrée/sortie et auto-fit du texte conservés.
- Android inchangé : verrouillage paysage natif conservé.
- Aucun changement Analyzer, Spotter, timing, calculs ou logique de messagerie.
- Aucune nouvelle surcouche CSS : extension de la règle paysage existante.
- Version numérique 7.2.1741.

# V7.2.1741 — Spotter smartphone : hitbox Maintenance

- Base stricte V7.2.1728.
- Correction ciblée du drag & drop tactile vers Maintenance.
- Desktop inchangé.
- Sur smartphone/touch, la hitbox Maintenance est élargie :
  - +24 px horizontalement ;
  - +70 px au-dessus ;
  - +90 px au-dessous.
- La détection précise existante reste utilisée en complément.
- Aucun changement CSS.
- Aucun changement de logique de transfert kart/équipe/temps d'arrêt.
- Aucun changement Focus Endurance / Analyzer / timing / Velocity.
- Version numérique : 7.2.1741.

# V7.2.1741 — Focus Endurance smartphone : Delta -15 %

- Base stricte V7.2.1727.
- Géométrie 65/35 conservée.
- Grille Delta avec lignes dédiées aux noms conservée.
- Taille des noms équipes/pilotes conservée à la valeur V1727.
- Réduction uniquement des deux valeurs Delta actives de 15 %.
- Aucune autre modification CSS.
- Aucune nouvelle surcouche.
- Desktop et autres modes Focus inchangés.
- Version numérique : 7.2.1741.

# V7.2.1741 — Focus Endurance smartphone : noms équipes +20 %

- Base stricte V7.2.1726.
- Géométrie 65/35 conservée.
- Grille Delta avec lignes dédiées aux noms conservée.
- Taille des valeurs Delta strictement inchangée.
- Noms des équipes voisines : +20 % sur smartphone.
- Noms des équipes voisines : +20 % sur iPhone en paysage virtuel.
- Modification directe des deux règles actives existantes.
- Aucune nouvelle surcouche CSS.
- Aucun changement desktop / autres Focus / logique métier.
- Version numérique : 7.2.1741.

# V7.2.1741 — Focus Endurance smartphone 65/35 + Delta grid

- Base stricte V7.2.1722 stable.
- Focus Endurance smartphone : répartition principale 60/40 -> 65/35.
- La zone haute gagne 5 points de hauteur ; la zone Temps en piste / Dernier temps passe à 35 %.
- Correction de la géométrie interne de la case Delta :
  - nom équipe devant = ligne dédiée ;
  - Delta devant = zone flexible ;
  - filet = 1 px ;
  - Delta derrière = zone flexible ;
  - nom équipe derrière = ligne dédiée.
- Les noms ne dépendent plus de l'espace résiduel laissé par les grandes valeurs Delta.
- Aucune modification de taille de police dans cette passe.
- Aucun nouveau bloc CSS ajouté en fin de fichier.
- Desktop et autres modes Focus inchangés.
- Version numérique : 7.2.1741.

# V7.2.1741 — FULL REINTEGRATION FIX

- Base stricte V7.2.172N.
- Toutes les fonctions récentes de V172N sont conservées.
- Correction de l'erreur V1721 : `analyzerApplySharedRulesFromState()` est conservée.
- `analyzerRulesDesktopLeader()` et `analyzerRulesConfigured()` sont également conservées.
- Retrait uniquement du bootstrap automatique V166 et de son rappel récursif de `renderAnalyzer()`.
- Version numérique : 7.2.1741.

# V7.2.1741 — Normal Mode / Spotter + Focus + Session

- Base stricte : V7.2.172 d'origine.
- Réintégration du Spotter récent de V196.
- Maintenance STANDS dans Analyzer déclarée comme vraie zone de drop.
- Focus Endurance mobile/portrait : dernier rendu récent réintégré.
- Classement Live : le libellé « Temps restant » est remplacé par le nom de session Apex (`title2`, puis `title1`) quand il est disponible.
- Taille du libellé Classement Live inchangée.
- Aucun moteur DYN1 générique V173+ réinjecté.
- Cette version est destinée aux essais en usage normal, sans Mode Test Endurance.

# Velocity V7.2.1741N — Focus Endurance mobile + pilotage Team Manager

- Focus Endurance smartphone : valeurs Delta +30 %.
- Noms équipe/pilote +10 %.
- Dernier temps agrandi dynamiquement au maximum de sa case avec marge de sécurité.
- Le Focus Endurance Pilote possède désormais une équipe cible indépendante de « Équipe suivie » Analyzer.
- Le Team Manager peut changer l'équipe affichée sur le téléphone du pilote pendant une session active.
- La cible Focus Pilote est synchronisée vers les appareils autorisés sans modifier l'équipe suivie du Team Manager.

# V7.2.171 — SYNC STRATÉGIE RELAIS DESKTOP / MOBILE

- Desktop devient source de vérité pour la carte Stratégie Relais.
- Synchronisation serveur du score, confiance, temps en piste, delta/tour, impact/relais, capital stratégique, recommandation et fenêtre conseillée.
- Smartphone consomme le snapshot Desktop quand il est récent et correspond au même circuit / à la même équipe suivie.
- Repli automatique sur le calcul local si le snapshot partagé est absent ou périmé.
- Aucun changement de logique métier du moteur de stratégie.

# V7.2.170 — FOCUS IPHONE PAYSAGE VIRTUEL

- iPhone uniquement : les modes Focus Qualification, Sprint et Endurance restent techniquement en portrait et leur interface est pivotée de 90° en CSS.
- Le pilote peut verrouiller l’iPhone en portrait puis tourner physiquement le téléphone : aucun basculement iOS n’est nécessaire.
- Android conserve strictement son verrouillage paysage natif existant.
- Les titres Qualifications, Sprint et Endurance sont décalés pour laisser la zone iPhone libre et gardent un espace de sécurité avec le filet coloré.
- La persistance Focus de la V7.2.169 est conservée.

# V7.2.169 — FOCUS PERSISTANT

- Les modes Focus Qualification, Sprint et Endurance restent actifs tant que le pilote ne les ferme pas explicitement.
- Suppression de la fermeture involontaire du Focus Endurance lors d'un rafraîchissement des droits/appareils.
- Mémorisation temporaire du Focus actif dans la session du navigateur et restauration automatique après un retour au premier plan ou un rafraîchissement UI.
- Watchdog léger : si un rerender ou une transition interne masque un Focus actif, Velocity le rouvre automatiquement.
- La fin réelle d'une session de course continue à fermer le Focus et efface sa mémorisation.
- Aucun changement apporté aux données, deltas ou au rendu métier des modes Focus.

# V7.2.168 — FIRST KART 'INN + LISIBILITÉ CONFORMITÉ

- Ajout du circuit belge First Kart 'Inn (Apex Timing 8113), Machelen.
- Les valeurs Relais, Temps/pilote et Temps en piste exploitent maintenant toute la largeur de leur case sans être artificiellement plus petites que les autres valeurs.
- Le panneau de détail ouvert depuis Fenêtre conseillée gagne 50 % de taille de texte sur Desktop.
- Aucune modification de la ligne Trafic.

# V7.2.167 — POLISH ANALYZER DESKTOP

- ÉQUIPE SUIVIE : centrage emoji + libellé + badge dans la notification orange, sans modification de la ligne TRAFIC / dead zone / graduations.
- CONFORMITÉ : valeurs RELAIS et TEMPS/PILOTE adaptatives à la largeur de leur case.
- STRATÉGIE : TEMPS EN PISTE adaptatif, CAPITAL STRATÉGIQUE valeur + pourcentage sur une même ligne et même taille.
- RECOMMANDATION / FENÊTRE CONSEILLÉE : typographies renforcées ; résultat/détail de fenêtre agrandi.
- MÉTÉO : « Ciel | Vent | Pluie » regroupés sous la température, taille homogène ; nom du circuit +50 %.
- ENTÊTES : alignement vertical et blanc tournant harmonisés entre ÉQUIPE SUIVIE / COMPTE RENDU, CONFORMITÉ / RÈGLEMENT et MÉTÉO.

# V7.2.166 — SYNCHRO AUTOMATIQUE RÈGLEMENT ANALYZER

- Le règlement actif du desktop est désormais publié automatiquement dès l’ouverture d’Analyzer.
- Il n’est plus nécessaire d’ouvrir « Règlement » puis de cliquer sur ENREGISTRER pour synchroniser le smartphone.
- Pendant l’initialisation, un ancien snapshot serveur ne peut plus écraser les valeurs restaurées sur le desktop.
- Le smartphone reste consommateur du règlement partagé et ne republie pas automatiquement son ancien état local.

# V7.2.165 — SOURCE DE VÉRITÉ RÈGLEMENT ANALYZER
- Correction de l’ordre de restauration : la session locale smartphone est chargée avant le règlement partagé serveur.
- Le règlement partagé devient prioritaire sur les anciens snapshots locaux de chaque appareil.
- Une règle reçue du serveur met à jour le snapshot local actif pour empêcher toute réinjection ultérieure d’une ancienne valeur (ex. Temps pilote 3h30 au lieu de 5h00).
- Conformité réglementaire, Stratégie relais et Capital stratégique utilisent désormais la même configuration sur desktop et smartphone.

# V7.2.164 — SYNCHRONISATION ANALYZER SMARTPHONE
- Conformité réglementaire synchronisée côté serveur entre desktop et smartphone.
- Les paramètres de règlement ne dépendent plus uniquement du localStorage de chaque appareil.
- Stratégie Relais et Capital stratégique utilisent ainsi le même règlement partagé sur tous les appareils du circuit actif.
- Une modification du règlement est publiée au serveur puis récupérée via le flux d’état Analyzer.

# V7.2.163 — FENÊTRE CONSEILLÉE / RETOURS DE KARTS

- Stratégie Relais : la Fenêtre conseillée exploite désormais les karts disponibles et les fins de relais Velocity.
- Détection des karts réellement plus intéressants que le kart actuel (score + confiance).
- Recommandation enrichie : rentrer maintenant si un meilleur kart est disponible, ou prolonger jusqu’à une fenêtre favorable si un meilleur kart arrive bientôt.
- Clic sur Fenêtre conseillée : détail des karts cibles avec délai, numéro de kart, score et confiance.
- Aucun nouveau module : réutilisation des données Velocity / FIN RELAIS et Spotter.

# V7.2.162 — CAPITAL STRATÉGIQUE / LISIBILITÉ STRATÉGIE RELAIS
- Capital stratégique affiché sous la forme d’une seule valeur restante (ex. `398 min`) au lieu de `1710 min / 398 min`.
- Avant le départ, le capital est disponible immédiatement depuis le règlement et ne peut jamais dépasser son capital initial.
- Pendant la course, chaque relais validé plus court que le maximum réglementaire consomme la différence correspondante dans le capital.
- Titre STRATÉGIE RELAIS aligné sur la taille de CONFORMITÉ RÈGLEMENTAIRE.
- Libellés et valeurs Score / Confiance / Temps en piste / Delta/tour / Impact/relais agrandis ×2.
- Titre CAPITAL STRATÉGIQUE aligné sur STRATÉGIE RELAIS et barre de capital doublée en hauteur.
- Carte Météo : Vent + valeur et Pluie + valeur sur une seule ligne, textes agrandis ×2.
- Colonne Relais de Conformité élargie afin de conserver l’amplitude complète sur une seule ligne.

# V7.2.161 — STRATÉGIE RELAIS 100 % PARAMÉTRIQUE
- Suppression du bouton « Valeurs Fun & Race » et du préremplissage associé.
- Les nouvelles configurations réglementaires sont vierges : chaque valeur est saisie manuellement.
- Le moteur Stratégie Relais ne contient plus de valeurs Fun & Race de secours pour la durée, les arrêts, les relais, le temps de stand ou la fermeture.
- Durée de course, arrêts obligatoires, relais min/max, stand minimum, fermeture des stands et marge de sécurité sont lus exclusivement depuis Conformité réglementaire.
- Le Capital stratégique initial et restant est recalculé avec les paramètres de la course active.
- La fermeture des stands est intégrée directement au calcul du Capital stratégique.
- Modifier la durée de course (par exemple 10 h → 12 h) ou une autre règle recalcule automatiquement Capital, fenêtre et recommandation.
- Si le règlement n’est pas complètement configuré, Stratégie Relais affiche « CONFIGURER LE RÈGLEMENT » au lieu d’inventer des valeurs.

# V7.2.160 — STRATÉGIE RELAIS / CONFORMITÉ / TEMPS PILOTES
- Première zone Analyzer Desktop conservée : la carte Équipe suivie garde sa place et son gabarit.
- Conformité réglementaire compactée et complétée par la fermeture des stands (règle T-xx:xx + compte à rebours HH:MM).
- Nouvelle section STRATÉGIE RELAIS dans la carte Conformité : Score, Confiance, Temps en piste, Delta/tour, Impact/relais, Capital stratégique, Recommandation et Fenêtre conseillée.
- Capital stratégique calculé avec le temps restant, les arrêts obligatoires restants, le temps minimum de stand et la limite maximale de relais.
- Le moteur tient compte de la fermeture des stands pour la recommandation de fin de course.
- Carte Météo compactée sans supprimer les icônes, la température actuelle, l'heure locale ni le nom du circuit.
- Nouvelle carte TEMPS PILOTES entre Météo et Messagerie ; si aucun minimum pilote n'est configuré, seul le temps roulé est affiché.
- Notifications Pénalités/Informations déplacées sur le bouton COMPTE RENDU : elles le masquent temporairement et ouvrent la carte Pénalités au clic ; COMPTE RENDU réapparaît ensuite et reste cliquable.

# V7.2.160 — SCORE RELAIS ADAPTATIF AUX CONDITIONS
- Score Relais conserve la logique historique lorsque le rythme du plateau reste stable.
- Détection d'une évolution réelle de piste à l'intérieur d'un relais via une référence temporelle locale de la grille.
- En pluie / séchant / transition, chaque tour est normalisé par rapport au plateau au même moment avant d'alimenter PACE, potentiel et régularité.
- Une forte dispersion entre pilotes sous la pluie n'est pas assimilée à un changement de conditions : le déclencheur repose sur le déplacement de la référence de grille, pas sur l'écart premier / dernier.
- Correction pilote pluie appliquée uniquement lorsqu'un historique suffisant existe (au moins 12 tours répartis sur 2 relais) ; sinon Velocity conserve le score mais réduit la confiance d'attribution au kart lorsque la grille est très dispersée.
- Les tours pluie ne sont plus supprimés par le filtre global médiane +5 s pour Score Relais ; les anomalies restent filtrées localement sur piste stable.
- Un relais sec -> pluie peut désormais recevoir un seul Score Relais cohérent, construit à partir des performances relatives de ses différentes phases.
- Aucun changement des modes Qualification / Sprint ni des autres modules Analyzer.

# V7.2.158 — COMPATIBILITÉ APEX QUALIF / SPRINT / ENDURANCE

- Support complet de `dyn1|count`, `countdown` et `countdown_text`, y compris valeurs décimales Apex exprimées en secondes.
- Sprint : classement du dernier tour limité aux pilotes ayant terminé le même numéro de tour que le pilote suivi.
- Conservation diagnostique du type de session Apex (`race`, `best_time`, `no_live`) sans changement automatique du mode Velocity.

# V7.2.157 — ANALYZER PORTRAIT : FINITIONS UX
- Carte Équipe suivie descendue sous le menu fixe et lignes légèrement resserrées.
- Ligne TRAFIC allongée ; géométrie et espacement 0 / ±2 conservés via le moteur commun desktop.
- HEAT MAP / SIMULER UN ARRÊT / plein écran regroupés sur une seule ligne.
- PIT LANE repositionnée sous le radar et ensemble Radar + Pit Lane centré.
- Conformité : colonne Relais élargie et blocs Stand minimum / Temps mini. par pilote décalés vers la droite.
- Footer portrait simplifié : suppression des outils techniques demandés ; Velocity Lab et Session Course conservés.
- Velocity Lab : croix de fermeture fixée en haut à droite sur smartphone.
- Ajout d’identifiants stables aux cartes Analyzer pour fiabiliser les règles portrait et l’ordre mobile.
- Aucun changement des calculs Analyzer ni du desktop.

# V7.2.157 — ANALYZER PORTRAIT : MENU FIXE TYPE ENDURANCE
- Le menu Analyzer portrait reprend le traitement visuel du bandeau Endurance.
- Filet orange supérieur et filet orange inférieur.
- Bandeau fixé sous la zone système iPhone via `env(safe-area-inset-top)`.
- Le menu ne participe plus au scroll : il reste accessible en permanence.
- La zone Analyzer réserve la hauteur exacte du bandeau fixe afin que la première carte ne passe pas dessous.
- Les ancres des cartes tiennent compte du bandeau fixe.
- Aucun changement desktop, aucun changement des calculs Analyzer.

# V7.2.153 — HEAT MAP : SIMULATION D’ARRÊT TEMPORELLE
- La simulation d’arrêt utilise désormais la **position virtuelle live** commune aux Filets / Trafic / Radar.
- Au clic, la projection est figée : Velocity fait avancer virtuellement tous les concurrents pendant le temps nécessaire pour rejoindre les stands + le différentiel pit lane + la référence d’arrêt.
- La référence d’arrêt devient robuste : médiane des **3 meilleurs arrêts propres** disponibles après filtrage des valeurs aberrantes ; fallback règlementaire si aucun historique n’est disponible.
- Calcul de la **position de course projetée** après l’arrêt.
- Calcul du trafic physique à la réintégration : kart immédiatement devant, kart immédiatement derrière, densité dans **±5 s** et **±10 s**.
- Le Radar affiche un **repère fantôme SORTIE** pendant la projection.
- Les concurrents affichés sur le Radar utilisent exactement leur position projetée au même horizon temporel ; la projection ne dérive plus après le clic.
- La géométrie actuelle assimile l’entrée/sortie des stands à la ligne de chronométrage lorsque le circuit ne fournit pas de position de pit dédiée.
- Aucun changement sur Score Sprint, Score Relais, Trafic live ou Filets 60 FPS.

# V7.2.153 — FILETS LIVE 60 FPS
- Remplacement des animations `left` recréées à chaque rendu par un moteur persistant `requestAnimationFrame`.
- Mise à jour visuelle à chaque frame à partir de la phase live commune.
- Déplacement via `transform: translate3d(...)` pour profiter de la composition GPU et limiter les recalculs de layout.
- Les filets ne sont plus détruits/recréés à chaque rafraîchissement du Classement Live.
- Recalage automatique sur chaque nouvelle phase Apex, sans modifier les calculs de position.
- Trafic, Radar, Score Sprint et Score Relais inchangés.

# V7.2.153 — COMPTEUR APEX ADAPTATIF
- `dyn1|countdown|...` continue d’alimenter **TEMPS RESTANT**.
- `dyn1|count|...` alimente désormais **TEMPS ÉCOULÉ**.
- Le temps écoulé est interpolé localement entre deux trames Apex, exactement comme sur le Live Timing Campillos.
- Recalage automatique à chaque nouvelle valeur `count`.
- Le cartouche Analyzer bascule automatiquement entre **TEMPS RESTANT**, **TEMPS ÉCOULÉ** et **TOURS** selon le type de session détecté.
- Les vues Qualification / Sprint / Endurance utilisent le même compteur adaptatif.
- Radar, Trafic, filets, Score Sprint et Score Relais inchangés.

# V7.2.153 — LIVE INTERNATIONAL + POSITION UNIFIÉE
- `Vueltas / Vuelta`, `Giri / Giro`, `Runden / Runde`, `Voltas / Volta`, `Rondes / Ronde` et variantes polonaises sont reconnus comme nombre de tours même si `data-type` est vide.
- `dyn1|count|...` est reconnu comme **temps écoulé**, jamais comme temps restant.
- La course active n'est plus dépendante du seul `countdown` : fraîcheur de la grille sportive, chrono `count` frais ou tracking Apex frais peuvent activer le moteur live.
- Filets stylisés disponibles sur les courses sans countdown.
- **Radar / Heat Map, Trafic et Filets** utilisent le même moteur de position `analyzerLiveProgressPhase`.
- Le Radar accepte le fallback Velocity si le tracking Apex détaillé est absent.
- Le temps restant reste `—` quand Apex ne fournit aucune durée restante exploitable ; Velocity n'invente pas la durée.
- Score Relais et Score Sprint inchangés.

# V7.2.153 — TRAFIC COHÉRENT + FILETS VELOCITY
- **TRAFIC** et **CLASSEMENT LIVE** utilisent désormais strictement la même position virtuelle linéaire du kart.
- Suppression du repli automatique de phase à ±0,5 tour qui pouvait faire apparaître dans TRAFIC un kart « devant » alors que son filet était visuellement derrière.
- Le sens devant/derrière de TRAFIC est maintenant directement cohérent avec la position horizontale des filets.
- Filets redessinés façon **Velocity** : traînée progressive transparente → gris froid → blanc, extrémité nette et petit halo lumineux.
- Longueur et mécanique de déplacement restent inchangées ; seul le rendu visuel est enrichi.
- Aucun changement sur Score Relais ou Score Sprint.

# V7.2.153 — ANALYZER : FILETS LIVE + MOTEUR COMMUN TRAFIC
- Ajout de filets fins gris/blanc sous chaque ligne du **CLASSEMENT LIVE** Analyzer.
- Les filets ont une longueur fixe d’environ **13 %** de la largeur du classement ; c’est leur **position horizontale** qui évolue, comme le principe observé sur Apex Timing.
- Le leader possède lui aussi son filet afin de conserver une référence visuelle complète.
- L’extrémité du filet représente la progression virtuelle du kart entre deux passages de chronométrage.
- Animation linéaire continue jusqu’au passage suivant ; la position est recalée à chaque mise à jour live.
- Les filets et **TRAFIC** utilisent désormais le même moteur de phase virtuelle (`analyzerLiveProgressPhase`) : position Apex en priorité, puis fallback Velocity si le tracking détaillé n’est pas disponible.
- Aucun filet n’est affiché hors course, au stand ou dans le **Classement virtuel**.
- Aucun changement sur **Score Relais** ni sur **Score Sprint**.

# V7.2.153 — SCORE SPRINT : TRANSITIONS ENTRE GROUPES
- Modification **uniquement du Score Sprint**. Le Score Relais reste strictement inchangé.
- Détection des changements de niveau/groupe : `Espoir ↔ Elite`, `Groupe 2 ↔ Groupe 1`, `Groupe B ↔ Groupe A` et variantes équivalentes dans les noms de session.
- Lorsqu’un pilote change de groupe, son Δ personnel n’est plus corrigé par la simple différence de médiane entre son ancien groupe et son nouveau groupe.
- Velocity cherche le **groupe d’arrivée à la manche précédente** et mesure l’évolution médiane des pilotes restés dans ce groupe entre les deux manches.
- Exemple : `Course 2 Espoir → Course 3 Elite` est comparé à l’évolution `Course 2 Elite → Course 3 Elite` des pilotes Elite stables.
- La nouvelle référence exige au moins **5 pilotes stables** dans le groupe d’arrivée ; sinon Velocity conserve automatiquement l’ancienne référence Sprint.
- La normalisation médiane + MAD, le signal en σ et les poids adaptatifs Transition/Rythme restent inchangés.

# V7.2.153 — SCORE SPRINT : ORDRE CHRONOLOGIQUE DES SESSIONS
- Les imports CSV/ZIP ne conservent plus l’ordre arbitraire des fichiers dans l’archive.
- Tri automatique avant calcul : **QUALIF A → QUALIF B → COURSE 1 A → COURSE 1 B → COURSE 2 A → COURSE 2 B → …**.
- Reconnaissance des libellés Apex `QUALIF / QUALIFICATION / CHRONO` et `COURSE / RACE / MANCHE / HEAT / SPRINT`.
- Les numéros de manche sont utilisés pour ordonner Course 1, Course 2, Course 3, etc.
- Lorsqu’un groupe A/B est explicitement présent dans le nom Apex, A est placé avant B.
- Le même ordre est utilisé par le calcul Score Sprint, le PDF, **ÉVOLUTION PAR PILOTE** et **DÉTAIL DES TRANSITIONS**.
- L’ordre normalisé est conservé lors des imports cumulatifs suivants.

# V7.2.153 — VELOCITY LAB : IMPORT CSV / MULTI-CSV / ZIP
- Nouveau bouton **IMPORTER CSV / ZIP** dans Score Sprint.
- Accepte un CSV, plusieurs CSV sélectionnés en une fois ou un ZIP contenant plusieurs CSV.
- Les imports sont **cumulatifs** pendant la session Velocity Lab.
- Déduplication par `Session + Pilote + Tour` : une ligne déjà identique est ignorée, une ligne différente pour la même clé remplace l’ancienne, une nouvelle ligne est ajoutée.
- Les sessions nouvelles sont ajoutées à la suite des sessions déjà importées.
- Après import, Velocity reconstruit automatiquement les sessions, pilotes, karts et tours puis utilise exactement le moteur Score Sprint V2 existant.
- Les sessions importées apparaissent avec la source **CSV** et sont toutes sélectionnées par défaut.
- Compteur d’import : lignes lues, nouvelles, mises à jour, identiques et ignorées.
- Bouton **EFFACER L’IMPORT** pour repartir d’une base vide.
- Les données importées peuvent ensuite être réexportées avec **TÉLÉCHARGER TOUS LES TOURS** et utilisées pour le PDF complet.

# V7.2.153 — PDF SCORE SPRINT : RAPPORT COMPLET DE L’ÉVÉNEMENT
- Le PDF n’est plus centré uniquement sur la dernière course.
- Un tableau de résultats est généré pour **chaque session sélectionnée** : `QUALIF A`, `QUALIF B`, `COURSE 1 A`, `COURSE 1 B`, etc.
- Après chaque manche de course, ajout d’un **CLASSEMENT COURSE 1**, **CLASSEMENT COURSE 2**, etc., consolidant les groupes A+B.
- Le classement consolidé ne recalcule pas les scores ensemble : chaque pilote conserve le score calculé dans son propre plateau A ou B.
- Les tableaux **ÉVOLUTION PAR PILOTE** sont conservés.
- La matrice **STABILITÉ PAR KART** reste présente lorsque le suivi des numéros est activé.
- Le **DÉTAIL DES TRANSITIONS** est conservé et utilise les libellés explicites des sessions (QUALIF A/B, COURSE 1 A/B...).

# V7.2.153 — STATS APEX : RETRY + EXPORT DIAGNOSTIC
- Les réponses Apex vides ne sont plus considérées immédiatement comme définitives.
- Jusqu’à 3 tentatives sur la première fenêtre de tours, puis nouvelles tentatives sur les fenêtres suivantes.
- Score Sprint charge les pilotes historiques séquentiellement afin de limiter les réponses Apex manquantes lors des rafales de requêtes.
- « Télécharger tous les tours » utilise la même récupération robuste.
- Le CSV contient désormais une colonne **STATUS**.
- Tout pilote présent dans la grille est exporté même si Apex ne renvoie aucun tour : `AUCUN TOUR RETOURNÉ`.
- Le résumé indique le nombre de pilotes/session sans retour Apex.

# V7.2.153 — VELOCITY LAB : TÉLÉCHARGER TOUS LES TOURS
- Nouveau bouton **TÉLÉCHARGER TOUS LES TOURS** dans Score Sprint.
- L’export utilise toutes les sessions cochées dans Velocity Lab ; la session LIVE est ajoutée uniquement si l’option correspondante est cochée.
- Export CSV compatible Excel, une ligne par tour et par pilote.
- Colonnes : Session ID, Session, Type, Pilote, Kart, Apex Row, Tour, Temps brut ms + formaté, S1/S2/S3 bruts ms + formatés.
- Les données sont les **données Apex brutes** : aucun nettoyage, aucun retrait de tour de lancement, aucun filtre Velocity.
- L’export est indépendant du calcul Score Sprint et permet d’auditer précisément les données reçues par Velocity.

# V7.2.153 — SCORE SPRINT : RÉCUPÉRATION STATS HISTORIQUES
- Correction effective du double retrait du tour de lancement dans Score Sprint.
- Anthony Silik : 1:29.111 écarté, puis 1:00.227 / 1:00.014 / 1:00.200 conservés = 3 tours exploitables.
- Suppression robuste des fausses lignes d’en-tête Apex `Pilote / Kart`.
- Les matrices écran et PDF n’affichent plus jamais littéralement `null`.
- Un vrai manque de données est affiché `— / Données insuffisantes`.

# V7.2.153 — SCORE SPRINT : FIX TOURS EXPLOITABLES
- Correction du double retrait du tour de lancement dans Score Sprint.
- Si le tour de lancement a déjà été écarté par le filtre d’outlier, Velocity ne supprime plus le tour propre suivant.
- Cas de contrôle Anthony Silik : 1:29.111 écarté, puis 1:00.227 / 1:00.014 / 1:00.200 conservés = 3 tours exploitables, donc score calculable.
- Filtrage de la fausse ligne historique Apex `Pilote / Kart`.
- Aucun score insuffisant ne doit désormais apparaître littéralement sous forme `null` : affichage `— / Données insuffisantes`.

# V7.2.153 — SCORE SPRINT : 42 PILOTES A+B
- Le tableau **SCORE SPRINT EXPÉRIMENTAL** réunit désormais tous les pilotes des deux groupes de la dernière étape (ex. 21 Groupe A + 21 Groupe B = 42 pilotes).
- Les scores restent calculés séparément dans chaque groupe : le plateau A n’est pas mélangé au plateau B.
- La matrice **ÉVOLUTION PAR PILOTE** affiche explicitement `QUALIF A / QUALIF B`, puis `COURSE 1 A / COURSE 1 B`, etc.
- Les pilotes présents dans la grille mais avec trop peu de tours exploitables restent visibles avec `—` et la mention **Données insuffisantes**.
- Une session LIVE encore vide n’est plus considérée comme la dernière étape de résultats.
- L’export PDF reprend tous les pilotes de l’étape principale sur plusieurs pages si nécessaire.

# V7.2.138 — SCORE SPRINT : GROUPES A/B + EXPORT PDF
- Velocity Lab reconnaît désormais **Groupe A / Groupe B** comme deux sous-sessions d’une même étape.
- `Qualif A + Qualif B` produit une seule étape **QUALIF** regroupant tous les pilotes.
- Même logique pour `Course 1 A/B`, `Course 2 A/B`, etc.
- Chaque groupe conserve son **propre plateau statistique** pour le calcul du score : A n’est pas comparé artificiellement à B.
- La référence du pilote n’est mise à jour qu’après traitement complet de l’étape ; Qualif B n’est donc jamais considérée comme la session suivante de Qualif A.
- Le classement principal de l’étape réunit les résultats des deux groupes.
- Export PDF Score Sprint sécurisé et compatible avec les étapes multi-groupes.

# V7.2.138 — CLASSEMENT LIVE + SCORE SPRINT
- Classement Live : renforcement du décodeur Apex par libellé pour **Position, Kart, Tours, Dernier tour, Meilleur tour, Écart et Intervalle** lorsque le circuit utilise des `data-type` personnalisés.
- Classement Live : conservation de la dernière valeur valide d’une cellule pendant les mises à jour Apex partielles, au lieu d’afficher uniquement les noms.
- Courses au nombre de tours : aucune dépendance à un compte à rebours temps pour alimenter les colonnes du classement.
- Velocity Lab / Score Sprint : l’option **Suivre les numéros de kart** est désormais affichée dans un bloc dédié, toujours visible dès l’ouverture de Score Sprint.
- Décochée, les numéros restent affichés mais sont explicitement **non pris en compte** ; cochée, ils servent au suivi et à la matrice Karts.

# V7.2.138 — SCORE SPRINT : KARTS AFFICHÉS EN MODE RELAIS
- En **MODE RELAIS** (option « Suivre les numéros de kart » décochée), les numéros de kart restent visibles à titre informatif.
- Une mention explicite indique que les numéros de kart **ne sont pas pris en compte dans le calcul**.
- La matrice Pilotes conserve le numéro de kart sous le score, avec la mention « non pris en compte ».
- La matrice **Stabilité par kart** reste réservée au MODE SUIVI KARTS.
- L’export PDF conserve également les numéros de kart en MODE RELAIS et précise qu’ils ne participent pas à l’analyse.

# V7.2.138 — SCORE SPRINT : MODE RELAIS / SUIVI KARTS

- Ajout dans Velocity Lab / Score Sprint de l’option **Suivre les numéros de kart**, décochée par défaut.
- Option décochée : **MODE RELAIS**. Les numéros de kart sont ignorés dans la lecture des résultats ; l’analyse suit uniquement chaque pilote de session en session avec l’Algo V2 relatif au plateau.
- Option cochée : **MODE SUIVI KARTS**. Le numéro de kart est affiché sous le score pilote et la matrice **Stabilité par kart** est activée.
- Le tableau de classement et le détail des transitions masquent les colonnes Kart en mode Relais.
- L’export PDF indique explicitement le mode utilisé et supprime toutes les références aux numéros de kart en mode Relais.
- En mode Relais, la matrice Pilotes affiche sous le score le Δ corrigé et le signal σ à la place du numéro de kart.
- Home, pied de page PDF et User-Agent mis à jour en **Velocity V7.2.138**.

# V7.2.134 — ALGO V2 PLATEAU RELATIF

- Analyzer passe au moteur **Velocity V2** validé sur les jeux de données historiques Sprint et Endurance.
- Suppression des seuils absolus en secondes pour la composante Transition.
- Le Δ reste calculé comme `Δ pilote - Δ plateau`, puis sa force est normalisée par la dispersion robuste du plateau (médiane + MAD, exprimée en σ).
- Pondération adaptative : Transition varie progressivement de **25 à 45 %** selon la force statistique du signal ; Rythme varie de **45 à 25 %**.
- Sans transition exploitable, les autres facteurs sont renormalisés automatiquement.
- En Endurance, SCORE RELAIS compare chaque relais à une **fenêtre de tours comparable**, afin de tenir compte des changements de kart asynchrones entre équipes.
- La confiance affichée distingue mieux l’attribution au kart : même pilote avant/après = confiance renforcée ; changement de pilote ou pilote inconnu = confiance réduite.
- Velocity Lab / Score Sprint utilise désormais la même logique V2 relative au plateau.
- Home et User-Agent mis à jour en **Velocity V7.2.134**.

# V7.2.133 — VELOCITY LAB MATRICES + EXPORT PDF

- Ajout des matrices **ÉVOLUTION PAR PILOTE** : score par Qualif/Course avec numéro de kart sous le score.
- Ajout des matrices **STABILITÉ PAR KART** : score par Qualif/Course avec nom du pilote sous le score.
- Ajout du bouton **EXPORTER EN PDF** dans Score Sprint.
- Le PDF contient : classement de la dernière session, matrice Pilotes, matrice Karts et détail complet des transitions/Δ corrigés.
- Aucun changement du classement Velocity officiel ni du Score Relais.

# V7.2.133 — Velocity Lab : Score Sprint expérimental

- Ajout d’un mode **SCORE SPRINT** exclusivement dans Velocity Lab ; aucun changement du classement Velocity ni de SCORE RELAIS dans Analyzer.
- Détection des anciennes sessions Apex de type Qualification / Course avec sélection manuelle et réorganisation avant calcul.
- Prise en charge de deux groupes de qualification / course et ajout optionnel de la session LIVE comme dernière étape.
- Reconstruction de l’historique individuel de chaque pilote : dernière session pertinente → session suivante, quel que soit son groupe.
- Calcul expérimental du Δ corrigé : variation du temps moyen pilote moins variation médiane du plateau.
- Pondération adaptative : TRANSITION progresse de 25 à 45 % selon |Δ corrigé|, tandis que PACE diminue de 45 à 25 %.
- La règle est symétrique : amélioration forte = kart valorisé ; dégradation forte = kart sanctionné.
- Sans référence antérieure exploitable, Transition est absente et Pace / Potential / Consistency / Sample sont renormalisés.
- Le tableau Score Sprint affiche Score, temps moyen, Δ corrigé, poids Pace/Transition, session et kart précédents, plus le détail complet des transitions.

## V7.2.131 — Delta : gain de position vert

- Le Delta DEVANT passe en vert lorsque l'équipe suivie franchit la ligne en ayant gagné au moins une position.
- La règle est symétrique à la V7.2.130 : gain de place = vert, perte de place = orange.
- Le fait de course est prioritaire sur la réinitialisation normale provoquée par un changement de P-1.
- Le Delta DERRIÈRE reste totalement indépendant.
- Si la position ne change pas, la tendance normale basée sur l'intervalle Apex reste inchangée.

## V7.2.130 — Delta : perte de position orange

- Le Delta DEVANT passe en orange lorsque l'équipe suivie franchit la ligne en ayant perdu au moins une position.
- Cette règle de fait de course est prioritaire sur la réinitialisation normale provoquée par le changement de P-1.
- Le Delta DERRIÈRE reste totalement indépendant et conserve ses règles Velocity.
- Après ce passage, le Delta DEVANT reprend la tendance normale avec le nouveau concurrent devant.

# Velocity V7.2.129 — Delta devant / derrière indépendants

- Sépare complètement l’historique de tendance du Delta devant et du Delta derrière.
- Delta devant : échantillonné quand l’équipe suivie franchit la ligne, puisque la donnée native vient de `followed.interval`.
- Delta derrière : échantillonné quand le poursuivant P+1 franchit la ligne, puisque la donnée native vient de `behind.interval`.
- Règle Velocity devant : écart qui diminue = vert ; écart qui augmente = orange.
- Règle Velocity derrière : avance qui augmente = vert ; avance qui diminue = orange.
- Même comportement pour les écarts en secondes et en tours, avec remise à zéro indépendante si P-1 ou P+1 change.
- La logique commune reste utilisée par Équipe suivie, Focus Sprint et Focus Endurance.

# Velocity V7.2.128 — Delta Apex natif : écarts en tours

- Delta commun : prise en charge des intervalles Apex exprimés en tours, y compris les libellés localisés (`Ronde(s)`, `Vuelta(s)`, `Runde(n)`, `Giro/Giri`, `Volta(s)`).
- Empêche qu’un écart tel que `3 Rondes` soit interprété comme `3 secondes`.
- Équipe suivie, Focus Sprint et Focus Endurance utilisent la même logique temps/tours.
- La tendance vert/orange n’est comparée que si l’unité reste identique entre deux mesures ; un passage secondes ↔ tours repart neutre.

# Velocity V7.2.127 — Delta Apex natif

- Focus Sprint, Focus Endurance et Équipe suivie utilisent désormais une source Delta commune.
- `interval` (`data-type="int"`) Apex devient la source prioritaire pour l'écart au concurrent immédiatement devant.
- L'écart derrière utilise l'`interval` Apex du concurrent P+1, donc son retard direct sur l'équipe suivie.
- `gap` au leader n'est utilisé qu'en fallback si `interval` est indisponible.
- Suppression de la priorité donnée au recalcul par nombre de tours dans la carte Équipe suivie.
- Les couleurs vert/orange utilisent exactement les mêmes valeurs que les écarts affichés.
- L'historique Delta est réinitialisé séparément lorsque P-1 ou P+1 change, pour éviter de comparer deux adversaires différents.
- Le backend applique la même priorité Apex native pour rester cohérent avec l'interface.

# Velocity V7.2.126 — Notifications Analyzer Apex

- Analyzer : nouvelle notification orange en haut à droite, à l’opposé de **ENDURANCE**, pour les nouveaux événements Apex.
- Clic sur la notification : défilement direct vers **PÉNALITÉS ET INFORMATIONS** et remise à zéro des non-lus.
- Libellé dynamique : **Pénalité [équipe]**, **Informations**, **Pénalité & Informations** ou **Pénalités** selon les événements non lus.
- Badge numérique uniquement à partir de 2 événements non lus.
- Le premier `com||` reçu sert de base : l’historique antérieur à la connexion ne génère aucune fausse notification.
- Déduplication de la notification instantanée `msg|msgt` lorsque le même événement arrive ensuite dans `com||`.
- Aucun changement sur les blocs pénalités des autres modes.

# Velocity V7.2.125 — Événements Apex natifs

- Analyzer : `com||` devient la source de vérité structurée de **PÉNALITÉS ET INFORMATIONS**.
- Parsing natif de l'heure, `data-flag`, numéro de kart éventuel et texte complet.
- Typage Apex conservé : `penalty`, `warning`, `msg`, `msg_warning`, `green`.
- Les informations générales sans kart sont conservées.
- Association kart → équipe lorsqu'elle est disponible au moment de l'ingestion.
- `msg|msgt|...` sert de notification immédiate temporaire et est dédupliqué automatiquement dès que la même information apparaît dans `com||`.
- Aucun changement sur les blocs pénalités Qualification, Sprint ou Focus.

# V7.2.124 — Schéma Apex + sessions natives

- Le schéma fourni par le `grid` Apex via `data-type` devient explicitement la source de vérité dès qu’il est disponible ; aucun mapping relatif `cX` ne peut ensuite le remplacer.
- Le diagnostic protocolaire expose désormais `schema_source` et le `column_schema` réellement détecté pour faciliter les vérifications piste par piste.
- Ajout de `/api/apex/sessions` : Velocity interroge directement la commande Apex `S#`, structure les sessions et les classe (qualification, endurance, course, essais, autre).
- Score Relais privilégie les sessions Apex classées `qualification` pour retrouver le contexte R1, avec fallback sur l’ancien parsing brut si l’endpoint structuré n’est pas disponible.
- Reconnaissance étendue des noms de qualification : Qualif / Qualification / Qualifying / Tijdrijden / Chrono(s) / Time Trial / Time Attack.
- Le cache du Service Worker passe à V7.2.124 pour forcer le chargement des nouveaux fichiers.

# V7.2.123 — Données STATS Apex natives

- Alignement du parseur `.P` Velocity sur le JavaScript officiel Apex (`tzfji`) : durées, temps piste, temps stands et `driver_total_time` sont interprétés directement en millisecondes Apex, sans conversion heuristique.
- Lecture enrichie de `.INF` : numéro de kart courant, liste des pilotes et drapeau `current` (`is_current`) sont conservés dans le cache Analyzer.
- SCORE RELAIS rattache désormais chaque relais au pilote fourni par Apex dans `.P`; le relais en cours utilise le pilote `current` de `.INF`.
- Velocity / Velocity Lab utilisent le pilote courant officiel Apex pour la continuité 👤/👥 et privilégient le numéro de kart `.INF` lorsqu'il est disponible.
- Le moteur actuel reste en fallback lorsque `.P` ou `.INF` ne sont pas fournis par une installation Apex.

# V7.2.122 — Score Relais : largeur réellement fixe

- Les colonnes R1 à Rn utilisent désormais un `colgroup` commun et une largeur structurelle fixe de 56 px.
- La largeur totale du tableau des relais est calculée explicitement à partir du nombre de relais, ce qui empêche le navigateur de redistribuer l’espace entre les colonnes.
- Les valeurs à 1, 2 ou 3 chiffres, y compris 100, restent centrées dans des colonnes strictement identiques.
- Aucun changement du calcul des scores, des couleurs, des colonnes fixes ou du scroll horizontal.

# V7.2.121 — Score Relais : colonnes uniformes

- Toutes les colonnes R1 → Rn ont désormais strictement la même largeur.
- Largeur dimensionnée pour afficher confortablement une valeur à trois chiffres comme 100.
- Les scores à un ou deux chiffres restent centrés dans la même largeur.
- Aucun changement des calculs, couleurs, colonnes fixes ou navigation horizontale.

# V7.2.120 — Score Relais : R1 réellement accessible

- Séparation physique des colonnes fixes TOP / POS / KART / ÉQUIPE et de la zone horizontale R1 → Rn.
- R1 et R2 ne peuvent plus être masqués sous les colonnes fixes lorsque le scroll est déjà à zéro.
- Navigation horizontale libre de R1 au dernier relais, avec conservation de la position pendant les rafraîchissements.
- Aucun changement des calculs de Score Relais.

# V7.2.119 — Navigation complète Score Relais

- La vue SCORE RELAIS s’ouvre désormais systématiquement sur R1.
- Le défilement horizontal est indépendant de la vue VELOCITY et peut revenir complètement à gauche jusqu’à R1.
- La position de scroll est conservée pendant les rafraîchissements de SCORE RELAIS, sans être écrasée par les rerenders STATS.
- Les colonnes TOP | POS | KART | ÉQUIPE / PILOTE restent figées pendant la navigation horizontale.
- Amélioration du swipe horizontal sur mobile et trackpad.

# V7.2.118 — TRAFIC + Heat Map unifiés sur le tracking Apex

- Heat Map et TRAFIC utilisent désormais la même phase Apex par concurrent.
- Expiration des positions 5 s après la fin du segment, comme Apex.
- Les segments pit `in/out` ne sont plus projetés artificiellement sur le radar principal.
- Identité concurrent stable `rXXXXX` conservée.

# V7.2.117 — TRAFIC aligné sur le tracking Apex

- Analyzer — ligne **TRAFIC** : l’identité temporelle utilise désormais l’identifiant concurrent Apex stable `rXXXXX` (`apex_row`) et non le numéro de kart.
- Lorsque les impulsions Apex `*`, `*i1`, `*i2`, `*in`, `*out` sont disponibles, TRAFIC utilise exclusivement le moteur de position déjà alimenté par ces événements (`track/s1/s2/s3/in/out`) ; aucun mélange avec l’ancienne interpolation n’est effectué.
- La progression est calculée à partir de l’horodatage et de la durée de la portion Apex, sur le même principe que le Live Tracking Apex.
- Un état dépassé de plus de 5 s est ignoré, comme sur Apex, afin d’empêcher un ancien concurrent de réapparaître sous forme de « kart fantôme ».
- L’ancienne interpolation par passages de tours est conservée uniquement en fallback pour les circuits qui ne fournissent pas de tracking exploitable.
- Aucun changement de design de la ligne TRAFIC ni des autres modules Analyzer.

# V7.2.116

- Analyzer — carte **PÉNALITÉS ET INFORMATIONS** : numéro de kart, nom d’équipe et texte du message agrandis de 25 %.
- La taille de l’heure reste inchangée.
- Aucun changement sur les pénalités des autres modes.

# V7.2.115

- Analyzer uniquement : la carte PÉNALITÉS devient **PÉNALITÉS ET INFORMATIONS**.
- La carte reprend désormais l’intégralité du journal Apex `comments` : pénalités, avertissements et messages d’information.
- Les messages sans kart/équipe (ex. Start kartwissel) sont conservés tels quels, sans association artificielle.
- Les blocs pénalités Sprint, Qualif, Focus et autres modes restent inchangés.

# V7.2.114

- Analyzer : le Classement Live tient désormais intégralement dans la largeur de sa carte sur desktop, sans défilement horizontal.
- Conformité réglementaire : « Cadence requise » devient « Temps mini. par pilote » et reprend directement le paramètre règlementaire « Temps minimum par pilote (minutes) ».
- Pénalités : suppression de la colonne/en-tête PÉNALITÉS ; chaque ligne affiche désormais « ÉQUIPE : TEXTE DE LA PÉNALITÉ » après HEURE et KART.

# V7.2.113
- Météo horaire : textes et icônes réduits de 25 %, typographie affinée.
- Pénalités : hauteur des lignes réduite de 25 %.
- Classement LIVE : largeur et colonnes figées pour supprimer les variations lors de l’alternance Équipe/Pilote ; la carte Pénalités conserve les mêmes axes.

# V7.2.112 — Météo x3 & alignement Pénalités

- Dalles horaires Météo : textes et icônes agrandis x3.
- PÉNALITÉS : HEURE alignée sur POS du Classement LIVE.
- PÉNALITÉS : KART aligné sur la colonne KART du Classement LIVE, avec la même taille de numéro.
- PÉNALITÉS : conservation d’un espace invisible équivalent à la colonne IN pour garantir l’alignement.
- Texte des pénalités en blanc.

# V7.2.111 — Pénalités en colonnes & rééquilibrage Météo/Messagerie

- Carte PÉNALITÉS transformée en tableau à 4 colonnes : Heure | Kart | Équipe | Pénalités.
- Entêtes alignés sur la typographie du Classement Live ; numéro de kart seul ; équipe et pénalité alignées à gauche.
- Messagerie Pilote réduite de 40 % en hauteur sur desktop.
- Météo agrandie de l’espace libéré ; les dalles horaires occupent toute la hauteur disponible sous Vent / Pluie.
- La hauteur cumulée Météo + Messagerie reste identique à Équipe suivie / Conformité réglementaire.

# V7.2.110 — Layout Analyzer équilibré & Pénalités Apex

- **Conformité réglementaire** prend désormais toute la hauteur de la carte **Équipe suivie** afin d'agrandir les cartes pilotes.
- **Météo** est compactée et **Messagerie Pilote** est placée juste dessous ; les deux cartes cumulées ont la même hauteur qu'Équipe suivie / Conformité.
- Nouvelle carte **PÉNALITÉS** sous **Classement Live**, alimentée par le flux Apex.
- Historique complet des pénalités : fusion de la zone Commentaires Apex et de l'historique de la colonne Péna., tri du plus récent au plus ancien, heure et kart conservés lorsqu'ils sont fournis.
- La carte Pénalités est scrollable pour conserver toutes les sanctions sans agrandir excessivement la page.

# V7.2.109 — Temps pilotes officiels Apex

- Conformité réglementaire : temps pilotes alimentés par `driver_total_time` Apex, sans reconstruction locale des relais.
- Compte Rendu : nouvelle section TEMPS DE ROULAGE TOTAL basée sur les totaux Apex officiels.
- Association pilote/relais améliorée grâce à `driver_id` + bloc `INF` Apex.
- Cartes pilotes compactées : suppression de la silhouette, nom/prénom agrandis et temps total en gras.
- Les relais trop courts restent visibles dans le Compte Rendu mais n'affectent pas les totaux pilotes officiels.

# V7.2.107 — Velocity Lab unifié avec le moteur STATS / Score Relais

- Velocity Lab utilise désormais les mêmes relais reconstruits depuis STATS que SCORE RELAIS.
- Delta brut, Delta plateau et Delta corrigé sont strictement identiques entre SCORE RELAIS, le classement VELOCITY et Velocity Lab.
- La composante TRANSITION de Velocity Lab utilise le même Delta corrigé que SCORE RELAIS.
- Les cinq composantes du score affiché dans Velocity Lab reprennent le score du dernier relais reconstruit depuis STATS quand il est disponible.
- Le classement VELOCITY utilise également ce même score de relais reconstruit, avec fallback sur l'ancien moteur uniquement tant que les STATS ne sont pas encore chargées.
- Chargement des SCORE RELAIS lancé en arrière-plan depuis Analyzer pour éviter une divergence tant que l'utilisateur n'a pas ouvert manuellement la vue SCORE RELAIS.

# V7.2.105 — Delta Score Relais unifié & rendu Analyzer stabilisé

- La colonne Δ du classement Velocity utilise désormais exactement le Δ corrigé du dernier relais calculé par SCORE RELAIS lorsque les STATS sont disponibles.
- Le tri Delta utilise la même source de vérité.
- La reconstruction périodique SCORE RELAIS ne relance plus le rendu global Analyzer.
- Heat Map et Velocity ne sont plus démontés/réaffichés pendant le rafraîchissement des relais.
- SCORE RELAIS se rafraîchit de manière isolée et la vue Velocity met à jour uniquement ses cellules Delta.

## V7.2.103

- Delta voisinage harmonisé dans Analyzer, Focus Sprint et Focus Endurance.
- Équipe devant : écart affiché avec signe positif.
- Équipe derrière : écart affiché avec signe négatif.
- Couleurs calculées uniquement sur l’évolution de la magnitude de l’écart entre deux tours du pilote suivi.
- Devant : écart qui se réduit = vert ; qui augmente = orange.
- Derrière : écart qui augmente = vert ; qui se réduit = orange.
- Tolérance de comparaison ramenée à 0,001 s pour éviter de masquer les évolutions utiles.

## V7.2.102
- Spotter/STANDS : cartes en attente = fond sombre + filet orange uniquement.
- Spotter/STANDS : premier kart disponible = fond vert renforcé.
- Analyzer Trafic : détection de course active durcie pour supprimer les cercles adverses fantômes hors session.

# Velocity V7.2.102 — Correction multi-files Spotter

- La validation d’un kart entrant détermine désormais la file choisie avant de sélectionner le kart à attribuer.
- Velocity prend uniquement le premier kart `available` de la file sélectionnée (File 1, 2 ou 3).
- Le kart rendu par l’équipe entrante est ajouté au fond de cette même file via son `queueFile`.
- Les autres files restent totalement inchangées lors de la validation.
- Message explicite si la file choisie ne contient aucun kart disponible.
- La logique Maintenance existante reste inchangée.

# Velocity V7.2.99 — Reset Trafic hors course

- La ligne Trafic utilise désormais la même détection d’activité que la Heat Map avant d’afficher les adversaires.
- En l’absence de course active, les cercles adverses, phases mémorisées et positions interpolées sont purgés immédiatement.
- Un ancien classement Apex ou un état conservé d’une session précédente ne peut plus afficher de cercle fantôme au chargement d’Analyzer.
- Le kart de l’équipe suivie reste seul au centre de la ligne tant qu’aucune course n’est active.

# Velocity V7.2.97 — Identité unique des cartes Spotter

- Correction de la validation d’un kart entrant quand son libellé KV est identique à celui d’une autre carte déjà présente dans une autre file.
- La validation, le déplacement et la maintenance ciblent désormais une instance de carte via `cardId`, et non le seul libellé `KVxx`.
- Un kart entrant validé en File 1 ne peut plus supprimer par erreur une carte de File 2 portant le même libellé KV.
- Migration automatique des anciennes cartes/assignations sans `cardId`.

# Velocity V7.2.97 — Synchronisation STANDS / Spotter

- STANDS Analyzer consomme désormais le même état partagé que le mode Spotter, issu de `/api/spotter-state`.
- Ajout d'un cache navigateur `velocitySharedSpotterState` alimenté à la fois par les modifications locales et par le polling serveur Spotter.
- Mise à jour immédiate des cartes STANDS lorsqu'un autre appareil modifie les files, les entrants ou la maintenance.
- `state.spotter` du flux général reste uniquement un fallback de sécurité.
- Aucun changement des règles Quick Change, du moteur Velocity ou des droits Team.

# Velocity V7.2.95 — Team Management harmonisé

- Tous les boutons du module Team Management reprennent désormais la DA sombre des boutons Analyzer.
- Les actions **SUPPRIMER** utilisent une variante danger sombre à bordure rouge, sans rectangle blanc.
- **CRÉER UNE TEAM** ouvre une modale Velocity dédiée au lieu du `prompt()` du navigateur.
- Suppression d’une Team, suppression d’un membre et fin de Session Course utilisent des confirmations Velocity, sans `confirm()` natif.
- La zone QR Code reste entièrement masquée tant que l’utilisateur ne clique pas sur **QR CODE**.
- Le logo VELOCITY des deux écrans d’onboarding est resserré : V rouge et ELOCITY blanc forment un seul mot, comme sur la Home.

## V7.2.95 — Onboarding Team et partage invitation
- Fenêtre « Associer un appareil » simplifiée : Partager / Copier le lien / QR Code, sans URL affichée.
- QR Code chargé de façon contrôlée avec message de secours en cas d’indisponibilité.
- Écran membre : logo Velocity de la Home, icône d’accueil, texte « Vous rejoignez … en tant que : ».
- Écran installation : titre « Installer Velocity » agrandi de 20 %.

# Velocity V7.2.95 — Onboarding appareil premium

- Refonte complète de la page d'association d'un appareil membre.
- Parcours en deux écrans : association du téléphone, puis installation de Velocity.
- Le bouton **ASSOCIER CET APPAREIL** est désormais l'action principale du premier écran.
- Après association, transition automatique vers les instructions d'installation.
- Texte validé : « Appuyez sur le bouton ⬆️ Partager situé à côté de la barre d'adresse. »
- Étapes dédiées « Ajouter à l'écran d'accueil » puis ouverture via l'icône Velocity.
- Si l'appareil a déjà réclamé cette invitation, l'écran d'installation est affiché directement.
- Aucun changement sur les droits Team, les rôles actifs ou le moteur de Session Course.

# Velocity V7.2.91 — Fin de session : révocation Team Manager

- Un rôle **Team Manager autorisé** dans la fiche d’un membre ne donne plus aucun accès permanent à Velocity.
- Seul un rôle **Team Manager actif** dans une Session Course ouvre l’application complète.
- À la fin de la session, tous les membres invités — Pilote, Spotter ou Team Manager — reviennent à l’écran « En attente d’affectation… ».
- Le propriétaire / navigateur TM non associé à un membre invité conserve son accès normal à Velocity.
- Aucun changement sur les rôles autorisés permanents : ils restent disponibles pour une future affectation.

# Velocity V7.2.91 — Stabilité affichage Spotter

- Le polling des droits Team continue toutes les 3 secondes mais ne relance plus le rendu lorsque l’état d’accès est inchangé.
- Spotter n’est plus démonté/réaffiché à chaque réponse de `/api/device/session`.
- Une coupure serveur transitoire ne remplace plus un écran Spotter/Pilote déjà autorisé par l’écran de verrouillage.
- Le reroutage n’a lieu que si le rôle, la session, l’appareil ou les autorisations changent réellement.
- Suppression des fichiers `__pycache__`/`.pyc` parasites de l’archive GitHub.

# Velocity V7.2.89 — Verrouillage strict des rôles Team

- Un appareil associé à un membre Team est désormais verrouillé par défaut pendant la vérification serveur.
- Un membre sans rôle Team Manager n’accède jamais à Home, Analyzer, Qualification, Sprint, Endurance ou Velocity Lab hors affectation.
- Sans session active : écran « En attente d’affectation ».
- Rôle Spotter actif : seul Spotter est affiché.
- Rôle Pilote actif : seul le Focus Pilote est affiché.
- Rôle Team Manager actif/autorisé : accès complet conservé.
- En cas d’échec réseau lors de la vérification des droits, l’accès reste fermé au lieu de retomber sur l’application complète.
- Un rôle renvoyé par la session est vérifié une seconde fois contre les rôles autorisés du membre.

# Velocity V7.2.89 — Team Management fiabilisé

- Correction de la page noire des invitations `/invite/...` : l’écran d’enrôlement est désormais hors de la page Analyzer et reste visible quand les écrans normaux sont masqués.
- Ajout de la suppression d’une Team et d’un membre, avec confirmation et nettoyage des appareils/invitations associés.
- Session Course : plusieurs membres peuvent être cochés pour un même rôle (Pilote, Spotter, Team Manager).
- « Associer un appareil » ouvre désormais une fenêtre Velocity avec Copier le lien / Partager / QR Code, sans lancer automatiquement Mail.
- Ajout d’un QR Code d’invitation servi directement par Velocity.

# Velocity V7.2.86 — Session de course multi-appareils (prototype)

- Nouveau gestionnaire SESSION COURSE dans le footer Analyzer.
- Création d’une session à partir du circuit actif et de l’équipe suivie.
- Circuit verrouillé côté serveur pendant la session.
- Liens temporaires distincts Spotter et Pilote, avec boutons Copier, Partager et QR Code généré localement.
- Accès Spotter ouvrant uniquement le mode Spotter ; accès Pilote ouvrant le Focus Endurance.
- Le TM peut terminer la session, ce qui invalide immédiatement les deux accès temporaires.

# Velocity V7.2.85 — Alignements finaux Analyzer

- Suppression de la mention « Colonnes Apex Timing enrichies par Velocity ».
- Alignement vertical des en-têtes et des lignes Classement LIVE / Velocity.
- Harmonisation de la taille des titres de colonnes Velocity avec le Classement LIVE.
- Déplacement de COMPTE RENDU dans l’en-tête de la carte ÉQUIPE SUIVIE, à droite.
- Déplacement de RÈGLEMENT dans l’en-tête de la carte CONFORMITÉ RÈGLEMENTAIRE, à droite.

- ÉQUIPE SUIVIE : « Position/Chrono » devient « Position du chrono ».
- HEAT MAP : bouton OK après simulation pour effacer le résultat et revenir à l’état normal.
- MÉTÉO : titre harmonisé avec les autres cartes.
- CONFORMITÉ RÉGLEMENTAIRE : bouton RÈGLEMENT ramené au gabarit des boutons de classement.
- Classement Analyzer : « CLASSEMENT GÉNÉRAL » devient « CLASSEMENT LIVE ».
- STANDS : flèche du bouton retour réduite et recentrée.
- Barre Analyzer : « DÉBRIEF » devient « COMPTE RENDU » avec un style de bouton classique.

# Velocity V7.2.83 — Trafic : dead zone ajustée au kart

- Dead zone de la ligne Trafic calée sur la largeur réelle du visuel du kart avec seulement 1 px de marge.
- À 0,00 s, le bord du cercle adverse est placé juste derrière/devant le pare-chocs sans chevauchement.
- Suppression du double trait vertical aux extrémités : seul le terminateur de l’axe reste visible.
- Les graduations continuent d’utiliser la projection symétrique -10 s / +10 s autour de la dead zone.

7.2.83 — TRAFIC : RESET AU CHANGEMENT DE CIRCUIT
- Purge complète de l'état Trafic au changement de piste : phases/interpolations, cercles persistants et DOM.
- Nouveau circuit = ligne Trafic vierge avant réception des nouvelles données Apex.
- Aucun changement du calcul des écarts ni de la dead zone V7.2.81.

# Velocity V7.2.81 — Dead zone centrale de la ligne TRAFIC

- Le kart suivi occupe désormais une zone centrale infranchissable par les cercles adverses.
- À 0,00 s derrière, le cercle touche le bord gauche du kart ; à 0,00 s devant, il touche le bord droit.
- Les écarts de -10 s à 0 s et de 0 s à +10 s sont reprojetés séparément de part et d'autre de la dead zone.
- La largeur de la dead zone s'adapte automatiquement à la largeur réelle du visuel du kart et à celle des cercles.
- Les graduations 2 / 4 / 6 / 8 / 10 suivent la même nouvelle projection.
- Le calcul physique des écarts et les infobulles restent inchangés.

# Velocity V7.2.80 — Annulation Quick Change & bouton Analyzer

- Ajout d’un bouton **ANNULER** dès le choix du nombre de files et dans l’écran d’initialisation des karts.
- Annuler restaure la configuration précédente sans sauvegarde ni synchronisation d’un brouillon.
- Depuis Analyzer / STANDS, **PRÉPARER LA ZONE QUICK CHANGE** ouvre désormais le même workflow Spotter et revient dans Analyzer après validation ou annulation.
- L’icône Quick Change / paramètres de Spotter utilise le même comportement.

# Velocity V7.2.79 — STANDS / Spotter unifiés

- Une seule détection IN commune à Heat Map et Spotter : statut Apex, colonne `sta/si` et impulsion MAP `*in`.
- La colonne Apex `sta` est désormais interprétée : `si` = IN, `sf` = damier/terminé.
- Les non-partants marqués `si` sont filtrés de la Pit Lane tant qu’ils n’ont aucune donnée sportive.
- Configuration Quick Change réellement partagée entre Analyzer et Spotter sur tous les appareils.
- Si le TM configure les files depuis Analyzer, Spotter s’ouvre directement sur ces files, y compris au premier accès smartphone.
- Si Spotter configure ou modifie les files, STANDS Analyzer reprend automatiquement le même état.
- Le nombre de files et les karts de configuration sont inclus dans le snapshot partagé.
- Sélectionner le même circuit depuis un second appareil ne réinitialise plus le Quick Change déjà préparé.
- Un vrai changement de circuit réinitialise l’état STANDS/Spotter pour éviter toute contamination entre pistes.

# Velocity V7.2.78 — Spotter : filtrage des sessions terminées

## V7.2.78 — IN Apex vs entrée opérationnelle Spotter

- Heat Map inchangée : tous les karts signalés `IN` par Apex restent visibles dans la Pit Lane, y compris sur une session terminée.
- Spotter distingue désormais un état `IN` historique d'une entrée aux stands à traiter.
- Au démarrage de Spotter, les karts déjà `IN` ne sont injectés dans **Karts entrants** que si la session est encore active.
- Pendant une session active, toute transition piste → `IN` continue d'alimenter automatiquement **Karts entrants**.
- Une session terminée avec toute la grille laissée `IN` par Apex ne remplit plus artificiellement le workflow Quick Change.
- Détection d'activité compatible avec courses au temps et au nombre de tours, avec repli sur la présence de karts réellement en piste.

## V7.2.77 — Raccordement live Spotter / Apex

- Correction du flux live Spotter : le module lisait `window.state`, alors que l’état de course est déclaré en `let state` et n’est pas une propriété de `window`.
- Spotter lit désormais directement la même source de vérité que Heat Map via `spotterLiveState()`.
- Ajout d’un pont `window.velocityState` défensif pour les modules qui nécessitent l’état live.
- Lors de la validation de la configuration Spotter, les karts déjà présents dans la Pit Lane Apex sont injectés immédiatement dans **Karts entrants**.
- La détection `status = pit` + impulsion MAP `*in` reste commune à Heat Map et Spotter.


- Spotter utilise désormais la même détection de pit que la Heat Map : statut `pit` ou événement Apex brut `*in`.
- Un kart détecté aux stands est automatiquement ajouté à **Karts entrants**, dans l'ordre d'arrivée.
- Les karts déjà aux stands lors de l'ouverture/amorçage du Spotter sont également récupérés.
- En mode Auto, l'entrée est détectée automatiquement mais **n'est plus validée automatiquement** dans une file : le Spotter humain choisit File 1/2/3 ou Maintenance.
- Protection existante contre les doublons conservée.

# Velocity V7.2.75 — Animations live des classements généraux

- Qualification, Sprint, Endurance et Analyzer : animation de toute la ligne à chaque nouveau passage sur la ligne de chronométrage.
- Violet : meilleur temps absolu de la session.
- Vert : amélioration du meilleur temps personnel.
- Orange : tour non amélioré.
- Déplacement FLIP de la ligne vers le haut ou le bas lorsqu'une position est gagnée ou perdue.
- Animation basée sur une identité stable de l'équipe/pilote afin de ne pas se déclencher sur un simple rafraîchissement Apex.
- Aucun changement des calculs de classement, des chronos ou du moteur Velocity.

# V7.2.75 — Débrief des anciennes sessions Apex

- STATS > ANCIENNES SESSIONS : sélection d’une session historique Apex puis génération d’un Débrief complet.
- Le moteur de Débrief existant est réutilisé avec tous les tours et pits de toutes les équipes de la session sélectionnée.
- L’équipe choisie dans la session est analysée et comparée à l’intégralité du plateau historique.
- Export PDF du Débrief historique avec le nom de la session.

# V7.2.75 — Velocity complet, tri Delta et Mode Test suivi

- Classement Velocity : toutes les équipes évaluables sont désormais disponibles ; 10 lignes restent visibles et le reste est accessible par scroll vertical.
- Nouveau tri « Delta » : les meilleurs gains corrigés (valeurs les plus négatives) remontent en tête, sans modifier la colonne TOP qui reste le rang officiel par Score.
- Velocity Lab : toutes les équipes évaluables sont disponibles, avec défilement vertical et sélection de 2 à 5 karts parmi l’ensemble du plateau.
- Mode Test Endurance : l’équipe suivie peut être changée librement et reste sélectionnée pendant les rafraîchissements synthétiques ; aucun appel serveur réel n’est envoyé lors du suivi en Mode Test.
- Infobulles Velocity : suppression du curseur d’aide « ? » ; les infobulles restent accessibles directement au survol avec le design unifié.

# V7.2.71 — Fiabilisation du Δ Velocity

- Isolation complète de l’apprentissage du Mode Test Endurance : un test ne peut plus réutiliser les relais mémorisés d’une session réelle ou d’un test précédent.
- Clés d’apprentissage désormais scindées par circuit afin d’éviter les comparaisons de relais entre circuits différents partageant les mêmes identifiants Apex.
- Le Δ n’utilise un relais précédent que s’il contient au moins 3 tours exploitables.
- Convention conservée : Δ négatif = gain/plus rapide (vert), Δ positif = perte/plus lent (rouge), affichage au dixième.
- Aucun changement des pondérations du Velocity Engine V1.0.

## V7.2.70 — Δ course et continuité pilote Apex

- Convention du Δ corrigée : négatif = plus rapide (vert), positif = plus lent (rouge).
- Δ affiché au dixième de seconde (`-0,4`, `+0,5`).
- Le calcul Transition conserve le même classement mais utilise désormais explicitement la convention temps : delta relais - delta plateau.
- Détection d’une colonne PILOTE séparée lorsque la grille Apex la fournit.
- Mémorisation du pilote et du kart par relais.
- Colonne PIL. dans Velocity uniquement lorsqu’au moins un pilote Apex est disponible : 👤 pilote identique, 👥 changement pilote.
- Infobulles instantanées sur les emojis.
- Velocity Lab détaille pilotes/karts précédent et actuel, comparabilité et Δ brut / plateau / corrigé.

## V7.2.69 — Velocity Lab : comparatif figé au clic

- Le tableau détaillé n'est plus reconstruit par le rafraîchissement live toutes les ~800 ms.
- La comparaison devient un snapshot figé au moment du clic sur **COMPARER**, afin de préserver totalement le scroll et la lecture.
- Le classement Velocity situé au-dessus continue de se mettre à jour en live.
- Toute nouvelle sélection puis nouveau clic sur **COMPARER** génère un snapshot actualisé.
- Aucun changement du Velocity Engine V1.0 ni des pondérations officielles.

## V7.2.69 — Velocity Lab : scroll comparatif stabilisé

- Conservation de la position verticale et horizontale du tableau comparatif pendant les rafraîchissements live.
- Le tableau ne revient plus en haut lorsqu’on descend dans les facteurs et valeurs brutes.
- Aucun changement du Velocity Engine V1.0 ni des pondérations.

## V7.2.69 — Velocity Lab : comparaison compacte et lisible

- Colonnes du tableau comparatif fortement resserrées pour rapprocher les karts.
- Largeur fixe compacte des colonnes et réduction des paddings horizontaux.
- Taille des textes du comparatif fortement augmentée (environ ×3 selon les lignes).
- Valeurs brutes agrandies et noms d'équipe autorisés à revenir à la ligne dans l'en-tête.
- Aucun changement de l'algorithme Velocity Engine V1.0 ni des pondérations officielles.

## V7.2.69 — Velocity Lab

- Ajout de **Velocity Lab** dans le footer de l’Analyzer.
- Page plein écran fermable à tout moment avec la croix en haut à droite.
- Reprise du classement Velocity avec sélection de **2 à 5 karts**.
- Comparaison détaillée du score officiel du relais en cours.
- Décomposition des cinq facteurs : Rythme, Transition, Potentiel, Régularité et Échantillon.
- Affichage des notes /100, pondérations, contributions en points et valeurs brutes.
- Détail de la confiance et des populations de référence.
- Velocity Lab est strictement en lecture seule : aucune pondération ni aucun score de course n’est modifié.
- Version du moteur affichée : **Velocity Engine V1.0**.

## V7.2.65 — Ligne Trafic complète autour du pilote suivi

- Renommage de « TRAFIC DEVANT » en « TRAFIC ».
- Visuel de kart de profil fourni, utilisé uniquement pour le pilote suivi au centre.
- Karts situés de -10 s derrière à +10 s devant, sans filtre de tours ou de classement.
- Cercles colorés avec numéro conservés pour tous les autres karts.
- Graduations 2, 4, 6, 8 et 10 sous la ligne, de chaque côté.
- Suppression du libellé « PILOTE » pour utiliser toute la largeur disponible.
- Déplacement continu des mêmes cercles afin d’éviter les disparitions intempestives.

## V7.2.63 — Nettoyage et sécurisation du stockage local Analyzer

- Suppression automatique des anciennes sessions Analyzer lourdes.
- Les sessions ne dupliquent plus l’historique complet des relais.
- Apprentissage compacté et limité.
- Écriture localStorage protégée contre les dépassements de quota.
- La sélection d’un circuit ne peut plus être bloquée par une erreur de stockage.

## V7.2.62 — Trafic devant continu et indépendant des tours

- Conservation des cercles de trafic dans le DOM pour éviter les disparitions à chaque rafraîchissement.
- Déplacement fluide et immédiat selon l'écart estimé.
- Suppression des filtres de classement et de nombre de tours.
- Estimation de la position physique entre deux passages de ligne.
- Tolérance à 10,5 s pour éviter le clignotement à la limite des 10 secondes.

## V7.2.60 — Correctif sélection des circuits
- Verrouille le sélecteur pendant le changement de circuit.
- Ignore les anciens états serveur encore en transit.
- Empêche le retour automatique vers le circuit précédent.

## V7.2.59 — Radar et trafic devant
- Palette des cercles harmonisée entre Radar classique et plein écran.
- Ajout de la ligne Trafic devant sur 10 secondes avec numéro de kart et couleur de rythme.

## V7.2.59 — Verrouillage paysage Android uniquement

- Suppression complète du fallback de rotation CSS sur iPhone/iPad.
- Les modes Focus suivent de nouveau l’orientation native d’iOS.
- Verrouillage paysage natif activé uniquement sur Android via Screen Orientation API.
- Déverrouillage automatique à la fermeture des modes Focus Qualification, Sprint et Endurance.

## V7.2.57 — Verrouillage paysage des modes Focus sur iPhone

- Le layout paysage reste figé dans les modes Focus Qualification, Sprint et Endurance.
- Ajout d'un verrouillage visuel de secours lorsque Safari refuse l'API d'orientation.
- Les changements d'inclinaison du téléphone n'activent plus la mise en page portrait du Focus.
- Le comportement responsive normal est restauré à la fermeture du mode Focus.

## V7.2.57 — Mise à jour des circuits Apex Timing

- Suppression de RKC - Karting Paris et La Briqueterie Les Étards (entrées génériques).
- Ajout de RKC - Karting Paris 1200 m et 900 m.
- Ajout de La Briqueterie Les Étards 720 m et 600 m.
- Ajout de Goodwill Karting (Belgique), Solokart (France) et KartCenter Campillos (Espagne).
- Mise à jour des ports WebSocket, URLs live, pays et coordonnées météo.

## V7.2.57 — Mode Test Endurance : validation réseau

- Coupures automatiques basées sur le temps simulé.
- Fréquence et durée réglables.
- Bouton pour forcer une coupure immédiatement.
- État réseau et compteurs visibles en direct.
- Rapport JSON enrichi : coupures, réussites, échecs et durées d’indisponibilité.

## V7.2.57 — Mode Test Endurance dans Analyzer

- Ajout du simulateur longue durée isolé, métriques en direct et export du rapport JSON.
- Suspension du flux réel pendant le test et restauration automatique à l’arrêt.

## V7.2.57 — Nouveau traitement graphique du titre Velocity dans Analyzer

- Suppression du traitement spécial de l’ancien en-tête Velocity.
- Titre VELOCITY aligné graphiquement sur HEAT MAP, STANDS et CLASSEMENT GÉNÉRAL.
- Fonction de tri conservée à droite du titre.

## V7.2.52 — Nouvelle session Spotter vierge à chaque version

- Ignore le cache local Spotter d’une version précédente.
- Ignore les états distants Spotter provenant d’une ancienne version.
- Une nouvelle version démarre vide, puis se synchronise uniquement avec les appareils ouverts sur cette même version.


## V7.2.51 — Synchronisation Spotter smartphone / desktop
- Aligne la version de protocole Spotter sur la version réelle de l’application afin que les configurations créées sur smartphone soient acceptées par le serveur.
- Le Spotter desktop et la carte STANDS de l’Analyzer récupèrent désormais le nouvel état partagé au lieu de conserver l’ancien état.
- En cas de client obsolète, l’application recharge l’état serveur au lieu d’échouer silencieusement.
- Le bouton Retour de STANDS adopte la même hauteur que les autres boutons de la ligne d’actions.
## V7.2.49

- Correction de l’affichage des trois files Spotter dans la carte FILES de l’Analyzer.
- Le nombre de files utilise désormais `queue_mode`, avec détection de secours depuis `queueFile`.

## V7.2.47
- Correction du conflit de synchronisation Spotter entre appareils.
- Suppression des envois automatiques d’états locaux obsolètes.
- Conservation de la configuration lors des mises à jour.
- Rejet serveur des clients Spotter d’une ancienne version.

## V7.2.44
- Ajout d’un espacement supplémentaire entre le titre MESSAGE et les triangles rouges pour éviter tout chevauchement.

## V7.2.42
- Bandeau MESSAGE avec flèches rouges ► animées sur toute la largeur.
- Entrée du message depuis la gauche et sortie vers la droite après 15 secondes.

## V7.2.40 — Messages pilote sur 2 ou 3 lignes équilibrées

- Répartition automatique du message sur deux lignes pour les messages standards.
- Passage automatique sur trois lignes pour les messages longs.
- Conservation de la police F1 Torque et agrandissement maximal du texte.
- Affichage centré et équilibré pour une lecture immédiate en piste.

## V7.2.38 — Police F1 Torque pour la Messagerie Pilote

- Le message délivré au pilote utilise désormais la police F1 Torque.
- Le texte est automatiquement converti en capitales pour une lecture immédiate.
- La taille s'adapte à la longueur du message afin de rester lisible en plein écran.
- Le bandeau MESSAGE, la temporisation de 15 secondes et les règles urgent/non urgent sont conservés.

## V7.2.37 — Habillage du message pilote

- Ajout du bandeau « MESSAGE » inspiré du mode Focus Endurance.
- Ajout d’un filet orange sur toute la largeur disponible.
- Conservation de l’affichage plein écran, de la grande police et de la disparition après 15 secondes.

## V7.2.36 — Correctif Messagerie Pilote en mode Focus

- Message affiché en plein écran sur fond noir avec une très grande police en Qualification, Sprint et Endurance.
- Overlay partagé par les trois modes Focus et placé au-dessus de toute l’interface.
- Disparition automatique maintenue après 15 secondes.
- Message urgent délivré immédiatement.
- Message non urgent délivré au prochain passage du pilote suivi sur la ligne de chronométrage.

## V7.2.34 — Affichage version Home

- Correction de la version affichée sur la page d’accueil : Velocity v7.2.34.
- Alignement du cache et du module Spotter sur la version 7.2.34.

## V7.2.34 — Correctif blocage Home
- Correction de la référence JavaScript résiduelle vers la carte supprimée `analyzerForecast`.
- La sélection des circuits sur la Home n’est plus interrompue par l’Analyzer.
- Les cartes Spotter restent absentes de la page Analyzer.

# Velocity 7.2.33 — Retrait des cartes Spotter de l’Analyzer

- Suppression des cartes Analyzer « Files de karts », « Karts entrants » et « Maintenance ».
- Suppression du rendu JavaScript associé à ces trois cartes.
- Aucun changement apporté au mode Spotter lui-même.
- Version de cache/service worker mise à jour pour forcer le chargement des nouveaux fichiers.

# Velocity 7.2.32 — Nettoyage Analyzer et affichage Spotter

- Suppression de la carte « VAGUE DE QUICK CHANGE » de la page Analyzer.
- Suppression de la carte « OPPORTUNITÉS DE QUICK CHANGE » de la page Analyzer.
- Conservation de la carte singulière « OPPORTUNITÉ DE QUICK CHANGE ».
- Correction de l’intégration des cartes Spotter dans le template réellement utilisé par Flask.
- Affichage dans Analyzer de « FILES DE KARTS », « KARTS ENTRANTS » et « MAINTENANCE ».

# Velocity 7.2.31 — Suppression carte Quick Change

- Suppression de la carte « QUICK CHANGE — FILES DE KARTS » de la page Analyzer.
- Les nouvelles cartes synchronisées avec le mode Spotter restent inchangées.

# Velocity 7.2.30 — Correctif sélection circuit

- Restauration du bloc Analyzer supprimé accidentellement en 7.2.29.
- Correction de l’erreur JavaScript globale qui bloquait la sélection des circuits sur la Home.
- Conservation des nouvelles cartes Spotter : files, karts entrants et maintenance.
- Aucun fichier supplémentaire ajouté à l’archive.

# Changelog

## V7.2.29 — Cartes Spotter dans Analyzer

- Suppression de la carte Vague de Quick Change.
- Suppression de l’ancienne carte Spotter — File FIFO.
- Ajout de la vraie carte des files issue du mode Spotter.
- Ajout de la carte Karts entrants sous les files.
- Ajout de la carte Maintenance sous les karts entrants.
- Ajout des commandes ↶, Préparer la zone Quick Change, Auto/Reprendre, Modifier la file et Réinitialiser.
- Synchronisation avec le même état que Spotter Desktop et smartphone.
- La carte Opportunité de Quick Change est conservée et utilise désormais les vraies files Spotter pour évaluer les karts disponibles.

## V7.2.28 — Verrouillage du scroll mobile

- Le défilement de la page reste autorisé avant la validation de l’appui long.
- Dès que la carte est saisie, la position verticale de la page est mémorisée et verrouillée.
- Les gestes tactiles déplacent uniquement le kart pendant le drag actif.
- Le scroll et l’overscroll du navigateur sont bloqués jusqu’au relâchement.
- La position initiale de la page est restaurée proprement après le dépôt ou l’annulation.
- Le comportement Desktop reste inchangé.

## V7.2.27 — Aperçu drag corrigé

- Suppression du clone complet de la carte qui pouvait hériter du layout Spotter et s’étendre sur toute la largeur.
- Création d’un aperçu flottant isolé, sans les classes responsables de la mise en page.
- Largeur et hauteur verrouillées avec priorité CSS sur les dimensions exactes de la carte source.
- Positionnement par coordonnées fixes plutôt que par une transformation de translation héritée.
- L’aperçu est retiré systématiquement au relâchement ou à l’annulation du déplacement.
- Le fonctionnement Desktop et smartphone conserve le halo vert et le suivi du pointeur.

## V7.2.26 — Appui long mobile stable

- La carte ne grossit plus brièvement dès le premier contact.
- Après 450 ms, le halo vert et le léger agrandissement apparaissent et restent actifs jusqu’au relâchement.
- La carte source ne rétrécit plus lorsque le clone flottant est créé.
- Les synchronisations Desktop/serveur ne reconstruisent plus l’écran pendant un appui long ou un déplacement.
- Le clone reste visible et stable tant que le doigt demeure posé.
- Le fonctionnement Desktop reste inchangé.

## V7.2.25 — Clone mobile uniforme

- Le clone flottant reprend exactement la largeur et la hauteur mesurées sur la carte sélectionnée.
- Les dimensions minimale, maximale et le ratio sont verrouillés afin d’éviter tout redimensionnement responsive.
- Le clone ne dépend plus du contenu ou du type de carte.
- L’agrandissement mobile est uniformisé à 2 % pour toutes les cartes.
- Le comportement Desktop reste inchangé.

## V7.2.24 — Calibrage du déplacement mobile

- Le kart déplacé est affiché légèrement au-dessus du doigt sur smartphone afin de garder la destination visible.
- La détection des files ne dépend plus uniquement de l’élément situé exactement sous le doigt.
- Les colonnes disposent d’une zone d’accroche horizontale et verticale plus tolérante sur mobile.
- Lorsqu’une file ne contient qu’un seul kart, la moitié basse du kart et toute la zone située dessous sélectionnent immédiatement la fin de file.
- La zone libre sous le dernier kart est prolongée pour faciliter un dépôt en dernière position.
- Le fonctionnement Desktop reste inchangé.

## V7.2.23 — Drag & drop fluide Spotter

- Toute la carte de kart devient la zone de prise ; suppression de la petite poignée.
- Appui long de 450 ms avant activation afin de préserver le défilement tactile.
- Halo vert, léger agrandissement et vibration confirment que la carte est saisie.
- La carte mobile reste centrée sous le doigt ou la souris et suit le mouvement sans inertie.
- Les autres cartes s’écartent grâce à un emplacement dynamique de la même taille que la carte.
- Les colonnes s’illuminent lorsqu’elles deviennent la destination active.
- La zone Maintenance s’illumine en rouge lorsqu’elle peut recevoir le kart.
- Le bouton d’annulation ↶ reste disponible pour restaurer la dernière manipulation.

## V7.2.22 — Recaler la file Desktop

- Après Auto puis Reprendre, le panneau Recaler la file n’occupe plus toute la largeur sur Desktop.
- Le bloc de recalage reprend exactement la largeur de la carte des files du Spotter.
- Les Karts entrants et la Maintenance restent dans la colonne droite, comme dans la vue Spotter normale.
- La transition entre la vue normale et la vue de recalage conserve la même structure et le même centrage.

## V7.2.21 — Auto et Reprendre Spotter

- Sur Desktop, le bouton Auto devient un bouton orange « ▶ REPRENDRE » lorsque le mode Auto est actif.
- Le bouton Desktop reprend le même état visuel que sur smartphone.
- Sur smartphone, le libellé « ▶ REPRENDRE » est affiché entièrement sans être tronqué.

## V7.2.20 — Centrage Desktop Spotter

- La carte des files est réduite à la largeur exacte des trois files, sans modifier la taille des cartes de kart.
- L’ensemble Files + Karts entrants + Maintenance est centré dans la page Desktop.
- La barre Live | ↩ | Préparer la zone Quick Change | Auto | Modifier la file | Réinitialiser est centrée.
- La carte Maintenance reste systématiquement sous la carte Karts entrants.
- Le numéro de l’équipe est affiché au-dessus du nom de l’équipe dans les cartes de kart entrant, sur Desktop et smartphone.

## V7.2.19 — Correction Desktop Spotter

- Le titre Spotter retrouve exactement le style orange, le corps et la hauteur du libellé Endurance dans Analyzer.
- Suppression de la barre mobile dupliquée « Live | ↩ | Auto | ⚙ | Quick Change » en version Desktop.
- Conservation d’une seule barre de commandes Desktop.
- Suppression des anciens boutons Modifier la file et Réinitialiser placés en bas de la page Desktop.
- Fond supérieur conservé en noir comme dans Analyzer.

## V7.2.18 — Commandes Desktop Spotter

- Flèche d’annulation Desktop remplacée par une flèche de retour horizontale.
- Nouvelle barre : Live | ↩ | Préparer la zone Quick Change | Auto | Modifier la file | Réinitialiser.
- « Paramètres » devient « Préparer la zone Quick Change ».
- Ajout du bouton Modifier la file avec conservation des karts et adaptation à 1, 2 ou 3 files.
- Ajout du bouton Réinitialiser avec confirmation.
- Suppression du fond coloré en haut du Spotter Desktop au profit du fond noir de l’Analyzer.
- Le titre Spotter reprend exactement la typographie, le corps et la hauteur du titre Endurance de l’Analyzer.

## V7.2.17 — En-tête et cartes Desktop Spotter

- L’en-tête Desktop commence désormais par « Spotter », puis le filet orange.
- L’en-tête reprend la hauteur, le corps, la graisse, l’espacement et la couleur de « Endurance » dans Analyzer.
- La ligne Live | ↶ | Auto | Paramètres est déplacée sous le filet orange.
- Les commandes Desktop deviennent des boutons horizontaux et homogènes.
- Les cartes des files sont agrandies de 25 % sur Desktop.
- Le kart et les textes sont recentrés dans chaque carte.
- L’ensemble des files est centré dans la carte principale.

## V7.2.16 — Mise en page Desktop Spotter

- Les cartes de kart conservent exactement la même taille en mode 1, 2 ou 3 files.
- Le texte reste contenu et centré dans la partie droite de chaque carte, y compris avec 3 files.
- Nouveau titre Desktop « Spotter » à la même hauteur que le titre « Endurance » de l’Analyzer.
- Suppression de l’ancien filet Spotter et ajout du filet orange sous le nouveau titre.
- Les files sont rapprochées et occupent désormais environ 60 % de la largeur.
- La colonne Karts entrants et Maintenance est agrandie à environ 40 % de la largeur.

## V7.2.15 — Desktop Spotter, annulation et synchronisation

- Desktop Spotter sur toute la largeur avec une répartition 75 % pour les files et 25 % pour le panneau latéral.
- Cartes des files réduites de 25 % sur ordinateur et alignées à gauche.
- Karts entrants empilés dans la colonne droite, puis Maintenance juste en dessous.
- Suppression du bouton Menu interne au Spotter sur ordinateur pour éviter le doublon avec le menu général.
- Remplacement de « Sortie » par un grand bouton ↶ qui annule uniquement la dernière action après confirmation.
- L’annulation restaure également un déplacement en tête de file, un changement de file, une validation ou une mise en maintenance.
- Synchronisation serveur bidirectionnelle : les actions du mode développeur, du mobile et du Desktop sont répercutées entre les écrans.
- Préparation du même état partagé pour l’intégration future dans Analyzer.

## V7.2.14 — Maintenance et déplacement Spotter

- Bouton Maintenance rouge, réduit et remplacé par une icône d’avertissement.
- Halo vert autour de la carte saisie et de la carte mobile pendant le déplacement.
- La carte mobile suit directement le doigt ou la souris.
- Les karts en maintenance utilisent la même carte pleine largeur que les karts entrants.
- Sélection exclusive de la file avant remise en circulation.
- Confirmation obligatoire avant de remettre un kart en maintenance dans la file choisie.

## V7.2.13 — UX Spotter et validation par file

- Appui long de 500 ms sur la poignée avant d’autoriser le déplacement d’une carte.
- Le glissement avant l’appui long conserve le défilement normal de la page.
- Suppression de la case visuelle « Fin de file » ; la zone d’insertion reste visible sous la dernière carte.
- Nouvelle carte de kart entrant sur toute la largeur : informations sur 1/3, commandes sur 2/3.
- Sélection exclusive de la file avec de grands boutons circulaires 1, 2 et 3.
- Bouton Valider vert et principal ; bouton Maintenance plus petit sur la même ligne.
- Le kart validé est ajouté en dernière position de la file sélectionnée.

## V7.2.12 — Déplacement précis des cartes Spotter

- Suppression du préfixe « Kart » dans les noms affichés.
- Poignée intégrée au bord droit de la carte, sans fond.
- La carte déplacée suit exactement le doigt ou la souris, sans saut au démarrage.
- Zone d’insertion lumineuse entre deux cartes et après la dernière carte.

## V7.2.11 — Poignées et lisibilité Spotter

- Le déplacement d’un kart démarre uniquement depuis une poignée dédiée.
- Le glissement vertical sur le reste de la carte fait défiler la page sans déplacer le kart.
- Textes Score et Conf. agrandis de 50 %.
- Nom d’équipe agrandi de 50 %, limité à deux lignes puis tronqué.
- Identifiant KV masqué sur smartphone.
- Temps restant agrandi de 25 %.

## V7.2.10 — Files multiples Spotter

- Activation des modes 1, 2 et 3 files.
- Chaque file reste verticale, avec les karts les uns sous les autres.
- En mode 3 files : File 1 | File 2 | File 3 sur toute la largeur.
- Recentrage des textes dans la moitié droite de chaque carte, entre le kart et le bord.
- Conservation des cartes carrées et du demi-kart latéral fourni.


## V7.2.9 — File verticale Spotter

- Affichage de la file de karts en colonne verticale.
- Les karts d’une même file sont désormais placés les uns sous les autres.
- Conservation des cartes carrées avec le demi-kart à gauche et les informations à droite.
- Dimensionnement prévu pour accueillir jusqu’à trois files côte à côte.
- Mise à jour de la version, du cache et du service worker.

# Velocity V7.2.8 — Cartes Spotter carrées

- Cartes carrées conservant trois karts par rangée sur la largeur du Spotter.
- Demi-kart placé à gauche sur toute la hauteur de chaque carte.
- Informations regroupées et redimensionnées dans la moitié droite.
- Remplacement de l’ancien visuel du kart par le fichier fourni.
- Mise à jour de la version, du cache et du service worker.

# Velocity V7.2.7 — Demi-kart latéral du Spotter

- Remplace le kart placé en bas par une moitié de kart verticale sur le côté gauche de chaque carte.
- Réserve la partie droite aux informations afin d'améliorer la lisibilité.
- Transforme les cartes carrées en cartes horizontales plus adaptées au mode Spotter.
- Conserve les couleurs et les actions des états disponible, réservé, entrant et maintenance.
- Met à jour la version affichée sur la page d'accueil et le cache de l'application.

# Velocity V7.2.5 — Cartes-karts du Spotter

- Remplacement visuel des carrés du Spotter par des cartes sombres intégrant l’avant d’un kart en partie basse.
- Conservation des états fonctionnels avec contours dynamiques : vert disponible, rouge réservé/entrant, orange maintenance.
- Réorganisation des informations au-dessus du pare-chocs pour améliorer l’identification immédiate des karts.
- Visuel optimisé sur fond transparent pour les écrans mobiles.

# Velocity V7.2.4 — Couleurs dynamiques des deltas

- Rétablit les couleurs vert / orange des deltas dans Analyzer.
- Utilise la même logique dans les Focus Sprint et Endurance.
- Ajoute un suivi tour par tour robuste fondé sur le numéro de tour et le dernier chrono.
- Ajoute la tendance du delta dans le Focus Qualifications.
- Vert : évolution favorable ; orange : évolution défavorable ; blanc : neutre ou première mesure.
- Conserve une tolérance de 0,03 s pour éviter les changements de couleur parasites.

# Velocity V7.2.3 — Détection dyn1 des courses au nombre de tours

- Décode les trames Apex `dyn1|text|Giro X/Y`.
- Prend aussi en charge `Giri`, `Tour`, `Tours`, `Lap` et `Laps`.
- Utilise directement le tour courant et le total fournis par Apex.
- Supprime tout ancien compte à rebours lorsqu'une progression en tours est reçue.
- Met à jour l'affichage `X/Y tours` dans Sprint, Qualifications, Endurance, Focus et Analyzer.
- Conserve le moteur de course, la Heat Map et le classement général inchangés.

# Velocity V7.2.2 — Courses au nombre de tours

- détection d'une cible de tours Apex explicite ;
- affichage prioritaire sous la forme `7/8 tours` ;
- suppression de l'ancien temps restant lorsqu'une course est définie en tours ;
- correction appliquée aux écrans Sprint, Qualifications, Endurance, Focus et Analyzer.

# Velocity V7.2.1 — AUTO gris et messagerie agrandie

- Bouton AUTO gris, aligné sur le traitement du bouton Classement virtuel.
- Champ de messagerie pilote plus haut et texte agrandi.

# Velocity V7.2.1 — Connexion Velocity ↔ Spotter

- Synchronisation serveur de la file FIFO entre Spotter et Analyzer.
- Score et confiance affichés dans Spotter depuis le moteur Velocity existant, sans nouvel algorithme.
- Dernière équipe utilisatrice et identifiant KV partagés.
- Analyzer affiche l’ordre, la disponibilité, les attributions et la maintenance en temps réel.

# Velocity V7.1.10 — Configuration Spotter et messagerie pilote

- À la première ouverture du Spotter après chaque nouvelle version, le menu de configuration est affiché avant le lancement de la session.
- Le bouton AUTO reçoit un traitement visuel de bouton pour indiquer clairement qu'il est cliquable.
- Le titre MESSAGERIE PILOTE reprend exactement la taille et l'alignement de CONFORMITÉ RÈGLEMENTAIRE.
- L'emoji et le titre sont centrés sur la même ligne.
- Le champ de 25 caractères utilise toute la largeur disponible à côté du bouton ENVOYER.
- URGENT adopte la même taille visuelle que ENVOYER.

# Velocity V7.1.9 — Mode Auto et messagerie pilote

- Le mode FREE du Spotter devient le mode AUTO dans toute l’interface.
- Le suivi estimé et le recalage FIFO conservent leur fonctionnement.
- La carte Messagerie pilote de l’Analyzer est réorganisée sur deux lignes.
- Le titre MESSAGERIE PILOTE reprend la taille, la couleur et la police de CONFORMITÉ RÈGLEMENTAIRE.
- Le champ de 25 caractères est compacté avec compteur intégré pour libérer de la place aux commandes ENVOYER et URGENT.
## V7.2.1799
- Affichage des observations des karts en piste sans KV confirmé, sans attribuer leur identité physique.

### V7.2.1800 — Rattrapage Score Relais (10 octobre 2026)
- Réconciliation automatique des cellules Score Relais depuis les tours et passages aux stands persistés de la Session Course, sans accès Apex ni reconstruction STATS.
- Calcul asynchrone et limité à une fois par minute par session active/consultée ; upsert sans suppression des notes existantes.
- Un relais dont les tours sont absents ne reçoit pas de note artificielle (cas RACING UP ALPHA R1–R4 dans l'export fourni).
- Maintien des corrections d'interface KV/radar et validation Spotter du candidat partiel.

### Correctif EN PISTE radar / Apex (V7.2.1800)
- Priorité absolue au compteur `otr` fourni par la colonne Apex « En piste ».
- Les durées `[H:MM]` extraites du nom du pilote ne sont plus autorisées à écraser ce compteur.
- Le correctif est appliqué à la source des données pour tous les affichages utilisant `track_timer`.


## V7.2.1820 — KV provisoires centralisés et chronos initiaux
- Attribution de KV provisoires côté SQL, par course et équipe live, via une écriture atomique.
- Le registre affiche ces KV immédiatement, sans les confondre avec une identité physique confirmée par Spotter.
- CHRONO POT./RÉC. utilise les temps best/last déjà présents dans les données Analyzer pour les KV provisoires.
- Conservation du moteur de calcul, des affectations physiques Spotter et des archives.

## V7.2.1822 — KV provisoires visibles dans Analyzer
- Le classement Analyzer affiche le KV de suivi provisoire transmis par Spotter sans le confondre avec une identité physique confirmée.
- La carte KARTS affiche le KV provisoire associé à l'équipe, sans modifier les calculs POT/RÉC ni les règles Quick Change.
- Aucun changement aux routes Render, au SQL ou aux calculs des chronos.

## V7.2.1823 — KV Spotter affichés dans Analyzer
- Identité KV provisoire lue du registre SQL par clé équipe, indépendamment du mode kart.
- Colonne KV du classement et carte KARTS alignées sur Spotter; aucun changement des calculs de notes/chronos.
- Les KV provisoires restent distincts des identités physiques confirmées.

## V7.2.1838 — Focus Endurance : affichage des arrêts aux stands
- Ajout dans la case gauche du Focus Endurance de la ligne `Arrêts : X`, sous la position du dernier chrono.
- Libellé en bleu (même teinte que le temps de sortie des stands).
- Même taille que le nom de l’équipe, sans modifier la taille des autres textes.
- Resserrement léger des espacements internes pour conserver le gabarit initial de la case.

## V7.2.1843 — Focus Endurance : chiffre des arrêts en gras
- Le chiffre noir du badge bleu des arrêts utilise désormais la fonte **F1 Torque** (graisse bold réelle) au lieu de F1 Regular.
- Aucune modification du positionnement, de la taille du chiffre, du rectangle ou des données Apex.
- Numéro applicatif et version du cache mobile actualisés.
