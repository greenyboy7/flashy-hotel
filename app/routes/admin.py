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
from requests.auth import HTTPBasicAuth
import time
import re
import datetime
datetime = datetime.datetime.now()
bp = Blueprint('admin_routes', __name__)

@bp.route('/admin/delete_booking/<int:booking_id>', methods=['POST'])
@login_required  # Ensure only admins can access this
def delete_Cbooking(booking_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Delete the booking
    cursor.execute("DELETE FROM conference_bookings WHERE id = %s", (booking_id,))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('main_routes.admin_conference_bookings'))



@bp.route('/admin/conference_bookings')
@login_required  # if you're using Flask-Login
def admin_conference_bookings():
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT cb.id, cb.full_name, cb.email, cb.phone, cb.guests, cb.event_date, cb.status, cb.amount_paid,
               ch.name AS hall_name
        FROM conference_bookings cb
        JOIN conference_halls ch ON cb.hall_id = ch.id
        ORDER BY cb.event_date DESC
    """
    cursor.execute(query)
    bookings = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin/admin_conference_bookings.html', bookings=bookings)

@bp.route('/admin/promos/add', methods=['GET', 'POST'])
@login_required
def add_promo():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        valid_until = request.form['valid_until']
        image_file = request.files['image']

        image_filename = None
        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)  # Ensure folder exists
            image_path = os.path.join(upload_folder, filename)
            image_file.save(image_path)
            image_filename = filename  # Save only the filename in DB

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO promos (title, description, valid_until, image, admin_id) VALUES (%s, %s, %s, %s, %s)",
            (title, description, valid_until, image_filename, current_user.id)
        )
        promos = cursor.fetchall()
        conn.commit()
        cursor.close()
        conn.close()

        flash("✅ Promotion added successfully!", "success")
        return redirect(url_for('main_routes.admin_promos'))

    return render_template('admin/add_promo.html')


@bp.route('/admin/news', methods=['GET', 'POST'])
def admin_news():
    if not session.get('admin_logged_in'):
        return redirect('/admin/login')

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        content = request.form['content']
        image = request.files['image']
        image_path = None

        if image and image.filename != '':
            filename = secure_filename(image.filename)
            upload_folder = os.path.join('static', 'uploads', 'news')
            os.makedirs(upload_folder, exist_ok=True)
            image_path = os.path.join(upload_folder, filename)
            image.save(image_path)

        cursor.execute(
            "INSERT INTO news (title, description, content, image_path) VALUES (%s, %s, %s, %s)",
            (title, description, content, image_path)
        )
        conn.commit()
        flash("News posted successfully!")

    # Fetch all news
    cursor.execute("SELECT * FROM news ORDER BY date_posted DESC")
    news = cursor.fetchall()
    cursor.close()

    return render_template('admin/admin_news.html', news=news)
