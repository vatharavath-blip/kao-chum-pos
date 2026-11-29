import os
import sqlite3
import hashlib
import shutil
from datetime import datetime

class DatabaseManager:
    _instance = None
    _db_path = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(DatabaseManager, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    @classmethod
    def initialize(cls, db_dir):
        os.makedirs(db_dir, exist_ok=True)
        cls._db_path = os.path.join(db_dir, "restaurant.db")
        manager = cls()
        manager.setup_database()

    def get_connection(self):
        if not self._db_path:
            raise ValueError("DatabaseManager not initialized. Call initialize(db_dir) first.")
        conn = sqlite3.connect(self._db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 15000;")
        return conn

    def setup_database(self):
        """Creates tables if they don't exist and seeds default data."""
        schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
        
        conn = self.get_connection()
        try:
            # Check if tables already exist
            cursor = conn.cursor()
            
            # Ensure inventory_items exists even if users exists (for updates)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('សាច់', 'បន្លែរ', 'គ្រឿងទេស', 'ភេសជ្ជៈ', '+ផ្សេង')),
                quantity REAL NOT NULL DEFAULT 0,
                purchase_price REAL NOT NULL DEFAULT 0,
                selling_price REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active'
            );
            """)
            
            # Ensure tables table exists (for updates)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS tables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive'))
            );
            """)
            
            # Ensure users table has department and salary columns (for existing databases)
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN department TEXT DEFAULT 'General';")
            except sqlite3.OperationalError:
                pass # Column already exists
                
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN salary REAL DEFAULT 0;")
            except sqlite3.OperationalError:
                pass # Column already exists
            
            conn.commit()
            
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
            exists = cursor.fetchone()
            
            if not exists:
                print("Database tables not found. Initializing schema...")
                with open(schema_path, "r", encoding="utf-8") as f:
                    schema_sql = f.read()
                conn.executescript(schema_sql)
                conn.commit()
                self._seed_default_data(conn)

            # Enable WAL mode for safe concurrent access between Desktop POS and Web servers
            try:
                conn.execute("PRAGMA journal_mode = WAL;")
            except Exception:
                pass

            # Migrate orders table if it lacks 'pending' status / 'Pending' payment_method / order_source / note
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='orders';")
            orders_row = cursor.fetchone()
            if orders_row and "'pending'" not in (orders_row["sql"] or ""):
                self._migrate_orders_table(conn)
        except Exception as e:
            conn.rollback()
            print(f"Error setting up database: {e}")
            raise e
        finally:
            conn.close()

    def _migrate_orders_table(self, conn):
        """Upgrades legacy orders table CHECK constraints and adds order_source/note columns losslessly."""
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(orders);")
        existing_cols = {row["name"] for row in cursor.fetchall()}

        kitchen_expr = "COALESCE(kitchen_status, 'NEW')" if "kitchen_status" in existing_cols else "'NEW'"
        source_expr = "COALESCE(order_source, 'desktop')" if "order_source" in existing_cols else "'desktop'"
        note_expr = "COALESCE(note, '')" if "note" in existing_cols else "''"

        conn.commit()
        conn.execute("PRAGMA foreign_keys = OFF;")
        try:
            conn.execute("BEGIN TRANSACTION;")
            cursor.execute("""
                CREATE TABLE orders_migrated (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_number TEXT NOT NULL UNIQUE,
                    table_number TEXT NOT NULL,
                    user_id INTEGER,
                    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    subtotal REAL NOT NULL,
                    discount REAL NOT NULL DEFAULT 0,
                    tax REAL NOT NULL DEFAULT 0,
                    grand_total REAL NOT NULL,
                    payment_method TEXT NOT NULL CHECK(payment_method IN ('Cash', 'ABA', 'Card', 'Pending')),
                    status TEXT NOT NULL DEFAULT 'completed' CHECK(status IN ('pending', 'completed', 'cancelled')),
                    kitchen_status TEXT NOT NULL DEFAULT 'NEW' CHECK(kitchen_status IN ('NEW', 'COOKING', 'READY', 'SERVED', 'NONE')),
                    order_source TEXT DEFAULT 'desktop',
                    note TEXT DEFAULT '',
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
                );
            """)
            cursor.execute(f"""
                INSERT INTO orders_migrated (
                    id, order_number, table_number, user_id, order_date,
                    subtotal, discount, tax, grand_total, payment_method, status,
                    kitchen_status, order_source, note
                )
                SELECT
                    id, order_number, table_number, user_id, order_date,
                    subtotal, discount, tax, grand_total, payment_method, status,
                    {kitchen_expr}, {source_expr}, {note_expr}
                FROM orders;
            """)
            cursor.execute("DROP TABLE orders;")
            cursor.execute("ALTER TABLE orders_migrated RENAME TO orders;")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.execute("PRAGMA foreign_keys = ON;")

    def _seed_default_data(self, conn):
        """Seeds default users, categories, foods, and system settings."""
        cursor = conn.cursor()
        
        # 1. Seed Users (passwords hashed using SHA-256)
        users = [
            ("admin", hashlib.sha256("admin".encode('utf-8')).hexdigest(), "admin", "Admin Owner"),
            ("manager", hashlib.sha256("manager".encode('utf-8')).hexdigest(), "manager", "Manager Lead"),
            ("cashier", hashlib.sha256("cashier".encode('utf-8')).hexdigest(), "cashier", "Cashier Staff")
        ]
        cursor.executemany(
            "INSERT INTO users (username, password_hash, role, full_name) VALUES (?, ?, ?, ?);",
            users
        )

        # 2. Seed Categories
        categories = [
            ("សាច់អាំង (BBQ Meat)", "សាច់គោ សាច់ជ្រូក គ្រឿងសមុទ្រ សម្រាប់អាំង"),
            ("ស៊ុប (Soup & Pot)", "ស៊ុបគីមឈី ស៊ុបតុងយាំ ឆ្នាំងភ្លើង"),
            ("គ្រឿងក្លែម & ម្ហូបថែម (Side Dishes)", "គីមឈី បន្លែ សាច់ថែម"),
            ("ភេសជ្ជៈ (Beverages)", "ស្រាបៀរ ទឹកក្រូច ទឹកបរិសុទ្ធ")
        ]
        cursor.executemany(
            "INSERT INTO categories (name, description) VALUES (?, ?);",
            categories
        )

        # 3. Seed Foods (price in KHR)
        # category_ids will be 1, 2, 3, 4 because of autoincrement in SQLite starting at 1
        foods = [
            # BBQ Meat (category_id = 1)
            ("សាច់គោជោមពិសេស (Koh Chom Beef Special)", 1, 28000, "", "សាច់គោជោមបន្ទះស្តើងៗ លាបទឹកជ្រលក់ពិសេស", "available", 50),
            ("សាច់ជ្រូកបីជាន់អាំង (Pork Belly BBQ)", 1, 16000, "", "សាច់ជ្រូកបីជាន់បន្ទះក្រាស់ៗ ផុយឆ្ងាញ់", "available", 80),
            ("គ្រឿងសមុទ្រអាំងចម្រុះ (Mixed BBQ Seafood)", 1, 35000, "", "មឹក បង្គា គ្រំចង្រ្កានអាំង", "available", 30),
            
            # Soup (category_id = 2)
            ("ស៊ុបគីមឈីឆ្នាំងដី (Kimchi Soup Pot)", 2, 20000, "", "ស៊ុបគីមឈីរសជាតិហឹរដិតដល់ បម្រើក្នុងឆ្នាំងដី", "available", 40),
            ("ស៊ុបគោជោមពិសេស (Koh Chom Beef Soup)", 2, 24000, "", "ស៊ុបឆ្អឹងគោជម្រុះបន្លែ និងគ្រឿងផ្សំខ្មែរ", "available", 35),
            
            # Side Dishes (category_id = 3)
            ("គីមឈីចានតូច (Side Kimchi)", 3, 4000, "", "គីមឈីធ្វើថ្មីៗរសជាតិដើម", "available", 150),
            ("បន្លែស្រស់ចម្រុះ (Fresh Vegetables Box)", 3, 6000, "", "បន្លែ និងផ្សិតចម្រុះសម្រាប់អាំង និងស៊ុប", "available", 100),
            ("មីស៊ុបថែម (Extra Soup Noodle)", 3, 2000, "", "មីលឿង ឬមីកញ្ចប់សម្រាប់ថែម", "available", 200),
            
            # Beverages (category_id = 4)
            ("កូកាកូឡា (Coca Cola)", 4, 3000, "", "កូកាកូឡាកំប៉ុងត្រជាក់", "available", 300),
            ("ទឹកក្រូចអាយស៍ (IZE Fruit Punch)", 4, 2500, "", "ទឹកក្រូចអាយស៍កំប៉ុង", "available", 250),
            ("ស្រាបៀរហ្គេនស្បឺក (Ganzberg Beer)", 4, 4500, "", "ស្រាបៀរហ្គេនស្បឺកកំប៉ុង", "available", 400),
            ("ទឹកបរិសុទ្ធ (Pure Water)", 4, 1500, "", "ទឹកបរិសុទ្ធដបតូច", "available", 500)
        ]
        cursor.executemany(
            "INSERT INTO foods (name, category_id, price, image_path, description, status, stock_quantity) VALUES (?, ?, ?, ?, ?, ?, ?);",
            foods
        )

        # 4. Seed Settings
        settings = [
            ("restaurant_name", "ផ្ទះគោជុំ (Kao Chum BBQ)"),
            ("restaurant_address", "ផ្ទះលេខ ១២ ផ្លូវ ២៧១ ភ្នំពេញ ព្រះរាជាណាចក្រកម្ពុជា"),
            ("restaurant_phone", "012 999 888 / 098 777 666"),
            ("restaurant_logo", ""),
            ("currency", "៛"),
            ("exchange_rate", "4100"),
            ("tax_rate", "10"),
            ("printer_width", "80mm"),
            ("theme", "dark"), # Default is premium dark mode
            ("language", "khmer")
        ]
        cursor.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?);",
            settings
        )

        conn.commit()
        
        # 5. Seed Tables if empty
        cursor.execute("SELECT COUNT(*) as count FROM tables")
        if cursor.fetchone()['count'] == 0:
            tables_data = [(f"Table {i}",) for i in range(1, 21)]
            cursor.executemany("INSERT INTO tables (name) VALUES (?);", tables_data)
            conn.commit()
            
        print("Database seeded successfully with sample BBQ data.")

    def backup_database(self, destination_dir):
        """Backups the database file to a specified directory."""
        if not self._db_path or not os.path.exists(self._db_path):
            raise ValueError("No active database to backup.")
        os.makedirs(destination_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file_name = f"restaurant_backup_{timestamp}.db"
        backup_path = os.path.join(destination_dir, backup_file_name)
        
        # Connect to DB and run online backup to avoid file locks
        src_conn = sqlite3.connect(self._db_path)
        dest_conn = sqlite3.connect(backup_path)
        try:
            with dest_conn:
                src_conn.backup(dest_conn)
            print(f"Database backup created: {os.path.basename(backup_path)}")
            return backup_path
        except Exception as e:
            print(f"Backup failed: {e}")
            raise e
        finally:
            dest_conn.close()
            src_conn.close()

    def restore_database(self, backup_path):
        """Restores the database from a backup file."""
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        if not self._db_path:
            raise ValueError("DatabaseManager is not initialized.")
        
        # Connect to DB and run online restore
        dest_conn = sqlite3.connect(self._db_path)
        src_conn = sqlite3.connect(backup_path)
        try:
            with dest_conn:
                src_conn.backup(dest_conn)
            print(f"Database restored from: {os.path.basename(backup_path)}")
            return True
        except Exception as e:
            print(f"Restore failed: {e}")
            raise e
        finally:
            src_conn.close()
            dest_conn.close()
