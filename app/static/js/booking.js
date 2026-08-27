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

    const waitingOverlay = document.getElementById('payment-waiting-overlay');

    let totalPrice = 0;

    const roomPrices = {
        deluxe: 1,
        standard: 1,
        suite: 1
    };

    // ==========================================
    // SAFETY CHECK
    // ==========================================

    if (!form) {
        console.error("Booking form not found.");
        return;
    }

    if (!paymentPopup) {
        console.error("Payment popup not found.");
        return;
    }

    if (!payNowBtn) {
        console.error("Pay Now button not found.");
        return;
    }

    // ==========================================
    // UPDATE PRICE
    // ==========================================

    checkin.addEventListener('change', updatePrice);
    checkout.addEventListener('change', updatePrice);
    room.addEventListener('change', updatePrice);

    function updatePrice() {

        const checkinDate = new Date(checkin.value);
        const checkoutDate = new Date(checkout.value);

        const nights =
            (checkoutDate - checkinDate) /
            (1000 * 3600 * 24);

        if (nights >= 1) {

            const pricePerNight = roomPrices[room.value];

            totalPrice = nights * pricePerNight;

            priceDisplay.textContent =
                `Total Price: Ksh.${totalPrice.toFixed(2)} for ${nights} night(s)`;

        } else {

            totalPrice = 0;

            priceDisplay.textContent =
                "Select valid check-in and check-out dates.";
        }
    }

    // ==========================================
    // FORM SUBMIT
    // ==========================================

    form.addEventListener('submit', function (e) {

        e.preventDefault();

        if (!form.checkValidity()) {

            alert("Please fill out all fields correctly.");
            return;
        }

        if (totalPrice <= 0) {

            alert("Please select valid check-in and check-out dates.");
            return;
        }

        // Make absolutely sure the popup price exists
        if (!popupPrice) {

            console.error(
                "Element #popup-price was not found."
            );

            alert(
                "Payment popup is not configured correctly. " +
                "Please refresh the page."
            );

            return;
        }

        popupPrice.textContent =
            `Expected Total pay will be: Ksh. ${totalPrice.toFixed(2)}`;

        paymentPopup.style.display = 'flex';
    });

    // ==========================================
    // CANCEL PAYMENT
    // ==========================================

    if (cancelPayment) {

        cancelPayment.addEventListener('click', function () {

            paymentPopup.style.display = 'none';

        });
    }

    // ==========================================
    // PAY NOW
    // ==========================================

    payNowBtn.addEventListener('click', function () {

        const phone = mpesaNumber.value.trim();

        if (!phone || phone.length < 10) {

            alert("Enter a valid M-Pesa number.");
            return;
        }

        // Hide payment popup
        paymentPopup.style.display = 'none';

        // Show waiting overlay
        waitingOverlay.style.display = 'flex';

        const formData = new FormData(form);

        formData.append('mpesa_number', phone);
        formData.append('total_price', totalPrice);

        fetch('/book', {
            method: 'POST',
            body: formData
        })

        .then(async res => {

            const data = await res.json();

            console.log("Booking response:", data);

            /*
             * IMPORTANT:
             * If the room is already booked,
             * Flask should return success:false.
             *
             * We handle that here instead of throwing
             * a JavaScript error.
             */

            if (!res.ok && !data.message) {

                throw new Error(
                    `Server returned ${res.status}`
                );
            }

            return data;
        })

        .then(data => {

            // ======================================
            // ROOM NOT AVAILABLE / BOOKING ERROR
            // ======================================

            if (!data.success) {

                console.warn(
                    "Booking failed:",
                    data.message
                );

                waitingOverlay.style.display = 'none';

                /*
                 * Show normal notification instead of
                 * a browser/server error.
                 */

                alert(
                    data.message ||
                    "The room is not available for the selected dates."
                );

                return;
            }

            // ======================================
            // PAYMENT STARTED
            // ======================================

            const checkoutId = data.checkout_id;

            console.log(
                "Checkout ID received:",
                checkoutId
            );

            if (!checkoutId) {

                waitingOverlay.style.display = 'none';

                alert(
                    "Payment was initiated, but no checkout ID was received."
                );

                return;
            }

            // ======================================
            // POLL PAYMENT STATUS
            // ======================================

            let interval;

            const timeout = setTimeout(() => {

                clearInterval(interval);

                waitingOverlay.style.display = 'none';

                paymentPopup.style.display = 'flex';

                alert(
                    "The payment request timed out. " +
                    "If you did not enter your M-Pesa PIN, please try again."
                );

            }, 60000); // 1 MINUTE

            interval = setInterval(() => {

                console.log(
                    "Polling checkout ID:",
                    checkoutId
                );

                fetch(
                    `/check_payment_status?checkout_id=${encodeURIComponent(checkoutId)}`
                )

                .then(res => res.json())

                .then(statusData => {

                    console.log(
                        "Payment status response:",
                        statusData
                    );

                    // ==================================
                    // PAYMENT PAID
                    // ==================================

                    if (
                        statusData.success &&
                        (
                            statusData.status === 'paid' ||
                            statusData.status === 'confirmed'
                        )
                    ) {

                        clearInterval(interval);
                        clearTimeout(timeout);

                        waitingOverlay.style.display = 'none';

                        alert(
                            "Payment successful! Booking confirmed. Check your email for confirmation details."
                        );

                        window.location.href =
                            "/booking/confirm";

                        return;
                    }

                    // ==================================
                    // PAYMENT FAILED
                    // ==================================

                    if (
                        statusData.status === 'failed' ||
                        statusData.status === 'cancelled' ||
                        statusData.status === 'canceled' ||
                        statusData.status === 'expired'
                    ) {

                        clearInterval(interval);
                        clearTimeout(timeout);

                        waitingOverlay.style.display = 'none';

                        paymentPopup.style.display = 'flex';

                        alert(
                            "Payment was not completed."
                        );

                        return;
                    }

                })

                .catch(err => {

                    console.error(
                        "Error checking payment status:",
                        err
                    );

                    clearInterval(interval);
                    clearTimeout(timeout);

                    waitingOverlay.style.display = 'none';

                    alert(
                        "Error checking payment status. Please try again."
                    );

                });

            }, 4000);

        })

        .catch(err => {

            console.error(
                "Fetch error:",
                err
            );

            waitingOverlay.style.display = 'none';

            alert(
                "An error occurred while processing your request."
            );

        });

    });

});