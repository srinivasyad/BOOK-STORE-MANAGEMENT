# diag.py
import sys
import traceback

print("Python executable:", sys.executable)
print("Python version:", sys.version.replace("\n"," "))
print("Current working dir:", __import__("os").getcwd())

# Check imports
modules = ["tkinter", "PIL", "sqlite3", "hashlib", "binascii"]
for m in modules:
    try:
        __import__(m)
        print(f"OK import: {m}")
    except Exception as e:
        print(f"FAILED import: {m} -> {e}")

# Try to instantiate Database and list users
try:
    from backend import Database
    db = Database("books.db")
    print("Database opened/created successfully.")
    try:
        cur = db.cursor
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        print("Tables in DB:", tables)
    except Exception as e:
        print("Error listing tables:", e)
    try:
        # print up to 10 users
        cur.execute("SELECT id, username, role FROM users LIMIT 10")
        users = cur.fetchall()
        print("Users (id,username,role):", users)
    except Exception as e:
        print("Could not read users table:", e)
    db.close()
except Exception as e:
    print("Failed to open Database from backend.py:")
    traceback.print_exc()
