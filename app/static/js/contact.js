// Form validation and submission
document.getElementById('contactForm').addEventListener('submit', function (e) {
    e.preventDefault();

    const formData = new FormData(this);

    fetch(this.action, {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert(data.message); // ✅ Show success alert
            this.reset(); // Clear the form
        } else {
            alert(data.message); // ❌ Show error message
        }
    })
    .catch(err => {
        alert('Something went wrong!');
        console.error(err);
    });
});

