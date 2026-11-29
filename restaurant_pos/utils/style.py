from PyQt5.QtGui import QIcon, QPixmap, QPainter, QFont, QFontDatabase
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtCore import QByteArray, QSize, Qt, QCoreApplication

# Preferred UI fonts with full Latin + Khmer Unicode coverage (ordered by crispness & metrics compatibility)
KHMER_FONT_PRIORITY = (
    "Kantumruy Pro",
    "Leelawadee UI",
    "Khmer UI",
    "Noto Sans Khmer",
    "Khmer OS Siemreap",
    "Khmer OS",
    "Segoe UI",
)

KHMER_FONT_FAMILY_CSS = "'Leelawadee UI', 'Khmer UI', 'Kantumruy Pro', 'Noto Sans Khmer', 'Khmer OS Siemreap', 'Segoe UI', sans-serif"

_cached_khmer_font_family = None

def get_khmer_font_family():
    """Returns the best available Khmer-compatible UI font family installed on the system."""
    global _cached_khmer_font_family
    if _cached_khmer_font_family:
        return _cached_khmer_font_family

    if QCoreApplication.instance() is None:
        return "Leelawadee UI"

    available = set(QFontDatabase().families())
    for fam in KHMER_FONT_PRIORITY:
        if fam in available:
            _cached_khmer_font_family = fam
            return fam

    _cached_khmer_font_family = "Leelawadee UI"
    return _cached_khmer_font_family

def get_khmer_font(point_size=10, weight=QFont.Normal):
    """Creates a QFont configured with the system's best Khmer-capable UI font."""
    font = QFont(get_khmer_font_family(), point_size, weight)
    return font

def get_font_family_css():
    """Builds a QSS/CSS font-family fallback list starting with the detected Khmer UI font."""
    primary = get_khmer_font_family()
    ordered = [primary] + [f for f in KHMER_FONT_PRIORITY if f != primary]
    return ", ".join(f"'{f}'" for f in ordered) + ", sans-serif"

# Color Palette Constants
PRIMARY_COLOR = "#FF7A00"      # Modern Orange
PRIMARY_HOVER = "#E06B00"
PRIMARY_LIGHT = "#FFE8D6"

SUCCESS_COLOR = "#28C76F"      # Vibrant Green
SUCCESS_HOVER = "#20A058"
SUCCESS_LIGHT = "#DDF6E8"

DANGER_COLOR = "#FF3B30"       # Premium Red
DANGER_HOVER = "#D32F2F"
DANGER_LIGHT = "#FFEBEA"

WARNING_COLOR = "#FF9F43"      # Amber Orange
WARNING_HOVER = "#E08B3A"

# Light Theme Variables
BG_LIGHT_MAIN = "#F8F9FA"
BG_LIGHT_CARD = "#FFFFFF"
BG_LIGHT_SIDEBAR = "#FFFFFF"
TEXT_LIGHT_MAIN = "#1E293B"
TEXT_LIGHT_MUTED = "#64748B"
BORDER_LIGHT = "#E2E8F0"
HOVER_LIGHT = "#F1F5F9"

# Dark Theme Variables
BG_DARK_MAIN = "#0F172A"       # Slate 900
BG_DARK_CARD = "#1E293B"       # Slate 800
BG_DARK_SIDEBAR = "#1E293B"
TEXT_DARK_MAIN = "#FFFFFF"     # Pure White (Primary)
TEXT_DARK_MUTED = "#E5E7EB"    # Light Gray (Secondary)
TEXT_DARK_HELPER = "#B8C0CC"   # Muted Gray (Helper)
BORDER_DARK = "#334155"        # Slate 700
HOVER_DARK = "#475569"         # Slate 600 (Brighter hover)

# Raw SVG Icons (Self-Contained Vector Icons)
SVG_ICONS = {
    "dashboard": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>""",
    "pos": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/></svg>""",
    "menu": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>""",
    "report": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>""",
    "users": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>""",
    "settings": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>""",
    "search": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>""",
    "plus": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>""",
    "minus": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/></svg>""",
    "trash": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>""",
    "edit": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 1 1 3 3L12 15l-4 1 1-4z"/></svg>""",
    "check": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>""",
    "sun": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>""",
    "moon": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>""",
    "print": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>""",
    "export": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>""",
    "lock": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>""",
    "logout": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1-2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>""",
    "backup": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21.2 15c.1-.4.2-.8.2-1.3a5.5 5.5 0 0 0-9.8-3.1 5.5 5.5 0 0 0-10 2.4A4.5 4.5 0 0 0 6 22h14a4 4 0 0 0 1.2-7z"/><path d="M12 12v6"/><polyline points="9 15 12 12 15 15"/></svg>""",
    "refresh": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>""",
    "download": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>""",
    "send": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>""",
    "mic": """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>"""
}

def get_svg_icon(name, color="#64748B", size=24):
    """Parses raw SVG XML string, colors it, and returns QIcon."""
    svg_content = SVG_ICONS.get(name)
    if not svg_content:
        return QIcon()
    
    # Ingest custom stroke color
    colored_svg = svg_content.replace('currentColor', color)
    
    renderer = QSvgRenderer(QByteArray(colored_svg.encode('utf-8')))
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(Qt.transparent)
    
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    
    return QIcon(pixmap)

# Premium QSS Stylesheets
def get_stylesheet(theme="dark"):
    is_dark = (theme == "dark")
    
    # CSS Var maps
    BG_MAIN = BG_DARK_MAIN if is_dark else BG_LIGHT_MAIN
    BG_CARD = BG_DARK_CARD if is_dark else BG_LIGHT_CARD
    BG_SIDEBAR = BG_DARK_SIDEBAR if is_dark else BG_LIGHT_SIDEBAR
    TEXT_MAIN = TEXT_DARK_MAIN if is_dark else TEXT_LIGHT_MAIN
    TEXT_MUTED = TEXT_DARK_MUTED if is_dark else TEXT_LIGHT_MUTED
    BORDER = BORDER_DARK if is_dark else BORDER_LIGHT
    HOVER = HOVER_DARK if is_dark else HOVER_LIGHT
    FONT_FAMILY = get_font_family_css()
    
    return f"""
    /* General styles */
    QWidget {{
        font-family: {FONT_FAMILY};
        font-size: 14px;
        font-weight: 500;
        color: {TEXT_MAIN};
        background-color: transparent;
    }}

    QToolTip {{
        font-family: {FONT_FAMILY};
        font-size: 13px;
        background-color: {BG_CARD};
        color: {TEXT_MAIN};
        border: 1px solid {BORDER};
        padding: 4px 8px;
    }}
    
    QMainWindow {{
        background-color: {BG_MAIN};
    }}
    
    /* Layout frames */
    QFrame#SidebarPane {{
        background-color: {BG_SIDEBAR};
        border-right: 1px solid {BORDER};
    }}
    
    QFrame#ContentPane {{
        background-color: {BG_MAIN};
    }}
    
    /* Statistical Card Panels */
    QFrame#MetricCard {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    
    /* Food Catalog Card */
    QFrame#FoodCardFrame {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 14px;
    }}
    QFrame#FoodCardFrame:hover {{
        border: 1.5px solid {PRIMARY_COLOR};
    }}
    
    /* Top User Profile Header */
    QFrame#HeaderBar {{
        background-color: {BG_CARD};
        border-bottom: 1px solid {BORDER};
    }}
    
    /* Inputs */
    QLineEdit {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 8px 12px;
        color: {TEXT_MAIN};
    }}
    QLineEdit:focus {{
        border: 1.5px solid {PRIMARY_COLOR};
    }}
    
    QTextEdit {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 8px;
        color: {TEXT_MAIN};
    }}
    QTextEdit:focus {{
        border: 1.5px solid {PRIMARY_COLOR};
    }}
    
    QComboBox {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 8px 12px;
        color: {TEXT_MAIN};
    }}
    QComboBox:focus {{
        border: 1.5px solid {PRIMARY_COLOR};
    }}
    QComboBox::drop-down {{
        border: none;
        padding-right: 10px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        selection-background-color: {PRIMARY_COLOR};
        selection-color: white;
    }}
    
    QSpinBox, QDoubleSpinBox {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 6px;
        padding: 6px;
        color: {TEXT_MAIN};
    }}
    QSpinBox:focus, QDoubleSpinBox:focus {{
        border: 1.5px solid {PRIMARY_COLOR};
    }}
    
    /* Buttons */
    QPushButton {{
        border-radius: 10px;
        padding: 8px 14px;
        font-weight: 600;
        font-size: 14px;
        background-color: {HOVER};
        border: 1px solid {BORDER};
        color: {TEXT_MAIN};
    }}
    QPushButton:hover {{
        background-color: {BORDER};
    }}
    QPushButton:pressed {{
        background-color: {HOVER};
    }}
    
    /* Primary buttons */
    QPushButton#PrimaryButton {{
        background-color: {PRIMARY_COLOR};
        border: none;
        color: #FFFFFF;
        font-weight: bold;
        font-size: 14px;
        padding: 8px 14px;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {PRIMARY_HOVER};
    }}
    QPushButton#PrimaryButton:pressed {{
        background-color: {PRIMARY_COLOR};
    }}
    
    /* Success buttons */
    QPushButton#SuccessButton {{
        background-color: {SUCCESS_COLOR};
        border: none;
        color: #FFFFFF;
        font-weight: bold;
        font-size: 14px;
        padding: 8px 14px;
    }}
    QPushButton#SuccessButton:hover {{
        background-color: {SUCCESS_HOVER};
    }}
    
    /* Danger buttons */
    QPushButton#DangerButton {{
        background-color: {DANGER_COLOR};
        border: none;
        color: #FFFFFF;
        font-weight: bold;
        font-size: 14px;
        padding: 8px 14px;
    }}
    QPushButton#DangerButton:hover {{
        background-color: {DANGER_HOVER};
    }}
    
    /* Tab Buttons (Inactive Tables) */
    QPushButton#TabButton {{
        border: 1px solid {BORDER};
        background-color: {BG_CARD};
        color: {TEXT_MUTED};
        padding: 12px 16px;
        text-align: left;
        border-radius: 10px;
        font-size: 14px;
        font-weight: 600;
    }}
    QPushButton#TabButton:hover {{
        background-color: {HOVER};
        color: {TEXT_MAIN};
        border-color: {TEXT_MUTED};
    }}
    QPushButton#TabButton[active="true"] {{
        background-color: {PRIMARY_LIGHT if not is_dark else "#3F2612"};
        color: {PRIMARY_COLOR};
        font-weight: bold;
        border: 1.5px solid {PRIMARY_COLOR};
    }}
    
    /* Horizontal Category Selection Pills */
    QPushButton#CategoryPill {{
        background-color: {BG_CARD};
        border: 1.5px solid {BORDER};
        border-radius: 16px;
        padding: 8px 16px;
        font-size: 14px;
        font-weight: 600;
        color: {TEXT_MUTED};
    }}
    QPushButton#CategoryPill:hover {{
        background-color: {HOVER};
        color: {TEXT_MAIN};
        border-color: {TEXT_MUTED};
    }}
    QPushButton#CategoryPill[active="true"] {{
        background-color: {PRIMARY_COLOR};
        color: #FFFFFF;
        border: 1.5px solid {PRIMARY_COLOR};
        font-weight: bold;
    }}

    /* Table Widget Custom styling */
    QTableWidget {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        gridline-color: {BORDER};
        border-radius: 10px;
        outline: none;
        font-size: 14px;
    }}
    QTableWidget::item {{
        padding: 6px 8px;
        border-bottom: 1px solid {BORDER};
        color: {TEXT_MAIN};
    }}
    QTableWidget::item:selected {{
        background-color: {PRIMARY_LIGHT if not is_dark else "#3F2612"};
        color: {PRIMARY_COLOR};
        font-weight: bold;
    }}
    QHeaderView::section {{
        background-color: {BG_CARD};
        color: {TEXT_MAIN};
        padding: 10px 8px;
        border: none;
        border-bottom: 2px solid {BORDER};
        font-weight: 700;
        font-size: 13px;
    }}
    QScrollBar:vertical {{
        border: none;
        background: transparent;
        width: 8px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {BORDER};
        border-radius: 4px;
        min-height: 20px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {PRIMARY_COLOR};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    
    QScrollBar:horizontal {{
        border: none;
        background: transparent;
        height: 8px;
        margin: 0px;
    }}
    QScrollBar::handle:horizontal {{
        background: {BORDER};
        border-radius: 4px;
        min-width: 20px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {PRIMARY_COLOR};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}

    /* Scroll Area viewport */
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollArea QWidget {{
        background: transparent;
    }}

    /* Labels */
    QLabel#TitleLabel {{
        font-size: 22px;
        font-weight: 700;
        color: {TEXT_MAIN};
    }}
    QLabel#SubtitleLabel {{
        font-size: 15px;
        color: {TEXT_MUTED};
    }}
    QLabel#HeaderLabel {{
        font-size: 18px;
        font-weight: 700;
        color: {TEXT_MAIN};
    }}
    QLabel#ValueLabel {{
        font-size: 24px;
        font-weight: 700;
        color: {PRIMARY_COLOR};
    }}
    QLabel#HelperText {{
        font-size: 13px;
        color: {TEXT_DARK_HELPER if is_dark else "#94A3B8"};
    }}
    
    /* Login Form container */
    QFrame#LoginForm {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 16px;
    }}
    """
