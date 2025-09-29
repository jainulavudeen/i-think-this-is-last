from flask import Flask
from config import SECRET_KEY
from database import get_db, close_connection
from search import build_index
from routes import routes
from flask_socketio import SocketIO

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB limit

app.register_blueprint(routes)

socketio = SocketIO(app, cors_allowed_origins="*")

@app.teardown_appcontext
def teardown_db(exception):
    close_connection(exception)

with app.app_context():
    get_db()
    build_index('english')

if __name__ == '__main__':
    print("Starting app. Open http://127.0.0.1:5000 in your browser.")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
