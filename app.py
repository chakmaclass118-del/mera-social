
from flask import Flask, request, redirect, session, render_template_string
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "mera-social-demo-key"

def db():
    return sqlite3.connect("social.db")

with db() as con:
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        content TEXT
    )""")

page = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mera Social</title>
<style>
body{margin:0;background:#f0f2f5;font-family:Arial}
header{background:#ffcc00;padding:20px;text-align:center;font-size:27px;font-weight:bold}
.card{background:white;margin:15px;padding:18px;border-radius:15px}
input,textarea{width:95%;padding:12px;margin:8px 0;border:1px solid #ddd;border-radius:8px}
button{background:#ffcc00;padding:12px 20px;border:0;border-radius:10px;font-weight:bold}
.post{background:white;padding:15px;margin:12px;border-radius:12px}
a{color:#333}
</style>
</head>
<body>
<header>💛 Mera Social</header>
<main style="max-width:600px;margin:auto">

{% if not session.get('user') %}
<div class="card">
<h2>👤 Login</h2>
<form action="/login" method="POST">
<input name="username" placeholder="Username" required>
<input name="password" type="password" placeholder="Password" required>
<button>Login</button>
</form>
<hr>
<h3>Create New Account</h3>
<form action="/signup" method="POST">
<input name="username" placeholder="Choose Username" required>
<input name="password" type="password" placeholder="Choose Password" required>
<button>Sign Up</button>
</form>
</div>
{% else %}
<div class="card">
<h2>Welcome 💛 {{ session['user'] }}</h2>
<a href="/logout">Logout</a>
</div>
<div class="card">
<h3>What's on your mind?</h3>
<form method="POST">
<textarea name="content" placeholder="Apni baat likhiye..." required></textarea>
<button>Post Share Karein</button>
</form>
</div>
<h3>🌍 Home Feed</h3>
{% for p in posts %}
<div class="post">
<b>👤 {{p[0]}}</b>
<p>{{p[1]}}</p>
</div>
{% else %}
<div class="card">Abhi koi post nahi hai 💛</div>
{% endfor %}
{% endif %}
</main>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    if not session.get("user"):
        return redirect("/login")

    if request.method == "POST":
        content = request.form.get("content", "").strip()
        if content:
            with db() as con:
                con.execute(
                    "INSERT INTO posts (username, content) VALUES (?, ?)",
                    (session["user"], content)
                )
        return redirect("/")

    with db() as con:
        posts = con.execute(
            "SELECT username, content FROM posts ORDER BY id DESC"
        ).fetchall()

    return render_template_string(page, posts=posts)

@app.route("/signup", methods=["POST"])
def signup():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if len(username) < 3 or len(password) < 6:
        return "Username 3 aur password 6 characters ka hona chahiye."

    try:
        with db() as con:
            con.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, generate_password_hash(password))
            )
        return redirect("/login")
    except sqlite3.IntegrityError:
        return "Username already exists!"

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with db() as con:
            user = con.execute(
                "SELECT password FROM users WHERE username=?",
                (username,)
            ).fetchone()

        if user and check_password_hash(user[0], password):
            session["user"] = username
            return redirect("/")

        return "Wrong username or password!"

    return render_template_string(page, posts=[])

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

