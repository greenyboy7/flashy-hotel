
from flask_mail import Message


def send_booking_confirmation(
    name,
    email,
    room,
    checkin,
    checkout,
    guests,
    price,
    receipt=None
):
    from app import flask_mail

    msg = Message(
        subject="Booking Confirmation - Coral Crest Hotel",
        recipients=[email]
    )

    msg.body = f"""
Hi {name},

Thank you for booking with Coral Crest Hotel!

Your booking has been successfully confirmed.

BOOKING DETAILS
-------------------------
Room Type: {room}
Check-in: {checkin}
Check-out: {checkout}
Guests: {guests}
Amount Paid: Ksh. {price}
M-Pesa Receipt: {receipt if receipt else "N/A"}

We look forward to welcoming you to Coral Crest Hotel.

Warm regards,
Coral Crest Hotel Team
Please don't reply to this email. If you have any questions or need assistance, contact us at +254798912653
"""

    flask_mail.send(msg)


def send_email(to, subject, body):
    from app import flask_mail

    msg = Message(
        subject=subject,
        recipients=[to],
        body=body
    )

    flask_mail.send(msg)

