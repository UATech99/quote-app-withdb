import os
import random
import time

import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "quotesdb")
DB_USER = os.environ.get("DB_USER", "quoteuser")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "quotepass")

SEED_QUOTES = [
    ("The only way to do great work is to love what you do.", "Steve Jobs"),
    ("Life is what happens when you're busy making other plans.", "John Lennon"),
    ("In the middle of difficulty lies opportunity.", "Albert Einstein"),
    ("It always seems impossible until it's done.", "Nelson Mandela"),
    ("Simplicity is the ultimate sophistication.", "Leonardo da Vinci"),
    ("The journey of a thousand miles begins with a single step.", "Lao Tzu"),
    ("What we think, we become.", "Buddha"),
    ("Do or do not. There is no try.", "Yoda"),
]


def get_connection(retries=10, delay=2):
    """Connect to the database tier, retrying while Postgres warms up."""
    last_error = None
    for _ in range(retries):
        try:
            return psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
            )
        except psycopg2.OperationalError as exc:
            last_error = exc
            time.sleep(delay)
    raise last_error


def init_db():
    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS quotes (
                    id SERIAL PRIMARY KEY,
                    text TEXT NOT NULL,
                    author TEXT NOT NULL DEFAULT 'Unknown',
                    created_at TIMESTAMP DEFAULT NOW()
                );
                """
            )
            cur.execute("SELECT COUNT(*) FROM quotes;")
            count = cur.fetchone()[0]
            if count == 0:
                cur.executemany(
                    "INSERT INTO quotes (text, author) VALUES (%s, %s);",
                    SEED_QUOTES,
                )
    finally:
        conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify(status="ok")


@app.route("/api/quotes", methods=["GET"])
def list_quotes():
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id, text, author FROM quotes ORDER BY id;")
            quotes = cur.fetchall()
        return jsonify(quotes)
    finally:
        conn.close()


@app.route("/api/quotes", methods=["POST"])
def add_quote():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    author = (data.get("author") or "Unknown").strip()

    if not text:
        return jsonify(error="Quote text is required"), 400

    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO quotes (text, author) VALUES (%s, %s) RETURNING id;",
                (text, author),
            )
            new_id = cur.fetchone()[0]
        return jsonify(id=new_id, text=text, author=author), 201
    finally:
        conn.close()


@app.route("/api/quote/random", methods=["GET"])
def random_quote():
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id, text, author FROM quotes;")
            rows = cur.fetchall()
        if not rows:
            return jsonify(error="No quotes available"), 404
        return jsonify(random.choice(rows))
    finally:
        conn.close()


# Initialize the schema/seed data as soon as the app module loads,
# so it happens whether run via `python app.py` or via gunicorn.
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
