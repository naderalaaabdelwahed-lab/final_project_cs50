import os
import csv
import io
from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session, Response
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required, usd
from datetime import datetime, timedelta

app = Flask(__name__)
app.jinja_env.filters["usd"] = usd

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///finance.db")

@app.context_processor
def inject_notifications():
    if session.get("user_id"):
        user_id = session["user_id"]
        notifs = db.execute("SELECT * FROM notifications WHERE user_id = ? AND is_read = 0", user_id)
        return dict(notif_count=len(notifs), notifications=notifs)
    return dict(notif_count=0, notifications=[])

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response

@app.route("/")
@login_required
def index():
    user_id = session["user_id"]

    # 1. الحسابات المالية (الحجز والمتاح)
    inc = db.execute("SELECT SUM(amount) as t FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? AND type = 'income'", user_id)[0]['t'] or 0
    exp = db.execute("SELECT SUM(amount) as t FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? AND type = 'expense'", user_id)[0]['t'] or 0
    actual_wallet = inc - exp
    reserved = db.execute("SELECT SUM(target_amount) as t FROM goals WHERE user_id = ? AND target_amount <= ?", user_id, actual_wallet)[0]['t'] or 0
    available = actual_wallet - reserved

    # 2. ميزة التوقعات (Forecast)
    last_week = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    week_exp = db.execute("SELECT SUM(amount) as t FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? AND type = 'expense' AND date >= ?", user_id, last_week)[0]['t'] or 0
    daily_avg = week_exp / 7
    days_left = round(available / daily_avg) if daily_avg > 0 and available > 0 else "∞"

    # 3. نظام الإشعارات الذكي
    alerts = db.execute("""
        SELECT categories.id as cat_id, categories.name, SUM(transactions.amount) as spent, budgets.limit_amount
        FROM transactions JOIN categories ON transactions.category_id = categories.id
        JOIN budgets ON budgets.category_id = categories.id
        WHERE transactions.user_id = ? AND budgets.user_id = ?
        GROUP BY categories.id HAVING spent > budgets.limit_amount
    """, user_id, user_id)
    for a in alerts:
        msg = f"⚠️ تجاوزت ميزانية {a['name']}"
        if not db.execute("SELECT id FROM notifications WHERE user_id=? AND message=? AND is_read=0", user_id, msg):
            db.execute("INSERT INTO notifications (user_id, message, type, related_id) VALUES (?, ?, 'budget', ?)", user_id, msg, a['cat_id'])

    achieved = db.execute("SELECT id, goal_name FROM goals WHERE user_id = ? AND target_amount <= ?", user_id, actual_wallet)
    for g in achieved:
        msg = f"🎉 مبروك! هدف {g['goal_name']} أصبح محجوزاً"
        if not db.execute("SELECT id FROM notifications WHERE user_id=? AND message=? AND is_read=0", user_id, msg):
            db.execute("INSERT INTO notifications (user_id, message, type, related_id) VALUES (?, ?, 'goal', ?)", user_id, msg, g['id'])

    chart = db.execute("SELECT name, SUM(amount) as total FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id=? AND type='expense' GROUP BY name", user_id)
    history = db.execute("SELECT amount, description, date, name FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id=? ORDER BY date DESC LIMIT 5", user_id)

    return render_template("index.html", wallet=actual_wallet, reserved=reserved, balance=available, days_left=days_left, chart_data=chart, history=history, daily_avg=round(daily_avg, 2), income=inc, expense=exp)

@app.route("/notification_detail/<int:notif_id>")
@login_required
def notification_detail(notif_id):
    user_id = session["user_id"]
    rows = db.execute("SELECT * FROM notifications WHERE id = ? AND user_id = ?", notif_id, user_id)
    if not rows: return redirect("/")
    notif = rows[0]
    db.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", notif_id)

    detail_data = {}
    if notif['type'] == 'goal':
        goal = db.execute("SELECT * FROM goals WHERE id = ?", notif['related_id'])[0]
        detail_data = {"title": f"تحليل هدف: {goal['goal_name']}", "target": goal['target_amount'], "current": goal['target_amount'], "source": "رصيد محجوز آلياً", "type": "goal"}
    elif notif['type'] == 'budget':
        cat_id = notif['related_id']
        category = db.execute("SELECT name FROM categories WHERE id = ?", cat_id)[0]
        spent = db.execute("SELECT SUM(amount) as t FROM transactions WHERE user_id=? AND category_id=?", user_id, cat_id)[0]['t'] or 0
        limit = db.execute("SELECT limit_amount FROM budgets WHERE user_id=? AND category_id=?", user_id, cat_id)[0]['limit_amount']
        top_exp = db.execute("SELECT description, amount FROM transactions WHERE user_id=? AND category_id=? ORDER BY amount DESC LIMIT 1", user_id, cat_id)
        detail_data = {"title": f"تحليل ميزانية: {category['name']}", "limit": limit, "spent": spent, "top_item": top_exp[0]['description'] if top_exp else "غير محدد", "top_val": top_exp[0]['amount'] if top_exp else 0, "type": "budget"}

    return render_template("details.html", data=detail_data)

@app.route("/export")
@login_required
def export():
    user_id = session["user_id"]
    rows = db.execute("SELECT date, name, description, amount FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? ORDER BY date DESC", user_id)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Category', 'Description', 'Amount'])
    for r in rows: writer.writerow([r['date'], r['name'], r['description'], r['amount']])
    output.seek(0)
    return Response(output, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=report.csv"})

@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        db.execute("INSERT INTO transactions (user_id, category_id, amount, description) VALUES (?, ?, ?, ?)", session["user_id"], request.form.get("category"), request.form.get("amount"), request.form.get("description"))
        return redirect("/")
    return render_template("add.html", categories=db.execute("SELECT * FROM categories"))

@app.route("/set_budget", methods=["GET", "POST"])
@login_required
def set_budget():
    if request.method == "POST":
        db.execute("INSERT INTO budgets (user_id, category_id, limit_amount) VALUES (?, ?, ?) ON CONFLICT(user_id, category_id) DO UPDATE SET limit_amount=excluded.limit_amount", session["user_id"], request.form.get("category"), request.form.get("amount"))
        return redirect("/")
    return render_template("set_budget.html", categories=db.execute("SELECT * FROM categories WHERE type='expense'"))

@app.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    user_id = session["user_id"]
    if request.method == "POST":
        db.execute("INSERT INTO goals (user_id, goal_name, target_amount) VALUES (?, ?, ?)", user_id, request.form.get("name"), request.form.get("target"))
        return redirect("/goals")
    inc = db.execute("SELECT SUM(amount) as t FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? AND type = 'income'", user_id)[0]['t'] or 0
    exp = db.execute("SELECT SUM(amount) as t FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? AND type = 'expense'", user_id)[0]['t'] or 0
    return render_template("goals.html", goals=db.execute("SELECT * FROM goals WHERE user_id=?", user_id), balance=(inc-exp))

@app.route("/history")
@login_required
def history():
    rows = db.execute("SELECT amount, description, date, name FROM transactions JOIN categories ON transactions.category_id = categories.id WHERE user_id = ? ORDER BY date DESC", session["user_id"])
    return render_template("history.html", history=rows)

@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "POST":
        rows = db.execute("SELECT * FROM users WHERE username = ?", request.form.get("username"))
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password")): return "Error", 403
        session["user_id"] = rows[0]["id"]
        return redirect("/")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", request.form.get("username"), generate_password_hash(request.form.get("password")))
        return redirect("/login")
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
