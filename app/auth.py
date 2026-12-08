import datetime
from functools import wraps
import jwt
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app, g
from app.repositories import UserRepository

auth_bp = Blueprint('auth', __name__)


def generate_jwt_token(user) -> str:
    payload = {
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=12)
    }
    return jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')


def decode_jwt_token(token: str):
    try:
        return jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def jwt_required(f):
    """Декоратор защиты API: проверяет заголовок Authorization: Bearer <token>."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Требуется JWT токен в заголовке Authorization: Bearer <token>'}), 401

        token = auth_header.split(' ', 1)[1].strip()
        payload = decode_jwt_token(token)
        if not payload:
            return jsonify({'error': 'Недействительный или истекший JWT токен'}), 401

        g.current_user = payload
        return f(*args, **kwargs)
    return decorated_function


def login_required(f):
    """Для HTML-страниц (Dashboard / Admin)."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Требуется авторизация'}), 401
            flash('Пожалуйста, войдите в систему.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Поддержка как JWT (для API), так и сессии (для HTML)
            if hasattr(g, 'current_user'):
                user_role = g.current_user.get('role')
            elif 'user_id' in session:
                user_role = session.get('role')
            else:
                return jsonify({'error': 'Требуется авторизация'}), 401

            if user_role not in allowed_roles:
                if request.path.startswith('/api/'):
                    return jsonify({'error': 'Недостаточно прав доступа'}), 403
                return render_template('error.html', code=403, message='Доступ запрещен: недостаточно прав.'), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route('/api/auth/login', methods=['POST'])
def api_login():
    """Эндпоинт получения JWT-токена (для Fetch API, Postman и тестов)."""
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    user = UserRepository.get_by_username(username)
    if not user or not user.check_password(password):
        current_app.logger.warning(f"Failed API login attempt for user: {username}")
        return jsonify({'error': 'Неверный логин или пароль'}), 401

    token = generate_jwt_token(user)
    current_app.logger.info(f"User '{username}' logged in via API (JWT issued)")
    return jsonify({
        'access_token': token,
        'token_type': 'Bearer',
        'user': {'id': user.id, 'username': user.username, 'role': user.role}
    }), 200


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not email or not password:
            flash('Все поля обязательны для заполнения.', 'error')
            return render_template('register.html'), 400

        if UserRepository.get_by_username_or_email(username, email):
            flash('Пользователь с таким именем или email уже существует.', 'error')
            return render_template('register.html'), 400

        UserRepository.create(username=username, email=email, password=password, role='worker')
        current_app.logger.info(f"New user registered: {username}")
        flash('Регистрация прошла успешно. Теперь вы можете войти.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        user = UserRepository.get_by_username(username)
        if user is None or not user.check_password(password):
            current_app.logger.warning(f"Failed web login attempt: {username}")
            flash('Неверный логин или пароль.', 'error')
            return render_template('login.html'), 401

        token = generate_jwt_token(user)
        session.clear()
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role
        session['jwt_token'] = token

        current_app.logger.info(f"User '{username}' logged in via Web")
        return redirect(url_for('main.dashboard'))

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    username = session.get('username')
    session.clear()
    current_app.logger.info(f"User '{username}' logged out")
    flash('Вы вышли из системы.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/admin')
@login_required
@role_required('admin')
def admin_panel():
    users = UserRepository.get_all()
    return render_template('admin.html', users=users)


@auth_bp.route('/admin/set_role/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def set_role(user_id):
    new_role = request.form.get('role')
    user = UserRepository.update_role(user_id, new_role)
    if user:
        current_app.logger.info(f"Admin changed role for '{user.username}' to '{new_role}'")
        flash(f'Роль пользователя {user.username} изменена на {new_role}.', 'success')
    return redirect(url_for('auth.admin_panel'))

