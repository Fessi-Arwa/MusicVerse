from pathlib import Path
import os
import secrets

from flask import Flask, render_template
from flask_login import LoginManager, UserMixin, login_required
from .routes import library_bp, playlists_bp
from .routes_auth import auth_bp
from musicverse.core.database import init_db
from musicverse.core.services import get_all_songs_service, get_all_playlists_service, get_playlist_songs, get_favorites
from musicverse.core.repository import get_user_by_id


# Flask-Login User class wrapper
class FlaskLoginUser(UserMixin):
    def __init__(self, user_data):
        self.id = user_data["id"]
        self.username = user_data["username"]
        self.is_admin = bool(user_data.get("is_admin", False))


def create_app():
    """Factory function to create and configure the Flask app."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024
    # Configure MUSICVERSE_SECRET_KEY for stable sessions across restarts.
    # A random process-local key keeps local development usable without storing
    # a reusable secret in the repository.
    app.config["SECRET_KEY"] = os.environ.get("MUSICVERSE_SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    
    # Initialize Flask-Login
    login_manager = LoginManager(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'
    
    @login_manager.user_loader
    def load_user(user_id):
        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            return None
        user = get_user_by_id(user_id)
        if user:
            return FlaskLoginUser({
                "id": user.id,
                "username": user.username,
                "is_admin": user.is_admin
            })
        return None
    
    # Initialize the database
    init_db()
    
    # Register blueprints
    app.register_blueprint(library_bp)
    app.register_blueprint(playlists_bp)
    app.register_blueprint(auth_bp)

    @app.route("/")
    @login_required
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

        recent_songs = songs[:8]
        featured_song = next((song for song in songs if song.audio_file), None)
        hero_image = Path(__file__).parent / "static" / "images" / "hero-girl-headphones.png"

        return render_template(
            "dashboard.html",
            songs=songs,
            playlists=playlists_with_data,
            recent_songs=recent_songs,
            featured_song=featured_song,
            favorites=get_favorites(),
            hero_image_available=hero_image.is_file(),
        )
    
    return app
