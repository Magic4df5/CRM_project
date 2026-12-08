from flask import Blueprint, render_template, session
from app.auth import login_required

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return render_template('index.html')


@main_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', jwt_token=session.get('jwt_token', ''))


@main_bp.route('/api-explorer')
@login_required
def api_explorer():
    return render_template('api_explorer.html')
