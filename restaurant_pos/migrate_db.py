import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'database', 'restaurant.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if kitchen_status column exists
    cursor.execute("PRAGMA table_info(orders);")
    columns = [row[1] for row in cursor.fetchall()]
    
    if 'kitchen_status' not in columns:
        cursor.execute("ALTER TABLE orders ADD COLUMN kitchen_status TEXT NOT NULL DEFAULT 'NEW';")
        conn.commit()
    
    conn.close()

if __name__ == '__main__':
    migrate()
