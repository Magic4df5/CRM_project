from app import db
from app.models import User


class UserRepository:
    @staticmethod
    def get_by_id(user_id: int):
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_username(username: str):
        return User.query.filter_by(username=username).first()

    @staticmethod
    def get_by_username_or_email(username: str, email: str):
        return User.query.filter((User.username == username) | (User.email == email)).first()

    @staticmethod
    def get_all():
        return User.query.all()

    @staticmethod
    def create(username: str, email: str, password: str, role: str = 'worker'):
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def update_role(user_id: int, new_role: str):
        user = db.session.get(User, user_id)
        if user and new_role in ['admin', 'manager', 'worker']:
            user.role = new_role
            db.session.commit()
            return user
        return None
