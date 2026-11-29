from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect
from PyQt5.QtCore import Qt, QPropertyAnimation, QPoint, QTimer, QEasingCurve
from PyQt5.QtGui import QColor
from restaurant_pos.utils.style import get_svg_icon, SUCCESS_COLOR, DANGER_COLOR, WARNING_COLOR

class ToastNotification(QFrame):
    def __init__(self, parent, message, toast_type="success", duration=3000):
        super().__init__(parent)
        self.parent = parent
        self.message = message
        self.toast_type = toast_type
        self.duration = duration
        
        self.setup_ui()
        self.setup_animation()

    def setup_ui(self):
        # UI Attributes
        self.setObjectName("ToastFrame")
        self.setFixedWidth(320)
        self.setFixedHeight(55)
        
        # Color based on type
        if self.toast_type == "success":
            color = SUCCESS_COLOR
            icon_name = "check"
            bg_color = "#1E293B" if self.is_dark_parent() else "#FFFFFF"
            border_style = f"2px solid {SUCCESS_COLOR}"
        elif self.toast_type == "danger":
            color = DANGER_COLOR
            icon_name = "trash" # acts as a cross/remove indicator
            bg_color = "#1E293B" if self.is_dark_parent() else "#FFFFFF"
            border_style = f"2px solid {DANGER_COLOR}"
        else: # warning/info
            color = WARNING_COLOR
            icon_name = "settings" # generic indicator
            bg_color = "#1E293B" if self.is_dark_parent() else "#FFFFFF"
            border_style = f"2px solid {WARNING_COLOR}"

        self.setStyleSheet(f"""
            QFrame#ToastFrame {{
                background-color: {bg_color};
                border: {border_style};
                border-radius: 10px;
            }}
            QLabel#ToastMessage {{
                color: {color};
                font-weight: bold;
                font-size: 13px;
            }}
        """)

        # Shadow Effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 80))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

        # Layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(10)

        # Icon Label
        icon_label = QLabel(self)
        icon_label.setPixmap(get_svg_icon(icon_name, color, 20).pixmap(20, 20))
        layout.addWidget(icon_label)

        # Message Label
        msg_label = QLabel(self.message, self)
        msg_label.setObjectName("ToastMessage")
        msg_label.setWordWrap(True)
        layout.addWidget(msg_label, 1)

        # Show the widget
        self.show()

    def is_dark_parent(self):
        # Utility check for parent theme styling
        try:
            return "dark" in self.parent.styleSheet().lower()
        except:
            return True

    def setup_animation(self):
        # Calculate target position
        px = self.parent.width() - self.width() - 20
        py = 20 # Top offset
        
        # Start above the screen
        self.start_pos = QPoint(px, -60)
        self.end_pos = QPoint(px, py)
        self.move(self.start_pos)

        # Animation sequence
        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setDuration(400)
        self.anim.setStartValue(self.start_pos)
        self.anim.setEndValue(self.end_pos)
        self.anim.setEasingCurve(QEasingCurve.OutQuad)
        self.anim.start()

        # Timer for auto closure
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.close_toast)
        self.timer.start(self.duration)

    def close_toast(self):
        # Slide back up and then delete
        self.anim.stop()
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(QPoint(self.pos().x(), -60))
        self.anim.finished.connect(self.deleteLater)
        self.anim.start()

    @classmethod
    def show_message(cls, parent, message, toast_type="success", duration=3000):
        """Helper to instanciate and trigger a toast immediately."""
        return cls(parent, message, toast_type, duration)
