from app import db
from app.models import Task


class TaskRepository:
    @staticmethod
    def get_by_id(task_id: int):
        return db.session.get(Task, task_id)

    @staticmethod
    def get_all_for_user(role: str, user_id: int):
        if role == 'worker':
            return Task.query.filter_by(assignee_id=user_id).order_by(Task.created_at.desc()).all()
        return Task.query.order_by(Task.created_at.desc()).all()

    @staticmethod
    def get_in_progress_for_user(role: str, user_id: int):
        query = Task.query.filter_by(status='In Progress')
        if role == 'worker':
            query = query.filter_by(assignee_id=user_id)
        return query.all()

    @staticmethod
    def get_paginated(page: int, per_page: int, role: str, user_id: int, filters: dict):
        query = Task.query
        if role == 'worker':
            query = query.filter(Task.assignee_id == user_id)
        elif filters.get('assignee_id'):
            query = query.filter(Task.assignee_id == filters['assignee_id'])

        if filters.get('status'):
            query = query.filter(Task.status == filters['status'])
        if filters.get('priority'):
            query = query.filter(Task.priority == filters['priority'])
        if filters.get('project_id'):
            query = query.filter(Task.project_id == filters['project_id'])
        if filters.get('search'):
            query = query.filter(Task.title.ilike(f"%{filters['search']}%"))

        return query.order_by(Task.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def create(title: str, project_id: int, description: str = '', status: str = 'Todo',
               priority: str = 'Medium', assignee_id=None):
        task = Task(
            title=title,
            description=description,
            status=status,
            priority=priority,
            project_id=project_id,
            assignee_id=assignee_id
        )
        db.session.add(task)
        db.session.commit()
        return task

    @staticmethod
    def update(task: Task, **kwargs):
        for key, value in kwargs.items():
            if hasattr(task, key) and value is not None:
                setattr(task, key, value)
        db.session.commit()
        return task

    @staticmethod
    def delete(task: Task):
        db.session.delete(task)
        db.session.commit()
