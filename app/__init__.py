from flask import Flask
from flask_login import LoginManager
from app.config import Config
from flask_mail import Mail
from dotenv import load_dotenv
import os

from app.routes import bp as main_routes
from app.models import Admin
from app.db import get_db_connection
from app.mpesa import lipa_na_mpesa 
load_dotenv()
flask_mail = Mail()
login_manager = LoginManager()
login_manager.login_view = 'main_routes.admin_login'

@login_manager.user_loader
def load_user(admin_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM admins WHERE id = %s", (admin_id,))
    data = cursor.fetchone()
    cursor.close()
    conn.close()

    if data:
        return Admin(id=data['id'], username=data['username'])
    return None

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    login_manager.init_app(app) 
    flask_mail.init_app(app)
    app.register_blueprint(main_routes)

    return app


__all__ = ['mail']

