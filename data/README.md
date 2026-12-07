# MusicVerse demo catalog

`seed_songs.json` is the versioned source for the demo catalog. The MP3 files
referenced by it belong in `musicverse_audio/` at the repository root. SQLite
stores only each file's relative filename; it does not store audio bytes.

## Initialize a fresh clone

From the repository root, run:

```powershell
.\.venv\Scripts\python.exe -m musicverse.cli.seed_catalog
```

The command creates the database schema only when `musicverse.db` does not yet
exist. It inserts catalog entries whose IDs are missing and leaves existing
songs, accounts, favorites, and playlists untouched. If an MP3 referenced by
the JSON is missing, it stops before importing any songs.

Then start the web application:

```powershell
.\.venv\Scripts\python.exe -m flask --app musicverse.app run --debug
```

Open `http://127.0.0.1:5000/` in a browser.

## Share catalog additions with the group

Add the JSON entry and its matching audio file to Git, then commit and push
both. For the current catalog, the referenced files are IDs 124, 125, 126,
127, 129, 130, 131, and 132. Stage only those referenced MP3 files; the audio
folder also contains older files that have no entry in this seed catalog.

When a teammate pulls the changes, they run the seed command above to add new
catalog entries to their local database. The script does not delete or replace
their existing data. Since this project does not use a shared database, a new
catalog addition reaches each teammate through Git and the seed command.

Only commit audio files that the group is allowed to share. Do not commit the
SQLite database, passwords, or local environment files. Keep `events/` tracked
as required by the project instructions.
