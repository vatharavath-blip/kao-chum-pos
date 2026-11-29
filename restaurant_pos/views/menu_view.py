from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QComboBox, QSpinBox, QDialog, QFrame, QFileDialog, QTextEdit, 
                             QMessageBox, QListWidget, QListWidgetItem, QAbstractItemView)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from restaurant_pos.models.food import Food, Category
from restaurant_pos.views.widgets.toast import ToastNotification
from restaurant_pos.utils.style import get_svg_icon, PRIMARY_COLOR, DANGER_COLOR, SUCCESS_COLOR
from restaurant_pos.utils.helpers import format_khr

class MenuView(QWidget):
    menu_updated = pyqtSignal()  # Emitted when foods or categories are added/edited/deleted

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.refresh_all()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # ==========================================
        # LEFT PANEL: Category CRUD
        # ==========================================
        left_panel = QFrame(self)
        left_panel.setObjectName("MetricCard")
        left_panel.setFixedWidth(240)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(15, 15, 15, 15)
        left_layout.setSpacing(10)

        left_layout.addWidget(QLabel("ប្រភេទម្ហូប (Categories)", left_panel))
        
        self.cat_list = QListWidget(left_panel)
        self.cat_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 10px;
                border-bottom: 1px solid #334155;
                border-radius: 6px;
            }
            QListWidget::item:selected {
                background-color: #3F2612;
                color: #FF7A00;
                font-weight: bold;
            }
        """)
        self.cat_list.itemClicked.connect(self.on_category_selected)
        left_layout.addWidget(self.cat_list, 1)

        # Category buttons
        cat_btn_layout = QHBoxLayout()
        self.add_cat_btn = QPushButton("+ បន្ថែម", left_panel)
        self.add_cat_btn.setCursor(Qt.PointingHandCursor)
        self.add_cat_btn.clicked.connect(self.open_add_category_dialog)
        
        self.del_cat_btn = QPushButton("លុប", left_panel)
        self.del_cat_btn.setObjectName("DangerButton")
        self.del_cat_btn.setCursor(Qt.PointingHandCursor)
        self.del_cat_btn.clicked.connect(self.delete_category)

        cat_btn_layout.addWidget(self.add_cat_btn)
        cat_btn_layout.addWidget(self.del_cat_btn)
        left_layout.addLayout(cat_btn_layout)

        main_layout.addWidget(left_panel)

        # ==========================================
        # RIGHT PANEL: Food Listing CRUD
        # ==========================================
        right_layout = QVBoxLayout()
        right_layout.setSpacing(12)

        # Top search and add food row
        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("ស្វែងរកឈ្មោះម្ហូប (Search)...")
        self.search_input.textChanged.connect(self.refresh_foods)
        self.search_input.setFixedHeight(40)
        self.search_input.setMinimumWidth(160)
        
        self.add_food_btn = QPushButton("+ បន្ថែមម្ហូប", self)
        self.add_food_btn.setObjectName("PrimaryButton")
        self.add_food_btn.setFixedHeight(40)
        self.add_food_btn.setCursor(Qt.PointingHandCursor)
        self.add_food_btn.clicked.connect(self.open_add_food_dialog)

        self.edit_food_btn = QPushButton("កែប្រែ", self)
        self.edit_food_btn.setIcon(get_svg_icon("edit", PRIMARY_COLOR, 16))
        self.edit_food_btn.setFixedHeight(40)
        self.edit_food_btn.setCursor(Qt.PointingHandCursor)
        self.edit_food_btn.clicked.connect(self.edit_selected_food)
        
        self.del_food_btn = QPushButton("លុប", self)
        self.del_food_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 16))
        self.del_food_btn.setFixedHeight(40)
        self.del_food_btn.setCursor(Qt.PointingHandCursor)
        self.del_food_btn.clicked.connect(self.delete_selected_food)

        self.del_all_btn = QPushButton("លុបទាំងអស់", self)
        self.del_all_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 16))
        self.del_all_btn.setFixedHeight(40)
        self.del_all_btn.setCursor(Qt.PointingHandCursor)
        self.del_all_btn.setStyleSheet(f"QPushButton {{ border: 1px solid {DANGER_COLOR}; color: {DANGER_COLOR}; background-color: transparent; border-radius: 6px; padding: 6px 10px; font-weight: bold; }} QPushButton:hover {{ background-color: {DANGER_COLOR}; color: white; }}")
        self.del_all_btn.clicked.connect(self.delete_all_foods)

        top_row.addWidget(self.search_input, 1)
        top_row.addWidget(self.edit_food_btn)
        top_row.addWidget(self.del_food_btn)
        top_row.addWidget(self.del_all_btn)
        top_row.addWidget(self.add_food_btn)
        right_layout.addLayout(top_row)

        # Foods table
        self.foods_table = QTableWidget(self)
        self.foods_table.setColumnCount(7)
        self.foods_table.setHorizontalHeaderLabels([
            "ID", "ឈ្មោះម្ហូប (Food)", "ប្រភេទ", 
            "តម្លៃ (Price)", "ស្តុក", "ស្ថានភាព", "សកម្មភាព"
        ])
        self.foods_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.foods_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.foods_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Interactive)
        self.foods_table.setColumnWidth(2, 110)
        self.foods_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.foods_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.foods_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Interactive)
        self.foods_table.setColumnWidth(5, 115)
        self.foods_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.foods_table.verticalHeader().setVisible(False)
        self.foods_table.verticalHeader().setDefaultSectionSize(42)
        self.foods_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.foods_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.foods_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        
        right_layout.addWidget(self.foods_table)
        main_layout.addLayout(right_layout, 3)

    def refresh_all(self):
        self.refresh_categories()
        self.refresh_foods()

    def refresh_categories(self):
        self.cat_list.clear()
        
        # Add All item
        all_item = QListWidgetItem("ទាំងអស់ (All Categories)")
        all_item.setData(Qt.UserRole, None)
        self.cat_list.addItem(all_item)
        self.cat_list.setCurrentRow(0)

        # Add DB Categories
        categories = Category.get_all()
        for cat in categories:
            item = QListWidgetItem(cat.name)
            item.setData(Qt.UserRole, cat.id)
            self.cat_list.addItem(item)

    def on_category_selected(self, item):
        self.refresh_foods()

    def get_selected_category_id(self):
        curr = self.cat_list.currentItem()
        if curr:
            return curr.data(Qt.UserRole)
        return None

    def refresh_foods(self):
        cat_id = self.get_selected_category_id()
        query = self.search_input.text().strip()

        foods = Food.search(query, cat_id)
        self.foods_table.setRowCount(len(foods))

        for idx, f in enumerate(foods):
            id_item = QTableWidgetItem(f"{f.id:04d}")
            id_item.setTextAlignment(Qt.AlignCenter)
            id_item.setData(Qt.UserRole, f.id)
            
            name_item = QTableWidgetItem(f.name)
            cat_item = QTableWidgetItem(f.category_name or "General")
            
            price_item = QTableWidgetItem(format_khr(f.price))
            price_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            stock_text = "គ្មានដែនកំណត់" if f.stock_quantity == -1 else str(f.stock_quantity)
            stock_item = QTableWidgetItem(stock_text)
            stock_item.setTextAlignment(Qt.AlignCenter)
            
            status_text = "លក់ធម្មតា (Available)" if f.status == 'available' else "អស់បណ្តោះអាសន្ន"
            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(Qt.AlignCenter)
            if f.status == 'available':
                status_item.setForeground(QColor(SUCCESS_COLOR))
            else:
                status_item.setForeground(QColor(DANGER_COLOR))

            # Action Buttons: Edit / Delete
            act_widget = QWidget()
            act_layout = QHBoxLayout(act_widget)
            act_layout.setContentsMargins(0, 0, 0, 0)
            act_layout.setSpacing(6)

            edit_btn = QPushButton()
            edit_btn.setIcon(get_svg_icon("edit", PRIMARY_COLOR, 14))
            edit_btn.setFixedSize(26, 26)
            edit_btn.setCursor(Qt.PointingHandCursor)
            edit_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FFE8D6; border-radius: 4px; }")
            edit_btn.clicked.connect(lambda checked=False, food_obj=f: self.open_edit_food_dialog(food_obj))
            
            del_btn = QPushButton()
            del_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 14))
            del_btn.setFixedSize(26, 26)
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FEE2E2; border-radius: 4px; }")
            del_btn.clicked.connect(lambda checked=False, food_id=f.id: self.delete_food(food_id))

            act_layout.addWidget(edit_btn)
            act_layout.addWidget(del_btn)
            
            self.foods_table.setItem(idx, 0, id_item)
            self.foods_table.setItem(idx, 1, name_item)
            self.foods_table.setItem(idx, 2, cat_item)
            self.foods_table.setItem(idx, 3, price_item)
            self.foods_table.setItem(idx, 4, stock_item)
            self.foods_table.setItem(idx, 5, status_item)
            self.foods_table.setCellWidget(idx, 6, act_widget)

    def delete_category(self):
        cat_id = self.get_selected_category_id()
        if cat_id is None:
            ToastNotification.show_message(self, "សូមជ្រើសរើសប្រភេទម្ហូបដើម្បីលុប!", "warning")
            return

        reply = QMessageBox.question(
            self, "បញ្ជាក់ការលុប", 
            "តើអ្នកពិតជាចង់លុបប្រភេទម្ហូបនេះមែនទេ? (មុខម្ហូបនៅក្នុងប្រភេទនេះនឹងត្រូវដាក់ទៅជាគ្មានប្រភេទ)",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                Category.delete(cat_id)
                ToastNotification.show_message(self, "លុបប្រភេទម្ហូបបានជោគជ័យ!", "success")
                self.refresh_all()
                self.menu_updated.emit()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")

    def open_add_category_dialog(self):
        dialog = CategoryFormDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh_categories()
            self.menu_updated.emit()

    def open_add_food_dialog(self):
        dialog = FoodFormDialog(None, self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh_foods()
            self.menu_updated.emit()

    def open_edit_food_dialog(self, food):
        dialog = FoodFormDialog(food, self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh_foods()
            self.menu_updated.emit()

    def delete_food(self, food_id):
        reply = QMessageBox.question(self, "បញ្ជាក់ការលុប", "តើអ្នកពិតជាចង់លុបមុខម្ហូបនេះមែនទេ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                Food.delete(food_id)
                ToastNotification.show_message(self, "លុបមុខម្ហូបបានជោគជ័យ!", "success")
                self.refresh_foods()
                self.menu_updated.emit()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")

    def get_selected_food_ids(self):
        selected_rows = set()
        for item in self.foods_table.selectedItems():
            selected_rows.add(item.row())
            
        ids = []
        for r in selected_rows:
            id_item = self.foods_table.item(r, 0)
            if id_item:
                ids.append(id_item.data(Qt.UserRole))
        return ids

    def edit_selected_food(self):
        food_ids = self.get_selected_food_ids()
        if not food_ids:
            ToastNotification.show_message(self, "សូមជ្រើសរើសមុខម្ហូបក្នុងតារាងជាមុនសិន!", "warning")
            return
        food_id = food_ids[0]
        food_obj = Food.get_by_id(food_id)
        if food_obj:
            self.open_edit_food_dialog(food_obj)

    def delete_selected_food(self):
        food_ids = self.get_selected_food_ids()
        if not food_ids:
            ToastNotification.show_message(self, "សូមជ្រើសរើសមុខម្ហូបក្នុងតារាងជាមុនសិន!", "warning")
            return
        reply = QMessageBox.question(self, "បញ្ជាក់ការលុប", f"តើអ្នកពិតជាចង់លុបមុខម្ហូបចំនួន {len(food_ids)} នេះមែនទេ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                Food.delete_multiple(food_ids)
                ToastNotification.show_message(self, "លុបមុខម្ហូបបានជោគជ័យ!", "success")
                self.refresh_foods()
                self.menu_updated.emit()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")

    def delete_all_foods(self):
        reply = QMessageBox.question(
            self, "បញ្ជាក់ការលុបទាំងអស់", 
            "តើអ្នកពិតជាចង់លុបមុខម្ហូប **ទាំងអស់** មែនទេ?\nទិន្នន័យដែលលុបរួចមិនអាចទាញមកវិញបានទេ។", 
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                Food.delete_all()
                ToastNotification.show_message(self, "លុបមុខម្ហូបទាំងអស់បានជោគជ័យ!", "success")
                self.refresh_foods()
                self.menu_updated.emit()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")


# ==========================================
# SUB-COMPONENTS: Form Dialogs
# ==========================================
class CategoryFormDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("បន្ថែមប្រភេទម្ហូបថ្មី (Add Category)")
        self.setFixedWidth(360)
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(self.parent().styleSheet())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        layout.addWidget(QLabel("ឈ្មោះប្រភេទម្ហូប (Category Name):"))
        self.name_input = QLineEdit(self)
        self.name_input.setPlaceholderText("ឧ. ភេសជ្ជៈត្រជាក់...")
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("ពណ៌នា (Description):"))
        self.desc_input = QTextEdit(self)
        self.desc_input.setPlaceholderText("ពណ៌នាបន្ថែម...")
        self.desc_input.setFixedHeight(80)
        layout.addWidget(self.desc_input)

        # Buttons
        actions = QHBoxLayout()
        
        clear_btn = QPushButton("សម្អាត", self)
        clear_btn.clicked.connect(self.clear_fields)
        
        close_btn = QPushButton("បោះបង់", self)
        close_btn.clicked.connect(self.reject)
        
        save_btn = QPushButton("រក្សាទុក", self)
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self.save)

        actions.addWidget(clear_btn)
        actions.addWidget(close_btn)
        actions.addWidget(save_btn)
        layout.addLayout(actions)

    def clear_fields(self):
        self.name_input.clear()
        self.desc_input.clear()

    def save(self):
        name = self.name_input.text().strip()
        desc = self.desc_input.toPlainText().strip()
        
        if not name:
            QMessageBox.warning(self, "ទិន្នន័យមិនគ្រប់គ្រាន់", "សូមបញ្ចូលឈ្មោះប្រភេទម្ហូប!")
            return
            
        try:
            Category.create(name, desc)
            ToastNotification.show_message(self.parent(), "បង្កើតប្រភេទម្ហូបបានជោគជ័យ!", "success")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "កំហុសឆ្គង", f"មិនអាចបង្កើតប្រភេទម្ហូបបានទេ: {str(e)}")


class FoodFormDialog(QDialog):
    def __init__(self, food=None, parent=None):
        super().__init__(parent)
        self.food = food
        
        self.setWindowTitle("កែប្រែព័ត៌មានមុខម្ហូប" if food else "បន្ថែមមុខម្ហូបថ្មី")
        self.setFixedWidth(400)
        self.setup_ui()
        self.load_categories()
        
        if food:
            self.fill_data()

    def setup_ui(self):
        self.setStyleSheet(self.parent().styleSheet())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        # Category
        layout.addWidget(QLabel("ប្រភេទម្ហូប (Category):"))
        self.cat_combo = QComboBox(self)
        layout.addWidget(self.cat_combo)

        # Name
        layout.addWidget(QLabel("ឈ្មោះមុខម្ហូប (Food Name):"))
        name_lay = QHBoxLayout()
        self.name_input = QLineEdit(self)
        self.name_input.setPlaceholderText("វាយបញ្ចូលឈ្មោះ ឫចុចជ្រើសរើស...")
        self.select_name_btn = QPushButton("ជ្រើសរើសបញ្ជី (List)", self)
        self.select_name_btn.setCursor(Qt.PointingHandCursor)
        self.select_name_btn.clicked.connect(self.open_suggestion_dialog)
        name_lay.addWidget(self.name_input)
        name_lay.addWidget(self.select_name_btn)
        layout.addLayout(name_lay)

        # Size
        layout.addWidget(QLabel("ទំហំ (Size - ចានតូច/ធំ):"))
        self.size_combo = QComboBox(self)
        self.size_combo.addItems(["ធម្មតា (Normal)", "ចានតូច (Small)", "ចានធំ (Large)"])
        layout.addWidget(self.size_combo)

        # Price
        layout.addWidget(QLabel("តម្លៃ៛ (Price KHR):"))
        self.price_input = QLineEdit(self)
        self.price_input.setPlaceholderText("ឧ. 15000")
        layout.addWidget(self.price_input)

        # Stock quantity
        layout.addWidget(QLabel("ចំនួនក្នុងស្តុក (Stock Level):"))
        stock_lay = QHBoxLayout()
        self.stock_spin = QSpinBox(self)
        self.stock_spin.setRange(0, 9999)
        self.stock_spin.setValue(100)
        self.stock_spin.setEnabled(True)
        
        self.unlimited_btn = QPushButton("គ្មានដែនកំណត់ (Unlimited)", self)
        self.unlimited_btn.setCheckable(True)
        self.unlimited_btn.clicked.connect(self.toggle_unlimited_stock)
        
        stock_lay.addWidget(self.stock_spin)
        stock_lay.addWidget(self.unlimited_btn)
        layout.addLayout(stock_lay)

        # Image selection (Browse path)
        layout.addWidget(QLabel("រូបភាព (Product Image - Optional):"))
        img_lay = QHBoxLayout()
        self.img_input = QLineEdit(self)
        self.img_input.setPlaceholderText("គ្មានរូបភាព...")
        self.img_input.setReadOnly(True)
        
        browse_btn = QPushButton("ជ្រើសរើស..", self)
        browse_btn.clicked.connect(self.browse_image)
        
        img_lay.addWidget(self.img_input)
        img_lay.addWidget(browse_btn)
        layout.addLayout(img_lay)

        # Status
        layout.addWidget(QLabel("ស្ថានភាព (Status):"))
        self.status_combo = QComboBox(self)
        self.status_combo.addItems(["លក់ធម្មតា (Available)", "អស់បណ្តោះអាសន្ន (Unavailable)"])
        layout.addWidget(self.status_combo)

        # Description
        layout.addWidget(QLabel("ពណ៌នា (Description):"))
        self.desc_input = QTextEdit(self)
        self.desc_input.setFixedHeight(60)
        layout.addWidget(self.desc_input)

        # Buttons
        actions = QHBoxLayout()
        
        clear_btn = QPushButton("សម្អាត", self)
        clear_btn.clicked.connect(self.clear_fields)
        
        close_btn = QPushButton("បោះបង់", self)
        close_btn.clicked.connect(self.reject)
        
        save_btn = QPushButton("រក្សាទុក", self)
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self.save)

        actions.addWidget(clear_btn)
        actions.addWidget(close_btn)
        actions.addWidget(save_btn)
        layout.addLayout(actions)

    def clear_fields(self):
        self.name_input.clear()
        if self.cat_combo.count() > 0:
            self.cat_combo.setCurrentIndex(0)
        self.size_combo.setCurrentIndex(0)
        self.price_input.clear()
        self.stock_spin.setValue(100)
        self.stock_spin.setEnabled(True)
        self.unlimited_btn.setChecked(False)
        self.unlimited_btn.setStyleSheet("")
        self.img_input.clear()
        self.status_combo.setCurrentIndex(0)
        self.desc_input.clear()

    def load_categories(self):
        categories = Category.get_all()
        for cat in categories:
            self.cat_combo.addItem(cat.name, cat.id)

    def fill_data(self):
        name = self.food.name
        if name.endswith(" (ចានតូច)"):
            self.name_input.setText(name.replace(" (ចានតូច)", ""))
            self.size_combo.setCurrentIndex(1)
        elif name.endswith(" (ចានធំ)"):
            self.name_input.setText(name.replace(" (ចានធំ)", ""))
            self.size_combo.setCurrentIndex(2)
        else:
            self.name_input.setText(name)
            self.size_combo.setCurrentIndex(0)
        
        # Select category
        idx = self.cat_combo.findData(self.food.category_id)
        if idx != -1:
            self.cat_combo.setCurrentIndex(idx)
            
        self.price_input.setText(str(int(self.food.price)))
        
        if self.food.stock_quantity == -1:
            self.unlimited_btn.setChecked(True)
            self.stock_spin.setEnabled(False)
            self.unlimited_btn.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; border: none;")
        else:
            self.stock_spin.setValue(self.food.stock_quantity)
            
        self.img_input.setText(self.food.image_path or "")
        
        status_idx = 0 if self.food.status == 'available' else 1
        self.status_combo.setCurrentIndex(status_idx)
        
        self.desc_input.setText(self.food.description or "")

    def open_suggestion_dialog(self):
        cat_name = self.cat_combo.currentText()
        dialog = FoodSuggestionDialog(cat_name, self)
        if dialog.exec() == QDialog.Accepted and dialog.selected_name:
            self.name_input.setText(dialog.selected_name)

    def toggle_unlimited_stock(self):
        checked = self.unlimited_btn.isChecked()
        self.stock_spin.setEnabled(not checked)
        if checked:
            self.unlimited_btn.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; border: none;")
        else:
            self.unlimited_btn.setStyleSheet("")

    def browse_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "ជ្រើសរើសរូបភាពម្ហូប", "", "Image Files (*.png *.jpg *.jpeg *.webp)"
        )
        if file_path:
            self.img_input.setText(file_path)

    def save(self):
        base_name = self.name_input.text().strip()
        size_str = self.size_combo.currentText().split(" ")[0] # e.g., 'ធម្មតា', 'ចានតូច', 'ចានធំ'
        
        name = base_name
        if size_str != "ធម្មតា":
            name = f"{base_name} ({size_str})"
        cat_id = self.cat_combo.currentData()
        
        try:
            price = float(self.price_input.text().strip())
        except ValueError:
            QMessageBox.warning(self, "តម្លៃមិនត្រឹមត្រូវ", "សូមបញ្ចូលតម្លៃជាលេខរៀល!")
            return
            
        stock = -1 if self.unlimited_btn.isChecked() else self.stock_spin.value()
        image = self.img_input.text().strip()
        status = 'available' if self.status_combo.currentIndex() == 0 else 'unavailable'
        desc = self.desc_input.toPlainText().strip()

        if not name or not cat_id:
            QMessageBox.warning(self, "ទិន្នន័យមិនគ្រប់គ្រាន់", "សូមបញ្ចូលឈ្មោះម្ហូប និងជ្រើសរើសប្រភេទ!")
            return

        try:
            if self.food:
                # Update
                Food.update(self.food.id, name, cat_id, price, image, desc, status, stock)
                ToastNotification.show_message(self.parent(), "កែប្រែមុខម្ហូបបានជោគជ័យ!", "success")
            else:
                # Create
                Food.create(name, cat_id, price, image, desc, status, stock)
                ToastNotification.show_message(self.parent(), "បង្កើតមុខម្ហូបថ្មីបានជោគជ័យ!", "success")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "កំហុសឆ្គង", f"មិនអាចរក្សាទុកទិន្នន័យបានទេ: {str(e)}")

class FoodSuggestionDialog(QDialog):
    def __init__(self, category_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"ជ្រើសរើសឈ្មោះម្ហូបសម្រាប់: {category_name}")
        self.setFixedSize(450, 600)
        self.setStyleSheet(parent.styleSheet() if parent else "")
        self.selected_name = None
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel(f"បញ្ជីឈ្មោះម្ហូប - {category_name}")
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)
        
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("ស្វែងរកឈ្មោះម្ហូបទីនេះ...")
        self.search_input.setFixedHeight(40)
        self.search_input.textChanged.connect(self.filter_items)
        layout.addWidget(self.search_input)
        
        self.list_widget = QListWidget(self)
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                border: 1px solid #334155;
                border-radius: 8px;
            }}
            QListWidget::item {{
                padding: 15px;
                font-size: 16px;
                border-bottom: 1px solid #334155;
            }}
            QListWidget::item:hover {{
                background-color: {PRIMARY_COLOR};
                color: white;
            }}
        """)
        self.list_widget.setCursor(Qt.PointingHandCursor)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.list_widget)
        
        self.populate_items(category_name)
        
        close_btn = QPushButton("បោះបង់ (Cancel)", self)
        close_btn.setFixedHeight(40)
        close_btn.clicked.connect(self.reject)
        layout.addWidget(close_btn)

    def populate_items(self, cat_name):
        items = []
        if "គ្រឿងក្លែម" in cat_name or "ម្ហូបថែម" in cat_name or "Side Dishes" in cat_name:
            items = [
                "សាច់គោ", "សាច់ចំរុះ", "សាច់គោកំភួនស្រួយ", "សាច់គោជាប់ខ្លាញ់", "សាច់គោសរសៃ", 
                "គ្រលៀនគោ / អណ្ដាត / បេះដូង", "កន្សោមដោះ / កន្សោមកូន", "សាច់ជ្រូកបីជាន់", 
                "មឹក", "បង្គា", "ងាវ", "ឈាមទា", "ខ្យង", "ពងទាកូន", "ប្រហិតតៅហ៊ូ", 
                "ប្រហិតនំប៉ាវ", "បន្លែចំរុះ", "ត្រកួន", "ស្ពៃតឿ", "ស្ពៃចង្កឹះ", "ស្ពៃបូកគោ", 
                "ផ្សិតម្ចុល / ផ្សិតភ្លៅមាន់", "ភ្លៅកង្កែប", "សណ្ដែកបណ្ដុះ / ជី", "ពោតបារាំង / ខ្ទឹមបារាំង", 
                "ដំឡូងជ្វា / ត្រប់", "បាយសរ", "បាយគ្រឿងសមុទ្រ", "បាយលីងអំបិល", "បាយឆាសាច់គោ", 
                "បាយឆាពងទា", "មីដុំខ្មែរ", "មីកញ្ចប់", "មីសួរ", "សណ្ដែកដីលីង", "សណ្ដែកដីលីងពងទាប្រៃ", 
                "ពោតលីង", "ភ្លាសាច់គោ", "ឡាបសាច់គោ", "ឆាសាច់គោពងអង្ក្រង", "ជើងមាន់បំពងខ្ទឹមសរ", "ស្វាយក្រឡុក"
            ]
        elif "ភេសជ្ជៈ" in cat_name or "Beverage" in cat_name:
            items = [
                "ABC ខ្មៅ", "ABC មាស", "កម្ពុជា សរ", "កម្ពុជា ខ្មៅ", "ហនុមាន សរ", "ហនុមាន ខ្មៅ",
                "វឌ្ឍនៈ សរ", "វឌ្ឍនៈ ខៀវ", "Anchor", "Ganzberg", "Cam Cola", "V Cola", "Fanta",
                "Sprite", "Exspress បៃតង", "Exspress ក្រហម", "ទឹកបរិសុទ្ធ"
            ]
        elif "សាច់អាំង" in cat_name or "BBQ" in cat_name:
            items = [
                "គោឡើងភ្នំភ្លើង", "គោត្រកួន", "គោអាំងទឹកកាពិ"
            ]
        elif "ស៊ុប" in cat_name or "Soup" in cat_name:
            items = [
                "ស៊ុបគោឆ្នាំងចាក់", "ស៊ុបស៊ីឈ័ន", "ស៊ុបយ៉ាហ៊ន"
            ]
            
        self.all_items = items
        self.list_widget.addItems(items)
        
    def filter_items(self, text):
        self.list_widget.clear()
        if not text:
            self.list_widget.addItems(self.all_items)
        else:
            filtered = [item for item in self.all_items if text.lower() in item.lower()]
            self.list_widget.addItems(filtered)
            
    def on_item_clicked(self, item):
        self.selected_name = item.text()
        self.accept()
