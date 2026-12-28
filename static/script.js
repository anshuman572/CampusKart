// CampusKart Hamburger Menu

const menuBtn = document.getElementById("menuBtn");
const dropdownMenu = document.getElementById("dropdownMenu");

if (menuBtn && dropdownMenu) {

    menuBtn.addEventListener("click", function (event) {
        event.stopPropagation();
        dropdownMenu.classList.toggle("show");
    });

    document.addEventListener("click", function (event) {
        if (!dropdownMenu.contains(event.target) &&
            !menuBtn.contains(event.target)) {
            dropdownMenu.classList.remove("show");
        }
    });

}
function filterCategory(category) {

    const productCards = document.querySelectorAll('.product-card');

    productCards.forEach(card => {

        const categoryElement = card.querySelector('.product-info p');

        const productCategory = categoryElement
            ? categoryElement.textContent.trim().toLowerCase()
            : '';

        const selectedCategory = category.trim().toLowerCase();

        if (
            selectedCategory === 'all' ||
            productCategory === selectedCategory
        ) {
            card.closest('.product-link').style.display = '';
        } else {
            card.closest('.product-link').style.display = 'none';
        }

    });

    document.getElementById('products-section').scrollIntoView({
        behavior: 'smooth'
    });

}