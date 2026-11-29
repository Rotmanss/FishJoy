export function initMobileMenu() {
    const menuToggle = document.querySelector('.mobile-menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    const body = document.body;

    if (!menuToggle || !sidebar) {
        return;
    }

    const closeMenu = () => {
        sidebar.classList.remove('active');
        menuToggle.classList.remove('active');
        body.classList.remove('menu-open');
    };

    menuToggle.addEventListener('click', () => {
        sidebar.classList.toggle('active');
        menuToggle.classList.toggle('active');
        body.classList.toggle('menu-open');
    });

    document.addEventListener('click', (event) => {
        if (!sidebar.contains(event.target) && !menuToggle.contains(event.target)) {
            closeMenu();
        }
    });
}
