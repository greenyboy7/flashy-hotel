// Function to open a modal and display the clicked image in a larger view
function openModal(imgSrc, imgAlt) {
    const modal = document.createElement('div');
    modal.classList.add('modal');
    modal.innerHTML = `
        <div class="modal-content">
            <span class="close-btn">&times;</span>
            <img src="${imgSrc}" alt="${imgAlt}" class="modal-img">
        </div>
    `;
    document.body.appendChild(modal);

    // Close the modal when clicking the close button
    const closeBtn = modal.querySelector('.close-btn');
    closeBtn.addEventListener('click', () => {
        modal.remove();
    });

    // Optional: Close the modal when clicking outside the image
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.remove();
        }
    });
}

// Event listener for clicking on menu item images to open the modal
const menuItems = document.querySelectorAll('.menu-item img');
menuItems.forEach(img => {
    img.addEventListener('click', () => {
        openModal(img.src, img.alt);
    });
});

// Smooth scroll for in-page navigation links (like #about, #contact)
document.querySelectorAll('nav a').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        const href = this.getAttribute('href');
        
        // Only handle in-page anchors
        if (href.startsWith('#')) {
            const targetId = href.substring(1);
            const targetElement = document.getElementById(targetId);

            if (targetElement) {
                e.preventDefault();
                window.scrollTo({
                    top: targetElement.offsetTop - 50, // adjust for fixed nav
                    behavior: 'smooth'
                });
            }
        }
    });
});

