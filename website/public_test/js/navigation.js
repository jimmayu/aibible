const nav = document.getElementById('top-nav');

// Chapter indicator update on scroll
const chapters = document.querySelectorAll('.chapter');
const chapterIndicator = document.getElementById('chapter-indicator');

const observerOptions = {
    root: null,
    rootMargin: '0px',
    threshold: 0.1
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            const chapterNum = entry.target.querySelector('h2').id.replace('chapter-', '');
            chapterIndicator.innerText = `Chapter ${chapterNum}`;
        }
    });
}, observerOptions);

chapters.forEach(chapter => observer.observe(chapter));

// Book selection
const bookSelect = document.getElementById('book-select');
if (bookSelect) {
    bookSelect.addEventListener('change', (e) => {
        window.location.href = `/books/${e.target.value}/`;
    });
}

// Menu toggle
const menuToggle = document.getElementById('menu-toggle');
const mainMenu = document.getElementById('main-menu');

if (menuToggle && mainMenu) {
    menuToggle.addEventListener('click', () => {
        mainMenu.classList.toggle('hidden');
    });
    
    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
        if (!menuToggle.contains(e.target) && !mainMenu.contains(e.target)) {
            mainMenu.classList.add('hidden');
        }
    });
}
