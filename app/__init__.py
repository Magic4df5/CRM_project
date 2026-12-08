import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException
from config import Config, BASE_DIR, RESOURCE_DIR

db = SQLAlchemy()


def setup_logging(app):
    log_path = os.path.join(BASE_DIR, 'app.log')
    file_handler = RotatingFileHandler(log_path, maxBytes=1024 * 1024, backupCount=3, encoding='utf-8')
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s in %(module)s: %(message)s')
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('CRM Application initialized')


def create_app(config_class=Config):
    template_folder = os.path.join(RESOURCE_DIR, 'app', 'templates')
    static_folder = os.path.join(RESOURCE_DIR, 'app', 'static')

    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
    app.config.from_object(config_class)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    db.init_app(app)
    setup_logging(app)

    from app import models
    from app.routes import main_bp
    from app.auth import auth_bp
    from app.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        app.logger.warning(f'HTTP {e.code} on {request.path}: {e.description}')
        if request.path.startswith('/api/'):
            return jsonify({'error': e.description, 'status_code': e.code}), e.code
        return e

    @app.errorhandler(Exception)
    def handle_unexpected_exception(e):
        app.logger.error(f'Unhandled Exception on {request.path}: {str(e)}', exc_info=True)
        if request.path.startswith('/api/'):
            return jsonify({
                'error': 'Внутренняя ошибка сервера',
                'details': str(e),
                'status_code': 500
            }), 500
        raise e

    return app
