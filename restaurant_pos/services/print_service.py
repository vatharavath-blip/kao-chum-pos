import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from PyQt5.QtGui import QPdfWriter, QTextDocument
from PyQt5.QtCore import QSizeF, QMarginsF
from restaurant_pos.models.order import Order
from restaurant_pos.models.setting import Setting
from restaurant_pos.utils.helpers import format_khr, format_usd, format_date
from restaurant_pos.utils.style import get_font_family_css, get_khmer_font

class ReceiptPrintService:
    @staticmethod
    def _get_receipts_dir():
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        receipts_dir = os.path.join(base_dir, "receipts")
        os.makedirs(receipts_dir, exist_ok=True)
        return receipts_dir

    @staticmethod
    def generate_draft_receipt(data):
        """Generates a professional thermal receipt PDF using Qt HTML for perfect Khmer shaping."""
        # Fetch configurations
        store_name = data.get("store_name", "ផ្ទះគោជុំ (Kao Chum BBQ)")
        store_phone = data.get("store_phone", "012 999 888")
        store_address = data.get("store_address", "Phnom Penh, Cambodia")
        printer_size = Setting.get("printer_width", "80mm") # '80mm' or '58mm'
        
        # Create receipts folder if not exists
        receipts_dir = ReceiptPrintService._get_receipts_dir()
        
        safe_num = str(data.get('receipt_number', 'draft')).replace('/', '-')
        file_name = f"receipt_{safe_num}.pdf"
        pdf_path = os.path.join(receipts_dir, file_name)

        is_80 = (printer_size == "80mm")
        width_mm = 80 if is_80 else 58
        font_base = "12px" if is_80 else "10px"
        table_padding = "6px" if is_80 else "4px"
        font_family = get_font_family_css()

        items_html = ""
        for item in data.get('items', []):
            name = item.get('name', '')
            if not is_80 and len(name) > 16:
                name = name[:14] + ".."
                
            qty_price = f"{item.get('qty')} x {item.get('price')}"
            total = item.get('total', '')
            
            items_html += f"""
            <tr>
                <td style="padding: {table_padding} 0; font-family: {font_family};">
                    {name}<br/>
                    <small style="color: #64748B;">{qty_price}</small>
                </td>
                <td style="text-align: right; padding: {table_padding} 0; font-family: {font_family};">
                    {total}
                </td>
            </tr>
            """
            
        discount_html = ""
        discount = data.get('discount', '0')
        if discount and discount not in ['0៛', '0', '-0៛']:
            discount_html = f"<tr><td>Discount:</td><td style='text-align: right; color: red;'>-{discount}</td></tr>"

        html_content = f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: {font_family};
                    font-size: {font_base};
                    color: #1E293B;
                    margin: 0;
                    padding: 0px;
                    width: 100%;
                }}
                .header {{
                    text-align: center;
                    margin-bottom: 15px;
                }}
                .store-title {{
                    font-size: 16px;
                    font-weight: bold;
                    margin-bottom: 4px;
                }}
                .metadata {{
                    font-size: 11px;
                    line-height: 1.4;
                    border-bottom: 1px dashed #94A3B8;
                    padding-bottom: 8px;
                    margin-bottom: 10px;
                }}
                .items-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 10px;
                }}
                .totals-section {{
                    border-top: 1px dashed #94A3B8;
                    padding-top: 8px;
                    font-size: 12px;
                    line-height: 1.5;
                }}
                .grand-total {{
                    font-size: 15px;
                    font-weight: bold;
                    margin-top: 5px;
                    border-top: 1px solid #1E293B;
                    padding-top: 4px;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 25px;
                    font-size: 10px;
                    color: #64748B;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <div class="store-title">{store_name}</div>
                <div style="font-size: 10px; color: #64748B;">{store_address}</div>
                <div style="font-size: 10px; color: #64748B;">Phone: {store_phone}</div>
            </div>
            
            <div class="metadata">
                <b>Receipt #:</b> {data.get('receipt_number', 'N/A')}<br/>
                <b>Table:</b> {data.get('table_number', 'N/A')}<br/>
                <b>Date:</b> {data.get('date', '')}<br/>
                <b>Staff:</b> {data.get('cashier_name', 'System')}
            </div>
            
            <table class="items-table">
                {items_html}
            </table>
            
            <div class="totals-section">
                <table style="width: 100%; font-size: inherit;">
                    <tr>
                        <td>Subtotal:</td>
                        <td style="text-align: right;">{data.get('subtotal', '0')}</td>
                    </tr>
                    {discount_html}
                    <tr>
                        <td>VAT (10%):</td>
                        <td style="text-align: right;">{data.get('tax', '0')}</td>
                    </tr>
                    <tr class="grand-total">
                        <td>Grand Total:</td>
                        <td style="text-align: right; font-weight: bold;">{data.get('grand_total', '0')}</td>
                    </tr>
                    <tr>
                        <td>Payment Method:</td>
                        <td style="text-align: right;"><b>{data.get('payment_method', 'PENDING')}</b></td>
                    </tr>
                </table>
            </div>
            
            <div class="footer">
                <p>សូមអរគុណ សូមអញ្ជើញមកពិសាម្តងទៀត!<br/>Thank You & See You Again!</p>
                <div style="margin-top: 10px; font-size: 9px; border-top: 1px dotted #CBD5E1; padding-top: 5px;">
                    Powered by Koh Chom BBQ POS System
                </div>
            </div>
        </body>
        </html>
        """

        # Load html to QTextDocument
        doc = QTextDocument()
        doc.setDefaultFont(get_khmer_font(9))
        doc.setDocumentMargin(0)
        doc.setHtml(html_content)
        pixel_width = 300 if is_80 else 220
        doc.setTextWidth(pixel_width)

        writer = QPdfWriter(pdf_path)
        page_height_mm = (doc.size().height() * (25.4 / 72.0)) + 20
        if page_height_mm < 100:
            page_height_mm = 100
            
        writer.setPageSizeMM(QSizeF(width_mm, page_height_mm))
        writer.setPageMargins(QMarginsF(3, 5, 3, 5))
        writer.setResolution(96)

        doc.print_(writer)
        
        # Open PDF
        import subprocess
        try:
            if os.name == 'nt':
                os.startfile(pdf_path)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', pdf_path])
            else:
                subprocess.Popen(['xdg-open', pdf_path])
        except Exception as e:
            print("Could not auto-open PDF:", e)
            
        return pdf_path

    @staticmethod
    def print_to_pdf(order_id):
        """Generates a professional thermal receipt PDF.
        Supports 58mm and 80mm formats dynamically.
        Saves files to the /receipts directory.
        """
        # Fetch order details
        order = Order.get_by_id(order_id)
        if not order:
            raise ValueError(f"Order ID {order_id} not found.")

        # Fetch configurations
        store_name = Setting.get("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)")
        store_phone = Setting.get("restaurant_phone", "012 999 888")
        store_address = Setting.get("restaurant_address", "Phnom Penh, Cambodia")
        printer_size = Setting.get("printer_width", "80mm") # '80mm' or '58mm'
        rate = float(Setting.get("exchange_rate", 4100))

        # Create receipts folder if not exists
        receipts_dir = ReceiptPrintService._get_receipts_dir()
        
        # Output PDF path
        file_name = f"receipt_{order.order_number}.pdf"
        pdf_path = os.path.join(receipts_dir, file_name)

        # Width configuration
        is_80 = (printer_size == "80mm")
        width_mm = 80 if is_80 else 58
        font_base = "12px" if is_80 else "10px"
        table_padding = "6px" if is_80 else "4px"
        font_family = get_font_family_css()

        # Generate HTML content
        items_html = ""
        for item in order.items:
            # Shorten food name for printing if 58mm
            name = item.food_name
            if not is_80 and len(name) > 16:
                name = name[:14] + ".."
            
            items_html += f"""
            <tr>
                <td style="padding: {table_padding} 0; font-family: {font_family};">
                    {name}<br/>
                    <small style="color: #64748B;">{item.quantity} x {format_khr(item.price)}</small>
                </td>
                <td style="text-align: right; padding: {table_padding} 0; font-family: {font_family};">
                    {format_khr(item.total_price)}
                </td>
            </tr>
            """

        html_content = f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: {font_family};
                    font-size: {font_base};
                    color: #1E293B;
                    margin: 0;
                    padding: 0px;
                    width: 100%;
                }}
                .header {{
                    text-align: center;
                    margin-bottom: 15px;
                }}
                .store-title {{
                    font-size: 16px;
                    font-weight: bold;
                    margin-bottom: 4px;
                }}
                .metadata {{
                    font-size: 11px;
                    line-height: 1.4;
                    border-bottom: 1px dashed #94A3B8;
                    padding-bottom: 8px;
                    margin-bottom: 10px;
                }}
                .items-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 10px;
                }}
                .totals-section {{
                    border-top: 1px dashed #94A3B8;
                    padding-top: 8px;
                    font-size: 12px;
                    line-height: 1.5;
                }}
                .grand-total {{
                    font-size: 15px;
                    font-weight: bold;
                    margin-top: 5px;
                    border-top: 1px solid #1E293B;
                    padding-top: 4px;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 25px;
                    font-size: 10px;
                    color: #64748B;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <div class="store-title">{store_name}</div>
                <div style="font-size: 10px; color: #64748B;">{store_address}</div>
                <div style="font-size: 10px; color: #64748B;">Phone: {store_phone}</div>
            </div>
            
            <div class="metadata">
                <b>Order #:</b> {order.order_number}<br/>
                <b>Table:</b> {order.table_number if order.table_number == "+New order" else f"Table {order.table_number}"}<br/>
                <b>Date:</b> {format_date(order.order_date)}<br/>
                <b>Staff:</b> {order.cashier_name or "System"}
            </div>
            
            <table class="items-table">
                {items_html}
            </table>
            
            <div class="totals-section">
                <table style="width: 100%; font-size: inherit;">
                    <tr>
                        <td>Subtotal:</td>
                        <td style="text-align: right;">{format_khr(order.subtotal)}</td>
                    </tr>
                    {"<tr><td>Discount:</td><td style='text-align: right; color: red;'>-" + format_khr(order.discount) + "</td></tr>" if order.discount > 0 else ""}
                    <tr>
                        <td>VAT (10%):</td>
                        <td style="text-align: right;">{format_khr(order.tax)}</td>
                    </tr>
                    <tr class="grand-total">
                        <td>Grand Total:</td>
                        <td style="text-align: right; font-weight: bold;">{format_khr(order.grand_total)}</td>
                    </tr>
                    <tr style="font-size: 11px; color: #64748B;">
                        <td>Equiv. USD:</td>
                        <td style="text-align: right;">{format_usd(order.grand_total / rate)}</td>
                    </tr>
                    <tr>
                        <td>Payment Method:</td>
                        <td style="text-align: right;"><b>{order.payment_method}</b></td>
                    </tr>
                </table>
            </div>
            
            <div class="footer">
                <p>សូមអរគុណ សូមអញ្ជើញមកពិសាម្តងទៀត!<br/>Thank You & See You Again!</p>
                <div style="margin-top: 10px; font-size: 9px; border-top: 1px dotted #CBD5E1; padding-top: 5px;">
                    Powered by Koh Chom BBQ POS System
                </div>
            </div>
        </body>
        </html>
        """

        # Load html to QTextDocument
        doc = QTextDocument()
        doc.setDefaultFont(get_khmer_font(9))
        doc.setDocumentMargin(0)
        doc.setHtml(html_content)
        # Set text width: standard 80mm thermal is ~280px at 72dpi. 58mm is ~200px
        pixel_width = 300 if is_80 else 220
        doc.setTextWidth(pixel_width)

        # Build PDF using QPdfWriter
        writer = QPdfWriter(pdf_path)
        # Calculate dynamic page height in mm based on document text layout height
        # doc.size() is in points (72 DPI). 1 point = 25.4/72 mm.
        page_height_mm = (doc.size().height() * (25.4 / 72.0)) + 20
        # Floor cap to prevent super small receipts crashing
        if page_height_mm < 100:
            page_height_mm = 100
            
        writer.setPageSizeMM(QSizeF(width_mm, page_height_mm))
        # Clear margins so content fills receipt area
        writer.setPageMargins(QMarginsF(3, 5, 3, 5))
        writer.setResolution(96) # Screen DPI resolution matches pixel sizing

        doc.print_(writer)
        print(f"Receipt rendered to PDF: {os.path.basename(pdf_path)}")
        
        # Open PDF automatically
        import subprocess
        try:
            if os.name == 'nt':
                os.startfile(pdf_path)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', pdf_path])
            else:
                subprocess.Popen(['xdg-open', pdf_path])
        except Exception as e:
            print("Could not auto-open PDF:", e)
            
        return pdf_path



