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
        if (e.target.value) {
            window.location.href = `/books/${e.target.value}/`;
        }
    });
}

// Last read book logic
if (window.location.pathname.startsWith('/books/')) {
    localStorage.setItem('lastReadBook', window.location.pathname);
}

const returnLink = document.getElementById('return-to-reading');
if (returnLink) {
    const lastReadBook = localStorage.getItem('lastReadBook');
    if (lastReadBook && window.location.pathname !== lastReadBook) {
        returnLink.classList.remove('hidden');
        returnLink.querySelector('a').href = lastReadBook;
    }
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
