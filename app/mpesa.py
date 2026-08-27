# app/mpesa.py
import base64
import requests
import datetime
from flask import current_app  
current_time = datetime.datetime.now()


def get_mpesa_token():
    token_url = current_app.config['MPESA_TOKEN_URL']
    consumer_key = current_app.config['MPESA_CONSUMER_KEY']
    consumer_secret = current_app.config['MPESA_CONSUMER_SECRET']

    response = requests.get(
        token_url,
        auth=(consumer_key, consumer_secret),
        timeout=30
    )
    response.raise_for_status()
    return response.json().get('access_token')


def lipa_na_mpesa(phone_number, amount):
    access_token = get_mpesa_token()

    if access_token is None:
        return {"error": "Failed to get access token"}

    business_short_code = current_app.config['MPESA_SHORTCODE']
    passkey = current_app.config['MPESA_PASSKEY']
    payment_url = current_app.config['MPESA_PAYMENT_URL']
    callback_url = current_app.config['MPESA_CALLBACK_URL']

    # Generate password
    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    data_to_encode = business_short_code + passkey + timestamp
    password = base64.b64encode(data_to_encode.encode()).decode()

    # Create payment payload
    payload = {
        "BusinessShortCode": business_short_code,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone_number,
        "PartyB": business_short_code,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_url,
        "AccountReference": "CoralCrest",
        "TransactionDesc": "Hotel Booking Payment"
    }

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    # Make payment request
    response = requests.post(
        payment_url,
        json=payload,
        headers=headers
    )

    return response.json()