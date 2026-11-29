import hashlib
from restaurant_pos.database.connection import DatabaseManager

class User:
    def __init__(self, id, username, password_hash, role, full_name, department='General', salary=0.0, status='active'):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.role = role
        self.full_name = full_name
        self.department = department
        self.salary = salary
        self.status = status

    @staticmethod
    def hash_password(password):
        return hashlib.sha256(password.encode('utf-8')).hexdigest()

    @classmethod
    def verify_login(cls, username, password):
        """Verifies credentials and returns User object if successful."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            hashed = cls.hash_password(password)
            cursor.execute(
                "SELECT * FROM users WHERE username = ? AND password_hash = ? AND status = 'active';",
                (username, hashed)
            )
            row = cursor.fetchone()
            if row:
                return cls(
                    id=row['id'],
                    username=row['username'],
                    password_hash=row['password_hash'],
                    role=row['role'],
                    full_name=row['full_name'],
                    department=row.keys().count('department') and row['department'] or 'General',
                    salary=row.keys().count('salary') and row['salary'] or 0.0,
                    status=row['status']
                )
            return None
        finally:
            conn.close()

    @classmethod
    def get_all(cls):
        """Retrieves all users."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM users ORDER BY role, username;")
            rows = cursor.fetchall()
            return [
                cls(
                    id=row['id'],
                    username=row['username'],
                    password_hash=row['password_hash'],
                    role=row['role'],
                    full_name=row['full_name'],
                    department=row.keys().count('department') and row['department'] or 'General',
                    salary=row.keys().count('salary') and row['salary'] or 0.0,
                    status=row['status']
                ) for row in rows
            ]
        finally:
            conn.close()

    @classmethod
    def get_by_id(cls, user_id):
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
            row = cursor.fetchone()
            if row:
                return cls(
                    id=row['id'],
                    username=row['username'],
                    password_hash=row['password_hash'],
                    role=row['role'],
                    full_name=row['full_name'],
                    department=row.keys().count('department') and row['department'] or 'General',
                    salary=row.keys().count('salary') and row['salary'] or 0.0,
                    status=row['status']
                )
            return None
        finally:
            conn.close()

    @classmethod
    def create(cls, username, password, role, full_name, **kwargs):
        """Creates a new user in the database."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            hashed = cls.hash_password(password)
            cursor.execute(
                "INSERT INTO users (username, password_hash, role, full_name, department, salary) VALUES (?, ?, ?, ?, ?, ?);",
                (username, hashed, role, full_name, kwargs.get('department', 'General'), kwargs.get('salary', 0.0))
            )
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def update(cls, user_id, full_name, role, status, **kwargs):
        """Updates user profile information."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE users SET full_name = ?, role = ?, status = ?, department = ?, salary = ? WHERE id = ?;",
                (full_name, role, status, kwargs.get('department', 'General'), kwargs.get('salary', 0.0), user_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def change_password(cls, user_id, new_password):
        """Changes user password."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            hashed = cls.hash_password(new_password)
            cursor.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?;",
                (hashed, user_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @classmethod
    def delete(cls, user_id):
        """Deletes user from the database."""
        conn = DatabaseManager().get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE id = ?;", (user_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
