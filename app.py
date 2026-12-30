import os, secrets
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from getpass import getpass
import mysql.connector
from functools import wraps
from flask import Flask, g, jsonify, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
DB = dict(host=os.environ.get("DB_HOST", "127.0.0.1"), port=int(os.environ.get("DB_PORT", "3306")),
          user=os.environ.get("DB_USER", "root"), database="dance_db",
          password=os.environ.get("DB_PASSWORD") or getpass("MySQL password: "))

# Whitelist of editable tables and columns
TABLES = {
    "event": "event_name event_date venue max_participants coordinator_id category_id",
    "dance_category": "category_name description",
    "coordinator": "name email phone department",
    "judge": "judge_name email phone specialization",
    "participant": "name age gender email phone city",
    "registration": "participant_id event_id registration_date registration_status",
    "results": "registration_id judge_id score remarks",
}

def db():
    if "db" not in g:
        g.db = mysql.connector.connect(**DB)
    return g.db

@app.teardown_appcontext
def close(_):
    if "db" in g:
        g.db.close()

def rows(sql, args=()):
    cur = db().cursor(dictionary=True)
    cur.execute(sql, args)
    plain = lambda v: v.isoformat() if isinstance(v, date) else float(v) if isinstance(v, Decimal) else v
    return [{k: plain(v) for k, v in r.items()} for r in cur.fetchall()]

@contextmanager
def transaction():
    con = db()
    cur = con.cursor()
    try:
        yield cur
        con.commit()
    except Exception:
        con.rollback()
        raise

def fail(message, code=400):
    return jsonify(error=message), code

def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}

@app.before_request
def json_only():  # blocks cross-site form posts
    if request.method in ("POST", "PUT", "DELETE") and not request.is_json:
        return fail("Send JSON", 415)

@app.errorhandler(mysql.connector.Error)
def db_error(e):
    if e.errno == 1062:
        return fail("That record already exists")
    if e.errno in (1451, 1452):
        return fail("Linked records are missing, or other records still use this one")
    return fail(e.msg)

def admin(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not session.get("admin"):
            return fail("Please log in", 401)
        return view(*a, **kw)
    return wrapped

@app.get("/")
def home():
    return app.send_static_file("index.html")

@app.get("/api/events")
def events():
    return jsonify(rows("""SELECT e.event_id, e.event_name, e.event_date, e.venue, c.category_name,
        e.max_participants - (SELECT COUNT(*) FROM registration r WHERE r.event_id=e.event_id
          AND r.registration_status!='Cancelled') AS seats_left
        FROM event e JOIN dance_category c USING(category_id) ORDER BY e.event_date"""))

@app.get("/api/leaderboard")
def leaderboard():
    return jsonify(rows("SELECT * FROM leaderboard ORDER BY event_name, position"))

@app.post("/api/register")
def register():
    d = {k: str(v).strip() for k, v in body().items()}
    if not all(d.get(k) for k in ("event_id", "name", "email", "age")):
        return fail("Name, email, age and event are required")
    if not d["age"].isdigit():
        return fail("Age must be a whole number")
    email = d["email"].lower()
    with transaction() as con:
        con.execute("INSERT INTO participant(name,age,gender,email,phone,city) VALUES(%s,%s,%s,%s,%s,%s) "
                    "ON DUPLICATE KEY UPDATE participant_id=participant_id",
                    (d["name"], d["age"], d.get("gender"), email, d.get("phone"), d.get("city")))
        con.execute("SELECT participant_id FROM participant WHERE email=%s", (email,))
        pid = con.fetchone()[0]
        con.execute("INSERT INTO registration(participant_id,event_id) VALUES(%s,%s)", (pid, d["event_id"]))
    return jsonify(ok=True)

@app.post("/api/login")
def login():
    if not secrets.compare_digest(str(body().get("password", "")).encode(), PASSWORD.encode()):
        return fail("Wrong password", 401)
    session["admin"] = True
    return jsonify(ok=True)

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)

@app.route("/api/admin/<table>", methods=["GET", "POST"])
@app.route("/api/admin/<table>/<int:key>", methods=["PUT", "DELETE"])
@admin
def manage(table, key=None):
    if table not in TABLES:
        return fail("Unknown table", 404)
    cols = TABLES[table].split()
    pk = ("category" if table == "dance_category" else "result" if table == "results" else table) + "_id"
    if request.method == "GET":
        return jsonify(columns=cols, key=pk, rows=rows(f"SELECT * FROM {table}"))
    with transaction() as con:
        if request.method == "DELETE":
            con.execute(f"DELETE FROM {table} WHERE {pk}=%s", (key,))
        else:
            data = {c: v for c, v in body().items() if c in cols and v != ""}
            if request.method == "POST":
                if not data:
                    return fail("Fill in the fields")
                con.execute(f"INSERT INTO {table}({','.join(data)}) VALUES({','.join(['%s'] * len(data))})", list(data.values()))
            else:
                data = {c: body().get(c) or None for c in cols if c in body()}
                if not data:
                    return fail("Nothing to change")
                con.execute(f"UPDATE {table} SET {','.join(c + '=%s' for c in data)} WHERE {pk}=%s", [*data.values(), key])
    return jsonify(ok=True)

if __name__ == "__main__":
    mysql.connector.connect(**DB).close()  # stop early if the login is wrong
    app.run(port=5000)
