# MusicVerse

MusicVerse est une application locale pour organiser une bibliotheque musicale, gerer des favoris et des playlists, et ecouter les fichiers audio que l'utilisateur ajoute.

## Fonctionnalites

- Bibliotheque de demonstrations avec titre, artiste et album.
- Ajout, modification, recherche et suppression de morceaux.
- Association facultative d'un fichier MP3 depuis le formulaire d'ajout.
- Stockage local des fichiers audio et pochettes dans `musicverse_audio/` ; SQLite garde uniquement leur nom.
- Favoris et playlists creees manuellement, avec ajout et retrait de morceaux.
- Lecteur audio web pour les fichiers locaux.
- CLI avec sorties JSON, utilisable par un agent.

Les morceaux de demonstration ne contiennent pas de fichiers audio. Pour les ecouter, ajoute un MP3 dont tu disposes.

## Donnees conservees

La table `songs` conserve l'identifiant, le titre, l'artiste, l'album, le statut favori et les references vers le fichier audio, la pochette et les paroles. Elle ne conserve pas le genre, l'humeur, la duree, l'annee ni les compteurs ou dates d'ecoute. La migration de la base existante retire ces anciennes colonnes tout en gardant les morceaux, les favoris, les playlists et les references aux medias locaux.

## Installation et lancement

Depuis la racine du depot, dans PowerShell :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app musicverse.app run --debug
```

Puis ouvre `http://127.0.0.1:5000/`.

## CLI

Lancer les commandes depuis la racine du depot :

```powershell
.\.venv\Scripts\python.exe -m musicverse.cli search --query "BTS"
.\.venv\Scripts\python.exe -m musicverse.cli create-playlist --name "Mes favoris du soir"
.\.venv\Scripts\python.exe -m musicverse.cli similar --song-id 123 --limit 3
.\.venv\Scripts\python.exe -m musicverse.cli list --favorites
```

La recherche porte sur le titre, l'artiste et l'album. Les suggestions cherchent des morceaux du meme artiste ou du meme album.

## Configuration Vibe

Le hook du depot enregistre les evenements de developpement dans `events/`. Conserver ce dossier et ne pas l'ajouter a `.gitignore`.
