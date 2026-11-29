"""Standalone launcher for the Staff Tablet & Manager System web server."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from restaurant_pos.web.server import main

if __name__ == "__main__":
    main()
