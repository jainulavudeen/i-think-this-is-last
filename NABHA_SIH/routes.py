
import os
import json
from datetime import datetime
from flask import Blueprint, g, request, redirect, url_for, send_file, render_template, session, jsonify
from werkzeug.utils import secure_filename
from database import get_db
from auth import login_required, teacher_required, get_user_role
from search import build_index, retrieve_answer

routes = Blueprint('routes', __name__)

with open('ui_translations.json', 'r', encoding='utf-8') as f:
    ui_translations = json.load(f)

@routes.route('/register', methods=['GET', 'POST'])
def register():
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    error = None
    if request.method == 'POST':
        uname = (request.form.get('username') or '').strip()
        pwd = (request.form.get('password') or '').strip()
        if len(uname) < 2 or len(pwd) < 2:
            error = ui['error_username_password_min']
        else:
            db = get_db()
            cur = db.cursor()
            try:
                cur.execute("INSERT INTO students(username, password, role) VALUES (?, ?, ?)", (uname, pwd, 'student'))
                db.commit()
                return redirect(url_for('routes.login'))
            except Exception as e:
                error = ui['error_username_exists']
    return render_template('register.html', title=ui['register'], user=session.get('username'), role=get_user_role(session.get('username')), error=error, ui=ui)

@routes.route('/login', methods=['GET', 'POST'])
def login():
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    error = None
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = (request.form.get('password') or '').strip()
        if username == '' or password == '':
            error = ui['error_enter_username_password']
        else:
            db = get_db()
            cur = db.cursor()
            row = cur.execute("SELECT username FROM students WHERE username=? AND password=?", (username, password)).fetchone()
            if row:
                session['username'] = username
                session.setdefault('lang', 'english')
                build_index(session['lang'])  # rebuild index to ensure QA uses current DB
                return redirect(url_for('routes.index'))
            else:
                error = ui['error_invalid_credentials']
    return render_template('login.html', title=ui['login'], user=session.get('username'), role=get_user_role(session.get('username')), error=error, ui=ui)

@routes.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('routes.login'))


# Serve a list of available files
@routes.route("/api/metadata")
def metadata():
    files = []
    for fname in os.listdir("static/resources"):
        path = os.path.join("static/resources", fname)
        files.append({"filename": fname, "size": os.path.getsize(path)})
    return jsonify(files)

# Serve the actual file
@routes.route("/download/<filename>")
def download(filename):
    return send_from_directory("static/.resources", filename, as_attachment=True)

@routes.route('/')
@login_required
def index():
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    sections = cur.execute('SELECT id, title FROM sections WHERE lang=?', (lang,)).fetchall()
    # show quick summary of student's attempts
    user = session.get('username')
    cur.execute("SELECT COUNT(*) as c FROM progress WHERE student=?", (user,))
    taken = cur.fetchone()['c']
    return render_template('index.html', title="Nabha Offline Learning", user=user, role=get_user_role(user), sections=sections, taken=taken, ui=ui)

@routes.route('/section/<int:sid>')
@login_required
def section(sid):
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    r = cur.execute('SELECT title, text, media FROM sections WHERE id=? AND lang=?', (sid, lang)).fetchone()
    if not r:
        return render_template('index.html', title="Not found", user=session.get('username'), role=get_user_role(session.get('username')), sections=[], taken=0, error=ui['error_section_not_found'], ui=ui)
    return render_template('section.html', title=ui['section'] + ' ' + r['title'], user=session.get('username'), role=get_user_role(session.get('username')), section=r, ui=ui)

@routes.route('/ask', methods=['GET', 'POST'])
@login_required
def ask():
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    question = None
    answer = None
    if request.method == 'POST':
        q = (request.form.get('question') or '').strip()
        if q == '':
            return redirect(url_for('routes.ask'))
        question = q
        answer = retrieve_answer(q, lang)
    return render_template('ask.html', title=ui['ask_tutor'], user=session.get('username'), role=get_user_role(session.get('username')), question=question, answer=answer, ui=ui)

@routes.route('/quiz', methods=['GET', 'POST'])
@login_required
def quiz():
    db = get_db()
    cur = db.cursor()
    score = None
    total = None
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    if request.method == 'POST':
        total = 0
        correct = 0
        for row in cur.execute('SELECT id, ans FROM quizzes WHERE lang=?', (lang,)):
            qid = row['id']
            total += 1
            ans = int(row['ans'])
            user_choice = int(request.form.get(f'ans_{qid}', '0'))
            if user_choice == ans:
                correct += 1
        student = session.get('username')
        cur.execute('INSERT INTO progress(quizId, score, ts, student) VALUES (?, ?, ?, ?)', (1, correct, datetime.utcnow().isoformat(), student))
        db.commit()
        score = correct
        total = total

    if score is not None:
        return render_template('quiz.html', title=ui['quiz_result'], user=session.get('username'), role=get_user_role(session.get('username')), score=score, total=total, ui=ui)

    quizzes = [dict(row) for row in cur.execute('SELECT id, question, opts FROM quizzes WHERE lang=?', (lang,)).fetchall()]
    for q in quizzes:
        q['opts'] = json.loads(q['opts'])
    return render_template('quiz.html', title=ui['take_quiz'], user=session.get('username'), role=get_user_role(session.get('username')), quizzes=quizzes, score=None, ui=ui)

@routes.route('/export')
@login_required
def export_progress():
    db = get_db()
    cur = db.cursor()
    user = session.get('username')
    if get_user_role(user) == 'teacher':
        rows = [dict(r) for r in cur.execute('SELECT * FROM progress').fetchall()]
    else:
        rows = [dict(r) for r in cur.execute('SELECT * FROM progress WHERE student=?', (user,)).fetchall()]
    export = {'progress': rows}
    fname = f'progress_export_{user}.json'
    with open(fname, 'w', encoding='utf-8') as f:
        json.dump(export, f, ensure_ascii=False, indent=2)
    return send_file(fname, as_attachment=True)

@routes.route('/teacher_dashboard')
@login_required
@teacher_required
def teacher_dashboard():
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    rows = cur.execute("""
        SELECT student, COUNT(*) as attempts, AVG(score) as avg_score
        FROM progress
        WHERE student IS NOT NULL
        GROUP BY student
    """).fetchall()
    raw = cur.execute("SELECT id, quizId, score, ts, student FROM progress ORDER BY ts DESC LIMIT 50").fetchall()
    return render_template('teacher_dashboard.html', title=ui['teacher_dashboard_nav'], user=session.get('username'), role=get_user_role(session.get('username')), rows=rows, raw=raw, ui=ui)

@routes.route('/peer_ask', methods=['GET', 'POST'])
@login_required
def peer_ask():
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    if request.method == 'POST':
        q = (request.form.get('question') or '').strip()
        if q:
            db = get_db()
            cur = db.cursor()
            cur.execute("INSERT INTO peer_questions(question, asker, timestamp) VALUES (?, ?, ?)", (q, session['username'], datetime.utcnow().isoformat()))
            db.commit()
            return redirect(url_for('routes.peer_questions'))
    return render_template('peer_ask.html', title=ui['ask_peers'], user=session.get('username'), role=get_user_role(session.get('username')), ui=ui)

@routes.route('/peer_questions')
@login_required
def peer_questions():
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    questions = cur.execute("SELECT * FROM peer_questions ORDER BY timestamp DESC").fetchall()
    return render_template('peer_questions.html', title=ui['peer_qa'], user=session.get('username'), role=get_user_role(session.get('username')), questions=questions, ui=ui)

@routes.route('/peer_answer', methods=['POST'])
@login_required
def peer_answer():
    qid = request.form.get('question_id')
    answer = (request.form.get('answer') or '').strip()
    if qid and answer:
        db = get_db()
        cur = db.cursor()
        cur.execute("INSERT INTO peer_answers(question_id, answer, answerer, timestamp) VALUES (?, ?, ?, ?)", (qid, answer, session['username'], datetime.utcnow().isoformat()))
        db.commit()
        # Emit notification to asker
        from app import socketio
        asker = cur.execute("SELECT asker FROM peer_questions WHERE id=?", (qid,)).fetchone()['asker']
        socketio.emit('new_answer', {'question_id': qid, 'answerer': session['username']}, room=asker)
    return redirect(url_for('routes.peer_chat', qid=qid))

@routes.route('/peer_chat/<int:qid>')
@login_required
def peer_chat(qid):
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    ui = ui_translations.get(lang, ui_translations['english'])
    question = cur.execute("SELECT * FROM peer_questions WHERE id=?", (qid,)).fetchone()
    if not question:
        return redirect(url_for('routes.peer_questions'))
    answers = cur.execute("SELECT * FROM peer_answers WHERE question_id=? ORDER BY timestamp", (qid,)).fetchall()
    return render_template('peer_chat.html', title=ui['peer_chat'], user=session.get('username'), role=get_user_role(session.get('username')), question=question, answers=answers, ui=ui)

@routes.route('/upload_media', methods=['POST'])
@login_required
@teacher_required
def upload_media():
    sid = request.form.get('section_id')
    if not sid:
        return redirect(url_for('routes.teacher_dashboard'))
    files = request.files.getlist('media')
    if not files:
        return redirect(url_for('routes.teacher_dashboard'))
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    r = cur.execute('SELECT media FROM sections WHERE id=? AND lang=?', (int(sid), lang)).fetchone()
    if not r:
        return redirect(url_for('routes.teacher_dashboard'))
    existing_media = r['media'] or ''
    media_list = existing_media.split(',') if existing_media else []
    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            if filename and '.' in filename:
                ext = filename.rsplit('.', 1)[1].lower()
                if ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm', 'mkv']:
                    filepath = os.path.join('static/uploads', filename)
                    file.save(filepath)
                    media_list.append(filename)
    new_media = ','.join(media_list)
    cur.execute('UPDATE sections SET media=? WHERE id=? AND lang=?', (new_media, int(sid), lang))
    db.commit()
    return redirect(url_for('routes.teacher_dashboard'))

@routes.route('/add_section', methods=['POST'])
@login_required
@teacher_required
def add_section():
    title = (request.form.get('title') or '').strip()
    text = (request.form.get('text') or '').strip()
    if not title or not text:
        return redirect(url_for('routes.teacher_dashboard'))
    files = request.files.getlist('media')
    media_list = []
    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            if filename and '.' in filename:
                ext = filename.rsplit('.', 1)[1].lower()
                if ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm', 'mkv']:
                    filepath = os.path.join('static/uploads', filename)
                    file.save(filepath)
                    media_list.append(filename)
    media_str = ','.join(media_list)
    db = get_db()
    cur = db.cursor()
    lang = session.get('lang', 'english')
    # Find next id
    max_id = cur.execute('SELECT MAX(id) FROM sections WHERE lang=?', (lang,)).fetchone()[0] or 0
    new_id = max_id + 1
    cur.execute('INSERT INTO sections(id, title, text, lang, media) VALUES (?, ?, ?, ?, ?)', (new_id, title, text, lang, media_str))
    db.commit()
    return redirect(url_for('routes.teacher_dashboard'))

@routes.route('/add_qa', methods=['POST'])
@login_required
@teacher_required
def add_qa():
    q = (request.form.get('question') or '').strip()
    a = (request.form.get('answer') or '').strip()
    lang = session.get('lang', 'english')
    if q and a:
        db = get_db()
        cur = db.cursor()
        cur.execute("INSERT INTO qa(question, answer, lang) VALUES (?, ?, ?)", (q, a, lang))
        db.commit()
        from search import build_index
        build_index(lang)  # rebuild index to include new Q&A
    return redirect(url_for('routes.teacher_dashboard'))

@routes.route('/set_lang', methods=['POST'])
def set_lang():
    lang = request.form.get('lang', 'english')
    session['lang'] = lang
    # If DB is empty for this lang, seed it
    db = get_db()
    cur = db.cursor()
    cnt = cur.execute("SELECT COUNT(*) as c FROM sections WHERE lang=?", (lang,)).fetchone()['c']
    if cnt == 0:
        from database import seed_db
        seed_db(db, lang)
    from search import build_index
    build_index(lang)
    return redirect(request.referrer or url_for('routes.index'))
