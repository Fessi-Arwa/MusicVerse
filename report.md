# MusicVerse — Rapport de développement

## 1. Présentation du projet

MusicVerse est une application web locale qui permet de créer et d’organiser une bibliothèque musicale personnelle. On peut ajouter ses morceaux, les rechercher, les marquer comme favoris, les réunir dans des playlists et écouter les fichiers audio associés.

Le projet comprend une interface web développée avec Flask et une interface en ligne de commande (CLI) qui renvoie du JSON. Ces deux interfaces utilisent les mêmes services et la même base SQLite. Le dépôt utilise Mistral Vibe et son hook pour enregistrer les événements de développement dans `events/`.

## 2. Fonctionnalités actuelles

### Interface web

- Tableau de bord avec accès à la bibliothèque, aux playlists et au lecteur.
- Ajout et modification d’un morceau avec titre, artiste, genre et album facultatif.
- Sélection facultative d’un fichier MP3 lors de l’ajout d’un morceau.
- Recherche par titre, artiste, album ou genre.
- Ajout et retrait des favoris.
- Création de playlists, puis ajout ou retrait manuel de morceaux.
- Lecture dans le navigateur des fichiers audio locaux associés aux morceaux.
- Association d’une pochette d’album.

### CLI utilisable par un agent

Les commandes CLI renvoient leurs résultats au format JSON. Un agent peut consulter la bibliothèque, rechercher des titres, afficher les favoris, créer une playlist vide et obtenir des suggestions.

```powershell
python -m musicverse.cli search --query "BTS"
python -m musicverse.cli create-playlist --name "Mes favoris du soir"
python -m musicverse.cli similar --song-id 124 --limit 3
python -m musicverse.cli list --favorites
```

La commande `similar` propose des morceaux du même artiste, du même album ou du même genre. La CLI donne à un agent un moyen concret d’interagir avec les données sans naviguer dans les pages web.

## 3. Données et stockage

La table `songs` conserve l’identifiant, le titre, l’artiste, l’album, le genre, le statut favori et les références vers les fichiers audio et les pochettes. Les playlists et leurs associations avec les morceaux sont conservées dans les tables `playlists` et `playlist_songs`.

Les fichiers audio et les pochettes sont enregistrés localement dans `musicverse_audio/`. SQLite conserve leurs noms de fichiers, pas leur contenu binaire. La base ne contient pas de paroles, d’humeur, de durée, d’année ni de compteurs ou dates d’écoute.

Les nouvelles bases démarrent sans morceaux préchargés. Une migration retire les chansons de démonstration historiques portant les IDs 104 à 123 et leurs associations aux playlists, tout en conservant les autres morceaux. Le fichier `musicverse/data/demo_songs.json` reste un ancien jeu de démonstration et n’est pas chargé dans la base.

## 4. Architecture

```text
musicverse/
├── app/
│   ├── __init__.py          # Création de l’application Flask et tableau de bord
│   ├── routes.py            # Routes de la bibliothèque, du lecteur et des playlists
│   ├── templates/           # Pages et composants HTML/Jinja
│   └── static/              # CSS, JavaScript et visuels
├── cli/
│   └── __main__.py          # Commandes pour l’agent, sorties JSON
├── core/
│   ├── database.py          # SQLite, initialisation et migrations
│   ├── models.py            # Modèles Song et Playlist
│   ├── repository.py        # Requêtes et opérations SQL
│   └── services.py          # Logique métier partagée par le web et la CLI
└── data/
    └── demo_songs.json      # Ancien jeu de démonstration, non chargé
```

Les routes Flask et la CLI appellent les services. Les services appliquent les règles métier et utilisent le repository pour lire ou modifier les données SQLite. Cette organisation évite de dupliquer la logique entre les deux interfaces.

## 5. Technologies

- Python et Flask pour l’application web.
- HTML, CSS et JavaScript pour les pages et le lecteur audio.
- SQLite pour les morceaux, les favoris et les playlists.
- `argparse` pour la CLI et `json` pour ses sorties.
- Mistral Vibe et un hook pour consigner les événements de développement.

## 6. Installation et lancement

Depuis la racine du dépôt, dans PowerShell :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app musicverse.app run --debug
```

L’application est accessible à l’adresse `http://127.0.0.1:5000/`.

## 7. Scénarios de vérification manuelle

Ces étapes permettent de vérifier le fonctionnement depuis l’interface et la CLI :

1. Ajouter un morceau avec un titre, un artiste et un genre, puis vérifier qu’il apparaît dans la bibliothèque.
2. Sélectionner un MP3 et lancer sa lecture avec le bouton « Écouter ».
3. Rechercher un morceau par une partie de son titre, de son artiste, de son album ou de son genre.
4. Marquer un morceau comme favori et afficher les favoris avec `python -m musicverse.cli list --favorites`.
5. Créer une playlist, y ajouter plusieurs morceaux, puis en retirer un.
6. Lancer les commandes de recherche, de création de playlist et de suggestions ; vérifier que la sortie est un JSON valide.
7. Vérifier que le hook enregistre les événements dans `events/` et que le dossier reste suivi par Git.

## 8. Tests automatisés

Le projet dispose d’une suite de 88 tests automatisés couvrant la base de données, les modèles, le repository, les services, l’authentification, les routes principales, la bibliothèque et les playlists. Les tests sont situés dans le dossier `tests/` et peuvent être exécutés via le script `run_tests.py`.

Pour les lancer :
```bash
python run_tests.py
python -m unittest discover tests -v
```

Les tests utilisent une base SQLite temporaire et isolée pour chaque classe, garantissant que la base de données réelle, les fichiers audio (`musicverse_audio/`) et le dossier `events/` ne sont pas modifiés. Parmi les comportements validés : l’accès refusé aux non-administrateurs pour les actions réservées, la redirection vers la bibliothèque si un morceau à modifier n’existe pas, et le retour d’une erreur si une playlist à supprimer n’existe pas.

## 9. Limites et améliorations possibles

MusicVerse lit les fichiers audio présents sur l’ordinateur de l’utilisateur. L’application ne se connecte pas à Spotify, Deezer ni à un autre service de streaming. Les suggestions reposent sur l’artiste, l’album et le genre. Il n’y a pas de statistiques d’écoute ni de recommandations par humeur.

Parmi les améliorations possibles : importer les métadonnées depuis les fichiers audio, faciliter les sauvegardes des MP3, exporter les playlists et améliorer la gestion des erreurs et des fichiers manquants.

## 9. Retour d’expérience sur Mistral Vibe

L’utilisation de Mistral Vibe m’a permis de travailler progressivement sur le projet, mais j’ai constaté que certaines tâches prenaient plus de temps que prévu, surtout lorsqu’une demande touchait plusieurs fichiers ou plusieurs fonctionnalités à la fois. Dans ces cas, il fallait expliquer le contexte et les liens entre les composants pour obtenir une modification cohérente.

J’ai appris à découper les demandes en étapes plus petites. Pour chaque étape, je précise l’objectif, le comportement attendu, les fichiers concernés et les contraintes à respecter. J’indique aussi ce qui doit rester compatible avec le reste du projet, puis je demande à Vibe de résumer les fichiers modifiés et la façon de vérifier le résultat. Cette méthode rend les échanges plus clairs et facilite la revue des changements avant de passer à la tâche suivante.

Le projet m’a également montré qu’il est utile de ne pas se limiter à la première réponse de l’agent : il faut relire les changements, les comparer au périmètre demandé et vérifier l’application manuellement. L’agent accélère certaines étapes, mais la formulation des demandes et le contrôle du résultat font partie du travail de développement.

