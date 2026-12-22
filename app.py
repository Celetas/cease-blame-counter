import os
import sqlite3
import threading
from contextlib import contextmanager
from functools import wraps
from flask import (
    Flask, request, Response, redirect, url_for,
    session, render_template_string
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cease-blame-counter-secret-change-me-in-prod")

# Password for the dashboard / admin actions
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Flabbergastic42!")

DB_FILE = os.path.join(os.path.dirname(__file__), "counters.db")
lock = threading.Lock()

def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS global_counter (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            count INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.execute("INSERT OR IGNORE INTO global_counter (id, count) VALUES (1, 0)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS channel_messages (
            channel TEXT PRIMARY KEY,
            message_template TEXT NOT NULL
        )
    """)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.commit()
    conn.close()

init_db()

DEFAULT_MESSAGE = "Cease has been blamed {count} times, and every single one of them is valid."

def sanitize_channel(raw: str) -> str:
    if not raw:
        return "default"
    cleaned = "".join(c for c in raw.strip() if c.isalnum() or c in "-_.")[:64]
    return cleaned or "default"

@contextmanager
def db():
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_global_count(conn):
    row = conn.execute("SELECT count FROM global_counter WHERE id = 1").fetchone()
    return row["count"] if row else 0

def increment_global(conn):
    conn.execute("UPDATE global_counter SET count = count + 1 WHERE id = 1")
    return get_global_count(conn)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login", next=request.url))
        return f(*args, **kwargs)
    return decorated

# ---------- Public page ----------
PUBLIC_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Cease Blame Counter</title>
    <style>
        :root {
            --twitch: #9146ff;
            --bg: #0e0e10;
            --text: #efeff1;
            --muted: #adadb8;
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            background: radial-gradient(ellipse at center, #1a1a1d 0%, var(--bg) 70%);
            color: var(--text);
            font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
            text-align: center;
            padding: 2rem;
        }
        .card {
            max-width: 720px;
            padding: 3rem 2rem;
            border-radius: 16px;
            background: rgba(20, 20, 24, 0.85);
            border: 1px solid #2d2d32;
            box-shadow: 0 20px 60px rgba(0,0,0,0.5);
        }
        h1 {
            font-size: clamp(1.8rem, 5vw, 2.8rem);
            line-height: 1.25;
            margin: 0 0 1.5rem;
            font-weight: 700;
        }
        .count {
            font-size: clamp(4rem, 12vw, 8rem);
            font-weight: 800;
            color: var(--twitch);
            margin: 0.5rem 0;
            letter-spacing: -0.03em;
            text-shadow: 0 0 40px rgba(145, 70, 255, 0.4);
        }
        .subtitle {
            font-size: 1.1rem;
            color: var(--muted);
            margin-top: 1rem;
        }
        .valid {
            margin-top: 2rem;
            font-size: 1.25rem;
            font-weight: 600;
            color: #fff;
        }
        a.admin {
            display: inline-block;
            margin-top: 2.5rem;
            color: var(--muted);
            font-size: 0.85rem;
            text-decoration: none;
        }
        a.admin:hover { color: var(--twitch); }
        a.linktree {
            display: inline-block;
            margin-top: 1rem;
            color: var(--twitch);
            font-size: 1rem;
            text-decoration: none;
            font-weight: 600;
        }
        a.linktree:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="card">
        <h1>Cease has been blamed</h1>
        <div class="count">{{ count }}</div>
        <div class="subtitle">times</div>
        <div class="valid">and every single one of them is valid.</div>
        <a class="linktree" href="https://linktr.ee/sircease" target="_blank" rel="noopener">linktr.ee/sircease</a>
        <br>
        <a class="admin" href="/admin">admin</a>
    </div>
</body>
</html>
"""

@app.route("/")
def index():
    with db() as conn:
        count = get_global_count(conn)
    return render_template_string(PUBLIC_PAGE, count=count)

# ---------- Login ----------
LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Login — Cease Blame Counter</title>
    <style>
        body { font-family: system-ui, sans-serif; background: #0e0e10; color: #efeff1; display: flex; align-items: center; justify-content: center; min-height: 100vh; margin: 0; }
        form { background: #18181b; padding: 2rem; border-radius: 12px; border: 1px solid #2d2d32; width: 100%; max-width: 360px; }
        h2 { margin-top: 0; color: #9146ff; }
        input { width: 100%; padding: 10px; margin: 8px 0 16px; border-radius: 6px; border: 1px solid #3a3a40; background: #0e0e10; color: white; }
        button { width: 100%; padding: 10px; background: #9146ff; color: white; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; }
        .error { color: #ff6b6b; margin-bottom: 1rem; }
        a { color: #adadb8; font-size: 0.85rem; }
    </style>
</head>
<body>
    <form method="post">
        <h2>Admin Login</h2>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        <input type="password" name="password" placeholder="Password" required autofocus>
        <button type="submit">Log in</button>
        <p><a href="/">← back to counter</a></p>
    </form>
</body>
</html>
"""

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["logged_in"] = True
            next_url = request.args.get("next") or url_for("admin")
            return redirect(next_url)
        error = "Wrong password"
    return render_template_string(LOGIN_PAGE, error=error)

@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    return redirect(url_for("index"))

# ---------- Admin dashboard ----------
ADMIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Admin — Cease Blame Counter</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 960px; margin: 40px auto; padding: 20px; background: #0e0e10; color: #efeff1; }
        h1 { color: #9146ff; }
        .box { background: #18181b; padding: 16px; border-radius: 10px; margin: 16px 0; border: 1px solid #2d2d32; }
        .count { font-size: 2.5em; font-weight: 800; color: #9146ff; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #2d2d32; padding: 10px; text-align: left; vertical-align: top; }
        th { background: #1f1f23; }
        input, button { padding: 8px 12px; margin: 4px; border-radius: 6px; }
        input { background: #0e0e10; color: white; border: 1px solid #3a3a40; }
        button { background: #9146ff; color: white; border: none; cursor: pointer; font-weight: 600; }
        button.danger { background: #c23b3b; }
        a { color: #adadb8; }
        code { background: #2d2d32; padding: 2px 6px; border-radius: 4px; }
    </style>
</head>
<body>
    <h1>Admin Dashboard</h1>
    <p><a href="/">Public page</a> · <a href="/logout">Log out</a></p>

    <div class="box">
        <h3>Global Counter</h3>
        <div class="count">{{ global_count }}</div>
        <form action="/setcount" method="post">
            <input type="number" name="count" value="{{ global_count }}" min="0" required>
            <button type="submit">Set Counter</button>
        </form>
    </div>

    <div class="box">
        <h3>Channel Messages</h3>
        <table>
            <tr><th>Channel</th><th>Message Template</th><th>Actions</th></tr>
            {% for m in messages %}
            <tr>
                <td>{{ m.channel }}</td>
                <td><code>{{ m.message_template }}</code></td>
                <td>
                    <form action="/setmessage" method="post" style="display:inline">
                        <input type="hidden" name="channel" value="{{ m.channel }}">
                        <input type="text" name="message" value="{{ m.message_template }}" size="50">
                        <button type="submit">Save</button>
                    </form>
                    <form action="/deletemessage" method="post" style="display:inline" onsubmit="return confirm('Delete message for {{ m.channel }}?')">
                        <input type="hidden" name="channel" value="{{ m.channel }}">
                        <button type="submit" class="danger">Delete</button>
                    </form>
                </td>
            </tr>
            {% else %}
            <tr><td colspan="3">No custom messages yet</td></tr>
            {% endfor %}
        </table>

        <h4>Add / Update Channel Message</h4>
        <form action="/setmessage" method="post">
            <input type="text" name="channel" placeholder="channel name" required>
            <input type="text" name="message" placeholder="message template — use {count}" required size="60">
            <button type="submit">Save Message</button>
        </form>
        <p>Use <code>{count}</code> where you want the global number to appear.</p>
    </div>

    <div class="box">
        <h3>Bot Command Examples</h3>
        <p><strong>Nightbot:</strong></p>
        <code>!addcom !blame $(urlfetch https://YOUR-URL/count?channel=$(channel))</code>
        <p><strong>Streamlabs Chatbot ($readapi):</strong></p>
        <code>$readapi(https://YOUR-URL/count?channel=$mychannel)</code>
        <p><strong>Just the number:</strong></p>
        <code>$readapi(https://YOUR-URL/number)</code>
        <p><strong>JSON API:</strong></p>
        <code>https://YOUR-URL/api/count?channel=CHANNEL</code>
    </div>
</body>
</html>
"""

@app.route("/admin")
@login_required
def admin():
    with db() as conn:
        global_count = get_global_count(conn)
        messages = conn.execute(
            "SELECT channel, message_template FROM channel_messages ORDER BY channel"
        ).fetchall()
    return render_template_string(ADMIN_PAGE, global_count=global_count, messages=messages)

# ---------- Public count endpoint (for bots) ----------
@app.route("/count")
def count():
    channel = sanitize_channel(
        request.args.get("channel") or request.args.get("id") or "default"
    )
    override = request.args.get("message")

    with lock:
        with db() as conn:
            new_count = increment_global(conn)

            if override:
                template = override
            else:
                row = conn.execute(
                    "SELECT message_template FROM channel_messages WHERE channel = ?",
                    (channel,)
                ).fetchone()
                template = row["message_template"] if row else DEFAULT_MESSAGE

    if "{count}" not in template:
        template = template + " ({count})"

    response_text = template.replace("{count}", str(new_count))[:390]
    return Response(response_text, mimetype="text/plain; charset=utf-8")

# ---------- JSON / simple API endpoints ----------
@app.route("/api")
@app.route("/api/count")
def api_count():
    """JSON API for bots that can parse structured data.
    Also useful for debugging. Increments the global counter.
    """
    channel = sanitize_channel(
        request.args.get("channel") or request.args.get("id") or "default"
    )
    override = request.args.get("message")

    with lock:
        with db() as conn:
            new_count = increment_global(conn)

            if override:
                template = override
            else:
                row = conn.execute(
                    "SELECT message_template FROM channel_messages WHERE channel = ?",
                    (channel,)
                ).fetchone()
                template = row["message_template"] if row else DEFAULT_MESSAGE

    if "{count}" not in template:
        template = template + " ({count})"

    message = template.replace("{count}", str(new_count))[:390]

    return {
        "count": new_count,
        "message": message,
        "channel": channel,
        "template": template,
    }

@app.route("/api/number")
@app.route("/number")
def api_number():
    """Plain-text endpoint that returns only the new count number.
    Useful for Streamlabs $readapi or similar.
    """
    with lock:
        with db() as conn:
            new_count = increment_global(conn)
    return Response(str(new_count), mimetype="text/plain; charset=utf-8")

# ---------- Protected admin actions ----------
@app.route("/setmessage", methods=["POST"])
@login_required
def set_message():
    channel = sanitize_channel(request.form.get("channel", ""))
    message = request.form.get("message", "").strip()
    if not channel or not message:
        return Response("Missing channel or message", status=400, mimetype="text/plain")

    with lock:
        with db() as conn:
            conn.execute(
                """
                INSERT INTO channel_messages (channel, message_template)
                VALUES (?, ?)
                ON CONFLICT(channel) DO UPDATE SET message_template = excluded.message_template
                """,
                (channel, message)
            )
    return redirect(url_for("admin"))

@app.route("/deletemessage", methods=["POST"])
@login_required
def delete_message():
    channel = sanitize_channel(request.form.get("channel", ""))
    if channel:
        with lock:
            with db() as conn:
                conn.execute("DELETE FROM channel_messages WHERE channel = ?", (channel,))
    return redirect(url_for("admin"))

@app.route("/setcount", methods=["POST"])
@login_required
def set_count():
    try:
        new_count = int(request.form.get("count", 0))
        if new_count < 0:
            new_count = 0
    except (TypeError, ValueError):
        return Response("Invalid count", status=400, mimetype="text/plain")

    with lock:
        with db() as conn:
            conn.execute("UPDATE global_counter SET count = ? WHERE id = 1", (new_count,))
    return redirect(url_for("admin"))

@app.route("/view")
def view():
    with db() as conn:
        count = get_global_count(conn)
        messages = conn.execute(
            "SELECT channel, message_template FROM channel_messages ORDER BY channel"
        ).fetchall()
    lines = [f"Global count: {count}", "", "Channel messages:"]
    for m in messages:
        lines.append(f"  {m['channel']}: {m['message_template']}")
    if not messages:
        lines.append("  (none)")
    return Response("\n".join(lines), mimetype="text/plain")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
