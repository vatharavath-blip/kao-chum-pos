import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QScrollArea, QFrame, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QComboBox, QDoubleSpinBox, QDialog, QGridLayout, QMenu, QInputDialog, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPixmap, QPainter, QPen
from restaurant_pos.models.food import Food, Category
from restaurant_pos.models.table import Table
from restaurant_pos.models.order import Order
from restaurant_pos.models.setting import Setting
from restaurant_pos.views.widgets.card import FoodCard
from restaurant_pos.views.widgets.toast import ToastNotification
from restaurant_pos.utils.style import get_svg_icon, get_khmer_font, PRIMARY_COLOR, SUCCESS_COLOR, DANGER_COLOR, BG_DARK_CARD, BG_LIGHT_CARD
from restaurant_pos.utils.helpers import format_khr, format_usd
from restaurant_pos.services.print_service import ReceiptPrintService
from restaurant_pos.utils.signals import signals

class OrderView(QWidget):
    order_completed = pyqtSignal()  # Emitted when an order is successfully checked out

    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.table_carts = {}  # {table_id: {food_id: {'food': Food, 'quantity': int}}}
        self.active_table_id = None
        self.active_category_id = None
        
        self.setup_ui()
        self.load_tables()
        self.load_categories()
        self.load_foods()
        
        signals.mobile_order_received.connect(self.on_mobile_order_received)

    def on_mobile_order_received(self, order_data):
        order_num = order_data.get("order_number", "")
        table_num = order_data.get("table_number", "")
        ToastNotification.show_message(
            self,
            f"កុម្ម៉ង់ថ្មីពី Tablet: តុ {table_num} ({order_num})",
            "success",
        )
        self.load_foods()
        self.order_completed.emit()


    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # ==========================================
        # LEFT PANEL: Food Selection Grid
        # ==========================================
        left_layout = QVBoxLayout()
        left_layout.setSpacing(12)

        # Tables Header Row
        tables_layout = QHBoxLayout()
        self.tables_scroll = QScrollArea(self)
        self.tables_scroll.setFixedHeight(60)
        self.tables_scroll.setWidgetResizable(True)
        self.tables_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tables_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tables_scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        
        self.tables_widget = QWidget()
        self.tables_layout = QHBoxLayout(self.tables_widget)
        self.tables_layout.setContentsMargins(0, 0, 0, 0)
        self.tables_layout.setSpacing(10)
        self.tables_scroll.setWidget(self.tables_widget)
        
        self.add_table_btn = QPushButton("+", self)
        self.add_table_btn.setFixedSize(45, 45)
        self.add_table_btn.setObjectName("PrimaryButton")
        self.add_table_btn.setCursor(Qt.PointingHandCursor)
        self.add_table_btn.setStyleSheet("border-radius: 12px; font-weight: bold; font-size: 18px;")
        self.add_table_btn.clicked.connect(self.add_new_table)
        
        tables_layout.addWidget(self.tables_scroll)
        tables_layout.addWidget(self.add_table_btn)
        left_layout.addLayout(tables_layout)

        # Search Bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("ស្វែងរកម្ហូបអាហារ (Search food name)...")
        self.search_input.setFixedHeight(40)
        self.search_input.textChanged.connect(self.filter_foods)
        
        search_icon = QLabel(self)
        search_icon.setPixmap(get_svg_icon("search", "#64748B", 20).pixmap(20, 20))
        
        self.add_food_btn = QPushButton("+ ម្ហូបថ្មី (Add Food)", self)
        self.add_food_btn.setObjectName("PrimaryButton")
        self.add_food_btn.setFixedHeight(40)
        self.add_food_btn.setCursor(Qt.PointingHandCursor)
        self.add_food_btn.clicked.connect(self.open_add_food_dialog)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_icon)
        search_layout.addWidget(self.add_food_btn)
        left_layout.addLayout(search_layout)

        # Category Scroll Area (Pills)
        cat_scroll = QScrollArea(self)
        cat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        cat_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        cat_scroll.setFixedHeight(45)
        
        self.cat_widget = QWidget()
        self.cat_layout = QHBoxLayout(self.cat_widget)
        self.cat_layout.setContentsMargins(0, 0, 0, 0)
        self.cat_layout.setSpacing(8)
        cat_scroll.setWidget(self.cat_widget)
        cat_scroll.setWidgetResizable(True)
        left_layout.addWidget(cat_scroll)

        # Foods Grid Scroll Area
        self.grid_scroll = QScrollArea(self)
        self.grid_scroll.setWidgetResizable(True)
        
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setContentsMargins(5, 5, 5, 5)
        self.grid_layout.setSpacing(12)
        self.grid_scroll.setWidget(self.grid_widget)
        left_layout.addWidget(self.grid_scroll)

        main_layout.addLayout(left_layout, 3)

        # ==========================================
        # RIGHT PANEL: Cart & Calculations
        # ==========================================
        self.right_panel = QFrame(self)
        self.right_panel.setObjectName("MetricCard")
        self.right_panel.setFixedWidth(430)
        
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(15, 15, 15, 15)
        right_layout.setSpacing(10)

        # Top Order List Info (Table, Staff)
        cart_header = QHBoxLayout()
        cart_title = QLabel("បញ្ជីការបញ្ជាទិញ (Order List)", self.right_panel)
        cart_title.setObjectName("HeaderLabel")
        
        self.selected_table_lbl = QLabel("No Table Selected", self.right_panel)
        self.selected_table_lbl.setStyleSheet("font-weight: bold; color: " + PRIMARY_COLOR + ";")
        self.selected_table_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        
        cart_header.addWidget(cart_title, 1)
        cart_header.addWidget(self.selected_table_lbl)
        right_layout.addLayout(cart_header)

        staff_lbl = QLabel(f"បេឡាករ: {self.current_user.full_name}", self.right_panel)
        staff_lbl.setStyleSheet("color: #FF7A00; font-size: 11px; font-weight: bold;")
        right_layout.addWidget(staff_lbl)

        # Cart Table Widget
        self.cart_table = QTableWidget(self.right_panel)
        self.cart_table.setColumnCount(4)
        self.cart_table.setHorizontalHeaderLabels(["មុខម្ហូប (Food)", "ចំនួន (Qty)", "តម្លៃ (Price)", "លុប"])
        self.cart_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.cart_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.cart_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.cart_table.verticalHeader().setVisible(False)
        self.cart_table.verticalHeader().setDefaultSectionSize(42)
        self.cart_table.setEditTriggers(QTableWidget.NoEditTriggers)
        right_layout.addWidget(self.cart_table, 1)

        # Bottom Totals Container
        totals_frame = QFrame(self.right_panel)
        totals_frame.setStyleSheet("border-top: 1px solid #334155; padding-top: 10px;")
        totals_layout = QVBoxLayout(totals_frame)
        totals_layout.setContentsMargins(0, 0, 0, 0)
        totals_layout.setSpacing(6)

        # Discount & Tax Controls
        # Discount & Tax Controls
        tax_discount_layout = QHBoxLayout()
        tax_discount_layout.addWidget(QLabel("បញ្ចុះតម្លៃ(Disc):"))
        self.discount_spin = QDoubleSpinBox(self.right_panel)
        self.discount_spin.setRange(0, 100)
        self.discount_spin.setSuffix(" %")
        self.discount_spin.setDecimals(0)
        self.discount_spin.setFixedWidth(60)
        self.discount_spin.valueChanged.connect(self.calculate_totals)
        tax_discount_layout.addWidget(self.discount_spin)
        
        tax_discount_layout.addSpacing(10)
        
        tax_discount_layout.addWidget(QLabel("អាករ(VAT):"))
        self.tax_spin = QDoubleSpinBox(self.right_panel)
        self.tax_spin.setRange(0, 100)
        self.tax_spin.setSuffix(" %")
        self.tax_spin.setDecimals(0)
        self.tax_spin.setValue(float(Setting.get("tax_rate", 10)))
        self.tax_spin.setFixedWidth(60)
        self.tax_spin.valueChanged.connect(self.calculate_totals)
        tax_discount_layout.addWidget(self.tax_spin)
        
        totals_layout.addLayout(tax_discount_layout)

        # Calculation Lines
        subtotal_row = QHBoxLayout()
        subtotal_row.addWidget(QLabel("សរុប (Subtotal):"))
        self.subtotal_lbl = QLabel("0៛", self.right_panel)
        self.subtotal_lbl.setAlignment(Qt.AlignRight)
        subtotal_row.addWidget(self.subtotal_lbl)
        totals_layout.addLayout(subtotal_row)

        discount_row = QHBoxLayout()
        discount_row.addWidget(QLabel("បញ្ចុះតម្លៃ (Discount):"))
        self.discount_val_lbl = QLabel("-0៛", self.right_panel)
        self.discount_val_lbl.setAlignment(Qt.AlignRight)
        discount_row.addWidget(self.discount_val_lbl)
        totals_layout.addLayout(discount_row)

        tax_row = QHBoxLayout()
        self.tax_row_label = QLabel("អាករ ១០% (VAT 10%):")
        tax_row.addWidget(self.tax_row_label)
        self.tax_lbl = QLabel("0៛", self.right_panel)
        self.tax_lbl.setAlignment(Qt.AlignRight)
        tax_row.addWidget(self.tax_lbl)
        totals_layout.addLayout(tax_row)

        grand_total_row = QHBoxLayout()
        grand_title = QLabel("ត្រូវទូទាត់ (Grand Total):")
        grand_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.grand_total_lbl = QLabel("0៛", self.right_panel)
        self.grand_total_lbl.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {PRIMARY_COLOR};")
        self.grand_total_lbl.setAlignment(Qt.AlignRight)
        grand_total_row.addWidget(grand_title)
        grand_total_row.addWidget(self.grand_total_lbl)
        totals_layout.addLayout(grand_total_row)

        usd_total_row = QHBoxLayout()
        usd_total_row.addWidget(QLabel("សមមូល USD (Rate: 4,100):"))
        self.usd_total_lbl = QLabel("$0.00", self.right_panel)
        self.usd_total_lbl.setStyleSheet("color: #64748B;")
        self.usd_total_lbl.setAlignment(Qt.AlignRight)
        usd_total_row.addWidget(self.usd_total_lbl)
        totals_layout.addLayout(usd_total_row)

        # Checkout Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.cancel_btn = QPushButton("លុបចោល", self.right_panel)
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.clear_cart)
        
        self.print_btn = QPushButton("បោះពុម្ព (PDF)", self.right_panel)
        self.print_btn.setObjectName("SuccessButton")
        self.print_btn.setCursor(Qt.PointingHandCursor)
        self.print_btn.clicked.connect(self.print_draft_receipt)
        
        self.pay_btn = QPushButton("គិតលុយ (Pay)", self.right_panel)
        self.pay_btn.setObjectName("PrimaryButton")
        self.pay_btn.setCursor(Qt.PointingHandCursor)
        self.pay_btn.clicked.connect(self.open_payment_dialog)

        btn_layout.addWidget(self.cancel_btn, 1)
        btn_layout.addWidget(self.print_btn, 2)
        btn_layout.addWidget(self.pay_btn, 2)
        totals_layout.addLayout(btn_layout)

        right_layout.addWidget(totals_frame)
        main_layout.addWidget(self.right_panel)

    @property
    def cart(self):
        if self.active_table_id not in self.table_carts:
            self.table_carts[self.active_table_id] = {}
        return self.table_carts[self.active_table_id]

    @cart.setter
    def cart(self, value):
        self.table_carts[self.active_table_id] = value

    def load_tables(self):
        self.table_buttons_map = {}
        while self.tables_layout.count():
            item = self.tables_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        self.tables = Table.get_all()
        if not self.tables:
            return
            
        if self.active_table_id is None:
            self.active_table_id = self.tables[0].id
            
        for table in self.tables:
            btn = QPushButton(table.name, self.tables_widget)
            btn.setFixedSize(90, 45)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setContextMenuPolicy(Qt.CustomContextMenu)
            
            # Styling for table buttons with hover and active state
            is_active = (table.id == self.active_table_id)
            if is_active:
                btn.setStyleSheet(f"background-color: rgba(255, 122, 0, 0.1); border: 2px solid {PRIMARY_COLOR}; color: {PRIMARY_COLOR}; border-radius: 12px; font-weight: bold;")
                self.selected_table_lbl.setText(table.name)
            else:
                btn.setStyleSheet("QPushButton { background-color: #334155; color: #F8FAFC; border: 1px solid #475569; border-radius: 12px; font-weight: bold; } QPushButton:hover { background-color: #475569; }")
            
            btn.clicked.connect(lambda checked, t_id=table.id: self.select_table(t_id))
            btn.customContextMenuRequested.connect(lambda pos, t=table: self.show_table_context_menu(pos, t))
            
            self.table_buttons_map[table.id] = btn
            self.tables_layout.addWidget(btn)
            
        self.tables_layout.addStretch()
        self.update_cart_ui()
        self.calculate_totals()

    def select_table(self, table_id):
        self.active_table_id = table_id
        self.load_tables() # Re-render to update active styling

    def show_table_context_menu(self, pos, table):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: #1E293B; color: white; border: 1px solid #334155; border-radius: 8px; padding: 5px; } QMenu::item:selected { background-color: #334155; border-radius: 4px; }")
        
        add_action = menu.addAction("➕ Add New Table")
        rename_action = menu.addAction("✏️ Rename Table")
        delete_action = menu.addAction("🗑️ Delete Table")
        
        action = menu.exec_(self.sender().mapToGlobal(pos))
        if action == add_action:
            self.add_new_table()
        elif action == rename_action:
            self.rename_table(table)
        elif action == delete_action:
            self.delete_table(table)

    def add_new_table(self):
        name, ok = QInputDialog.getText(self, "Add Table", "Enter new table name:")
        if ok and name.strip():
            try:
                new_id = Table.create(name.strip())
                self.active_table_id = new_id
                self.load_tables()
            except ValueError as e:
                ToastNotification.show_message(self, str(e), "danger")

    def rename_table(self, table):
        name, ok = QInputDialog.getText(self, "Rename Table", "Enter new name for table:", text=table.name)
        if ok and name.strip():
            try:
                Table.update(table.id, name.strip())
                self.load_tables()
            except ValueError as e:
                ToastNotification.show_message(self, str(e), "danger")

    def delete_table(self, table):
        # Check if table has active items in its cart
        if table.id in self.table_carts and self.table_carts[table.id]:
            QMessageBox.warning(self, "Cannot Delete", f"Cannot delete '{table.name}' because it has active orders.")
            return
            
        reply = QMessageBox.question(self, "Delete Table", f"Are you sure you want to delete '{table.name}'?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            Table.delete(table.id)
            if self.active_table_id == table.id:
                self.active_table_id = None
            self.load_tables()

    def load_categories(self):
        # Clear category pills layout
        while self.cat_layout.count():
            item = self.cat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Add "All" Pill
        all_btn = QPushButton("ទាំងអស់ (All)", self.cat_widget)
        all_btn.setObjectName("CategoryPill")
        all_btn.setProperty("active", True)
        all_btn.setCursor(Qt.PointingHandCursor)
        all_btn.clicked.connect(lambda: self.select_category(None, all_btn))
        self.cat_layout.addWidget(all_btn)

        # Add DB Categories
        categories = Category.get_all()
        for cat in categories:
            btn = QPushButton(cat.name.replace("&", "&&"), self.cat_widget)
            btn.setObjectName("CategoryPill")
            btn.setProperty("active", False)
            btn.setCursor(Qt.PointingHandCursor)
            # Bind closure
            btn.clicked.connect(lambda checked=False, c_id=cat.id, b=btn: self.select_category(c_id, b))
            self.cat_layout.addWidget(btn)

        self.cat_layout.addStretch()

    def select_category(self, category_id, button):
        # Update pills styling
        for i in range(self.cat_layout.count() - 1): # Exclude stretch
            item = self.cat_layout.itemAt(i)
            if item and item.widget():
                item.widget().setProperty("active", False)
                item.widget().setStyle(item.widget().style()) # refresh QSS stylesheet
                
        button.setProperty("active", True)
        button.setStyle(button.style())
        
        self.active_category_id = category_id
        self.load_foods()

    def load_foods(self, search_query=""):
        # Clear grid layout
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Query items
        if search_query:
            foods = Food.search(search_query, self.active_category_id)
        else:
            if self.active_category_id is not None:
                foods = Food.get_by_category(self.active_category_id)
            else:
                foods = Food.get_all()

        # Place cards into grid (3 columns default, dynamically scaled)
        # Note: A smarter resize-based column arrangement could be coded. For simplicity and robustness, we use 3 columns.
        cols = 3
        for idx, food in enumerate(foods):
            card = FoodCard(food, self.grid_widget)
            card.add_clicked.connect(self.add_to_cart)
            card.edit_clicked.connect(self.edit_food)
            
            r = idx // cols
            c = idx % cols
            self.grid_layout.addWidget(card, r, c)
            
        # Add spacer at bottom to align things top
        self.grid_layout.setRowStretch(self.grid_layout.rowCount(), 1)

    def filter_foods(self):
        query = self.search_input.text().strip()
        self.load_foods(query)

    def open_add_food_dialog(self):
        from restaurant_pos.views.menu_view import FoodFormDialog
        dialog = FoodFormDialog(None, self)
        if dialog.exec() == QDialog.Accepted:
            self.load_foods()
            self.load_categories()

    def edit_food(self, food_id):
        food = Food.get_by_id(food_id)
        if not food:
            return
            
        from restaurant_pos.views.menu_view import FoodFormDialog
        dialog = FoodFormDialog(food, self)
        if dialog.exec() == QDialog.Accepted:
            self.load_foods()
            # If the food item is currently in the cart, update its details in the cart as well
            if food_id in self.cart:
                updated_food = Food.get_by_id(food_id)
                self.cart[food_id]['food'] = updated_food
                self.update_cart_ui()
                self.calculate_totals()

    def add_to_cart(self, food_id):
        food = Food.get_by_id(food_id)
        if not food:
            return

        if food_id in self.cart:
            qty = self.cart[food_id]['quantity']
            # Check stock
            if food.stock_quantity != -1 and qty + 1 > food.stock_quantity:
                ToastNotification.show_message(self, f"ស្តុកទំនិញ '{food.name}' មានមិនគ្រប់គ្រាន់ទេ!", "danger")
                return
            self.cart[food_id]['quantity'] += 1
        else:
            self.cart[food_id] = {'food': food, 'quantity': 1}

        self.update_cart_ui()
        self.calculate_totals()

    def remove_from_cart(self, food_id):
        if food_id in self.cart:
            del self.cart[food_id]
        self.update_cart_ui()
        self.calculate_totals()

    def change_quantity(self, food_id, delta):
        if food_id in self.cart:
            new_qty = self.cart[food_id]['quantity'] + delta
            if new_qty <= 0:
                self.remove_from_cart(food_id)
            else:
                # Check stock limit
                food = self.cart[food_id]['food']
                if food.stock_quantity != -1 and new_qty > food.stock_quantity:
                    ToastNotification.show_message(self, f"ស្តុកទំនិញ '{food.name}' មានមិនគ្រប់គ្រាន់ទេ!", "danger")
                    return
                self.cart[food_id]['quantity'] = new_qty
                self.update_cart_ui()
                self.calculate_totals()

    def update_cart_ui(self):
        self.cart_table.setRowCount(len(self.cart))
        self.refresh_table_badges()
        
        for idx, (food_id, item) in enumerate(self.cart.items()):
            food = item['food']
            qty = item['quantity']

            # Item name
            name_item = QTableWidgetItem(food.name)
            font = QFont()
            font.setBold(True)
            name_item.setFont(font)
            self.cart_table.setItem(idx, 0, name_item)

            # Quantity panel with +/- triggers
            qty_widget = QWidget()
            qty_layout = QHBoxLayout(qty_widget)
            qty_layout.setContentsMargins(0, 0, 0, 0)
            qty_layout.setSpacing(4)

            minus_btn = QPushButton("-")
            minus_btn.setFixedSize(20, 20)
            minus_btn.setStyleSheet("border-radius: 10px; font-weight: bold; background-color: #E2E8F0; color: #1E293B; border: none;")
            minus_btn.clicked.connect(lambda checked=False, f_id=food_id: self.change_quantity(f_id, -1))
            
            qty_val = QLabel(str(qty))
            qty_val.setFont(font)
            qty_val.setMinimumWidth(15)
            qty_val.setAlignment(Qt.AlignCenter)
            
            plus_btn = QPushButton("+")
            plus_btn.setFixedSize(20, 20)
            plus_btn.setStyleSheet("border-radius: 10px; font-weight: bold; background-color: #E2E8F0; color: #1E293B; border: none;")
            plus_btn.clicked.connect(lambda checked=False, f_id=food_id: self.change_quantity(f_id, 1))

            qty_layout.addWidget(minus_btn)
            qty_layout.addWidget(qty_val)
            qty_layout.addWidget(plus_btn)
            self.cart_table.setCellWidget(idx, 1, qty_widget)

            # Subtotal price
            item_total = food.price * qty
            sub_item = QTableWidgetItem(format_khr(item_total))
            sub_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.cart_table.setItem(idx, 2, sub_item)

            # Delete button
            del_btn = QPushButton()
            del_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 14))
            del_btn.setFixedSize(24, 24)
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FEE2E2; border-radius: 4px; }")
            del_btn.clicked.connect(lambda checked=False, f_id=food_id: self.remove_from_cart(f_id))
            self.cart_table.setCellWidget(idx, 3, del_btn)

    def refresh_table_badges(self):
        if not hasattr(self, 'table_buttons_map'):
            return
        
        for t_id, btn in self.table_buttons_map.items():
            badge = btn.findChild(QLabel, "BadgeLabel")
            total_qty = 0
            if t_id in self.table_carts:
                total_qty = sum(item['quantity'] for item in self.table_carts[t_id].values())
                
            if total_qty > 0:
                if not badge:
                    badge = QLabel(str(total_qty), btn)
                    badge.setObjectName("BadgeLabel")
                    badge.setFixedSize(20, 20)
                    badge.setAlignment(Qt.AlignCenter)
                    badge.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; border-radius: 10px; font-weight: bold; font-size: 10px; border: none;")
                    badge.move(btn.width() - badge.width() - 2, 2)
                    badge.show()
                else:
                    badge.setText(str(total_qty))
                    badge.show()
            else:
                if badge:
                    badge.hide()

    def calculate_totals(self):
        subtotal = sum(item['food'].price * item['quantity'] for item in self.cart.values())
        discount_pct = self.discount_spin.value()
        discount_val = subtotal * (discount_pct / 100.0)
        
        # Dynamic tax rate from UI
        tax_rate = self.tax_spin.value()
        tax_val = (subtotal - discount_val) * (tax_rate / 100.0)
        grand_total = subtotal - discount_val + tax_val

        self.subtotal_lbl.setText(format_khr(subtotal))
        self.discount_val_lbl.setText(f"-{format_khr(discount_val)}")
        
        # Update tax row label based on spinbox
        tax_pct = int(tax_rate) if tax_rate.is_integer() else tax_rate
        self.tax_row_label.setText(f"អាករ {tax_pct}% (VAT):")
        self.tax_lbl.setText(format_khr(tax_val))
        self.grand_total_lbl.setText(format_khr(grand_total))
        
        # USD Conversion rate (default 4,100)
        rate = float(Setting.get("exchange_rate", 4100))
        usd_val = grand_total / rate
        self.usd_total_lbl.setText(format_usd(usd_val))

        # Store calculations for checkout use
        self.totals = {
            'subtotal': subtotal,
            'discount': discount_val,
            'tax': tax_val,
            'grand_total': grand_total
        }

    def clear_cart(self):
        self.cart = {}
        self.discount_spin.blockSignals(True)
        self.tax_spin.blockSignals(True)
        self.discount_spin.setValue(0)
        self.tax_spin.setValue(float(Setting.get("tax_rate", 10)))
        self.discount_spin.blockSignals(False)
        self.tax_spin.blockSignals(False)
        self.update_cart_ui()
        self.calculate_totals()

    def open_payment_dialog(self):
        if not self.cart:
            ToastNotification.show_message(self, "មិនទាន់មានទំនិញក្នុងកន្ត្រកទេ!", "warning")
            return

        dialog = PaymentDialog(self.totals['grand_total'], self)
        if dialog.exec() == QDialog.Accepted:
            # Complete checkout and save
            payment_method = dialog.selected_payment_method
            
            cart_items = [
                {
                    'food_id': food_id,
                    'quantity': item['quantity'],
                    'price': item['food'].price
                } for food_id, item in self.cart.items()
            ]
            
            try:
                table_num = self.selected_table_lbl.text().replace("Table ", "")
                
                # Create Order transaction
                order_id, order_number = Order.create(
                    table_number=table_num,
                    user_id=self.current_user.id,
                    subtotal=self.totals['subtotal'],
                    discount=self.totals['discount'],
                    tax=self.totals['tax'],
                    grand_total=self.totals['grand_total'],
                    payment_method=payment_method,
                    cart_items=cart_items
                )
                
                ToastNotification.show_message(self, f"ការលក់ទទួលបានជោគជ័យ! (#{order_number})", "success")
                
                # Render Receipt PDF in receipts folder
                ReceiptPrintService.print_to_pdf(order_id)
                
                self.clear_cart()
                self.load_foods() # reload cards to update stock counts visual indicators
                self.order_completed.emit()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")


    def print_draft_receipt(self):
        if not self.cart:
            ToastNotification.show_message(self, "មិនទាន់មានទំនិញក្នុងកន្ត្រកទេ!", "warning")
            return
            
        try:
            table_num = self.selected_table_lbl.text().replace("Table ", "")
            
            cart_items = [
                {
                    'name': item['food'].name,
                    'qty': item['quantity'],
                    'price': format_khr(item['food'].price),
                    'total': format_khr(item['quantity'] * item['food'].price)
                } for food_id, item in self.cart.items()
            ]
            
            from datetime import datetime
            data = {
                'store_name': Setting.get("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)"),
                'store_phone': Setting.get("restaurant_phone", "012 999 888"),
                'store_address': Setting.get("restaurant_address", "Phnom Penh, Cambodia"),
                'receipt_number': 'DRAFT',
                'table_number': table_num,
                'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'cashier_name': self.current_user.full_name,
                'items': cart_items,
                'subtotal': format_khr(self.totals['subtotal']),
                'discount': format_khr(self.totals['discount']),
                'tax': format_khr(self.totals['tax']),
                'grand_total': format_khr(self.totals['grand_total']),
                'payment_method': 'PENDING'
            }
            
            # Determine width from settings
            printer_size = Setting.get("printer_width", "80mm")
            width_mm = 80 if printer_size == "80mm" else 58
            
            ReceiptPrintService.generate_draft_receipt(data)
            ToastNotification.show_message(self, "កំពុងបើកវិក្កយបត្រ (Opening PDF)...", "success")
        except Exception as e:
            ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")

# ==========================================
# SUB-COMPONENT: Checkout Dialog
# ==========================================
class PaymentDialog(QDialog):
    def __init__(self, amount, parent=None):
        super().__init__(parent)
        self.amount = amount
        self.selected_payment_method = "Cash"
        
        self.setWindowTitle("ទូទាត់ប្រាក់ (Checkout / Payment)")
        self.setFixedWidth(500)
        self.setup_ui()

    def setup_ui(self):
        # Standard QSS from Setting / Theme so QDialog background matches dark or light mode
        from restaurant_pos.utils.style import get_stylesheet, BG_DARK_MAIN, BG_LIGHT_MAIN
        theme = Setting.get("theme", "dark")
        bg_color = BG_DARK_MAIN if theme == "dark" else BG_LIGHT_MAIN
        self.setStyleSheet(get_stylesheet(theme) + f"\nPaymentDialog {{ background-color: {bg_color}; }}")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        # Amount Header
        title = QLabel("ចំនួនទឹកប្រាក់ត្រូវបង់ (Total Due)")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 14px; color: #64748B;")
        layout.addWidget(title)

        amount_lbl = QLabel(format_khr(self.amount))
        amount_lbl.setAlignment(Qt.AlignCenter)
        amount_lbl.setStyleSheet(f"font-size: 32px; font-weight: bold; color: {PRIMARY_COLOR};")
        layout.addWidget(amount_lbl)
        
        usd_lbl = QLabel(f"សមមូល USD: {format_usd(self.amount / 4100)}")
        usd_lbl.setAlignment(Qt.AlignCenter)
        usd_lbl.setStyleSheet("font-size: 14px; color: #64748B; margin-bottom: 10px;")
        layout.addWidget(usd_lbl)

        # Payment Methods Tabs
        method_layout = QHBoxLayout()
        
        self.cash_btn = QPushButton("លុយសុទ្ធ\n(Cash)", self)
        self.cash_btn.setFixedSize(130, 60)
        self.cash_btn.setObjectName("PrimaryButton") # Active by default
        self.cash_btn.setCursor(Qt.PointingHandCursor)
        self.cash_btn.clicked.connect(lambda: self.set_payment_method("Cash"))
        
        self.aba_btn = QPushButton("ស្កេន ABA QR\n(ABA Pay)", self)
        self.aba_btn.setFixedSize(130, 60)
        self.aba_btn.setCursor(Qt.PointingHandCursor)
        self.aba_btn.clicked.connect(lambda: self.set_payment_method("ABA"))
        
        self.card_btn = QPushButton("កាតឥណទាន\n(Card)", self)
        self.card_btn.setFixedSize(130, 60)
        self.card_btn.setCursor(Qt.PointingHandCursor)
        self.card_btn.clicked.connect(lambda: self.set_payment_method("Card"))
        
        method_layout.addWidget(self.cash_btn)
        method_layout.addWidget(self.aba_btn)
        method_layout.addWidget(self.card_btn)
        layout.addLayout(method_layout)

        # Center Stack of details
        self.detail_frame = QFrame(self)
        self.detail_frame.setObjectName("MetricCard")
        self.detail_layout = QVBoxLayout(self.detail_frame)
        self.detail_layout.setContentsMargins(15, 15, 15, 15)
        self.detail_layout.setSpacing(10)
        layout.addWidget(self.detail_frame)

        # Initialize to Cash View
        self.show_cash_view()

        # Action Buttons
        actions = QHBoxLayout()
        self.close_btn = QPushButton("បិទ (Close)", self)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.clicked.connect(self.reject)
        
        self.submit_btn = QPushButton("ទូទាត់រួចរាល់ (Submit)", self)
        self.submit_btn.setObjectName("SuccessButton")
        self.submit_btn.setCursor(Qt.PointingHandCursor)
        self.submit_btn.clicked.connect(self.accept)
        
        actions.addWidget(self.close_btn, 1)
        actions.addWidget(self.submit_btn, 2)
        layout.addLayout(actions)

    def set_payment_method(self, method):
        self.selected_payment_method = method
        
        # Reset buttons styles
        is_dark = "dark" in self.styleSheet().lower()
        active_style = f"background-color: {PRIMARY_COLOR}; color: white; border: none; font-weight: bold; border-radius: 8px;"
        inactive_style = f"background-color: {'#334155' if is_dark else '#E2E8F0'}; color: {'#F8FAFC' if is_dark else '#1E293B'}; border: 1px solid {'#475569' if is_dark else '#CBD5E1'}; border-radius: 8px;"
        
        self.cash_btn.setStyleSheet(active_style if method == "Cash" else inactive_style)
        self.aba_btn.setStyleSheet(active_style if method == "ABA" else inactive_style)
        self.card_btn.setStyleSheet(active_style if method == "Card" else inactive_style)

        # Clean detail view layout
        while self.detail_layout.count():
            item = self.detail_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if method == "Cash":
            self.show_cash_view()
        elif method == "ABA":
            self.show_aba_view()
        else:
            self.show_card_view()

    def show_cash_view(self):
        # Riel Input Row
        riel_lay = QHBoxLayout()
        riel_lay.addWidget(QLabel("លុយសុទ្ធទទួលបាន ៛ (Cash KHR):"))
        self.riel_input = QLineEdit(self.detail_frame)
        self.riel_input.setPlaceholderText("ឧ. 100000")
        self.riel_input.textChanged.connect(self.calculate_change)
        riel_lay.addWidget(self.riel_input)
        self.detail_layout.addLayout(riel_lay)

        # USD Input Row
        usd_lay = QHBoxLayout()
        usd_lay.addWidget(QLabel("លុយសុទ្ធទទួលបាន $ (Cash USD):"))
        self.usd_input = QLineEdit(self.detail_frame)
        self.usd_input.setPlaceholderText("ឧ. 20")
        self.usd_input.textChanged.connect(self.calculate_change)
        usd_lay.addWidget(self.usd_input)
        self.detail_layout.addLayout(usd_lay)

        # Change Row
        change_lay = QHBoxLayout()
        change_lbl = QLabel("លុយអាប់សរុប (Change Due):")
        change_lbl.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.change_val = QLabel("0៛", self.detail_frame)
        self.change_val.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {SUCCESS_COLOR};")
        self.change_val.setAlignment(Qt.AlignRight)
        change_lay.addWidget(change_lbl)
        change_lay.addWidget(self.change_val)
        self.detail_layout.addLayout(change_lay)

        # USD Change Row
        usd_change_lay = QHBoxLayout()
        usd_change_lbl = QLabel("លុយអាប់ជាដុល្លារ (Change USD):")
        self.usd_change_val = QLabel("$0.00", self.detail_frame)
        self.usd_change_val.setStyleSheet("color: #64748B;")
        self.usd_change_val.setAlignment(Qt.AlignRight)
        usd_change_lay.addWidget(usd_change_lbl)
        usd_change_lay.addWidget(self.usd_change_val)
        self.detail_layout.addLayout(usd_change_lay)

    def calculate_change(self):
        try:
            khr_in = float(self.riel_input.text().strip()) if self.riel_input.text().strip() else 0
        except ValueError:
            khr_in = 0
            
        try:
            usd_in = float(self.usd_input.text().strip()) if self.usd_input.text().strip() else 0
        except ValueError:
            usd_in = 0

        total_received = khr_in + (usd_in * 4100)
        change = total_received - self.amount

        if change > 0:
            self.change_val.setText(format_khr(change))
            self.usd_change_val.setText(format_usd(change / 4100))
        else:
            self.change_val.setText("0៛")
            self.usd_change_val.setText("$0.00")

    def show_aba_view(self):
        # Renders a mock QR frame
        aba_msg = QLabel("សូមស្កេន ABA QR code ដើម្បីទូទាត់ប្រាក់")
        aba_msg.setStyleSheet("font-weight: bold; text-align: center;")
        aba_msg.setAlignment(Qt.AlignCenter)
        self.detail_layout.addWidget(aba_msg)

        qr_placeholder = QLabel(self.detail_frame)
        qr_placeholder.setFixedSize(140, 140)
        qr_placeholder.setAlignment(Qt.AlignCenter)
        
        # Draw a beautiful mock QR-looking gradient icon inside
        # Using painter to construct a clean scan box simulation
        pix = QPixmap(140, 140)
        pix.fill(QColor("#005D8E")) # ABA Blue color
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Border
        painter.setPen(QPen(QColor("#FFFFFF"), 3))
        painter.drawRoundedRect(5, 5, 130, 130, 10, 10)
        
        # Center QR code icon or drawing
        painter.setPen(QPen(QColor("#FFFFFF"), 2))
        painter.setFont(get_khmer_font(12, QFont.Bold))
        painter.drawText(0, 0, 140, 110, Qt.AlignCenter, "ABA PAY")
        painter.setFont(get_khmer_font(8))
        painter.drawText(0, 0, 140, 170, Qt.AlignCenter, f"៛{int(self.amount):,}")
        painter.end()

        qr_placeholder.setPixmap(pix)
        self.detail_layout.addWidget(qr_placeholder, 0, Qt.AlignCenter)

    def show_card_view(self):
        card_lbl = QLabel("សូមប្រើម៉ាស៊ីនកាតឥណទាន (POS Terminal)")
        card_lbl.setStyleSheet("font-weight: bold;")
        card_lbl.setAlignment(Qt.AlignCenter)
        self.detail_layout.addWidget(card_lbl)

        card_sub = QLabel("គាំទ្រ Visa, Mastercard, UnionPay, & JCB\n\nរង់ចាំការបញ្ជាក់ប្រតិបត្តិការពីឧបករណ៍កាត...")
        card_sub.setStyleSheet("color: #64748B; font-size: 12px;")
        card_sub.setAlignment(Qt.AlignCenter)
        card_sub.setWordWrap(True)
        self.detail_layout.addWidget(card_sub)
