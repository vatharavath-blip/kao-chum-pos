import sys
import os

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Adjust path to enable absolute imports from parent directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QCoreApplication
from PyQt5.QtGui import QIcon
from restaurant_pos.database.connection import DatabaseManager
from restaurant_pos.views.login_view import LoginView
from restaurant_pos.views.main_window import MainWindow
from restaurant_pos.models.setting import Setting
from restaurant_pos.utils.style import get_khmer_font

class POSApplication:
    def __init__(self):
        QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
        self.app = QApplication(sys.argv)
        self.app.setStyle("Fusion") # standard clean platform style
        self.app.setFont(get_khmer_font(10))
        
        # 0. Set Window Icon
        if getattr(sys, 'frozen', False):
            icon_path = os.path.join(sys._MEIPASS, "icon.ico")
        else:
            icon_path = os.path.abspath(os.path.join(BASE_DIR, "..", "icon.ico"))
        if os.path.exists(icon_path):
            self.app.setWindowIcon(QIcon(icon_path))
        
        # 1. Initialize SQLite Database
        db_dir = os.path.abspath(os.path.join(BASE_DIR, "database"))
        DatabaseManager.initialize(db_dir)

        # 2. Boot Login View
        self.login_window = LoginView()
        sys_name = Setting.get("restaurant_name", "system POS")
        self.login_window.setWindowTitle(f"{sys_name} - Login")
        self.login_window.setMinimumSize(780, 520)
        self.login_window.login_success.connect(self.on_login_success)
        
        self.main_window = None

    def run(self):

        self.login_window.show()
        
        ret = self.app.exec_()
        sys.exit(ret)

    def on_login_success(self, authenticated_user):
        # Initialize and exhibit MainWindow
        self.main_window = MainWindow(
            current_user=authenticated_user,
            on_logout_callback=self.on_logout,
        )
        self.main_window.showMaximized()
        
        # Hide login viewport
        self.login_window.hide()

    def on_logout(self):
        # Clear fields and show login again
        self.login_window.clear_inputs()
        self.login_window.show()
        
        # Close main shell window
        if self.main_window:
            self.main_window.close()
            self.main_window = None

def main():
    # Configure stdout/stderr encoding to handle Unicode characters (like Khmer script in file paths) on Windows consoles
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            try:
                stream.reconfigure(encoding='utf-8', errors='backslashreplace')
            except Exception:
                pass

    # Set Windows execution properties if on Windows
    if os.name == 'nt':
        # Enable sharp fonts scaling on standard HighDPI displays
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
        os.environ["QT_SCALE_FACTOR_ROUNDING_POLICY"] = "PassThrough"
        
    app = POSApplication()
    app.run()

if __name__ == "__main__":
    main()
