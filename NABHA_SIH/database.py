
import sqlite3
import os
import json
from flask import g
from config import DB_PATH, CONTENT_FILE

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        is_new = not os.path.exists(DB_PATH)
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
        if is_new:
            init_db(db)
        else:
            migrate_db(db)
    return db

def init_db(db):
    cur = db.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS sections(id INTEGER PRIMARY KEY, title TEXT, text TEXT, lang TEXT DEFAULT "english", media TEXT)')
    cur.execute('CREATE TABLE IF NOT EXISTS qa(id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT, answer TEXT, lang TEXT DEFAULT "english")')
    cur.execute('CREATE TABLE IF NOT EXISTS quizzes(id INTEGER PRIMARY KEY, question TEXT, opts TEXT, ans INTEGER, lang TEXT DEFAULT "english")')
    cur.execute('CREATE TABLE IF NOT EXISTS progress(id INTEGER PRIMARY KEY AUTOINCREMENT, quizId INTEGER, score INTEGER, ts TEXT, student TEXT)')
    cur.execute('''CREATE TABLE IF NOT EXISTS students(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT DEFAULT 'student')''')
    cur.execute('''CREATE TABLE IF NOT EXISTS peer_questions(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT,
                    asker TEXT,
                    timestamp TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS peer_answers(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER,
                    answer TEXT,
                    answerer TEXT,
                    timestamp TEXT,
                    FOREIGN KEY(question_id) REFERENCES peer_questions(id))''')
    db.commit()
    seed_db(db)

def migrate_db(db):
    """
    Create missing tables/columns if older DB exists.
    Adds 'students' table and 'student' column in progress if missing, also adds 'role' in students if missing.
    """
    cur = db.cursor()

    # Create all core tables if they don't exist (like init_db)
    cur.execute('CREATE TABLE IF NOT EXISTS sections(id INTEGER PRIMARY KEY, title TEXT, text TEXT, lang TEXT DEFAULT "english", media TEXT)')
    cur.execute('CREATE TABLE IF NOT EXISTS qa(id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT, answer TEXT, lang TEXT DEFAULT "english")')
    cur.execute('CREATE TABLE IF NOT EXISTS quizzes(id INTEGER PRIMARY KEY, question TEXT, opts TEXT, ans INTEGER, lang TEXT DEFAULT "english")')
    cur.execute('CREATE TABLE IF NOT EXISTS progress(id INTEGER PRIMARY KEY AUTOINCREMENT, quizId INTEGER, score INTEGER, ts TEXT, student TEXT)')
    cur.execute('''CREATE TABLE IF NOT EXISTS students(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT DEFAULT 'student')''')
    cur.execute('''CREATE TABLE IF NOT EXISTS peer_questions(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT,
                    asker TEXT,
                    timestamp TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS peer_answers(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER,
                    answer TEXT,
                    answerer TEXT,
                    timestamp TEXT,
                    FOREIGN KEY(question_id) REFERENCES peer_questions(id))''')

    # Add lang column if not exists (for multi-language support)
    try:
        cur.execute('ALTER TABLE sections ADD COLUMN lang TEXT DEFAULT "english"')
    except:
        pass
    try:
        cur.execute('ALTER TABLE sections ADD COLUMN media TEXT')
    except:
        pass
    try:
        cur.execute('ALTER TABLE qa ADD COLUMN lang TEXT DEFAULT "english"')
    except:
        pass
    try:
        cur.execute('ALTER TABLE quizzes ADD COLUMN lang TEXT DEFAULT "english"')
    except:
        pass

    # Update existing rows to have lang='english' if NULL
    cur.execute('UPDATE sections SET lang="english" WHERE lang IS NULL')
    cur.execute('UPDATE qa SET lang="english" WHERE lang IS NULL')
    cur.execute('UPDATE quizzes SET lang="english" WHERE lang IS NULL')

    db.commit()

    # add 'student' column to progress if missing
    try:
        cols = [r['name'] for r in cur.execute("PRAGMA table_info('progress')").fetchall()]
        if 'student' not in cols:
            cur.execute("ALTER TABLE progress ADD COLUMN student TEXT")
            db.commit()
    except Exception:
        pass

    # ensure role exists as column in students
    try:
        cols = [r['name'] for r in cur.execute("PRAGMA table_info('students')").fetchall()]
        if 'role' not in cols:
            cur.execute("ALTER TABLE students ADD COLUMN role TEXT DEFAULT 'student'")
            db.commit()
    except Exception:
        pass

    # if sections empty, seed from content.json
    try:
        cnt = cur.execute("SELECT COUNT(*) as c FROM sections").fetchone()['c']
        if cnt == 0:
            seed_db(db)
    except Exception:
        # If still error, force seed
        seed_db(db)

def seed_db(db, lang='english'):
    """
    Seed content from translations file based on language, and demo users if missing.
    """
    cur = db.cursor()
    try:
        with open(TRANSLATIONS_FILE, 'r', encoding='utf-8') as f:
            trans_data = json.load(f)
        data = trans_data.get(lang, {})
    except Exception:
        # Fallback to original content.json as English
        try:
            with open(CONTENT_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            data = {}

    # Define ID offsets for different languages to avoid conflicts
    offsets = {'english': 0, 'hindi': 100, 'punjabi': 200}
    offset = offsets.get(lang, 0)

    # seed sections if empty for this lang
    cur.execute("SELECT COUNT(*) as c FROM sections WHERE lang=?", (lang,))
    if cur.fetchone()['c'] == 0:
        if 'chapters' in data:
            for chapter in data['chapters']:
                for s in chapter.get('sections', []):
                    cur.execute('INSERT INTO sections(id, title, text, lang, media) VALUES (?, ?, ?, ?, ?)', (s['id'] + offset, s['title'], s['text'], lang, s.get('media', '')))
        elif 'sections' in data:  # fallback for old format
            for s in data.get('sections', []):
                cur.execute('INSERT INTO sections(id, title, text, lang, media) VALUES (?, ?, ?, ?, ?)', (s['id'] + offset, s['title'], s['text'], lang, s.get('media', '')))

    # seed qa if empty for this lang
    cur.execute("SELECT COUNT(*) as c FROM qa WHERE lang=?", (lang,))
    if cur.fetchone()['c'] == 0:
        if 'chapters' in data:
            for chapter in data['chapters']:
                for q in chapter.get('qa', []):
                    cur.execute('INSERT INTO qa(question, answer, lang) VALUES (?, ?, ?)', (q['q'], q['a'], lang))
        elif 'qa' in data:  # fallback
            for q in data.get('qa', []):
                cur.execute('INSERT INTO qa(question, answer, lang) VALUES (?, ?, ?)', (q['q'], q['a'], lang))

    # seed quizzes if empty for this lang
    cur.execute("SELECT COUNT(*) as c FROM quizzes WHERE lang=?", (lang,))
    if cur.fetchone()['c'] == 0:
        if 'chapters' in data:
            for chapter in data['chapters']:
                for qz in chapter.get('quizzes', []):
                    cur.execute('INSERT OR IGNORE INTO quizzes(id, question, opts, ans, lang) VALUES (?, ?, ?, ?, ?)',
                                (qz['id'] + offset, qz['q'], json.dumps(qz['opts']), qz['ans'], lang))
        elif 'quizzes' in data:  # fallback
            for qz in data.get('quizzes', []):
                cur.execute('INSERT OR IGNORE INTO quizzes(id, question, opts, ans, lang) VALUES (?, ?, ?, ?, ?)',
                            (qz['id'] + offset, qz['q'], json.dumps(qz['opts']), qz['ans'], lang))

    # seed demo users if none
    cur.execute("SELECT COUNT(*) as c FROM students")
    if cur.fetchone()['c'] == 0:
        try:
            cur.execute("INSERT OR IGNORE INTO students(username, password, role) VALUES (?, ?, ?)",
                        ('teacher', 'teachpass', 'teacher'))
            cur.execute("INSERT OR IGNORE INTO students(username, password, role) VALUES (?, ?, ?)",
                        ('student1', 'pass1', 'student'))
        except Exception:
            pass

    db.commit()

def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()
