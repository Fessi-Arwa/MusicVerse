from pathlib import Path

from flask import Flask, render_template
from .routes import library_bp, playlists_bp
from musicverse.core.database import init_db
from musicverse.core.services import (
    get_all_songs_service,
    get_all_playlists_service,
    get_playlist_songs,
    get_favorites,
    get_statistics,
    get_unique_moods_service,
)


def create_app():
    """Factory function to create and configure the Flask app."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024
    app.config["SECRET_KEY"] = "musicverse-secret-key-2024"
    
    # Initialize the database
    init_db()
    
    # Register blueprints
    app.register_blueprint(library_bp)
    app.register_blueprint(playlists_bp)

    @app.route("/")
    def home():
        """Display the MusicVerse dashboard."""
        songs = get_all_songs_service()
        playlists = get_all_playlists_service()

        playlists_with_data = []
        for playlist in playlists:
            playlist_songs = get_playlist_songs(playlist.id)
            playlists_with_data.append({
                "id": playlist.id,
                "nom": playlist.nom,
                "song_count": len(playlist_songs),
                "songs": playlist_songs[:4],
            })

        recent_songs = sorted(songs, key=lambda song: song.ecoutes, reverse=True)[:8]
        featured_song = next((song for song in recent_songs if song.audio_file), None)
        total_listens = sum(song.ecoutes for song in songs)
        hero_image = Path(__file__).parent / "static" / "images" / "hero-girl-headphones.png"

        return render_template(
            "dashboard.html",
            songs=songs,
            playlists=playlists_with_data,
            recent_songs=recent_songs,
            featured_song=featured_song,
            favorites=get_favorites(),
            moods=get_unique_moods_service(),
            statistics=get_statistics(),
            total_listens=total_listens,
            hero_image_available=hero_image.is_file(),
        )
    
    return app
