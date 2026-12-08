from unittest.mock import patch, MagicMock
import pytest
from app import create_app
from app.auth import generate_jwt_token


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as test_client:
        with app.app_context():
            yield test_client


def make_mock_user(user_id=1, username='admin_test', role='admin', password_ok=True):
    user = MagicMock()
    user.id = user_id
    user.username = username
    user.role = role
    user.check_password.return_value = password_ok
    return user


# 1. Тест успешной JWT-авторизации
@patch('app.auth.UserRepository.get_by_username')
def test_api_login_success(mock_get_user, client):
    mock_get_user.return_value = make_mock_user()
    res = client.post('/api/auth/login', json={'username': 'admin_test', 'password': '123'})
    assert res.status_code == 200
    data = res.get_json()
    assert 'access_token' in data
    assert data['token_type'] == 'Bearer'


# 2. Тест ошибки 401 при неверном пароле
@patch('app.auth.UserRepository.get_by_username')
def test_api_login_invalid_credentials(mock_get_user, client):
    mock_get_user.return_value = make_mock_user(password_ok=False)
    res = client.post('/api/auth/login', json={'username': 'admin_test', 'password': 'wrong'})
    assert res.status_code == 401


# 3. Тест ошибки 401 при доступе к защищенному эндпоинту без токена
def test_tasks_unauthorized_without_token(client):
    res = client.get('/api/tasks')
    assert res.status_code == 401


# 4. Тест запрета создания задачи пользователем с ролью worker (403 Forbidden)
def test_worker_cannot_create_task(client):
    worker = make_mock_user(user_id=2, username='worker_user', role='worker')
    token = generate_jwt_token(worker)

    res = client.post(
        '/api/tasks',
        headers={'Authorization': f'Bearer {token}'},
        json={'title': 'Новая задача от исполнителя'}
    )
    assert res.status_code == 403


# 5. Тест успешного создания задачи менеджером с моком репозитория
@patch('app.api.send_async_notification')
@patch('app.api.TaskRepository.create')
def test_manager_can_create_task(mock_create, mock_notify, client):
    manager = make_mock_user(user_id=3, username='manager_user', role='manager')
    token = generate_jwt_token(manager)

    fake_task = MagicMock()
    fake_task.id = 101
    fake_task.title = 'Подготовить релиз'
    fake_task.description = ''
    fake_task.status = 'Todo'
    fake_task.priority = 'High'
    fake_task.deadline = None
    fake_task.attachment = None
    fake_task.created_at = None
    fake_task.project_id = 1
    fake_task.project = None
    fake_task.assignee_id = 3
    fake_task.assignee = manager
    mock_create.return_value = fake_task

    res = client.post(
        '/api/tasks',
        headers={'Authorization': f'Bearer {token}'},
        json={'title': 'Подготовить релиз', 'priority': 'High', 'project_id': 1}
    )
    assert res.status_code == 201
    assert res.get_json()['title'] == 'Подготовить релиз'
    mock_notify.assert_called_once()


# 6. Тест обновления статуса задачи (Drag-and-Drop PUT)
@patch('app.api.send_async_notification')
@patch('app.api.TaskRepository.update')
@patch('app.api.TaskRepository.get_by_id')
def test_update_task_status_drag_and_drop(mock_get_by_id, mock_update, mock_notify, client):
    worker = make_mock_user(user_id=5, username='dev', role='worker')
    token = generate_jwt_token(worker)

    task = MagicMock()
    task.id = 10
    task.title = 'Сверстать канбан'
    task.status = 'Todo'
    task.priority = 'Medium'
    task.assignee_id = 5
    task.assignee = worker
    task.project = None
    task.deadline = None
    task.created_at = None
    task.attachment = None
    task.description = ''
    task.project_id = 1

    mock_get_by_id.return_value = task
    mock_update.return_value = task

    res = client.put(
        '/api/tasks/10',
        headers={'Authorization': f'Bearer {token}'},
        json={'status': 'In Progress'}
    )
    assert res.status_code == 200
    mock_update.assert_called_once()
