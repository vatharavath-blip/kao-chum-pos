from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QDateEdit, QFrame, QMessageBox, QDialog, QGraphicsOpacityEffect)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor, QFont
from restaurant_pos.models.order import Order
from restaurant_pos.views.widgets.toast import ToastNotification
from restaurant_pos.utils.style import get_svg_icon, PRIMARY_COLOR, DANGER_COLOR, SUCCESS_COLOR
from restaurant_pos.utils.helpers import format_khr, format_date
from restaurant_pos.services.export_service import ExportService
from restaurant_pos.services.print_service import ReceiptPrintService

class ReportView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.set_default_dates()
        self.refresh_report()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Title Row
        title_lbl = QLabel("របាយការណ៍លក់ប្រចាំហាង (Sales Reports)", self)
        title_lbl.setObjectName("TitleLabel")
        main_layout.addWidget(title_lbl)

        # ==========================================
        # 1. Filter Control Row
        # ==========================================
        filter_panel = QFrame(self)
        filter_panel.setObjectName("MetricCard")
        filter_layout = QHBoxLayout(filter_panel)
        filter_layout.setContentsMargins(12, 12, 12, 12)
        filter_layout.setSpacing(8)

        filter_layout.addWidget(QLabel("ចាប់ពី:"))
        self.start_date_edit = QDateEdit(self)
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.start_date_edit.setMinimumWidth(122)
        self.start_date_edit.dateChanged.connect(self.refresh_report)
        filter_layout.addWidget(self.start_date_edit)

        filter_layout.addWidget(QLabel("ដល់:"))
        self.end_date_edit = QDateEdit(self)
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.end_date_edit.setMinimumWidth(122)
        self.end_date_edit.dateChanged.connect(self.refresh_report)
        filter_layout.addWidget(self.end_date_edit)

        # Quick date buttons
        self.today_btn = QPushButton("ថ្ងៃនេះ", self)
        self.today_btn.setCursor(Qt.PointingHandCursor)
        self.today_btn.clicked.connect(self.set_today)
        
        self.week_btn = QPushButton("សប្តាហ៍នេះ", self)
        self.week_btn.setCursor(Qt.PointingHandCursor)
        self.week_btn.clicked.connect(self.set_this_week)
        
        self.month_btn = QPushButton("ខែនេះ", self)
        self.month_btn.setCursor(Qt.PointingHandCursor)
        self.month_btn.clicked.connect(self.set_this_month)

        filter_layout.addWidget(self.today_btn)
        filter_layout.addWidget(self.week_btn)
        filter_layout.addWidget(self.month_btn)
        filter_layout.addStretch()

        # Export buttons
        self.pdf_export_btn = QPushButton("PDF", self)
        self.pdf_export_btn.setIcon(get_svg_icon("export", "#FFFFFF", 16))
        self.pdf_export_btn.setCursor(Qt.PointingHandCursor)
        self.pdf_export_btn.setStyleSheet(f"background-color: {DANGER_COLOR}; color: white; border: none;")
        self.pdf_export_btn.clicked.connect(self.export_pdf)
        
        self.excel_export_btn = QPushButton("Excel", self)
        self.excel_export_btn.setIcon(get_svg_icon("export", "#FFFFFF", 16))
        self.excel_export_btn.setCursor(Qt.PointingHandCursor)
        self.excel_export_btn.setStyleSheet(f"background-color: {SUCCESS_COLOR}; color: white; border: none;")
        self.excel_export_btn.clicked.connect(self.export_excel)

        filter_layout.addWidget(self.pdf_export_btn)
        filter_layout.addWidget(self.excel_export_btn)

        main_layout.addWidget(filter_panel)

        # ==========================================
        # 2. Key Metrics Row
        # ==========================================
        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(15)

        self.kpi_rev = MetricCardBox("ចំណូលសរុប (Total Revenue)", "0៛", self)
        self.kpi_ord = MetricCardBox("ចំនួនការលក់ (Total Orders)", "0", self)
        self.kpi_aov = MetricCardBox("តម្លៃមធ្យម/ការលក់ (Average Ticket)", "0៛", self)

        metrics_layout.addWidget(self.kpi_rev)
        metrics_layout.addWidget(self.kpi_ord)
        metrics_layout.addWidget(self.kpi_aov)
        main_layout.addLayout(metrics_layout)

        # ==========================================
        # 3. Orders Historical Table
        # ==========================================
        self.orders_table = QTableWidget(self)
        self.orders_table.setColumnCount(8)
        self.orders_table.setHorizontalHeaderLabels([
            "លេខកុម្ម៉ង់ (ID)", "កាលបរិច្ឆេទ (Date)", "តុ (Table)", 
            "បេឡាករ (Staff)", "សរុប (Total)", "ទូទាត់ (Pay)", 
            "ស្ថានភាព (Status)", "សកម្មភាព"
        ])
        self.orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.orders_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.orders_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.orders_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.orders_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.orders_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.orders_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.orders_table.verticalHeader().setVisible(False)
        self.orders_table.verticalHeader().setDefaultSectionSize(42)
        self.orders_table.setEditTriggers(QTableWidget.NoEditTriggers)

        main_layout.addWidget(self.orders_table)

    def set_default_dates(self):
        # Default start date = first day of current month
        today = QDate.currentDate()
        first_of_month = QDate(today.year(), today.month(), 1)
        self.start_date_edit.setDate(first_of_month)
        self.end_date_edit.setDate(today)

    def set_today(self):
        today = QDate.currentDate()
        self.start_date_edit.setDate(today)
        self.end_date_edit.setDate(today)

    def set_this_week(self):
        today = QDate.currentDate()
        day_of_week = today.dayOfWeek()
        # Monday is 1, Sunday is 7
        start = today.addDays(-(day_of_week - 1))
        self.start_date_edit.setDate(start)
        self.end_date_edit.setDate(today)

    def set_this_month(self):
        self.set_default_dates()

    def refresh_report(self):
        start_str = self.start_date_edit.date().toString("yyyy-MM-dd")
        end_str = self.end_date_edit.date().toString("yyyy-MM-dd")

        orders = Order.get_report_data(start_str, end_str)
        self.orders_table.setRowCount(len(orders))

        # Metrics calculations
        total_rev = 0
        completed_orders = 0
        for o in orders:
            if o.status == 'completed':
                total_rev += o.grand_total
                completed_orders += 1

        aov = total_rev / completed_orders if completed_orders > 0 else 0

        self.kpi_rev.update_value(format_khr(total_rev))
        self.kpi_ord.update_value(str(completed_orders))
        self.kpi_aov.update_value(format_khr(aov))

        # Populate table
        for idx, o in enumerate(orders):
            ord_item = QTableWidgetItem(o.order_number)
            date_item = QTableWidgetItem(format_date(o.order_date))
            t_num = o.table_number
            table_str = t_num if t_num == "+New order" else f"Table {t_num}"
            table_item = QTableWidgetItem(table_str)
            table_item.setTextAlignment(Qt.AlignCenter)
            cashier_item = QTableWidgetItem(o.cashier_name or "System")
            
            total_item = QTableWidgetItem(format_khr(o.grand_total))
            total_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            pay_item = QTableWidgetItem(o.payment_method)
            pay_item.setTextAlignment(Qt.AlignCenter)

            if o.status == 'cancelled':
                status_text = "បដិសេធ"
            elif o.status == 'pending':
                status_text = "រង់ចាំទូទាត់"
            else:
                status_text = "ជោគជ័យ"
            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(Qt.AlignCenter)
            if o.status == 'cancelled':
                status_item.setForeground(QColor(DANGER_COLOR))
            elif o.status == 'pending':
                status_item.setForeground(QColor("#FF9F43"))
            else:
                status_item.setForeground(QColor(SUCCESS_COLOR))

            # Action Buttons: Print Receipt PDF / Cancel Order
            act_widget = QWidget()
            act_layout = QHBoxLayout(act_widget)
            act_layout.setContentsMargins(0, 0, 0, 0)
            act_layout.setSpacing(6)

            print_btn = QPushButton()
            print_btn.setIcon(get_svg_icon("print", PRIMARY_COLOR, 14))
            print_btn.setFixedSize(26, 26)
            print_btn.setCursor(Qt.PointingHandCursor)
            print_btn.setToolTip("មើលវិក្កយបត្រ (View Receipt PDF)")
            print_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FFE8D6; border-radius: 4px; }")
            print_btn.clicked.connect(lambda checked=False, ord_id=o.id: self.view_receipt(ord_id))
            
            cancel_btn = QPushButton()
            cancel_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 14))
            cancel_btn.setFixedSize(26, 26)
            cancel_btn.setCursor(Qt.PointingHandCursor)
            cancel_btn.setToolTip("បដិសេធការលក់ (Void Order)")
            cancel_btn.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: #FEE2E2; border-radius: 4px; }")
            
            if o.status == 'cancelled':
                cancel_btn.setEnabled(False)
                op = QGraphicsOpacityEffect(cancel_btn)
                op.setOpacity(0.4)
                cancel_btn.setGraphicsEffect(op)
            else:
                cancel_btn.clicked.connect(lambda checked=False, ord_obj=o: self.void_order(ord_obj))

            act_layout.addWidget(print_btn)
            act_layout.addWidget(cancel_btn)

            self.orders_table.setItem(idx, 0, ord_item)
            self.orders_table.setItem(idx, 1, date_item)
            self.orders_table.setItem(idx, 2, table_item)
            self.orders_table.setItem(idx, 3, cashier_item)
            self.orders_table.setItem(idx, 4, total_item)
            self.orders_table.setItem(idx, 5, pay_item)
            self.orders_table.setItem(idx, 6, status_item)
            self.orders_table.setCellWidget(idx, 7, act_widget)

    def view_receipt(self, order_id):
        try:
            # Check/generate receipt PDF
            file_path = ReceiptPrintService.print_to_pdf(order_id)
            # Open PDF with default Windows viewer
            import os
            os.startfile(file_path)
        except Exception as e:
            ToastNotification.show_message(self, f"មិនអាចបើកវិក្កយបត្របានទេ: {str(e)}", "danger")

    def void_order(self, order):
        reply = QMessageBox.question(
            self, "បញ្ជាក់ការបដិសេធ", 
            f"តើអ្នកពិតជាចង់បដិសេធការលក់ #{order.order_number} មែនទេ?\n(ស្តុកទំនិញនឹងត្រូវបង្វិលចូលវិញ)",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                Order.cancel(order.id)
                ToastNotification.show_message(self, "បានបដិសេធការលក់រួចរាល់!", "success")
                self.refresh_report()
            except Exception as e:
                ToastNotification.show_message(self, f"កំហុសឆ្គង: {str(e)}", "danger")

    def export_excel(self):
        start_str = self.start_date_edit.date().toString("yyyy-MM-dd")
        end_str = self.end_date_edit.date().toString("yyyy-MM-dd")
        
        try:
            file_path = ExportService.export_to_csv(start_str, end_str)
            ToastNotification.show_message(self, f"នាំចេញ Excel រួចរាល់! ({file_path})", "success")
            import os
            os.startfile(os.path.dirname(file_path))
        except Exception as e:
            ToastNotification.show_message(self, f"នាំចេញបរាជ័យ: {str(e)}", "danger")

    def export_pdf(self):
        start_str = self.start_date_edit.date().toString("yyyy-MM-dd")
        end_str = self.end_date_edit.date().toString("yyyy-MM-dd")
        
        try:
            file_path = ExportService.export_to_pdf(start_str, end_str)
            ToastNotification.show_message(self, f"នាំចេញ PDF រួចរាល់! ({file_path})", "success")
            import os
            os.startfile(file_path)
        except Exception as e:
            ToastNotification.show_message(self, f"នាំចេញបរាជ័យ: {str(e)}", "danger")


# ==========================================
# SUB-COMPONENT: Simple KPI metric Box
# ==========================================
class MetricCardBox(QFrame):
    def __init__(self, title, value, parent=None):
        super().__init__(parent)
        self.setObjectName("MetricCard")
        self.setFixedHeight(80)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(4)
        
        title_lbl = QLabel(title, self)
        title_lbl.setStyleSheet("color: #64748B; font-size: 11px;")
        
        self.val_lbl = QLabel(value, self)
        self.val_lbl.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {PRIMARY_COLOR};")
        
        layout.addWidget(title_lbl)
        layout.addWidget(self.val_lbl)

    def update_value(self, value):
        self.val_lbl.setText(value)
