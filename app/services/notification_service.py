import time
import threading
from datetime import datetime
from flask import current_app


def _send_notification_worker(app, event_type: str, message: str):
    """Фоновая задача: имитирует отправку email/уведомления без блокировки Flask."""
    time.sleep(1.5)  # Имитация задержки внешнего SMTP/почтового сервиса
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_line = f"[NOTIFICATION | {timestamp}] [{event_type}] {message}"
    print(log_line, flush=True)
    with app.app_context():
        app.logger.info(log_line)


def send_async_notification(event_type: str, message: str):
    """Запускает отправку уведомления в отдельном потоке."""
    app = current_app._get_current_object()
    thread = threading.Thread(
        target=_send_notification_worker,
        args=(app, event_type, message),
        daemon=True
    )
    thread.start()
