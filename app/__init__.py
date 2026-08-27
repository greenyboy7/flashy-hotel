from flask import Flask
from flask_login import LoginManager
from flask_mail import Mail
from  dotenv import load_dotenv

from app.config import Config
from app.models import Admin
from app.db import get_db_connection

# Import blueprints
from app.routes import (
    main_bp,
    auth_bp,
    booking_bp,
    payments_bp,
    conference_bp,
    admin_bp,
    rooms_bp,
    menu_bp,
    promos_bp,
    testimonials_bp,
)

load_dotenv()

flask_mail = Mail()
login_manager = LoginManager()
login_manager.login_view = "auth_routes.admin_login"   # We'll adjust this if needed.


@login_manager.user_loader
def load_user(admin_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM admins WHERE id = %s",
        (admin_id,)
    )

    data = cursor.fetchone()

    cursor.close()
    conn.close()

    if data:
        return Admin(
            id=data["id"],
            username=data["username"]
        )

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