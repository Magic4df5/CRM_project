from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException
from config import Config

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    from app import models
    from app.routes import main_bp
    from app.auth import auth_bp
    from app.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        if request.path.startswith('/api/'):
            return jsonify({
                'error': e.description,
                'status_code': e.code
            }), e.code
        return e

    @app.errorhandler(Exception)
    def handle_unexpected_exception(e):
        if request.path.startswith('/api/'):
            return jsonify({
                'error': 'Внутренняя ошибка сервера',
                'details': str(e),
                'status_code': 500
            }), 500
        raise e

    return app