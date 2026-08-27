from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
import flask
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
bp = Blueprint('main_routes', __name__)



# --- Homepage ---
@bp.route('/')
def index():
    try:
        # Attempt to establish a connection with the database
        conn = get_db_connection()
        if not conn:
            raise Exception("Failed to connect to DB")

        # Create a cursor to interact with the database
        cursor = conn.cursor()

        # Fetch approved testimonials, ordered by ID in descending order
        cursor.execute("SELECT * FROM testimonials WHERE is_approved = TRUE ORDER BY id DESC LIMIT 10")
        testimonials = cursor.fetchall()

        # Fetch recent news posts (modify the query as needed)
        cursor.execute("SELECT * FROM news ORDER BY id DESC LIMIT 3")  # Assuming 'news_posts' table exists
        news = cursor.fetchall()

        # Close the cursor and connection after use
        cursor.close()
        conn.close()

        # Return the rendered index.html template with testimonials and news posts
        return render_template('index.html', testimonials=testimonials, news=news)

    except Exception as e:
        print(f"Index route error: {e}")
        # Flash a message for any error and return empty lists for testimonials and news posts
        flash("❌ Error loading testimonials or news posts.")
        return render_template('index.html', testimonials=[], news=[])
    
@bp.route('/contact', methods=['GET', 'POST'])
def contact():
    from app import flask_mail as mail
    import re  # Needed for email validation

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')

        # Basic email validation
        if not name or not email or not message or not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            return jsonify({'success': False, 'message': 'Invalid input.'})

        try:
            # Email to admin
            admin_msg = Message(
                subject="New Contact Message - FlashyHotel",
                sender="patrick14@gmail.com",  # Sender address
                recipients=["muetipatrick14@gmail.com"],  # Admin receives message
                reply_to=email 
            )
            admin_msg.body = f"""New message from Coral Crest Hotel contact form:

Name: {name}
Email: {email}

Message:
{message}
"""
            mail.send(admin_msg)

            # Auto-reply to the user
            user_reply = Message(
                subject="Thank You for Contacting Coral Crest Hotel!",
                sender="muetipatrick14@gmail.com",  # Same sender
                recipients=[email]  # User's email
            )
            user_reply.body = f"""Hi {name},

Thank you for reaching out to Coral Crest Hotel! We’ve received your message and will get back to you shortly.

Here’s a copy of your message:
"{message}"

Warm regards,  
Coral Crest Hotel Team
"""
            mail.send(user_reply)

            return jsonify({'success': True, 'message': 'Your message has been sent successfully.'})

        except Exception as e:
            print("Email Error:", e)
            return jsonify({'success': False, 'message': 'An error occurred while sending the email.'})

    return render_template('contact.html')

@bp.route('/gallery')
def gallery():
    return render_template('gallery.html')

@bp.route('/about')
def about():
    return render_template('about.html')

@bp.route('/leisure')
def leisure():
    return render_template('leisure.html')

@bp.route('/services')
def services():
    return render_template('services.html')

@bp.route('/news')
def news():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM news ORDER BY date_posted DESC")
    news = cursor.fetchall()
    cursor.close()
    return render_template('news.html', news=news)
@bp.route('/news/<int:news_id>')
def view_news(news_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM news WHERE id = %s", (news_id,))
    news_item = cursor.fetchone()
    cursor.close()

    if not news_item:
        return "News post not found", 404

    return render_template('view_news.html', news=news_item)


@bp.route('/food')
def food():
    return render_template('food.html')

from flask import request, jsonify



