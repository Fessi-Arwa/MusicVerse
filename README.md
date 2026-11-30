# MusicVerse

MusicVerse est une application locale pour organiser une bibliotheque musicale, gerer des favoris et des playlists, et ecouter les fichiers audio que l'utilisateur ajoute.

## Fonctionnalites

- Bibliotheque personnelle avec titre, artiste, album et genre musical ; elle ne se remplit qu'avec les morceaux ajoutes par l'utilisateur.
- Ajout, modification, recherche et suppression de morceaux.
- Association facultative d'un fichier MP3 depuis le formulaire d'ajout.
- Stockage local des fichiers audio et pochettes dans `musicverse_audio/` ; SQLite garde uniquement leur nom.
- Favoris et playlists creees manuellement, avec ajout et retrait de morceaux.
- Lecteur audio web pour les fichiers locaux.
- CLI avec sorties JSON, utilisable par un agent.

La base ne precharge pas de morceaux de demonstration. Pour ecouter de la musique, ajoute un MP3 dont tu disposes.

## Donnees conservees

La table `songs` ne contient que les morceaux ajoutes par l'utilisateur. Elle conserve l'identifiant, le titre, l'artiste, l'album, le genre, le statut favori et les references vers les fichiers audio et les pochettes. Elle ne conserve pas les paroles, l'humeur, la duree, l'annee ni les compteurs ou dates d'ecoute. Les migrations ajoutent le champ genre et retirent les anciennes paroles et chansons de demonstration (IDs 104 a 123), tout en conservant les autres morceaux.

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

La recherche porte sur le titre, l'artiste, l'album et le genre. Les suggestions cherchent des morceaux du meme artiste, du meme album ou du meme genre.

## Configuration Vibe

Le hook du depot enregistre les evenements de developpement dans `events/`. Conserver ce dossier et ne pas l'ajouter a `.gitignore`.
