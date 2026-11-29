from PyQt5.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

class OrderCard(QFrame):
    status_changed = pyqtSignal(int, str) # order_id, new_status

    def __init__(self, order, parent=None):
        super().__init__(parent)
        self.order = order
        self.setup_ui()

    def setup_ui(self):
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet("""
            OrderCard {
                background-color: #1E293B;
                border-radius: 10px;
                border: 2px solid #334155;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # Header: Table Number & Time
        header_layout = QHBoxLayout()
        
        table_lbl = QLabel(f"Table {self.order.table_number}")
        table_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #F8FAFC;")
        
        time_lbl = QLabel(self.order.order_date[11:16]) # just the HH:MM
        time_lbl.setStyleSheet("font-size: 18px; color: #94A3B8;")
        
        header_layout.addWidget(table_lbl)
        header_layout.addStretch()
        header_layout.addWidget(time_lbl)
        
        layout.addLayout(header_layout)

        # Order number
        order_num_lbl = QLabel(f"#{self.order.order_number}")
        order_num_lbl.setStyleSheet("font-size: 14px; color: #64748B;")
        layout.addWidget(order_num_lbl)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background-color: #334155;")
        layout.addWidget(sep)

        # Items
        items_widget = QWidget()
        items_layout = QVBoxLayout(items_widget)
        items_layout.setContentsMargins(0, 0, 0, 0)
        items_layout.setSpacing(8)

        for item in self.order.items:
            item_row = QHBoxLayout()
            qty_lbl = QLabel(f"{item.quantity}x")
            qty_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #FF7A00;")
            qty_lbl.setFixedWidth(40)
            
            name_lbl = QLabel(item.food_name)
            name_lbl.setStyleSheet("font-size: 18px; color: #F8FAFC;")
            name_lbl.setWordWrap(True)
            
            item_row.addWidget(qty_lbl)
            item_row.addWidget(name_lbl, 1)
            items_layout.addLayout(item_row)

        layout.addWidget(items_widget, 1) # stretch items area
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        
        if self.order.kitchen_status == 'NEW':
            self.setStyleSheet("""
                OrderCard {
                    background-color: #1E293B;
                    border-radius: 10px;
                    border: 2px solid #EF4444; /* Red border for new */
                }
            """)
            btn = QPushButton("Start Cooking")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF7A00;
                    color: white;
                    font-size: 18px;
                    font-weight: bold;
                    border-radius: 8px;
                    padding: 15px;
                }
                QPushButton:hover { background-color: #E66A00; }
            """)
            btn.clicked.connect(lambda: self.status_changed.emit(self.order.id, 'COOKING'))
            btn_layout.addWidget(btn)
            
        elif self.order.kitchen_status == 'COOKING':
            self.setStyleSheet("""
                OrderCard {
                    background-color: #1E293B;
                    border-radius: 10px;
                    border: 2px solid #F59E0B; /* Orange border for cooking */
                }
            """)
            btn = QPushButton("Ready")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #10B981;
                    color: white;
                    font-size: 18px;
                    font-weight: bold;
                    border-radius: 8px;
                    padding: 15px;
                }
                QPushButton:hover { background-color: #059669; }
            """)
            btn.clicked.connect(lambda: self.status_changed.emit(self.order.id, 'READY'))
            btn_layout.addWidget(btn)
            
        elif self.order.kitchen_status == 'READY':
            self.setStyleSheet("""
                OrderCard {
                    background-color: #1E293B;
                    border-radius: 10px;
                    border: 2px solid #10B981; /* Green border for ready */
                }
            """)
            btn = QPushButton("Served")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #3B82F6;
                    color: white;
                    font-size: 18px;
                    font-weight: bold;
                    border-radius: 8px;
                    padding: 15px;
                }
                QPushButton:hover { background-color: #2563EB; }
            """)
            btn.clicked.connect(lambda: self.status_changed.emit(self.order.id, 'SERVED'))
            btn_layout.addWidget(btn)

        layout.addLayout(btn_layout)
