import os
import sys
import webbrowser
import threading
from app import create_app, db

app = create_app()


def open_browser():
    webbrowser.open_new("http://" + "127.0.0.1:5000/")


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    # Открываем браузер только в основном процессе
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        threading.Timer(1.2, open_browser).start()

    is_frozen = getattr(sys, 'frozen', False)
    app.run(host='127.0.0.1', port=5000, debug=not is_frozen)

