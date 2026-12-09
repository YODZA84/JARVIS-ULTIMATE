# JARVIS ULTIMATE

Assistant personnel pour Windows inspiré de JARVIS (Iron Man) : interface holographique noir et cyan, commandes en français, contrôle du PC avec permissions, pensé pour un PC modeste (Ryzen 3 3200G, 14 Go de RAM, SSD 128 Go).

**[English version → README.en.md](README.en.md)**

## État du projet

Le projet est développé étape par étape. **Version actuelle : 0.2.0 (étapes 1 à 3).**

| Étape | Contenu | État |
|---|---|---|
| 1 | Interface futuriste, permissions, historique, SYSTEM MONITOR, commandes heure/date/système | Disponible |
| 2 | PC CONTROL CENTER (permissions, historique, arrêt d'urgence) | Disponible |
| 3 | APP CONTROL : applications, dossiers, volume, fenêtres, recherche web | Disponible |
| 3b | Gestion de fichiers (copier, déplacer, renommer), luminosité | À venir |
| 4 | AI CORE (IA locale légère + API distante facultative) et MEMORY CORE | À venir |
| 5 | VOICE CORE : reconnaissance vocale française, voix masculine et féminine, mot « JARVIS » | À venir |
| 6 | WEB SEARCH, AUTOMATION, routines | À venir |
| 7 | Documentation finale et version stable | À venir |

Ce que fait déjà la version 0.2.0 : répondre à « quelle heure est-il ? » ou « combien de RAM utilise mon PC ? », ouvrir et fermer des applications (« ouvre Chrome », « ferme Discord »), ouvrir vos dossiers, régler le volume, changer de fenêtre, ouvrir un site ou lancer une recherche Google, et tenir l'historique des actions. La voix et l'IA conversationnelle ne sont **pas encore** disponibles.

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
├── modules/                modules fonctionnels (system_monitor, …)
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
