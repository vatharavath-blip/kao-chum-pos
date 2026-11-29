import os
import sys
import json
import urllib.request
import urllib.error
import subprocess
import tempfile
from PyQt5.QtCore import QThread, pyqtSignal
from restaurant_pos.version import APP_VERSION

# Default fallback values
GITHUB_REPO = "vatharavath-blip/-"
VERSION_JSON_URL = "https://raw.githubusercontent.com/vatharavath-blip/-/refs/heads/main/version.json"

# Try to load from update_config.json
if getattr(sys, 'frozen', False):
    config_path = os.path.join(os.path.dirname(sys.executable), "update_config.json")
    if not os.path.exists(config_path):
        config_path = os.path.join(sys._MEIPASS, "update_config.json")
else:
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "update_config.json")

try:
    with open(config_path, "r", encoding="utf-8") as f:
        _config = json.load(f)
        GITHUB_REPO = _config.get("github_repo", GITHUB_REPO)
        VERSION_JSON_URL = _config.get("version_json_url", VERSION_JSON_URL)
except Exception:
    pass

GITHUB_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

class DownloadThread(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, download_url, save_path, parent=None):
        super().__init__(parent)
        self.download_url = download_url
        self.save_path = save_path
        self._is_cancelled = False

    def run(self):
        try:
            req = urllib.request.Request(self.download_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response:
                total_size = int(response.info().get('Content-Length', -1))
                downloaded = 0
                block_size = 8192

                with open(self.save_path, 'wb') as file:
                    while True:
                        if self._is_cancelled:
                            self.error.emit("Download cancelled")
                            return

                        buffer = response.read(block_size)
                        if not buffer:
                            break

                        file.write(buffer)
                        downloaded += len(buffer)
                        if total_size > 0:
                            percent = int((downloaded / total_size) * 100)
                            self.progress.emit(percent)

            self.finished.emit(self.save_path)
        except Exception as e:
            self.error.emit(str(e))

    def cancel(self):
        self._is_cancelled = True


def create_update_batch_script(new_exe_path):
    """
    Creates a batch script to replace the old executable and restart the application.
    """
    current_exe = sys.executable
    if not getattr(sys, 'frozen', False):
        # We are not in a pyinstaller bundle, this is just for testing.
        # Replacing python.exe would be bad.
        print("Not running as frozen executable, skipping actual batch replacement.")
        return None

    # Get the directory of the current executable
    exe_dir = os.path.dirname(current_exe)
    exe_name = os.path.basename(current_exe)

    bat_path = os.path.join(tempfile.gettempdir(), "update_restaurant_pos.bat")

    bat_content = f"""@echo off
echo Updating Restaurant POS Application...
echo Please wait...
timeout /t 2 /nobreak > NUL

:: Kill the application if it's still running
taskkill /f /im "{exe_name}" 2> NUL
timeout /t 1 /nobreak > NUL

:: Replace the old executable with the new one
copy /y "{new_exe_path}" "{current_exe}"

:: Start the new executable
start "" "{current_exe}"

:: Delete the downloaded temp file
del "{new_exe_path}"

:: Delete this batch script
del "%~f0"
"""
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write(bat_content)

    return bat_path
