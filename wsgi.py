"""WSGI entry point for MusicVerse.

Creates and serves the Flask application using Gunicorn.
"""
from musicverse.app import create_app

app = create_app()
