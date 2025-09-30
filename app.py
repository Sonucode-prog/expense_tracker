from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__)

# -------------------------
# Database Initialization
# -------------------------
def init_db():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            amount REAL,
            category TEXT,
            date TEXT
        )
    """)
    conn.commit()
    conn.close()

# -------------------------
# Helper Functions
# -------------------------
def get_summary():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("SELECT title, amount, category, date FROM transactions")
    rows = cursor.fetchall()
    conn.close()

    income = sum(amount for _, amount, cat, _ in rows if cat == "Income")
    expense = sum(amount for _, amount, cat, _ in rows if cat != "Income")
    balance = income - expense
    return income, expense, balance, rows

def create_pie_chart(rows):
    categories = {}
    for _, amount, category, _ in rows:
        if category != "Income":
            categories[category] = categories.get(category, 0) + amount

    if not categories:
        return None

    plt.figure(figsize=(4,4))
    plt.pie(categories.values(), labels=categories.keys(), autopct="%1.1f%%")
    plt.title("Expenses by Category")

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    plt.close()
    return encoded

def create_line_chart(rows):
    rows = sorted(rows, key=lambda x: x[3])  # sort by date
    dates = [row[3] for row in rows]
    balances = []
    running_balance = 0
    for _, amount, cat, _ in rows:
        if cat == "Income":
            running_balance += amount
        else:
            running_balance -= amount
        balances.append(running_balance)

    if not dates:
        return None

    plt.figure(figsize=(6,3))
    plt.plot(dates, balances, marker="o")
    plt.xticks(rotation=45)
    plt.title("Balance Over Time")
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    plt.close()
    return encoded

# -------------------------
# Routes through the chrome
# -------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        title = request.form["title"]
        amount = float(request.form["amount"])
        category = request.form["category"]
        date = request.form["date"]

        conn = sqlite3.connect("expenses.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO transactions (title, amount, category, date) VALUES (?, ?, ?, ?)",
                       (title, amount, category, date))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))

    income, expense, balance, rows = get_summary()
    pie_chart = create_pie_chart(rows)
    line_chart = create_line_chart(rows)

    return render_template("index.html",
                           income=income,
                           expense=expense,
                           balance=balance,
                           transactions=rows,
                           pie_chart=pie_chart,
                           line_chart=line_chart)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
