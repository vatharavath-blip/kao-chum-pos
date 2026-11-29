"""Standalone launcher for the Staff Tablet & Manager System web server."""
import os
import sys

# When run as: python restaurant_pos/run_web_server.py
# __file__ is  <project_root>/restaurant_pos/run_web_server.py
# We need <project_root> on sys.path so "restaurant_pos.web.server" resolves.
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from restaurant_pos.web.server import main  # noqa: E402

if __name__ == "__main__":
    main()
