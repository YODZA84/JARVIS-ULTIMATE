# Historique des versions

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
