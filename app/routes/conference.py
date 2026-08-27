from flask import Blueprint, current_app, render_template, request, redirect, url_for, flash, session, jsonify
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
bp = Blueprint('conference_routes', __name__)


def format_phone(phone):
    """Normalize a Kenyan phone number for M-Pesa requests."""
    phone = re.sub(r'\D', '', phone or '')
    if phone.startswith('0'):
        return '254' + phone[1:]
    if phone.startswith('7') or phone.startswith('1'):
        return '254' + phone
    if phone.startswith('254'):
        return phone
    return phone


@bp.route('/conference', methods=['GET'])
def conference():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM conference_halls")
    conference_halls = cursor.fetchall()
    
    cursor.close()
    return render_template('conference.html', conference_halls=conference_halls)

@bp.route('/conference')
def conference_form():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM conference_halls")
    halls = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('conference_booking.html', halls=halls)

@bp.route('/conference/book/<int:hall_id>')
def conference_booking(hall_id):
    connection = get_db_connection()
    cursor = connection.cursor()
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
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM conference_bookings WHERE hall_id=%s AND event_date=%s AND status='paid'", (hall_id, date))
    exists = cursor.fetchone()
    cursor.close()
    conn.close()
    return jsonify({'available': not bool(exists)})


from flask import request, jsonify, current_app
import base64
import requests
import datetime
from requests.auth import HTTPBasicAuth


@bp.route('/conference/process_booking', methods=['POST'])
def process_conference_booking():
    data = request.form

    name = data.get('name')
    email = data.get('email')
    phone = data.get('phone')
    date = data.get('date')
    guests = data.get('guests')
    hall_id = data.get('hall_id')

    # Change this to the actual conference price when ready
    amount = 1

    # Format phone number
    phone = format_phone(phone)

    # ---------------------------------------
    # CHECK HALL AVAILABILITY
    # ---------------------------------------
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id
        FROM conference_bookings
        WHERE hall_id = %s
        AND event_date = %s
        AND status IN ('Pending', 'Confirmed')
        LIMIT 1
    """, (hall_id, date))

    exists = cursor.fetchone()

    if exists:
        cursor.close()
        conn.close()

        return jsonify({
            'success': False,
            'message': 'This hall is already booked for that date. Please choose another date or hall.'
        })

    # ---------------------------------------
    # INITIATE STK PUSH
    # ---------------------------------------
    response = initiate_conference_stk_push(
        phone,
        amount,
        hall_id,
        date
    )

    if not response.get('success'):
        cursor.close()
        conn.close()

        return jsonify({
            'success': False,
            'message': response.get(
                'message',
                'Failed to initiate M-Pesa payment.'
            )
        })

    checkout_request_id = response.get('CheckoutRequestID')

    if not checkout_request_id:
        cursor.close()
        conn.close()

        return jsonify({
            'success': False,
            'message': 'M-Pesa did not return a CheckoutRequestID.'
        })

    # ---------------------------------------
    # SAVE PENDING CONFERENCE BOOKING
    # ---------------------------------------
    cursor.execute("""
        INSERT INTO conference_bookings
        (
            hall_id,
            full_name,
            email,
            phone,
            guests,
            event_date,
            status,
            amount_paid,
            checkout_request_id
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            'Pending',
            0,
            %s
        )
    """, (
        hall_id,
        name,
        email,
        phone,
        guests,
        date,
        checkout_request_id
    ))

    conn.commit()

    cursor.close()
    conn.close()

    print("========================================")
    print("CONFERENCE PAYMENT INITIATED")
    print("Hall ID:", hall_id)
    print("Event Date:", date)
    print("CheckoutRequestID:", checkout_request_id)
    print("========================================")

    return jsonify({
        'success': True,
        'CheckoutRequestID': checkout_request_id,
        'message': 'M-Pesa payment request sent to your phone.'
    })


# ============================================================
# INITIATE CONFERENCE M-PESA STK PUSH
# ============================================================

def initiate_conference_stk_push(phone, amount, hall_id, date):
    try:

        # ---------------------------------------
        # GET M-PESA CONFIGURATION
        # ---------------------------------------
        consumer_key = current_app.config['MPESA_CONSUMER_KEY']
        consumer_secret = current_app.config['MPESA_CONSUMER_SECRET']
        shortcode = current_app.config['MPESA_SHORTCODE']
        passkey = current_app.config['MPESA_PASSKEY']
        token_url = current_app.config['MPESA_TOKEN_URL']
        payment_url = current_app.config['MPESA_PAYMENT_URL']

        # Use the conference callback URL
        callback_url = current_app.config['MPESA_CONFERENCE_CALLBACK_URL']

        # ---------------------------------------
        # GENERATE TIMESTAMP
        # ---------------------------------------
        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')

        # ---------------------------------------
        # GENERATE PASSWORD
        # ---------------------------------------
        data_to_encode = (
            shortcode +
            passkey +
            timestamp
        )

        password = base64.b64encode(
            data_to_encode.encode()
        ).decode()

        # ---------------------------------------
        # GET ACCESS TOKEN
        # ---------------------------------------
        token_response = requests.get(
            token_url,
            auth=HTTPBasicAuth(
                consumer_key,
                consumer_secret
            )
        )

        print("Conference M-Pesa Token Response:")
        print(token_response.text)

        if token_response.status_code != 200:
            return {
                "success": False,
                "message": "Failed to obtain M-Pesa access token."
            }

        token_data = token_response.json()

        access_token = token_data.get('access_token')

        if not access_token:
            return {
                "success": False,
                "message": "M-Pesa access token was not returned."
            }

        # ---------------------------------------
        # STK PUSH PAYLOAD
        # ---------------------------------------
        payload = {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone,
            "PartyB": shortcode,
            "PhoneNumber": phone,
            "CallBackURL": callback_url,
            "AccountReference": f"Hall-{hall_id}",
            "TransactionDesc": f"Conference for {date}"
        }

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        print("========================================")
        print("CONFERENCE STK PUSH")
        print("Phone:", phone)
        print("Amount:", amount)
        print("Hall:", hall_id)
        print("Date:", date)
        print("Callback URL:", callback_url)
        print("========================================")

        # ---------------------------------------
        # SEND STK PUSH
        # ---------------------------------------
        response = requests.post(
            payment_url,
            json=payload,
            headers=headers
        )

        print("Conference STK Response:")
        print(response.text)

        try:
            response_data = response.json()
        except ValueError:
            return {
                "success": False,
                "message": "Invalid response received from M-Pesa."
            }

        # ---------------------------------------
        # CHECK RESPONSE
        # ---------------------------------------
        if (
            response.status_code == 200
            and response_data.get('ResponseCode') == '0'
        ):

            print("Conference STK Push successful.")

            return {
                "success": True,
                "CheckoutRequestID": response_data.get(
                    "CheckoutRequestID"
                ),
                "MerchantRequestID": response_data.get(
                    "MerchantRequestID"
                )
            }

        return {
            "success": False,
            "message": response_data.get(
                'errorMessage',
                response_data.get(
                    'CustomerMessage',
                    'M-Pesa STK Push failed.'
                )
            )
        }

    except Exception as e:

        print("Conference STK Push Error:")
        print(str(e))

        return {
            "success": False,
            "message": f"Error processing M-Pesa payment: {str(e)}"
        }


# ============================================================
# CONFERENCE M-PESA CALLBACK
# ============================================================

@bp.route('/mpesa/conference-callback', methods=['POST'])
def conference_mpesa_callback():

    conn = None
    cursor = None

    try:

        data = request.get_json()

        print("========================================")
        print("CONFERENCE M-PESA CALLBACK")
        print("========================================")
        print(data)

        if not data:
            return jsonify({
                "ResultCode": 1,
                "ResultDesc": "No callback data received"
            })

        stk = data.get("Body", {}).get("stkCallback", {})

        result_code = stk.get("ResultCode")
        result_description = stk.get("ResultDesc")
        checkout_id = stk.get("CheckoutRequestID")

        print("Result Code:", result_code)
        print("Result Description:", result_description)
        print("Checkout Request ID:", checkout_id)

        if not checkout_id:
            return jsonify({
                "ResultCode": 1,
                "ResultDesc": "CheckoutRequestID missing"
            })

        # ---------------------------------------
        # CONNECT TO DATABASE
        # ---------------------------------------
        conn = get_db_connection()
        cursor = conn.cursor()

        # ---------------------------------------
        # FIND CONFERENCE BOOKING
        # ---------------------------------------
        cursor.execute("""
            SELECT
                id,
                hall_id,
                full_name,
                email,
                phone,
                guests,
                event_date,
                status,
                amount_paid
            FROM conference_bookings
            WHERE checkout_request_id = %s
            LIMIT 1
        """, (checkout_id,))

        booking = cursor.fetchone()

        if not booking:

            print(
                "Conference booking not found:",
                checkout_id
            )

            cursor.close()
            conn.close()

            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Conference booking not found"
            })

        booking_id = booking[0]
        hall_id = booking[1]
        name = booking[2]
        email = booking[3]
        phone = booking[4]
        guests = booking[5]
        event_date = booking[6]
        current_status = booking[7]

        # ---------------------------------------
        # PAYMENT SUCCESSFUL
        # ---------------------------------------
        if result_code == 0:

            print("CONFERENCE PAYMENT SUCCESSFUL")

            metadata = (
                stk.get("CallbackMetadata", {})
                .get("Item", [])
            )

            amount_paid = next(
                (
                    item.get("Value")
                    for item in metadata
                    if item.get("Name") == "Amount"
                ),
                0
            )

            receipt_number = next(
                (
                    item.get("Value")
                    for item in metadata
                    if item.get("Name") == "MpesaReceiptNumber"
                ),
                None
            )

            mpesa_phone = next(
                (
                    item.get("Value")
                    for item in metadata
                    if item.get("Name") == "PhoneNumber"
                ),
                None
            )

            print("Amount Paid:", amount_paid)
            print("M-Pesa Receipt:", receipt_number)
            print("M-Pesa Phone:", mpesa_phone)

            # ---------------------------------------
            # CHECK HALL AVAILABILITY AGAIN
            # ---------------------------------------
            cursor.execute("""
                SELECT id
                FROM conference_bookings
                WHERE hall_id = %s
                AND event_date = %s
                AND status = 'Confirmed'
                AND id != %s
                LIMIT 1
            """, (
                hall_id,
                event_date,
                booking_id
            ))

            conflict = cursor.fetchone()

            if conflict:

                print(
                    "HALL IS NO LONGER AVAILABLE."
                )

                cursor.execute("""
                    UPDATE conference_bookings
                    SET status = 'Room Unavailable'
                    WHERE id = %s
                """, (booking_id,))

                conn.commit()

                cursor.close()
                conn.close()

                return jsonify({
                    "ResultCode": 0,
                    "ResultDesc":
                        "Payment received but hall is no longer available"
                })

            # ---------------------------------------
            # CONFIRM CONFERENCE BOOKING
            # ---------------------------------------
            cursor.execute("""
                UPDATE conference_bookings
                SET
                    status = 'Confirmed',
                    amount_paid = %s
                WHERE id = %s
            """, (
                amount_paid,
                booking_id
            ))

            conn.commit()

            print(
                "CONFERENCE BOOKING CONFIRMED:",
                booking_id
            )

            cursor.close()
            conn.close()

            # ---------------------------------------
            # CUSTOMER EMAIL
            # ---------------------------------------
            try:

                send_booking_confirmation(
                    name,
                    email,
                    f"Conference Hall {hall_id}",
                    event_date,
                    event_date
                )

            except Exception as email_error:

                print(
                    "Conference customer email error:",
                    email_error
                )

            # ---------------------------------------
            # RETURN SUCCESS TO SAFARICOM
            # ---------------------------------------
            return jsonify({
                "ResultCode": 0,
                "ResultDesc":
                    "Conference payment processed successfully"
            })

        # ---------------------------------------
        # PAYMENT FAILED / CANCELLED
        # ---------------------------------------
        else:

            print("CONFERENCE PAYMENT FAILED")
            print("Result Code:", result_code)
            print(
                "Result Description:",
                result_description
            )

            cursor.execute("""
                UPDATE conference_bookings
                SET status = 'Failed'
                WHERE id = %s
            """, (booking_id,))

            conn.commit()

            cursor.close()
            conn.close()

            return jsonify({
                "ResultCode": 0,
                "ResultDesc":
                    "Conference payment failure received"
            })

    except Exception as e:

        print("========================================")
        print("CONFERENCE CALLBACK ERROR")
        print("========================================")
        print(str(e))

        try:
            if conn:
                conn.rollback()

            if cursor:
                cursor.close()

            if conn:
                conn.close()

        except Exception:
            pass

        return jsonify({
            "ResultCode": 1,
            "ResultDesc":
                "Conference callback processing failed"
        })