from flask import Blueprint, render_template, session
from app.auth import login_required
from app.models import Task

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return render_template('index.html')


@main_bp.route('/dashboard')
@login_required
def dashboard():
    user_id = session.get('user_id')
    role = session.get('role')

    if role == 'worker':
        tasks = Task.query.filter_by(assignee_id=user_id).all()
    else:
        tasks = Task.query.all()

    return render_template('dashboard.html', tasks=tasks)


@main_bp.route('/api-explorer')
@login_required
def api_explorer():
    return render_template('api_explorer.html')
