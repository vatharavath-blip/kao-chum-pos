from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QComboBox, QFrame, QFileDialog, QMessageBox, QDoubleSpinBox, QProgressDialog)
import json
import urllib.request
import os
import tempfile
import subprocess
from restaurant_pos.version import APP_VERSION
from restaurant_pos.utils.updater import VERSION_JSON_URL, DownloadThread, create_update_batch_script
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from restaurant_pos.models.setting import Setting
from restaurant_pos.database.connection import DatabaseManager
from restaurant_pos.views.widgets.toast import ToastNotification
from restaurant_pos.utils.style import get_svg_icon, PRIMARY_COLOR, SUCCESS_COLOR, DANGER_COLOR

class SettingView(QWidget):
    theme_changed = pyqtSignal(str)  # Emits "dark" or "light"

    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Title Row
        title_lbl = QLabel("ការកំណត់ប្រព័ន្ធ (System Settings)", self)
        title_lbl.setObjectName("TitleLabel")
        main_layout.addWidget(title_lbl)

        # Content frame
        content_panel = QFrame(self)
        content_panel.setObjectName("MetricCard")
        content_layout = QVBoxLayout(content_panel)
        content_layout.setContentsMargins(25, 25, 25, 25)
        content_layout.setSpacing(12)

        # 1. Restaurant Info
        content_layout.addWidget(QLabel("ព័ត៌មានហាងសាច់អាំង (Restaurant Branding)"))
        
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("ឈ្មោះហាង (Store Name):"))
        self.name_input = QLineEdit(self)
        row1.addWidget(self.name_input, 1)
        
        row1.addWidget(QLabel("លេខទូរស័ព្ទ (Phone):"))
        self.phone_input = QLineEdit(self)
        row1.addWidget(self.phone_input, 1)
        content_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("អាសយដ្ឋាន (Address):"))
        self.address_input = QLineEdit(self)
        row2.addWidget(self.address_input, 1)
        content_layout.addLayout(row2)

        content_layout.addWidget(QFrame(content_panel)) # Divider

        # 2. Financials
        content_layout.addWidget(QLabel("អាករ និង រូបិយបណ្ណ (Taxes & Currencies)"))
        
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("អាករ (%) (VAT rate):"))
        self.tax_spin = QDoubleSpinBox(self)
        self.tax_spin.setRange(0, 100)
        self.tax_spin.setDecimals(0)
        self.tax_spin.setSuffix(" %")
        row3.addWidget(self.tax_spin, 1)

        row3.addWidget(QLabel("អត្រាប្តូរប្រាក់ (Exchange Rate 1$ =):"))
        self.rate_spin = QDoubleSpinBox(self)
        self.rate_spin.setRange(1000, 9000)
        self.rate_spin.setDecimals(0)
        self.rate_spin.setSuffix(" ៛")
        row3.addWidget(self.rate_spin, 1)
        content_layout.addLayout(row3)

        # 3. Print Format
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("ទំហំក្រដាស (Paper):"))
        self.print_combo = QComboBox(self)
        self.print_combo.addItems(["80mm (Standard)", "58mm (Small)"])
        row4.addWidget(self.print_combo, 1)
        
        # 4. Localization / Interface Theme
        row4.addWidget(QLabel("រចនាបថ (Theme):"))
        self.theme_combo = QComboBox(self)
        self.theme_combo.addItems(["រចនាបថងងឹត (Dark Mode)", "រចនាបថភ្លឺ (Light Mode)"])
        row4.addWidget(self.theme_combo, 1)
        content_layout.addLayout(row4)

        content_layout.addWidget(QFrame(content_panel)) # Divider

        # 5. Database Backup and Restore
        content_layout.addWidget(QLabel("ទិន្នន័យបម្រុងទុក (Database Backup & Restore)"))
        
        db_layout = QHBoxLayout()
        self.backup_btn = QPushButton("បម្រុងទុកទិន្នន័យ (Backup Database)", self)
        self.backup_btn.setIcon(get_svg_icon("backup", "#FFFFFF", 16))
        self.backup_btn.setCursor(Qt.PointingHandCursor)
        self.backup_btn.clicked.connect(self.backup_db)
        self.backup_btn.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; border: none; height: 35px;")
        
        self.restore_btn = QPushButton("ស្តារទិន្នន័យឡើងវិញ (Restore Database)", self)
        self.restore_btn.setIcon(get_svg_icon("settings", "#FFFFFF", 16))
        self.restore_btn.setCursor(Qt.PointingHandCursor)
        self.restore_btn.clicked.connect(self.restore_db)
        self.restore_btn.setStyleSheet("background-color: #64748B; color: white; border: none; height: 35px;")
        
        db_layout.addWidget(self.backup_btn)
        db_layout.addWidget(self.restore_btn)
        
        self.clear_btn = QPushButton("លុបប្រវត្តិលក់ (Clear History)", self)
        self.clear_btn.setIcon(get_svg_icon("trash", "#FFFFFF", 16))
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.clicked.connect(self.clear_history)
        self.clear_btn.setStyleSheet(f"background-color: {DANGER_COLOR}; color: white; border: none; height: 35px;")
        db_layout.addWidget(self.clear_btn)
        
        content_layout.addLayout(db_layout)

        content_layout.addWidget(QFrame(content_panel)) # Divider

        # 6. System Update
        content_layout.addWidget(QLabel("ការធ្វើបច្ចុប្បន្នភាពប្រព័ន្ធ (System Update)"))
        update_layout = QHBoxLayout()
        
        self.version_lbl = QLabel(f"កំណែបច្ចុប្បន្ន (Current Version): {APP_VERSION}", self)
        update_layout.addWidget(self.version_lbl)
        
        self.update_btn = QPushButton("ពិនិត្យមើលកំណែថ្មី (Check for Updates)", self)
        self.update_btn.setIcon(get_svg_icon("download", "#FFFFFF", 16))
        self.update_btn.setCursor(Qt.PointingHandCursor)
        self.update_btn.clicked.connect(self.check_for_updates)
        self.update_btn.setStyleSheet("background-color: #3B82F6; color: white; border: none; height: 35px;")
        update_layout.addWidget(self.update_btn)
        update_layout.addStretch()
        
        content_layout.addLayout(update_layout)

        content_layout.addWidget(QFrame(content_panel)) # Divider

        # 7. AI Assistant (Ra AI)
        content_layout.addWidget(QLabel("បញ្ញាសិប្បនិម្មិត (AI Assistant - Ra AI)"))
        ai_layout = QHBoxLayout()
        ai_layout.addWidget(QLabel("API Key:"))
        self.gemini_key_input = QLineEdit(self)
        self.gemini_key_input.setPlaceholderText("Enter your Google Gemini API Key...")
        self.gemini_key_input.setEchoMode(QLineEdit.Password)
        ai_layout.addWidget(self.gemini_key_input, 1)
        content_layout.addLayout(ai_layout)

        content_layout.addWidget(QFrame(content_panel)) # Divider

        # Action Buttons
        save_layout = QHBoxLayout()
        save_layout.addStretch()
        
        self.save_btn = QPushButton("រក្សាទុកការកំណត់ (Save Settings)", self)
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.setFixedHeight(40)
        self.save_btn.setMinimumWidth(260)
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(self.save_settings)
        save_layout.addWidget(self.save_btn)
        
        content_layout.addLayout(save_layout)
        main_layout.addWidget(content_panel, 1)

    def load_settings(self):
        settings = Setting.get_all()
        
        self.name_input.setText(settings.get("restaurant_name", "system POS"))
        self.phone_input.setText(settings.get("restaurant_phone", ""))
        self.address_input.setText(settings.get("restaurant_address", ""))
        
        tax_val = float(settings.get("tax_rate", 10))
        self.tax_spin.setValue(tax_val)
        
        rate_val = float(settings.get("exchange_rate", 4100))
        self.rate_spin.setValue(rate_val)
        
        pw = settings.get("printer_width", "80mm")
        self.print_combo.setCurrentIndex(0 if pw == "80mm" else 1)
        
        thm = settings.get("theme", "dark")
        self.theme_combo.setCurrentIndex(0 if thm == "dark" else 1)
        
        self.gemini_key_input.setText(settings.get("gemini_api_key", ""))

    def save_settings(self):
        # Restriction for Cashiers/Managers in visual edit
        if self.current_user.role != 'admin':
            ToastNotification.show_message(self, "មានតែគណនីអភិបាល (Admin) ប៉ុណ្ណោះដែលអាចប្តូរការកំណត់បាន!", "warning")
            return
            
        settings = {
            "restaurant_name": self.name_input.text().strip(),
            "restaurant_phone": self.phone_input.text().strip(),
            "restaurant_address": self.address_input.text().strip(),
            "tax_rate": str(int(self.tax_spin.value())),
            "exchange_rate": str(int(self.rate_spin.value())),
            "printer_width": "80mm" if self.print_combo.currentIndex() == 0 else "58mm",
            "theme": "dark" if self.theme_combo.currentIndex() == 0 else "light",
            "gemini_api_key": self.gemini_key_input.text().strip()
        }

        if not settings["restaurant_name"]:
            QMessageBox.warning(self, "ទិន្នន័យមិនគ្រប់គ្រាន់", "សូមបញ្ចូលឈ្មោះហាងសាច់អាំង!")
            return

        try:
            Setting.save_all(settings)
            ToastNotification.show_message(self, "រក្សាទុកការកំណត់បានជោគជ័យ!", "success")
            
            # Trigger theme update
            self.theme_changed.emit(settings["theme"])
        except Exception as e:
            QMessageBox.critical(self, "កំហុសឆ្គង", f"មិនអាចរក្សាទុកការកំណត់បានទេ: {str(e)}")

    def backup_db(self):
        dest_dir = QFileDialog.getExistingDirectory(self, "ជ្រើសរើសទីតាំងដើម្បីរក្សាទុក File បម្រុងទុក")
        if dest_dir:
            try:
                db_mgr = DatabaseManager()
                backup_path = db_mgr.backup_database(dest_dir)
                ToastNotification.show_message(self, f"បម្រុងទុកទិន្នន័យជោគជ័យ!\n({backup_path})", "success")
            except Exception as e:
                QMessageBox.critical(self, "បរាជ័យ", f"មិនអាចបម្រុងទុកទិន្នន័យបានទេ: {str(e)}")

    def restore_db(self):
        # Restriction check
        if self.current_user.role != 'admin':
            ToastNotification.show_message(self, "មានតែគណនីអភិបាល (Admin) ប៉ុណ្ណោះដែលអាចស្តារទិន្នន័យបាន!", "warning")
            return
            
        file_path, _ = QFileDialog.getOpenFileName(
            self, "ជ្រើសរើស File SQLite Backup ដើម្បីស្តារឡើងវិញ", "", "SQLite Database Files (*.db)"
        )
        if file_path:
            reply = QMessageBox.question(
                self, "បញ្ជាក់ការស្តារឡើងវិញ",
                "ការស្តារឡើងវិញនឹងជំនួសទិន្នន័យបច្ចុប្បន្នទាំងអស់! តើអ្នកពិតជាចង់បន្តមែនទេ?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                try:
                    db_mgr = DatabaseManager()
                    db_mgr.restore_database(file_path)
                    ToastNotification.show_message(self, "ស្តារទិន្នន័យជោគជ័យ! សូមដំណើរការកម្មវិធីឡើងវិញ។", "success")
                    self.load_settings()
                except Exception as e:
                    QMessageBox.critical(self, "បរាជ័យ", f"មិនអាចស្តារទិន្នន័យឡើងវិញបានទេ: {str(e)}")

    def clear_history(self):
        if self.current_user.role != 'admin':
            ToastNotification.show_message(self, "មានតែគណនីអភិបាល (Admin) ប៉ុណ្ណោះដែលអាចលុបប្រវត្តិលក់បាន!", "warning")
            return
            
        reply = QMessageBox.question(
            self, "បញ្ជាក់ការលុបប្រវត្តិលក់",
            "តើអ្នកពិតជាចង់លុបប្រវត្តិលក់ (Sales History) ទាំងអស់មែនទេ?\nទិន្នន័យដែលលុបរួចមិនអាចទាញមកវិញបានទេ។ (Yes/No)",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                from restaurant_pos.models.order import Order
                Order.clear_history()
                ToastNotification.show_message(self, "លុបប្រវត្តិលក់បានជោគជ័យ!", "success")
            except Exception as e:
                QMessageBox.critical(self, "បរាជ័យ", f"មិនអាចលុបទិន្នន័យបានទេ: {str(e)}")

    def check_for_updates(self):
        try:
            req = urllib.request.Request(VERSION_JSON_URL, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode())
                latest_version = data.get("version")
                download_url = data.get("download_url")
                changelog = "\n".join(data.get("changelog", []))

                if latest_version and latest_version != APP_VERSION:
                    reply = QMessageBox.question(
                        self, 
                        "កំណែថ្មី (New Update Available)",
                        f"រកឃើញកំណែថ្មី {latest_version}! តើអ្នកចង់ធ្វើបច្ចុប្បន្នភាពឥឡូវនេះទេ?\n\nព័ត៌មានបន្ថែម:\n{changelog}",
                        QMessageBox.Yes | QMessageBox.No
                    )
                    if reply == QMessageBox.Yes:
                        self.download_and_install_update(download_url)
                else:
                    QMessageBox.information(self, "ធ្វើបច្ចុប្បន្នភាពរួចរាល់", "កម្មវិធីរបស់អ្នកគឺជាកំណែចុងក្រោយបំផុតហើយ!")
        except Exception as e:
            QMessageBox.warning(self, "បរាជ័យ", f"មិនអាចពិនិត្យកំណែថ្មីបានទេ:\n{str(e)}")

    def download_and_install_update(self, download_url):
        self.progress_dialog = QProgressDialog("កំពុងទាញយកកំណែថ្មី... (Downloading update...)", "បោះបង់ (Cancel)", 0, 100, self)
        self.progress_dialog.setWindowTitle("ធ្វើបច្ចុប្បន្នភាព (Updating)")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setAutoClose(True)
        self.progress_dialog.setAutoReset(True)

        temp_exe_path = os.path.join(tempfile.gettempdir(), "restaurant_pos_update.exe")

        self.download_thread = DownloadThread(download_url, temp_exe_path)
        self.download_thread.progress.connect(self.progress_dialog.setValue)
        self.download_thread.finished.connect(self.on_download_finished)
        self.download_thread.error.connect(self.on_download_error)
        
        self.progress_dialog.canceled.connect(self.download_thread.cancel)
        self.download_thread.start()
        self.progress_dialog.show()

    def on_download_finished(self, save_path):
        self.progress_dialog.setValue(100)
        bat_path = create_update_batch_script(save_path)
        
        if bat_path:
            QMessageBox.information(self, "ជោគជ័យ", "ការទាញយកបានបញ្ចប់! កម្មវិធីនឹងចាប់ផ្តើមឡើងវិញដើម្បីដំឡើងកំណែថ្មី។")
            # Run the batch script
            subprocess.Popen([bat_path], shell=True)
            # Quit the application
            from PyQt5.QtWidgets import QApplication
            QApplication.quit()
        else:
            QMessageBox.information(self, "ជោគជ័យ", "ទាញយកជោគជ័យ។ (មិនអាចដំឡើងស្វ័យប្រវត្តិដោយសារនេះមិនមែនជា compiled executable ទេ)")

    def on_download_error(self, error_msg):
        self.progress_dialog.close()
        if error_msg != "Download cancelled":
            QMessageBox.critical(self, "កំហុសឆ្គង", f"មានបញ្ហាក្នុងការទាញយក:\n{error_msg}")

