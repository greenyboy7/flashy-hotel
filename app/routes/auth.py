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
bp = Blueprint('auth_routes', __name__)

@bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM admins
            WHERE username = %s
        """, (username,))

        admin = cursor.fetchone()

        cursor.close()
        conn.close()

        # ---------------------------------------
        # CHECK ADMIN EXISTS
        # ---------------------------------------
        if not admin:
            flash('❌ Invalid username or password.', 'danger')
            return render_template('admin/admin_login.html')

        # ---------------------------------------
        # CHECK PASSWORD
        # ---------------------------------------
        if not check_password_hash(
            admin['password_hash'],
            password
        ):
            flash('❌ Invalid username or password.', 'danger')
            return render_template('admin/admin_login.html')

        # ---------------------------------------
        # CREATE FLASK-LOGIN USER
        # ---------------------------------------
        admin_user = Admin(
            id=admin['id'],
            username=admin['username']
        )

        login_user(admin_user)

        # ---------------------------------------
        # SET SESSION
        # ---------------------------------------
        session['admin_logged_in'] = True
        session['admin_id'] = admin['id']
        session['admin_username'] = admin['username']

        flash(
            '✅ Logged in successfully.',
            'success'
        )

        return redirect(
            url_for('auth_routes.admin_dashboard')
        )

    return render_template(
        'admin/admin_login.html'
    )

# --- Admin Logout ---
@bp.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('✅ Logged out successfully', 'success')
    return redirect(url_for('auth_routes.admin_login'))

# --- Admin Dashboard ---
@bp.route('/admin/dashboard')
@login_required
def admin_dashboard():
    session.pop('just_logged_in', None) 
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM testimonials WHERE is_approved = FALSE ORDER BY id DESC")
    pending_testimonials = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/admin_dashboard.html', pending_testimonials=pending_testimonials)

# --- Admin Register ---
@bp.route('/admin/register', methods=['GET', 'POST'])
def admin_register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO admins (username, password_hash) VALUES (%s, %s)", (username, hashed_password))
            conn.commit()
            cursor.close()
            conn.close()
            flash('✅ Admin registered successfully!', 'success')
            return redirect(url_for('auth_routes.admin_login'))
        except Exception as e:
            flash(f'❌ Registration error: {e}', 'danger')

    return render_template('admin/admin_register.html')

@bp.route('/admin/promos/delete/<int:id>', methods=['GET'])
@login_required  # Ensure only logged-in admins can access this
def delete_promo(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM promos WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('admin_routes.admin_promos'))  # Redirect back to the list of promotions

@bp.route('/admin/bookings')
@login_required
def admin_bookings():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM bookings ORDER BY checkin DESC")
    bookings = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('admin/bookings.html', bookings=bookings)
@bp.route('/admin/bookings/confirm/<int:id>')
@login_required
def confirm_bookings(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE bookings SET status = 'Confirmed' WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('✅ Booking confirmed.', 'success')
    return redirect(url_for('auth_routes.admin_bookings'))

@bp.route('/admin/booking/delete/<int:id>')
@login_required
def delete_booking(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bookings WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('🗑️ Booking deleted.', 'info')
    return redirect(url_for('auth_routes.admin_bookings'))


@bp.route('/admin/bookings/export/pdf')
@login_required
def export_bookings_pdf():
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib import colors
    from flask import send_file
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name, email, checkin, checkout, room_type, guests, status FROM bookings ORDER BY checkin DESC")
    bookings = cursor.fetchall()
    cursor.close()
    conn.close()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))

    styles = getSampleStyleSheet()
    data = [[
        "Customer Name", "Email", "Check in", "Check out",
        "Room Type", "Guests", "Status"
    ]]

    for booking in bookings:
        data.append([
            Paragraph(booking['name'], styles['Normal']),
            Paragraph(booking['email'], styles['Normal']),
            booking['checkin'].strftime('%Y-%m-%d'),
            booking['checkout'].strftime('%Y-%m-%d'),
            Paragraph(booking['room_type'], styles['Normal']),
            str(booking['guests']),
            booking['status']
        ])

    table = Table(data, repeatRows=1, colWidths=[100, 150, 80, 80, 100, 50, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ALIGN', (2, 1), (3, -1), 'CENTER'),
        ('ALIGN', (5, 1), (5, -1), 'CENTER'),
        ('ALIGN', (6, 1), (6, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    doc.build([table])
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="bookings.pdf", mimetype='application/pdf')

@bp.route('/admin/confirm_booking/<int:booking_id>')
@login_required  # Ensure only admins can access this
def confirm_Cbooking(booking_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Update the booking status to 'confirmed'
    cursor.execute("UPDATE conference_bookings SET status = 'Confirmed' WHERE id = %s", (booking_id,))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('admin_routes.admin_conference_bookings'))
