import os
import sqlite3
import hashlib
import secrets
import tkinter as tk
from tkinter import messagebox
from datetime import date, timedelta
import customtkinter as ctk
import requests

APP_NAME = "IRONCLAD  |  GYM MANAGEMENT"
DB_PATH = "gym_management.db"
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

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
    if not con.execute("SELECT 1 FROM admins").fetchone():
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac("sha256", b"admin123", salt.encode(), 200000).hex()
        con.execute("INSERT INTO admins VALUES (?,?,?)", ("admin", digest, salt))
    con.commit()
    return con

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()

class GymApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1180x760")
        self.minsize(980, 650)
        self.configure(fg_color="#090b10")
        self.con = connect_db()
        self.selected_id = None
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.show_login()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def heading(self, parent, title, subtitle=""):
        ctk.CTkLabel(parent, text=title, font=("Arial", 30, "bold"), text_color="#f4f5f7").pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(parent, text=subtitle, font=("Arial", 13), text_color="#8992a3").pack(anchor="w", pady=(4, 0))

    def field(self, parent, placeholder, show=None):
        return ctk.CTkEntry(parent, placeholder_text=placeholder, height=42, corner_radius=10,
                            fg_color="#111722", border_color="#293243", text_color="#f5f6f8",
                            show=show)

    def button(self, parent, text, command, secondary=False):
        return ctk.CTkButton(parent, text=text, command=command, height=42, corner_radius=10,
            fg_color="#202938" if secondary else "#e33445",
            hover_color="#2d3a4d" if secondary else "#bd2636",
            text_color="#ffffff", font=("Arial", 13, "bold"))

    def show_login(self):
        self.clear()
        shell = ctk.CTkFrame(self, fg_color="transparent")
        shell.pack(fill="both", expand=True, padx=40, pady=35)
        left = ctk.CTkFrame(shell, fg_color="#111722", corner_radius=22, width=470)
        left.pack(side="left", fill="both", expand=True, padx=(0, 16))
        left.pack_propagate(False)
        ctk.CTkLabel(left, text="IRON\nCLAD", font=("Arial Black", 62, "bold"),
                     text_color="#e33445", justify="left").pack(anchor="w", padx=48, pady=(100, 12))
        ctk.CTkLabel(left, text="TRAIN HARD.\nTRACK SMART.\nGET STRONGER.", font=("Arial", 19, "bold"),
                     text_color="#dce1e9", justify="left").pack(anchor="w", padx=52)
        ctk.CTkLabel(left, text="MEMBERSHIP  •  PERFORMANCE  •  PROGRESS",
                     font=("Arial", 10, "bold"), text_color="#788497").pack(anchor="w", padx=52, pady=28)
        right = ctk.CTkFrame(shell, fg_color="#0e131c", corner_radius=22, width=440)
        right.pack(side="right", fill="both", expand=True)
        right.pack_propagate(False)
        ctk.CTkLabel(right, text="WELCOME BACK", font=("Arial", 12, "bold"),
                     text_color="#e33445").pack(anchor="w", padx=55, pady=(125, 8))
        ctk.CTkLabel(right, text="Sign in to continue", font=("Arial", 26, "bold")).pack(anchor="w", padx=55, pady=(0, 24))
        self.login_user = self.field(right, "Username")
        self.login_user.pack(fill="x", padx=55, pady=7)
        self.login_pass = self.field(right, "Password", "•")
        self.login_pass.pack(fill="x", padx=55, pady=7)
        self.button(right, "SIGN IN", self.login).pack(fill="x", padx=55, pady=(18, 10))
        ctk.CTkLabel(right, text="Demo admin: admin  /  admin123", text_color="#788497",
                     font=("Arial", 11)).pack(padx=55, pady=6)

    def login(self):
        u, p = self.login_user.get().strip(), self.login_pass.get()
        row = self.con.execute("SELECT * FROM admins WHERE username=?", (u,)).fetchone()
        if row and hash_password(p, row["salt"]) == row["password_hash"]:
            self.show_dashboard()
        else:
            messagebox.showerror("Sign in failed", "Incorrect username or password.")

    def show_dashboard(self):
        self.clear()
        sidebar = ctk.CTkFrame(self, width=220, fg_color="#0e131c", corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ctk.CTkLabel(sidebar, text="IRONCLAD", font=("Arial Black", 23), text_color="#e33445").pack(anchor="w", padx=24, pady=(30, 4))
        ctk.CTkLabel(sidebar, text="GYM CONTROL CENTER", font=("Arial", 9, "bold"), text_color="#788497").pack(anchor="w", padx=24, pady=(0, 35))
        for label, command in [("Overview", self.show_dashboard), ("Members", self.show_members), ("AI COACH", self.show_ai)]:
            self.button(sidebar, label, command, True).pack(fill="x", padx=16, pady=6)
        self.button(sidebar, "Sign out", self.show_login, True).pack(side="bottom", fill="x", padx=16, pady=20)
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(side="left", fill="both", expand=True, padx=32, pady=28)
        self.heading(main, "Dashboard", "Your gym at a glance. Keep every membership on track.")
        rows = self.con.execute("SELECT * FROM members").fetchall()
        active = sum(1 for r in rows if r["expiry_date"] >= date.today().isoformat())
        expired = len(rows) - active
        stats = ctk.CTkFrame(main, fg_color="transparent")
        stats.pack(fill="x", pady=25)
        for label, value, color in [("TOTAL MEMBERS", len(rows), "#f3f5f8"), ("ACTIVE", active, "#45c486"), ("EXPIRED", expired, "#e33445")]:
            card = ctk.CTkFrame(stats, fg_color="#111722", corner_radius=16)
            card.pack(side="left", fill="x", expand=True, padx=(0, 12), ipady=18)
            ctk.CTkLabel(card, text=label, text_color="#8992a3", font=("Arial", 11, "bold")).pack(anchor="w", padx=20, pady=(14, 5))
            ctk.CTkLabel(card, text=str(value), text_color=color, font=("Arial", 34, "bold")).pack(anchor="w", padx=20, pady=(0, 12))
        ctk.CTkLabel(main, text="QUICK ACTIONS", text_color="#8992a3", font=("Arial", 11, "bold")).pack(anchor="w", pady=(12, 10))
        self.button(main, "+  Add or manage members", self.show_members).pack(anchor="w", ipadx=14)
        self.button(main, "✦  Open AI fitness assistant", self.show_ai, True).pack(anchor="w", ipadx=14, pady=10)

    def show_members(self):
        self.clear()
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=30, pady=(25, 12))
        self.heading(top, "Member management", "Register members and monitor membership expiry.")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=30, pady=8)
        form = ctk.CTkFrame(body, fg_color="#111722", corner_radius=16, width=330)
        form.pack(side="left", fill="y", padx=(0, 18))
        form.pack_propagate(False)
        ctk.CTkLabel(form, text="NEW MEMBER", font=("Arial", 15, "bold")).pack(anchor="w", padx=20, pady=(20, 12))
        self.m_name = self.field(form, "Full name"); self.m_name.pack(fill="x", padx=18, pady=6)
        self.m_email = self.field(form, "Email"); self.m_email.pack(fill="x", padx=18, pady=6)
        self.m_phone = self.field(form, "Phone"); self.m_phone.pack(fill="x", padx=18, pady=6)
        self.m_plan = ctk.CTkOptionMenu(form, values=["Monthly", "Quarterly", "Annual"], height=40,
                                        fg_color="#202938", button_color="#e33445")
        self.m_plan.pack(fill="x", padx=18, pady=6)
        self.m_password = self.field(form, "Temporary password", "•"); self.m_password.pack(fill="x", padx=18, pady=6)
        self.button(form, "ADD MEMBER", self.add_member).pack(fill="x", padx=18, pady=(12, 6))
        self.button(form, "DELETE SELECTED", self.delete_member, True).pack(fill="x", padx=18, pady=6)
        panel = ctk.CTkFrame(body, fg_color="#111722", corner_radius=16)
        panel.pack(side="left", fill="both", expand=True)
        bar = ctk.CTkFrame(panel, fg_color="transparent")
        bar.pack(fill="x", padx=18, pady=16)
        self.search = self.field(bar, "Search name or email")
        self.search.pack(side="left", fill="x", expand=True)
        self.button(bar, "SEARCH", self.refresh_members).pack(side="left", padx=8)
        self.member_list = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.member_list.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.refresh_members()

    def add_member(self):
        name, email, phone, plan, password = self.m_name.get().strip(), self.m_email.get().strip(), self.m_phone.get().strip(), self.m_plan.get(), self.m_password.get()
        if not name or not email or not password:
            messagebox.showwarning("Missing details", "Name, email and temporary password are required."); return
        days = {"Monthly":30, "Quarterly":90, "Annual":365}[plan]
        start = date.today()
        salt = secrets.token_hex(16)
        try:
            self.con.execute("INSERT INTO members(name,email,phone,plan,start_date,expiry_date,password_hash,salt) VALUES(?,?,?,?,?,?,?,?)",
                (name,email,phone,plan,start.isoformat(),(start+timedelta(days=days)).isoformat(),hash_password(password,salt),salt))
            self.con.commit()
            messagebox.showinfo("Member added", f"{name} was registered successfully.")
            for w in (self.m_name,self.m_email,self.m_phone,self.m_password): w.delete(0,"end")
            self.refresh_members()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate email", "A member with this email already exists.")

    def refresh_members(self):
        for w in self.member_list.winfo_children(): w.destroy()
        term = self.search.get().strip().lower()
        rows = self.con.execute("SELECT * FROM members ORDER BY id DESC").fetchall()
        shown = 0
        for r in rows:
            if term and term not in r["name"].lower() and term not in r["email"].lower(): continue
            shown += 1
            active = r["expiry_date"] >= date.today().isoformat()
            card = ctk.CTkFrame(self.member_list, fg_color="#171f2c", corner_radius=10)
            card.pack(fill="x", pady=5, padx=3)
            info = f'{r["name"]}   •   {r["email"]}\n{r["plan"]} plan  |  Expires {r["expiry_date"]}'
            ctk.CTkLabel(card, text=info, justify="left", anchor="w", font=("Arial", 12),
                         text_color="#e8ebf0").pack(side="left", fill="x", expand=True, padx=14, pady=12)
            ctk.CTkLabel(card, text="ACTIVE" if active else "EXPIRED",
                         text_color="#45c486" if active else "#e33445",
                         font=("Arial", 10, "bold")).pack(side="right", padx=16)
            self.button(card, "SELECT", lambda mid=r["id"]: self.select_member(mid), True).pack(side="right", padx=8, pady=8)
        if shown == 0:
            ctk.CTkLabel(self.member_list, text="No matching members.", text_color="#8992a3").pack(pady=25)

    def select_member(self, mid):
        self.selected_id = mid
        row = self.con.execute("SELECT name FROM members WHERE id=?", (mid,)).fetchone()
        messagebox.showinfo("Selected", f"Selected member: {row['name']}")

    def delete_member(self):
        if not self.selected_id:
            messagebox.showwarning("Select a member", "Select a member first."); return
        if messagebox.askyesno("Confirm deletion", "Delete the selected member?"):
            self.con.execute("DELETE FROM members WHERE id=?", (self.selected_id,))
            self.con.commit(); self.selected_id = None; self.refresh_members()

    def show_ai(self):
        self.clear()
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.pack(fill="both", expand=True, padx=32, pady=28)
        self.heading(area, "AI fitness assistant", "Ask general questions about training, recovery and healthy habits.")
        keyrow = ctk.CTkFrame(area, fg_color="#111722", corner_radius=12)
        keyrow.pack(fill="x", pady=18)
        ctk.CTkLabel(keyrow, text="OpenAI API key", text_color="#aab3c1").pack(side="left", padx=14)
        self.key_entry = self.field(keyrow, "Paste key here (kept only for this session)", "•")
        self.key_entry.pack(side="left", fill="x", expand=True, padx=8, pady=10)
        if self.api_key: self.key_entry.insert(0, self.api_key)
        self.chat = ctk.CTkTextbox(area, fg_color="#111722", corner_radius=14, text_color="#e8ebf0", font=("Arial", 13))
        self.chat.pack(fill="both", expand=True, pady=(0, 12))
        self.chat.insert("end", "IRONCLAD AI  •  Ready when you are.\n")
        row = ctk.CTkFrame(area, fg_color="transparent")
        row.pack(fill="x")
        self.prompt = self.field(row, "Ask about exercise, recovery or nutrition...")
        self.prompt.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.button(row, "SEND", self.ask_ai).pack(side="right")

    def ask_ai(self):
        prompt = self.prompt.get().strip()
        key = self.key_entry.get().strip() or self.api_key
        if not prompt: return
        if not key:
            messagebox.showwarning("API key needed", "Set OPENAI_API_KEY or enter your key above. Never share it in chat or commit it to GitHub."); return
        self.api_key = key
        self.chat.insert("end", f"\nYOU\n{prompt}\n\nIRONCLAD AI\nThinking...\n")
        self.chat.see("end"); self.prompt.delete(0, "end"); self.update_idletasks()
        try:
            response = requests.post("https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model":"gpt-4o-mini","messages":[
                    {"role":"system","content":"You are a helpful fitness education assistant. Give general, age-appropriate wellness information. Do not diagnose conditions or prescribe extreme diets or unsafe training."},
                    {"role":"user","content":prompt}], "temperature":0.6}, timeout=45)
            if response.status_code != 200:
                data = response.json()
                error = data.get("error", {}).get("message", f"HTTP {response.status_code}")
                answer = "API error: " + error
            else:
                answer = response.json()["choices"][0]["message"]["content"].strip()
        except requests.RequestException as exc:
            answer = "Connection error: " + str(exc)
        self.chat.insert("end", answer + "\n"); self.chat.see("end")

if __name__ == "__main__":
    GymApp().mainloop()
