from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QComboBox, QDialog, QFrame, QMessageBox, QGraphicsOpacityEffect, QDoubleSpinBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
from restaurant_pos.models.user import User
from restaurant_pos.views.widgets.toast import ToastNotification
from restaurant_pos.utils.style import get_svg_icon, PRIMARY_COLOR, DANGER_COLOR, SUCCESS_COLOR
from restaurant_pos.utils.helpers import format_khr

class UserView(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        
        self.setup_ui()
        if self.current_user.role == 'admin':
            self.refresh_users()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # 1. Defensive role security check
        if self.current_user.role != 'admin':
            self.show_access_denied(main_layout)
            return

        # Title Row
        top_layout = QHBoxLayout()
        title_lbl = QLabel("គ្រប់គ្រងបុគ្គលិក (User Management)", self)
        title_lbl.setObjectName("TitleLabel")
        top_layout.addWidget(title_lbl)

        self.add_user_btn = QPushButton("+ បន្ថែមគណនីថ្មី (Add User)", self)
        self.add_user_btn.setObjectName("PrimaryButton")
        self.add_user_btn.setFixedHeight(40)
        self.add_user_btn.setCursor(Qt.PointingHandCursor)
        self.add_user_btn.clicked.connect(self.open_add_user_dialog)
        top_layout.addWidget(self.add_user_btn)
        main_layout.addLayout(top_layout)

        # Users table
        self.users_table = QTableWidget(self)
        self.users_table.setColumnCount(8)
        self.users_table.setHorizontalHeaderLabels([
            "កូដ (ID)", "គណនី (Username)", "ឈ្មោះពេញ (Full Name)", 
            "ផ្នែក (Department)", "ប្រាក់ខែ (Salary)",
            "តួនាទី (Role)", "ស្ថានភាព (Status)", "សកម្មភាព (Actions)"
        ])
        self.users_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.users_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.users_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.users_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.users_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.users_table.verticalHeader().setVisible(False)
        self.users_table.verticalHeader().setDefaultSectionSize(42)
        self.users_table.setEditTriggers(QTableWidget.NoEditTriggers)

        main_layout.addWidget(self.users_table)

    def show_access_denied(self, layout):
        card = QFrame(self)
        card.setObjectName("MetricCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 40, 40, 40)
        card_layout.setAlignment(Qt.AlignCenter)
        card_layout.setSpacing(15)

        lock_icon = QLabel(card)
        lock_icon.setPixmap(get_svg_icon("lock", DANGER_COLOR, 64).pixmap(64, 64))
        lock_icon.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(lock_icon)

        denied_title = QLabel("រក្សាសិទ្ធិឆ្លងកាត់ (Access Denied)", card)
        denied_title.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {DANGER_COLOR};")
        denied_title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(denied_title)

        denied_desc = QLabel("ទំព័រនេះអនុញ្ញាតសម្រាប់តែគណនីអភិបាល (Admin) តែប៉ុណ្ណោះ។\nសូមទាក់ទងអ្នកគ្រប់គ្រងរបស់អ្នកសម្រាប់ព័ត៌មានបន្ថែម។")
        denied_desc.setStyleSheet("color: #64748B; font-size: 13px;")
        denied_desc.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(denied_desc)

        layout.addWidget(card)

    def refresh_users(self):
        users = User.get_all()
        self.users_table.setRowCount(len(users))

        for idx, u in enumerate(users):
            id_item = QTableWidgetItem(f"{u.id:04d}")
            id_item.setTextAlignment(Qt.AlignCenter)
            
            user_item = QTableWidgetItem(u.username)
            name_item = QTableWidgetItem(u.full_name)
            
            dept_item = QTableWidgetItem(getattr(u, 'department', 'General'))
            
            salary_item = QTableWidgetItem(format_khr(getattr(u, 'salary', 0)))
            salary_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            role_text = "អភិបាល (Admin)" if u.role == 'admin' else "អ្នកគ្រប់គ្រង" if u.role == 'manager' else "បេឡាករ (Cashier)"
            role_item = QTableWidgetItem(role_text)
            role_item.setTextAlignment(Qt.AlignCenter)

            status_text = "សកម្ម (Active)" if u.status == 'active' else "ផ្អាក (Inactive)"
            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(Qt.AlignCenter)
            if u.status == 'active':
                status_item.setForeground(QColor(SUCCESS_COLOR))
            else:
                status_item.setForeground(QColor(DANGER_COLOR))

            # Action Buttons: Edit, Reset PW, Delete
            act_widget = QWidget()
            act_layout = QHBoxLayout(act_widget)
            act_layout.setContentsMargins(0, 0, 0, 0)
            act_layout.setSpacing(6)

            edit_btn = QPushButton()
            edit_btn.setIcon(get_svg_icon("edit", PRIMARY_COLOR, 14))
            edit_btn.setFixedSize(26, 26)
            edit_btn.setCursor(Qt.PointingHandCursor)
            edit_btn.setToolTip("កែប្រែប្រវត្តិរូប (Edit user details)")
            edit_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FFE8D6; border-radius: 4px; }")
            edit_btn.clicked.connect(lambda checked=False, user_obj=u: self.open_edit_user_dialog(user_obj))
            
            pw_btn = QPushButton()
            pw_btn.setIcon(get_svg_icon("lock", "#FF9F43", 14))
            pw_btn.setFixedSize(26, 26)
            pw_btn.setCursor(Qt.PointingHandCursor)
            pw_btn.setToolTip("ប្តូរលេខសម្ងាត់ (Reset password)")
            pw_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FEF3C7; border-radius: 4px; }")
            pw_btn.clicked.connect(lambda checked=False, user_id=u.id: self.open_reset_password_dialog(user_id))

            del_btn = QPushButton()
            del_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 14))
            del_btn.setFixedSize(26, 26)
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setToolTip("លុបគណនី (Delete user)")
            del_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FEE2E2; border-radius: 4px; }")
            
            # Disable delete self
            if u.id == self.current_user.id:
                del_btn.setEnabled(False)
                op = QGraphicsOpacityEffect(del_btn)
                op.setOpacity(0.4)
                del_btn.setGraphicsEffect(op)
            else:
                del_btn.clicked.connect(lambda checked=False, user_id=u.id: self.delete_user(user_id))

            act_layout.addWidget(edit_btn)
            act_layout.addWidget(pw_btn)
            act_layout.addWidget(del_btn)

            self.users_table.setItem(idx, 0, id_item)
            self.users_table.setItem(idx, 1, user_item)
            self.users_table.setItem(idx, 2, name_item)
            self.users_table.setItem(idx, 3, dept_item)
            self.users_table.setItem(idx, 4, salary_item)
            self.users_table.setItem(idx, 5, role_item)
            self.users_table.setItem(idx, 6, status_item)
            self.users_table.setCellWidget(idx, 7, act_widget)

    def open_add_user_dialog(self):
        dialog = UserFormDialog(None, self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh_users()

    def open_edit_user_dialog(self, user):
        dialog = UserFormDialog(user, self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh_users()

    def open_reset_password_dialog(self, user_id):
        dialog = ResetPasswordDialog(user_id, self)
        if dialog.exec() == QDialog.Accepted:
            ToastNotification.show_message(self, "បានប្តូរលេខសម្ងាត់ជោគជ័យ!", "success")

    def delete_user(self, user_id):
        reply = QMessageBox.question(self, "បញ្ជាក់ការលុប", "តើអ្នកពិតជាចង់លុបគណនីនេះមែនទេ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                User.delete(user_id)
                ToastNotification.show_message(self, "លុបគណនីរួចរាល់!", "success")
                self.refresh_users()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")


# ==========================================
# SUB-COMPONENTS: Form & Password Dialogs
# ==========================================
class UserFormDialog(QDialog):
    def __init__(self, user=None, parent=None):
        super().__init__(parent)
        self.user = user
        
        self.setWindowTitle("កែប្រែគណនី" if user else "បន្ថែមគណនីថ្មី")
        self.setFixedWidth(360)
        self.setup_ui()
        
        if user:
            self.fill_data()

    def setup_ui(self):
        self.setStyleSheet(self.parent().styleSheet())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Username
        layout.addWidget(QLabel("ឈ្មោះគណនី (Username):"))
        self.user_input = QLineEdit(self)
        layout.addWidget(self.user_input)

        # Password (only for new users)
        self.pass_lbl = QLabel("លេខកូដសម្ងាត់ (Password):")
        self.pass_input = QLineEdit(self)
        self.pass_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.pass_lbl)
        layout.addWidget(self.pass_input)

        # Full Name
        layout.addWidget(QLabel("ឈ្មោះពេញ (Full Name):"))
        self.name_input = QLineEdit(self)
        layout.addWidget(self.name_input)

        # Department
        layout.addWidget(QLabel("ផ្នែកធ្វើការ (Department):"))
        self.dept_combo = QComboBox(self)
        self.dept_combo.setEditable(True)
        self.dept_combo.addItems(["General", "ចុងភៅ (Chef)", "អ្នករត់តុ (Waiter)", "សន្តិសុខ (Security)", "អនាម័យ (Cleaner)", "រដ្ឋបាល (Admin)"])
        layout.addWidget(self.dept_combo)

        # Salary
        layout.addWidget(QLabel("ប្រាក់ខែ (Salary):"))
        self.salary_input = QDoubleSpinBox(self)
        self.salary_input.setRange(0, 99999999)
        self.salary_input.setDecimals(0)
        layout.addWidget(self.salary_input)

        # Role
        layout.addWidget(QLabel("តួនាទី (Role):"))
        self.role_combo = QComboBox(self)
        self.role_combo.addItem("បេឡាករ (Cashier)", "cashier")
        self.role_combo.addItem("អ្នកគ្រប់គ្រង (Manager)", "manager")
        self.role_combo.addItem("អភិបាល (Admin)", "admin")
        layout.addWidget(self.role_combo)

        # Status
        self.status_lbl = QLabel("ស្ថានភាព (Status):")
        self.status_combo = QComboBox(self)
        self.status_combo.addItem("សកម្ម (Active)", "active")
        self.status_combo.addItem("ផ្អាក (Inactive)", "inactive")
        layout.addWidget(self.status_lbl)
        layout.addWidget(self.status_combo)

        # Buttons
        actions = QHBoxLayout()
        close_btn = QPushButton("បោះបង់", self)
        close_btn.clicked.connect(self.reject)
        
        save_btn = QPushButton("រក្សាទុក", self)
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self.save)

        actions.addWidget(close_btn)
        actions.addWidget(save_btn)
        layout.addLayout(actions)

    def fill_data(self):
        self.user_input.setText(self.user.username)
        self.user_input.setReadOnly(True) # Cannot change username
        
        # Hide password fields (use dedicated dialog for edits)
        self.pass_lbl.hide()
        self.pass_input.hide()
        
        self.name_input.setText(self.user.full_name)
        
        dept_idx = self.dept_combo.findText(getattr(self.user, 'department', 'General'))
        if dept_idx != -1:
            self.dept_combo.setCurrentIndex(dept_idx)
        else:
            self.dept_combo.setCurrentText(getattr(self.user, 'department', 'General'))
            
        self.salary_input.setValue(getattr(self.user, 'salary', 0.0))
        
        role_idx = self.role_combo.findData(self.user.role)
        if role_idx != -1:
            self.role_combo.setCurrentIndex(role_idx)
            
        status_idx = self.status_combo.findData(self.user.status)
        if status_idx != -1:
            self.status_combo.setCurrentIndex(status_idx)

    def save(self):
        username = self.user_input.text().strip()
        name = self.name_input.text().strip()
        dept = self.dept_combo.currentText()
        salary = self.salary_input.value()
        role = self.role_combo.currentData()
        status = self.status_combo.currentData()

        if not username or not name:
            QMessageBox.warning(self, "ទិន្នន័យមិនគ្រប់គ្រាន់", "សូមបំពេញគ្រប់ចន្លោះ!")
            return

        try:
            if self.user:
                # Update
                User.update(self.user.id, name, role, status, department=dept, salary=salary)
                ToastNotification.show_message(self.parent(), "បានធ្វើបច្ចុប្បន្នភាពគណនីរួចរាល់!", "success")
            else:
                # Create
                password = self.pass_input.text().strip()
                if not password:
                    QMessageBox.warning(self, "ទិន្នន័យមិនគ្រប់គ្រាន់", "សូមបញ្ចូលលេខកូដសម្ងាត់សម្រាប់គណនីថ្មី!")
                    return
                User.create(username, password, role, name, department=dept, salary=salary)
                ToastNotification.show_message(self.parent(), "បង្កើតគណនីថ្មីបានជោគជ័យ!", "success")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "កំហុសឆ្គង", f"មិនអាចរក្សាទុកគណនីបានទេ: {str(e)}")


class ResetPasswordDialog(QDialog):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        
        self.setWindowTitle("ប្តូរលេខសម្ងាត់ថ្មី (Reset Password)")
        self.setFixedWidth(320)
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(self.parent().styleSheet())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        layout.addWidget(QLabel("លេខកូដសម្ងាត់ថ្មី (New Password):"))
        self.pass_input = QLineEdit(self)
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setPlaceholderText("បញ្ចូលលេខកូដសម្ងាត់ថ្មី...")
        layout.addWidget(self.pass_input)

        # Buttons
        actions = QHBoxLayout()
        close_btn = QPushButton("បោះបង់", self)
        close_btn.clicked.connect(self.reject)
        
        save_btn = QPushButton("រក្សាទុក", self)
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self.save)

        actions.addWidget(close_btn)
        actions.addWidget(save_btn)
        layout.addLayout(actions)

    def save(self):
        pw = self.pass_input.text().strip()
        if not pw:
            QMessageBox.warning(self, "ទិន្នន័យមិនគ្រប់គ្រាន់", "សូមបញ្ចូលលេខកូដសម្ងាត់ថ្មី!")
            return
            
        try:
            User.change_password(self.user_id, pw)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "កំហុសឆ្គង", f"មិនអាចប្តូរលេខសម្ងាត់បានទេ: {str(e)}")
