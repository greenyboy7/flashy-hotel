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
bp = Blueprint('testimonials_routes', __name__)

@bp.route('/submit_testimonial', methods=['POST'])
def submit_testimonial():
    try:
        name = request.form.get('customer_name')
        message = request.form.get('message')
        rating = request.form.get('rating')
        file = request.files.get('profile_image')

        filename = None

        # ---------------------------------------
        # HANDLE PROFILE IMAGE
        # ---------------------------------------
        if file and file.filename:

            filename = secure_filename(file.filename)

            upload_dir = os.path.join(
                current_app.root_path,
                'static',
                'uploads'
            )

            os.makedirs(upload_dir, exist_ok=True)

            image_path = os.path.join(
                upload_dir,
                filename
            )

            file.save(image_path)

            print("Profile image saved to:", image_path)

        # ---------------------------------------
        # SAVE TESTIMONIAL
        # ---------------------------------------
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO testimonials
            (
                customer_name,
                message,
                rating,
                profile_image,
                status
            )
            VALUES (%s, %s, %s, %s, 'pending')
        """, (
            name,
            message,
            rating,
            filename
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': 'Testimonial submitted successfully!'
        })

    except Exception as e:

        print("🔥 TESTIMONIAL ERROR:", e)

        return jsonify({
            'success': False,
            'message': 'Server error. Please try again later.'
        }), 500


@bp.route('/approve_testimonial/<int:testimonial_id>')
@login_required
def approve_testimonial(testimonial_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE testimonials SET is_approved = TRUE WHERE id = %s", (testimonial_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash("✅ Testimonial approved.")
    except Exception as e:
        flash(f"❌ Error approving testimonial: {e}")
    return redirect(url_for('auth_routes.admin_dashboard'))

# --- Delete Testimonial ---
@bp.route('/delete_testimonial/<int:testimonial_id>')
@login_required
def delete_testimonial(testimonial_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM testimonials WHERE id = %s", (testimonial_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash("✅ Testimonial deleted.")
    except Exception as e:
        flash(f"❌ Error deleting testimonial: {e}")
    return redirect(url_for('auth_routes.admin_dashboard'))