"""Helpers for keeping database tests isolated from the developer database."""

import os


def bind_database(path):
    """Point the imported database module and environment at a test DB."""
    from musicverse.core import database

    previous_path = (database.DB_PATH, os.environ.get("MUSICVERSE_DB_PATH"))
    database.DB_PATH = os.path.abspath(path)
    os.environ["MUSICVERSE_DB_PATH"] = database.DB_PATH
    return previous_path


def restore_database(path):
    """Restore the database module path saved by :func:`bind_database`."""
    from musicverse.core import database

    previous_module_path, previous_environment_path = path
    database.DB_PATH = previous_module_path
    if previous_environment_path is None:
        os.environ.pop("MUSICVERSE_DB_PATH", None)
    else:
        os.environ["MUSICVERSE_DB_PATH"] = previous_environment_path
