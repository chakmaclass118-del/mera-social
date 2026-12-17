from flask import Flask, request, redirect, session, render_template_string
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

def db():
    con = sqlite3.connect("social.db")
    con.row_factory = sqlite3.Row
    return con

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

PAGE = r"""
<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mera Social</title>
<style>
:root{--blue:#1877f2;--bg:#f0f2f5;--ink:#1c1e21;--muted:#65676b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);font-family:Arial,sans-serif;color:var(--ink);padding-bottom:78px}
.top{height:60px;background:#fff;display:flex;align-items:center;gap:12px;padding:0 14px;position:sticky;top:0;z-index:5;box-shadow:0 1px 4px #0001}
.logo{font-size:23px;font-weight:800;color:var(--blue);white-space:nowrap}
.search{background:var(--bg);border-radius:22px;padding:10px 14px;flex:1;min-width:0;color:var(--muted)}
.wrap{max-width:650px;margin:14px auto;padding:0 10px}
.card,.post{background:#fff;border-radius:12px;padding:15px;margin-bottom:12px;box-shadow:0 1px 2px #0001}
h2,h3,h4,p{margin-top:0}
h2{font-size:20px}
input,textarea{width:100%;padding:13px;margin:7px 0;border:1px solid #ddd;border-radius:10px;font-size:16px}
textarea{min-height:76px;resize:vertical}
button,.btn{background:var(--blue);color:#fff;padding:11px 16px;border:0;border-radius:9px;font-weight:bold;font-size:14px;text-decoration:none;display:inline-block}
button.secondary{background:#e7f3ff;color:var(--blue)}
.post-head{display:flex;align-items:center;gap:9px;margin-bottom:12px}
.avatar{width:39px;height:39px;border-radius:50%;background:#e7f3ff;color:var(--blue);display:grid;place-items:center;font-weight:bold}
.username{font-weight:bold}
.muted{color:var(--muted);font-size:13px}
.post-text{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.45}
.actions{display:flex;gap:8px;flex-wrap:wrap;border-top:1px solid #eee;padding-top:10px;margin-top:12px}
.comment{background:#f0f2f5;padding:9px 12px;margin:7px 0;border-radius:14px;font-size:14px}
.stories{display:flex;gap:9px;overflow:auto}
.story{min-width:90px;height:115px;border-radius:12px;background:linear-gradient(145deg,#1877f2,#8abaff);color:white;display:flex;align-items:end;padding:10px;font-weight:bold}
.bottom{position:fixed;bottom:0;left:0;right:0;background:#fff;display:flex;justify-content:space-around;padding:8px 2px calc(8px + env(safe-area-inset-bottom));box-shadow:0 -2px 10px #0002;z-index:10}
.bottom a{color:#65676b;text-decoration:none;text-align:center;font-size:11px;display:flex;flex-direction:column;gap:3px;align-items:center;min-width:48px}
.bottom span{font-size:21px}
.bottom a.active{color:var(--blue);font-weight:bold}
hr{border:0;border-top:1px solid #eee;margin:15px 0}
@media(min-width:700px){.wrap{margin-top:22px}.top{padding:0 max(14px,calc((100% - 650px)/2))}}
</style>
</head>
<body>
<header class="top">
  <div class="logo">Mera Social</div>
  <div class="search">🔎 &nbsp; Doston ko dhoondhein</div>
</header>
<main class="wrap">
{% if not session.get('user') %}
  <section class="card">
    <h2>👋 Mera Social mein swagat hai</h2>
    <p class="muted">Login karke apne doston se judiye.</p>
    <form action="/login" method="POST">
      <input name="username" placeholder="Username" required>
      <input name="password" type="password" placeholder="Password" required>
      <button type="submit">Login</button>
    </form>
    <hr>
    <h3>Naya account banayein</h3>
    <form action="/signup" method="POST">
      <input name="username" placeholder="Choose Username" required>
      <input name="password" type="password" placeholder="Choose Password (min 6)" required>
      <button type="submit">Sign Up</button>
    </form>
  </section>
{% else %}
  <section class="card">
    <h2>Namaste, {{ session['user'] }}! 👋</h2>
    <div class="muted">Aaj kya naya hai?</div>
  </section>
  <section class="card">
    <h3>Stories</h3>
    <div class="stories">
      <div class="story">＋ Add Story</div>
      <div class="story">🌟 Mera Social</div>
      <div class="story">😊 Friends</div>
    </div>
    <p class="muted" style="margin:10px 0 0">Stories abhi sirf design preview hain.</p>
  </section>
  <section class="card">
    <h3>What's on your mind?</h3>
    <form method="POST" action="/post">
      <textarea name="content" placeholder="Apni baat likhiye..." required></textarea>
      <button type="submit">＋ Share Post</button>
    </form>
  </section>
  <h2>🌍 Home Feed</h2>
  {% for p in posts %}
  <article class="post">
    <div class="post-head">
      <div class="avatar">{{ p.username[:1]|upper }}</div>
      <div><div class="username">{{ p.username }}</div><div class="muted">Mera Social · Public</div></div>
    </div>
    <div class="post-text">{{ p.content }}</div>
    <div class="actions">
      <form method="POST" action="/like">
        <input type="hidden" name="post_id" value="{{ p.id }}">
        <button class="secondary" type="submit">{% if p.liked %}❤️ Liked{% else %}♡ Like{% endif %} ({{ p.likes }})</button>
      </form>
    </div>
    <h4 style="margin:13px 0 7px">💬 Comments</h4>
    {% for c in p.comments %}
      <div class="comment"><b>{{ c[0] }}</b> {{ c[1] }}</div>
    {% endfor %}
    <form method="POST" action="/comment">
      <input type="hidden" name="post_id" value="{{ p.id }}">
      <input name="content" placeholder="Comment likhiye..." required>
      <button type="submit">Comment</button>
    </form>
    {% if p.username == session['user'] %}
    <form method="POST" action="/delete" onsubmit="return confirm('Post delete karein?')">
      <input type="hidden" name="post_id" value="{{ p.id }}">
      <button type="submit" style="background:#e4e6eb;color:#333;margin-top:8px">🗑 Delete Post</button>
    </form>
    {% endif %}
  </article>
  {% else %}
  <section class="card">Abhi koi post nahi hai. Apni pehli post share karein! 💙</section>
  {% endfor %}
{% endif %}
</main>
<nav class="bottom">
  <a class="active" href="/"><span>🏠</span>Home</a>
  <a href="/feature/friends"><span>👥</span>Friends</a>
  <a href="/feature/videos"><span>🎬</span>Video</a>
  <a href="/feature/notifications"><span>🔔</span>Alerts</a>
  <a href="/feature/messages"><span>💬</span>Messages</a>
  <a href="/feature/profile"><span>👤</span>Profile</a>
</nav>
</body>
</html>
"""

def load_posts(current_user):
    posts = []
    with db() as con:
        rows = con.execute(
            "SELECT id, username, content FROM posts ORDER BY id DESC"
        ).fetchall()
        for row in rows:
            pid = row["id"]
            likes = con.execute("SELECT COUNT(*) FROM likes WHERE post_id=?", (pid,)).fetchone()[0]
            liked = con.execute(
                "SELECT 1 FROM likes WHERE post_id=? AND username=?", (pid, current_user)
            ).fetchone()
            comments = con.execute(
                "SELECT username, content FROM comments WHERE post_id=? ORDER BY id", (pid,)
            ).fetchall()
            posts.append({"id": pid, "username": row["username"], "content": row["content"],
                          "likes": likes, "liked": bool(liked), "comments": comments})
    return posts

@app.route("/")
def home():
    user = session.get("user")
    if not user:
        return redirect("/login")
    return render_template_string(PAGE, posts=load_posts(user))

@app.route("/post", methods=["POST"])
def post():
    if not session.get("user"):
        return redirect("/login")
    content = request.form.get("content", "").strip()
    if content:
        with db() as con:
            con.execute("INSERT INTO posts (username,content) VALUES (?,?)", (session["user"], content))
    return redirect("/")

@app.route("/like", methods=["POST"])
def like():
    if not session.get("user"):
        return redirect("/login")
    post_id = request.form.get("post_id", "")
    with db() as con:
        old = con.execute("SELECT id FROM likes WHERE post_id=? AND username=?",
                          (post_id, session["user"])).fetchone()
        if old:
            con.execute("DELETE FROM likes WHERE id=?", (old["id"],))
        else:
            con.execute("INSERT OR IGNORE INTO likes (post_id,username) VALUES (?,?)",
                        (post_id, session["user"]))
    return redirect("/")

@app.route("/comment", methods=["POST"])
def comment():
    if not session.get("user"):
        return redirect("/login")
    content = request.form.get("content", "").strip()
    post_id = request.form.get("post_id", "")
    if content:
        with db() as con:
            con.execute("INSERT INTO comments (post_id,username,content) VALUES (?,?,?)",
                        (post_id, session["user"], content))
    return redirect("/")

@app.route("/delete", methods=["POST"])
def delete():
    if not session.get("user"):
        return redirect("/login")
    post_id = request.form.get("post_id", "")
    with db() as con:
        con.execute("DELETE FROM posts WHERE id=? AND username=?", (post_id, session["user"]))
        con.execute("DELETE FROM likes WHERE post_id=?", (post_id,))
        con.execute("DELETE FROM comments WHERE post_id=?", (post_id,))
    return redirect("/")

@app.route("/signup", methods=["POST"])
def signup():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if len(username) < 3 or len(password) < 6:
        return "Username kam se kam 3 aur password 6 characters ka hona chahiye.", 400
    try:
        with db() as con:
            con.execute("INSERT INTO users (username,password) VALUES (?,?)",
                        (username, generate_password_hash(password)))
        return redirect("/login")
    except sqlite3.IntegrityError:
        return "Username already exists!", 409

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT password FROM users WHERE username=?", (username,)).fetchone()
        valid = False
        if user:
            try:
                valid = check_password_hash(user["password"], password)
            except (ValueError, TypeError):
                valid = False
            # Support accounts created by an older version that stored plain passwords.
            if not valid and user["password"] == password:
                valid = True
                with db() as con:
                    con.execute("UPDATE users SET password=? WHERE username=?",
                                (generate_password_hash(password), username))
        if valid:
            session["user"] = username
            return redirect("/")
        return "Wrong username or password!", 401
    return render_template_string(PAGE, posts=[])

@app.route("/feature/<name>")
def feature(name):
    if not session.get("user"):
        return redirect("/login")
    labels = {"friends":"Friends", "videos":"Videos", "notifications":"Notifications",
              "messages":"Messages", "profile":"Profile"}
    title = labels.get(name)
    if not title:
        return redirect("/")
    return render_template_string("""
    <!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{font-family:Arial;background:#f0f2f5;margin:0;padding:20px}
    .box{background:white;padding:22px;border-radius:14px;max-width:560px;margin:30px auto}
    a{color:#1877f2;text-decoration:none;font-weight:bold}</style></head>
    <body><div class="box"><h2>{{ title }}</h2>
    <p>Ye feature abhi taiyar nahi hai. Isko agle update mein functional banayenge.</p>
    <a href="/">← Home Feed par wapas</a></div></body></html>
    """, title=title)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
