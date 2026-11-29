from PyQt5.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect
from PyQt5.QtCore import pyqtSignal, Qt, QPropertyAnimation, QRect, QPoint, QRectF
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QBrush, QPainter, QPixmap, QPainterPath
import os
from restaurant_pos.utils.style import get_svg_icon, get_khmer_font, PRIMARY_COLOR, DANGER_COLOR, WARNING_COLOR, TEXT_DARK_MUTED, TEXT_LIGHT_MUTED
from restaurant_pos.utils.helpers import format_khr, format_usd

class ImagePlaceholderWidget(QFrame):
    """Draws a premium placeholder with gradient backgrounds and bold initials."""
    def __init__(self, text, parent=None):
        super().__init__(parent)
        self.text = text
        self.setMinimumHeight(120)
        self.setMaximumHeight(120)
        self.setStyleSheet("border-top-left-radius: 12px; border-top-right-radius: 12px; border-bottom-left-radius: 0px; border-bottom-right-radius: 0px;")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw rounded rectangle background with gradient
        rect = self.rect()
        gradient = QLinearGradient(0, 0, rect.width(), rect.height())
        # Pick pleasant gradients based on string length/char codes
        hash_code = sum(ord(c) for c in self.text)
        if hash_code % 3 == 0:
            gradient.setColorAt(0, QColor("#FF9F43"))
            gradient.setColorAt(1, QColor("#FF7A00"))
        elif hash_code % 3 == 1:
            gradient.setColorAt(0, QColor("#4E65FF"))
            gradient.setColorAt(1, QColor("#92EFFD"))
        else:
            gradient.setColorAt(0, QColor("#11998e"))
            gradient.setColorAt(1, QColor("#38ef7d"))

        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(rect, 12, 12)

        # Draw initials or short name in center
        initials = "".join([w[0] for w in self.text.split() if w])[:2].upper()
        if not initials:
            initials = "BBQ"
            
        painter.setPen(QColor("#FFFFFF"))
        font = get_khmer_font(24, QFont.Bold)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignCenter, initials)
        painter.end()


class ImageWidget(QFrame):
    """Draws a loaded image filling the rounded-top card header cleanly."""
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(120)
        self.setMaximumHeight(120)
        
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            self.pixmap = QPixmap()
        else:
            # Pre-scale and center-crop to cover the full 200x120 header area
            scaled = pixmap.scaled(200, 120, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            crop_rect = QRect(0, 0, 200, 120)
            crop_rect.moveCenter(scaled.rect().center())
            self.pixmap = scaled.copy(crop_rect)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        # Inset 1px on top/left/right so the parent card's 1px rounded border stays intact
        rect = QRectF(1.0, 1.0, max(0.0, self.width() - 2.0), max(0.0, self.height() - 1.0))
        r = 13.0

        # Build a single continuous rounded-top, flat-bottom path (avoids OddEvenFill cutouts)
        path = QPainterPath()
        path.moveTo(rect.left(), rect.bottom())
        path.lineTo(rect.left(), rect.top() + r)
        path.arcTo(rect.left(), rect.top(), 2 * r, 2 * r, 180.0, -90.0)
        path.lineTo(rect.right() - r, rect.top())
        path.arcTo(rect.right() - 2 * r, rect.top(), 2 * r, 2 * r, 90.0, -90.0)
        path.lineTo(rect.right(), rect.bottom())
        path.closeSubpath()

        painter.setClipPath(path)
        if not self.pixmap.isNull():
            painter.drawPixmap(rect.toRect(), self.pixmap)
        else:
            painter.fillRect(rect, QColor("#E2E8F0"))
        painter.end()


class FoodCard(QFrame):
    add_clicked = pyqtSignal(int)  # Emits food_id
    edit_clicked = pyqtSignal(int) # Emits food_id

    def __init__(self, food, parent=None):
        super().__init__(parent)
        self.food = food
        self.setObjectName("FoodCardFrame")
        self.setFixedWidth(200)
        self.setMinimumHeight(252)
        
        self.setup_ui()
        self.setup_shadow()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.setSpacing(6)

        # Image placeholder / Image path loader
        # Check if food has a valid image path. If not, draw initials placeholder
        if self.food.image_path and len(self.food.image_path.strip()) > 0 and os.path.exists(self.food.image_path):
            self.image_widget = ImageWidget(self.food.image_path, self)
        else:
            self.image_widget = ImagePlaceholderWidget(self.food.name, self)
            
        layout.addWidget(self.image_widget)

        # Text Content Wrapper
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(10, 4, 10, 4)
        text_layout.setSpacing(4)

        # Category Name
        cat_lbl = QLabel(self.food.category_name or "General", self)
        cat_lbl.setStyleSheet("font-size: 11px; color: #FF7A00; text-transform: uppercase; font-weight: bold;")
        text_layout.addWidget(cat_lbl)

        # Food Name
        name_lbl = QLabel(self.food.name, self)
        name_lbl.setWordWrap(True)
        name_lbl.setStyleSheet("font-size: 13px; font-weight: bold;")
        name_lbl.setFixedHeight(42) # Allow 2 lines max with Khmer subscripts
        name_lbl.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        text_layout.addWidget(name_lbl)

        # Stock Status Bar
        stock_layout = QHBoxLayout()
        stock_lbl = QLabel(self)
        if self.food.stock_quantity == 0:
            stock_lbl.setText("អស់ស្តុក (Out of Stock)")
            stock_lbl.setStyleSheet(f"color: {DANGER_COLOR}; font-size: 11px; font-weight: bold;")
            is_enabled = False
        elif self.food.stock_quantity != -1 and self.food.stock_quantity <= 5:
            stock_lbl.setText(f"ស្តុកតិច: {self.food.stock_quantity}")
            stock_lbl.setStyleSheet(f"color: {WARNING_COLOR}; font-size: 11px; font-weight: bold;")
            is_enabled = True
        else:
            stock_lbl.setText("មានក្នុងស្តុក" if self.food.stock_quantity == -1 else f"ស្តុក: {self.food.stock_quantity}")
            stock_lbl.setStyleSheet("color: #64748B; font-size: 11px;")
            is_enabled = True
            
        stock_layout.addWidget(stock_lbl)
        text_layout.addLayout(stock_layout)

        # Bottom Bar: Price + Add Button
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(4)

        price_layout = QVBoxLayout()
        khr_price = format_khr(self.food.price)
        usd_price = format_usd(self.food.price / 4100) # Assumes 4100 exchange rate
        
        khr_lbl = QLabel(khr_price, self)
        khr_lbl.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {PRIMARY_COLOR};")
        
        usd_lbl = QLabel(usd_price, self)
        usd_lbl.setStyleSheet("font-size: 10px; color: #64748B;")
        
        price_layout.addWidget(khr_lbl)
        price_layout.addWidget(usd_lbl)
        bottom_layout.addLayout(price_layout, 1)

        # Edit Button
        self.edit_btn = QPushButton(self)
        self.edit_btn.setIcon(get_svg_icon("edit", PRIMARY_COLOR, 14))
        self.edit_btn.setFixedSize(28, 28)
        self.edit_btn.setCursor(Qt.PointingHandCursor)
        self.edit_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FFE8D6; border-radius: 4px; }")
        self.edit_btn.clicked.connect(lambda: self.edit_clicked.emit(self.food.id))
        bottom_layout.addWidget(self.edit_btn)

        # Add Button
        self.add_btn = QPushButton(self)
        self.add_btn.setIcon(get_svg_icon("plus", "#FFFFFF" if is_enabled else "#94A3B8", 16))
        self.add_btn.setFixedSize(32, 32)
        
        if is_enabled:
            self.add_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {PRIMARY_COLOR};
                    border: none;
                    border-radius: 16px;
                }}
                QPushButton:hover {{
                    background-color: #E06B00;
                }}
            """)
            self.add_btn.clicked.connect(lambda: self.add_clicked.emit(self.food.id))
        else:
            self.add_btn.setEnabled(False)
            self.add_btn.setStyleSheet("""
                QPushButton {
                    background-color: #CBD5E1;
                    border: none;
                    border-radius: 16px;
                }
            """)
            self.setOpacity(0.6) # Visual disabled look
            
        bottom_layout.addWidget(self.add_btn)
        text_layout.addLayout(bottom_layout)

        layout.addLayout(text_layout)

    def setup_shadow(self):
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(8)
        self.shadow.setColor(QColor(0, 0, 0, 20))
        self.shadow.setOffset(0, 2)
        self.setGraphicsEffect(self.shadow)

    def setOpacity(self, opacity):
        """Standard visual opacity overlay helper."""
        self.setStyleSheet(f"{self.styleSheet()} QFrame#FoodCardFrame {{ opacity: {opacity}; }}")

    # Hover animations (elevation look)
    def enterEvent(self, event):
        self.shadow.setBlurRadius(15)
        self.shadow.setOffset(0, 6)
        self.shadow.setColor(QColor(255, 122, 0, 30)) # Orange-ish glow shadow
        self.setCursor(Qt.PointingHandCursor)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.shadow.setBlurRadius(8)
        self.shadow.setOffset(0, 2)
        self.shadow.setColor(QColor(0, 0, 0, 20))
        self.setCursor(Qt.ArrowCursor)
        super().leaveEvent(event)
