from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QPoint, QRectF
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QLinearGradient, QPainterPath
from restaurant_pos.utils.style import get_khmer_font, PRIMARY_COLOR, BORDER_DARK, BORDER_LIGHT, TEXT_DARK_MUTED, TEXT_LIGHT_MUTED
from restaurant_pos.utils.helpers import format_khr

class SalesChartWidget(QWidget):
    def __init__(self, chart_type="bar", title="Sales Report", parent=None):
        super().__init__(parent)
        self.chart_type = chart_type
        self.title = title
        self.data = []  # List of dicts: [{"label": str, "val": float/int}]
        self.theme = "dark"
        
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self.hovered_index = -1
        self.hover_pos = QPoint()

    def set_data(self, data, theme="dark"):
        self.data = data
        self.theme = theme
        self.hovered_index = -1
        self.update()

    def mouseMoveEvent(self, event):
        if not self.data:
            return
        
        # Calculate margins
        left_margin = 70
        right_margin = 25
        top_margin = 40
        bottom_margin = 35
        
        w = self.width() - left_margin - right_margin
        h = self.height() - top_margin - bottom_margin
        
        num_items = len(self.data)
        col_w = w / num_items if num_items > 0 else w
        
        # Determine which column is hovered
        pos = event.pos()
        x = pos.x() - left_margin
        
        if 0 <= x < w and top_margin <= pos.y() <= (self.height() - bottom_margin):
            idx = int(x // col_w)
            if 0 <= idx < num_items:
                if self.hovered_index != idx:
                    self.hovered_index = idx
                    self.hover_pos = pos
                    self.update()
                return
                
        if self.hovered_index != -1:
            self.hovered_index = -1
            self.update()

    def leaveEvent(self, event):
        self.hovered_index = -1
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        is_dark = (self.theme == "dark")
        text_color = QColor("#F8FAFC" if is_dark else "#1E293B")
        muted_color = QColor("#94A3B8" if is_dark else "#64748B")
        grid_color = QColor("#334155" if is_dark else "#E2E8F0")
        
        # Draw background container
        rect = self.rect()
        bg_card = QColor("#1E293B" if is_dark else "#FFFFFF")
        border = QColor("#334155" if is_dark else "#E2E8F0")
        
        painter.setBrush(QBrush(bg_card))
        painter.setPen(QPen(border, 1))
        painter.drawRoundedRect(rect.adjusted(0, 0, -1, -1), 12, 12)

        # Margins
        left_margin = 70
        right_margin = 25
        top_margin = 45
        bottom_margin = 35
        
        chart_w = rect.width() - left_margin - right_margin
        chart_h = rect.height() - top_margin - bottom_margin

        # Title
        painter.setPen(text_color)
        painter.setFont(get_khmer_font(12, QFont.Bold))
        painter.drawText(QRectF(20, 15, rect.width() - 40, 25), Qt.AlignLeft, self.title)

        if not self.data:
            # Draw empty state message
            painter.setPen(muted_color)
            painter.setFont(get_khmer_font(10))
            painter.drawText(QRectF(left_margin, top_margin, chart_w, chart_h), Qt.AlignCenter, "មិនទាន់មានទិន្នន័យ (No Data)")
            painter.end()
            return

        # Scaling math
        vals = [d['val'] for d in self.data]
        max_val = max(vals) if vals else 100
        if max_val == 0:
            max_val = 100
            
        # Round max_val up to clean intervals
        # e.g., if 42000, round to 50000
        digits = len(str(int(max_val)))
        factor = 10 ** (digits - 1) if digits > 1 else 10
        max_val = ((int(max_val) // factor) + 1) * factor

        num_items = len(self.data)
        col_w = chart_w / num_items

        # Draw Y-axis gridlines (5 divisions)
        painter.setFont(get_khmer_font(8))
        for i in range(5):
            y_ratio = i / 4.0
            y_pos = int(top_margin + chart_h - (y_ratio * chart_h))
            
            # Line
            painter.setPen(QPen(grid_color, 1, Qt.DashLine if i > 0 else Qt.SolidLine))
            painter.drawLine(left_margin, y_pos, left_margin + chart_w, y_pos)
            
            # Label
            val_label = max_val * y_ratio
            painter.setPen(muted_color)
            label_text = format_khr(val_label) if val_label >= 1000 or val_label == 0 else f"{val_label:.1f}"
            painter.drawText(10, y_pos - 6, left_margin - 18, 15, Qt.AlignRight | Qt.AlignVCenter, label_text)

        # Draw Bars or Line Path
        if self.chart_type == "bar":
            for idx, item in enumerate(self.data):
                val = item['val']
                h_bar = (val / max_val) * chart_h
                
                # Coordinates
                bar_w = col_w * 0.6
                bar_x = left_margin + (idx * col_w) + (col_w - bar_w) / 2
                bar_y = top_margin + chart_h - h_bar
                
                # Check hover state
                is_hovered = (self.hovered_index == idx)
                bar_color = QColor(PRIMARY_COLOR)
                
                gradient = QLinearGradient(bar_x, bar_y, bar_x, bar_y + h_bar)
                if is_hovered:
                    gradient.setColorAt(0, QColor("#FFA24D"))
                    gradient.setColorAt(1, QColor("#FF7A00"))
                else:
                    gradient.setColorAt(0, QColor("#FF7A00"))
                    gradient.setColorAt(1, QColor("#C25D00"))
                    
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(gradient))
                
                # Draw rounded top bars
                # A custom painter path creates rounded top edges and square bottom edges
                path = QPainterPath()
                # If height is very small, round standard
                r = min(6, h_bar)
                path.addRoundedRect(QRectF(bar_x, bar_y, bar_w, h_bar), r, r)
                # Flatten the bottom by adding a rectangle over the lower half if bar is high enough
                if h_bar > r:
                    path.addRect(QRectF(bar_x, bar_y + r, bar_w, h_bar - r))
                
                painter.drawPath(path)
                
                # Draw label
                painter.setPen(muted_color)
                label_rect = QRectF(left_margin + (idx * col_w), top_margin + chart_h + 8, col_w, 20)
                # Shorten label if too long
                lbl = item['label']
                if len(lbl) > 10:
                    lbl = lbl[-5:] if "-" in lbl else lbl[:8] + ".."
                painter.drawText(label_rect, Qt.AlignCenter, lbl)
                
        else: # Line Chart
            # 1. Draw gradient area under the line
            area_path = QPainterPath()
            area_path.moveTo(left_margin, top_margin + chart_h)
            
            line_path = QPainterPath()
            points = []
            
            for idx, item in enumerate(self.data):
                val = item['val']
                h_line = (val / max_val) * chart_h
                px = left_margin + (idx * col_w) + (col_w / 2)
                py = top_margin + chart_h - h_line
                points.append((px, py))
                
                if idx == 0:
                    line_path.moveTo(px, py)
                else:
                    line_path.lineTo(px, py)
                area_path.lineTo(px, py)
                
            # Close the area path to form a polygon on the bottom axis
            area_path.lineTo(points[-1][0], top_margin + chart_h)
            area_path.lineTo(left_margin, top_margin + chart_h)
            area_path.closeSubpath()
            
            # Fill Area
            area_gradient = QLinearGradient(0, top_margin, 0, top_margin + chart_h)
            area_gradient.setColorAt(0, QColor(255, 122, 0, 80))
            area_gradient.setColorAt(1, QColor(255, 122, 0, 5))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(area_gradient))
            painter.drawPath(area_path)
            
            # Draw Line
            painter.setPen(QPen(QColor(PRIMARY_COLOR), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(line_path)
            
            # Draw Points
            for idx, (px, py) in enumerate(points):
                is_hovered = (self.hovered_index == idx)
                painter.setPen(QPen(QColor(PRIMARY_COLOR), 2))
                
                if is_hovered:
                    # Draw hover glowing ring
                    painter.setBrush(QBrush(QColor("#FFFFFF")))
                    painter.drawEllipse(QPoint(int(px), int(py)), 6, 6)
                else:
                    painter.setBrush(QBrush(QColor("#1E293B" if is_dark else "#FFFFFF")))
                    painter.drawEllipse(QPoint(int(px), int(py)), 4, 4)
                    
                # X Labels
                painter.setPen(muted_color)
                label_rect = QRectF(left_margin + (idx * col_w), top_margin + chart_h + 8, col_w, 20)
                painter.drawText(label_rect, Qt.AlignCenter, self.data[idx]['label'])

        # Draw Tooltip overlay if index is hovered
        if self.hovered_index != -1 and self.hovered_index < len(self.data):
            item = self.data[self.hovered_index]
            tt_text = f"{item['label']}\n{format_khr(item['val'])}"
            
            painter.setFont(get_khmer_font(9, QFont.Bold))
            # Text bounding calculations
            fm = painter.fontMetrics()
            lines = tt_text.split('\n')
            tw = max(fm.horizontalAdvance(line) for line in lines) + 20
            th = (fm.height() * len(lines)) + 12
            
            tx = self.hover_pos.x() - tw / 2
            ty = self.hover_pos.y() - th - 15
            
            # Boundaries check
            if tx < 5: tx = 5
            if tx + tw > rect.width() - 5: tx = rect.width() - tw - 5
            if ty < 5: ty = self.hover_pos.y() + 15
            
            tooltip_rect = QRectF(tx, ty, tw, th)
            
            # Draw Tooltip card
            painter.setPen(QPen(QColor(PRIMARY_COLOR), 1.5))
            painter.setBrush(QBrush(QColor("#0F172A" if is_dark else "#F1F5F9")))
            painter.drawRoundedRect(tooltip_rect, 6, 6)
            
            painter.setPen(text_color)
            painter.drawText(tooltip_rect, Qt.AlignCenter, tt_text)

        painter.end()
