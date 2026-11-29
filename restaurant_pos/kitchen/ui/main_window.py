from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QGridLayout
from PyQt5.QtCore import Qt, QTimer
from restaurant_pos.models.order import Order
from restaurant_pos.kitchen.ui.order_card import OrderCard
from restaurant_pos.kitchen.services.audio_service import AudioService
from restaurant_pos.utils.style import get_font_family_css

class KDSMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kitchen Display System")
        self.resize(1400, 900)
        self.setStyleSheet(f"QWidget {{ font-family: {get_font_family_css()}; }} QMainWindow {{ background-color: #0F172A; color: #F8FAFC; }}")
        
        self.audio_service = AudioService()
        self.known_order_ids = set()
        
        self.setup_ui()
        self.load_orders()
        
        # Setup Polling Timer (every 2 seconds)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_orders)
        self.timer.start(2000)

    def setup_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        layout = QVBoxLayout(main_widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Header / Dashboard
        header_layout = QHBoxLayout()
        title_lbl = QLabel("KITCHEN DISPLAY SYSTEM")
        title_lbl.setStyleSheet("font-size: 32px; font-weight: bold; color: #38BDF8;")
        header_layout.addWidget(title_lbl)
        
        header_layout.addStretch()
        
        # Dashboard metrics
        self.new_lbl = QLabel("New: 0")
        self.new_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #EF4444; padding: 10px; background-color: #1E293B; border-radius: 8px;")
        
        self.cooking_lbl = QLabel("Cooking: 0")
        self.cooking_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #F59E0B; padding: 10px; background-color: #1E293B; border-radius: 8px;")
        
        self.ready_lbl = QLabel("Ready: 0")
        self.ready_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #10B981; padding: 10px; background-color: #1E293B; border-radius: 8px;")
        
        header_layout.addWidget(self.new_lbl)
        header_layout.addWidget(self.cooking_lbl)
        header_layout.addWidget(self.ready_lbl)
        
        layout.addLayout(header_layout)

        # Orders Grid
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(15)
        
        self.scroll.setWidget(self.grid_widget)
        layout.addWidget(self.scroll, 1)

    def load_orders(self):
        try:
            active_orders = Order.get_active_kitchen_orders()
        except Exception as e:
            print("Error loading orders:", e)
            return

        # Check for genuinely new orders to play sound
        current_ids = set([o.id for o in active_orders])
        new_ids = current_ids - self.known_order_ids
        
        if new_ids:
            # Only play sound if it's truly new and has status 'NEW'
            has_new_status = any(o.kitchen_status == 'NEW' for o in active_orders if o.id in new_ids)
            if has_new_status:
                self.audio_service.play_notification()
                
        self.known_order_ids = current_ids
        
        # Update Dashboard
        new_count = sum(1 for o in active_orders if o.kitchen_status == 'NEW')
        cooking_count = sum(1 for o in active_orders if o.kitchen_status == 'COOKING')
        ready_count = sum(1 for o in active_orders if o.kitchen_status == 'READY')
        
        self.new_lbl.setText(f"New: {new_count}")
        self.cooking_lbl.setText(f"Cooking: {cooking_count}")
        self.ready_lbl.setText(f"Ready: {ready_count}")

        # Clear grid layout
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Populate grid
        # We'll use 4 columns for a 1400px wide screen
        cols = 4
        for idx, order in enumerate(active_orders):
            card = OrderCard(order)
            card.status_changed.connect(self.update_order_status)
            
            r = idx // cols
            c = idx % cols
            self.grid_layout.addWidget(card, r, c)
            
        self.grid_layout.setRowStretch(self.grid_layout.rowCount(), 1)

    def update_order_status(self, order_id, new_status):
        try:
            Order.update_kitchen_status(order_id, new_status)
            self.load_orders()
        except Exception as e:
            print("Error updating status:", e)
