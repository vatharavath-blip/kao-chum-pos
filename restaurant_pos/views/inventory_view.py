from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QComboBox, QDoubleSpinBox, QDialog, QFrame, QGridLayout, 
                             QMessageBox, QAbstractItemView)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from restaurant_pos.models.inventory import InventoryItem
from restaurant_pos.views.widgets.toast import ToastNotification
from restaurant_pos.utils.style import get_svg_icon, PRIMARY_COLOR, DANGER_COLOR, SUCCESS_COLOR
from restaurant_pos.utils.helpers import format_khr

class InventoryView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.refresh_table()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Header Title
        title_lbl = QLabel("ការគ្រប់គ្រងស្តុក (Inventory Management)")
        title_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")
        main_layout.addWidget(title_lbl)

        # Top Bar (Search & Actions)
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("ស្វែងរក... (Search items)")
        self.search_input.setFixedHeight(40)
        self.search_input.textChanged.connect(self.refresh_table)

        self.cat_filter = QComboBox(self)
        self.cat_filter.addItems(["ទាំងអស់ (All)", "សាច់", "បន្លែរ", "គ្រឿងទេស", "ភេសជ្ជៈ", "+ផ្សេង"])
        self.cat_filter.setFixedHeight(40)
        self.cat_filter.setFixedWidth(150)
        self.cat_filter.currentTextChanged.connect(self.refresh_table)

        self.add_btn = QPushButton("+ បន្ថែមថ្មី (Add Item)", self)
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.setFixedHeight(40)
        self.add_btn.setCursor(Qt.PointingHandCursor)
        self.add_btn.clicked.connect(self.open_add_dialog)

        self.edit_btn = QPushButton("កែប្រែ (Edit)", self)
        self.edit_btn.setIcon(get_svg_icon("edit", PRIMARY_COLOR, 18))
        self.edit_btn.setFixedHeight(40)
        self.edit_btn.setCursor(Qt.PointingHandCursor)
        self.edit_btn.clicked.connect(self.open_edit_dialog)

        self.del_btn = QPushButton("លុប (Delete)", self)
        self.del_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 18))
        self.del_btn.setFixedHeight(40)
        self.del_btn.setCursor(Qt.PointingHandCursor)
        self.del_btn.clicked.connect(self.delete_item)

        top_bar.addWidget(self.search_input, 1)
        top_bar.addWidget(self.cat_filter)
        top_bar.addWidget(self.edit_btn)
        top_bar.addWidget(self.del_btn)
        top_bar.addWidget(self.add_btn)

        main_layout.addLayout(top_bar)

        # Table Widget
        self.table = QTableWidget(self)
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "ឈ្មោះ (Name)", "ប្រភេទ (Category)", 
            "ចំនួន (Qty)", "តម្លៃទិញ (Purchase)", "តម្លៃលក់ (Selling)", "ស្ថានភាព", "សរុបដើមទុន"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        
        main_layout.addWidget(self.table)

    def refresh_table(self):
        items = InventoryItem.get_all()
        
        # Filter
        search_q = self.search_input.text().lower()
        filter_cat = self.cat_filter.currentText()
        if filter_cat != "ទាំងអស់ (All)":
            items = [i for i in items if i.category == filter_cat]
        if search_q:
            items = [i for i in items if search_q in i.name.lower()]

        self.table.setRowCount(len(items))

        total_capital = 0

        for row, item in enumerate(items):
            id_item = QTableWidgetItem(str(item.id))
            id_item.setData(Qt.UserRole, item.id)
            id_item.setTextAlignment(Qt.AlignCenter)
            
            name_item = QTableWidgetItem(item.name)
            cat_item = QTableWidgetItem(item.category)
            cat_item.setTextAlignment(Qt.AlignCenter)
            
            qty_item = QTableWidgetItem(str(item.quantity))
            qty_item.setTextAlignment(Qt.AlignCenter)
            
            purch_item = QTableWidgetItem(format_khr(item.purchase_price))
            purch_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            sell_item = QTableWidgetItem(format_khr(item.selling_price))
            sell_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            status_item = QTableWidgetItem("Active" if item.status == 'active' else "Inactive")
            status_item.setTextAlignment(Qt.AlignCenter)
            if item.status == 'active':
                status_item.setForeground(QColor(SUCCESS_COLOR))
            else:
                status_item.setForeground(QColor(DANGER_COLOR))

            # Calculate Capital
            capital = item.quantity * item.purchase_price
            total_capital += capital
            cap_item = QTableWidgetItem(format_khr(capital))
            cap_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            self.table.setItem(row, 0, id_item)
            self.table.setItem(row, 1, name_item)
            self.table.setItem(row, 2, cat_item)
            self.table.setItem(row, 3, qty_item)
            self.table.setItem(row, 4, purch_item)
            self.table.setItem(row, 5, sell_item)
            self.table.setItem(row, 6, status_item)
            self.table.setItem(row, 7, cap_item)

    def get_selected_item_id(self):
        rows = self.table.selectedItems()
        if rows:
            return self.table.item(rows[0].row(), 0).data(Qt.UserRole)
        return None

    def open_add_dialog(self):
        dialog = InventoryDialog(self)
        if dialog.exec_():
            self.refresh_table()

    def open_edit_dialog(self):
        item_id = self.get_selected_item_id()
        if not item_id:
            ToastNotification.show_toast(self, "Warning", "សូមជ្រើសរើសទំនិញជាមុនសិន!", "warning")
            return
            
        items = InventoryItem.get_all()
        item = next((i for i in items if i.id == item_id), None)
        if not item: return

        dialog = InventoryDialog(self, item)
        if dialog.exec_():
            self.refresh_table()

    def delete_item(self):
        item_id = self.get_selected_item_id()
        if not item_id:
            ToastNotification.show_toast(self, "Warning", "សូមជ្រើសរើសទំនិញជាមុនសិន!", "warning")
            return
            
        reply = QMessageBox.question(self, 'បញ្ជាក់ការលុប (Confirm Delete)',
                                     "តើអ្នកពិតជាចង់លុបស្តុកនេះមែនទេ? (Are you sure?)",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            InventoryItem.delete(item_id)
            ToastNotification.show_toast(self, "Success", "លុបបានជោគជ័យ!", "success")
            self.refresh_table()


class InventoryDialog(QDialog):
    def __init__(self, parent=None, item=None):
        super().__init__(parent)
        self.item = item
        self.setWindowTitle("បន្ថែមស្តុក" if not item else "កែប្រែស្តុក")
        self.setFixedSize(450, 450)
        self.setup_ui()
        if item:
            self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        form_layout = QGridLayout()
        form_layout.setVerticalSpacing(15)

        # Name
        form_layout.addWidget(QLabel("ឈ្មោះ (Name):"), 0, 0)
        self.name_input = QLineEdit()
        self.name_input.setFixedHeight(35)
        form_layout.addWidget(self.name_input, 0, 1)

        # Category
        form_layout.addWidget(QLabel("ប្រភេទ (Category):"), 1, 0)
        self.cat_combo = QComboBox()
        self.cat_combo.addItems(["សាច់", "បន្លែរ", "គ្រឿងទេស", "ភេសជ្ជៈ", "+ផ្សេង"])
        self.cat_combo.setFixedHeight(35)
        form_layout.addWidget(self.cat_combo, 1, 1)

        # Quantity
        form_layout.addWidget(QLabel("ចំនួន (Quantity):"), 2, 0)
        self.qty_input = QDoubleSpinBox()
        self.qty_input.setRange(0, 999999)
        self.qty_input.setDecimals(2)
        self.qty_input.setFixedHeight(35)
        form_layout.addWidget(self.qty_input, 2, 1)

        # Purchase Price
        form_layout.addWidget(QLabel("តម្លៃទិញចូល (Purchase Price):"), 3, 0)
        self.purch_input = QDoubleSpinBox()
        self.purch_input.setRange(0, 99999999)
        self.purch_input.setDecimals(0)
        self.purch_input.setFixedHeight(35)
        form_layout.addWidget(self.purch_input, 3, 1)

        # Selling Price
        form_layout.addWidget(QLabel("តម្លៃលក់ចេញ (Selling Price):"), 4, 0)
        self.sell_input = QDoubleSpinBox()
        self.sell_input.setRange(0, 99999999)
        self.sell_input.setDecimals(0)
        self.sell_input.setFixedHeight(35)
        form_layout.addWidget(self.sell_input, 4, 1)

        layout.addLayout(form_layout)
        layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("រក្សាទុក (Save)")
        save_btn.setObjectName("PrimaryButton")
        save_btn.setFixedHeight(40)
        save_btn.clicked.connect(self.save)
        
        cancel_btn = QPushButton("បោះបង់ (Cancel)")
        cancel_btn.setFixedHeight(40)
        cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def load_data(self):
        self.name_input.setText(self.item.name)
        self.cat_combo.setCurrentText(self.item.category)
        self.qty_input.setValue(self.item.quantity)
        self.purch_input.setValue(self.item.purchase_price)
        self.sell_input.setValue(self.item.selling_price)

    def save(self):
        name = self.name_input.text().strip()
        cat = self.cat_combo.currentText()
        qty = self.qty_input.value()
        purch = self.purch_input.value()
        sell = self.sell_input.value()

        if not name:
            ToastNotification.show_toast(self, "Error", "សូមបញ្ចូលឈ្មោះ!", "danger")
            return

        try:
            if self.item:
                InventoryItem.update(self.item.id, name, cat, qty, purch, sell)
            else:
                InventoryItem.create(name, cat, qty, purch, sell)
            self.accept()
        except Exception as e:
            ToastNotification.show_toast(self, "Error", str(e), "danger")
