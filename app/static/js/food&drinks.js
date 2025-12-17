// JavaScript for 'Order Now' button click using modal
document.addEventListener('DOMContentLoaded', () => {
    const orderButtons = document.querySelectorAll('.order-btn');
    const modal = document.getElementById('orderModal');
    const modalItemName = document.getElementById('modalItemName');
    const closeModal = document.getElementById('closeModal');

    orderButtons.forEach(button => {
        button.addEventListener('click', function() {
            const itemName = this.previousElementSibling.innerText;
            modalItemName.textContent = itemName;
            modal.style.display = 'flex';
        });
    });

    closeModal.addEventListener('click', () => {
        modal.style.display = 'none';
    });

    window.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
});
const menuToggle = document.getElementById('menuToggle');
const navLinks = document.getElementById('navLinks');

menuToggle.addEventListener('click', () => {
    navLinks.classList.toggle('show');
});


