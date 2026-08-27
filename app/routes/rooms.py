from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.utils import secure_filename
import os
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from app.models import Admin
from app.db import get_db_connection
from flask_mail import Message
from app.utils.email import send_booking_confirmation 
from app.mpesa import lipa_na_mpesa
import requests
from flask import request, jsonify
import base64
import json
from requests.auth import HTTPBasicAuth
import time
import re
import datetime
datetime = datetime.datetime.now()
bp = Blueprint('rooms_routes', __name__)

@bp.route('/rooms')
def rooms():
    return render_template('rooms.html')