# JARVIS ULTIMATE

Assistant personnel pour Windows inspiré de JARVIS (Iron Man) : interface holographique noir et cyan, commandes en français, contrôle du PC avec permissions, pensé pour un PC modeste (Ryzen 3 3200G, 14 Go de RAM, SSD 128 Go).

**[English version → README.en.md](README.en.md)**

## État du projet

Le projet est développé étape par étape. **Version actuelle : 0.3.0 (étapes 1 à 4).**

| Étape | Contenu | État |
|---|---|---|
| 1 | Interface futuriste, permissions, historique, SYSTEM MONITOR, commandes heure/date/système | Disponible |
| 2 | PC CONTROL CENTER (permissions, historique, arrêt d'urgence) | Disponible |
| 3 | APP CONTROL : applications, dossiers, volume, fenêtres, recherche web | Disponible |
| 3b | Gestion de fichiers (copier, déplacer, renommer), luminosité | À venir |
| 4 | AI CORE (IA locale légère + API distante facultative) et MEMORY CORE | Disponible |
| 5 | VOICE CORE : reconnaissance vocale française, voix masculine et féminine, mot « JARVIS » | À venir |
| 6 | WEB SEARCH, AUTOMATION, routines | À venir |
| 7 | Documentation finale et version stable | À venir |

Ce que fait déjà la version 0.3.0 : tenir une conversation en français avec une IA (locale ou distante), retenir des souvenirs et gérer une liste de tâches,  répondre à « quelle heure est-il ? » ou « combien de RAM utilise mon PC ? », ouvrir et fermer des applications (« ouvre Chrome », « ferme Discord »), ouvrir vos dossiers, régler le volume, changer de fenêtre, ouvrir un site ou lancer une recherche Google, et tenir l'historique des actions. La voix (micro et réponse parlée) n'est **pas encore** disponible.

## Installation

### Option A : installateur (recommandé)
1. Ouvrez l'onglet **Releases** du dépôt et téléchargez `install.exe`.
2. Lancez-le et suivez l'assistant. Une désinstallation propre est fournie (Paramètres Windows → Applications, ou raccourci du menu Démarrer).
3. Alternative sans installation : `JARVIS-portable-windows.zip`, à décompresser puis lancer `JARVIS.exe`.

Windows peut afficher un avertissement SmartScreen, car le programme n'est pas signé : « Informations complémentaires » puis « Exécuter quand même ».

### Option B : depuis le code source
Prérequis : Windows 10/11, [Python 3.10 ou plus](https://www.python.org/downloads/) (cochez « Add Python to PATH »), WebView2 (déjà présent sur Windows 11 et la plupart des Windows 10).

```bat
git clone https://github.com/YODZA84/JARVIS-ULTIMATE.git
cd JARVIS-ULTIMATE
scripts\setup.bat
scripts\run.bat
```

Test sans interface : `python main.py --selftest`

## IA locale avec Ollama (recommandé pour ce PC)

JARVIS ne télécharge aucun modèle. Pour avoir une IA locale :
1. Installez [Ollama](https://ollama.com/download) (gratuit).
2. Dans un terminal : `ollama pull qwen2.5:1.5b` (environ 1 Go, rapide sur un petit processeur). Alternative plus capable mais plus lente : `ollama pull llama3.2:3b` (environ 2 Go). Les modèles disponibles sont listés sur [ollama.com/library](https://ollama.com/library).
3. Dans JARVIS : SETTINGS → vérifiez « Modèle local » (par défaut `qwen2.5:1.5b`), puis AI CORE → **Tester l'IA**.

Sur un processeur sans carte graphique dédiée, les réponses arrivent mot après mot, en quelques secondes à quelques dizaines de secondes. Un modèle plus petit répond plus vite mais moins bien.

### IA distante gratuite, sans carte bancaire (exemple : Groq)
Une IA en ligne est beaucoup plus rapide et plus performante qu'un petit modèle local. Exemple avec [Groq](https://console.groq.com/keys) (inscription par e-mail, sans carte) :
1. Créez une clé API sur console.groq.com/keys.
2. Créez le fichier `%APPDATA%\JARVIS-ULTIMATE\.env` (version installée) contenant : `JARVIS_API_KEY=votre_cle`.
3. JARVIS → SETTINGS : Mode **Distante**, adresse `https://api.groq.com/openai/v1`, modèle (par exemple `llama-3.3-70b-versatile` ; la liste change, voir la console Groq), puis Enregistrer.
4. AI CORE → **Tester l'IA**.

Les offres gratuites ont des limites de requêtes et peuvent changer. Vos questions (et vos souvenirs, sauf si vous décochez l'option) sont envoyées au service : ne leur confiez rien de sensible.

### Autre option gratuite : OpenRouter
Clé sur openrouter.ai/keys (sans carte). SETTINGS : mode **Distante**, adresse `https://openrouter.ai/api/v1`, modèle = l'identifiant d'un modèle **gratuit** (se terminant par `:free`) copié depuis openrouter.ai/models avec le filtre de prix « Free ». Les modèles gratuits changent régulièrement : si l'IA répond « modèle introuvable », choisissez-en un autre. Limite gratuite par défaut : environ 50 requêtes par jour.

### IA distante (facultatif)
SETTINGS → Mode « Distante », adresse de l'API en **https** (compatible OpenAI) et nom du modèle. Placez la clé dans un fichier `.env` :
`JARVIS_API_KEY=votre_cle` — dans `%APPDATA%\JARVIS-ULTIMATE\.env` (version installée) ou à la racine du projet (code source). Ne publiez jamais ce fichier. En mode distant, vos questions sont envoyées au service choisi.

## Compilation

### En local
```bat
scripts\build_windows.bat
```
Résultat : `dist\JARVIS\JARVIS.exe`.

### install.exe et uninstall
Installez [Inno Setup 6](https://jrsoftware.org/isinfo.php), puis :
```bat
iscc /DMyAppVersion=0.1.0 installer\jarvis.iss
```
Résultat : `Output\install.exe`. Le programme de désinstallation (`unins000.exe`) est généré automatiquement par l'installateur et installé avec JARVIS.

### Automatiquement avec GitHub Actions
- À chaque envoi sur `main` : tests (`ci.yml`).
- À chaque tag `v*` (par exemple `v0.1.0`) : compilation de `JARVIS.exe`, création de `install.exe` et du ZIP portable, puis publication dans **Releases** (`build-windows.yml`). Le workflow peut aussi être lancé à la main (onglet Actions → Run workflow).

## Sécurité et permissions

| Niveau | Comportement | Exemples |
|---|---|---|
| Simple | Exécutée directement | heure, infos système, ouvrir une application autorisée |
| Sensible | Fenêtre AUTORISER / REFUSER | copier ou déplacer un fichier, fermer une application, télécharger |
| Critique | Il faut en plus taper `CONFIRMER` | supprimer un fichier, installer un logiciel, exécuter un script |
| Interdit | Jamais exécutée | désactiver la sécurité, contourner UAC, écrire dans le registre |

Toute action inconnue est traitée comme critique. Toutes les décisions sont consignées dans l'historique (PC CONTROL CENTER) et un bouton d'arrêt d'urgence stoppe les automatisations. JARVIS ne contourne jamais les permissions de Windows.

## Données personnelles et secrets

- Aucune clé API dans le dépôt : copiez `.env.example` en `.env` (ignoré par Git).
- Les données (configuration, historique, mémoire) restent sur votre PC : `%APPDATA%\JARVIS-ULTIMATE` pour la version installée, `data/` en mode développement (ignoré par Git).
- Aucun modèle IA n'est téléchargé automatiquement. Les modèles (étape 4) se placent à la main dans `models/` ; le projet complet doit rester sous 30 Go.

## Structure du projet

```
JARVIS-ULTIMATE/
├── main.py                 point d'entrée
├── core/                   configuration, permissions, historique, commandes
├── modules/                modules fonctionnels (system_monitor, app_control, ai_core, memory_core)
├── ui/                     interface HTML/CSS/JS (hologramme canvas)
├── tests/                  tests automatiques
├── scripts/                setup.bat, run.bat, build_windows.bat
├── installer/              script Inno Setup (install.exe)
└── .github/workflows/      tests et compilation Windows
```

## Mise à jour

- Version installée : téléchargez le nouvel `install.exe` et lancez-le (vos données dans `%APPDATA%` sont conservées).
- Code source : `git pull` puis `pip install -r requirements.txt`.

## Problèmes connus

| Problème | Solution |
|---|---|
| Fenêtre blanche ou vide au lancement | Installez le runtime [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) |
| `python` introuvable | Réinstallez Python en cochant « Add Python to PATH » |
| Avertissement SmartScreen | Le programme n'est pas signé : « Informations complémentaires » → « Exécuter quand même » |
| Informations GPU indisponibles | PowerShell doit pouvoir lire Win32_VideoController ; sinon le module affiche « indisponible » |
| Animation saccadée | Paramètres → réduire les images par seconde ou désactiver les animations |

## Licence

MIT, voir [LICENSE](LICENSE).
