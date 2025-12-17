document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('booking-form');
    const checkin = document.getElementById('checkin');
    const checkout = document.getElementById('checkout');
    const room = document.getElementById('room');
    const priceDisplay = document.getElementById('price-display');

    const paymentPopup = document.getElementById('payment-popup');
    const payNowBtn = document.getElementById('pay-now');
    const cancelPayment = document.getElementById('cancel-payment');
    const popupPrice = document.getElementById('popup-price');
    const mpesaNumber = document.getElementById('mpesa-number');

    const loadingOverlay = document.getElementById("loadingOverlay");
    const waitingOverlay = document.getElementById("payment-waiting-overlay");

    let totalPrice = 0;

    const roomPrices = {
        deluxe: 120,
        standard: 80,
        suite: 150
    };

    checkin.addEventListener('change', updatePrice);
    checkout.addEventListener('change', updatePrice);
    room.addEventListener('change', updatePrice);

    function updatePrice() {
        const checkinDate = new Date(checkin.value);
        const checkoutDate = new Date(checkout.value);
        const nights = (checkoutDate - checkinDate) / (1000 * 3600 * 24);
        if (nights >= 1) {
            const pricePerNight = roomPrices[room.value];
            totalPrice = nights * pricePerNight;
            priceDisplay.textContent = `Total Price: $${totalPrice.toFixed(2)} for ${nights} night(s)`;
        } else {
            priceDisplay.textContent = "Select valid check-in and check-out dates.";
        }
    }

    form.addEventListener('submit', function (e) {
        e.preventDefault(); // Prevent direct form submission

        if (!form.checkValidity()) {
            alert("Please fill out all fields correctly.");
            return;
        }

        popupPrice.textContent = `$${totalPrice.toFixed(2)}`;
        paymentPopup.style.display = 'flex';
    });

    cancelPayment.addEventListener('click', function () {
        paymentPopup.style.display = 'none';
    });

    payNowBtn.addEventListener('click', function () {
        const phone = mpesaNumber.value.trim();
        if (!phone || phone.length < 10) {
            alert("Enter a valid M-Pesa number.");
            return;
        }

        // Hide payment popup and show waiting screen
        paymentPopup.style.display = 'none';
        waitingOverlay.style.display = 'flex';

        const formData = new FormData(form);
        formData.append('mpesa_number', phone);
        formData.append('total_price', totalPrice);

        fetch('/process_booking', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            console.log("Booking response:", data); // Debug log

            if (data.success) {
                const phone = formData.get('phone');

                // Poll for payment confirmation
                const interval = setInterval(() => {
                    fetch(`/check_payment_status?phone=${phone}`)
                        .then(res => res.json())
                        .then(statusData => {
                            if (statusData.success && statusData.status === 'paid') {
                                clearInterval(interval);
                                waitingOverlay.style.display = 'none';
                                alert("Payment successful! Booking confirmed.");
                                window.location.reload();
                            }
                        }).catch(err => {
                            console.error("Error checking payment status", err);
                            clearInterval(interval);
                            waitingOverlay.style.display = 'none';
                            alert("Error checking payment status.");
                        });
                }, 4000);

            } else {
                console.warn("Booking failed:", data.message);
                waitingOverlay.style.display = 'none';
                paymentPopup.style.display = 'flex'; // Show payment again
                alert("Payment failed: " + data.message);
            }
        })
        .catch(err => {
            console.error("Fetch error:", err);
            waitingOverlay.style.display = 'none';
            paymentPopup.style.display = 'flex';
            alert("An error occurred while processing your request.");
        });
    });
});



