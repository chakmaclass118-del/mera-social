from flask import Flask, request, redirect, session, render_template_string
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "mera-social-secret-key")

def db():
    return sqlite3.connect("social.db")

with db() as con:
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE, password TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, content TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS likes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER, username TEXT,
        UNIQUE(post_id, username))""")
    con.execute("""CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER, username TEXT, content TEXT)""")

page = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mera Social</title>
<style>
body{margin:0;background:#f0f2f5;font-family:Arial}
header{background:#ffcc00;padding:20px;text-align:center;font-size:27px;font-weight:bold}
.card,.post{background:white;margin:15px;padding:18px;border-radius:15px}
input,textarea{box-sizing:border-box;width:100%;padding:13px;margin:8px 0;border:1px solid #ddd;border-radius:10px;font-size:16px}
button{background:#ffcc00;padding:12px 18px;border:0;border-radius:10px;font-weight:bold;font-size:15px}
a{color:#333}
.comment{background:#f2f2f2;padding:9px;margin:7px 0;border-radius:8px}

body{padding-bottom:85px}
.bottom-nav{position:fixed;bottom:0;left:0;right:0;background:white;
display:flex;justify-content:space-around;align-items:center;
padding:10px 2px;box-shadow:0 -2px 10px #0002;z-index:999}
.bottom-nav a{text-decoration:none;color:#555;text-align:center;
font-size:12px;display:flex;flex-direction:column;align-items:center;gap:3px}
.bottom-nav span{font-size:23px}
\n</style>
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
</form><hr>
<h3>Create New Account</h3>
<form action="/signup" method="POST">
<input name="username" placeholder="Choose Username" required>
<input name="password" type="password" placeholder="Choose Password" required>
<button>Sign Up</button>
</form>
</div>
{% else %}
<div class="card">
<h2>Welcome 💛 {{session['user']}}</h2>
<a href="/logout">Logout</a>
</div>
<div class="card">
<h3>What's on your mind?</h3>
<form method="POST" action="/post">
<textarea name="content" placeholder="Apni baat likhiye..." required></textarea>
<button>Post Share Karein</button>
</form>
</div>
<h2>🌍 Home Feed</h2>
{% for p in posts %}
<div class="post">
<b>👤 {{p.username}}</b>
<p>{{p.content}}</p>
<form method="POST" action="/like">
<input type="hidden" name="post_id" value="{{p.id}}">
<button>❤️ Like ({{p.likes}})</button>
</form>
{% if p.liked %}
<small>Aapne like kiya hai ❤️</small>
{% endif %}
<h4>💬 Comments</h4>
{% for c in p.comments %}
<div class="comment"><b>{{c[0]}}</b>: {{c[1]}}</div>
{% endfor %}
<form method="POST" action="/comment">
<input type="hidden" name="post_id" value="{{p.id}}">
<input name="content" placeholder="Comment likhiye..." required>
<button>Comment bhejein</button>
</form>
{% if p.username == session['user'] %}
<form method="POST" action="/delete">
<input type="hidden" name="post_id" value="{{p.id}}">
<button>🗑️ Delete Post</button>
</form>
{% endif %}
</div>
{% else %}
<div class="card">Abhi koi post nahi hai 💛</div>
{% endfor %}
{% endif %}
</main>

<nav class="bottom-nav">
<a href="/"><span>🏠</span>Home</a>
<a href="#friends"><span>👥</span>Friends</a>
<a href="#videos"><span>🎬</span>Video</a>
<a href="#notifications"><span>🔔</span>Alerts</a>
<a href="#messages"><span>💬</span>Messages</a>
<a href="#profile"><span>👤</span>Profile</a>
</nav>
\n</body>
</html>
"""

@app.route("/")
def home():
    if not session.get("user"):
        return redirect("/login")
    posts = []
    with db() as con:
        rows = con.execute(
            "SELECT id, username, content FROM posts ORDER BY id DESC"
        ).fetchall()
        for r in rows:
            count = con.execute(
                "SELECT COUNT(*) FROM likes WHERE post_id=?", (r[0],)
            ).fetchone()[0]
            liked = con.execute(
                "SELECT id FROM likes WHERE post_id=? AND username=?",
                (r[0], session["user"])
            ).fetchone()
            comments = con.execute(
                "SELECT username, content FROM comments WHERE post_id=? ORDER BY id",
                (r[0],)
            ).fetchall()
            posts.append(type("Post", (), {
                "id": r[0], "username": r[1], "content": r[2],
                "likes": count, "liked": bool(liked), "comments": comments
            })())
    return render_template_string(page, posts=posts)

@app.route("/post", methods=["POST"])
def post():
    if not session.get("user"):
        return redirect("/login")
    content = request.form.get("content", "").strip()
    if content:
        with db() as con:
            con.execute("INSERT INTO posts (username,content) VALUES (?,?)",
                        (session["user"], content))
    return redirect("/")

@app.route("/like", methods=["POST"])
def like():
    if not session.get("user"):
        return redirect("/login")
    post_id = request.form.get("post_id")
    with db() as con:
        old = con.execute(
            "SELECT id FROM likes WHERE post_id=? AND username=?",
            (post_id, session["user"])
        ).fetchone()
        if old:
            con.execute("DELETE FROM likes WHERE id=?", (old[0],))
        else:
            con.execute("INSERT OR IGNORE INTO likes (post_id,username) VALUES (?,?)",
                        (post_id, session["user"]))
    return redirect("/")

@app.route("/comment", methods=["POST"])
def comment():
    if not session.get("user"):
        return redirect("/login")
    content = request.form.get("content", "").strip()
    post_id = request.form.get("post_id")
    if content:
        with db() as con:
            con.execute("INSERT INTO comments (post_id,username,content) VALUES (?,?,?)",
                        (post_id, session["user"], content))
    return redirect("/")

@app.route("/delete", methods=["POST"])
def delete():
    if not session.get("user"):
        return redirect("/login")
    post_id = request.form.get("post_id")
    with db() as con:
        con.execute("DELETE FROM posts WHERE id=? AND username=?",
                    (post_id, session["user"]))
        con.execute("DELETE FROM likes WHERE post_id=?", (post_id,))
        con.execute("DELETE FROM comments WHERE post_id=?", (post_id,))
    return redirect("/")

@app.route("/signup", methods=["POST"])
def signup():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if len(username) < 3 or len(password) < 6:
        return "Username kam se kam 3 aur password 6 characters ka hona chahiye."
    try:
        with db() as con:
            con.execute("INSERT INTO users (username,password) VALUES (?,?)",
                        (username, generate_password_hash(password)))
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
                "SELECT password FROM users WHERE username=?", (username,)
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
