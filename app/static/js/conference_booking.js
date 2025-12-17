document.addEventListener('DOMContentLoaded', function () {
    console.log("JS Loaded");

    const form = document.getElementById('conferenceBookingForm');
    const submitBtn = form.querySelector('button[type="submit"]');

    if (!form) {
        console.error("Form not found!");
        return;
    }

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        console.log("Form submit intercepted");

        // Disable button to prevent multiple clicks
        submitBtn.disabled = true;
        submitBtn.textContent = "Processing...";

        // Get form data
        const formData = new FormData(form);
        const hallId = formData.get('hall_id');
        const date = formData.get('date');
        console.log(`Form data: Hall ID = ${hallId}, Date = ${date}`);

        // Convert FormData to x-www-form-urlencoded format
        const params = new URLSearchParams();
        formData.forEach((value, key) => {
            params.append(key, value);
        });
        console.log(`Formatted params: ${params.toString()}`);

        // Step 1: Check availability
        console.log("Sending request to check hall availability...");
        fetch('/check_hall_availability', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: params.toString()
        })
        .then(res => res.json())
        .then(data => {
            console.log("Availability response:", data);
            if (data.available) {
                // Step 2: Proceed with booking and STK Push
                console.log("Hall is available. Proceeding with booking...");
                return fetch('/conference/process_booking', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                    body: params.toString()
                });
            } else {
                throw new Error('That hall is already booked on this date.');
            }
        })
        .then(res => res.json())
        .then(data => {
            console.log("Booking response:", data);
            if (data.success) {
                alert('STK push sent. Enter your M-PESA PIN to complete the payment.');
                // Optionally redirect or show further instruction
            } else {
                throw new Error(data.message || 'Booking failed');
            }
        })
        .catch(error => {
            console.error("Error:", error);
            alert(error.message || 'An error occurred. Please try again.');
        })
        .finally(() => {
            // Re-enable the button
            submitBtn.disabled = false;
            submitBtn.textContent = "Book Now";
        });
    });
});


