#!/usr/bin/env python3
"""Entry point to run all MusicVerse tests.

This script discovers and runs all tests in the tests/ directory using unittest.
It ensures a clean, isolated test environment with a temporary database.

Usage:
    python run_tests.py
    python -m unittest discover tests
"""

import os
import sys
import tempfile
import unittest

# Add the project root to the path so imports work
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

if __name__ == "__main__":
    # Pin a suite-level safety database before unittest imports any test modules.
    # Individual fixtures can bind their own databases, but a broken fixture must
    # never fall through to the real musicverse.db file.
    previous_db_path = os.environ.get("MUSICVERSE_DB_PATH")
    previous_secret = os.environ.get("MUSICVERSE_SECRET_KEY")
    with tempfile.TemporaryDirectory(prefix="musicverse-tests-") as temp_dir:
        os.environ["MUSICVERSE_DB_PATH"] = os.path.join(temp_dir, "suite.db")
        os.environ["MUSICVERSE_SECRET_KEY"] = "musicverse-test-only-secret"
        try:
            loader = unittest.TestLoader()
            suite = loader.discover("tests", pattern="test_*.py")
            runner = unittest.TextTestRunner(verbosity=2)
            result = runner.run(suite)
        finally:
            if previous_db_path is None:
                os.environ.pop("MUSICVERSE_DB_PATH", None)
            else:
                os.environ["MUSICVERSE_DB_PATH"] = previous_db_path
            if previous_secret is None:
                os.environ.pop("MUSICVERSE_SECRET_KEY", None)
            else:
                os.environ["MUSICVERSE_SECRET_KEY"] = previous_secret

    sys.exit(0 if result.wasSuccessful() else 1)
