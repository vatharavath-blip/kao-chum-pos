from restaurant_pos.database.connection import DatabaseManager

class Setting:
    @classmethod
    def get(cls, key, default=None):
        """Fetches a setting value by key."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT value FROM settings WHERE key = ?;", (key,))
            row = cursor.fetchone()
            if row:
                return row['value']
            return default
        finally:
            conn.close()

    @classmethod
    def set(cls, key, value):
        """Saves a setting value."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
                (key, str(value))
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def get_all(cls):
        """Fetches all settings as a dict."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM settings;")
            rows = cursor.fetchall()
            return {row['key']: row['value'] for row in rows}
        finally:
            conn.close()

    @classmethod
    def save_all(cls, settings_dict):
        """Saves multiple settings inside a single database transaction."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            for key, val in settings_dict.items():
                cursor.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
                    (key, str(val))
                )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
