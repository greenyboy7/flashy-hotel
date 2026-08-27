# 🌴 Coral Crest Hotel

A modern full-stack hotel booking and management system built for **Coral Crest Hotel**. The system provides an online platform where guests can explore rooms, make bookings, submit testimonials, view hotel services, and make payments through M-Pesa.

It also includes an administrative dashboard for managing bookings, rooms, promotions, testimonials, conference bookings, and other hotel operations.

## ✨ Features

### 👤 Guest Features
- Browse available hotel rooms
- View room details and prices
- Make room reservations
- M-Pesa payment integration
- Conference hall booking
- View hotel services and facilities
- Food and drinks menu
- Gallery
- Promotions and special offers
- Submit testimonials and ratings
- Contact the hotel

### 🔐 Admin Features
- Secure administrator login
- Admin dashboard
- Manage hotel bookings
- Manage conference bookings
- Confirm and delete bookings
- Manage promotions
- Manage testimonials
- Manage hotel news
- View customer information
- Manage hotel content

### 💳 Payment Integration
- M-Pesa STK Push
- Payment status tracking
- Booking confirmation after successful payment
- M-Pesa callback handling

## 🛠️ Technologies Used

### Frontend
- HTML5
- CSS3
- JavaScript
- Font Awesome

### Backend
- Python
- Flask

### Database
- PostgreSQL

### Other Technologies
- M-Pesa Daraja API
- Flask-Mail
- Git & GitHub
- Python Virtual Environment

## 📁 Project Structure

```text
Coral Crest Hotel/
│
├── app/
│   ├── routes/
│   │   ├── admin.py
│   │   ├── auth.py
│   │   ├── booking.py
│   │   ├── conference.py
│   │   ├── main.py
│   │   ├── menu.py
│   │   ├── payments.py
│   │   ├── promos.py
│   │   ├── rooms.py
│   │   └── testimonials.py
│   │
│   ├── static/
│   │   ├── images/
│   │   ├── js/
│   │   ├── styles/
│   │   └── uploads/
│   │
│   ├── templates/
│   │   ├── admin/
│   │   └── ...
│   │
│   ├── config.py
│   ├── db.py
│   ├── models.py
│   └── mpesa.py
│
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── README.md