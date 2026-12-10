import os
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, g, current_app
from app.auth import jwt_required, role_required
from app.repositories import TaskRepository, ProjectRepository
from app.services.notification_service import send_async_notification
from app.services.ai_service import AIService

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
@jwt_required
def get_projects():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
    except ValueError:
        return jsonify({'error': 'Параметры page и per_page должны быть целыми числами'}), 400

    manager_id = request.args.get('manager_id')
    search = request.args.get('search', '').strip()
    user_id = g.current_user['user_id']
    role = g.current_user['role']

    pagination = ProjectRepository.get_paginated(
        page=page, per_page=per_page, role=role, user_id=user_id,
        manager_id=int(manager_id) if manager_id and manager_id.isdigit() else None,
        search=search
    )
    return jsonify({
        'items': [serialize_project(p) for p in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total_items': pagination.total,
            'total_pages': pagination.pages
        }
    }), 200


@api_bp.route('/tasks', methods=['GET'])
@jwt_required
def get_tasks():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
    except ValueError:
        return jsonify({'error': 'Параметры пагинации должны быть числами'}), 400

    filters = {
        'status': request.args.get('status', '').strip(),
        'priority': request.args.get('priority', '').strip(),
        'search': request.args.get('search', '').strip(),
        'assignee_id': int(request.args['assignee_id']) if request.args.get('assignee_id', '').isdigit() else None,
        'project_id': int(request.args['project_id']) if request.args.get('project_id', '').isdigit() else None,
    }

    pagination = TaskRepository.get_paginated(
        page=page,
        per_page=per_page,
        role=g.current_user['role'],
        user_id=g.current_user['user_id'],
        filters=filters
    )
    return jsonify({
        'items': [serialize_task(t) for t in pagination.items],
        'pagination': {
            'page': pagination.page,
            'total_items': pagination.total
        }
    }), 200


@api_bp.route('/tasks', methods=['POST'])
@jwt_required
@role_required('admin', 'manager')
def create_task():
    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip()
    project_id = data.get('project_id', 1)

    if not title:
        return jsonify({'error': 'Название задачи обязательно'}), 400

    task = TaskRepository.create(
        title=title,
        description=data.get('description', ''),
        status=data.get('status', 'Todo'),
        priority=data.get('priority', 'Medium'),
        project_id=project_id,
        assignee_id=data.get('assignee_id', g.current_user['user_id'])
    )

    current_app.logger.info(f"Task created: ID={task.id}, Title='{task.title}' by {g.current_user['username']}")
    send_async_notification('TASK_CREATED', f"Создана новая задача '{task.title}' (ID: {task.id})")
    return jsonify(serialize_task(task)), 201


@api_bp.route('/tasks/<int:task_id>', methods=['PUT'])
@jwt_required
def update_task(task_id):
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return jsonify({'error': f'Задача с ID {task_id} не найдена'}), 404

    if g.current_user['role'] == 'worker' and task.assignee_id != g.current_user['user_id']:
        return jsonify({'error': 'Доступ запрещен: вы можете изменять только свои задачи'}), 403

    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    allowed_statuses = ['Todo', 'In Progress', 'Done']

    if new_status and new_status not in allowed_statuses:
        return jsonify({'error': f'Недопустимый статус: {new_status}'}), 400

    old_status = task.status
    updated_task = TaskRepository.update(
        task,
        title=data.get('title'),
        description=data.get('description'),
        status=new_status,
        priority=data.get('priority')
    )

    if new_status and new_status != old_status:
        msg = f"Задача '{updated_task.title}' переведена из '{old_status}' в '{new_status}' пользователем {g.current_user['username']}"
        current_app.logger.info(msg)
        send_async_notification('STATUS_CHANGED', msg)

    return jsonify(serialize_task(updated_task)), 200


@api_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required
@role_required('admin', 'manager')
def delete_task(task_id):
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return jsonify({'error': f'Задача с ID {task_id} не найдена'}), 404

    title = task.title
    TaskRepository.delete(task)
    current_app.logger.info(f"Task deleted: ID={task_id}, Title='{title}' by {g.current_user['username']}")
    return jsonify({'message': f'Задача {task_id} удалена'}), 200


@api_bp.route('/ai/advice', methods=['GET'])
@jwt_required
def get_ai_advice():
    tasks = TaskRepository.get_in_progress_for_user(
        role=g.current_user['role'],
        user_id=g.current_user['user_id']
    )
    advice = AIService.analyze_tasks(tasks)
    current_app.logger.info(f"AI advice generated for user {g.current_user['username']} ({len(tasks)} tasks)")
    return jsonify({
        'advice': advice,
        'analyzed_tasks_count': len(tasks)
    }), 200

@api_bp.route('/tasks/<int:task_id>/upload', methods=['POST'])
@jwt_required
def upload_task_attachment(task_id):
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return jsonify({'error': 'Задача не найдена'}), 404

    if g.current_user['role'] == 'worker' and task.assignee_id != g.current_user['user_id']:
        return jsonify({'error': 'Вы можете прикреплять файлы только к своим задачам'}), 403

    if 'file' not in request.files:
        return jsonify({'error': 'Файл не передан'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Файл не выбран'}), 400

    filename = f"task_{task_id}_{secure_filename(file.filename)}"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(save_path)

    TaskRepository.update(task, attachment=filename)
    current_app.logger.info(f"File '{filename}' uploaded for task ID={task_id}")
    return jsonify(serialize_task(task)), 200

