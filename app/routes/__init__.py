from flask import Flask
from flask_login import LoginManager
from app.config import Config
from flask_mail import Mail
from dotenv import load_dotenv
import os

from .main import bp as main_bp
from .auth import bp as auth_bp
from .booking import bp as booking_bp
from .payments import bp as payments_bp
from .conference import bp as conference_bp
from .admin import bp as admin_bp
from .rooms import bp as rooms_bp
from .menu import bp as menu_bp
from .promos import bp as promos_bp
from .testimonials import bp as testimonials_bp
from app.models import Admin
from app.db import get_db_connection
from app.mpesa import lipa_na_mpesa 
load_dotenv()
flask_mail = Mail()
login_manager = LoginManager()
login_manager.login_view = 'admin_routes.admin_login'

@login_manager.user_loader
def load_user(admin_id):
    conn = get_db_connection()
    cursor = conn.cursor()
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
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(conference_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(rooms_bp)
    app.register_blueprint(menu_bp)
    app.register_blueprint(promos_bp)
    app.register_blueprint(testimonials_bp)

    return app


__all__ = ['mail']

