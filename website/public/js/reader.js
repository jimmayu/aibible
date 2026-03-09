// Theme toggle
const themeToggle = document.getElementById('theme-toggle');

themeToggle.addEventListener('click', () => {
    if (document.documentElement.classList.contains('dark')) {
        document.documentElement.classList.remove('dark');
        localStorage.setItem('theme', 'light');
    } else {
        document.documentElement.classList.add('dark');
        localStorage.setItem('theme', 'dark');
    }
});

// Reading progress (restore scroll position)
window.addEventListener('load', () => {
    const lastPos = localStorage.getItem('lastReadPos');
    const lastBook = localStorage.getItem('lastReadBook');
    const currentBook = window.location.pathname;

    if (lastPos && lastBook === currentBook) {
        window.scrollTo(0, parseInt(lastPos));
    }
});

window.addEventListener('scroll', () => {
    localStorage.setItem('lastReadPos', window.scrollY);
    localStorage.setItem('lastReadBook', window.location.pathname);
});
