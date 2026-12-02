import os
from functools import wraps
from datetime import datetime

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "development-only-change-me")

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


def get_db():
    """Open a PostgreSQL connection using DATABASE_URL or individual settings."""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        # Render PostgreSQL URLs may use postgres://; psycopg2 accepts postgresql://.
        database_url = database_url.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(database_url, cursor_factory=RealDictCursor)
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "university"),
        user=os.getenv("POSTGRES_USER", "university_user"),
        password=os.getenv("POSTGRES_PASSWORD", "university_password"),
        cursor_factory=RealDictCursor,
    )


def init_db():
    """Create required tables and insert fictional sample data once."""
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS departments (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(120) NOT NULL UNIQUE,
                        description TEXT NOT NULL
                    )
                """)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS announcements (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(200) NOT NULL,
                        category VARCHAR(40) NOT NULL DEFAULT 'General',
                        content TEXT NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                # Keep older project databases compatible if the category column is absent.
                cur.execute("ALTER TABLE announcements ADD COLUMN IF NOT EXISTS category VARCHAR(40) NOT NULL DEFAULT 'General'")
                cur.execute("SELECT COUNT(*) AS total FROM departments")
                if cur.fetchone()["total"] == 0:
                    cur.executemany(
                        "INSERT INTO departments (name, description) VALUES (%s, %s)",
                        [
                            ("Computer Science", "Software engineering, artificial intelligence, databases and computer systems."),
                            ("Mathematics", "Applied and fundamental mathematics, statistics and probability."),
                            ("Electronics", "Electronics, embedded systems and automation."),
                            ("Chemistry", "Chemical sciences, laboratory studies and scientific research."),
                        ],
                    )
    finally:
        conn.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            flash("Please log in to access administration.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
@app.route("/index")
def home():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM announcements ORDER BY created_at DESC, id_announcement DESC LIMIT 3")
            announcements = cur.fetchall()
    finally:
        conn.close()
    return render_template("index.html", announcements=announcements)


@app.route("/departments")
def departments():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM departments ORDER BY name")
            rows = cur.fetchall()
    finally:
        conn.close()
    return render_template("departments.html", departments=rows)


@app.route("/announcements")
def announcements():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM announcements ORDER BY created_at DESC, id_announcement DESC")
            rows = cur.fetchall()
    finally:
        conn.close()
    return render_template("announcements.html", announcements=rows)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["admin"] = True
            flash("Welcome, Administrator!", "success")
            return redirect(url_for("admin"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/admin")
@login_required
def admin():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM announcements ORDER BY created_at DESC, id DESC")
            rows = cur.fetchall()
    finally:
        conn.close()
    return render_template("admin.html", announcements=rows)


@app.route("/add_announcement", methods=["POST"])
@login_required
def add_announcement():
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    category = request.form.get("category", "General").strip()
    if not title or not content:
        flash("Title and content are required.", "danger")
        return redirect(url_for("admin"))
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO announcements (title, category, content) VALUES (%s, %s, %s)",
                    (title, category or "General", content),
                )
    finally:
        conn.close()
    flash("Announcement added successfully!", "success")
    return redirect(url_for("admin"))


@app.route("/edit_announcement/<int:announcement_id>", methods=["POST"])
@login_required
def edit_announcement(announcement_id):
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    category = request.form.get("category", "General").strip()
    if not title or not content:
        flash("Title and content are required.", "danger")
        return redirect(url_for("admin"))
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE announcements SET title=%s, category=%s, content=%s WHERE id=%s",
                    (title, category or "General", content, announcement_id),
                )
                if cur.rowcount == 0:
                    flash("Announcement not found.", "warning")
                else:
                    flash("Announcement updated successfully!", "success")
    finally:
        conn.close()
    return redirect(url_for("admin"))


@app.route("/delete_announcement/<int:announcement_id>", methods=["POST"])
@login_required
def delete_announcement(announcement_id):
    conn = get_db()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM announcements WHERE id=%s", (announcement_id,))
    finally:
        conn.close()
    flash("Announcement deleted successfully!", "success")
    return redirect(url_for("admin"))


@app.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("home"))


@app.get("/health")
def health():
    try:
        conn = get_db()
        conn.close()
        return {"status": "ok", "database": "connected"}, 200
    except Exception:
        return {"status": "error", "database": "unavailable"}, 503


# Create tables when the web service starts (also works with Gunicorn).
try:
    init_db()
except Exception as exc:
    # Allow import during build; the service will report an error until DB is ready.
    print(f"Database initialization will be retried when the database is available: {exc}")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
