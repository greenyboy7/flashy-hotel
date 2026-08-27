
document.addEventListener("DOMContentLoaded", function () {

    /* =====================================================
       ELEMENTS
    ===================================================== */

    const modal = document.getElementById("lightboxModal");

    const lightboxImage =
        document.getElementById("lightboxImage");

    const counter =
        document.getElementById("lightboxCounter");

    const closeButton =
        document.querySelector(".lightbox-close");

    const previousButton =
        document.querySelector(".lightbox-prev");

    const nextButton =
        document.querySelector(".lightbox-next");

    const galleryItems =
        document.querySelectorAll(".gallery-item");


    /* =====================================================
       GALLERY DATA
    ===================================================== */

    let galleryImages = [];

    let currentIndex = 0;


    /* =====================================================
       GET ALL IMAGES
    ===================================================== */

    function collectImages() {

        galleryImages = [];

        galleryItems.forEach(function (item) {

            /*
               Only collect images that are currently visible.
            */

            if (item.style.display === "none") {
                return;
            }

            const image =
                item.querySelector("img");

            if (!image) {
                return;
            }

            galleryImages.push({

                src: image.src,

                alt: image.alt

            });

        });

    }


    /* =====================================================
       OPEN LIGHTBOX
    ===================================================== */

    function openLightbox(index) {

        collectImages();

        if (galleryImages.length === 0) {
            return;
        }

        currentIndex = index;

        showImage();

        modal.classList.add("active");

        modal.setAttribute("aria-hidden", "false");

        document.body.style.overflow = "hidden";

    }


    /* =====================================================
       SHOW IMAGE
    ===================================================== */

    function showImage() {

        const image =
            galleryImages[currentIndex];

        if (!image) {
            return;
        }


        /*
           Fade out current image.
        */

        lightboxImage.style.opacity = "0";


        setTimeout(function () {

            lightboxImage.src = image.src;

            lightboxImage.alt = image.alt;

            lightboxImage.style.opacity = "1";

        }, 120);


        /*
           Update counter.
        */

        counter.textContent =
            `${currentIndex + 1} / ${galleryImages.length}`;

    }


    /* =====================================================
       NEXT IMAGE
    ===================================================== */

    function nextImage() {

        if (galleryImages.length === 0) {
            return;
        }

        currentIndex++;

        if (currentIndex >= galleryImages.length) {
            currentIndex = 0;
        }

        showImage();

    }


    /* =====================================================
       PREVIOUS IMAGE
    ===================================================== */

    function previousImage() {

        if (galleryImages.length === 0) {
            return;
        }

        currentIndex--;

        if (currentIndex < 0) {
            currentIndex =
                galleryImages.length - 1;
        }

        showImage();

    }


    /* =====================================================
       CLOSE LIGHTBOX
    ===================================================== */

    function closeLightbox() {

        modal.classList.remove("active");

        modal.setAttribute("aria-hidden", "true");

        document.body.style.overflow = "";

    }


    /* =====================================================
       IMAGE CLICK
    ===================================================== */

    galleryItems.forEach(function (item) {

        item.addEventListener("click", function () {

            /*
               Collect visible images first.
            */

            collectImages();


            /*
               Find the exact image clicked.
            */

            const clickedImage =
                item.querySelector("img");

            const clickedSource =
                clickedImage.src;


            const clickedIndex =
                galleryImages.findIndex(function (image) {

                    return image.src === clickedSource;

                });


            if (clickedIndex !== -1) {

                openLightbox(clickedIndex);

            }

        });

    });


    /* =====================================================
       BUTTONS
    ===================================================== */

    nextButton.addEventListener(
        "click",
        function (event) {

            event.stopPropagation();

            nextImage();

        }
    );


    previousButton.addEventListener(
        "click",
        function (event) {

            event.stopPropagation();

            previousImage();

        }
    );


    closeButton.addEventListener(
        "click",
        function (event) {

            event.stopPropagation();

            closeLightbox();

        }
    );


    /* =====================================================
       CLICK BACKGROUND TO CLOSE
    ===================================================== */

    modal.addEventListener(
        "click",
        function (event) {

            if (event.target === modal) {

                closeLightbox();

            }

        }
    );


    /* =====================================================
       KEYBOARD CONTROLS
    ===================================================== */

    document.addEventListener(
        "keydown",
        function (event) {

            if (!modal.classList.contains("active")) {
                return;
            }


            if (event.key === "Escape") {

                closeLightbox();

            }


            if (event.key === "ArrowRight") {

                nextImage();

            }


            if (event.key === "ArrowLeft") {

                previousImage();

            }

        }
    );


    /* =====================================================
       MOBILE SWIPE
    ===================================================== */

    let touchStartX = 0;

    let touchEndX = 0;


    modal.addEventListener(
        "touchstart",
        function (event) {

            touchStartX =
                event.changedTouches[0].screenX;

        }
    );


    modal.addEventListener(
        "touchend",
        function (event) {

            touchEndX =
                event.changedTouches[0].screenX;

            const distance =
                touchEndX - touchStartX;


            /*
               Swipe left = next
            */

            if (distance < -60) {

                nextImage();

            }


            /*
               Swipe right = previous
            */

            if (distance > 60) {

                previousImage();

            }

        }
    );


    /* =====================================================
       FILTERS
    ===================================================== */

    const filterButtons =
        document.querySelectorAll(".filter-btn");


    filterButtons.forEach(function (button) {

        button.addEventListener(
            "click",
            function () {

                const filter =
                    button.dataset.filter;


                /*
                   Update active button.
                */

                filterButtons.forEach(
                    function (btn) {

                        btn.classList.remove("active");

                    }
                );

                button.classList.add("active");


                /*
                   Show / hide gallery images.
                */

                galleryItems.forEach(
                    function (item) {

                        const category =
                            item.dataset.category;


                        if (
                            filter === "all" ||
                            category === filter
                        ) {

                            item.style.display = "";

                        } else {

                            item.style.display = "none";

                        }

                    }
                );

            }
        );

    });

});

