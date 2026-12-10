# Historique des versions

## 0.3.2 — OpenRouter
- IA distante : plus de marge de réponse (1500 tokens) pour les modèles qui réfléchissent avant de répondre.
- README : guide OpenRouter (modèles gratuits « :free », sans carte bancaire).

## 0.3.1 — IA en ligne gratuite
- Ajout d'un User-Agent explicite pour les requêtes IA (certains services comme Groq bloquent le User-Agent par défaut de Python).
- README : guide pour utiliser une IA distante gratuite (Groq) sans carte bancaire.

## 0.3.0 — Étape 4 : AI CORE et MEMORY CORE
- Conversation en français avec une IA : locale (Ollama / LM Studio sur ce PC, rien ne sort de l'ordinateur) ou distante (API compatible OpenAI, en https, clé dans `.env`).
- Aucun modèle n'est téléchargé par JARVIS. Bouton « Tester l'IA » et messages d'aide si Ollama ou le modèle est absent.
- Les commandes (heure, applications, volume…) restent instantanées ; seules les autres phrases vont à l'IA. Les questions « explique-moi la RAM » vont à l'IA.
- MEMORY CORE : souvenirs (« souviens-toi que… », « oublie que… », « que sais-tu de moi ? ») et liste de tâches (« ajoute … à ma liste de tâches », « termine la tâche 2 »), stockés localement. Effacer toute la mémoire demande une autorisation.
- Option pour ne pas transmettre les souvenirs à l'IA.
- Le mode local refuse toute adresse autre que cet ordinateur ; le mode distant exige https.
- Lecture d'un fichier `.env` (clé API) sans dépendance supplémentaire.
- 13 nouveaux tests (34 au total), dont un faux serveur d'IA.

## 0.2.0 — Étapes 2 et 3 : APP CONTROL
- Ouvrir et fermer des applications depuis l'interface ou par commande : « ouvre Chrome », « lance Spotify », « ferme Discord ».
- Liste d'applications autorisées (Chrome, Edge, Firefox, Opera GX, Spotify, Discord, Steam, Bloc-notes, Calculatrice, Paint, Word, Excel…) + ajout de vos propres applications (.exe / .lnk).
- Fermer une application demande une autorisation ; l'Explorateur et le Gestionnaire des tâches ne sont jamais fermés.
- Ouvrir vos dossiers : « ouvre mon dossier Téléchargements » (Documents, Bureau, Images, Musique, Vidéos).
- Volume : « augmente le volume », « baisse le son », « coupe le son ».
- Fenêtres : « quelles applications sont ouvertes ? », « bascule sur Chrome ».
- Sites et recherche : « ouvre YouTube », « cherche … sur Google ».
- 10 nouveaux tests automatiques (21 au total).
- Correction : les applications ajoutées par l'utilisateur sont bien conservées dans la configuration.

## 0.1.0 — Étape 1 : fondations
- Interface futuriste noir et cyan (pywebview + HTML/CSS/Canvas) : hologramme animé, visualiseur audio, horloge, jauges CPU/RAM/disque, indicateur d'état.
- 10 écrans : Accueil, AI CORE, VOICE CORE, SYSTEM MONITOR, APP CONTROL, MEMORY CORE, WEB SEARCH, AUTOMATION, PC CONTROL CENTER, SETTINGS.
- Système de permissions à trois niveaux (simple, sensible, critique) + actions interdites, fenêtre AUTORISER / REFUSER, confirmation « CONFIRMER » pour les actions critiques.
- Historique SQLite de toutes les actions, consultable dans PC CONTROL CENTER.
- Bouton d'arrêt d'urgence des automatisations.
- SYSTEM MONITOR : CPU, RAM, disque, batterie, GPU, activité.
- Commandes en français : heure, date, RAM, CPU, disque, batterie, GPU, état du système.
- Paramètres persistants (voix, IA, interface, sécurité).
- Tests automatiques (pytest) et workflows GitHub Actions (tests, compilation de JARVIS.exe, install.exe).

Pas encore disponibles : voix, IA, contrôle des applications et des fichiers (étapes 2 à 6).
