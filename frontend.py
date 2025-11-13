# frontend.py
"""
Improved Book Management UI (Tkinter)
- Card is centered properly (anchor=center)
- Default admin hint removed from login card (no credentials shown)
- Change-password, Sign-up, dashboard etc remain the same
Dependencies: pillow
"""
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import webbrowser
from backend import Database

# ----- small theme helpers -----
def configure_style():
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("App.TFrame", background="#f4f7fb")
    style.configure("Card.TFrame", background="#ffffff", relief="flat")
    style.configure("Header.TLabel", font=("Helvetica", 20, "bold"), background="#f4f7fb")
    style.configure("SubHeader.TLabel", font=("Helvetica", 12), background="#f4f7fb")
    style.configure("Form.TLabel", font=("Helvetica", 11), background="#ffffff")
    style.configure("TEntry", padding=6)
    style.configure("Accent.TButton", font=("Helvetica", 11, "bold"), foreground="#ffffff", background="#4b7bec", padding=8)
    style.map("Accent.TButton",
              background=[("active", "#3a64d6"), ("disabled", "#9fb0ff")])
    style.configure("Ghost.TButton", font=("Helvetica", 10), relief="flat", background="#ffffff")
    style.map("Ghost.TButton", background=[("active", "#f0f0f0")])

# ----- main app -----
class BookManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📚 Book Management")
        self.root.geometry("980x640")
        self.root.configure(bg="#f4f7fb")
        self.root.minsize(900, 600)

        configure_style()
        # safe DB init
        try:
            self.db = Database("books.db")
        except Exception as e:
            messagebox.showerror("Database error", f"Could not initialize DB:\n{e}")
            raise

        # Optional background image (banner area) - keep minimal for now
        self._build_header()
        self.container = ttk.Frame(root, style="App.TFrame")
        self.container.place(relx=0.5, rely=0.60, anchor="center", relwidth=0.92, relheight=0.75)


        # track user state
        self.current_user = None
        self.user_role = None
        self.loaded_book_id = None

        # Show login by default
        self.show_login_card()

    # --- header ---
    def _build_header(self):
        header = ttk.Frame(self.root, style="App.TFrame")
        header.place(relx=0, rely=0, relwidth=1, height=120)

        logo_frame = tk.Canvas(header, width=96, height=96, bg="#f4f7fb", highlightthickness=0)
        logo_frame.place(x=24, y=12)
        logo_frame.create_rectangle(6,6,90,90, fill="#4b7bec", outline="")
        logo_frame.create_text(48,48, text="B", fill="white", font=("Helvetica", 28, "bold"))

        ttk.Label(header, text="Book Management System", style="Header.TLabel").place(x=140, y=20)
        ttk.Label(header, text="Manage books, users and orders — clean and simple.", style="SubHeader.TLabel").place(x=140, y=58)

        self.account_label = ttk.Label(header, text="Not signed in", style="SubHeader.TLabel")
        self.account_label.place(relx=0.82, y=36)

    # --- card builder (fixed: card placed center) ---
    def make_card(self, parent, width=520, height=380):
        """
        Create a card with a subtle shadow and center it within `parent`.
        Card is placed with anchor='center' to keep it balanced.
        """
        # shadow (behind)
        canvas = tk.Canvas(parent, width=width+8, height=height+8, bg="#f4f7fb", highlightthickness=0)
        # place and center the shadow inside parent
        canvas.place(relx=0.5, rely=0.5, anchor="center")
        canvas.create_rectangle(4, 4, width+4, height+4, fill="#eef3ff", outline="")

        # now create the card frame on top (centered)
        card = ttk.Frame(parent, style="Card.TFrame")
        card.place(relx=0.5, rely=0.5, anchor="center", width=width, height=height)

        # ensure card is above canvas
        card.lift(canvas)
        return card

    # --- login card ---
    def show_login_card(self):
        for w in self.container.winfo_children():
            w.destroy()

        card = self.make_card(self.container, width=540, height=360)
        ttk.Label(card, text="Welcome back", font=("Helvetica", 18, "bold"), background="#ffffff").place(x=24, y=20)
        ttk.Label(card, text="Sign in to your account", style="SubHeader.TLabel", background="#ffffff").place(x=24, y=54)

        ttk.Label(card, text="Username", style="Form.TLabel").place(x=24, y=110)
        self.username_entry = ttk.Entry(card, width=36)
        self.username_entry.place(x=24, y=136)

        ttk.Label(card, text="Password", style="Form.TLabel").place(x=24, y=176)
        self.password_entry = ttk.Entry(card, show="*", width=36)
        self.password_entry.place(x=24, y=202)

        login_btn = ttk.Button(card, text="Sign In", style="Accent.TButton", command=self.authenticate)
        login_btn.place(x=24, y=246, width=140)

        signup_btn = ttk.Button(card, text="Create Account", style="Ghost.TButton", command=self.open_registration_window)
        signup_btn.place(x=180, y=246, width=140)

        forgot_btn = ttk.Button(card, text="Change Password", style="Ghost.TButton", command=self.open_change_password)
        forgot_btn.place(x=340, y=246, width=140)

        # NOTE: removed developer hint with admin credentials from the visible UI.
        # If you want to show it during development uncomment the next line:
        # ttk.Label(card, text="Default admin -> username: admin  password: admin123", background="#ffffff", font=("Helvetica", 9)).place(x=24, y=300)

    # --- registration dialog ---
    def open_registration_window(self):
        win = tk.Toplevel(self.root)
        win.title("Create Account")
        win.geometry("420x340")
        win.configure(bg="#f4f7fb")
        win.resizable(False, False)
        frame = ttk.Frame(win, style="Card.TFrame")
        frame.place(relx=0.5, rely=0.08, anchor="n", width=380, height=260)

        ttk.Label(frame, text="Sign Up", font=("Helvetica", 16, "bold"), background="#ffffff").place(x=18, y=12)
        ttk.Label(frame, text="Create your account (role: user)", style="SubHeader.TLabel", background="#ffffff").place(x=18, y=44)

        ttk.Label(frame, text="Username", style="Form.TLabel").place(x=18, y=82)
        user = ttk.Entry(frame, width=34)
        user.place(x=18, y=104)

        ttk.Label(frame, text="Password", style="Form.TLabel").place(x=18, y=140)
        pwd = ttk.Entry(frame, show="*", width=34)
        pwd.place(x=18, y=162)

        ttk.Label(frame, text="Confirm Password", style="Form.TLabel").place(x=18, y=196)
        cpwd = ttk.Entry(frame, show="*", width=34)
        cpwd.place(x=18, y=218)

        def submit():
            username = user.get().strip()
            password = pwd.get().strip()
            confirm = cpwd.get().strip()
            if not username or not password:
                messagebox.showerror("Error", "Please enter username and password.")
                return
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match.")
                return
            ok = self.db.register_user(username, password, role="user")
            if ok:
                messagebox.showinfo("Success", "Account created — you can sign in now.")
                win.destroy()
            else:
                messagebox.showerror("Error", "Username already exists.")
        ttk.Button(frame, text="Create Account", style="Accent.TButton", command=submit).place(x=18, y=250, width=180)

    # --- change password dialog ---
    def open_change_password(self):
        if not self.current_user:
            messagebox.showinfo("Not signed in", "Sign in first to change your password.")
            return
        win = tk.Toplevel(self.root)
        win.title("Change Password")
        win.geometry("420x220")
        win.resizable(False, False)
        frame = ttk.Frame(win, style="Card.TFrame")
        frame.place(relx=0.5, rely=0.06, anchor="n", width=380, height=180)

        ttk.Label(frame, text=f"Change password for {self.current_user}", font=("Helvetica", 12, "bold"), background="#ffffff").place(x=18, y=12)
        ttk.Label(frame, text="Old password", style="Form.TLabel").place(x=18, y=44)
        old = ttk.Entry(frame, show="*", width=34)
        old.place(x=18, y=66)
        ttk.Label(frame, text="New password", style="Form.TLabel").place(x=18, y=96)
        new = ttk.Entry(frame, show="*", width=34)
        new.place(x=18, y=118)

        def do_change():
            old_pw = old.get().strip()
            new_pw = new.get().strip()
            if not old_pw or not new_pw:
                messagebox.showerror("Error", "Please fill both fields.")
                return
            role, ok = self.db.authenticate_user(self.current_user, old_pw)
            if not ok:
                messagebox.showerror("Error", "Old password is incorrect.")
                return
            try:
                import binascii, os, hashlib
                salt = os.urandom(16)
                salt_hex = binascii.hexlify(salt).decode('utf-8')
                dk = hashlib.pbkdf2_hmac('sha256', new_pw.encode('utf-8'), salt, 100_000)
                pw_hash = binascii.hexlify(dk).decode('utf-8')
                self.db.cursor.execute("UPDATE users SET password_hash = ?, salt = ? WHERE username = ?", (pw_hash, salt_hex, self.current_user))
                self.db.conn.commit()
                messagebox.showinfo("Success", "Password updated.")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Could not update password: {e}")

        ttk.Button(frame, text="Change Password", style="Accent.TButton", command=do_change).place(x=18, y=140, width=180)

    # --- authenticate (from login) ---
    def authenticate(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showerror("Error", "Please enter username and password.")
            return
        role, ok = self.db.authenticate_user(username, password)
        if ok:
            self.current_user = username
            self.user_role = role
            self.account_label.configure(text=f"{username} ({role})")
            messagebox.showinfo("Welcome", f"Signed in as {username} ({role})")
            self.show_main_dashboard()
        else:
            messagebox.showerror("Error", "Invalid username or password.")

    # --- main dashboard ---
    def show_main_dashboard(self):
        for w in self.container.winfo_children():
            w.destroy()

        left = ttk.Frame(self.container, style="App.TFrame")
        left.place(relx=0.02, rely=0.02, relwidth=0.36, relheight=0.96)

        ttk.Label(left, text="Actions", font=("Helvetica", 14, "bold"), background="#f4f7fb").pack(anchor="nw", pady=(6,2), padx=6)
        btn_frame = ttk.Frame(left, style="App.TFrame")
        btn_frame.pack(anchor="n", pady=10, padx=6)

        def mkbtn(text, cmd, ypad=6):
            b = ttk.Button(btn_frame, text=text, style="Accent.TButton", command=cmd)
            b.pack(fill="x", pady=ypad, padx=2)
            return b

        mkbtn("View Books", self.view_books)
        mkbtn("Search Books", self.search_books)
        mkbtn("View Orders", self.view_orders)
        ttk.Button(btn_frame, text="Logout", style="Ghost.TButton", command=self.logout).pack(fill="x", pady=6, padx=2)

        if self.user_role == "admin":
            ttk.Separator(left, orient="horizontal").pack(fill="x", pady=8, padx=6)
            ttk.Label(left, text="Admin", font=("Helvetica", 12, "bold"), background="#f4f7fb").pack(anchor="nw", padx=6)
            mkbtn("Add Book", lambda: self.book_window("Add"))
            mkbtn("Edit Book", lambda: self.book_window("Edit"))
            mkbtn("Delete Book", lambda: self.book_window("Delete"))

        right = ttk.Frame(self.container, style="App.TFrame")
        right.place(relx=0.41, rely=0.02, relwidth=0.57, relheight=0.96)
        info_card = ttk.Frame(right, style="Card.TFrame")
        info_card.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)

        ttk.Label(info_card, text=f"Hello, {self.current_user}", font=("Helvetica", 16, "bold"), background="#ffffff").place(x=20, y=20)
        ttk.Label(info_card, text="Quick actions and info appear here.", background="#ffffff").place(x=20, y=56)

        ttk.Button(info_card, text="Open README on GitHub", style="Ghost.TButton",
                   command=lambda: webbrowser.open("https://github.com/")).place(x=20, y=92)

    def logout(self):
        self.current_user = None
        self.user_role = None
        self.account_label.configure(text="Not signed in")
        self.show_login_card()

    # --- book / search / orders screens ---
    def view_books(self):
        books = self.db.fetch_books()
        self._show_books_window(books, "All Books")

    def search_books(self):
        win = tk.Toplevel(self.root)
        win.title("Search Books")
        win.geometry("420x300")
        win.resizable(False, False)
        frame = ttk.Frame(win, style="Card.TFrame")
        frame.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)

        ttk.Label(frame, text="Search Books", font=("Helvetica", 14, "bold"), background="#ffffff").place(x=12, y=12)
        ttk.Label(frame, text="Title", style="Form.TLabel", background="#ffffff").place(x=12, y=54)
        t = ttk.Entry(frame, width=44)
        t.place(x=12, y=76)
        ttk.Label(frame, text="Author", style="Form.TLabel", background="#ffffff").place(x=12, y=108)
        a = ttk.Entry(frame, width=44)
        a.place(x=12, y=130)
        ttk.Label(frame, text="Year", style="Form.TLabel", background="#ffffff").place(x=12, y=162)
        y = ttk.Entry(frame, width=44)
        y.place(x=12, y=184)

        def do_search():
            results = self.db.search_books(t.get().strip(), a.get().strip(), y.get().strip())
            if results:
                self._show_books_window(results, "Search Results")
                win.destroy()
            else:
                messagebox.showinfo("No results", "No books found.")

        ttk.Button(frame, text="Search", style="Accent.TButton", command=do_search).place(x=12, y=220, width=160)

    def _show_books_window(self, books, title):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("820x520")
        win.resizable(True, True)
        frame = ttk.Frame(win, style="Card.TFrame")
        frame.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)

        cols = ("ID", "Title", "Author", "Year", "ISBN", "Link")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)
        for c in cols:
            tree.heading(c, text=c)
        tree.column("ID", width=50, anchor="center")
        tree.column("Title", width=300, anchor="w")
        tree.column("Author", width=150, anchor="w")
        tree.column("Year", width=80, anchor="center")
        tree.column("ISBN", width=120, anchor="center")
        tree.column("Link", width=110, anchor="center")

        for b in books:
            tree.insert("", "end", values=b)

        tree.place(x=12, y=12, relwidth=0.96)

        def buy():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Select", "Select a book row first.")
                return
            vals = tree.item(sel)["values"]
            title = vals[1]
            link = vals[-1]
            user_row = self.db.fetch_user_by_username(self.current_user)
            user_id = user_row[0] if user_row else None
            self.db.store_order(title, user_id)
            messagebox.showinfo("Ordered", f"Order placed for '{title}'.")
            if link:
                webbrowser.open(link)

        ttk.Button(frame, text="Buy Selected", style="Accent.TButton", command=buy).place(x=12, y=420, width=140)
        ttk.Button(frame, text="Close", style="Ghost.TButton", command=win.destroy).place(x=168, y=420, width=100)

    def view_orders(self):
        orders = self.db.get_orders()
        win = tk.Toplevel(self.root)
        win.title("Orders")
        win.geometry("560x420")
        frame = ttk.Frame(win, style="Card.TFrame")
        frame.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)
        ttk.Label(frame, text="Orders", font=("Helvetica", 14, "bold"), background="#ffffff").place(x=12, y=12)
        lb = tk.Listbox(frame, width=70, height=18)
        lb.place(x=12, y=48)
        for o in orders:
            lb.insert("end", f"Book: {o['book_title']} | User ID: {o['user_id']} | Date: {o['order_date']}")
        ttk.Button(frame, text="Close", style="Ghost.TButton", command=win.destroy).place(x=12, y=380, width=120)

    # --- admin add/edit/delete (simple dialogs) ---
    def book_window(self, mode):
        if self.user_role != "admin":
            messagebox.showerror("Access denied", "Admin only.")
            return
        win = tk.Toplevel(self.root)
        win.title(f"{mode} Book")
        win.geometry("480x420")
        frame = ttk.Frame(win, style="Card.TFrame")
        frame.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.96)

        ttk.Label(frame, text=f"{mode} Book", font=("Helvetica", 14, "bold"), background="#ffffff").place(x=12, y=12)
        ttk.Label(frame, text="Title", style="Form.TLabel").place(x=12, y=56)
        t = ttk.Entry(frame, width=56)
        t.place(x=12, y=78)
        ttk.Label(frame, text="Author", style="Form.TLabel").place(x=12, y=108)
        a = ttk.Entry(frame, width=56)
        a.place(x=12, y=130)
        ttk.Label(frame, text="Year", style="Form.TLabel").place(x=12, y=160)
        y = ttk.Entry(frame, width=20)
        y.place(x=12, y=182)
        ttk.Label(frame, text="ISBN", style="Form.TLabel").place(x=260, y=160)
        isbn = ttk.Entry(frame, width=26)
        isbn.place(x=260, y=182)
        ttk.Label(frame, text="Purchase Link", style="Form.TLabel").place(x=12, y=212)
        link = ttk.Entry(frame, width=56)
        link.place(x=12, y=234)

        def do_add():
            try:
                self.db.add_book(t.get().strip(), a.get().strip(), int(y.get().strip()), isbn.get().strip(), link.get().strip())
                messagebox.showinfo("Added", "Book added successfully.")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Could not add book: {e}")

        def do_load():
            book = self.db.fetch_book_by_title(t.get().strip())
            if not book:
                messagebox.showerror("Not found", "Book not found by title.")
                return
            self.loaded_book_id = book[0]
            a.delete(0, "end"); a.insert(0, book[2])
            y.delete(0, "end"); y.insert(0, str(book[3]))
            isbn.delete(0, "end"); isbn.insert(0, book[4])
            link.delete(0, "end"); link.insert(0, book[5] or "")
            messagebox.showinfo("Loaded", "Book data loaded. Edit and click Update.")

        def do_update():
            if not self.loaded_book_id:
                messagebox.showerror("Load first", "Load book first by title.")
                return
            try:
                self.db.update_book(self.loaded_book_id, t.get().strip(), a.get().strip(), int(y.get().strip()), isbn.get().strip(), link.get().strip())
                messagebox.showinfo("Updated", "Book updated.")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        def do_delete():
            if not t.get().strip():
                messagebox.showerror("Error", "Enter title to delete.")
                return
            ok = messagebox.askyesno("Confirm", f"Delete book '{t.get().strip()}'?")
            if not ok:
                return
            if self.db.delete_book(t.get().strip()):
                messagebox.showinfo("Deleted", "Book deleted.")
                win.destroy()
            else:
                messagebox.showerror("Error", "Could not delete (not found).")

        if mode == "Add":
            ttk.Button(frame, text="Save Book", style="Accent.TButton", command=do_add).place(x=12, y=280, width=140)
        elif mode == "Edit":
            ttk.Button(frame, text="Load by Title", style="Ghost.TButton", command=do_load).place(x=12, y=280, width=140)
            ttk.Button(frame, text="Update", style="Accent.TButton", command=do_update).place(x=164, y=280, width=140)
        elif mode == "Delete":
            ttk.Button(frame, text="Delete", style="Accent.TButton", command=do_delete).place(x=12, y=280, width=140)

# --- start app ---
if __name__ == "__main__":
    root = tk.Tk()
    app = BookManagerApp(root)
    root.mainloop()
