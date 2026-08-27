from flask import Blueprint, request, jsonify, render_template, current_app
from datetime import datetime
import base64
import json
import requests
from requests.auth import HTTPBasicAuth

from app.db import get_db_connection


bp = Blueprint('booking_routes', __name__)


# ============================================================
# BOOKING PAGE
# ============================================================

@bp.route('/booking')
def booking():
    return render_template('booking.html')


# ============================================================
# CALCULATE ROOM PRICE
# ============================================================

def calculate_price(room, checkin, checkout):

    checkin_date = datetime.strptime(checkin, '%Y-%m-%d').date()
    checkout_date = datetime.strptime(checkout, '%Y-%m-%d').date()

    nights = (checkout_date - checkin_date).days

    if nights <= 0:
        return 0

    prices = {
        'single': 1,
        'double': 1,
        'suite': 1
    }

    price_per_night = prices.get(room.lower(), 1)

    return price_per_night * nights


# ============================================================
# FORMAT PHONE NUMBER
# ============================================================

def format_phone(phone):

    phone = phone.strip()

    if phone.startswith("0"):
        return "254" + phone[1:]

    if phone.startswith("+254"):
        return phone[1:]

    if phone.startswith("254"):
        return phone

    raise ValueError("Invalid Kenyan phone number.")


# ============================================================
# INITIATE M-PESA STK PUSH
# ============================================================

def initiate_mpesa_stk_push(phone, amount):

    try:

        phone = format_phone(phone)

        consumer_key = current_app.config['MPESA_CONSUMER_KEY']
        consumer_secret = current_app.config['MPESA_CONSUMER_SECRET']
        shortcode = current_app.config['MPESA_SHORTCODE']
        passkey = current_app.config['MPESA_PASSKEY']
        callback_url = current_app.config['MPESA_CALLBACK_URL']

        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')

        password_string = shortcode + passkey + timestamp

        password = base64.b64encode(
            password_string.encode()
        ).decode()

        # ----------------------------------------------------
        # GET ACCESS TOKEN
        # ----------------------------------------------------

        access_url = (
            'https://sandbox.safaricom.co.ke/'
            'oauth/v1/generate?grant_type=client_credentials'
        )

        auth = HTTPBasicAuth(
            consumer_key,
            consumer_secret
        )

        access_response = requests.get(
            access_url,
            auth=auth,
            timeout=30
        )

        print("ACCESS TOKEN RESPONSE:", access_response.text)

        if access_response.status_code != 200:

            return {
                "success": False,
                "message": "Failed to obtain M-Pesa access token."
            }

        access_token = access_response.json().get(
            "access_token"
        )

        if not access_token:

            return {
                "success": False,
                "message": "Access token was not returned."
            }

        # ----------------------------------------------------
        # STK PUSH
        # ----------------------------------------------------

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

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

            "AccountReference": "CoralCrestHotel",

            "TransactionDesc": "Hotel Booking"
        }

        print("\n======================================")
        print("M-PESA STK REQUEST")
        print("======================================")
        print("PHONE:", phone)
        print(json.dumps(payload, indent=4))

        stk_url = (
            "https://sandbox.safaricom.co.ke/"
            "mpesa/stkpush/v1/processrequest"
        )

        response = requests.post(
            stk_url,
            json=payload,
            headers=headers,
            timeout=30
        )

        print("\nSTK RESPONSE:")
        print(response.text)

        response_data = response.json()

        if response_data.get("ResponseCode") == "0":

            checkout_id = response_data.get(
                "CheckoutRequestID"
            )

            merchant_id = response_data.get(
                "MerchantRequestID"
            )

            print("STK PUSH SUCCESSFUL")
            print("CHECKOUT ID:", checkout_id)
            print("MERCHANT ID:", merchant_id)

            return {

                "success": True,

                "CheckoutRequestID": checkout_id,

                "MerchantRequestID": merchant_id
            }

        return {

            "success": False,

            "message": response_data.get(
                "errorMessage",
                response_data.get(
                    "CustomerMessage",
                    "M-Pesa STK Push failed."
                )
            )
        }

    except Exception as e:

        print("STK PUSH ERROR:", str(e))

        return {

            "success": False,

            "message": str(e)
        }


# ============================================================
# START ROOM BOOKING
# ============================================================

@bp.route('/book', methods=['POST'])
def book():

    connection = None
    cursor = None

    try:

        data = request.form

        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        room = data.get('room_type')
        checkin = data.get('checkin')
        checkout = data.get('checkout')
        guests = data.get('guests')
        special = data.get(
            'special_requests',
            ''
        )

        # ----------------------------------------------------
        # VALIDATION
        # ----------------------------------------------------

        if not all([
            name,
            email,
            phone,
            room,
            checkin,
            checkout,
            guests
        ]):

            return jsonify({
                "success": False,
                "message": "Please fill in all required fields."
            }), 400

        # ----------------------------------------------------
        # CALCULATE PRICE
        # ----------------------------------------------------

        amount = calculate_price(
            room,
            checkin,
            checkout
        )

        if amount <= 0:

            return jsonify({
                "success": False,
                "message": "Invalid check-in or check-out dates."
            }), 400

        # ----------------------------------------------------
        # DATABASE
        # ----------------------------------------------------

        connection = get_db_connection()

        cursor = connection.cursor()

        # ----------------------------------------------------
        # CHECK ROOM AVAILABILITY
        #
        # Confirmed bookings block the room.
        # Pending bookings also temporarily block it.
        # ----------------------------------------------------

        cursor.execute("""
            SELECT id
            FROM bookings
            WHERE room_type = %s
            AND status IN ('pending', 'confirmed', 'Confirmed')
            AND checkin < %s
            AND checkout > %s
            LIMIT 1
        """, (
            room,
            checkout,
            checkin
        ))

        conflict = cursor.fetchone()

        if conflict:

            return jsonify({
                "success": False,
                "message": "Room is already booked for the selected dates "
                "Please try different dates."
            }), 409

        # ----------------------------------------------------
        # M-PESA STK PUSH
        # ----------------------------------------------------

        stk_response = initiate_mpesa_stk_push(
            phone,
            amount
        )

        print("\nSTK RESPONSE:", stk_response)

        if not stk_response.get("success"):

            return jsonify({
                "success": False,
                "message": stk_response.get(
                    "message",
                    "Failed to initiate payment."
                )
            }), 400

        checkout_id = stk_response.get(
            "CheckoutRequestID"
        )

        merchant_id = stk_response.get(
            "MerchantRequestID"
        )

        if not checkout_id:

            return jsonify({
                "success": False,
                "message": "M-Pesa did not return a CheckoutRequestID."
            }), 500

        # ----------------------------------------------------
        # SAVE PAYMENT AS PENDING
        # ----------------------------------------------------

        cursor.execute("""
            INSERT INTO pending_payments (
                checkout_request_id,
                merchant_request_id,
                name,
                email,
                phone,
                room_type,
                checkin,
                checkout,
                guests,
                special_requests,
                price,
                status
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, 'pending'
            )
        """, (
            checkout_id,
            merchant_id,
            name,
            email,
            format_phone(phone),
            room,
            checkin,
            checkout,
            guests,
            special,
            amount
        ))

        connection.commit()

        print("PAYMENT SAVED AS PENDING")
        print("CHECKOUT ID:", checkout_id)

        return jsonify({

            "success": True,

            "message":
                "Payment request sent to your phone.",

            "checkout_id":
                checkout_id

        })

    except Exception as e:

        print("\n======================================")
        print("BOOKING ERROR")
        print("======================================")
        print(str(e))

        if connection:
            connection.rollback()

        return jsonify({

            "success": False,

            "message":
                "Error processing booking: " + str(e)

        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ============================================================
# BOOKING CONFIRMATION PAGE
# ============================================================

@bp.route('/booking/confirm')
def confirm_booking():

    return render_template(
        'booking.html',
        message=(
            "✅ Payment successful! "
            "Your booking has been confirmed. "
            "Thank you for choosing Coral Crest Hotel."
        )
    )