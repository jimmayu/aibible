(function() {
    let popover = null;
    let activeRef = null;
    let hideTimeout = null;

    function createPopover() {
        popover = document.createElement('div');
        popover.className = 'footnote-popover';
        document.body.appendChild(popover);

        popover.addEventListener('mouseenter', () => {
            if (hideTimeout) clearTimeout(hideTimeout);
        });

        popover.addEventListener('mouseleave', () => {
            hidePopover();
        });
    }

    function showPopover(ref, content) {
        if (!popover) createPopover();
        
        popover.innerHTML = content;
        popover.classList.add('active');
        
        const rect = ref.getBoundingClientRect();
        const popoverRect = popover.getBoundingClientRect();
        
        let top = rect.top - popoverRect.height - 10;
        let left = rect.left + (rect.width / 2) - (popoverRect.width / 2);

        // Viewport constraints
        if (top < 10) {
            top = rect.bottom + 10;
        }
        
        if (left < 10) {
            left = 10;
        } else if (left + popoverRect.width > window.innerWidth - 10) {
            left = window.innerWidth - popoverRect.width - 10;
        }

        popover.style.top = `${top}px`;
        popover.style.left = `${left}px`;
        activeRef = ref;
    }

    function hidePopover() {
        if (popover) {
            popover.classList.remove('active');
            activeRef = null;
        }
    }

    function handleRefInteraction(e) {
        const ref = e.currentTarget;
        const footnoteId = ref.getAttribute('data-footnote-id');
        const footnoteContent = document.getElementById(footnoteId);

        if (!footnoteContent) return;

        // Clone content and remove the back-link
        const contentClone = footnoteContent.querySelector('div').cloneNode(true);
        const backLink = contentClone.querySelector('a');
        if (backLink) backLink.remove();

        const isMobile = window.matchMedia("(max-width: 768px)").matches;

        if (e.type === 'mouseenter' && !isMobile) {
            if (hideTimeout) clearTimeout(hideTimeout);
            showPopover(ref, contentClone.innerHTML);
        } else if (e.type === 'mouseleave' && !isMobile) {
            hideTimeout = setTimeout(hidePopover, 300);
        } else if (e.type === 'click') {
            if (isMobile) {
                if (activeRef === ref) {
                    // Second click: let the default jump happen
                    return;
                } else {
                    e.preventDefault();
                    showPopover(ref, contentClone.innerHTML);
                }
            } else {
                // Desktop click: default jump with smooth scroll
                e.preventDefault();
                const target = document.getElementById(footnoteId);
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth' });
                    target.classList.add('bg-yellow-100', 'dark:bg-yellow-900/30');
                    setTimeout(() => {
                        target.classList.remove('bg-yellow-100', 'dark:bg-yellow-900/30');
                    }, 2000);
                }
            }
        }
    }

    document.querySelectorAll('.footnote-ref').forEach(ref => {
        ref.addEventListener('mouseenter', handleRefInteraction);
        ref.addEventListener('mouseleave', handleRefInteraction);
        ref.addEventListener('click', handleRefInteraction);
    });

    document.addEventListener('click', (e) => {
        if (popover && !popover.contains(e.target) && !e.target.closest('.footnote-ref')) {
            hidePopover();
        }
    });
})();
