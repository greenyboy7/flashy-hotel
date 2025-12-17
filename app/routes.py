from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
import mysql.connector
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
        cursor = conn.cursor(dictionary=True)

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


# --- Public Pages ---
@bp.route('/booking')
def booking():
    return render_template("booking.html")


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
                sender="muetipatrick14@gmail.com",  # Sender address
                recipients=["muetipatrick14@gmail.com"],  # Admin receives message
                reply_to=email 
            )
            admin_msg.body = f"""New message from FlashyHotel contact form:

Name: {name}
Email: {email}

Message:
{message}
"""
            mail.send(admin_msg)

            # Auto-reply to the user
            user_reply = Message(
                subject="Thank You for Contacting FlashyHotel!",
                sender="muetipatrick14@gmail.com",  # Same sender
                recipients=[email]  # User's email
            )
            user_reply.body = f"""Hi {name},

Thank you for reaching out to FlashyHotel! We’ve received your message and will get back to you shortly.

Here’s a copy of your message:
"{message}"

Warm regards,  
FlashyHotel Team
"""
            mail.send(user_reply)

            return jsonify({'success': True, 'message': 'Your message has been sent successfully.'})

        except Exception as e:
            print("Email Error:", e)
            return jsonify({'success': False, 'message': 'An error occurred while sending the email.'})

    return render_template('contact.html')

@bp.route('/services')
def services():
    return render_template('services.html')
@bp.route('/leisure')
def leisure():
    return render_template('leisure.html')


@bp.route('/conference', methods=['GET'])
def conference():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM conference_halls")
    conference_halls = cursor.fetchall()
    
    cursor.close()
    return render_template('conference.html', conference_halls=conference_halls)

@bp.route('/conference')
def conference_form():
    conn = mysql.connector.connect(host="localhost", user="root", password="", database="flashyhotel")
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM conference_halls")
    halls = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('conference_booking.html', halls=halls)

@bp.route('/conference/book/<int:hall_id>')
def conference_booking(hall_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT * FROM conference_halls WHERE id = %s", (hall_id,))
    hall = cursor.fetchone()
    connection.close()

    if hall:
        return render_template('conference_booking.html', hall=hall)
    else:
        return "Hall not found", 404

@bp.route('/check_hall_availability', methods=['POST'])
def check_hall_availability():
    print("Availability route hit")
    hall_id = request.form.get('hall_id')
    date = request.form.get('date')
    conn = mysql.connector.connect(host="localhost", user="root", password="", database="flashyhotel")
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM conference_bookings WHERE hall_id=%s AND event_date=%s AND status='paid'", (hall_id, date))
    exists = cursor.fetchone()
    cursor.close()
    conn.close()
    return jsonify({'available': not bool(exists)})


@bp.route('/conference/process_booking', methods=['POST'])
def process_conference_booking():
    data = request.form
    name, email, phone = data.get('name'), data.get('email'), data.get('phone')
    date, guests, hall_id = data.get('date'), data.get('guests'), data.get('hall_id')
    amount = 1  # You can set this dynamically if needed
    phone = format_phone(phone)

    # Check availability again
    conn = mysql.connector.connect(host="localhost", user="root", password="", database="flashyhotel")
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM conference_bookings WHERE hall_id=%s AND event_date=%s AND status='Confirmed'", (hall_id, date))
    exists = cursor.fetchone()
    if exists:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': 'Already booked! We have other free conferences you can try them please.'})

    # STK push
    response = initiate_conference_stk_push(phone, amount, hall_id, date)
    if not response['success']:
        return jsonify({'success': False, 'message': response['message']})

    # Save as pending
    cursor.execute("""
        INSERT INTO conference_bookings (full_name, email, phone, event_date, guests, hall_id, amount_paid, status)
        VALUES (%s, %s, %s, %s, %s, %s, 0, 'Pending')
    """, (name, email, phone, date, guests, hall_id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})


def initiate_conference_stk_push(phone, amount, hall_id, date):
    try:
        consumer_key = '7EdP2WZrOHZcg2B4A12ihPi6FP1lJWN9fXWkmKVCGe7KWiCw'
        consumer_secret = 'OlxRdAlAKDcKCWaqbOQk84g4ryAnn7HBJfZIaXhxTE65B1VWJ6TytGfln8Y28GuB'
        shortcode = '174379'
        passkey = 'bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919'
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = base64.b64encode((shortcode + passkey + timestamp).encode()).decode()
        token_url = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'

        # Get access token
        token = requests.get(token_url, auth=HTTPBasicAuth(consumer_key, consumer_secret)).json().get('access_token')

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # Prepare payment details
        payload = {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": shortcode,
            "PhoneNumber": phone,
            "CallBackURL": "https://yourdomain.com/mpesa/conference-callback",  # Adjust this URL to your actual domain
            "AccountReference": f"Hall-{hall_id}",
            "TransactionDesc": f"Conference for {date}"
        }

        # Send STK push request
        response = requests.post("https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest", json=payload, headers=headers)
        
        if response.status_code == 200 and response.json().get('ResponseCode') == '0':
            return {"success": True}
        
        return {"success": False, "message": response.json().get('errorMessage', 'STK failed')}

    except Exception as e:
        return {"success": False, "message": str(e)}

@bp.route('/mpesa/conference-callback', methods=['POST'])
def conference_callback():
    from app import flask_mail as mail

    data = request.get_json()
    print("🎯 M-Pesa Callback Received:", data)

    result_code = data.get("Body", {}).get("stkCallback", {}).get("ResultCode")

    if result_code != 0:
        print("❌ STK push failed with result code:", result_code)
        return jsonify({"ResultCode": 1, "ResultDesc": "Failed"})

    metadata = data["Body"]["stkCallback"]["CallbackMetadata"]["Item"]
    phone, amount = "", 0
    for item in metadata:
        if item['Name'] == 'PhoneNumber':
            phone = str(item['Value'])
        elif item['Name'] == 'Amount':
            amount = float(item['Value'])

    phone = format_phone(phone)
    print("📞 Phone:", phone, "| 💰 Amount:", amount)

    conn = mysql.connector.connect(
        host="localhost", user="root", password="", database="flashyhotel"
    )
    cursor = conn.cursor(dictionary=True)

    # 🔍 Show if booking is found
    cursor.execute("""
        SELECT * FROM conference_bookings 
        WHERE phone=%s AND status='Pending' 
        ORDER BY id DESC LIMIT 1
    """, (phone,))
    booking = cursor.fetchone()
    print("🔎 Booking found:", booking)

    if booking:
        cursor.execute("""
            UPDATE conference_bookings 
            SET status='Confirmed', amount_paid=%s 
            WHERE id=%s
        """, (amount, booking['id']))
        conn.commit()
        print("✅ Booking updated to Confirmed!")

        try:
            msg = Message(
                "Conference Booking Confirmed",
                sender="muetipatrick14@gmail.com",
                recipients=[booking['email']]
            )
            msg.body = (
                f"Hi {booking['full_name']},\n\n"
                f"Your booking for Hall ID {booking['hall_id']} on {booking['event_date']} is confirmed.\n"
                f"Amount: KES {amount}\n\nThanks!"
            )
            mail.send(msg)
            print("📧 Email sent.")
        except Exception as e:
            print("⚠️ Email send error:", e)

    cursor.close()
    conn.close()
    return jsonify({"ResultCode": 0, "ResultDesc": "Success"})

def format_phone(phone):
    phone = phone.strip()
    if phone.startswith("0"):
        return "254" + phone[1:]
    elif phone.startswith("+254"):
        return phone[1:]
    elif phone.startswith("254"):
        return phone
    else:
        return "254" + phone
    
@bp.route('/admin/conference_bookings')
@login_required  # if you're using Flask-Login
def admin_conference_bookings():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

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

# Route to confirm a booking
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

    return redirect(url_for('main_routes.admin_conference_bookings'))

# Route to delete a booking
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

@bp.route('/rooms')
def rooms():
    return render_template('rooms.html')

@bp.route('/gallery')
def gallery():
    return render_template('gallery.html')

@bp.route('/menu')
def menu():
    return render_template('menu.html')
@bp.route('/news')
def news():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM news ORDER BY date_posted DESC")
    news = cursor.fetchall()
    cursor.close()
    return render_template('news.html', news=news)
@bp.route('/news/<int:news_id>')
def view_news(news_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM news WHERE id = %s", (news_id,))
    news_item = cursor.fetchone()
    cursor.close()

    if not news_item:
        return "News post not found", 404

    return render_template('view_news.html', news=news_item)



@bp.route('/promos')
def promos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT * FROM promos
        ORDER BY created_at DESC
    """)
    promos = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('admin/promos.html', promos=promos)


@bp.route('/about')
def about():
    return render_template('about.html')

@bp.route('/food')
def food():
    return render_template('food.html')

from flask import request, jsonify
# --- Submit Testimonial ---
@bp.route('/submit_testimonial', methods=['POST'])
def submit_testimonial():
    try:
        name = request.form.get('customer_name')
        message = request.form.get('message')
        rating = request.form.get('rating')
        file = request.files.get('profile_image')

        image_path = None
        filename = None

        if file and file.filename:
            filename = secure_filename(file.filename)
            upload_dir = os.path.join('static', 'uploads')
            os.makedirs(upload_dir, exist_ok=True)
            image_path = os.path.join(upload_dir, filename)
            file.save(image_path)

        # ✅ Use mysql.connector.connect instead of mysql.connect
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="flashyhotel"
        )
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO testimonials (customer_name, message, rating, profile_image, status)
            VALUES (%s, %s, %s, %s, 'pending')
        """, (name, message, rating, filename if file else None))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': 'Testimonial submitted successfully!'})

    except Exception as e:
        print("🔥 ERROR:", e)
        return jsonify({'success': False, 'message': 'Server error. Please try again later.'}), 500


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
            return redirect(url_for('main_routes.admin_login'))
        except Exception as e:
            flash(f'❌ Registration error: {e}', 'danger')

    return render_template('admin/admin_register.html')

# --- Admin Login ---
@bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admins WHERE username = %s", (username,))
        admin = cursor.fetchone()
        cursor.close()
        conn.close()

        if admin and check_password_hash(admin['password_hash'], password):
          admin_user = Admin(id=admin['id'], username=admin['username'])  # Create Admin object
          login_user(admin_user)

    # ✅ Add this line to fix your issue:
        session['admin_logged_in'] = True

        session['admin_id'] = admin['id'] 
        session['admin_username'] = admin['username']
        flash('✅ Logged in successfully.', 'success')
        return redirect(url_for('main_routes.admin_dashboard'))

    else:
            flash('❌ Invalid credentials.', 'danger')

    return render_template('admin/admin_login.html')

# --- Admin Logout ---
@bp.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('✅ Logged out successfully', 'success')
    return redirect(url_for('main_routes.admin_login'))

# --- Admin Dashboard ---
@bp.route('/admin/dashboard')
@login_required
def admin_dashboard():
    session.pop('just_logged_in', None) 
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM testimonials WHERE is_approved = FALSE ORDER BY id DESC")
    pending_testimonials = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/admin_dashboard.html', pending_testimonials=pending_testimonials)

# --- Approve Testimonial ---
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
    return redirect(url_for('main_routes.admin_dashboard'))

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
    return redirect(url_for('main_routes.admin_dashboard'))

# Route to handle booking form submission


@bp.route('/process_booking', methods=['POST'])
def process_booking():
    from app import flask_mail as mail
    data = request.form

    # Extract form data
    name = data.get('name')
    email = data.get('email')
    phone = data.get('phone')
    checkin = data.get('checkin')
    checkout = data.get('checkout')
    guests = data.get('guests')
    room_type = data.get('room')
    special = data.get('special')
    mpesa_number = data.get('mpesa_number')
    total_price = float(data.get('total_price'))

    # Step 1: Check if room is available
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="flashyhotel"
    )
    cursor = conn.cursor(dictionary=True)
    query = """
    SELECT COUNT(*) AS bookings 
    FROM bookings 
    WHERE room_type = %s 
      AND checkin < %s 
      AND checkout > %s 
      AND status = 'paid'
    """
    cursor.execute(query, (room_type, checkout, checkin))
    result = cursor.fetchone()

    MAX_ROOM_CAPACITY = 1  # Change this if more rooms are available
    if result['bookings'] >= MAX_ROOM_CAPACITY:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': 'Room not available for those dates.'})

    MAX_ROOM_CAPACITY = 1
    if result['bookings'] >= MAX_ROOM_CAPACITY:
      return jsonify({'success': False, 'message': 'Room not available for those dates.'})


    # Step 2: Initiate M-Pesa STK Push
    mpesa_response = initiate_mpesa_stk_push(mpesa_number, total_price)
    if not mpesa_response['success']:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': mpesa_response['message']})

    # Step 3: Save booking
    insert_query = """
    INSERT INTO bookings (name, email, phone, checkin, checkout, Guests, room_type, special_requests, price)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(insert_query, (
        name, email, phone, checkin, checkout, guests, room_type, special, total_price
    ))
    conn.commit()

    # Step 4: Send confirmation email
    try:
        msg = Message('Booking Confirmed - FlashyHotel',
                      sender='muetipatrick14@gmail.com',
                      recipients=[email])
        msg.body = f'''Hi {name},

Thank you for booking with FlashyHotel!

Your stay from {checkin} to {checkout} has been confirmed.
Room Type: {room_type}
Guests: {guests}
Total Paid: ${total_price}

We look forward to hosting you.

FlashyHotel Team
'''
        mail.send(msg)
    except Exception as e:
        print("Email error:", e)

    cursor.close()
    conn.close()

    return jsonify({'success': True})



def initiate_mpesa_stk_push(phone, amount):
    try:
        consumer_key = '7EdP2WZrOHZcg2B4A12ihPi6FP1lJWN9fXWkmKVCGe7KWiCw'
        consumer_secret = 'OlxRdAlAKDcKCWaqbOQk84g4ryAnn7HBJfZIaXhxTE65B1VWJ6TytGfln8Y28GuB'
        MPESA_SHORTCODE = '174379'
        passkey = 'bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919'
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = base64.b64encode((MPESA_SHORTCODE + passkey + timestamp).encode()).decode()

        # Step 1: Get access token
        access_url = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'
        auth = HTTPBasicAuth(consumer_key, consumer_secret)
        access_res = requests.get(access_url, auth=auth)
        print("Access Token Response:", access_res.text)

        if access_res.status_code != 200:
            return {"success": False, "message": "Failed to get access token."}

        access_token = access_res.json().get('access_token')
        if not access_token:
            return {"success": False, "message": "Access token not found in response."}

        # Step 2: Send STK Push
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        payload = {
            "BusinessShortCode": MPESA_SHORTCODE,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone,
            "PartyB": MPESA_SHORTCODE,
            "PhoneNumber": phone,
            "CallBackURL": "https://your-ngrok-url.ngrok.io/mpesa/callback",
            "AccountReference": "FlashyHotel",
            "TransactionDesc": "Hotel Booking"
        }

        stk_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
        res = requests.post(stk_url, headers=headers, json=payload)
        print("STK Push Response Text:", res.text)

        try:
            res_data = res.json()
        except Exception as e:
            return {"success": False, "message": f"Failed to parse response JSON: {e}"}

        if res_data.get("ResponseCode") == "0":
            print("STK push successful.")
            return {"success": True}
        else:
            return {"success": False, "message": res_data.get("errorMessage", "Payment request failed.")}

    except Exception as e:
        return {"success": False, "message": f"Exception during STK push: {str(e)}"}


@bp.route('/booking/confirm')
def confirm_booking():
    booking = session.get('pending_booking')
    if not booking:
        flash("No pending booking found.", "danger")
        return redirect(url_for('main_routes.booking'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO bookings (name, email, phone, checkin, checkout, guests, room_type, special_requests, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'confirmed')
    """, (
        booking['name'], booking['email'], booking['phone'],
        booking['checkin'], booking['checkout'],
        booking['guests'], booking['room_type'], booking['special']
    ))
    conn.commit()
    cursor.close()
    conn.close()

    # Send correct emails
    send_booking_confirmation(booking['name'], booking['email'], booking['room_type'], booking['checkin'], booking['checkout'])
    send_booking_confirmation("Hotel", "muetipatrick14@gmail.com", booking['room_type'], booking['checkin'], booking['checkout'])

    # Clear session
    session.pop('pending_booking', None)

    return render_template('booking.html', message="✅ Booking confirmed and payment received.")

from app.utils.email import send_email

@bp.route('/mpesa/callback', methods=['POST'])
def mpesa_callback():
    data = request.get_json()

    try:
        print("M-Pesa Callback Received:")
        print(json.dumps(data, indent=2))

        result_code = data['Body']['stkCallback']['ResultCode']
        metadata = data['Body']['stkCallback'].get('CallbackMetadata', {})

        if result_code == 0:
            amount = next((item['Value'] for item in metadata['Item'] if item['Name'] == 'Amount'), None)
            mpesa_receipt = next((item['Value'] for item in metadata['Item'] if item['Name'] == 'MpesaReceiptNumber'), None)
            phone_number = str(next((item['Value'] for item in metadata['Item'] if item['Name'] == 'PhoneNumber'), None))

            # ✅ Update the corresponding booking in DB as paid
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("SELECT * FROM bookings WHERE phone = %s AND status = 'pending'", (phone_number,))
            booking = cursor.fetchone()

            if booking:
                cursor.execute("UPDATE bookings SET status = 'paid', mpesa_receipt = %s WHERE phone = %s AND status = 'pending'", 
                               (mpesa_receipt, phone_number))
                connection.commit()

                # ✅ Send confirmation email to customer
                send_email(
                    to=booking['email'],
                    subject='Booking Confirmation - FlashyHotel',
                    body=f"Hi {booking['name']},\n\nYour booking has been successfully confirmed. We look forward to welcoming you!\n\nBooking Details:\nRoom: {booking['room']}\nCheck-in: {booking['checkin']}\nCheck-out: {booking['checkout']}\nAmount Paid: {amount}\n\nThank you!"
                )

                # ✅ Notify hotel via email
                send_email(
                    to='hotel@flashyhotel.com',
                    subject='New Booking Confirmed',
                    body=f"New paid booking:\n\nName: {booking['name']}\nPhone: {phone_number}\nEmail: {booking['email']}\nRoom: {booking['room']}\nDates: {booking['checkin']} to {booking['checkout']}\nGuests: {booking['guests']}\nSpecial: {booking['special']}\nAmount: {amount}\nReceipt: {mpesa_receipt}"
                )

            cursor.close()
            connection.close()

            return jsonify({"ResultCode": 0, "ResultDesc": "Callback processed successfully"})

        else:
            print("Payment failed")
            return jsonify({"ResultCode": 0, "ResultDesc": "Payment not completed"})

    except Exception as e:
        print("Callback error:", str(e))
        return jsonify({"ResultCode": 1, "ResultDesc": "Error processing callback"})

@bp.route('/check_payment_status', methods=['GET'])
def check_payment_status():
    phone = request.args.get('phone')

    if not phone:
        return jsonify({'success': False, 'message': 'Missing phone number'})

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT status FROM bookings WHERE phone = %s ORDER BY id DESC LIMIT 1", (phone,))
    result = cursor.fetchone()

    cursor.close()
    conn.close()

    if result:
        return jsonify({'success': True, 'status': result['status']})
    else:
        return jsonify({'success': False, 'message': 'Booking not found'})

@bp.route('/admin/promos', methods=['GET', 'POST'])
@login_required
def admin_promos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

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

import os
from werkzeug.utils import secure_filename
from flask import current_app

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


@bp.route('/admin/promos/delete/<int:id>', methods=['GET'])
@login_required  # Ensure only logged-in admins can access this
def delete_promo(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM promos WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('main_routes.admin_promos'))  # Redirect back to the list of promotions

@bp.route('/admin/bookings')
@login_required
def admin_bookings():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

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
    return redirect(url_for('main_routes.admin_bookings'))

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
    return redirect(url_for('main_routes.admin_bookings'))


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
    cursor = conn.cursor(dictionary=True)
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

@bp.route('/admin/news', methods=['GET', 'POST'])
def admin_news():
    if not session.get('admin_logged_in'):
        return redirect('/admin/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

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
