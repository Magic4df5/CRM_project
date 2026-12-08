from datetime import datetime, timedelta
from app import create_app, db
from app.models import User, Project, Task, Comment

app = create_app()


def seed_database():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # 1. Создание пользователей
        admin = User(username='admin_root', email='admin@crm.local', role='admin')
        admin.set_password('admin123')

        manager1 = User(username='mila_manager', email='mila@crm.local', role='manager')
        manager1.set_password('manager123')

        manager2 = User(username='veronika_manager', email='veronika@crm.local', role='manager')
        manager2.set_password('manager123')

        worker1 = User(username='ivan_dev', email='ivan@crm.local', role='worker')
        worker1.set_password('worker123')

        worker2 = User(username='anna_design', email='anna@crm.local', role='worker')
        worker2.set_password('worker123')

        worker3 = User(username='dmitry_qa', email='dmitry@crm.local', role='worker')
        worker3.set_password('worker123')

        db.session.add_all([admin, manager1, manager2, worker1, worker2, worker3])
        db.session.commit()

        # 2. Создание проектов
        project1 = Project(
            title='Разработка корпоративного портала',
            description='Создание внутреннего веб-портала для сотрудников компании.',
            manager_id=manager1.id
        )
        project2 = Project(
            title='Редизайн мобильного приложения',
            description='Обновление интерфейса и ускорение работы клиентского приложения.',
            manager_id=manager2.id
        )

        db.session.add_all([project1, project2])
        db.session.commit()

        # 3. Создание задач с разными статусами
        now = datetime.utcnow()

        task1 = Task(
            title='Спроектировать базу данных',
            description='Подготовить модели SQLAlchemy и связи между таблицами.',
            status='Done',
            priority='High',
            deadline=now - timedelta(days=1),
            project_id=project1.id,
            assignee_id=worker1.id
        )
        task2 = Task(
            title='Сверстать Канбан-доску',
            description='Реализовать колонки Todo, In Progress, Done и перетаскивание карточек.',
            status='In Progress',
            priority='High',
            deadline=now + timedelta(days=2),
            project_id=project1.id,
            assignee_id=worker2.id
        )
        task3 = Task(
            title='Настроить интеграцию с локальной LLM',
            description='Добавить кнопку анализа задач и получения рекомендаций на день.',
            status='Todo',
            priority='Medium',
            deadline=now + timedelta(days=5),
            project_id=project1.id,
            assignee_id=worker1.id
        )
        task4 = Task(
            title='Провести тестирование API авторизации',
            description='Написать unit-тесты на PyTest для проверки ролей доступа.',
            status='Todo',
            priority='Low',
            deadline=now + timedelta(days=4),
            project_id=project2.id,
            assignee_id=worker3.id
        )

        db.session.add_all([task1, task2, task3, task4])
        db.session.commit()

        # Дополнительные задачи
        extra_tasks = []
        statuses = ['Todo', 'In Progress', 'Done']
        priorities = ['Low', 'Medium', 'High']
        workers = [worker1.id, worker2.id, worker3.id]

        for i in range(5, 16):
            extra_tasks.append(Task(
                title=f'Тестовая задача #{i} для проверки пагинации',
                description=f'Автоматически сгенерированное описание задачи #{i}.',
                status=statuses[i % 3],
                priority=priorities[i % 3],
                deadline=now + timedelta(days=i),
                project_id=project1.id if i % 2 == 0 else project2.id,
                assignee_id=workers[i % 3]
            ))

        db.session.add_all(extra_tasks)
        db.session.commit()

        # 4. Добавление комментариев к задачам
        comment1 = Comment(
            text='Схема БД готова и протестирована на тестовых данных.',
            task_id=task1.id,
            author_id=worker1.id
        )
        comment2 = Comment(
            text='Отлично, можно переходить к реализации авторизации.',
            task_id=task1.id,
            author_id=manager1.id
        )
        comment3 = Comment(
            text='Макеты карточек готовы, приступаю к логике Drag-and-Drop.',
            task_id=task2.id,
            author_id=worker2.id
        )


        db.session.add_all([comment1, comment2, comment3])
        db.session.commit()

        print('База данных успешно создана и заполнена тестовыми данными.')


if __name__ == '__main__':
    seed_database()
