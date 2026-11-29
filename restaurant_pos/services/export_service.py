import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import csv
import html
from datetime import datetime
from PyQt5.QtGui import QPdfWriter, QTextDocument, QPagedPaintDevice
from PyQt5.QtCore import QMarginsF, QCoreApplication
from PyQt5.QtWidgets import QApplication
from restaurant_pos.models.order import Order
from restaurant_pos.models.setting import Setting
from restaurant_pos.utils.helpers import format_khr, format_usd, format_date
from restaurant_pos.utils.style import get_font_family_css, get_khmer_font

class ExportService:
    @staticmethod
    def _get_reports_dir():
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        reports_dir = os.path.join(base_dir, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        return reports_dir

    @staticmethod
    def export_to_csv(start_date, end_date):
        """Exports completed orders in date range to a CSV file.
        Includes a UTF-8 BOM so Microsoft Excel renders Khmer text correctly.
        """
        orders = Order.get_report_data(start_date, end_date)
        
        # Filter completed only
        completed = [o for o in orders if o.status == 'completed']

        # Setup reports folder
        reports_dir = ExportService._get_reports_dir()

        file_name = f"sales_report_{start_date}_to_{end_date}.csv"
        csv_path = os.path.join(reports_dir, file_name)

        # Write with UTF-8 BOM
        with open(csv_path, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            # Write Header Info
            writer.writerow(["របាយការណ៍លក់លម្អិត (Detailed Sales Report)"])
            writer.writerow([f"កាលបរិច្ឆេទចាប់ពី: {start_date} ដល់ {end_date}"])
            writer.writerow([])
            
            # Write Table Headers
            writer.writerow([
                "លេខកុម្ម៉ង់ (Order ID)", 
                "កាលបរិច្ឆេទ (Date)", 
                "លេខតុ (Table)", 
                "បេឡាករ (Staff)", 
                "Subtotal (៛)", 
                "Discount (៛)", 
                "Tax (៛)", 
                "Grand Total (៛)", 
                "វិធីសាស្ត្រទូទាត់ (Payment)", 
                "ស្ថានភាព (Status)"
            ])

            # Write Rows
            total_rev = 0
            for o in completed:
                writer.writerow([
                    o.order_number,
                    o.order_date,
                    o.table_number if o.table_number == "+New order" else f"Table {o.table_number}",
                    o.cashier_name or "System",
                    o.subtotal,
                    o.discount,
                    o.tax,
                    o.grand_total,
                    o.payment_method,
                    "Completed"
                ])
                total_rev += o.grand_total

            writer.writerow([])
            writer.writerow(["", "", "", "ចំណូលសរុប (Total Revenue):", total_rev, "៛"])
            writer.writerow(["", "", "", "សមមូលដុល្លារ (Equiv. USD):", total_rev / 4100, "$"])

        print(f"Report exported to CSV: {os.path.basename(csv_path)}")
        return csv_path

    @staticmethod
    def export_to_pdf(start_date, end_date):
        """Generates a professional tabular sales report in PDF using Qt HTML for full Khmer shaping."""
        if QCoreApplication.instance() is None:
            _app = QApplication(sys.argv)

        orders = Order.get_report_data(start_date, end_date)
        completed = [o for o in orders if o.status == 'completed']

        # Setup reports folder
        reports_dir = ExportService._get_reports_dir()

        file_name = f"sales_report_{start_date}_to_{end_date}.pdf"
        pdf_path = os.path.join(reports_dir, file_name)

        store_name = html.escape(Setting.get("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)"))
        rate = float(Setting.get("exchange_rate", 4100))
        font_family = get_font_family_css()

        total_revenue = sum(o.grand_total for o in completed)
        total_orders = len(completed)
        avg_ticket = total_revenue / total_orders if total_orders > 0 else 0

        rows_html = ""
        for idx, o in enumerate(completed):
            row_bg = "#FFFFFF" if idx % 2 == 0 else "#F8F9FA"
            table_str = o.table_number if o.table_number == "+New order" else f"T-{o.table_number}"
            discount_str = format_khr(o.discount) if o.discount > 0 else "0"
            rows_html += f"""
            <tr style="background-color: {row_bg};">
                <td>{html.escape(str(o.order_number))}</td>
                <td>{html.escape(str(o.order_date[:16]))}</td>
                <td>{html.escape(str(table_str))}</td>
                <td>{html.escape(str(o.cashier_name or 'System'))}</td>
                <td>{html.escape(str(o.payment_method))}</td>
                <td style="text-align: right;">{html.escape(discount_str)}</td>
                <td style="text-align: right; font-weight: bold;">{html.escape(format_khr(o.grand_total))}</td>
            </tr>
            """

        if not rows_html:
            rows_html = """
            <tr>
                <td colspan="7" style="text-align: center; color: #64748B; padding: 16px;">
                    មិនទាន់មានទិន្នន័យ (No completed orders in this period)
                </td>
            </tr>
            """

        html_content = f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: {font_family};
                    color: #1E293B;
                    margin: 0;
                    padding: 0;
                }}
                .title {{
                    font-size: 20px;
                    font-weight: bold;
                    color: #FF7A00;
                    margin-bottom: 4px;
                }}
                .meta {{
                    font-size: 10px;
                    color: #475569;
                    margin-bottom: 16px;
                }}
                .summary-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 18px;
                }}
                .summary-table th {{
                    background-color: #F1F5F9;
                    color: #475569;
                    font-size: 10px;
                    padding: 8px;
                    border: 1px solid #E2E8F0;
                    text-align: center;
                }}
                .summary-table td {{
                    padding: 8px;
                    border: 1px solid #E2E8F0;
                    text-align: center;
                }}
                .kpi-val {{
                    font-size: 14px;
                    font-weight: bold;
                    color: #FF7A00;
                }}
                .kpi-sub {{
                    font-size: 9px;
                    color: #64748B;
                }}
                .data-table {{
                    width: 100%;
                    border-collapse: collapse;
                    font-size: 9px;
                }}
                .data-table th {{
                    background-color: #1E293B;
                    color: #FFFFFF;
                    padding: 8px 6px;
                    border: 1px solid #E2E8F0;
                    text-align: left;
                }}
                .data-table td {{
                    padding: 6px;
                    border: 1px solid #E2E8F0;
                    color: #1E293B;
                }}
            </style>
        </head>
        <body>
            <div class="title">{store_name} - Sales Report</div>
            <div class="meta">Period: {html.escape(start_date)} to {html.escape(end_date)} &nbsp;|&nbsp; Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>

            <table class="summary-table">
                <tr>
                    <th>Total Revenue</th>
                    <th>Total Orders</th>
                    <th>Avg Ticket Value</th>
                </tr>
                <tr>
                    <td class="kpi-val">{html.escape(format_khr(total_revenue))}</td>
                    <td class="kpi-val">{total_orders}</td>
                    <td class="kpi-val">{html.escape(format_khr(avg_ticket))}</td>
                </tr>
                <tr>
                    <td class="kpi-sub">{html.escape(format_usd(total_revenue / rate))}</td>
                    <td class="kpi-sub"></td>
                    <td class="kpi-sub">{html.escape(format_usd(avg_ticket / rate))}</td>
                </tr>
            </table>

            <table class="data-table">
                <tr>
                    <th>Order ID</th>
                    <th>Date/Time</th>
                    <th>Table</th>
                    <th>Staff</th>
                    <th>Payment</th>
                    <th style="text-align: right;">Discount</th>
                    <th style="text-align: right;">Total (KHR)</th>
                </tr>
                {rows_html}
            </table>
        </body>
        </html>
        """

        doc = QTextDocument()
        doc.setDefaultFont(get_khmer_font(10))
        doc.setHtml(html_content)

        writer = QPdfWriter(pdf_path)
        writer.setPageSize(QPagedPaintDevice.Letter)
        writer.setPageMargins(QMarginsF(12, 15, 12, 15))
        writer.setResolution(72)

        doc.print_(writer)
        print(f"Report exported to PDF: {os.path.basename(pdf_path)}")
        return pdf_path
