import base64
import csv
import hashlib
import hmac
import html
import io
import json
import mimetypes
import os
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.parse
from datetime import datetime
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from restaurant_pos.database.connection import DatabaseManager
from restaurant_pos.models.food import Category, Food
from restaurant_pos.models.inventory import InventoryItem
from restaurant_pos.models.order import Order
from restaurant_pos.models.setting import Setting
from restaurant_pos.models.table import Table
from restaurant_pos.models.user import User
from restaurant_pos.utils.helpers import format_date, format_khr, format_usd
from restaurant_pos.utils.signals import signals


def _get_static_dir():
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, "restaurant_pos", "web", "static")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


def _get_icon_path():
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, "icon.ico")
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "icon.ico"))


def _resolve_db_dir():
    """Returns database directory from POS_DB_DIR, RENDER_DISK_PATH, or default repo database/."""
    env_dir = os.environ.get("POS_DB_DIR", "").strip()
    if env_dir:
        return os.path.abspath(env_dir)
    render_disk = os.environ.get("RENDER_DISK_PATH", "").strip()
    if render_disk:
        return os.path.abspath(os.path.join(render_disk, "database"))
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database"))


def _bootstrap_db_if_needed(db_dir):
    """Copies bundled restaurant.db into a fresh persistent disk if no DB file exists yet."""
    default_db_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database"))
    target_db = os.path.join(db_dir, "restaurant.db")
    seed_db = os.path.join(default_db_dir, "restaurant.db")
    if os.path.abspath(db_dir) != default_db_dir and not os.path.exists(target_db) and os.path.isfile(seed_db):
        os.makedirs(db_dir, exist_ok=True)
        shutil.copy2(seed_db, target_db)


def _get_uploads_dir():
    custom_uploads = os.environ.get("POS_UPLOAD_DIR", "").strip()
    if custom_uploads:
        uploads = os.path.join(os.path.abspath(custom_uploads), "foods")
    elif os.environ.get("POS_DB_DIR", "").strip() or os.environ.get("RENDER_DISK_PATH", "").strip():
        uploads = os.path.join(_resolve_db_dir(), "uploads", "foods")
    elif getattr(sys, "frozen", False):
        uploads = os.path.join(os.path.dirname(sys.executable), "uploads", "foods")
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
        uploads = os.path.join(base, "uploads", "foods")
    os.makedirs(uploads, exist_ok=True)
    return uploads


def _resolve_food_image_path(image_path):
    """Resolves a food image file across local PC paths and cloud uploads directory."""
    if not image_path:
        return None
    if os.path.isfile(image_path):
        return image_path
    basename = os.path.basename(str(image_path).replace("\\", "/"))
    if basename:
        candidate = os.path.join(_get_uploads_dir(), basename)
        if os.path.isfile(candidate):
            return candidate
    return None


def get_lan_ips():
    """Returns non-loopback IPv4 addresses on this machine for tablet Wi-Fi access."""
    ips = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and not ip.startswith("169.254.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    if not ips:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.5)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            if ip and not ip.startswith("127."):
                ips.append(ip)
        except Exception:
            pass
    return ips


_SESSIONS = {}
_REVOKED_TOKENS = set()
_SESSIONS_LOCK = threading.Lock()
_SESSION_COOKIE = "pos_session"
_REMEMBER_MAX_AGE = 30 * 24 * 60 * 60  # 30 days


def _get_session_secret():
    env_secret = os.environ.get("POS_SESSION_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    try:
        saved = Setting.get("web_session_secret", "").strip()
        if saved:
            return saved.encode("utf-8")
    except Exception:
        pass
    return b"kao-chum-pos-device-session-v1"


def _sign_remember_payload(payload_b64):
    return hmac.new(_get_session_secret(), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()


def _create_session(user, remember=False):
    if remember:
        payload = json.dumps({"uid": user.id, "exp": int(time.time()) + _REMEMBER_MAX_AGE}, separators=(",", ":"))
        payload_b64 = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii").rstrip("=")
        sig = _sign_remember_payload(payload_b64)
        return f"r1.{payload_b64}.{sig}"

    token = secrets.token_urlsafe(32)
    with _SESSIONS_LOCK:
        _SESSIONS[token] = {
            "user_id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
        }
    return token


def _get_session(token):
    if not token:
        return None
    user_id = None
    if token.startswith("r1."):
        with _SESSIONS_LOCK:
            if token in _REVOKED_TOKENS:
                return None
        parts = token.split(".", 2)
        if len(parts) != 3:
            return None
        _, payload_b64, sig = parts
        expected_sig = _sign_remember_payload(payload_b64)
        if not hmac.compare_digest(sig, expected_sig):
            return None
        try:
            padded = payload_b64 + "=" * (-len(payload_b64) % 4)
            data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
            if int(data.get("exp", 0)) <= int(time.time()):
                return None
            user_id = data.get("uid")
        except Exception:
            return None
    else:
        with _SESSIONS_LOCK:
            data = _SESSIONS.get(token)
        if not data:
            return None
        user_id = data["user_id"]

    # Re-verify user still exists and is active
    user = User.get_by_id(user_id)
    if not user or user.status != "active":
        _delete_session(token)
        return None
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
    }


def _delete_session(token):
    if token:
        with _SESSIONS_LOCK:
            _SESSIONS.pop(token, None)
            if token.startswith("r1."):
                _REVOKED_TOKENS.add(token)


def _save_base64_image(data_url):
    """Decodes a data:image/...;base64,... payload and writes it under uploads/foods/."""
    match = re.match(r"^data:image/([a-zA-Z0-9+.-]+);base64,(.+)$", data_url.strip(), re.DOTALL)
    if not match:
        return None
    ext = match.group(1).lower().replace("jpeg", "jpg")
    if ext not in ("png", "jpg", "webp", "gif"):
        ext = "png"
    raw = base64.b64decode(match.group(2))
    filename = f"food_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(4)}.{ext}"
    path = os.path.join(_get_uploads_dir(), filename)
    with open(path, "wb") as f:
        f.write(raw)
    return path


class POSWebHandler(BaseHTTPRequestHandler):
    server_version = "KohChomPOSWeb/1.0"

    def log_message(self, format, *args):
        # Keep console clean; only log errors if needed
        pass

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _is_https_request(self):
        return self.headers.get("X-Forwarded-Proto", "").lower() == "https"

    def _send_json(self, status_code, payload, set_cookie=None, cookie_max_age=None, clear_cookie=False):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        secure_attr = "; Secure" if self._is_https_request() else ""
        if set_cookie:
            max_age_attr = f"; Max-Age={int(cookie_max_age)}" if cookie_max_age else ""
            self.send_header(
                "Set-Cookie",
                f"{_SESSION_COOKIE}={set_cookie}; Path=/; HttpOnly{max_age_attr}; SameSite=Lax{secure_attr}",
            )
        elif clear_cookie:
            self.send_header("Set-Cookie", f"{_SESSION_COOKIE}=; Path=/; HttpOnly; Max-Age=0; SameSite=Lax{secure_attr}")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, status_code, content_type, data, extra_headers=None):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _serve_static_file(self, rel_path, content_type=None):
        static_root = os.path.realpath(_get_static_dir())
        target = os.path.realpath(os.path.join(static_root, rel_path))
        if not target.startswith(static_root + os.sep) and target != static_root:
            self._send_json(403, {"error": "Forbidden"})
            return
        if not os.path.isfile(target):
            self._send_json(404, {"error": "File not found"})
            return
        if not content_type:
            guessed, _ = mimetypes.guess_type(target)
            content_type = guessed or "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type = f"{content_type}; charset=utf-8"
        with open(target, "rb") as f:
            data = f.read()
        self._send_bytes(200, content_type, data, {"Cache-Control": "no-cache"})

    def _get_current_user(self):
        cookie_hdr = self.headers.get("Cookie", "")
        if not cookie_hdr:
            return None
        jar = cookies.SimpleCookie()
        try:
            jar.load(cookie_hdr)
        except Exception:
            return None
        morsel = jar.get(_SESSION_COOKIE)
        if not morsel:
            return None
        return _get_session(morsel.value)

    def _require_auth(self, roles=None):
        user = self._get_current_user()
        if not user:
            self._send_json(401, {"error": "Authentication required."})
            return None
        if roles and user["role"] not in roles:
            self._send_json(403, {"error": "Permission denied for your role."})
            return None
        return user

    def _get_session_token(self):
        cookie_hdr = self.headers.get("Cookie", "")
        if not cookie_hdr:
            return None
        jar = cookies.SimpleCookie()
        try:
            jar.load(cookie_hdr)
        except Exception:
            return None
        morsel = jar.get(_SESSION_COOKIE)
        return morsel.value if morsel else None

    def _store_info_payload(self):
        settings = Setting.get_all()
        port = self.server.server_port
        render_url = os.environ.get("RENDER_EXTERNAL_URL", "").strip() or settings.get("render_web_url", "").strip()
        return {
            "restaurant_name": settings.get("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)"),
            "restaurant_phone": settings.get("restaurant_phone", ""),
            "restaurant_address": settings.get("restaurant_address", ""),
            "tax_rate": float(settings.get("tax_rate", 0) or 0),
            "exchange_rate": float(settings.get("exchange_rate", 4100) or 4100),
            "theme": settings.get("theme", "dark"),
            "port": port,
            "render_web_url": render_url,
            "public_https_url": render_url or None,
        }

    # ==========================================================
    # HTTP GET Routing
    # ==========================================================
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        try:
            # 1. HTML Pages & PWA Assets
            if path in ("/", "/index.html"):
                return self._serve_static_file("index.html", "text/html")
            if path in ("/staff", "/staff/", "/order", "/order/"):
                return self._serve_static_file("staff.html", "text/html")
            if path in ("/manager", "/manager/"):
                return self._serve_static_file("manager.html", "text/html")
            if path == "/manifest.json":
                store_name = Setting.get("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)")
                manifest = {
                    "name": f"{store_name} - POS",
                    "short_name": "POS Tablet",
                    "start_url": "/",
                    "display": "standalone",
                    "background_color": "#0F172A",
                    "theme_color": "#FF7A00",
                    "icons": [{"src": "/icon.ico", "sizes": "64x64 128x128 256x256", "type": "image/x-icon"}],
                }
                return self._send_json(200, manifest)
            if path == "/icon.ico":
                icon_path = _get_icon_path()
                if os.path.isfile(icon_path):
                    with open(icon_path, "rb") as f:
                        return self._send_bytes(200, "image/x-icon", f.read(), {"Cache-Control": "public, max-age=86400"})
                return self._send_json(404, {"error": "Icon not found"})
            if path in ("/healthz", "/health"):
                return self._send_json(200, {"status": "ok", "service": "kao-chum-pos"})
            if path.startswith("/static/"):
                return self._serve_static_file(path[len("/static/"):])

            # 2. Auth & Public Store Branding
            if path == "/api/me":
                user = self._get_current_user()
                if not user:
                    return self._send_json(401, {"error": "Not authenticated"})
                return self._send_json(200, {"user": user})
            if path == "/api/store-info":
                return self._send_json(200, self._store_info_payload())

            # 3. Food image streaming
            if path.startswith("/api/food-image/"):
                food_id_str = path.split("/")[-1]
                if not food_id_str.isdigit():
                    return self._send_json(400, {"error": "Invalid food id"})
                food = Food.get_by_id(int(food_id_str))
                resolved_img = _resolve_food_image_path(food.image_path) if food else None
                if not resolved_img:
                    return self._send_json(404, {"error": "Image not found"})
                ctype, _ = mimetypes.guess_type(resolved_img)
                with open(resolved_img, "rb") as f:
                    return self._send_bytes(200, ctype or "image/jpeg", f.read(), {"Cache-Control": "public, max-age=300"})

            # 4. Shared POS Data (Staff + Manager)
            if path == "/api/tables":
                if not self._require_auth():
                    return
                tables = Table.get_all()
                pending_map = Order.get_pending_summary_by_table()
                result = []
                for t in tables:
                    p = pending_map.get(t.name, {"order_count": 0, "total_amount": 0.0})
                    result.append({
                        "id": t.id,
                        "name": t.name,
                        "status": t.status,
                        "pending_count": p["order_count"],
                        "pending_total": p["total_amount"],
                    })
                return self._send_json(200, {"tables": result})

            if path == "/api/categories":
                if not self._require_auth():
                    return
                cats = Category.get_all()
                return self._send_json(200, {
                    "categories": [{"id": c.id, "name": c.name, "description": c.description or ""} for c in cats]
                })

            if path == "/api/foods":
                if not self._require_auth():
                    return
                cat_id = query.get("category_id", [None])[0]
                search_q = query.get("search", [""])[0].strip()
                available_only = query.get("available_only", ["0"])[0] == "1"
                cid = int(cat_id) if cat_id and str(cat_id).isdigit() else None
                foods = Food.search(search_q, cid)
                items = []
                for f in foods:
                    if available_only and f.status != "available":
                        continue
                    has_image = bool(_resolve_food_image_path(f.image_path))
                    items.append({
                        "id": f.id,
                        "name": f.name,
                        "category_id": f.category_id,
                        "category_name": f.category_name or "General",
                        "price": f.price,
                        "description": f.description or "",
                        "status": f.status,
                        "stock_quantity": f.stock_quantity,
                        "has_image": has_image,
                        "image_url": f"/api/food-image/{f.id}" if has_image else None,
                    })
                return self._send_json(200, {"foods": items})

            if path.startswith("/api/tables/") and path.endswith("/pending"):
                if not self._require_auth():
                    return
                parts = path.split("/")
                table_name = urllib.parse.unquote(parts[3])
                order = Order.get_pending_for_table(table_name)
                return self._send_json(200, {"order": order.to_dict() if order else None})

            # 5. Manager System Routes (admin / manager only)
            if path == "/api/manager/dashboard":
                if not self._require_auth(("admin", "manager")):
                    return
                stats = Order.get_stats()
                pending_stats = Order.get_pending_stats()
                chart = Order.get_revenue_chart_data(period="daily", limit=7)
                best = Order.get_best_selling(limit=5)
                recent = [o.to_dict() for o in Order.get_all_with_items(limit=10)]
                return self._send_json(200, {
                    "stats": stats,
                    "pending_stats": pending_stats,
                    "chart_data": chart,
                    "best_sellers": best,
                    "recent_orders": recent,
                })

            if path == "/api/manager/orders":
                if not self._require_auth(("admin", "manager")):
                    return
                status_f = query.get("status", ["all"])[0]
                kitchen_f = query.get("kitchen_status", ["all"])[0]
                search_q = query.get("search", [""])[0].strip()
                start_d = query.get("start_date", [None])[0]
                end_d = query.get("end_date", [None])[0]
                limit = int(query.get("limit", ["150"])[0])
                orders = Order.get_all_with_items(
                    status_filter=status_f,
                    kitchen_filter=kitchen_f,
                    search=search_q,
                    start_date=start_d,
                    end_date=end_d,
                    limit=limit,
                )
                return self._send_json(200, {
                    "orders": [o.to_dict() for o in orders],
                    "pending_stats": Order.get_pending_stats(),
                })

            m_order_receipt = re.match(r"^/api/manager/orders/(\d+)/receipt$", path)
            if m_order_receipt:
                if not self._require_auth(("admin", "manager")):
                    return
                order = Order.get_by_id(int(m_order_receipt.group(1)))
                if not order:
                    return self._send_json(404, {"error": "Order not found"})
                receipt_html = self._build_receipt_html(order)
                return self._send_bytes(200, "text/html; charset=utf-8", receipt_html.encode("utf-8"))

            m_order = re.match(r"^/api/manager/orders/(\d+)$", path)
            if m_order:
                if not self._require_auth(("admin", "manager")):
                    return
                order = Order.get_by_id(int(m_order.group(1)))
                if not order:
                    return self._send_json(404, {"error": "Order not found"})
                return self._send_json(200, {"order": order.to_dict()})

            if path == "/api/manager/inventory":
                if not self._require_auth(("admin", "manager")):
                    return
                items = InventoryItem.get_all()
                return self._send_json(200, {
                    "items": [
                        {
                            "id": i.id,
                            "name": i.name,
                            "category": i.category,
                            "quantity": i.quantity,
                            "purchase_price": i.purchase_price,
                            "selling_price": i.selling_price,
                            "status": i.status,
                        } for i in items
                    ]
                })

            if path == "/api/manager/users":
                if not self._require_auth(("admin",)):
                    return
                users = User.get_all()
                return self._send_json(200, {
                    "users": [
                        {
                            "id": u.id,
                            "username": u.username,
                            "full_name": u.full_name,
                            "role": u.role,
                            "department": getattr(u, "department", "General"),
                            "salary": getattr(u, "salary", 0.0),
                            "status": u.status,
                        } for u in users
                    ]
                })

            if path == "/api/manager/settings":
                if not self._require_auth(("admin", "manager")):
                    return
                settings = Setting.get_all()
                settings.pop("gemini_api_key", None)
                return self._send_json(200, {"settings": settings})

            if path == "/api/manager/db/backup":
                if not self._require_auth(("admin",)):
                    return
                tmp_dir = tempfile.mkdtemp(prefix="pos_web_bkp_")
                try:
                    bkp_path = DatabaseManager().backup_database(tmp_dir)
                    filename = os.path.basename(bkp_path)
                    with open(bkp_path, "rb") as f:
                        data = f.read()
                    return self._send_bytes(
                        200,
                        "application/octet-stream",
                        data,
                        {
                            "Content-Disposition": f'attachment; filename="{filename}"',
                            "Cache-Control": "no-store",
                        },
                    )
                finally:
                    shutil.rmtree(tmp_dir, ignore_errors=True)

            if path == "/api/manager/reports/export.csv":
                if not self._require_auth(("admin", "manager")):
                    return
                today = datetime.now().strftime("%Y-%m-%d")
                start_d = query.get("start_date", [today])[0]
                end_d = query.get("end_date", [today])[0]
                orders = [o for o in Order.get_report_data(start_d, end_d) if o.status == "completed"]
                buf = io.StringIO()
                writer = csv.writer(buf)
                writer.writerow(["របាយការណ៍លក់លម្អិត (Detailed Sales Report)"])
                writer.writerow([f"កាលបរិច្ឆេទ: {start_d} ដល់ {end_d}"])
                writer.writerow([])
                writer.writerow(["Order ID", "Date", "Table", "Staff", "Subtotal (KHR)", "Discount (KHR)", "Tax (KHR)", "Grand Total (KHR)", "Payment"])
                total_rev = 0
                for o in orders:
                    writer.writerow([
                        o.order_number,
                        o.order_date,
                        o.table_number,
                        o.cashier_name or "System",
                        o.subtotal,
                        o.discount,
                        o.tax,
                        o.grand_total,
                        o.payment_method,
                    ])
                    total_rev += o.grand_total
                writer.writerow([])
                writer.writerow(["", "", "", "Total Revenue:", total_rev, "KHR"])
                csv_bytes = buf.getvalue().encode("utf-8-sig")
                return self._send_bytes(
                    200,
                    "text/csv; charset=utf-8",
                    csv_bytes,
                    {"Content-Disposition": f'attachment; filename="sales_report_{start_d}_to_{end_d}.csv"'},
                )

            self._send_json(404, {"error": "Endpoint not found"})
        except Exception as e:
            self._send_json(500, {"error": str(e)})

    # ==========================================================
    # HTTP POST / PUT / DELETE Routing
    # ==========================================================
    def do_POST(self):
        self._handle_write("POST")

    def do_PUT(self):
        self._handle_write("PUT")

    def do_DELETE(self):
        self._handle_write("DELETE")

    def _handle_write(self, method):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body() if method in ("POST", "PUT") else {}

            # 1. Auth
            if method == "POST" and path == "/api/login":
                username = str(body.get("username", "")).strip()
                password = str(body.get("password", "")).strip()
                remember = bool(body.get("remember", False))
                user = User.verify_login(username, password)
                if not user:
                    return self._send_json(401, {"error": "ឈ្មោះគណនី ឬលេខសម្ងាត់មិនត្រឹមត្រូវ!"})
                token = _create_session(user, remember=remember)
                redirect_url = "/manager" if user.role in ("admin", "manager") else "/staff"
                return self._send_json(
                    200,
                    {
                        "user": {
                            "id": user.id,
                            "username": user.username,
                            "full_name": user.full_name,
                            "role": user.role,
                        },
                        "redirect": redirect_url,
                        "remember": remember,
                    },
                    set_cookie=token,
                    cookie_max_age=_REMEMBER_MAX_AGE if remember else None,
                )

            if method == "POST" and path == "/api/logout":
                _delete_session(self._get_session_token())
                return self._send_json(200, {"ok": True}, clear_cookie=True)

            # 2. Legacy test_mobile_order.py compatibility (/orders/)
            if method == "POST" and path in ("/orders", "/orders/"):
                table_num = str(body.get("table_number", "1")).strip() or "1"
                items = body.get("items", [])
                note = str(body.get("note", "")).strip()
                tax_rate = float(Setting.get("tax_rate", 0) or 0)
                users = User.get_all()
                uid = users[0].id if users else None
                oid, onum = Order.create_pending(table_num, uid, items, note=note, order_source="mobile", tax_rate=tax_rate)
                signals.mobile_order_received.emit({"order_id": oid, "order_number": onum, "table_number": table_num})
                return self._send_json(201, {"order_id": oid, "order_number": onum, "table_number": table_num, "status": "pending"})

            # 3. Staff Tablet Order Submission
            if method == "POST" and path == "/api/tables":
                if not self._require_auth():
                    return
                raw_name = str(body.get("name", "")).strip()
                if raw_name.startswith("តុ "):
                    raw_name = raw_name[3:].strip()
                if not raw_name:
                    return self._send_json(400, {"error": "សូមបញ្ចូលលេខតុ (Table number is required)"})
                existing = next((t for t in Table.get_all() if t.name.lower() == raw_name.lower()), None)
                if existing:
                    return self._send_json(200, {"id": existing.id, "name": existing.name, "existed": True})
                tid = Table.create(raw_name)
                return self._send_json(201, {"id": tid, "name": raw_name, "existed": False})

            if method == "POST" and path == "/api/orders":
                user = self._require_auth()
                if not user:
                    return
                table_num = str(body.get("table_number", "")).strip()
                if not table_num:
                    return self._send_json(400, {"error": "សូមជ្រើសរើសតុជាមុនសិន (Please select a table)."})
                items = body.get("items", [])
                note = str(body.get("note", "")).strip()
                append_to_existing = bool(body.get("append_to_existing", True))
                tax_rate = float(Setting.get("tax_rate", 0) or 0)

                existing_pending = Order.get_pending_for_table(table_num) if append_to_existing else None
                if existing_pending:
                    oid, onum = Order.append_items_to_pending(existing_pending.id, items, note=note, tax_rate=tax_rate)
                else:
                    oid, onum = Order.create_pending(
                        table_num, user["id"], items, note=note, order_source="tablet", tax_rate=tax_rate
                    )

                order = Order.get_by_id(oid)
                signals.mobile_order_received.emit({
                    "order_id": oid,
                    "order_number": onum,
                    "table_number": table_num,
                    "staff_name": user["full_name"],
                })
                return self._send_json(201, {"order": order.to_dict()})

            # 4. Manager Order Operations
            m_kitchen = re.match(r"^/api/manager/orders/(\d+)/kitchen-status$", path)
            if method == "POST" and m_kitchen:
                if not self._require_auth(("admin", "manager")):
                    return
                new_status = str(body.get("kitchen_status", "")).upper()
                if new_status not in ("NEW", "COOKING", "READY", "SERVED"):
                    return self._send_json(400, {"error": "Invalid kitchen status"})
                Order.update_kitchen_status(int(m_kitchen.group(1)), new_status)
                order = Order.get_by_id(int(m_kitchen.group(1)))
                return self._send_json(200, {"order": order.to_dict() if order else None})

            m_checkout = re.match(r"^/api/manager/orders/(\d+)/checkout$", path)
            if method == "POST" and m_checkout:
                user = self._require_auth(("admin", "manager"))
                if not user:
                    return
                oid = int(m_checkout.group(1))
                pay_method = str(body.get("payment_method", "Cash"))
                discount_pct = float(body.get("discount_pct", 0) or 0)
                tax_rate = body.get("tax_rate", None)
                if tax_rate is None:
                    tax_rate = float(Setting.get("tax_rate", 0) or 0)
                Order.complete_payment(oid, pay_method, discount_pct=discount_pct, tax_rate=float(tax_rate), cashier_id=user["id"])
                order = Order.get_by_id(oid)
                return self._send_json(200, {"order": order.to_dict()})

            m_cancel = re.match(r"^/api/manager/orders/(\d+)/cancel$", path)
            if method == "POST" and m_cancel:
                if not self._require_auth(("admin", "manager")):
                    return
                oid = int(m_cancel.group(1))
                Order.cancel(oid)
                order = Order.get_by_id(oid)
                return self._send_json(200, {"order": order.to_dict()})

            # 5. Manager Menu & Categories CRUD
            if method == "POST" and path == "/api/manager/categories":
                if not self._require_auth(("admin", "manager")):
                    return
                name = str(body.get("name", "")).strip()
                desc = str(body.get("description", "")).strip()
                if not name:
                    return self._send_json(400, {"error": "Category name is required"})
                cid = Category.create(name, desc)
                return self._send_json(201, {"id": cid, "name": name})

            m_cat = re.match(r"^/api/manager/categories/(\d+)$", path)
            if method == "DELETE" and m_cat:
                if not self._require_auth(("admin", "manager")):
                    return
                Category.delete(int(m_cat.group(1)))
                return self._send_json(200, {"ok": True})

            if method == "POST" and path == "/api/manager/foods":
                if not self._require_auth(("admin", "manager")):
                    return
                name = str(body.get("name", "")).strip()
                cat_id = int(body.get("category_id"))
                price = float(body.get("price", 0))
                desc = str(body.get("description", "")).strip()
                status = str(body.get("status", "available"))
                stock = int(body.get("stock_quantity", -1))
                image_path = ""
                if body.get("image_data"):
                    saved = _save_base64_image(body["image_data"])
                    if saved:
                        image_path = saved
                if not name:
                    return self._send_json(400, {"error": "Food name is required"})
                fid = Food.create(name, cat_id, price, image_path, desc, status, stock)
                return self._send_json(201, {"id": fid})

            m_food = re.match(r"^/api/manager/foods/(\d+)$", path)
            if m_food and method in ("PUT", "DELETE"):
                if not self._require_auth(("admin", "manager")):
                    return
                fid = int(m_food.group(1))
                if method == "DELETE":
                    Food.delete(fid)
                    return self._send_json(200, {"ok": True})
                existing = Food.get_by_id(fid)
                if not existing:
                    return self._send_json(404, {"error": "Food not found"})
                image_path = existing.image_path or ""
                if body.get("image_data"):
                    saved = _save_base64_image(body["image_data"])
                    if saved:
                        image_path = saved
                Food.update(
                    fid,
                    str(body.get("name", existing.name)).strip(),
                    int(body.get("category_id", existing.category_id)),
                    float(body.get("price", existing.price)),
                    image_path,
                    str(body.get("description", existing.description or "")),
                    str(body.get("status", existing.status)),
                    int(body.get("stock_quantity", existing.stock_quantity)),
                )
                return self._send_json(200, {"ok": True})

            # 6. Manager Tables CRUD
            if method == "POST" and path == "/api/manager/tables":
                if not self._require_auth(("admin", "manager")):
                    return
                name = str(body.get("name", "")).strip()
                if not name:
                    return self._send_json(400, {"error": "Table name is required"})
                tid = Table.create(name)
                return self._send_json(201, {"id": tid, "name": name})

            m_table = re.match(r"^/api/manager/tables/(\d+)$", path)
            if m_table and method in ("PUT", "DELETE"):
                if not self._require_auth(("admin", "manager")):
                    return
                tid = int(m_table.group(1))
                if method == "DELETE":
                    Table.delete(tid)
                    return self._send_json(200, {"ok": True})
                name = str(body.get("name", "")).strip()
                if not name:
                    return self._send_json(400, {"error": "Table name is required"})
                Table.update(tid, name)
                return self._send_json(200, {"ok": True})

            # 7. Manager Inventory CRUD
            if method == "POST" and path == "/api/manager/inventory":
                if not self._require_auth(("admin", "manager")):
                    return
                iid = InventoryItem.create(
                    str(body.get("name", "")).strip(),
                    str(body.get("category", "សាច់")),
                    float(body.get("quantity", 0)),
                    float(body.get("purchase_price", 0)),
                    float(body.get("selling_price", 0)),
                )
                return self._send_json(201, {"id": iid})

            m_inv = re.match(r"^/api/manager/inventory/(\d+)$", path)
            if m_inv and method in ("PUT", "DELETE"):
                if not self._require_auth(("admin", "manager")):
                    return
                iid = int(m_inv.group(1))
                if method == "DELETE":
                    InventoryItem.delete(iid)
                    return self._send_json(200, {"ok": True})
                InventoryItem.update(
                    iid,
                    str(body.get("name", "")).strip(),
                    str(body.get("category", "សាច់")),
                    float(body.get("quantity", 0)),
                    float(body.get("purchase_price", 0)),
                    float(body.get("selling_price", 0)),
                    str(body.get("status", "active")),
                )
                return self._send_json(200, {"ok": True})

            # 8. Admin Users & Settings
            if method == "POST" and path == "/api/manager/users":
                if not self._require_auth(("admin",)):
                    return
                uid = User.create(
                    str(body.get("username", "")).strip(),
                    str(body.get("password", "")),
                    str(body.get("role", "cashier")),
                    str(body.get("full_name", "")).strip(),
                    department=str(body.get("department", "General")),
                    salary=float(body.get("salary", 0) or 0),
                )
                return self._send_json(201, {"id": uid})

            m_user_pw = re.match(r"^/api/manager/users/(\d+)/password$", path)
            if method == "POST" and m_user_pw:
                if not self._require_auth(("admin",)):
                    return
                new_pw = str(body.get("password", ""))
                if not new_pw:
                    return self._send_json(400, {"error": "Password required"})
                User.change_password(int(m_user_pw.group(1)), new_pw)
                return self._send_json(200, {"ok": True})

            m_user = re.match(r"^/api/manager/users/(\d+)$", path)
            if m_user and method in ("PUT", "DELETE"):
                admin_user = self._require_auth(("admin",))
                if not admin_user:
                    return
                uid = int(m_user.group(1))
                if method == "DELETE":
                    if uid == admin_user["id"]:
                        return self._send_json(400, {"error": "Cannot delete your own active account."})
                    User.delete(uid)
                    return self._send_json(200, {"ok": True})
                User.update(
                    uid,
                    str(body.get("full_name", "")).strip(),
                    str(body.get("role", "cashier")),
                    str(body.get("status", "active")),
                    department=str(body.get("department", "General")),
                    salary=float(body.get("salary", 0) or 0),
                )
                return self._send_json(200, {"ok": True})

            if method == "POST" and path == "/api/manager/settings":
                if not self._require_auth(("admin",)):
                    return
                allowed = ("restaurant_name", "restaurant_phone", "restaurant_address", "tax_rate", "exchange_rate", "printer_width", "theme", "render_web_url")
                to_save = {k: str(body[k]) for k in allowed if k in body}
                if to_save:
                    Setting.save_all(to_save)
                return self._send_json(200, {"ok": True})

            if method == "POST" and path == "/api/manager/db/restore":
                admin_user = self._require_auth(("admin",))
                if not admin_user:
                    return
                pwd = str(body.get("password", ""))
                if not pwd or not User.verify_login(admin_user["username"], pwd):
                    return self._send_json(403, {"error": "លេខសម្ងាត់ Admin មិនត្រឹមត្រូវ! (Invalid admin password)"})
                b64_payload = str(body.get("data_base64", "")).strip()
                if "," in b64_payload and b64_payload.startswith("data:"):
                    b64_payload = b64_payload.split(",", 1)[1]
                if not b64_payload:
                    return self._send_json(400, {"error": "No database file provided."})
                try:
                    raw = base64.b64decode(b64_payload, validate=True)
                except Exception:
                    return self._send_json(400, {"error": "Invalid base64 database file."})
                if len(raw) > 25 * 1024 * 1024:
                    return self._send_json(400, {"error": "Database file exceeds 25 MB limit."})
                if not raw.startswith(b"SQLite format 3\x00"):
                    return self._send_json(400, {"error": "Invalid SQLite (.db) file."})

                tmp_dir = tempfile.mkdtemp(prefix="pos_web_rst_")
                tmp_db = os.path.join(tmp_dir, "upload.db")
                try:
                    with open(tmp_db, "wb") as f:
                        f.write(raw)
                    check_conn = sqlite3.connect(tmp_db)
                    try:
                        tables = {
                            r[0]
                            for r in check_conn.execute(
                                "SELECT name FROM sqlite_master WHERE type='table';"
                            ).fetchall()
                        }
                    finally:
                        check_conn.close()
                    if not {"users", "orders", "foods", "settings"}.issubset(tables):
                        return self._send_json(400, {"error": "Uploaded file is not a valid POS database."})

                    db_mgr = DatabaseManager()
                    db_mgr.restore_database(tmp_db)
                    db_mgr.setup_database()
                    return self._send_json(200, {"ok": True, "message": "Database restored successfully."})
                finally:
                    shutil.rmtree(tmp_dir, ignore_errors=True)

            if method == "POST" and path == "/api/manager/db/reset":
                admin_user = self._require_auth(("admin",))
                if not admin_user:
                    return
                pwd = str(body.get("password", ""))
                if not pwd or not User.verify_login(admin_user["username"], pwd):
                    return self._send_json(403, {"error": "លេខសម្ងាត់ Admin មិនត្រឹមត្រូវ! (Invalid admin password)"})
                if body.get("confirm") != "RESET":
                    return self._send_json(400, {"error": "Confirmation 'RESET' is required."})
                db_mgr = DatabaseManager()
                conn = db_mgr.get_connection()
                try:
                    conn.execute("PRAGMA foreign_keys = OFF;")
                    for tbl in ("order_items", "orders", "foods", "categories", "tables", "inventory_items", "users", "settings"):
                        conn.execute(f"DROP TABLE IF EXISTS {tbl};")
                    conn.commit()
                    conn.execute("PRAGMA foreign_keys = ON;")
                finally:
                    conn.close()
                db_mgr.setup_database()
                return self._send_json(200, {"ok": True, "message": "System has been reset to factory defaults."})

            self._send_json(404, {"error": "Endpoint not found"})
        except ValueError as e:
            self._send_json(400, {"error": str(e)})
        except Exception as e:
            self._send_json(500, {"error": str(e)})

    def _build_receipt_html(self, order):
        store_name = html.escape(Setting.get("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)"))
        store_phone = html.escape(Setting.get("restaurant_phone", "012 999 888"))
        store_address = html.escape(Setting.get("restaurant_address", "Phnom Penh, Cambodia"))
        rate = float(Setting.get("exchange_rate", 4100) or 4100)
        items_rows = ""
        for it in order.items:
            items_rows += f"""
            <tr>
                <td>{html.escape(it.food_name)}<br><small>{it.quantity} x {html.escape(format_khr(it.price))}</small></td>
                <td style="text-align:right">{html.escape(format_khr(it.total_price))}</td>
            </tr>"""
        discount_row = f"<tr><td>Discount</td><td style='text-align:right;color:#dc2626'>-{html.escape(format_khr(order.discount))}</td></tr>" if order.discount > 0 else ""
        return f"""<!DOCTYPE html>
<html lang="km">
<head>
<meta charset="UTF-8">
<title>Receipt #{html.escape(order.order_number)}</title>
<style>
  body {{ font-family: 'Leelawadee UI', 'Khmer UI', 'Segoe UI', sans-serif; width: 320px; margin: 20px auto; color: #1e293b; font-size: 13px; }}
  .center {{ text-align: center; }}
  .title {{ font-size: 18px; font-weight: 700; }}
  .muted {{ color: #64748b; font-size: 11px; }}
  .line {{ border-top: 1px dashed #94a3b8; margin: 10px 0; }}
  table {{ width: 100%; border-collapse: collapse; }}
  td {{ padding: 4px 0; vertical-align: top; }}
  .grand {{ font-size: 16px; font-weight: 700; border-top: 1px solid #0f172a; padding-top: 6px; }}
  .btn-print {{ display: block; width: 100%; padding: 10px; margin-bottom: 15px; background: #FF7A00; color: #fff; border: none; border-radius: 8px; font-size: 14px; font-weight: 700; cursor: pointer; }}
  @media print {{ .btn-print {{ display: none; }} body {{ margin: 0; }} }}
</style>
</head>
<body>
  <button class="btn-print" onclick="window.print()">🖨️ បោះពុម្ពវិក្កយបត្រ (Print Receipt)</button>
  <div class="center">
    <div class="title">{store_name}</div>
    <div class="muted">{store_address}</div>
    <div class="muted">Tel: {store_phone}</div>
  </div>
  <div class="line"></div>
  <div>
    <b>Order #:</b> {html.escape(order.order_number)}<br>
    <b>Table:</b> {html.escape(str(order.table_number))}<br>
    <b>Date:</b> {html.escape(format_date(order.order_date))}<br>
    <b>Staff:</b> {html.escape(order.cashier_name or 'System')}<br>
    <b>Status:</b> {html.escape(order.status.upper())} ({html.escape(order.payment_method)})
  </div>
  <div class="line"></div>
  <table>{items_rows}</table>
  <div class="line"></div>
  <table>
    <tr><td>Subtotal</td><td style="text-align:right">{html.escape(format_khr(order.subtotal))}</td></tr>
    {discount_row}
    <tr><td>VAT</td><td style="text-align:right">{html.escape(format_khr(order.tax))}</td></tr>
    <tr><td class="grand">Grand Total</td><td class="grand" style="text-align:right">{html.escape(format_khr(order.grand_total))}</td></tr>
    <tr><td class="muted">Equiv. USD</td><td class="muted" style="text-align:right">{html.escape(format_usd(order.grand_total / rate))}</td></tr>
  </table>
  <div class="line"></div>
  <div class="center muted">សូមអរគុណ សូមអញ្ជើញមកពិសាម្តងទៀត!<br>Thank You &amp; See You Again!</div>
</body>
</html>"""


class POSWebServer:
    """Manages the embedded ThreadingHTTPServer (bound to 0.0.0.0:$PORT for Render or local run)."""

    def __init__(self, host="0.0.0.0", port=8000):
        self.host = host
        self.port = port
        self.httpd = None
        self.thread = None

    def start(self):
        if self.httpd is not None:
            return True
        try:
            self.httpd = ThreadingHTTPServer((self.host, self.port), POSWebHandler)
            self.httpd.daemon_threads = True
            self.port = self.httpd.server_port
            self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
            self.thread.start()
            return True
        except OSError as e:
            print(f"Warning: Could not bind POS Web Server on port {self.port}: {e}")
            self.httpd = None
            return False

    def stop(self):
        if self.httpd is not None:
            try:
                self.httpd.shutdown()
                self.httpd.server_close()
            except Exception:
                pass
            self.httpd = None


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            try:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")
            except Exception:
                pass

    db_dir = _resolve_db_dir()
    _bootstrap_db_if_needed(db_dir)
    DatabaseManager.initialize(db_dir)

    port = int(os.environ.get("PORT", "8000"))
    server = POSWebServer(host="0.0.0.0", port=port)
    if server.start():
        stop_event = threading.Event()

        def _handle_sig(_signum, _frame):
            stop_event.set()
            threading.Thread(target=server.stop, daemon=True).start()

        for sig_name in ("SIGINT", "SIGTERM"):
            sig = getattr(signal, sig_name, None)
            if sig is not None:
                try:
                    signal.signal(sig, _handle_sig)
                except Exception:
                    pass

        render_url = os.environ.get("RENDER_EXTERNAL_URL", "").strip()
        print(f"POS Web Server listening on http://0.0.0.0:{server.port}", flush=True)
        print(f"Database directory: {db_dir}", flush=True)
        if render_url:
            print(f"Render Public URL: {render_url}", flush=True)
        else:
            for ip in get_lan_ips():
                print(f"  Local/LAN: http://{ip}:{server.port}", flush=True)
        print("Portals: /staff (Staff Tablet Order) | /manager (Manager System) | /healthz", flush=True)
        try:
            server.thread.join()
        except KeyboardInterrupt:
            server.stop()


if __name__ == "__main__":
    main()
