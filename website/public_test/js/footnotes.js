// Smooth scroll for footnotes
document.querySelectorAll('.footnote-ref').forEach(ref => {
    ref.addEventListener('click', (e) => {
        e.preventDefault();
        const targetId = ref.getAttribute('href').substring(1);
        const target = document.getElementById(targetId);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth' });
            target.classList.add('bg-yellow-100', 'dark:bg-yellow-900/30');
            setTimeout(() => {
                target.classList.remove('bg-yellow-100', 'dark:bg-yellow-900/30');
            }, 2000);
        }
    });
});
