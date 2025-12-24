from flask import Flask, render_template, request, redirect, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import database

app = Flask(__name__)
app.secret_key = "super-secret-key"

database.init_db()
DB_FILE = "expenses.db"


def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username=?",
            (request.form["username"],),
        ).fetchone()

        if user and check_password_hash(user["password"], request.form["password"]):
            session["user_id"] = user["id"]
            return redirect("/dashboard")

    return render_template("login.html")


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (
                    request.form["username"],
                    generate_password_hash(request.form["password"]),
                ),
            )
            db.commit()
            return redirect("/")
        except:
            pass

    return render_template("register.html")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    uid = session["user_id"]
    db = get_db()

    if request.method == "POST":
        db.execute(
            "INSERT INTO expenses (user_id, date, category, amount) VALUES (?, ?, ?, ?)",
            (
                uid,
                request.form["date"],
                request.form["category"],
                float(request.form["amount"]),
            ),
        )
        db.commit()

    expenses = db.execute(
        "SELECT * FROM expenses WHERE user_id=? ORDER BY date DESC",
        (uid,),
    ).fetchall()

    total = (
        db.execute(
            "SELECT SUM(amount) FROM expenses WHERE user_id=?", (uid,)
        ).fetchone()[0]
        or 0
    )

    budget_row = db.execute(
        "SELECT monthly_limit FROM budget WHERE user_id=?", (uid,)
    ).fetchone()

    budget = budget_row["monthly_limit"] if budget_row else 0
    remaining = budget - total if budget else None

    return render_template(
        "dashboard.html",
        expenses=expenses,
        total=total,
        budget=budget,
        remaining=remaining,
    )


# ---------------- SET BUDGET ----------------
@app.route("/set-budget", methods=["POST"])
def set_budget():
    if "user_id" not in session:
        return redirect("/")

    db = get_db()
    db.execute(
        """
        INSERT INTO budget (user_id, monthly_limit)
        VALUES (?, ?)
        ON CONFLICT(user_id)
        DO UPDATE SET monthly_limit=excluded.monthly_limit
        """,
        (session["user_id"], float(request.form["budget"])),
    )
    db.commit()
    return redirect("/dashboard")


# ---------------- DELETE EXPENSE ----------------
@app.route("/delete/<int:id>")
def delete_expense(id):
    if "user_id" not in session:
        return redirect("/")

    db = get_db()
    db.execute(
        "DELETE FROM expenses WHERE id=? AND user_id=?",
        (id, session["user_id"]),
    )
    db.commit()
    return redirect("/dashboard")


# ---------------- EDIT EXPENSE ----------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_expense(id):
    if "user_id" not in session:
        return redirect("/")

    db = get_db()

    if request.method == "POST":
        db.execute(
            """
            UPDATE expenses
            SET date=?, category=?, amount=?
            WHERE id=? AND user_id=?
            """,
            (
                request.form["date"],
                request.form["category"],
                float(request.form["amount"]),
                id,
                session["user_id"],
            ),
        )
        db.commit()
        return redirect("/dashboard")

    expense = db.execute(
        "SELECT * FROM expenses WHERE id=? AND user_id=?",
        (id, session["user_id"]),
    ).fetchone()

    return render_template("edit.html", expense=expense)


# ---------------- API ----------------
@app.route("/api/summary")
def api_summary():
    if "user_id" not in session:
        return jsonify({"error": "unauthorized"}), 401

    db = get_db()
    data = db.execute(
        """
        SELECT category, SUM(amount) as total
        FROM expenses
        WHERE user_id=?
        GROUP BY category
        """,
        (session["user_id"],),
    ).fetchall()

    return jsonify([dict(row) for row in data])


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
