let currentSlideIndex = 0;
let currentCategory = 'all';

function openLightbox(index, category) {
    currentSlideIndex = index;
    currentCategory = category;
    document.getElementById("lightboxModal").style.display = "flex";
    showSlide(currentSlideIndex);
}

function closeLightbox() {
    document.getElementById("lightboxModal").style.display = "none";
}

function changeSlide(n) {
    currentSlideIndex += n;
    showSlide(currentSlideIndex);
}

function showSlide(index) {
    const slides = document.getElementsByClassName("lightbox-slide " + currentCategory);
    if (index >= slides.length) currentSlideIndex = 0;
    if (index < 0) currentSlideIndex = slides.length - 1;

    for (let i = 0; i < slides.length; i++) {
        slides[i].style.display = "none";
    }

    slides[currentSlideIndex].style.display = "block";
}

// Filter gallery images by category
function filterGallery(category) {
    const categories = document.querySelectorAll('.gallery-category');
    const buttons = document.querySelectorAll('.filter-btn');
    
    buttons.forEach(button => {
        button.classList.remove('active');
    });
    
    const selectedButton = document.querySelector(`.filter-btn[onclick="filterGallery('${category}')"]`);
    selectedButton.classList.add('active');
    
    categories.forEach(cat => {
        if (category === 'all' || cat.id === category) {
            cat.style.display = 'flex';
        } else {
            cat.style.display = 'none';
        }
    });
}

// Close when clicking outside the image
window.addEventListener('click', function(e) {
    const modal = document.getElementById("lightboxModal");
    if (e.target === modal) {
        closeLightbox();
    }
});

