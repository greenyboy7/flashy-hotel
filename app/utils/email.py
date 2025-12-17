from flask_mail import Message

def send_booking_confirmation(name, email, room, checkin, checkout):
    from app import flask_mail  # ✅ Import inside the function to prevent circular import

    msg = Message(
        subject="Booking Confirmation - FlashyHotel",
        recipients=[email],
        body=f"""
Hi {name},

Thank you for booking with FlashyHotel!

Here are your booking details:
- Room Type: {room}
- Check-in Date: {checkin}
- Check-out Date: {checkout}

We’re excited to host you!

Warm regards,  
FlashyHotel Team
"""
    )
    flask_mail.send(msg)
def send_email(to, subject, body):
    from app import flask_mail
    from flask_mail import Message

    msg = Message(subject=subject, recipients=[to], body=body)
    flask_mail.send(msg)

