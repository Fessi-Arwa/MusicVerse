"""Import the versioned demo catalog without replacing existing user data.

Supports both SQLite and PostgreSQL databases.
"""

import json
import sys
from pathlib import Path

from musicverse.core.database import (
    REPO_ROOT, get_db_connection, init_db, exec_sql, DB_ENGINE, _table_exists
)


SEED_FILE = Path(REPO_ROOT) / "data" / "seed_songs.json"
AUDIO_DIR = Path(REPO_ROOT) / "musicverse_audio"


def load_seed_data():
    """Return validated seed rows and fail before touching the database on errors."""
    if not SEED_FILE.is_file():
        raise FileNotFoundError(f"Catalog data file not found: {SEED_FILE}")

    with SEED_FILE.open(encoding="utf-8") as seed_file:
        songs = json.load(seed_file)

    if not isinstance(songs, list):
        raise ValueError("The catalog JSON must contain a list of songs.")

    seen_ids = set()
    missing_audio = []
    for song in songs:
        if not isinstance(song, dict):
            raise ValueError("Each catalog entry must be a JSON object.")
        for field in ("id", "titre", "artiste", "genre", "audio_file"):
            if song.get(field) in (None, ""):
                raise ValueError(f"Catalog entry is missing required field: {field}")
        if not isinstance(song["id"], int) or song["id"] in seen_ids:
            raise ValueError(f"Invalid or duplicate song ID: {song['id']}")
        seen_ids.add(song["id"])

        filename = Path(song["audio_file"])
        if filename.name != song["audio_file"] or filename.suffix.lower() != ".mp3":
            raise ValueError(f"Audio reference must be a local MP3 filename: {song['audio_file']}")
        if not (AUDIO_DIR / filename).is_file():
            missing_audio.append(song["audio_file"])

    if missing_audio:
        raise FileNotFoundError(
            "Missing catalog audio files in musicverse_audio/: "
            + ", ".join(missing_audio)
        )
    return songs


def ensure_database_ready():
    """Initialize a fresh clone, but never run migrations against an existing DB.
    
    Supports both SQLite and PostgreSQL.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if not _table_exists(cursor, "songs"):
            raise RuntimeError(
                "An existing database has no songs table. Back it up and initialize it "
                "through the application before importing the catalog."
            )


def seed_songs(songs):
    """Insert missing catalog IDs; preserve existing songs and user data.
    
    Supports both SQLite and PostgreSQL via exec_sql.
    """
    inserted = 0
    skipped = 0
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for song in songs:
            exec_sql(cursor, "SELECT 1 FROM songs WHERE id = ?", (song["id"],))
            exists = cursor.fetchone()
            if exists:
                skipped += 1
                continue

            exec_sql(cursor, """
                INSERT INTO songs
                (id, titre, artiste, album, genre, audio_file, cover_file)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                song["id"], song["titre"], song["artiste"], song.get("album"),
                song["genre"], song["audio_file"], song.get("cover_file"),
            ))
            inserted += 1
    return inserted, skipped


def main():
    print("MusicVerse: importing the versioned demo catalog")
    try:
        songs = load_seed_data()
        ensure_database_ready()
        inserted, skipped = seed_songs(songs)
    except (OSError, ValueError, RuntimeError, Exception) as error:
        print(f"Import stopped safely: {error}", file=sys.stderr)
        return 1

    print(f"Catalog entries: {len(songs)}")
    print(f"Added: {inserted}; already present and preserved: {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
