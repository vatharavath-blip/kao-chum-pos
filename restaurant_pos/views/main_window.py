from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame, QPushButton, QStackedWidget, QLabel, QMessageBox
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon
from restaurant_pos.models.setting import Setting
from restaurant_pos.utils.style import get_stylesheet, get_svg_icon, PRIMARY_COLOR
from restaurant_pos.views.dashboard_view import DashboardView
from restaurant_pos.views.order_view import OrderView
from restaurant_pos.views.menu_view import MenuView
from restaurant_pos.views.report_view import ReportView
from restaurant_pos.views.user_view import UserView
from restaurant_pos.views.setting_view import SettingView
from restaurant_pos.views.inventory_view import InventoryView

class MainWindow(QMainWindow):
    def __init__(self, current_user, on_logout_callback, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.on_logout_callback = on_logout_callback
        
        # Load theme setting
        self.current_theme = Setting.get("theme", "dark")
        self.sys_name = Setting.get("restaurant_name", "system POS")

        self.setWindowTitle(f"{self.sys_name} - Restaurant Management System (POS)")
        self.setMinimumSize(1150, 720)
        self.setup_ui()
        self.apply_theme(self.current_theme)

    def setup_ui(self):
        # Central widget
        central = QWidget(self)
        self.setCentralWidget(central)
        
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==========================================
        # 1. SIDEBAR Navigation Panel
        # ==========================================
        self.sidebar = QFrame(central)
        self.sidebar.setObjectName("SidebarPane")
        self.sidebar.setFixedWidth(275)
        
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(15, 20, 15, 20)
        sidebar_layout.setSpacing(8)

        # Brand / Logo Header
        brand_layout = QHBoxLayout()
        logo_lbl = QLabel(self.sidebar)
        logo_lbl.setPixmap(get_svg_icon("pos", PRIMARY_COLOR, 28).pixmap(28, 28))
        
        brand_lbl = QLabel(self.sys_name, self.sidebar)
        brand_lbl.setStyleSheet("font-size: 16px; font-weight: bold;")
        
        brand_layout.addWidget(logo_lbl)
        brand_layout.addWidget(brand_lbl, 1)
        sidebar_layout.addLayout(brand_layout)
        sidebar_layout.addWidget(QFrame(self.sidebar)) # Space separator

        # Navigation buttons container
        self.nav_buttons = []
        self.tabs_map = [] # List of tuples: (button_widget, stacked_page_index)

        # Add Nav items based on role permissions
        role = self.current_user.role

        # Dashboard Tab (Admin & Manager only)
        if role in ('admin', 'manager'):
            self.dash_btn = QPushButton("  ទំព័រដើម (Dashboard)", self.sidebar)
            self.dash_btn.setObjectName("TabButton")
            self.dash_btn.setIcon(get_svg_icon("dashboard", PRIMARY_COLOR, 18))
            self.dash_btn.clicked.connect(lambda: self.switch_tab(self.dash_btn, 0))
            sidebar_layout.addWidget(self.dash_btn)
            self.nav_buttons.append(self.dash_btn)
            self.tabs_map.append((self.dash_btn, "dashboard"))

        # Order POS Tab (All users)
        self.order_btn = QPushButton("  លក់ទំនិញ (POS Checkout)", self.sidebar)
        self.order_btn.setObjectName("TabButton")
        self.order_btn.setIcon(get_svg_icon("pos", PRIMARY_COLOR, 18))
        self.order_btn.clicked.connect(lambda: self.switch_tab(self.order_btn, 1))
        sidebar_layout.addWidget(self.order_btn)
        self.nav_buttons.append(self.order_btn)
        self.tabs_map.append((self.order_btn, "order"))

        # Menu CRUD Tab (Admin & Manager only)
        if role in ('admin', 'manager'):
            self.menu_btn = QPushButton("  មុខម្ហូប (Menu Manage)", self.sidebar)
            self.menu_btn.setObjectName("TabButton")
            self.menu_btn.setIcon(get_svg_icon("menu", PRIMARY_COLOR, 18))
            self.menu_btn.clicked.connect(lambda: self.switch_tab(self.menu_btn, 2))
            sidebar_layout.addWidget(self.menu_btn)
            self.nav_buttons.append(self.menu_btn)
            self.tabs_map.append((self.menu_btn, "menu"))

            self.inventory_btn = QPushButton("  គ្រប់គ្រងស្តុក (Inventory)", self.sidebar)
            self.inventory_btn.setObjectName("TabButton")
            self.inventory_btn.setIcon(get_svg_icon("menu", PRIMARY_COLOR, 18))
            self.inventory_btn.clicked.connect(lambda: self.switch_tab(self.inventory_btn, 6))
            sidebar_layout.addWidget(self.inventory_btn)
            self.nav_buttons.append(self.inventory_btn)
            self.tabs_map.append((self.inventory_btn, "inventory"))


        # Reports Tab (Admin & Manager only)
        if role in ('admin', 'manager'):
            self.report_btn = QPushButton("  របាយការណ៍ (Reports)", self.sidebar)
            self.report_btn.setObjectName("TabButton")
            self.report_btn.setIcon(get_svg_icon("report", PRIMARY_COLOR, 18))
            self.report_btn.clicked.connect(lambda: self.switch_tab(self.report_btn, 3))
            sidebar_layout.addWidget(self.report_btn)
            self.nav_buttons.append(self.report_btn)
            self.tabs_map.append((self.report_btn, "report"))

        # User Management Tab (Admin only)
        if role == 'admin':
            self.user_btn = QPushButton("  បុគ្គលិក (Staff Users)", self.sidebar)
            self.user_btn.setObjectName("TabButton")
            self.user_btn.setIcon(get_svg_icon("users", PRIMARY_COLOR, 18))
            self.user_btn.clicked.connect(lambda: self.switch_tab(self.user_btn, 4))
            sidebar_layout.addWidget(self.user_btn)
            self.nav_buttons.append(self.user_btn)
            self.tabs_map.append((self.user_btn, "users"))

        # Settings Tab (Admin only)
        if role == 'admin':
            self.setting_btn = QPushButton("  ការកំណត់ (Settings)", self.sidebar)
            self.setting_btn.setObjectName("TabButton")
            self.setting_btn.setIcon(get_svg_icon("settings", PRIMARY_COLOR, 18))
            self.setting_btn.clicked.connect(lambda: self.switch_tab(self.setting_btn, 5))
            sidebar_layout.addWidget(self.setting_btn)
            self.nav_buttons.append(self.setting_btn)
            self.tabs_map.append((self.setting_btn, "settings"))

        sidebar_layout.addStretch()

        # AI Help Card (GEMINI AI BRAIN style)
        self.ai_card = QFrame(self.sidebar)
        self.ai_card.setObjectName("AICard")
        self.ai_card.setStyleSheet("""
            QFrame#AICard {
                background-color: transparent;
                border: 1px solid #334155;
                border-radius: 8px;
            }
            QFrame#AICard:hover {
                background-color: rgba(59, 130, 246, 0.1);
                border: 1px solid #3B82F6;
            }
        """)
        ai_layout = QHBoxLayout(self.ai_card)
        ai_layout.setContentsMargins(12, 12, 12, 12)
        ai_layout.setSpacing(10)
        
        # Indicator Dot
        dot_lbl = QLabel(self.ai_card)
        dot_lbl.setFixedSize(8, 8)
        dot_lbl.setStyleSheet("background-color: #10B981; border-radius: 4px;")
        
        # Texts Container
        text_widget = QWidget(self.ai_card)
        text_layout = QVBoxLayout(text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)
        
        title_lbl = QLabel("GEMINI AI BRAIN", text_widget)
        title_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: bold;")
        
        status_lbl = QLabel("Online", text_widget)
        status_lbl.setStyleSheet("color: #10B981; font-size: 12px; font-weight: bold;")
        
        text_layout.addWidget(title_lbl)
        text_layout.addWidget(status_lbl)
        
        # Setting gear button
        self.ai_set_btn = QPushButton(self.ai_card)
        self.ai_set_btn.setIcon(get_svg_icon("settings", "#94A3B8", 16))
        self.ai_set_btn.setFixedSize(28, 28)
        self.ai_set_btn.setCursor(Qt.PointingHandCursor)
        self.ai_set_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: rgba(255,255,255,0.1); border-radius: 4px; }")
        self.ai_set_btn.clicked.connect(self.show_ai_settings)
        
        ai_layout.addWidget(dot_lbl, 0, Qt.AlignVCenter)
        ai_layout.addWidget(text_widget, 1, Qt.AlignVCenter)
        ai_layout.addWidget(self.ai_set_btn, 0, Qt.AlignVCenter)
        
        # Make the card itself clickable to open chat
        self.ai_card.mousePressEvent = lambda e: self.show_ai_help() if e.button() == Qt.LeftButton else None
        self.ai_card.setCursor(Qt.PointingHandCursor)
        
        sidebar_layout.addWidget(self.ai_card)

        # Logout Button
        logout_btn = QPushButton("  ចាកចេញ (Logout)", self.sidebar)
        logout_btn.setObjectName("TabButton")
        logout_btn.setIcon(get_svg_icon("logout", PRIMARY_COLOR, 18))
        logout_btn.setStyleSheet("QPushButton { color: #FF3B30; } QPushButton:hover { background-color: #FEE2E2; }")
        logout_btn.setCursor(Qt.PointingHandCursor)
        logout_btn.clicked.connect(self.trigger_logout)
        sidebar_layout.addWidget(logout_btn)

        main_layout.addWidget(self.sidebar)

        # ==========================================
        # 2. CONTENT Shell Page Stack
        # ==========================================
        content_frame = QFrame(central)
        content_frame.setObjectName("ContentPane")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Top Bar (Header, Theme Switcher, User badge)
        self.top_bar = QFrame(content_frame)
        self.top_bar.setObjectName("HeaderBar")
        self.top_bar.setFixedHeight(60)
        top_layout = QHBoxLayout(self.top_bar)
        top_layout.setContentsMargins(20, 0, 20, 0)

        # Active page label title
        self.page_title_lbl = QLabel("", self.top_bar)
        self.page_title_lbl.setStyleSheet("font-size: 16px; font-weight: bold;")
        top_layout.addWidget(self.page_title_lbl)
        top_layout.addStretch()

        # Web / Tablet Portal Links Button
        self.web_portal_btn = QPushButton("📱 Tablet / Web URL", self.top_bar)
        self.web_portal_btn.setCursor(Qt.PointingHandCursor)
        self.web_portal_btn.setStyleSheet(f"QPushButton {{ border: 1px solid {PRIMARY_COLOR}; color: {PRIMARY_COLOR}; background: transparent; border-radius: 8px; padding: 6px 12px; font-size: 12px; font-weight: bold; margin-right: 8px; }} QPushButton:hover {{ background-color: {PRIMARY_COLOR}; color: white; }}")
        self.web_portal_btn.clicked.connect(self.show_web_portal_info)
        top_layout.addWidget(self.web_portal_btn)

        # Sun/Moon Toggle Theme
        self.theme_btn = QPushButton(self.top_bar)
        self.theme_btn.setFixedSize(36, 36)
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.setStyleSheet("QPushButton { border: none; background: transparent; }")
        self.theme_btn.clicked.connect(self.toggle_theme)
        top_layout.addWidget(self.theme_btn)

        # User Badge
        role_kh = "អភិបាល" if role == 'admin' else "អ្នកគ្រប់គ្រង" if role == 'manager' else "បេឡាករ"
        user_lbl = QLabel(f"{self.current_user.full_name} ({role_kh})", self.top_bar)
        user_lbl.setStyleSheet("font-weight: bold; margin-left: 10px; color: #FF7A00;")
        
        avatar_lbl = QLabel(self.top_bar)
        avatar_lbl.setPixmap(get_svg_icon("users", PRIMARY_COLOR, 24).pixmap(24, 24))
        
        top_layout.addWidget(user_lbl)
        top_layout.addWidget(avatar_lbl)

        content_layout.addWidget(self.top_bar)

        # Main Page Stack
        self.page_stack = QStackedWidget(content_frame)
        content_layout.addWidget(self.page_stack)

        # Instantiate View components and insert in stack
        self.views = {}
        
        if role in ('admin', 'manager'):
            self.views["dashboard"] = DashboardView(self.current_user, self)
            self.page_stack.addWidget(self.views["dashboard"])
            
        self.views["order"] = OrderView(self.current_user, self)
        self.page_stack.addWidget(self.views["order"])
        
        if role in ('admin', 'manager'):
            self.views["menu"] = MenuView(self)
            self.page_stack.addWidget(self.views["menu"])
            
            self.views["inventory"] = InventoryView(self)
            self.page_stack.addWidget(self.views["inventory"])
            

            self.views["report"] = ReportView(self)
            self.page_stack.addWidget(self.views["report"])
            
        if role == 'admin':
            self.views["users"] = UserView(self.current_user, self)
            self.page_stack.addWidget(self.views["users"])
            
            self.views["settings"] = SettingView(self.current_user, self)
            self.views["settings"].theme_changed.connect(self.apply_theme)
            self.page_stack.addWidget(self.views["settings"])

        # Bind cross-view signals for data refreshes
        # When POS Checkout completes, refresh dashboard & report stats
        self.views["order"].order_completed.connect(self.refresh_stats_views)
        
        # When Menu products change, refresh the POS catalog grid
        if "menu" in self.views:
            self.views["menu"].menu_updated.connect(self.views["order"].load_foods)
            self.views["menu"].menu_updated.connect(self.views["order"].load_categories)

        main_layout.addWidget(content_frame)

        # Initialize to first available navigation tab
        if self.nav_buttons:
            self.switch_tab(self.nav_buttons[0], 0)

    def switch_tab(self, active_button, index):
        # Styling toggle for buttons
        for btn in self.nav_buttons:
            btn.setProperty("active", False)
            btn.setStyle(btn.style())
            
        active_button.setProperty("active", True)
        active_button.setStyle(active_button.style())

        # Determine destination stacked page
        # Stack indices could shift depending on role layout omissions
        button_id = None
        for btn, name in self.tabs_map:
            if btn == active_button:
                button_id = name
                break
                
        if button_id in self.views:
            widget = self.views[button_id]
            self.page_stack.setCurrentWidget(widget)
            
            # Header text update
            self.page_title_lbl.setText(active_button.text().strip())
            
            # Auto-trigger refresh data queries on dashboard or report screens
            if button_id == "dashboard":
                widget.refresh_data()
            elif button_id == "report":
                widget.refresh_report()

    def refresh_stats_views(self):
        """Cross-view callbacks to keep reports and statistics charts updated."""
        if "dashboard" in self.views:
            self.views["dashboard"].refresh_data()
        if "report" in self.views:
            self.views["report"].refresh_report()

    def toggle_theme(self):
        next_theme = "light" if self.current_theme == "dark" else "dark"
        self.apply_theme(next_theme)
        
        # Save theme setting in database
        Setting.set("theme", next_theme)
        
        # Update settings view controls if loaded
        if "settings" in self.views:
            self.views["settings"].load_settings()

    def apply_theme(self, theme_name):
        self.current_theme = theme_name
        self.setStyleSheet(get_stylesheet(theme_name))
        
        # Swap sun/moon icon on header bar
        icon_name = "sun" if theme_name == "dark" else "moon"
        # Hex color: Slate 300 for dark mode, Slate 700 for light mode
        icon_color = "#94A3B8" if theme_name == "dark" else "#475569"
        self.theme_btn.setIcon(get_svg_icon(icon_name, icon_color, 22))
        
        # Propagation to custom chart backgrounds redraw
        if "dashboard" in self.views:
            self.views["dashboard"].sales_chart.set_data(
                self.views["dashboard"].sales_chart.data, 
                theme_name
            )

    def trigger_logout(self):
        reply = QMessageBox.question(self, "ចាកចេញ", "តើអ្នកចង់ចាកចេញពីគណនីមែនទេ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.on_logout_callback()

    def show_web_portal_info(self):
        from PyQt5.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLineEdit
        from PyQt5.QtGui import QDesktopServices
        from PyQt5.QtCore import QUrl
        from restaurant_pos.utils.style import BG_DARK_MAIN, BG_LIGHT_MAIN

        default_render_url = "https://kao-chum-pos.onrender.com"
        saved_url = (Setting.get("render_web_url", default_render_url) or default_render_url).strip().rstrip("/")

        dlg = QDialog(self)
        dlg.setWindowTitle("Render Web Portal (HTTPS)")
        dlg.setMinimumWidth(580)
        bg = BG_DARK_MAIN if self.current_theme == "dark" else BG_LIGHT_MAIN
        dlg.setStyleSheet(get_stylesheet(self.current_theme) + f"\nQDialog {{ background-color: {bg}; }}")

        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        info = QLabel("បញ្ចូលតំណ Render Web Service URL របស់អ្នក ដើម្បីបើក Staff Tablet & Manager System តាម HTTPS៖", dlg)
        info.setWordWrap(True)
        lay.addWidget(info)

        # Render Base URL row + Save button
        lay.addWidget(QLabel("☁️ Render Website URL (HTTPS):", dlg))
        cfg_row = QHBoxLayout()
        base_inp = QLineEdit(saved_url, dlg)
        base_inp.setPlaceholderText(default_render_url)
        save_btn = QPushButton("Save URL", dlg)
        save_btn.setObjectName("PrimaryButton")
        cfg_row.addWidget(base_inp, 1)
        cfg_row.addWidget(save_btn)
        lay.addLayout(cfg_row)

        def _add_link_row(title):
            lay.addWidget(QLabel(title, dlg))
            row = QHBoxLayout()
            inp = QLineEdit("", dlg)
            inp.setReadOnly(True)
            copy_btn = QPushButton("Copy", dlg)
            copy_btn.clicked.connect(lambda _=False, box=inp: QApplication.clipboard().setText(box.text()))
            open_btn = QPushButton("Open", dlg)
            open_btn.setObjectName("PrimaryButton")
            open_btn.clicked.connect(lambda _=False, box=inp: QDesktopServices.openUrl(QUrl(box.text())))
            row.addWidget(inp, 1)
            row.addWidget(copy_btn)
            row.addWidget(open_btn)
            lay.addLayout(row)
            return inp

        portal_box = _add_link_row("🌐 Login & Portal:")
        staff_box = _add_link_row("📱 Staff Tablet Order Web:")
        mgr_box = _add_link_row("📊 Manager System Web:")

        status_lbl = QLabel("", dlg)
        status_lbl.setStyleSheet("font-size: 12px; color: #94A3B8;")
        status_lbl.setWordWrap(True)
        lay.addWidget(status_lbl)

        def _normalize_url(raw_val):
            url = (raw_val or "").strip().rstrip("/")
            if url and not url.startswith(("http://", "https://")):
                url = "https://" + url
            return url or default_render_url

        def _sync_links():
            base = _normalize_url(base_inp.text())
            portal_box.setText(base)
            staff_box.setText(f"{base}/staff")
            mgr_box.setText(f"{base}/manager")

        def _save_url():
            base = _normalize_url(base_inp.text())
            base_inp.setText(base)
            Setting.set("render_web_url", base)
            _sync_links()
            status_lbl.setText("✅ បានរក្សាទុក Render URL ជោគជ័យ!")
            status_lbl.setStyleSheet("font-size: 12px; color: #22C55E; font-weight: bold;")

        base_inp.textChanged.connect(_sync_links)
        save_btn.clicked.connect(_save_url)
        _sync_links()

        dlg.exec_()

    def show_ai_help(self):
        from restaurant_pos.views.ai_help_dialog import AIHelpDialog
        dialog = AIHelpDialog(self)
        dialog.exec_()

    def show_ai_settings(self):
        from PyQt5.QtWidgets import QInputDialog, QLineEdit, QMessageBox
        from restaurant_pos.models.setting import Setting
        
        current_key = Setting.get("gemini_api_key", "")
        
        # If already saved, ask if they want to change it to avoid confusion
        if current_key:
            reply = QMessageBox.question(
                self, 
                "AI Settings", 
                "API Key ត្រូវបានរក្សាទុករួចរាល់។ តើអ្នកចង់ផ្លាស់ប្តូរវាដែរឬទេ?\n(API Key is already saved. Do you want to change it?)", 
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
                
        text, ok = QInputDialog.getText(
            self, 
            "AI Settings", 
            "បញ្ជូលកូដ Gemini API Key ថ្មីរបស់អ្នក (Enter New Gemini API Key):", 
            QLineEdit.Password, 
            current_key
        )
        if ok and text.strip():
            Setting.set("gemini_api_key", text.strip())
            from restaurant_pos.views.widgets.toast import ToastNotification
            ToastNotification.show_message(self, "រក្សាទុក API Key ជោគជ័យ! (API Key Saved!)", "success")
            
            # Update settings view controls if loaded
            if "settings" in self.views:
                self.views["settings"].load_settings()
