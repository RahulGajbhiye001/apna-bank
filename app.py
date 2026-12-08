
# ApnaBank Backend - Ready for PythonAnywhere (flask_app.py)
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3
import random
import os

app = Flask(__name__)
app.secret_key = "apnabank_super_secret_key"

# Set absolute path for bank.db so PythonAnywhere always finds it
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "bank.db")

# Helper function to connect to bank.db
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Create Multi-User Tables automatically
def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, acc_no TEXT UNIQUE, balance INTEGER)")
    cur.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, name TEXT, acc_no TEXT, time TEXT, amount TEXT)")
    
    # Insert default user 'rahul' with encrypted password if empty
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        hashed_pw = generate_password_hash("1234")
        cur.execute("INSERT INTO users (username, password, acc_no, balance) VALUES ('rahul', ?, '1002 4589 7712', 10000)", (hashed_pw,))
        
    conn.commit()
    conn.close()

init_db()

# Login Page
@app.route("/", methods=["GET", "POST"])
def login_page():
    error = ""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user["password"], password):
            session["user"] = username
            return redirect(url_for("dashboard_page"))
        else:
            error = "Invalid Username or Password!"
            
    return render_template("index.html", error=error)

# Register Page (Generates unique Account No & 5000 welcome balance)
@app.route("/register", methods=["GET", "POST"])
def register_page():
    error = ""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        conn = get_db()
        existing = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        
        if existing:
            error = "Username already exists!"
            conn.close()
        else:
            hashed_pw = generate_password_hash(password)
            new_acc = f"1002 {random.randint(1000, 9999)} {random.randint(1000, 9999)}"
            conn.execute("INSERT INTO users (username, password, acc_no, balance) VALUES (?, ?, ?, 5000)", (username, hashed_pw, new_acc))
            conn.commit()
            conn.close()
            return redirect(url_for("login_page"))
            
    return render_template("register.html", error=error)

# Dashboard Page
@app.route("/dashboard")
def dashboard_page():
    if "user" not in session:
        return redirect(url_for("login_page"))
        
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["user"],)).fetchone()
    conn.close()
    return render_template("dashboard.html", user=user)

# Fund Transfer Page
@app.route("/transfer", methods=["GET", "POST"])
def transfer_page():
    if "user" not in session:
        return redirect(url_for("login_page"))
        
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["user"],)).fetchone()
    
    if request.method == "POST":
        action = request.form.get("action")
        name = request.form.get("name") or "Self Deposit"
        acc_no = request.form.get("acc_no") or user["acc_no"]
        amount = int(request.form.get("amount", 0))
        now = datetime.now().strftime("%d-%m-%Y %I:%M %p")
        
        if action == "deposit" and amount > 0:
            new_balance = user["balance"] + amount
            conn.execute("UPDATE users SET balance = ? WHERE username = ?", (new_balance, session["user"]))
            conn.execute("INSERT INTO history (owner, name, acc_no, time, amount) VALUES (?, ?, ?, ?, ?)", (session["user"], "Self Deposit", user["acc_no"], now, f"+ ₹{amount}"))
            conn.commit()
        elif action == "send" and 0 < amount <= user["balance"]:
            new_balance = user["balance"] - amount
            conn.execute("UPDATE users SET balance = ? WHERE username = ?", (new_balance, session["user"]))
            conn.execute("INSERT INTO history (owner, name, acc_no, time, amount) VALUES (?, ?, ?, ?, ?)", (session["user"], name, acc_no, now, f"- ₹{amount}"))
            
            receiver = conn.execute("SELECT * FROM users WHERE acc_no = ?", (acc_no,)).fetchone()
            if receiver:
                rec_bal = receiver["balance"] + amount
                conn.execute("UPDATE users SET balance = ? WHERE acc_no = ?", (rec_bal, acc_no))
                conn.execute("INSERT INTO history (owner, name, acc_no, time, amount) VALUES (?, ?, ?, ?, ?)", (receiver["username"], f"From {session['user']}", user["acc_no"], now, f"+ ₹{amount}"))
            conn.commit()
            
        conn.close()
        return redirect(url_for("dashboard_page"))
        
    conn.close()
    return render_template("transfer.html", balance=user["balance"])

# Transaction History Page
@app.route("/history")
def history_page():
    if "user" not in session:
        return redirect(url_for("login_page"))
        
    conn = get_db()
    transactions = conn.execute("SELECT * FROM history WHERE owner = ? ORDER BY id DESC", (session["user"],)).fetchall()
    conn.close()
    return render_template("history.html", transactions=transactions)

# My Profile Page
@app.route("/profile")
def profile_page():
    if "user" not in session:
        return redirect(url_for("login_page"))
        
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["user"],)).fetchone()
    conn.close()
    return render_template("profile.html", user=user)

# Logout Route
@app.route("/logout")
def logout_page():
    session.clear()
    return redirect(url_for("login_page"))
if __name__=='__main__':
    app.run(debug=True)