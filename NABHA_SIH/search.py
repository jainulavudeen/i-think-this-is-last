
# Optional: Use scikit-learn TF-IDF for better retrieval; fallback to improved keyword matching
USE_TFIDF = False
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    import numpy as np
    USE_TFIDF = True
except Exception:
    print("scikit-learn not available — falling back to improved keyword matching.")

import re
from database import get_db

tfidf_vectorizer = None
corpus_texts = []
corpus_answers = []
tfidf_matrix = None

def preprocess_text(text):
    """Preprocess text: lowercase, remove punctuation, split into words."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)  # remove punctuation
    return set(text.split())  # return set for Jaccard

def jaccard_similarity(set1, set2):
    """Calculate Jaccard similarity: intersection / union."""
    if not set1 or not set2:
        return 0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0

def build_index(lang='english'):
    global tfidf_vectorizer, corpus_texts, corpus_answers, tfidf_matrix
    db = get_db()
    cur = db.cursor()
    corpus_texts = []
    corpus_answers = []

    for r in cur.execute('SELECT question, answer FROM qa WHERE lang=?', (lang,)).fetchall():
        corpus_texts.append(r['question'] or '')
        corpus_answers.append(r['answer'] or '')

    for r in cur.execute('SELECT title, text FROM sections WHERE lang=?', (lang,)).fetchall():
        corpus_texts.append((r['title'] or '') + ' ' + (r['text'] or ''))
        corpus_answers.append(r['text'] or '')

    if USE_TFIDF and len(corpus_texts) > 0:
        tfidf_vectorizer = TfidfVectorizer().fit(corpus_texts)
        tfidf_matrix = tfidf_vectorizer.transform(corpus_texts)
    else:
        tfidf_vectorizer = None
        tfidf_matrix = None

def improved_keyword_match(question, lang='english'):
    db = get_db()
    cur = db.cursor()
    q_words = preprocess_text(question or '')
    best = None
    best_score = 0
    for r in cur.execute('SELECT question, answer FROM qa WHERE lang=?', (lang,)):
        qs_words = preprocess_text(r['question'] or '')
        score = jaccard_similarity(q_words, qs_words)
        if score > best_score:
            best_score = score
            best = r['answer']
    if best_score == 0:
        for r in cur.execute('SELECT title, text FROM sections WHERE lang=?', (lang,)):
            txt_words = preprocess_text((r['title'] or '') + ' ' + (r['text'] or ''))
            score = jaccard_similarity(q_words, txt_words)
            if score > best_score:
                best_score = score
                best = r['text']
    if best is None or best_score < 0.1:  # threshold for relevance
        return "Sorry, I couldn't find an answer in the content. Try rephrasing your question."
    return best

def retrieve_answer(question, lang='english'):
    if USE_TFIDF and tfidf_vectorizer is not None:
        q_vec = tfidf_vectorizer.transform([question])
        sims = cosine_similarity(q_vec, tfidf_matrix).flatten()
        idx = int(sims.argmax())
        score = float(sims[idx])
        if score < 0.1:
            return improved_keyword_match(question, lang)
        return corpus_answers[idx]
    else:
        return improved_keyword_match(question, lang)
