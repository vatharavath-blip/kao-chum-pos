import os
import sys

# Add the root directory to sys.path so we can import from restaurant_pos
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from restaurant_pos.kitchen.ui.main_window import KDSMainWindow
from restaurant_pos.utils.style import get_khmer_font

def main():
    # Configure stdout/stderr encoding
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            try:
                stream.reconfigure(encoding='utf-8', errors='backslashreplace')
            except Exception:
                pass

    if os.name == 'nt':
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
        os.environ["QT_SCALE_FACTOR_ROUNDING_POLICY"] = "PassThrough"

    app = QApplication(sys.argv)
    app.setFont(get_khmer_font(10))
    
    # KDS Application doesn't require login as per requirements
    window = KDSMainWindow()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
