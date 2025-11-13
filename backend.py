# backend.py
import sqlite3
from datetime import datetime
import os
import hashlib
import binascii

class Database:
    def __init__(self, db_name):
        # Make connection
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        # Ensure tables are present and migrate if needed
        self.create_tables_and_migrate()

    # ---------- Password helpers ----------
    def _hash_password(self, password, salt_bytes):
        """Return hex digest string of pbkdf2_hmac using SHA256"""
        dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt_bytes, 100_000)
        return binascii.hexlify(dk).decode('utf-8')

    def _generate_salt(self):
        return os.urandom(16)

    # ---------- Migration & table creation ----------
    def create_tables_and_migrate(self):
        """
        Create tables if they don't exist. If an older 'users' table exists
        with a 'password' column (plain text), migrate it to the new schema
        with password_hash + salt + role.
        """
        # 1) Ensure books and orders tables exist (idempotent)
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            year INTEGER NOT NULL,
            isbn TEXT UNIQUE NOT NULL,
            purchase_link TEXT
        )
        """)
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_title TEXT,
            user_id INTEGER,
            order_date DATETIME
        )
        ''')

        # 2) Check if users table exists
        self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        user_table = self.cursor.fetchone()

        if not user_table:
            # users table doesn't exist -> create new users table and add default admin
            self._create_new_users_table()
            self.register_user("admin", "admin123", role="admin")
            self.conn.commit()
            return

        # 3) users table exists -> check columns
        self.cursor.execute("PRAGMA table_info(users)")
        cols = [row[1] for row in self.cursor.fetchall()]  # row[1] is column name

        if 'password_hash' in cols and 'salt' in cols and 'role' in cols:
            # Already using new schema -> ensure admin exists
            if not self.fetch_user_by_username_raw("admin"):
                self.register_user("admin", "admin123", role="admin")
            return

        # 4) Old schema detection: if there's a plain 'password' column, migrate
        if 'password' in cols:
            print("[DB MIGRATION] Detected old users schema with 'password' column. Migrating to hashed schema...")
            # Fetch all existing users (attempt to fetch username and password; if role exists fetch it)
            fetch_cols = ["id", "username", "password"]
            if 'role' in cols:
                fetch_cols.append("role")
            sel_cols = ", ".join(fetch_cols)
            try:
                self.cursor.execute(f"SELECT {sel_cols} FROM users")
                rows = self.cursor.fetchall()
            except Exception:
                rows = []

            # Rename old table
            self.cursor.execute("ALTER TABLE users RENAME TO users_old")

            # Create new users table
            self._create_new_users_table()

            # Transfer users: hash their existing plain password values
            for row in rows:
                # possible shapes:
                # (id, username, password)  OR (id, username, password, role)
                if len(row) == 3:
                    _, username, plain_pw = row
                    role = "user"
                else:
                    _, username, plain_pw, role = row
                    if role is None:
                        role = "user"

                # If password is None or empty, set a random password (but user should reset)
                if plain_pw is None or plain_pw == "":
                    plain_pw = "changeme123"

                salt = self._generate_salt()
                salt_hex = binascii.hexlify(salt).decode('utf-8')
                pw_hash = self._hash_password(plain_pw, salt)

                try:
                    self.cursor.execute("""
                        INSERT INTO users (username, password_hash, salt, role)
                        VALUES (?, ?, ?, ?)
                    """, (username, pw_hash, salt_hex, role))
                except sqlite3.IntegrityError:
                    # if username duplicate for some reason, skip
                    continue

            # Ensure admin exists
            if not self.fetch_user_by_username_raw("admin"):
                self.register_user("admin", "admin123", role="admin")

            # Drop the old table (optional but cleans DB)
            self.cursor.execute("DROP TABLE IF EXISTS users_old")
            self.conn.commit()
            print("[DB MIGRATION] Migration finished.")
            return

        # 5) If the table exists but has unexpected columns, try to re-create new table safely
        # Rename and create new structure to avoid conflicts
        print("[DB MIGRATION] Users table shape unexpected. Recreating users table while preserving username if possible.")
        try:
            # Try to fetch username column only
            self.cursor.execute("SELECT username FROM users")
            rows = self.cursor.fetchall()
        except Exception:
            rows = []

        # Rename old table
        self.cursor.execute("ALTER TABLE users RENAME TO users_old")
        self._create_new_users_table()

        # Insert usernames with default password if we have them
        for (username,) in rows:
            if not username:
                continue
            # default password; user should reset later
            try:
                self.register_user(username, "changeme123", role="user")
            except Exception:
                pass

        if not self.fetch_user_by_username_raw("admin"):
            self.register_user("admin", "admin123", role="admin")
        self.cursor.execute("DROP TABLE IF EXISTS users_old")
        self.conn.commit()
        return

    def _create_new_users_table(self):
        """Create users table with new schema (password_hash + salt + role)"""
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
        """)

    # ---------- User helper functions ----------
    def register_user(self, username, password, role="user"):
        """
        Registers a user with hashed password (returns True on success, False on failure)
        Default role is 'user'.
        """
        try:
            salt = self._generate_salt()
            password_hash = self._hash_password(password, salt)
            salt_hex = binascii.hexlify(salt).decode('utf-8')
            self.cursor.execute("""
            INSERT INTO users (username, password_hash, salt, role)
            VALUES (?, ?, ?, ?)
            """, (username, password_hash, salt_hex, role))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def fetch_user_by_username_raw(self, username):
        """Return full user row or None (id, username, password_hash, salt, role)"""
        self.cursor.execute("""
            SELECT id, username, password_hash, salt, role FROM users WHERE username = ?
        """, (username,))
        return self.cursor.fetchone()

    def fetch_user_by_username(self, username):
        """Return (id, role) or None - simpler for front end"""
        row = self.fetch_user_by_username_raw(username)
        if row:
            return (row[0], row[4])  # id, role
        return None

    def authenticate_user(self, username, password):
        """
        Verify provided password against stored hash and salt.
        Returns (role, True) if success, (None, False) otherwise.
        """
        row = self.fetch_user_by_username_raw(username)
        if not row:
            return (None, False)
        stored_hash = row[2]
        salt_hex = row[3]
        role = row[4]
        # If for some reason stored_hash or salt are None, fail gracefully
        if not stored_hash or not salt_hex:
            return (None, False)
        salt_bytes = binascii.unhexlify(salt_hex)
        computed_hash = self._hash_password(password, salt_bytes)
        if computed_hash == stored_hash:
            return (role, True)
        return (None, False)

    # ---------- Book and order functions ----------
    def add_book(self, title, author, year, isbn, purchase_link=None):
        try:
            self.cursor.execute("""
            INSERT INTO books (title, author, year, isbn, purchase_link)
            VALUES (?, ?, ?, ?, ?)
            """, (title, author, year, isbn, purchase_link))
            self.conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError("A book with this ISBN already exists.")

    def fetch_books(self):
        self.cursor.execute("""
        SELECT id, title, author, year, isbn, purchase_link FROM books
        """)
        return self.cursor.fetchall()

    def search_books(self, title="", author="", year=""):
        query = "SELECT id, title, author, year, isbn, purchase_link FROM books WHERE 1=1"
        params = []
        if title:
            query += " AND title LIKE ?"
            params.append(f"%{title}%")
        if author:
            query += " AND author LIKE ?"
            params.append(f"%{author}%")
        if year:
            query += " AND year = ?"
            params.append(year)
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def fetch_book_by_title(self, title):
        self.cursor.execute("""
        SELECT id, title, author, year, isbn, purchase_link FROM books WHERE title = ?
        """, (title,))
        return self.cursor.fetchone()

    def get_orders(self):
        self.cursor.execute("SELECT book_title, user_id, order_date FROM orders")
        return [{"book_title": row[0], "user_id": row[1], "order_date": row[2]} for row in self.cursor.fetchall()]

    def store_order(self, book_title, user_id):
        self.cursor.execute('''
            INSERT INTO orders (book_title, user_id, order_date)
            VALUES (?, ?, ?)
        ''', (book_title, user_id, datetime.now()))
        self.conn.commit()

    def update_book(self, book_id, title, author, year, isbn, purchase_link=None):
        self.cursor.execute("""
        UPDATE books
        SET title = ?, author = ?, year = ?, isbn = ?, purchase_link = ?
        WHERE id = ?
        """, (title, author, year, isbn, purchase_link, book_id))
        self.conn.commit()

    def delete_book(self, title):
        self.cursor.execute("""
        DELETE FROM books WHERE title = ?
        """, (title,))
        deleted = self.cursor.rowcount
        self.conn.commit()
        return deleted > 0

    def close(self):
        self.conn.close()
