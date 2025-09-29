
from functools import wraps
from flask import g, request, redirect, url_for, send_file, render_template, session, flash
from database import get_db

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('routes.login'))
        return f(*args, **kwargs)
    return decorated

def get_user_role(username):
    if not username:
        return None
    db = get_db()
    cur = db.cursor()
    r = cur.execute("SELECT role FROM students WHERE username=?", (username,)).fetchone()
    return (r['role'] if r else None)

def teacher_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        username = session.get('username')
        role = get_user_role(username)
        if role != 'teacher':
            content_html = "<p style='color:red'>Access denied. Teacher role required.</p><p><a href='/'>Go Home</a></p>"
            return render_template("layout.html", title="Access Denied", content=content_html, user=username, role=role)
        return f(*args, **kwargs)
    return decorated
