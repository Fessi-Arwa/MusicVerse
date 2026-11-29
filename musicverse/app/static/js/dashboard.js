document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("dashboard-sidebar");
    const toggle = document.getElementById("mobile-menu-toggle");
    const scrim = document.getElementById("sidebar-scrim");

    if (!sidebar || !toggle || !scrim) return;

    const closeSidebar = () => {
        sidebar.classList.remove("is-open");
        scrim.hidden = true;
        toggle.setAttribute("aria-expanded", "false");
    };

    toggle.addEventListener("click", () => {
        const isOpen = sidebar.classList.toggle("is-open");
        scrim.hidden = !isOpen;
        toggle.setAttribute("aria-expanded", String(isOpen));
    });

    scrim.addEventListener("click", closeSidebar);
    sidebar.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", closeSidebar);
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") closeSidebar();
    });
});
