from restaurant_pos.database.connection import DatabaseManager

class InventoryItem:
    def __init__(self, id, name, category, quantity, purchase_price, selling_price, status='active'):
        self.id = id
        self.name = name
        self.category = category
        self.quantity = quantity
        self.purchase_price = purchase_price
        self.selling_price = selling_price
        self.status = status

    @classmethod
    def get_all(cls):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM inventory_items ORDER BY id DESC;")
            rows = cursor.fetchall()
            return [cls(**dict(row)) for row in rows]
        finally:
            conn.close()

    @classmethod
    def create(cls, name, category, quantity, purchase_price, selling_price):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO inventory_items (name, category, quantity, purchase_price, selling_price)
                VALUES (?, ?, ?, ?, ?);
            """, (name, category, quantity, purchase_price, selling_price))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def update(cls, item_id, name, category, quantity, purchase_price, selling_price, status='active'):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE inventory_items 
                SET name=?, category=?, quantity=?, purchase_price=?, selling_price=?, status=?
                WHERE id=?;
            """, (name, category, quantity, purchase_price, selling_price, status, item_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def delete(cls, item_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM inventory_items WHERE id=?;", (item_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
