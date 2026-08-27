from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, current_app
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
import time
import re
import datetime
datetime = datetime.datetime.now()
bp = Blueprint('promos_routes', __name__)

@bp.route('/promos')
def promos():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM promos
        ORDER BY created_at DESC
    """)
    promos = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('promos.html', promos=promos)

@bp.route('/admin/promos', methods=['GET', 'POST'])
@login_required
def admin_promos():
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        image = request.form['image']
        cursor.execute("INSERT INTO promos (title, description, image, admin_id) VALUES (%s, %s, %s, %s)",
                       (title, description, image, current_user.id))
        conn.commit()

    cursor.execute("SELECT * FROM promos WHERE admin_id = %s", (current_user.id,))
    promos = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/admin_promos.html', promos=promos)
