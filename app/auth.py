from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Требуется авторизация'}), 401
            flash('Пожалуйста, войдите в систему для доступа к этой странице.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                if request.path.startswith('/api/'):
                    return jsonify({'error': 'Требуется авторизация'}), 401
                return redirect(url_for('auth.login'))

            user_role = session.get('role')
            if user_role not in allowed_roles:
                if request.path.startswith('/api/'):
                    return jsonify({'error': 'Недостаточно прав доступа'}), 403
                return render_template('error.html', code=403, message='Доступ запрещен: недостаточно прав для просмотра раздела.'), 403

            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not email or not password:
            flash('Все поля обязательны для заполнения.', 'error')
            return render_template('register.html'), 400

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash('Пользователь с таким именем или email уже существует.', 'error')
            return render_template('register.html'), 400

        # По умолчанию регистрируется исполнитель (worker)
        new_user = User(username=username, email=email, role='worker')
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Регистрация прошла успешно. Теперь вы можете войти.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Введите логин и пароль.', 'error')
            return render_template('login.html'), 401

        user = User.query.filter_by(username=username).first()

        if user is None or not user.check_password(password):
            flash('Неверный логин или пароль.', 'error')
            return render_template('login.html'), 401

        # Записываем данные в серверную сессию (Flask отправит подписанный Cookie)
        session.clear()
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role

        return redirect(url_for('main.dashboard'))

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/admin')
@login_required
@role_required('admin')
def admin_panel():
    users = User.query.all()
    return render_template('admin.html', users=users)


@auth_bp.route('/admin/set_role/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def set_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    if new_role in ['admin', 'manager', 'worker']:
        user.role = new_role
        db.session.commit()
        flash(f'Роль пользователя {user.username} изменена на {new_role}.', 'success')
    return redirect(url_for('auth.admin_panel'))
