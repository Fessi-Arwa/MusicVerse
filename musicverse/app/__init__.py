from pathlib import Path
import os
import secrets

from flask import Flask, render_template
from flask_login import LoginManager, UserMixin, login_required
from .routes import library_bp, playlists_bp
from .routes_auth import auth_bp
from musicverse.core.database import init_db
from musicverse.core.services import get_all_songs_service
from musicverse.core.repository import get_all_users, get_user_by_id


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
        all_songs = get_all_songs_service()
        # Select tracks from any admin account; account IDs are database-specific.
        admin_ids = {user.id for user in get_all_users() if user.is_admin}
        admin_songs = [song for song in all_songs if song.created_by in admin_ids]
        admin_songs.sort(key=lambda s: s.id, reverse=True)
        recent_admin_songs = admin_songs[:10]  # 10 derniers morceaux de l'admin

        # Tous les genres uniques (en minuscule pour éviter les doublons)
        all_genres = set()
        for song in all_songs:
            if song.genre:
                all_genres.add(song.genre.strip().lower())
        genres = sorted(list(all_genres))

        # Chansons groupées par genre
        songs_by_genre = {}
        for genre in genres:
            genre_songs = [song for song in all_songs if song.genre and song.genre.strip().lower() == genre]
            genre_songs.sort(key=lambda s: s.id, reverse=True)  # Plus récentes en premier
            songs_by_genre[genre] = genre_songs

        hero_image = Path(__file__).parent / "static" / "images" / "hero-girl-headphones.png"

        return render_template(
            "dashboard.html",
            recent_admin_songs=recent_admin_songs,
            genres=genres,
            songs_by_genre=songs_by_genre,
            hero_image_available=hero_image.is_file(),
        )
    
    return app
