document.addEventListener("DOMContentLoaded", function () {
  // === Room Filter & Booking Logic ===
  const filterForm = document.getElementById("filter-form");
  const roomResults = document.getElementById("room-results");
  const bookingForm = document.getElementById("booking-form");
  const priceRange = document.getElementById("price-range");
  const priceValue = document.getElementById("price-value");

  const rooms = [
    {
      id: 1,
      type: "Single",
      amenities: "Wi-Fi, Pool",
      price: 100,
      image: "images/single.jpg",
    },
    {
      id: 2,
      type: "Double",
      amenities: "Wi-Fi, Beach View",
      price: 150,
      image: "images/double.jpg",
    },
    {
      id: 3,
      type: "Suite",
      amenities: "Wi-Fi, Pool, Beach View",
      price: 300,
      image: "images/suite.jpg",
    },
  ];

  if (roomResults) {
    const renderRooms = (filteredRooms) => {
      roomResults.innerHTML = "";
      filteredRooms.forEach((room) => {
        const roomCard = document.createElement("div");
        roomCard.classList.add("room-card");
        roomCard.innerHTML = `
          <img src="${room.image}" alt="${room.type}" />
          <div class="room-card-body">
            <h5>${room.type}</h5>
            <p>${room.amenities}</p>
            <p><strong>$${room.price}</strong> per night</p>
          </div>
        `;
        roomResults.appendChild(roomCard);
      });
    };

    renderRooms(rooms); // Initial load
  }

  if (priceRange && priceValue) {
    priceRange.addEventListener("input", () => {
      priceValue.textContent = `$${priceRange.value}`;
    });
  }

  if (filterForm) {
    filterForm.addEventListener("submit", (e) => {
      e.preventDefault();

      const roomType = document.getElementById("room-type").value;
      const amenities = document.getElementById("amenities").value;
      const guests = document.getElementById("guests").value;
      const maxPrice = parseInt(priceRange.value);

      const filteredRooms = rooms.filter((room) => {
        let matches = true;
        if (roomType && room.type !== roomType) matches = false;
        if (amenities && !room.amenities.includes(amenities)) matches = false;
        if (guests && guests > 2) matches = false;
        if (room.price > maxPrice) matches = false;
        return matches;
      });

      renderRooms(filteredRooms);
    });
  }

  if (bookingForm) {
    bookingForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const formData = new FormData(bookingForm);
      const data = {};
      formData.forEach((value, key) => (data[key] = value));
      console.log("Booking Data:", data);
      alert("Booking submitted! We’ll get back to you.");
      bookingForm.reset();
    });
  }

  // === Rotating Text Logic ===
  const rotatingText = document.getElementById("rotating-text");
  if (rotatingText) {
    const messages = [
      "Welcome to Coral Crest Hotel",
      "Experience Luxury & Comfort",
      "Book Your Perfect Stay Today",
      "Enjoy Delicious Meals & Drinks",
      "Your Escape Awaits...",
    ];
    let index = 0;
    setInterval(() => {
      index = (index + 1) % messages.length;
      rotatingText.textContent = messages[index];
    }, 3000);
  }

  // === Modal Logic for Testimonial ===
  const modal = document.getElementById("testimonialModal");
  const closeBtn = document.querySelector(".modal .close");

  // Handle floating testimonial button click
  const testimonialFloatBtn = document.querySelector(".testimonial-float");
  if (testimonialFloatBtn && modal) {
    testimonialFloatBtn.addEventListener("click", () => {
      modal.style.display = "block";
    });
  }

  if (closeBtn && modal) {
    closeBtn.addEventListener("click", () => {
      modal.style.display = "none";
    });

    window.addEventListener("click", (event) => {
      if (event.target === modal) {
        modal.style.display = "none";
      }
    });
  }

  // === Star Rating Logic ===
  const stars = document.querySelectorAll(".star");
  const ratingInput = document.getElementById("ratingInput");

  stars.forEach((star) => {
    star.addEventListener("click", function () {
      const value = this.getAttribute("data-value");
      if (ratingInput) ratingInput.value = value;
      stars.forEach((s) => {
        if (parseInt(s.getAttribute("data-value")) <= parseInt(value)) {
          s.style.color = "gold";
        } else {
          s.style.color = "#ccc";
        }
      });
    });
  });

  // === Testimonial Form Submit ===
  const testimonialForm = document.getElementById("testimonialForm");
  if (testimonialForm) {
    testimonialForm.addEventListener("submit", function (e) {
      e.preventDefault();

      const actionUrl = this.action;
      console.log("✅ Form action URL:", actionUrl);

      const formData = new FormData(this);

      fetch(actionUrl, {
        method: "POST",
        body: formData,
      })
        .then((res) => res.json())
        .then((data) => {
          alert(data.message);
          if (data.success) {
            this.reset();
            if (ratingInput) ratingInput.value = "";
            stars.forEach((s) => s.style.color = "#ccc");
            if (modal) modal.style.display = "none";
          }
        })
        .catch((err) => {
          alert("Something went wrong!");
          console.error(err);
        });
    });
  }
});


