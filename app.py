from flask import Flask, request, redirect, session, render_template_string, send_from_directory
from werkzeug.utils import secure_filename
import sqlite3, os, json, urllib.request, urllib.error
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(APP_DIR, "social.db")
UPLOAD_FOLDER = os.path.join(APP_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "mp4", "webm", "mov"}
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

def db():
    con = sqlite3.connect(DATABASE_PATH)
    con.row_factory = sqlite3.Row
    return con

with db() as con:
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE, password TEXT)""")
    user_columns = [row[1] for row in con.execute("PRAGMA table_info(users)").fetchall()]
    if "phone" not in user_columns:
        con.execute("ALTER TABLE users ADD COLUMN phone TEXT")
    if "profile_photo" not in user_columns:
        con.execute("ALTER TABLE users ADD COLUMN profile_photo TEXT")
    if "date_of_birth" not in user_columns:
        con.execute("ALTER TABLE users ADD COLUMN date_of_birth TEXT")
    if "gender" not in user_columns:
        con.execute("ALTER TABLE users ADD COLUMN gender TEXT")
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone ON users(phone) WHERE phone IS NOT NULL")
    con.execute("""CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, content TEXT)""")
    post_columns = [row[1] for row in con.execute("PRAGMA table_info(posts)").fetchall()]
    if "media" not in post_columns:
        con.execute("ALTER TABLE posts ADD COLUMN media TEXT")
    con.execute("""CREATE TABLE IF NOT EXISTS likes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER, username TEXT,
        UNIQUE(post_id, username))""")
    con.execute("""CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id INTEGER, username TEXT, content TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS friend_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender TEXT NOT NULL, receiver TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        UNIQUE(sender, receiver))""")
    con.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender TEXT NOT NULL, receiver TEXT NOT NULL,
        content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    con.execute("""CREATE TABLE IF NOT EXISTS stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL,
        media TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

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
body{margin:0;background:#f0f2f5;font-family:Arial,sans-serif;color:#1c1e21;padding-bottom:82px}
.top{height:62px;background:#fff;display:flex;align-items:center;gap:12px;padding:0 14px;position:sticky;top:0;z-index:5;box-shadow:0 1px 5px #0002}
.logo{font-size:25px;font-weight:900;letter-spacing:-1px;color:#0866ff;white-space:nowrap}
.search{background:#f0f2f5;border-radius:24px;padding:11px 15px;flex:1;min-width:0;color:#65676b;font-size:14px}
.wrap{max-width:680px;margin:14px auto;padding:0 10px}
.card,.post{background:#fff;border-radius:14px;padding:16px;margin-bottom:13px;box-shadow:0 1px 3px #00000012}
.card h2{font-size:20px;letter-spacing:-.3px}
.card h3{font-size:17px}
.post{padding:15px 16px}
.stories{padding-bottom:3px}
.story{min-width:105px;height:145px;border-radius:14px;background:linear-gradient(155deg,#0866ff,#8bbcff);box-shadow:0 2px 6px #0002}
.post-media{display:block;max-height:520px;object-fit:cover}
button,.btn{background:#0866ff;color:#fff;padding:11px 17px;border:0;border-radius:8px;font-weight:700;font-size:14px;text-decoration:none;display:inline-block;cursor:pointer}
button.secondary{background:#e7f3ff;color:#0866ff}
.actions{display:flex;gap:8px;flex-wrap:wrap;border-top:1px solid #e4e6eb;padding-top:12px;margin-top:13px}
.bottom{position:fixed;bottom:0;left:0;right:0;background:#fff;display:flex;justify-content:space-around;padding:9px 2px calc(9px + env(safe-area-inset-bottom));box-shadow:0 -2px 12px #0002;z-index:10;border-top:1px solid #e4e6eb}
.bottom a{color:#65676b;text-decoration:none;text-align:center;font-size:10px;display:flex;flex-direction:column;gap:4px;align-items:center;min-width:48px;font-weight:600}
.bottom span{font-size:22px}
.bottom a.active{color:#0866ff;font-weight:800}
.avatar{width:42px;height:42px;border-radius:50%;background:#e7f3ff;color:#0866ff;display:grid;place-items:center;font-weight:800;border:1px solid #dbeafe}
@media(min-width:700px){.wrap{margin-top:22px}.top{padding:0 max(14px,calc((100% - 680px)/2))}}
h2,h3,h4,p{margin-top:0}
h2{font-size:20px}
input,textarea{width:100%;padding:13px;margin:7px 0;border:1px solid #ddd;border-radius:10px;font-size:16px}
input[type=file]{background:#f7f8fa}
textarea{min-height:76px;resize:vertical}
.post-media{width:100%;max-height:440px;object-fit:contain;border-radius:10px;margin-top:10px;background:#f0f2f5}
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
  <form class="search" action="/search" method="GET"><input name="q" placeholder="🔎 Doston ko dhoondhein" style="margin:0;padding:0;border:0;background:transparent"></form>
</header>
<main class="wrap">
{% if not session.get('user') %}
  <section class="card">
    <h2>👋 Mera Social mein swagat hai</h2>
    <p class="muted">Login karke apne doston se judiye.</p>
    <h3>Phone Number + Password Login</h3>
    <form action="/login" method="POST">
      <input name="phone" inputmode="numeric" maxlength="10" pattern="[0-9]{10}" placeholder="10 digit mobile number" required>
      <input name="password" type="password" placeholder="Password" required>
      <button type="submit">Login</button>
    </form>
    <hr>
    <h3>Phone Number + OTP Login</h3>
    <form action="/otp-send" method="POST">
      <input name="phone" inputmode="numeric" maxlength="10" pattern="[0-9]{10}" placeholder="10 digit mobile number" required>
      <button type="submit">Send OTP</button>
    </form>
    <form action="/otp-login" method="POST">
      <input name="phone" inputmode="numeric" maxlength="10" pattern="[0-9]{10}" placeholder="Same mobile number" required>
      <input name="otp" inputmode="numeric" maxlength="10" placeholder="Enter OTP" required>
      <button type="submit">Verify OTP & Login</button>
    </form>
    <hr>
    <h3>Purane account ke liye Username + Password</h3>
    <form action="/login" method="POST">
      <input name="username" placeholder="Purana Username">
      <input name="password" type="password" placeholder="Password">
      <button type="submit">Old Account Login</button>
    </form>
    <hr>
    <h3>Naya account banayein</h3>
    <form action="/signup" method="POST">
      <input name="username" placeholder="Choose Username" required>
      <input name="phone" inputmode="numeric" maxlength="10" pattern="[0-9]{10}" placeholder="10 digit mobile number" required>
      <input name="password" type="password" placeholder="Choose Password (min 6)" required>
      <button type="submit">Sign Up</button>
    </form>
  </section>
{% else %}
  <section class="card">
    <div class="post-head">
      <div class="avatar">{{ session['user'][:1]|upper }}</div>
      <div><h2 style="margin:0 0 4px">Namaste, {{ session['user'] }}! 👋</h2><div class="muted">Mera Social par aapka swagat hai</div></div>
    </div>
  </section>
  <section class="card">
    <h3>Stories</h3>
    <form method="POST" action="/story" enctype="multipart/form-data" style="margin-bottom:12px">
      <input type="file" name="story_media" accept="image/*,video/mp4,video/webm,video/quicktime" required>
      <button type="submit">＋ Add Story (24 ghante)</button>
    </form>
    <div class="stories">
      {% for st in stories %}<a class="story" href="/uploads/{{ st['media'] }}" style="text-decoration:none;color:white">{{ st['username'] }}</a>
      {% else %}<div class="story">Abhi story nahi</div>{% endfor %}
    </div>
  </section>
  <section class="card">
    <h3>What's on your mind?</h3>
    <form method="POST" action="/post" enctype="multipart/form-data">
      <textarea name="content" placeholder="Apni baat likhiye..."></textarea>
      <input type="file" name="media" accept="image/*,video/mp4,video/webm,video/quicktime">
      <div class="muted">Photo ya video bhi jod sakte hain (100 MB tak).</div>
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
    {% if p.media %}
      {% if p.media.lower().endswith(('.mp4','.webm','.mov')) %}
        <video class="post-media" controls playsinline src="/uploads/{{ p.media }}"></video>
      {% else %}
        <img class="post-media" src="/uploads/{{ p.media }}" alt="Post photo">
      {% endif %}
    {% endif %}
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
  <a href="/messages"><span>💬</span>Messages</a>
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
                          "media": row["media"] if "media" in row.keys() else None,
                          "likes": likes, "liked": bool(liked), "comments": comments})
    return posts

@app.route("/")
def home():
    user = session.get("user")
    if not user:
        return redirect("/login")
    with db() as con:
        stories = con.execute("SELECT id,username,media,created_at FROM stories WHERE datetime(created_at,'+1 day') > CURRENT_TIMESTAMP ORDER BY id DESC").fetchall()
    return render_template_string(PAGE, posts=load_posts(user), stories=stories)

@app.route("/post", methods=["POST"])
def post():
    if not session.get("user"):
        return redirect("/login")
    content = request.form.get("content", "").strip()
    uploaded = request.files.get("media")
    media_name = None
    if uploaded and uploaded.filename:
        safe_name = secure_filename(uploaded.filename)
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if ext not in ALLOWED_EXTENSIONS:
            return "Is file type ki permission nahi hai. JPG, PNG, GIF, WEBP, MP4, WEBM ya MOV upload karein.", 400
        media_name = secure_filename(f"{session['user']}_{os.urandom(8).hex()}_{safe_name}")
        uploaded.save(os.path.join(UPLOAD_FOLDER, media_name))
    if content or media_name:
        with db() as con:
            con.execute("INSERT INTO posts (username,content,media) VALUES (?,?,?)",
                        (session["user"], content, media_name))
    return redirect("/")

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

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
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    if len(username) < 3 or len(password) < 6 or not (phone.isdigit() and len(phone) == 10):
        return "Username 3+ characters, password 6+ characters aur 10 digit phone number zaroori hai.", 400
    try:
        with db() as con:
            con.execute("INSERT INTO users (username,password,phone) VALUES (?,?,?)",
                        (username, generate_password_hash(password), phone))
        return redirect("/login")
    except sqlite3.IntegrityError:
        return "Username ya phone number pehle se registered hai.", 409

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db() as con:
            if phone:
                user = con.execute("SELECT username,password FROM users WHERE phone=?", (phone,)).fetchone()
            else:
                user = con.execute("SELECT username,password FROM users WHERE username=?", (username,)).fetchone()
        valid = False
        if user:
            try:
                valid = check_password_hash(user["password"], password)
            except (ValueError, TypeError):
                valid = False
            if not valid and user["password"] == password:
                valid = True
                with db() as con:
                    con.execute("UPDATE users SET password=? WHERE username=?",
                                (generate_password_hash(password), user["username"]))
        if valid:
            session["user"] = user["username"]
            return redirect("/")
        return "Phone number/username ya password galat hai. Naya account banane ke liye Sign Up karein.", 401
    return render_template_string(PAGE, posts=[], stories=[])


def fast2sms_post(endpoint, payload):
    api_key = os.environ.get("FAST2SMS_API_KEY", "").strip()
    if not api_key:
        return None, "Fast2SMS API key abhi Render Environment mein set nahi hai."
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://www.fast2sms.com" + endpoint, data=data, method="POST",
        headers={"Authorization": api_key, "accept": "application/json",
                 "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result, None
    except urllib.error.HTTPError as e:
        try: detail = e.read().decode("utf-8")
        except Exception: detail = str(e)
        return None, "Fast2SMS error: " + detail[:350]
    except Exception as e:
        return None, "OTP service se connection nahi hua: " + str(e)[:200]


@app.route("/otp-send", methods=["POST"])
def otp_send():
    phone = request.form.get("phone", "").strip()
    if not (phone.isdigit() and len(phone) == 10):
        return "Sahi 10 digit mobile number dalein.", 400
    with db() as con:
        exists = con.execute("SELECT username FROM users WHERE phone=?", (phone,)).fetchone()
    if not exists:
        return "Is phone number ka Mera Social account nahi mila. Pehle Sign Up karein.", 404
    otp_id = os.environ.get("FAST2SMS_OTP_ID", "").strip()
    if not otp_id:
        return "Fast2SMS OTP Template ID abhi Render Environment mein set nahi hai.", 503
    result, error = fast2sms_post("/dev/otp/send", {"mobile": phone, "otp_id": otp_id, "otp_expiry": 5, "otp_length": 6})
    if error:
        return error, 502
    session["otp_phone"] = phone
    return "OTP bhejne ki request Fast2SMS ko mil gayi. SMS aane par OTP box mein dalein aur Verify OTP dabayein. <a href='/login'>Wapas Login</a>"


@app.route("/otp-login", methods=["POST"])
def otp_login():
    phone = request.form.get("phone", "").strip()
    otp = request.form.get("otp", "").strip()
    if not (phone.isdigit() and len(phone) == 10 and otp.isdigit() and 4 <= len(otp) <= 10):
        return "Phone number aur OTP sahi dalein.", 400
    if session.get("otp_phone") != phone:
        return "Pehle isi phone number par OTP bhejein.", 400
    result, error = fast2sms_post("/dev/otp/verify", {"mobile": phone, "otp": otp})
    if error:
        return error, 401
    with db() as con:
        user = con.execute("SELECT username FROM users WHERE phone=?", (phone,)).fetchone()
    if not user:
        return "Is phone number ka account nahi mila. Pehle Sign Up karein.", 404
    session.pop("otp_phone", None)
    session["user"] = user["username"]
    return redirect("/")

FEATURE_PAGE = r"""
<!doctype html><html lang="hi"><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} - Mera Social</title>
<style>
body{font-family:Arial;background:#f0f2f5;margin:0;color:#1c1e21;padding:16px 12px 35px}
.box{background:white;padding:18px;border-radius:14px;max-width:620px;margin:14px auto;box-shadow:0 1px 3px #0001}
h2{color:#1877f2}input{width:100%;box-sizing:border-box;padding:13px;margin:7px 0;border:1px solid #ddd;border-radius:9px;font-size:16px}
button{background:#1877f2;color:white;border:0;padding:11px 15px;border-radius:9px;font-weight:bold}
a{color:#1877f2;text-decoration:none;font-weight:bold}
.row{padding:12px 0;border-bottom:1px solid #eee}.muted{color:#65676b;font-size:13px}
.msg{background:#e7f3ff;border-radius:12px;padding:10px;margin:8px 0;overflow-wrap:anywhere}
</style></head><body>
<div class="box"><a href="/">← Home</a><h2>{{ title }}</h2>
{% if section == 'friends' %}
  <form method="POST" action="/friend-request">
    <input name="receiver" placeholder="Friend ka exact username" required>
    <button>Friend Request Bhejein</button>
  </form>
  <h3>Pending Requests</h3>
  {% for r in incoming %}
    <div class="row"><b>{{ r['sender'] }}</b>
    <form method="POST" action="/friend-accept" style="display:inline">
      <input type="hidden" name="request_id" value="{{ r['id'] }}">
      <button>Accept</button>
    </form></div>
  {% else %}<p class="muted">Koi nayi request nahi hai.</p>{% endfor %}
  <h3>Aapke Friends</h3>
  {% for f in friends %}<div class="row">👤 <b>{{ f }}</b> &nbsp; <a href="/messages?with={{ f|urlencode }}">Message</a></div>
  {% else %}<p class="muted">Abhi friends nahi hain. Username se request bhejein.</p>{% endfor %}
{% elif section == 'messages' %}
  <form method="GET" action="/messages"><input name="with" placeholder="Friend ka username" value="{{ selected or '' }}" required><button>Chat Kholein</button></form>
  {% if selected %}
    <h3>{{ selected }} ke saath chat</h3>
    {% for m in chat %}
      <div class="msg"><b>{{ m['sender'] }}:</b> {{ m['content'] }}<div class="muted">{{ m['created_at'] }}</div></div>
    {% else %}<p class="muted">Abhi koi message nahi.</p>{% endfor %}
    <form method="POST" action="/message-send">
      <input type="hidden" name="receiver" value="{{ selected }}">
      <input name="content" placeholder="Message likhein..." required>
      <button>Send</button>
    </form>
  {% endif %}
{% elif section == 'notifications' %}
  <h3>Friend Requests</h3>
  {% for r in incoming %}<div class="row">👥 {{ r['sender'] }} ne aapko request bheji hai.</div>
  {% else %}<p class="muted">Abhi koi notification nahi.</p>{% endfor %}
{% elif section == 'profile' %}
  <div style="display:flex;align-items:center;gap:15px;margin:18px 0">
    {% if profile.get('profile_photo') %}
      <img src="/uploads/{{ profile['profile_photo'] }}" alt="Profile photo" style="width:104px;height:104px;border-radius:50%;object-fit:cover;border:3px solid #1877f2">
    {% else %}
      <div style="width:104px;height:104px;border-radius:50%;background:#e7f3ff;color:#1877f2;display:grid;place-items:center;font-size:42px">👤</div>
    {% endif %}
    <div><h3 style="margin:0 0 7px">{{ user }}</h3><p class="muted" style="margin:0">Mera Social Profile</p></div>
  </div>
  {% if request.args.get("saved") == "1" %}<p style="color:green;font-weight:bold">Profile successfully save ho gaya!</p>{% endif %}
  {% if request.args.get("error") == "1" %}<p style="color:#b00020;font-weight:bold">Details save nahi hui. DOB aur Gender dobara check karein.</p>{% endif %}
  <form method="POST" action="/profile-update" enctype="multipart/form-data">
    <label><b>Profile Photo</b></label>
    <input type="file" name="profile_photo" accept="image/png,image/jpeg,image/gif,image/webp">
    <label><b>Date of Birth</b></label>
    <input type="date" name="date_of_birth" value="{{ profile.get('date_of_birth') or '' }}" required>
    <label><b>Gender</b></label>
    <select name="gender" required style="width:100%;box-sizing:border-box;padding:13px;margin:7px 0;border:1px solid #ddd;border-radius:9px;font-size:16px">
      <option value="" {% if not profile.get('gender') %}selected{% endif %}>Gender chunein</option>
      <option value="Male" {% if profile.get('gender') == 'Male' %}selected{% endif %}>Male</option>
      <option value="Female" {% if profile.get('gender') == 'Female' %}selected{% endif %}>Female</option>
    </select>
    <button type="submit">Save Profile</button>
  </form>
  {% if profile.get('date_of_birth') %}<p class="muted">Date of Birth: {{ profile['date_of_birth'] }}</p>{% endif %}
  {% if profile.get('gender') %}<p class="muted">Gender: {{ profile['gender'] }}</p>{% endif %}
  <a href="/logout">Logout</a>
{% elif section == 'search' %}
  <form action="/search" method="GET"><input name="q" value="{{ query }}" placeholder="Username search karein"><button>Search</button></form>
  {% for f in found %}<div class="row"><b>{{ f['username'] }}</b><form method="POST" action="/friend-request"><input type="hidden" name="receiver" value="{{ f['username'] }}"><button>＋ Add Friend</button></form></div>
  {% else %}<p class="muted">Koi user nahi mila.</p>{% endfor %}
{% elif section == 'videos' %}
  {% for v in videos %}<div class="row"><b>{{ v['username'] }}</b><video controls playsinline style="width:100%;max-height:420px" src="/uploads/{{ v['media'] }}"></video><p>{{ v['content'] }}</p></div>
  {% else %}<p class="muted">Abhi video post nahi hai. Home par video upload karein.</p>{% endfor %}
{% endif %}
</div></body></html>
"""

def require_login():
    return session.get("user")

@app.route("/feature/<name>")
def feature(name):
    user = require_login()
    if not user:
        return redirect("/login")
    allowed = {"friends":"Friends", "videos":"Videos", "notifications":"Notifications",
               "messages":"Messages", "profile":"Profile"}
    if name not in allowed:
        return redirect("/")
    incoming = []
    friends = []
    videos = []
    if name == "videos":
        with db() as con:
            videos = con.execute("SELECT username,content,media FROM posts WHERE media IS NOT NULL AND (lower(media) LIKE '%.mp4' OR lower(media) LIKE '%.webm' OR lower(media) LIKE '%.mov') ORDER BY id DESC").fetchall()
    if name in ("friends", "notifications"):
        with db() as con:
            incoming = con.execute(
                "SELECT id, sender FROM friend_requests WHERE receiver=? AND status='pending' ORDER BY id DESC",
                (user,)).fetchall()
    if name == "friends":
        with db() as con:
            rows = con.execute(
                """SELECT sender, receiver FROM friend_requests
                   WHERE status='accepted' AND (sender=? OR receiver=?)""",
                (user, user)).fetchall()
        friends = [r["receiver"] if r["sender"] == user else r["sender"] for r in rows]
    profile = {}
    if name == "profile":
        with db() as con:
            row = con.execute("SELECT profile_photo,date_of_birth,gender FROM users WHERE username=?", (user,)).fetchone()
            profile = dict(row) if row else {}
    return render_template_string(FEATURE_PAGE, title=allowed[name], section=name,
                                  incoming=incoming, friends=friends, user=user, profile=profile,
                                  selected=None, chat=[], videos=videos)


@app.route("/profile-update", methods=["POST"])
def profile_update():
    user = require_login()
    if not user:
        return redirect("/login")
    dob = request.form.get("date_of_birth", "").strip()
    gender = request.form.get("gender", "").strip()
    if not dob or gender not in ("Male", "Female"):
        return redirect("/feature/profile?error=1")
    photo_name = None
    uploaded = request.files.get("profile_photo")
    if uploaded and uploaded.filename:
        safe_name = secure_filename(uploaded.filename)
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if ext not in {"png", "jpg", "jpeg", "gif", "webp"}:
            return "Profile photo ke liye JPG, PNG, GIF ya WEBP file chunein.", 400
        photo_name = secure_filename(f"profile_{os.urandom(8).hex()}_{safe_name}")
        uploaded.save(os.path.join(UPLOAD_FOLDER, photo_name))
    try:
        con = db()
        if photo_name:
            result = con.execute("UPDATE users SET profile_photo=?,date_of_birth=?,gender=? WHERE username=?", (photo_name, dob, gender, user))
        else:
            result = con.execute("UPDATE users SET date_of_birth=?,gender=? WHERE username=?", (dob, gender, user))
        con.commit()
        updated = result.rowcount
        con.close()
        if updated != 1:
            return "Profile account nahi mila. Dobara login karein.", 400
    except Exception as exc:
        app.logger.exception("Profile update failed")
        return "Profile save nahi hua. Kripya dobara koshish karein.", 500
    return redirect("/feature/profile?saved=1")

@app.route("/friend-request", methods=["POST"])
def friend_request():
    user = require_login()
    if not user:
        return redirect("/login")
    receiver = request.form.get("receiver", "").strip()
    if receiver and receiver != user:
        with db() as con:
            exists = con.execute("SELECT 1 FROM users WHERE username=?", (receiver,)).fetchone()
            if exists:
                # If the other person already requested you, accept that request.
                reverse = con.execute(
                    "SELECT id FROM friend_requests WHERE sender=? AND receiver=? AND status='pending'",
                    (receiver, user)).fetchone()
                if reverse:
                    con.execute("UPDATE friend_requests SET status='accepted' WHERE id=?", (reverse["id"],))
                else:
                    con.execute(
                        "INSERT OR IGNORE INTO friend_requests(sender,receiver,status) VALUES(?,?,'pending')",
                        (user, receiver))
    return redirect("/feature/friends")

@app.route("/friend-accept", methods=["POST"])
def friend_accept():
    user = require_login()
    if not user:
        return redirect("/login")
    request_id = request.form.get("request_id", "")
    with db() as con:
        con.execute(
            "UPDATE friend_requests SET status='accepted' WHERE id=? AND receiver=? AND status='pending'",
            (request_id, user))
    return redirect("/feature/friends")

@app.route("/messages")
def messages():
    user = require_login()
    if not user:
        return redirect("/login")
    selected = request.args.get("with", "").strip()
    chat = []
    if selected:
        with db() as con:
            valid = con.execute("SELECT 1 FROM users WHERE username=?", (selected,)).fetchone()
            if valid:
                chat = con.execute(
                    """SELECT sender, receiver, content, created_at FROM messages
                       WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?)
                       ORDER BY id""", (user, selected, selected, user)).fetchall()
            else:
                selected = ""
    return render_template_string(FEATURE_PAGE, title="Messages", section="messages",
                                  incoming=[], friends=[], user=user, selected=selected, chat=chat, videos=[])

@app.route("/message-send", methods=["POST"])
def message_send():
    user = require_login()
    if not user:
        return redirect("/login")
    receiver = request.form.get("receiver", "").strip()
    content = request.form.get("content", "").strip()
    if receiver and content and receiver != user:
        with db() as con:
            exists = con.execute("SELECT 1 FROM users WHERE username=?", (receiver,)).fetchone()
            if exists:
                con.execute("INSERT INTO messages(sender,receiver,content) VALUES(?,?,?)",
                            (user, receiver, content))
    return redirect("/messages?with=" + receiver)

@app.route("/story", methods=["POST"])
def add_story():
    user = require_login()
    if not user:
        return redirect("/login")
    uploaded = request.files.get("story_media")
    if uploaded and uploaded.filename:
        safe_name = secure_filename(uploaded.filename)
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if ext not in ALLOWED_EXTENSIONS:
            return "JPG, PNG, GIF, WEBP, MP4, WEBM ya MOV file upload karein.", 400
        filename = secure_filename(f"story_{user}_{os.urandom(8).hex()}_{safe_name}")
        uploaded.save(os.path.join(UPLOAD_FOLDER, filename))
        with db() as con:
            con.execute("INSERT INTO stories(username,media) VALUES(?,?)", (user, filename))
    return redirect("/")

@app.route("/search")
def search_users():
    user = require_login()
    if not user:
        return redirect("/login")
    q = request.args.get("q", "").strip()
    with db() as con:
        found = con.execute("SELECT username FROM users WHERE username LIKE ? AND username<>? ORDER BY username LIMIT 30", (f"%{q}%", user)).fetchall() if q else []
    return render_template_string(FEATURE_PAGE, title="Search Friends", section="search", incoming=[], friends=[], user=user, selected=None, chat=[], videos=[], found=found, query=q)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
