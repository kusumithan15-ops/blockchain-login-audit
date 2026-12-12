from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from .db import get_conn

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    if "user" in session:
        return render_template("home.html", user=session["user"])
    return redirect(url_for("main.login"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        if len(username) < 3 or len(password) < 8:
            flash("Username needs 3+ characters and password 8+.")
            return render_template("register.html")
        try:
            with get_conn() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
        except sqlite3.IntegrityError:
            flash("Username already taken.")
            return render_template("register.html")
        flash("Registered. Please log in.")
        return redirect(url_for("main.login"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        with get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
        if row and check_password_hash(row["password_hash"], password):
            session["user"] = username
            return redirect(url_for("main.index"))
        flash("Invalid username or password.")
    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("main.login"))


from .verifier import verify_all


@bp.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("main.login"))
    try:
        results, summary = verify_all()
        error = None
    except Exception as e:
        results, summary, error = [], {}, str(e)
    return render_template("dashboard.html", user=session["user"],
                           results=results, summary=summary, error=error)
