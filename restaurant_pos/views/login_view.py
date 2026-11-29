from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QFrame, QCheckBox, QGraphicsDropShadowEffect
from PyQt5.QtCore import pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QColor, QFont
from restaurant_pos.utils.style import get_svg_icon, PRIMARY_COLOR, DANGER_COLOR

class LoginView(QWidget):
    login_success = pyqtSignal(object)  # Emits the authenticated User object

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_remembered_account()

    def setup_ui(self):
        # Set theme-appropriate stylesheet for the login view
        from restaurant_pos.models.setting import Setting
        from restaurant_pos.utils.style import get_stylesheet, BG_DARK_MAIN, BG_LIGHT_MAIN
        theme = Setting.get("theme", "dark")
        bg_color = BG_DARK_MAIN if theme == "dark" else BG_LIGHT_MAIN
        
        # Apply global styling but keep the window backgrounds opaque
        style = get_stylesheet(theme)
        custom_style = f"""
        LoginView {{
            background-color: {bg_color};
        }}
        QFrame#LoginRightPanel {{
            background-color: {bg_color};
        }}
        """ + style
        self.setStyleSheet(custom_style)

        # Full screen layout
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Panel (Welcome & Branding)
        left_panel = QFrame(self)
        left_panel.setObjectName("LoginLeftPanel")
        left_panel.setStyleSheet(f"""
            QFrame#LoginLeftPanel {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {PRIMARY_COLOR}, stop:1 #C85A00);
            }}
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(40, 40, 40, 40)
        left_layout.setAlignment(Qt.AlignCenter)

        logo_lbl = QLabel(left_panel)
        # Load key icon in white
        logo_lbl.setPixmap(get_svg_icon("lock", "#FFFFFF", 80).pixmap(80, 80))
        logo_lbl.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(logo_lbl)

        sys_name = Setting.get("restaurant_name", "system POS")
        title_lbl = QLabel(sys_name, left_panel)
        title_lbl.setStyleSheet("color: white; font-size: 38px; font-weight: 800; margin-top: 20px; letter-spacing: 1px;")
        title_lbl.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(title_lbl)

        sub_lbl = QLabel("Premium Restaurant Management System\n\nសូមស្វាគមន៍មកកាន់ប្រព័ន្ធគ្រប់គ្រងហាងសាច់អាំង", left_panel)
        sub_lbl.setStyleSheet("color: #FFE8D6; font-size: 15px; margin-top: 15px; font-weight: 500;")
        sub_lbl.setAlignment(Qt.AlignCenter)
        sub_lbl.setWordWrap(True)
        left_layout.addWidget(sub_lbl)

        main_layout.addWidget(left_panel, 1)

        # Right Panel (Login Form)
        right_panel = QFrame(self)
        right_panel.setObjectName("LoginRightPanel")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(50, 50, 50, 50)
        right_layout.setAlignment(Qt.AlignCenter)

        # Form Container Card
        form_frame = QFrame(right_panel)
        form_frame.setObjectName("LoginForm")
        form_frame.setFixedWidth(410)
        
        # Add subtle shadow for professional look
        shadow = QGraphicsDropShadowEffect(form_frame)
        shadow.setBlurRadius(25)
        shadow.setColor(QColor(0, 0, 0, 30))
        shadow.setOffset(0, 8)
        form_frame.setGraphicsEffect(shadow)
        
        form_layout = QVBoxLayout(form_frame)
        form_layout.setContentsMargins(40, 50, 40, 50)
        form_layout.setSpacing(18)

        form_title = QLabel("ចូលប្រើប្រាស់ប្រព័ន្ធ (Login)", form_frame)
        form_title.setStyleSheet("font-size: 22px; font-weight: bold; margin-bottom: 15px;")
        form_title.setAlignment(Qt.AlignCenter)
        form_layout.addWidget(form_title)

        # Error notification label
        self.error_lbl = QLabel(form_frame)
        self.error_lbl.setStyleSheet(f"color: {DANGER_COLOR}; font-weight: bold; font-size: 12px;")
        self.error_lbl.setAlignment(Qt.AlignCenter)
        self.error_lbl.setWordWrap(True)
        self.error_lbl.hide()
        form_layout.addWidget(self.error_lbl)

        # Username Input
        user_lbl = QLabel("ឈ្មោះគណនី (Username)", form_frame)
        user_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        form_layout.addWidget(user_lbl)
        self.user_input = QLineEdit(form_frame)
        self.user_input.setPlaceholderText("បញ្ចូលឈ្មោះគណនី...")
        self.user_input.setFixedHeight(45)
        form_layout.addWidget(self.user_input)

        # Password Input
        pass_lbl = QLabel("លេខកូដសម្ងាត់ (Password)", form_frame)
        pass_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        form_layout.addWidget(pass_lbl)
        self.pass_input = QLineEdit(form_frame)
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setPlaceholderText("បញ្ចូលលេខកូដសម្ងាត់...")
        self.pass_input.setFixedHeight(45)
        form_layout.addWidget(self.pass_input)

        # Enter key triggers login
        self.user_input.returnPressed.connect(self.trigger_login)
        self.pass_input.returnPressed.connect(self.trigger_login)

        # Remember Me checkbox
        self.remember_cb = QCheckBox("ចងចាំគណនី (Remember me)", form_frame)
        self.remember_cb.setCursor(Qt.PointingHandCursor)
        form_layout.addWidget(self.remember_cb)

        # Login button
        self.login_btn = QPushButton("ចូលប្រព័ន្ធ", form_frame)
        self.login_btn.setObjectName("PrimaryButton")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.setFixedHeight(45)
        self.login_btn.clicked.connect(self.trigger_login)
        form_layout.addWidget(self.login_btn)

        # Quick accounts hints
        hints_lbl = QLabel("គណនីសាកល្បង:\nAdmin: admin / admin\nCashier: cashier / cashier", form_frame)
        hints_lbl.setStyleSheet("color: #64748B; font-size: 12px; margin-top: 15px;")
        hints_lbl.setAlignment(Qt.AlignCenter)
        form_layout.addWidget(hints_lbl)

        right_layout.addWidget(form_frame)
        main_layout.addWidget(right_panel, 1)

    def trigger_login(self):
        username = self.user_input.text().strip()
        password = self.pass_input.text().strip()

        if not username or not password:
            self.show_error("សូមបញ្ចូលឈ្មោះគណនី និងលេខកូដសម្ងាត់!")
            return

        from restaurant_pos.models.user import User
        # Authenticate
        user = User.verify_login(username, password)
        if user:
            self.error_lbl.hide()
            
            # Save remember me settings
            from restaurant_pos.models.setting import Setting
            if self.remember_cb.isChecked():
                Setting.set("remember_me", "true")
                Setting.set("remember_username", username)
                Setting.set("remember_password", password)
            else:
                Setting.set("remember_me", "false")
                Setting.set("remember_username", "")
                Setting.set("remember_password", "")
                
            self.login_success.emit(user)
        else:
            self.show_error("ឈ្មោះគណនី ឬលេខកូដសម្ងាត់មិនត្រឹមត្រូវទេ!")

    def show_error(self, message):
        self.error_lbl.setText(message)
        self.error_lbl.show()
        # Visual error feedback - brief red border on input fields
        self.user_input.setStyleSheet(f"border: 1.5px solid {DANGER_COLOR};")
        self.pass_input.setStyleSheet(f"border: 1.5px solid {DANGER_COLOR};")
        
        # Reset border styles after 1.5 seconds
        QTimer.singleShot(1500, self.reset_input_styles)

    def reset_input_styles(self):
        self.user_input.setStyleSheet("")
        self.pass_input.setStyleSheet("")

    def clear_inputs(self):
        self.error_lbl.hide()
        self.load_remembered_account()

    def load_remembered_account(self):
        from restaurant_pos.models.setting import Setting
        remember_me = Setting.get("remember_me", "false") == "true"
        if remember_me:
            username = Setting.get("remember_username", "")
            password = Setting.get("remember_password", "")
            self.user_input.setText(username)
            self.pass_input.setText(password)
            self.remember_cb.setChecked(True)
            self.login_btn.setFocus()
        else:
            self.user_input.clear()
            self.pass_input.clear()
            self.remember_cb.setChecked(False)
            self.user_input.setFocus()
