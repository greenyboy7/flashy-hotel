# app/mpesa.py
import base64
import requests
import datetime
from flask import current_app  # ✅ this was missing!
current_time = datetime.datetime.now()
def lipa_na_mpesa(phone_number, amount):
    access_token = get_mpesa_token() 
    if access_token is None:
        return {"error": "Failed to get access token"}
    consumer_key = current_app.config['MPESA_CONSUMER_KEY']
    consumer_secret = current_app.config['MPESA_CONSUMER_SECRET']
    business_short_code = current_app.config['MPESA_SHORTCODE']
    passkey = current_app.config['MPESA_PASSKEY']
    access_token_url = current_app.config['MPESA_TOKEN_URL']
    payment_url = current_app.config['MPESA_PAYMENT_URL']
    callback_url = current_app.config['MPESA_CALLBACK_URL']

    # Step 1: Get access token
    response = requests.get(access_token_url, auth=(consumer_key, consumer_secret))
    access_token = response.json().get('access_token')

    # Step 2: Generate password
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    data_to_encode = business_short_code + passkey + timestamp
    password = base64.b64encode(data_to_encode.encode()).decode()

    # Step 3: Create payment payload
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
        "AccountReference": "FlashyHotel",
        "TransactionDesc": "Hotel Booking Payment"
    }

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    # Step 4: Make payment request
    response = requests.post(payment_url, json=payload, headers=headers)
    return response.json()
def get_mpesa_token():
    consumer_key = current_app.config['MPESA_CONSUMER_KEY']
    consumer_secret = current_app.config['MPESA_CONSUMER_SECRET']
    access_token_url = current_app.config['MPESA_TOKEN_URL']

    # Request to get the token
    response = requests.get(access_token_url, auth=(consumer_key, consumer_secret))
    
    if response.status_code == 200:
        access_token = response.json().get('access_token')
        return access_token
    else:
        # Handle error if unable to fetch token (e.g. log the error)
        return None
