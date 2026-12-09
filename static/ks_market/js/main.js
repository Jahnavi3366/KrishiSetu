
document.addEventListener("DOMContentLoaded", function () {
    const menuButton = document.getElementById("mobileMenuButton");
    const mobileNavigation = document.getElementById("mobileNavigation");

    if (menuButton && mobileNavigation) {
        menuButton.addEventListener("click", function () {
            const isOpen = mobileNavigation.classList.toggle("open");

            menuButton.setAttribute("aria-expanded", String(isOpen));
        });

        mobileNavigation.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                mobileNavigation.classList.remove("open");
                menuButton.setAttribute("aria-expanded", "false");
            });
        });
    }
});
