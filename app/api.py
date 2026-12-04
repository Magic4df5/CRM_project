from flask import Blueprint, request, jsonify, session
from app import db
from app.models import Task, Project, User
from app.auth import login_required, role_required

api_bp = Blueprint('api', __name__, url_prefix='/api')


def serialize_project(project):
    return {
        'id': project.id,
        'title': project.title,
        'description': project.description,
        'manager_id': project.manager_id,
        'manager_name': project.manager.username if project.manager else None,
        'created_at': project.created_at.isoformat() if project.created_at else None,
        'tasks_count': len(project.tasks)
    }


def serialize_task(task):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'deadline': task.deadline.isoformat() if task.deadline else None,
        'attachment': task.attachment,
        'created_at': task.created_at.isoformat() if task.created_at else None,
        'project_id': task.project_id,
        'project_title': task.project.title if task.project else None,
        'assignee_id': task.assignee_id,
        'assignee_name': task.assignee.username if task.assignee else None
    }


@api_bp.route('/projects', methods=['GET'])
@login_required
def get_projects():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        if page < 1 or per_page < 1 or per_page > 100:
            return jsonify({'error': 'Некорректные параметры пагинации (page >= 1, 1 <= per_page <= 100)'}), 400
    except ValueError:
        return jsonify({'error': 'Параметры page и per_page должны быть целыми числами'}), 400

    query = Project.query

    # Фильтр по ID менеджера
    manager_id = request.args.get('manager_id')
    if manager_id:
        try:
            query = query.filter_by(manager_id=int(manager_id))
        except ValueError:
            return jsonify({'error': 'Параметр manager_id должен быть целым числом'}), 400

    # Поиск по названию проекта
    search = request.args.get('search', '').strip()
    if search:
        query = query.filter(Project.title.ilike(f'%{search}%'))

    # Если вошел исполнитель - только проекты, где у него есть задачи
    if session.get('role') == 'worker':
        user_id = session.get('user_id')
        query = query.join(Task).filter(Task.assignee_id == user_id).distinct()

    pagination = query.order_by(Project.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'items': [serialize_project(p) for p in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total_items': pagination.total,
            'total_pages': pagination.pages,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200


@api_bp.route('/projects/<int:project_id>', methods=['GET'])
@login_required
def get_project_detail(project_id):
    project = Project.query.get(project_id)
    if not project:
        return jsonify({'error': f'Проект с ID {project_id} не найден'}), 404

    if session.get('role') == 'worker':
        user_id = session.get('user_id')
        has_access = Task.query.filter_by(project_id=project.id, assignee_id=user_id).first()
        if not has_access:
            return jsonify({'error': 'Доступ запрещен: у вас нет задач в этом проекте'}), 403

    return jsonify(serialize_project(project)), 200


@api_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        if page < 1 or per_page < 1 or per_page > 100:
            return jsonify({'error': 'Некорректные параметры пагинации (page >= 1, 1 <= per_page <= 100)'}), 400
    except ValueError:
        return jsonify({'error': 'Параметры page и per_page должны быть целыми числами'}), 400

    query = Task.query

    # Ограничение прав доступа: исполнитель видит только свои задачи
    role = session.get('role')
    user_id = session.get('user_id')
    if role == 'worker':
        query = query.filter(Task.assignee_id == user_id)
    else:
        # Для admin и manager фильтрация по исполнителю
        assignee_id = request.args.get('assignee_id')
        if assignee_id:
            try:
                query = query.filter(Task.assignee_id == int(assignee_id))
            except ValueError:
                return jsonify({'error': 'Параметр assignee_id должен быть целым числом'}), 400

    # Фильтр по статусу ('Todo', 'In Progress', 'Done')
    status = request.args.get('status', '').strip()
    if status:
        allowed_statuses = ['Todo', 'In Progress', 'Done']
        if status not in allowed_statuses:
            return jsonify({
                'error': f'Недопустимый статус: {status}. Допустимые значения: {", ".join(allowed_statuses)}'
            }), 400
        query = query.filter(Task.status == status)

    # Фильтр по приоритету
    priority = request.args.get('priority', '').strip()
    if priority:
        allowed_priorities = ['Low', 'Medium', 'High']
        if priority not in allowed_priorities:
            return jsonify({
                'error': f'Недопустимый приоритет: {priority}. Допустимые значения: {", ".join(allowed_priorities)}'
            }), 400
        query = query.filter(Task.priority == priority)

    # Фильтр по проекту
    project_id = request.args.get('project_id')
    if project_id:
        try:
            query = query.filter(Task.project_id == int(project_id))
        except ValueError:
            return jsonify({'error': 'Параметр project_id должен быть целым числом'}), 400

    # Поиск по названию задачи
    search = request.args.get('search', '').strip()
    if search:
        query = query.filter(Task.title.ilike(f'%{search}%'))

    pagination = query.order_by(Task.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'items': [serialize_task(t) for t in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total_items': pagination.total,
            'total_pages': pagination.pages,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200


@api_bp.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task_detail(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': f'Задача с ID {task_id} не найдена'}), 404

    if session.get('role') == 'worker' and task.assignee_id != session.get('user_id'):
        return jsonify({'error': 'Доступ запрещен: вы можете просматривать только свои задачи'}), 403

    return jsonify(serialize_task(task)), 200
