
from flask_login import UserMixin


class Admin(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username

    def get_id(self):
        return str(self.id)

    @property
    def is_active(self):
        return True


