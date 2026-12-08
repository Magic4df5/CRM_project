from app.models import Project, Task


class ProjectRepository:
    @staticmethod
    def get_by_id(project_id: int):
        return Project.query.get(project_id)

    @staticmethod
    def get_paginated(page: int, per_page: int, role: str, user_id: int, manager_id=None, search: str = ''):
        query = Project.query
        if manager_id:
            query = query.filter_by(manager_id=manager_id)
        if search:
            query = query.filter(Project.title.ilike(f'%{search}%'))
        if role == 'worker':
            query = query.join(Task).filter(Task.assignee_id == user_id).distinct()
        return query.order_by(Project.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def user_has_tasks_in_project(project_id: int, user_id: int) -> bool:
        return Task.query.filter_by(project_id=project_id, assignee_id=user_id).first() is not None
