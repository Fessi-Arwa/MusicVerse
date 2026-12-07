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
import unittest

# Add the project root to the path so imports work
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Don't set MUSICVERSE_DB_PATH globally - each test class will set its own
# This ensures proper isolation between tests

if __name__ == "__main__":
    # Discover and run all tests
    loader = unittest.TestLoader()
    suite = loader.discover("tests", pattern="test_*.py")
    
    # Use a text runner with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)
