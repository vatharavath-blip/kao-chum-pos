from restaurant_pos.database.connection import DatabaseManager

class Category:
    def __init__(self, id, name, description):
        self.id = id
        self.name = name
        self.description = description

    @classmethod
    def get_all(cls):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM categories ORDER BY name;")
            rows = cursor.fetchall()
            return [cls(row['id'], row['name'], row['description']) for row in rows]
        finally:
            conn.close()

    @classmethod
    def get_by_id(cls, category_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM categories WHERE id = ?;", (category_id,))
            row = cursor.fetchone()
            if row:
                return cls(row['id'], row['name'], row['description'])
            return None
        finally:
            conn.close()

    @classmethod
    def create(cls, name, description):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO categories (name, description) VALUES (?, ?);", (name, description))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def update(cls, category_id, name, description):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE categories SET name = ?, description = ? WHERE id = ?;", (name, description, category_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def delete(cls, category_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM categories WHERE id = ?;", (category_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()


class Food:
    def __init__(self, id, name, category_id, price, image_path, description, status, stock_quantity, category_name=None):
        self.id = id
        self.name = name
        self.category_id = category_id
        self.price = price
        self.image_path = image_path
        self.description = description
        self.status = status
        self.stock_quantity = stock_quantity
        self.category_name = category_name

    @classmethod
    def get_all(cls):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT f.*, c.name as category_name 
                FROM foods f
                LEFT JOIN categories c ON f.category_id = c.id
                ORDER BY f.name;
            """)
            rows = cursor.fetchall()
            return [
                cls(
                    id=row['id'],
                    name=row['name'],
                    category_id=row['category_id'],
                    price=row['price'],
                    image_path=row['image_path'],
                    description=row['description'],
                    status=row['status'],
                    stock_quantity=row['stock_quantity'],
                    category_name=row['category_name']
                ) for row in rows
            ]
        finally:
            conn.close()

    @classmethod
    def get_by_category(cls, category_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT f.*, c.name as category_name 
                FROM foods f
                LEFT JOIN categories c ON f.category_id = c.id
                WHERE f.category_id = ?
                ORDER BY f.name;
            """, (category_id,))
            rows = cursor.fetchall()
            return [
                cls(
                    id=row['id'],
                    name=row['name'],
                    category_id=row['category_id'],
                    price=row['price'],
                    image_path=row['image_path'],
                    description=row['description'],
                    status=row['status'],
                    stock_quantity=row['stock_quantity'],
                    category_name=row['category_name']
                ) for row in rows
            ]
        finally:
            conn.close()

    @classmethod
    def search(cls, query, category_id=None):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            sql = """
                SELECT f.*, c.name as category_name 
                FROM foods f
                LEFT JOIN categories c ON f.category_id = c.id
                WHERE f.name LIKE ?
            """
            params = [f"%{query}%"]
            
            if category_id is not None:
                sql += " AND f.category_id = ?"
                params.append(category_id)
                
            sql += " ORDER BY f.name;"
            
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [
                cls(
                    id=row['id'],
                    name=row['name'],
                    category_id=row['category_id'],
                    price=row['price'],
                    image_path=row['image_path'],
                    description=row['description'],
                    status=row['status'],
                    stock_quantity=row['stock_quantity'],
                    category_name=row['category_name']
                ) for row in rows
            ]
        finally:
            conn.close()

    @classmethod
    def get_by_id(cls, food_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT f.*, c.name as category_name 
                FROM foods f
                LEFT JOIN categories c ON f.category_id = c.id
                WHERE f.id = ?;
            """, (food_id,))
            row = cursor.fetchone()
            if row:
                return cls(
                    id=row['id'],
                    name=row['name'],
                    category_id=row['category_id'],
                    price=row['price'],
                    image_path=row['image_path'],
                    description=row['description'],
                    status=row['status'],
                    stock_quantity=row['stock_quantity'],
                    category_name=row['category_name']
                )
            return None
        finally:
            conn.close()

    @classmethod
    def create(cls, name, category_id, price, image_path, description, status, stock_quantity):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO foods (name, category_id, price, image_path, description, status, stock_quantity)
                VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (name, category_id, price, image_path, description, status, stock_quantity))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def update(cls, food_id, name, category_id, price, image_path, description, status, stock_quantity):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE foods 
                SET name = ?, category_id = ?, price = ?, image_path = ?, description = ?, status = ?, stock_quantity = ?
                WHERE id = ?;
            """, (name, category_id, price, image_path, description, status, stock_quantity, food_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def delete(cls, food_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM foods WHERE id = ?;", (food_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def delete_multiple(cls, food_ids):
        if not food_ids:
            return False
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            placeholders = ','.join('?' for _ in food_ids)
            cursor.execute(f"DELETE FROM foods WHERE id IN ({placeholders});", tuple(food_ids))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def delete_all(cls):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM foods;")
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def reduce_stock(cls, conn, food_id, quantity):
        """Reduces the stock quantity of a food item by a specific amount.
        Can run within an active transaction using the provided connection.
        If stock_quantity is -1, it means unlimited stock, so we skip reduction.
        """
        cursor = conn.cursor()
        # Fetch current stock
        cursor.execute("SELECT stock_quantity, name FROM foods WHERE id = ?;", (food_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError(f"Food item with ID {food_id} not found.")
            
        current_stock = row['stock_quantity']
        if current_stock == -1:
            return True # Unlimited stock
            
        if current_stock < quantity:
            raise ValueError(f"សោកស្តាយ! ទំនិញ '{row['name']}' មានស្តុកមិនគ្រប់គ្រាន់ទេ (មានក្នុងស្តុក: {current_stock})។")
            
        cursor.execute(
            "UPDATE foods SET stock_quantity = stock_quantity - ? WHERE id = ?;",
            (quantity, food_id)
        )
        return True
