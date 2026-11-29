from datetime import datetime

def format_khr(value):
    """Formats a number into Khmer Riel (៛) format.
    e.g., 28000 -> 28,000៛
    """
    try:
        val = int(round(float(value)))
        return f"{val:,}៛"
    except (ValueError, TypeError):
        return "0៛"

def format_usd(value):
    """Formats a number into USD ($) format with 2 decimal places.
    e.g., 6.829 -> $6.83
    """
    try:
        val = float(value)
        return f"${val:,.2f}"
    except (ValueError, TypeError):
        return "$0.00"

def format_date(date_str):
    """Formats a database datetime string into a cleaner readable format.
    e.g., '2026-07-09 14:06:45' -> '09 Jul 2026, 02:06 PM'
    """
    if not date_str:
        return ""
    try:
        # SQLite DATETIME typically stores as 'YYYY-MM-DD HH:MM:SS' or ISO formats
        # We try standard parsing
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime("%d %b %Y, %I:%M %p")
            except ValueError:
                continue
        return date_str
    except Exception:
        return date_str
