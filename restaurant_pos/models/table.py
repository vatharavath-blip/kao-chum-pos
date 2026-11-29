from restaurant_pos.database.connection import DatabaseManager
import sqlite3

class Table:
    def __init__(self, id, name, status='active'):
        self.id = id
        self.name = name
        self.status = status

    @staticmethod
    def get_all():
        conn = DatabaseManager().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tables WHERE status='active' ORDER BY id ASC")
            rows = cursor.fetchall()
            return [Table(row['id'], row['name'], row['status']) for row in rows]
        finally:
            conn.close()

    @staticmethod
    def create(name):
        conn = DatabaseManager().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO tables (name, status) VALUES (?, 'active')", (name,))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError(f"Table name '{name}' already exists.")
        finally:
            conn.close()

    @staticmethod
    def update(id, name):
        conn = DatabaseManager().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE tables SET name=? WHERE id=?", (name, id))
            conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"Table name '{name}' already exists.")
        finally:
            conn.close()

    @staticmethod
    def delete(id):
        conn = DatabaseManager().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tables WHERE id=?", (id,))
            conn.commit()
        finally:
            conn.close()
