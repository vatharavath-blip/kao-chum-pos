from datetime import datetime
from restaurant_pos.database.connection import DatabaseManager
from restaurant_pos.models.food import Food

class OrderItem:
    def __init__(self, id, order_id, food_id, food_name, quantity, price, total_price):
        self.id = id
        self.order_id = order_id
        self.food_id = food_id
        self.food_name = food_name
        self.quantity = quantity
        self.price = price
        self.total_price = total_price

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "food_id": self.food_id,
            "food_name": self.food_name,
            "quantity": self.quantity,
            "price": self.price,
            "total_price": self.total_price,
        }


class Order:
    def __init__(
        self, id, order_number, table_number, user_id, order_date,
        subtotal, discount, tax, grand_total, payment_method, status,
        cashier_name=None, items=None, kitchen_status='NEW',
        order_source='desktop', note=''
    ):
        self.id = id
        self.order_number = order_number
        self.table_number = table_number
        self.user_id = user_id
        self.order_date = order_date
        self.subtotal = subtotal
        self.discount = discount
        self.tax = tax
        self.grand_total = grand_total
        self.payment_method = payment_method
        self.status = status
        self.kitchen_status = kitchen_status
        self.cashier_name = cashier_name
        self.items = items if items is not None else []
        self.order_source = order_source or 'desktop'
        self.note = note or ''

    def to_dict(self):
        return {
            "id": self.id,
            "order_number": self.order_number,
            "table_number": self.table_number,
            "user_id": self.user_id,
            "order_date": self.order_date,
            "subtotal": self.subtotal,
            "discount": self.discount,
            "tax": self.tax,
            "grand_total": self.grand_total,
            "payment_method": self.payment_method,
            "status": self.status,
            "kitchen_status": self.kitchen_status,
            "cashier_name": self.cashier_name or "System",
            "order_source": self.order_source,
            "note": self.note,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def _from_row(cls, row, items=None):
        keys = set(row.keys())
        return cls(
            id=row['id'],
            order_number=row['order_number'],
            table_number=row['table_number'],
            user_id=row['user_id'],
            order_date=row['order_date'],
            subtotal=row['subtotal'],
            discount=row['discount'],
            tax=row['tax'],
            grand_total=row['grand_total'],
            payment_method=row['payment_method'],
            status=row['status'],
            cashier_name=row['cashier_name'] if 'cashier_name' in keys else None,
            items=items,
            kitchen_status=row['kitchen_status'] if 'kitchen_status' in keys and row['kitchen_status'] else 'NEW',
            order_source=row['order_source'] if 'order_source' in keys and row['order_source'] else 'desktop',
            note=row['note'] if 'note' in keys and row['note'] else '',
        )

    @classmethod
    def _fetch_items_map(cls, cursor, order_ids):
        if not order_ids:
            return {}
        placeholders = ','.join('?' for _ in order_ids)
        cursor.execute(f"""
            SELECT oi.*, f.name as food_name
            FROM order_items oi
            LEFT JOIN foods f ON oi.food_id = f.id
            WHERE oi.order_id IN ({placeholders})
            ORDER BY oi.id ASC;
        """, tuple(order_ids))
        items_map = {oid: [] for oid in order_ids}
        for item_row in cursor.fetchall():
            oid = item_row['order_id']
            items_map.setdefault(oid, []).append(
                OrderItem(
                    id=item_row['id'],
                    order_id=oid,
                    food_id=item_row['food_id'],
                    food_name=item_row['food_name'] or "Unknown/Deleted Food",
                    quantity=item_row['quantity'],
                    price=item_row['price'],
                    total_price=item_row['total_price'],
                )
            )
        return items_map

    @classmethod
    def generate_next_order_number(cls):
        """Generates order number like ORD-YYYYMMDD-XXXX (next sequential number)."""
        today_str = datetime.now().strftime("%Y%m%d")
        prefix = f"ORD-{today_str}-"
        
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT order_number FROM orders WHERE order_number LIKE ? ORDER BY id DESC LIMIT 1;",
                (prefix + "%",)
            )
            row = cursor.fetchone()
            if row:
                last_num = row['order_number']
                last_seq = int(last_num.split("-")[-1])
                next_seq = last_seq + 1
            else:
                next_seq = 1
                
            return f"{prefix}{next_seq:04d}"
        finally:
            conn.close()

    @classmethod
    def create(cls, table_number, user_id, subtotal, discount, tax, grand_total, payment_method, cart_items):
        """Creates an order, registers order items, and reduces stock levels.
        All database statements run within a single transaction.
        cart_items is a list of dicts: {'food_id': int, 'quantity': int, 'price': float}
        """
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            # Begin explicit transaction
            conn.execute("BEGIN TRANSACTION;")
            
            # 1. Generate Order Number
            order_number = cls.generate_next_order_number()
            
            # 2. Insert Order
            cursor.execute("""
                INSERT INTO orders (order_number, table_number, user_id, subtotal, discount, tax, grand_total, payment_method, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'completed');
            """, (order_number, table_number, user_id, subtotal, discount, tax, grand_total, payment_method))
            
            order_id = cursor.lastrowid
            
            # 3. Insert Items & Adjust Stock
            for item in cart_items:
                food_id = item['food_id']
                quantity = item['quantity']
                price = item['price']
                total_price = quantity * price
                
                # Check & Reduce Stock
                Food.reduce_stock(conn, food_id, quantity)
                
                cursor.execute("""
                    INSERT INTO order_items (order_id, food_id, quantity, price, total_price)
                    VALUES (?, ?, ?, ?, ?);
                """, (order_id, food_id, quantity, price, total_price))
                
            conn.commit()
            return order_id, order_number
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def cancel(cls, order_id):
        """Cancels an order and restores stock levels for all its items."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            
            # Verify order status
            cursor.execute("SELECT status FROM orders WHERE id = ?;", (order_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Order not found.")
            if row['status'] == 'cancelled':
                raise ValueError("Order is already cancelled.")
                
            # Fetch all items to restore stock
            cursor.execute("SELECT food_id, quantity FROM order_items WHERE order_id = ?;", (order_id,))
            items = cursor.fetchall()
            
            for item in items:
                food_id = item['food_id']
                qty = item['quantity']
                
                # Check if item exists and has limited stock (not -1)
                cursor.execute("SELECT stock_quantity FROM foods WHERE id = ?;", (food_id,))
                food_row = cursor.fetchone()
                if food_row and food_row['stock_quantity'] != -1:
                    cursor.execute(
                        "UPDATE foods SET stock_quantity = stock_quantity + ? WHERE id = ?;",
                        (qty, food_id)
                    )
                    
            # Update order status
            cursor.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?;", (order_id,))
            
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def update_kitchen_status(cls, order_id, new_status):
        """Updates the kitchen_status for a specific order."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE orders SET kitchen_status = ? WHERE id = ?;", (new_status, order_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def get_active_kitchen_orders(cls):
        """Fetches all orders that are not SERVED or CANCELLED."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT o.*, u.full_name as cashier_name 
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                WHERE o.kitchen_status != 'SERVED' AND o.status != 'cancelled'
                ORDER BY o.id ASC;
            """)
            rows = cursor.fetchall()
            orders = []
            for row in rows:
                order = cls(
                    id=row['id'],
                    order_number=row['order_number'],
                    table_number=row['table_number'],
                    user_id=row['user_id'],
                    order_date=row['order_date'],
                    subtotal=row['subtotal'],
                    discount=row['discount'],
                    tax=row['tax'],
                    grand_total=row['grand_total'],
                    payment_method=row['payment_method'],
                    status=row['status'],
                    cashier_name=row['cashier_name'],
                    kitchen_status=row['kitchen_status'] if 'kitchen_status' in row.keys() else 'NEW'
                )
                
                # Fetch items for this order
                cursor.execute("""
                    SELECT oi.*, f.name as food_name 
                    FROM order_items oi
                    LEFT JOIN foods f ON oi.food_id = f.id
                    WHERE oi.order_id = ?;
                """, (order.id,))
                item_rows = cursor.fetchall()
                order.items = [
                    OrderItem(
                        id=item_row['id'],
                        order_id=item_row['order_id'],
                        food_id=item_row['food_id'],
                        food_name=item_row['food_name'] or "Unknown/Deleted Food",
                        quantity=item_row['quantity'],
                        price=item_row['price'],
                        total_price=item_row['total_price']
                    ) for item_row in item_rows
                ]
                orders.append(order)
            return orders
        finally:
            conn.close()

    @classmethod
    def get_by_id(cls, order_id):
        """Fetches a specific order details and all items."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT o.*, u.full_name as cashier_name 
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                WHERE o.id = ?;
            """, (order_id,))
            row = cursor.fetchone()
            if not row:
                return None

            items_map = cls._fetch_items_map(cursor, [order_id])
            return cls._from_row(row, items_map.get(order_id, []))
        finally:
            conn.close()

    @classmethod
    def get_recent(cls, limit=10):
        """Fetches the most recent orders for display."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"""
                SELECT o.*, u.full_name as cashier_name 
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                ORDER BY o.id DESC
                LIMIT {limit};
            """)
            rows = cursor.fetchall()
            return [
                cls(
                    id=row['id'],
                    order_number=row['order_number'],
                    table_number=row['table_number'],
                    user_id=row['user_id'],
                    order_date=row['order_date'],
                    subtotal=row['subtotal'],
                    discount=row['discount'],
                    tax=row['tax'],
                    grand_total=row['grand_total'],
                    payment_method=row['payment_method'],
                    status=row['status'],
                    cashier_name=row['cashier_name'],
                    kitchen_status=row['kitchen_status'] if 'kitchen_status' in row.keys() else 'NEW'
                ) for row in rows
            ]
        finally:
            conn.close()

    @classmethod
    def get_stats(cls):
        """Fetches general metrics for the dashboard (Today's statistics)."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        today = datetime.now().strftime("%Y-%m-%d")
        try:
            # Today's Revenue (only completed orders)
            cursor.execute(
                "SELECT SUM(grand_total) FROM orders WHERE status = 'completed' AND date(order_date) = date(?);",
                (today,)
            )
            revenue = cursor.fetchone()[0] or 0
            
            # Today's Orders count
            cursor.execute(
                "SELECT COUNT(*) FROM orders WHERE date(order_date) = date(?);",
                (today,)
            )
            orders_count = cursor.fetchone()[0] or 0
            
            # Total distinct tables served today (as customers proxy)
            cursor.execute(
                "SELECT COUNT(DISTINCT table_number) FROM orders WHERE date(order_date) = date(?);",
                (today,)
            )
            customers_count = cursor.fetchone()[0] or 0
            
            return {
                "today_revenue": revenue,
                "today_orders": orders_count,
                "today_customers": customers_count
            }
        finally:
            conn.close()

    @classmethod
    def get_best_selling(cls, limit=5):
        """Fetches products with highest sum of quantities ordered."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT f.name as food_name, SUM(oi.quantity) as total_qty, SUM(oi.total_price) as total_revenue
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.id
                LEFT JOIN foods f ON oi.food_id = f.id
                WHERE o.status = 'completed'
                GROUP BY oi.food_id
                ORDER BY total_qty DESC
                LIMIT ?;
            """, (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    @classmethod
    def get_report_data(cls, start_date, end_date):
        """Fetches completed orders between two dates for sales report."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT o.*, u.full_name as cashier_name 
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                WHERE date(o.order_date) >= date(?) AND date(o.order_date) <= date(?)
                ORDER BY o.order_date DESC;
            """, (start_date, end_date))
            rows = cursor.fetchall()
            return [
                cls(
                    id=row['id'],
                    order_number=row['order_number'],
                    table_number=row['table_number'],
                    user_id=row['user_id'],
                    order_date=row['order_date'],
                    subtotal=row['subtotal'],
                    discount=row['discount'],
                    tax=row['tax'],
                    grand_total=row['grand_total'],
                    payment_method=row['payment_method'],
                    status=row['status'],
                    cashier_name=row['cashier_name'],
                    kitchen_status=row['kitchen_status'] if 'kitchen_status' in row.keys() else 'NEW'
                ) for row in rows
            ]
        finally:
            conn.close()

    @classmethod
    def get_revenue_chart_data(cls, period='daily', limit=7):
        """Fetches revenue data grouped by date for charting."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            if period == 'daily':
                # Last N days
                cursor.execute("""
                    SELECT date(order_date) as label, SUM(grand_total) as val
                    FROM orders
                    WHERE status = 'completed'
                    GROUP BY label
                    ORDER BY label DESC
                    LIMIT ?;
                """, (limit,))
            elif period == 'monthly':
                # Last N months
                cursor.execute("""
                    SELECT strftime('%Y-%m', order_date) as label, SUM(grand_total) as val
                    FROM orders
                    WHERE status = 'completed'
                    GROUP BY label
                    ORDER BY label DESC
                    LIMIT ?;
                """, (limit,))
            else:
                # Weekly or yearly
                cursor.execute("""
                    SELECT strftime('%Y-W%W', order_date) as label, SUM(grand_total) as val
                    FROM orders
                    WHERE status = 'completed'
                    GROUP BY label
                    ORDER BY label DESC
                    LIMIT ?;
                """, (limit,))
                
            rows = cursor.fetchall()
            # Reverse to show chronological order left-to-right
            data = [dict(row) for row in rows]
            data.reverse()
            return data
        finally:
            conn.close()

    @classmethod
    def clear_history(cls):
        """Clears all sales history (orders and order_items)."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            cursor.execute("DELETE FROM order_items;")
            cursor.execute("DELETE FROM orders;")
            # Reset sqlite_sequence for autoincrement
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='orders';")
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='order_items';")
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def create_pending(cls, table_number, user_id, cart_items, note="", order_source="tablet", tax_rate=0.0):
        """Creates a pending customer order sent by staff tablet for manager review/checkout."""
        if not cart_items:
            raise ValueError("Cart cannot be empty.")

        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            order_number = cls.generate_next_order_number()

            resolved_items = []
            subtotal = 0.0
            for item in cart_items:
                food_id = int(item['food_id'])
                quantity = int(item['quantity'])
                if quantity <= 0:
                    raise ValueError("Quantity must be greater than 0.")
                cursor.execute("SELECT price, status FROM foods WHERE id = ?;", (food_id,))
                food_row = cursor.fetchone()
                if not food_row:
                    raise ValueError(f"Food ID {food_id} not found.")
                if food_row['status'] != 'available':
                    raise ValueError("One of the selected items is currently unavailable.")
                price = float(item.get('price', food_row['price']))
                total_price = price * quantity
                subtotal += total_price
                Food.reduce_stock(conn, food_id, quantity)
                resolved_items.append((food_id, quantity, price, total_price))

            tax = subtotal * (float(tax_rate) / 100.0)
            grand_total = subtotal + tax

            cursor.execute("""
                INSERT INTO orders (
                    order_number, table_number, user_id, subtotal, discount, tax, grand_total,
                    payment_method, status, kitchen_status, order_source, note
                )
                VALUES (?, ?, ?, ?, 0, ?, ?, 'Pending', 'pending', 'NEW', ?, ?);
            """, (order_number, str(table_number), user_id, subtotal, tax, grand_total, order_source, note or ""))
            order_id = cursor.lastrowid

            cursor.executemany("""
                INSERT INTO order_items (order_id, food_id, quantity, price, total_price)
                VALUES (?, ?, ?, ?, ?);
            """, [(order_id, fid, qty, pr, tot) for fid, qty, pr, tot in resolved_items])

            conn.commit()
            return order_id, order_number
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def append_items_to_pending(cls, order_id, cart_items, note="", tax_rate=0.0):
        """Appends additional items from staff tablet onto an existing pending order."""
        if not cart_items:
            raise ValueError("Cart cannot be empty.")

        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            cursor.execute("SELECT id, order_number, subtotal, discount, status, note FROM orders WHERE id = ?;", (order_id,))
            order_row = cursor.fetchone()
            if not order_row:
                raise ValueError("Order not found.")
            if order_row['status'] != 'pending':
                raise ValueError("Can only add items to a pending order.")

            added_subtotal = 0.0
            for item in cart_items:
                food_id = int(item['food_id'])
                quantity = int(item['quantity'])
                if quantity <= 0:
                    raise ValueError("Quantity must be greater than 0.")
                cursor.execute("SELECT price, status FROM foods WHERE id = ?;", (food_id,))
                food_row = cursor.fetchone()
                if not food_row:
                    raise ValueError(f"Food ID {food_id} not found.")
                if food_row['status'] != 'available':
                    raise ValueError("One of the selected items is currently unavailable.")
                price = float(food_row['price'])
                total_price = price * quantity
                added_subtotal += total_price
                Food.reduce_stock(conn, food_id, quantity)

                # Merge with existing line if same food_id and price, else insert new line
                cursor.execute(
                    "SELECT id, quantity FROM order_items WHERE order_id = ? AND food_id = ? AND price = ?;",
                    (order_id, food_id, price)
                )
                existing_line = cursor.fetchone()
                if existing_line:
                    new_qty = existing_line['quantity'] + quantity
                    cursor.execute(
                        "UPDATE order_items SET quantity = ?, total_price = ? WHERE id = ?;",
                        (new_qty, new_qty * price, existing_line['id'])
                    )
                else:
                    cursor.execute(
                        "INSERT INTO order_items (order_id, food_id, quantity, price, total_price) VALUES (?, ?, ?, ?, ?);",
                        (order_id, food_id, quantity, price, total_price)
                    )

            new_subtotal = float(order_row['subtotal']) + added_subtotal
            discount = float(order_row['discount'])
            new_tax = max(0.0, new_subtotal - discount) * (float(tax_rate) / 100.0)
            new_grand = max(0.0, new_subtotal - discount) + new_tax

            merged_note = order_row['note'] or ""
            if note and note.strip():
                merged_note = f"{merged_note}; {note.strip()}".strip("; ")

            cursor.execute("""
                UPDATE orders
                SET subtotal = ?, tax = ?, grand_total = ?, kitchen_status = 'NEW', note = ?
                WHERE id = ?;
            """, (new_subtotal, new_tax, new_grand, merged_note, order_id))
            conn.commit()
            return order_id, order_row['order_number']
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def complete_payment(cls, order_id, payment_method, discount_pct=0.0, tax_rate=0.0, cashier_id=None):
        """Completes checkout on a pending order from the Manager Web UI."""
        if payment_method not in ('Cash', 'ABA', 'Card'):
            raise ValueError("Invalid payment method.")

        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            cursor.execute("SELECT id, subtotal, status, user_id FROM orders WHERE id = ?;", (order_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Order not found.")
            if row['status'] == 'cancelled':
                raise ValueError("Cannot pay a cancelled order.")

            subtotal = float(row['subtotal'])
            discount = subtotal * (max(0.0, min(100.0, float(discount_pct))) / 100.0)
            tax = max(0.0, subtotal - discount) * (max(0.0, float(tax_rate)) / 100.0)
            grand_total = max(0.0, subtotal - discount) + tax

            cursor.execute("""
                UPDATE orders
                SET discount = ?, tax = ?, grand_total = ?, payment_method = ?, status = 'completed'
                WHERE id = ?;
            """, (discount, tax, grand_total, payment_method, order_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def get_pending_for_table(cls, table_number):
        """Returns the latest open pending order (with items) for the given table name."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT o.*, u.full_name as cashier_name
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                WHERE o.table_number = ? AND o.status = 'pending'
                ORDER BY o.id DESC
                LIMIT 1;
            """, (str(table_number),))
            row = cursor.fetchone()
            if not row:
                return None
            items_map = cls._fetch_items_map(cursor, [row['id']])
            return cls._from_row(row, items_map.get(row['id'], []))
        finally:
            conn.close()

    @classmethod
    def get_pending_summary_by_table(cls):
        """Returns summary counts and totals of pending orders keyed by table_number."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT o.table_number, COUNT(DISTINCT o.id) as order_count,
                       SUM(o.grand_total) as total_amount
                FROM orders o
                WHERE o.status = 'pending'
                GROUP BY o.table_number;
            """)
            return {
                row['table_number']: {
                    "order_count": row['order_count'],
                    "total_amount": row['total_amount'] or 0.0,
                }
                for row in cursor.fetchall()
            }
        finally:
            conn.close()

    @classmethod
    def get_all_with_items(cls, status_filter=None, kitchen_filter=None, search="", start_date=None, end_date=None, limit=150):
        """Fetches orders with nested items for the Manager System Web."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            sql = """
                SELECT o.*, u.full_name as cashier_name
                FROM orders o
                LEFT JOIN users u ON o.user_id = u.id
                WHERE 1=1
            """
            params = []
            if status_filter and status_filter != 'all':
                sql += " AND o.status = ?"
                params.append(status_filter)
            if kitchen_filter and kitchen_filter != 'all':
                sql += " AND o.kitchen_status = ?"
                params.append(kitchen_filter)
            if start_date:
                sql += " AND date(o.order_date) >= date(?)"
                params.append(start_date)
            if end_date:
                sql += " AND date(o.order_date) <= date(?)"
                params.append(end_date)
            if search:
                sql += " AND (o.order_number LIKE ? OR o.table_number LIKE ? OR COALESCE(u.full_name, '') LIKE ?)"
                q = f"%{search}%"
                params.extend([q, q, q])

            sql += " ORDER BY CASE WHEN o.status = 'pending' THEN 0 ELSE 1 END, o.id DESC LIMIT ?;"
            params.append(int(limit))

            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()
            order_ids = [r['id'] for r in rows]
            items_map = cls._fetch_items_map(cursor, order_ids)
            return [cls._from_row(r, items_map.get(r['id'], [])) for r in rows]
        finally:
            conn.close()

    @classmethod
    def get_pending_stats(cls):
        """Returns count and total value of active pending orders."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) as cnt, COALESCE(SUM(grand_total), 0) as total FROM orders WHERE status = 'pending';")
            row = cursor.fetchone()
            return {"pending_count": row['cnt'] or 0, "pending_total": row['total'] or 0.0}
        finally:
            conn.close()
