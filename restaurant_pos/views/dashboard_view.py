from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QPushButton, QMessageBox
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor
from restaurant_pos.models.order import Order
from restaurant_pos.views.widgets.chart import SalesChartWidget
from restaurant_pos.utils.style import get_svg_icon, get_khmer_font, PRIMARY_COLOR, SUCCESS_COLOR, TEXT_DARK_MUTED, DANGER_COLOR
from restaurant_pos.utils.helpers import format_khr, format_usd, format_date

class MetricCardWidget(QFrame):
    def __init__(self, title, value, subtext, icon_name, icon_color, parent=None):
        super().__init__(parent)
        self.setObjectName("MetricCard")
        self.setMinimumHeight(100)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # Text Layout
        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)
        
        title_lbl = QLabel(title, self)
        title_lbl.setObjectName("SubtitleLabel")
        title_lbl.setStyleSheet("font-size: 12px; font-weight: bold; text-transform: uppercase;")
        
        self.value_lbl = QLabel(value, self)
        self.value_lbl.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {PRIMARY_COLOR};")
        
        self.sub_lbl = QLabel(subtext, self)
        self.sub_lbl.setStyleSheet("font-size: 12px; color: #64748B;")
        
        text_layout.addWidget(title_lbl)
        text_layout.addWidget(self.value_lbl)
        text_layout.addWidget(self.sub_lbl)
        layout.addLayout(text_layout, 1)

        # Icon
        icon_lbl = QLabel(self)
        icon_lbl.setPixmap(get_svg_icon(icon_name, icon_color, 36).pixmap(36, 36))
        icon_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_lbl)

    def update_values(self, value, subtext):
        self.value_lbl.setText(value)
        self.sub_lbl.setText(subtext)


class DashboardView(QWidget):
    def __init__(self, current_user=None, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.setup_ui()
        
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.refresh_data)
        self.poll_timer.start(3000)

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Header Row
        header_layout = QHBoxLayout()
        title_lbl = QLabel("ផ្ទះគោជុំ Dashboard", self)
        title_lbl.setObjectName("TitleLabel")
        header_layout.addWidget(title_lbl)
        
        header_layout.addStretch()
        
        # Subtitle
        sub_lbl = QLabel("របាយការណ៍លក់ និងស្ថិតិប្រចាំថ្ងៃ", self)
        sub_lbl.setObjectName("SubtitleLabel")
        sub_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        header_layout.addWidget(sub_lbl)
        
        # Reset (Refresh) Button
        self.reset_btn = QPushButton(" ទាញទិន្នន័យ (Reset)", self)
        self.reset_btn.setIcon(get_svg_icon("refresh", PRIMARY_COLOR, 18))
        self.reset_btn.clicked.connect(self.refresh_data)
        self.reset_btn.setStyleSheet(f"QPushButton {{ border: 1px solid {PRIMARY_COLOR}; color: {PRIMARY_COLOR}; background-color: transparent; border-radius: 6px; padding: 6px 12px; font-weight: bold; }} QPushButton:hover {{ background-color: {PRIMARY_COLOR}; color: white; }}")
        header_layout.addWidget(self.reset_btn)
        
        # Clear History Button (Admin only)
        if self.current_user and self.current_user.role == 'admin':
            self.clear_btn = QPushButton(" លុបប្រវត្តិលក់", self)
            self.clear_btn.setIcon(get_svg_icon("trash", DANGER_COLOR, 18))
            self.clear_btn.clicked.connect(self.clear_history)
            self.clear_btn.setStyleSheet(f"QPushButton {{ border: 1px solid {DANGER_COLOR}; color: {DANGER_COLOR}; background-color: transparent; border-radius: 6px; padding: 6px 12px; font-weight: bold; margin-left: 10px; }} QPushButton:hover {{ background-color: {DANGER_COLOR}; color: white; }}")
            header_layout.addWidget(self.clear_btn)
        
        main_layout.addLayout(header_layout)

        # 1. Metric Cards Row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)
        
        self.rev_card = MetricCardWidget(
            "ចំណូលថ្ងៃនេះ (Today's Revenue)", "0៛", "$0.00", "pos", PRIMARY_COLOR, self
        )
        self.ord_card = MetricCardWidget(
            "ការកុម្ម៉ង់សរុប (Today's Orders)", "0", "0 orders", "dashboard", SUCCESS_COLOR, self
        )
        self.cust_card = MetricCardWidget(
            "តុភ្ញៀវសរុប (Served Tables)", "0", "0 tables", "users", "#2098D1", self
        )
        
        cards_layout.addWidget(self.rev_card)
        cards_layout.addWidget(self.ord_card)
        cards_layout.addWidget(self.cust_card)
        main_layout.addLayout(cards_layout)

        # 2. Charts & Analytics Section
        chart_layout = QHBoxLayout()
        chart_layout.setSpacing(15)
        
        # Custom Sales Chart
        self.sales_chart = SalesChartWidget("line", "ស្ថិតិលក់ ៧ ថ្ងៃចុងក្រោយ (Revenue Trend - Last 7 Days)", self)
        chart_layout.addWidget(self.sales_chart, 3)
        
        # Best Sellers Pane
        best_panel = QFrame(self)
        best_panel.setObjectName("MetricCard")
        best_layout = QVBoxLayout(best_panel)
        best_layout.setContentsMargins(15, 15, 15, 15)
        
        best_title = QLabel("ម្ហូបលក់ដាច់បំផុត (Best Sellers)", best_panel)
        best_title.setObjectName("HeaderLabel")
        best_layout.addWidget(best_title)
        
        self.best_table = QTableWidget(best_panel)
        self.best_table.setColumnCount(3)
        self.best_table.setHorizontalHeaderLabels(["ឈ្មោះម្ហូប (Food)", "ចំនួន (Qty)", "ចំណូល (Revenue)"])
        self.best_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.best_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.best_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.best_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.best_table.verticalHeader().setVisible(False)
        self.best_table.verticalHeader().setDefaultSectionSize(40)
        best_layout.addWidget(self.best_table)
        
        chart_layout.addWidget(best_panel, 2)
        main_layout.addLayout(chart_layout, 3)

        # 3. Recent Orders Section
        recent_panel = QFrame(self)
        recent_panel.setObjectName("MetricCard")
        recent_layout = QVBoxLayout(recent_panel)
        recent_layout.setContentsMargins(15, 15, 15, 15)
        
        recent_title = QLabel("ការកុម្ម៉ង់ថ្មីៗ (Recent Orders)", recent_panel)
        recent_title.setObjectName("HeaderLabel")
        recent_layout.addWidget(recent_title)
        
        self.recent_table = QTableWidget(recent_panel)
        self.recent_table.setColumnCount(7)
        self.recent_table.setHorizontalHeaderLabels([
            "លេខកុម្ម៉ង់ (Order ID)", "លេខតុ (Table)", "បេឡាករ (Staff)", "កាលបរិច្ឆេទ (Date)", "សរុប (Grand Total)", "ផ្ទះបាយ (Kitchen)", "ស្ថានភាព (Status)"
        ])
        self.recent_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.recent_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.recent_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.recent_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.recent_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.recent_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.recent_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.verticalHeader().setDefaultSectionSize(40)
        recent_layout.addWidget(self.recent_table)
        
        main_layout.addWidget(recent_panel, 3)

    def showEvent(self, event):
        """Auto refreshes figures on tab navigation entry."""
        self.refresh_data()
        super().showEvent(event)

    def clear_history(self):
        from restaurant_pos.views.widgets.toast import ToastNotification
        reply = QMessageBox.question(
            self, "បញ្ជាក់ការលុបប្រវត្តិលក់",
            "តើអ្នកពិតជាចង់លុបប្រវត្តិលក់ (Sales History) ទាំងអស់មែនទេ?\nទិន្នន័យដែលលុបរួចមិនអាចទាញមកវិញបានទេ។ (Yes/No)",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                Order.clear_history()
                ToastNotification.show_message(self, "លុបប្រវត្តិលក់បានជោគជ័យ!", "success")
                self.refresh_data()
            except Exception as e:
                QMessageBox.critical(self, "បរាជ័យ", f"មិនអាចលុបទិន្នន័យបានទេ: {str(e)}")

    def refresh_data(self):
        # Fetch setting theme
        from restaurant_pos.models.setting import Setting
        theme = Setting.get("theme", "dark")
        
        # 1. Update Metrics Cards
        stats = Order.get_stats()
        rev_khr = format_khr(stats['today_revenue'])
        rev_usd = format_usd(stats['today_revenue'] / 4100)
        self.rev_card.update_values(rev_khr, f"សមមូល USD: {rev_usd}")
        
        self.ord_card.update_values(str(stats['today_orders']), f"ចំនួនការលក់ថ្ងៃនេះ")
        self.cust_card.update_values(str(stats['today_customers']), f"ចំនួនតុភ្ញៀវថ្ងៃនេះ")

        # 2. Update Weekly Revenue Chart
        chart_data = Order.get_revenue_chart_data(period='daily', limit=7)
        self.sales_chart.set_data(chart_data, theme)

        # 3. Update Best Selling Products
        best_foods = Order.get_best_selling(limit=5)
        self.best_table.setRowCount(len(best_foods))
        for row_idx, f in enumerate(best_foods):
            food_item = QTableWidgetItem(f['food_name'] or "Unknown product")
            qty_item = QTableWidgetItem(str(f['total_qty']))
            qty_item.setTextAlignment(Qt.AlignCenter)
            rev_item = QTableWidgetItem(format_khr(f['total_revenue']))
            rev_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            self.best_table.setItem(row_idx, 0, food_item)
            self.best_table.setItem(row_idx, 1, qty_item)
            self.best_table.setItem(row_idx, 2, rev_item)

        # 4. Update Recent Orders
        recent_orders = Order.get_recent(limit=6)
        self.recent_table.setRowCount(len(recent_orders))
        for row_idx, o in enumerate(recent_orders):
            ord_num = QTableWidgetItem(o.order_number)
            t_num = o.table_number
            table_str = t_num if t_num == "+New order" else f"Table {t_num}"
            table_num = QTableWidgetItem(table_str)
            table_num.setTextAlignment(Qt.AlignCenter)
            cashier = QTableWidgetItem(o.cashier_name or "System")
            date_time = QTableWidgetItem(format_date(o.order_date))
            total = QTableWidgetItem(format_khr(o.grand_total))
            total.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            if o.status == 'cancelled':
                status_text = "បដិសេធ (Cancelled)"
            elif o.status == 'pending':
                status_text = "រង់ចាំ (Pending)"
            else:
                status_text = "ជោគជ័យ (Completed)"
            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(Qt.AlignCenter)
            if o.status == 'cancelled':
                status_item.setForeground(QColor("#FF3B30"))
            elif o.status == 'pending':
                status_item.setForeground(QColor("#FF9F43"))
            else:
                status_item.setForeground(QColor("#28C76F"))
                
            k_status_item = QTableWidgetItem(o.kitchen_status)
            k_status_item.setTextAlignment(Qt.AlignCenter)
            if o.kitchen_status == 'NEW':
                k_status_item.setForeground(QColor("#EF4444"))
                k_status_item.setFont(get_khmer_font(10, QFont.Bold))
            elif o.kitchen_status == 'COOKING':
                k_status_item.setForeground(QColor("#F59E0B"))
                k_status_item.setFont(get_khmer_font(10, QFont.Bold))
            elif o.kitchen_status == 'READY':
                k_status_item.setForeground(QColor("#10B981"))
                k_status_item.setFont(get_khmer_font(10, QFont.Bold))
            elif o.kitchen_status == 'SERVED':
                k_status_item.setForeground(QColor("#3B82F6"))

            self.recent_table.setItem(row_idx, 0, ord_num)
            self.recent_table.setItem(row_idx, 1, table_num)
            self.recent_table.setItem(row_idx, 2, cashier)
            self.recent_table.setItem(row_idx, 3, date_time)
            self.recent_table.setItem(row_idx, 4, total)
            self.recent_table.setItem(row_idx, 5, k_status_item)
            self.recent_table.setItem(row_idx, 6, status_item)
