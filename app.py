import os
import sqlite3
import hashlib
import secrets
import tkinter as tk
from tkinter import messagebox
from datetime import date, timedelta
import customtkinter as ctk
import requests

APP_NAME = "IRONCLAD | GYM MANAGEMENT"
DB_PATH = "gym_management.db"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()

def connect_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, phone TEXT,
        plan TEXT NOT NULL, start_date TEXT NOT NULL, expiry_date TEXT NOT NULL,
        password_hash TEXT NOT NULL, salt TEXT NOT NULL
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS admins (
        username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, salt TEXT NOT NULL
    )""")
    columns = {r["name"] for r in con.execute("PRAGMA table_info(members)")}
    if "username" not in columns:
        con.execute("ALTER TABLE members ADD COLUMN username TEXT")
    if "is_active" not in columns:
        con.execute("ALTER TABLE members ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")
    # Give existing records a login name based on their old email prefix.
    existing = con.execute("SELECT id,email FROM members WHERE username IS NULL OR username=''").fetchall()
    for row in existing:
        base = (row["email"] or "member").split("@")[0].strip() or "member"
        username = base
        suffix = 1
        while con.execute("SELECT 1 FROM members WHERE username=?", (username,)).fetchone():
            username = f"{base}{suffix}"
            suffix += 1
        con.execute("UPDATE members SET username=? WHERE id=?", (username, row["id"]))
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_members_username ON members(username)")
    if not con.execute("SELECT 1 FROM admins").fetchone():
        salt = secrets.token_hex(16)
        digest = hash_password("admin123", salt)
        con.execute("INSERT INTO admins VALUES (?,?,?)", ("admin", digest, salt))
    con.commit()
    return con

class GymApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1180x760")
        self.minsize(980, 650)
        self.configure(fg_color="#090b10")
        self.con = connect_db()
        self.selected_id = None
        self.current_member_id = None
        self.api_key = os.getenv("GROQ_API_KEY", "")
        self.show_login()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def heading(self, parent, title, subtitle="", color="#f4f5f7"):
        ctk.CTkLabel(parent, text=title, font=("Arial", 30, "bold"), text_color=color).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(parent, text=subtitle, font=("Arial", 13), text_color="#8992a3").pack(anchor="w", pady=(4, 0))

    def field(self, parent, placeholder, show=None):
        return ctk.CTkEntry(parent, placeholder_text=placeholder, height=42, corner_radius=10,
                            fg_color="#111722", border_color="#293243", text_color="#f5f6f8", show=show)

    def button(self, parent, text, command, secondary=False, user=False):
        accent = "#268bd2" if user else "#e33445"
        hover = "#1769aa" if user else "#bd2636"
        return ctk.CTkButton(parent, text=text, command=command, height=42, corner_radius=10,
            fg_color="#202938" if secondary else accent,
            hover_color="#2d3a4d" if secondary else hover,
            text_color="#ffffff", font=("Arial", 13, "bold"))

    def back_button(self, parent, destination, user=False):
        self.button(parent, "← BACK", destination, secondary=True, user=user).pack(anchor="w", pady=(0, 14))

    def show_login(self):
        self.current_member_id = None
        self.clear()
        shell = ctk.CTkFrame(self, fg_color="transparent")
        shell.pack(fill="both", expand=True, padx=40, pady=35)
        left = ctk.CTkFrame(shell, fg_color="#111722", corner_radius=22, width=470)
        left.pack(side="left", fill="both", expand=True, padx=(0, 16))
        left.pack_propagate(False)
        ctk.CTkLabel(left, text="IRON\nCLAD", font=("Arial Black", 62, "bold"),
                     text_color="#e33445", justify="left").pack(anchor="w", padx=48, pady=(100, 12))
        ctk.CTkLabel(left, text="TRAIN HARD.\nTRACK SMART.\nGET STRONGER.",
                     font=("Arial", 19, "bold"), text_color="#dce1e9", justify="left").pack(anchor="w", padx=52)
        ctk.CTkLabel(left, text="MEMBERSHIP  •  PERFORMANCE  •  PROGRESS",
                     font=("Arial", 10, "bold"), text_color="#788497").pack(anchor="w", padx=52, pady=28)
        right = ctk.CTkFrame(shell, fg_color="#0e131c", corner_radius=22, width=440)
        right.pack(side="right", fill="both", expand=True)
        right.pack_propagate(False)
        ctk.CTkLabel(right, text="WELCOME BACK", font=("Arial", 12, "bold"),
                     text_color="#e33445").pack(anchor="w", padx=55, pady=(95, 8))
        ctk.CTkLabel(right, text="Sign in to continue", font=("Arial", 26, "bold")).pack(anchor="w", padx=55, pady=(0, 20))
        self.login_user = self.field(right, "Admin or member username")
        self.login_user.pack(fill="x", padx=55, pady=7)
        self.login_pass = self.field(right, "Password", "•")
        self.login_pass.pack(fill="x", padx=55, pady=7)
        self.button(right, "SIGN IN", self.login).pack(fill="x", padx=55, pady=(16, 8))
        ctk.CTkLabel(right, text="Admin demo: admin / admin123",
                     text_color="#788497", font=("Arial", 11)).pack(padx=55, pady=4)
        ctk.CTkLabel(right, text="Members: sign in with the username given by the gym.",
                     text_color="#788497", font=("Arial", 10), wraplength=310).pack(padx=55, pady=4)

    def login(self):
        username, password = self.login_user.get().strip(), self.login_pass.get()
        admin = self.con.execute("SELECT * FROM admins WHERE username=?", (username,)).fetchone()
        if admin and hash_password(password, admin["salt"]) == admin["password_hash"]:
            self.show_dashboard()
            return
        member = self.con.execute("SELECT * FROM members WHERE username=?", (username,)).fetchone()
        if member and hash_password(password, member["salt"]) == member["password_hash"]:
            if not member["is_active"]:
                messagebox.showwarning("Account deactivated", "Your membership account is currently deactivated. Please contact the gym admin.")
                return
            self.current_member_id = member["id"]
            self.show_member_home()
            return
        messagebox.showerror("Sign in failed", "Incorrect username or password.")

    def admin_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=220, fg_color="#0e131c", corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ctk.CTkLabel(sidebar, text="IRONCLAD", font=("Arial Black", 23), text_color="#e33445").pack(anchor="w", padx=24, pady=(30, 4))
        ctk.CTkLabel(sidebar, text="ADMIN CONTROL CENTER", font=("Arial", 9, "bold"), text_color="#788497").pack(anchor="w", padx=24, pady=(0, 35))
        for label, command in [("Overview", self.show_dashboard), ("Members", self.show_members), ("AI COACH", self.show_ai)]:
            self.button(sidebar, label, command, True).pack(fill="x", padx=16, pady=6)
        self.button(sidebar, "Sign out", self.show_login, True).pack(side="bottom", fill="x", padx=16, pady=20)
        return sidebar

    def show_dashboard(self):
        self.clear()
        self.admin_sidebar()
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(side="left", fill="both", expand=True, padx=32, pady=28)
        self.back_button(main, self.show_login)\n        self.heading(main, "Admin dashboard", "Manage your gym, members and membership status.")
        rows = self.con.execute("SELECT * FROM members").fetchall()
        active = sum(1 for r in rows if r["is_active"] and r["expiry_date"] >= date.today().isoformat())
        inactive = sum(1 for r in rows if not r["is_active"])
        expired = sum(1 for r in rows if r["is_active"] and r["expiry_date"] < date.today().isoformat())
        stats = ctk.CTkFrame(main, fg_color="transparent")
        stats.pack(fill="x", pady=25)
        for label, value, color in [("TOTAL MEMBERS", len(rows), "#f3f5f8"), ("ACTIVE", active, "#45c486"), ("DEACTIVATED", inactive, "#e3a044"), ("EXPIRED", expired, "#e33445")]:
            card = ctk.CTkFrame(stats, fg_color="#111722", corner_radius=16)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=15)
            ctk.CTkLabel(card, text=label, text_color="#8992a3", font=("Arial", 10, "bold")).pack(anchor="w", padx=16, pady=(14, 5))
            ctk.CTkLabel(card, text=str(value), text_color=color, font=("Arial", 32, "bold")).pack(anchor="w", padx=16, pady=(0, 12))
        ctk.CTkLabel(main, text="QUICK ACTIONS", text_color="#8992a3", font=("Arial", 11, "bold")).pack(anchor="w", pady=(12, 10))
        self.button(main, "+  Add or manage members", self.show_members).pack(anchor="w", ipadx=14)
        self.button(main, "✦  Open Groq AI fitness assistant", self.show_ai, True).pack(anchor="w", ipadx=14, pady=10)

    def show_members(self):
        self.clear()
        self.admin_sidebar()
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, padx=28, pady=24)
        self.back_button(content, self.show_dashboard)\n        self.heading(content, "Member management", "Create accounts, set custom duration and control access.")
        body = ctk.CTkFrame(content, fg_color="transparent")
        body.pack(fill="both", expand=True, pady=16)
        form = ctk.CTkFrame(body, fg_color="#111722", corner_radius=16, width=330)
        form.pack(side="left", fill="y", padx=(0, 16))
        form.pack_propagate(False)
        ctk.CTkLabel(form, text="NEW MEMBER", font=("Arial", 15, "bold")).pack(anchor="w", padx=20, pady=(18, 10))
        self.m_name = self.field(form, "Full name"); self.m_name.pack(fill="x", padx=18, pady=5)
        self.m_username = self.field(form, "Unique ID / Username"); self.m_username.pack(fill="x", padx=18, pady=5)
        self.m_phone = self.field(form, "Phone"); self.m_phone.pack(fill="x", padx=18, pady=5)
        self.m_plan = ctk.CTkOptionMenu(form, values=["Monthly", "Quarterly", "Annual", "Custom"], height=40,
                                        fg_color="#202938", button_color="#e33445")
        self.m_plan.pack(fill="x", padx=18, pady=5)
        self.m_days = self.field(form, "Custom duration in days (e.g. 45)")
        self.m_days.pack(fill="x", padx=18, pady=5)
        self.m_password = self.field(form, "Temporary password", "•"); self.m_password.pack(fill="x", padx=18, pady=5)
        self.button(form, "ADD MEMBER", self.add_member).pack(fill="x", padx=18, pady=(10, 5))
        self.button(form, "ACTIVATE SELECTED", lambda: self.set_member_active(1), True).pack(fill="x", padx=18, pady=5)
        self.button(form, "DEACTIVATE SELECTED", lambda: self.set_member_active(0), True).pack(fill="x", padx=18, pady=5)
        self.button(form, "DELETE SELECTED", self.delete_member, True).pack(fill="x", padx=18, pady=5)
        panel = ctk.CTkFrame(body, fg_color="#111722", corner_radius=16)
        panel.pack(side="left", fill="both", expand=True)
        bar = ctk.CTkFrame(panel, fg_color="transparent"); bar.pack(fill="x", padx=16, pady=14)
        self.search = self.field(bar, "Search name or username"); self.search.pack(side="left", fill="x", expand=True)
        self.button(bar, "SEARCH", self.refresh_members).pack(side="left", padx=8)
        self.member_list = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.member_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.refresh_members()

    def add_member(self):
        name = self.m_name.get().strip()
        username = self.m_username.get().strip()
        phone = self.m_phone.get().strip()
        plan = self.m_plan.get()
        password = self.m_password.get()
        if not name or not username or not password:
            messagebox.showwarning("Missing details", "Name, username and temporary password are required.")
            return
        if not username.replace("_", "").replace("-", "").isalnum():
            messagebox.showwarning("Invalid username", "Use letters, numbers, hyphens or underscores.")
            return
        if plan == "Custom":
            try:
                days = int(self.m_days.get().strip())
                if days < 1 or days > 3650:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Invalid duration", "Enter a whole number of days from 1 to 3650.")
                return
        else:
            days = {"Monthly": 30, "Quarterly": 90, "Annual": 365}[plan]
        start = date.today()
        salt = secrets.token_hex(16)
        try:
            self.con.execute("""INSERT INTO members(name,email,phone,plan,start_date,expiry_date,password_hash,salt,username,is_active)
                VALUES(?,?,?,?,?,?,?,?,?,1)""",
                (name, username + "@local.invalid", phone, plan, start.isoformat(),
                 (start + timedelta(days=days)).isoformat(), hash_password(password, salt), salt, username))
            self.con.commit()
            messagebox.showinfo("Member added", f"{name} was registered. Login username: {username}\nDuration: {days} days")
            for w in (self.m_name, self.m_username, self.m_phone, self.m_password, self.m_days):
                w.delete(0, "end")
            self.refresh_members()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate username", "That username is already in use. Choose another.")

    def refresh_members(self):
        for w in self.member_list.winfo_children():
            w.destroy()
        term = self.search.get().strip().lower()
        rows = self.con.execute("SELECT * FROM members ORDER BY id DESC").fetchall()
        shown = 0
        for r in rows:
            if term and term not in r["name"].lower() and term not in (r["username"] or "").lower():
                continue
            shown += 1
            expired = r["expiry_date"] < date.today().isoformat()
            status = "DEACTIVATED" if not r["is_active"] else ("EXPIRED" if expired else "ACTIVE")
            color = "#e3a044" if not r["is_active"] else ("#e33445" if expired else "#45c486")
            card = ctk.CTkFrame(self.member_list, fg_color="#171f2c", corner_radius=10)
            card.pack(fill="x", pady=5, padx=3)
            info = f'ID #{r["id"]}  •  {r["name"]}  •  @{r["username"]}\n{r["plan"]} | Expires {r["expiry_date"]}'
            ctk.CTkLabel(card, text=info, justify="left", anchor="w", font=("Arial", 12),
                         text_color="#e8ebf0").pack(side="left", fill="x", expand=True, padx=12, pady=12)
            ctk.CTkLabel(card, text=status, text_color=color, font=("Arial", 10, "bold")).pack(side="right", padx=10)
            self.button(card, "SELECT", lambda mid=r["id"]: self.select_member(mid), True).pack(side="right", padx=6, pady=8)
        if shown == 0:
            ctk.CTkLabel(self.member_list, text="No matching members.", text_color="#8992a3").pack(pady=25)

    def select_member(self, mid):
        self.selected_id = mid
        row = self.con.execute("SELECT name FROM members WHERE id=?", (mid,)).fetchone()
        messagebox.showinfo("Selected", f"Selected member: {row['name']}")

    def set_member_active(self, active):
        if not self.selected_id:
            messagebox.showwarning("Select a member", "Select a member first.")
            return
        self.con.execute("UPDATE members SET is_active=? WHERE id=?", (active, self.selected_id))
        self.con.commit()
        self.refresh_members()
        messagebox.showinfo("Member updated", "Member account activated." if active else "Member account deactivated.")

    def delete_member(self):
        if not self.selected_id:
            messagebox.showwarning("Select a member", "Select a member first.")
            return
        if messagebox.askyesno("Confirm deletion", "Delete the selected member?"):
            self.con.execute("DELETE FROM members WHERE id=?", (self.selected_id,))
            self.con.commit()
            self.selected_id = None
            self.refresh_members()

    def show_member_home(self):
        self.clear()
        member = self.con.execute("SELECT * FROM members WHERE id=?", (self.current_member_id,)).fetchone()
        if not member:
            self.show_login()
            return
        shell = ctk.CTkFrame(self, fg_color="transparent")
        shell.pack(fill="both", expand=True, padx=34, pady=30)
        self.button(shell, "← BACK / SIGN OUT", self.show_login, True, user=True).pack(anchor="e")
        self.heading(shell, f"Welcome, {member['name']}", "Your personal membership space", color="#74bfff")
        card = ctk.CTkFrame(shell, fg_color="#101d2b", corner_radius=18)
        card.pack(fill="x", pady=25)
        remaining = max(0, (date.fromisoformat(member["expiry_date"]) - date.today()).days)
        for label, value in [("MEMBER ID", str(member["id"])), ("USERNAME", member["username"]),
                             ("PLAN", member["plan"]), ("EXPIRY DATE", member["expiry_date"]),
                             ("DAYS REMAINING", str(remaining))]:
            line = ctk.CTkFrame(card, fg_color="transparent")
            line.pack(fill="x", padx=22, pady=8)
            ctk.CTkLabel(line, text=label, text_color="#8da8bf", font=("Arial", 11, "bold")).pack(side="left")
            ctk.CTkLabel(line, text=value, text_color="#e8f4ff", font=("Arial", 13, "bold")).pack(side="right")
        self.button(shell, "OPEN FITNESS AI COACH", self.show_member_ai, user=True).pack(anchor="w", pady=8)
        ctk.CTkLabel(shell, text="For membership changes or account help, contact the gym administrator.",
                     text_color="#8992a3", font=("Arial", 12)).pack(anchor="w", pady=20)

    def show_member_ai(self):
        self.clear()
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.pack(fill="both", expand=True, padx=32, pady=26)
        self.back_button(area, self.show_member_home, user=True)
        self.heading(area, "Member fitness assistant", "General, age-appropriate fitness and wellness guidance.", color="#74bfff")
        self.build_ai_chat(area, user=True)

    def show_ai(self):
        self.clear()
        self.admin_sidebar()
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.pack(side="left", fill="both", expand=True, padx=32, pady=26)
        self.back_button(area, self.show_dashboard)
        self.heading(area, "Groq AI fitness assistant", "Ask general questions about training, recovery and healthy habits.")
        self.build_ai_chat(area, user=False)

    def build_ai_chat(self, area, user=False):
        keyrow = ctk.CTkFrame(area, fg_color="#111722", corner_radius=12)
        keyrow.pack(fill="x", pady=16)
        ctk.CTkLabel(keyrow, text="Groq API key", text_color="#aab3c1").pack(side="left", padx=14)
        self.key_entry = self.field(keyrow, "Paste Groq key (kept only for this session)", "•")
        self.key_entry.pack(side="left", fill="x", expand=True, padx=8, pady=10)
        if self.api_key:
            self.key_entry.insert(0, self.api_key)
        self.chat = ctk.CTkTextbox(area, fg_color="#111722", corner_radius=14, text_color="#e8ebf0", font=("Arial", 13))
        self.chat.pack(fill="both", expand=True, pady=(0, 12))
        self.chat.insert("end", "IRONCLAD AI  •  Connected to Groq when you send a message.\n")
        row = ctk.CTkFrame(area, fg_color="transparent")
        row.pack(fill="x")
        self.prompt = self.field(row, "Ask about exercise, recovery or healthy habits...")
        self.prompt.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.button(row, "SEND", self.ask_ai, user=user).pack(side="right")

    def ask_ai(self):
        prompt = self.prompt.get().strip()
        key = self.key_entry.get().strip() or self.api_key
        if not prompt:
            return
        if not key:
            messagebox.showwarning("Groq API key needed", "Enter your Groq API key or set the GROQ_API_KEY environment variable. Never share it in chat or commit it to GitHub.")
            return
        self.api_key = key
        self.chat.insert("end", f"\nYOU\n{prompt}\n\nIRONCLAD AI\nThinking...\n")
        self.chat.see("end")
        self.prompt.delete(0, "end")
        self.update_idletasks()
        try:
            response = requests.post(GROQ_URL,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": GROQ_MODEL, "messages":[
                    {"role":"system","content":"You are a helpful fitness education assistant. Give general, age-appropriate wellness information. Do not diagnose conditions or prescribe extreme diets or unsafe training."},
                    {"role":"user","content":prompt}], "temperature":0.6}, timeout=45)
            if response.status_code != 200:
                try:
                    error = response.json().get("error", {}).get("message", f"HTTP {response.status_code}")
                except ValueError:
                    error = f"HTTP {response.status_code}: {response.text[:300]}"
                answer = "Groq API error: " + error
            else:
                answer = response.json()["choices"][0]["message"]["content"].strip()
        except requests.RequestException as exc:
            answer = "Connection error: " + str(exc)
        except (KeyError, IndexError, ValueError) as exc:
            answer = "Unexpected Groq response: " + str(exc)
        self.chat.insert("end", answer + "\n")
        self.chat.see("end")

if __name__ == "__main__":
    GymApp().mainloop()
