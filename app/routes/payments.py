import email

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
import flask_mail
from werkzeug.utils import secure_filename
import os
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from app.models import Admin
from app.db import get_db_connection
from flask_mail import Message
from app.utils import email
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
bp = Blueprint('payments_routes', __name__)



@bp.route('/mpesa/callback', methods=['POST'])
def mpesa_callback():

    conn = None
    cursor = None

    try:
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "ResultCode": 1,
                "ResultDesc": "No JSON received"
            }), 400

        stk = data.get("Body", {}).get("stkCallback", {})

        checkout_id = stk.get("CheckoutRequestID")
        merchant_id = stk.get("MerchantRequestID")
        result_code = stk.get("ResultCode")
        result_desc = stk.get("ResultDesc")

        if not checkout_id:
            return jsonify({
                "ResultCode": 1,
                "ResultDesc": "CheckoutRequestID missing"
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        # -----------------------------------------
        # FIND PENDING PAYMENT
        # -----------------------------------------

        cursor.execute("""
            SELECT
                id,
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
            FROM pending_payments
            WHERE checkout_request_id = %s
            LIMIT 1
        """, (checkout_id,))

        payment = cursor.fetchone()

        if not payment:
            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Payment record not found"
            }), 200

        # -----------------------------------------
        # PAYMENT SUCCESSFUL
        # -----------------------------------------

        if int(result_code) == 0:

            # Get M-Pesa metadata
            metadata = stk.get(
                "CallbackMetadata",
                {}
            ).get("Item", [])

            receipt = None
            amount = None

            for item in metadata:

                item_name = item.get("Name")
                item_value = item.get("Value")

                if item_name == "Amount":
                    amount = item_value

                elif item_name == "MpesaReceiptNumber":
                    receipt = item_value

            # -----------------------------------------
            # UPDATE PENDING PAYMENT
            # -----------------------------------------

            cursor.execute("""
                UPDATE pending_payments
                SET status = 'paid'
                WHERE checkout_request_id = %s
            """, (checkout_id,))

            # -----------------------------------------
            # CREATE BOOKING
            # -----------------------------------------

            cursor.execute("""
                INSERT INTO bookings (
                    name,
                    email,
                    phone,
                    room_type,
                    checkin,
                    checkout,
                    guests,
                    special_requests,
                    price,
                    status,
                    created_at
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, NOW()
                )
                RETURNING id
            """, (
                payment["name"],
                payment["email"],
                payment["phone"],
                payment["room_type"],
                payment["checkin"],
                payment["checkout"],
                payment["guests"],
                payment["special_requests"],
                payment["price"],
                "confirmed"
            ))

            booking = cursor.fetchone()

            # -----------------------------------------
            # COMMIT DATABASE CHANGES
            # -----------------------------------------

            conn.commit()

            # -----------------------------------------
            # SEND CONFIRMATION EMAIL
            # -----------------------------------------

            try:

               

                send_booking_confirmation(
                    name=payment["name"],
                    email=payment["email"],
                    room=payment["room_type"],
                    checkin=payment["checkin"],
                    checkout=payment["checkout"],
                    guests=payment["guests"],
                    price=payment["price"],
                    receipt=receipt
                )

                print(
                    f"Booking confirmation email sent to "
                    f"{payment['email']}"
                )

            except Exception as email_error:

                print(
                    f"Booking created, but email failed: "
                    f"{email_error}"
                )

            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Payment processed successfully"
            }), 200

        # -----------------------------------------
        # PAYMENT FAILED / CANCELLED
        # -----------------------------------------

        else:

            cursor.execute("""
                UPDATE pending_payments
                SET status = 'failed'
                WHERE checkout_request_id = %s
            """, (checkout_id,))

            conn.commit()

            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Payment failure recorded"
            }), 200

    except Exception as e:

        print("Callback error:", str(e))

        if conn:
            conn.rollback()

        return jsonify({
            "ResultCode": 1,
            "ResultDesc": "Callback processing failed"
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()



# ============================================================
# CHECK ROOM PAYMENT STATUS
# ============================================================

@bp.route('/check_payment_status', methods=['GET'])
def check_payment_status():

    checkout_id = request.args.get('checkout_id')

    print("\n======================================")
    print("CHECKING PAYMENT STATUS")
    print("CHECKOUT ID:", checkout_id)
    print("======================================")

    if not checkout_id:
        return jsonify({
            "success": False,
            "status": "error",
            "message": "Missing checkout ID"
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # =====================================================
        # 1. GET PAYMENT FROM pending_payments
        # =====================================================

        cursor.execute("""
            SELECT
                id,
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
            FROM pending_payments
            WHERE checkout_request_id = %s
            LIMIT 1
        """, (checkout_id,))

        payment = cursor.fetchone()

        print("RAW PAYMENT RECORD:", payment)

        if payment is None:

            print("❌ PAYMENT NOT FOUND")

            return jsonify({
                "success": False,
                "status": "not_found",
                "message": "Payment record not found."
            }), 404

        # Because your cursor returns RealDictRow
        payment_id = payment["id"]
        payment_status = payment["status"]

        print("PAYMENT ID:", payment_id)
        print("PAYMENT STATUS:", payment_status)

        if payment_status:
            payment_status = str(payment_status).lower().strip()
        else:
            payment_status = "pending"

        # =====================================================
        # 2. PAYMENT FAILED
        # =====================================================

        if payment_status in [
            "failed",
            "cancelled",
            "canceled",
            "expired"
        ]:

            print("❌ PAYMENT FAILED:", payment_status)

            conn.close()

            return jsonify({
                "success": True,
                "status": payment_status
            })

        # =====================================================
        # 3. PAYMENT STILL PENDING
        # =====================================================

        if payment_status != "paid":

            print("⏳ PAYMENT STILL PENDING")

            conn.close()

            return jsonify({
                "success": True,
                "status": "pending"
            })

        # =====================================================
        # 4. PAYMENT IS PAID
        # =====================================================

        print("\n======================================")
        print("✅ PAYMENT IS PAID")
        print("======================================")

        # =====================================================
        # 5. CHECK IF BOOKING ALREADY EXISTS
        # =====================================================

        cursor.execute("""
            SELECT id, status
            FROM bookings
            WHERE email = %s
              AND phone = %s
              AND room_type = %s
              AND checkin = %s
              AND checkout = %s
            LIMIT 1
        """, (
            payment["email"],
            payment["phone"],
            payment["room_type"],
            payment["checkin"],
            payment["checkout"]
        ))

        existing_booking = cursor.fetchone()

        # =====================================================
        # 6. BOOKING ALREADY CREATED
        # =====================================================

        if existing_booking:

            print("✅ BOOKING ALREADY EXISTS")
            print("BOOKING:", existing_booking)

            conn.close()

            return jsonify({
                "success": True,
                "status": "paid",
                "booking_id": existing_booking["id"]
            })

        # =====================================================
        # 7. CREATE BOOKING
        # =====================================================

        print("\n======================================")
        print("📝 CREATING BOOKING")
        print("======================================")

        cursor.execute("""
            INSERT INTO bookings (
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
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                'confirmed'
            )
            RETURNING id
        """, (
            payment["name"],
            payment["email"],
            payment["phone"],
            payment["room_type"],
            payment["checkin"],
            payment["checkout"],
            payment["guests"],
            payment["special_requests"],
            payment["price"]
        ))

        booking = cursor.fetchone()

        booking_id = booking["id"]

        print("✅ BOOKING CREATED")
        print("BOOKING ID:", booking_id)

        # =====================================================
        # 8. COMMIT
        # =====================================================

        conn.commit()

        print("✅ DATABASE COMMIT SUCCESSFUL")

        # =====================================================
        # 9. RETURN PAID
        # =====================================================

        return jsonify({
            "success": True,
            "status": "paid",
            "booking_id": booking_id
        })

    except Exception as e:

        print("\n======================================")
        print("❌ PAYMENT STATUS ERROR")
        print("======================================")
        print("ERROR TYPE:", type(e))
        print("ERROR:", str(e))

        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "status": "error",
            "message": str(e)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()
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

    conn = get_db_connection()
    cursor = conn.cursor()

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
        phone = "254" + phone[1:]

    elif phone.startswith("+254"):
        phone = phone.replace("+", "")

    elif phone.startswith("254"):
        pass

    else:
        return {
        "success": False,
        "message": "Invalid phone format."
    }

    print(phone)