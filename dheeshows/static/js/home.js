const themeToggle = document.querySelector("[data-theme-toggle]");
const root = document.documentElement;
const savedTheme = localStorage.getItem("dheeshows-home-theme");
const homeNav = document.querySelector(".home-layout .site-nav");
const profileMenu = document.querySelector(".home-layout .profile-menu");
const citySelect = document.querySelector("#city-select");

if (homeNav && profileMenu && themeToggle) {
    homeNav.insertBefore(themeToggle, profileMenu);
}

function setTheme(theme) {
    root.dataset.homeTheme = theme;
    localStorage.setItem("dheeshows-home-theme", theme);
    if (themeToggle) {
        themeToggle.setAttribute("aria-label", `Switch to ${theme === "dark" ? "light" : "dark"} theme`);
    }
}

setTheme(savedTheme === "light" ? "light" : "dark");

if (themeToggle) {
    themeToggle.addEventListener("click", () => {
        setTheme(root.dataset.homeTheme === "dark" ? "light" : "dark");
    });
}

if (citySelect) {
    const params = new URLSearchParams(window.location.search);
    const cityFromUrl = params.get("city");
    const savedCity = localStorage.getItem("dheeshows-city");
    const selectedCity = cityFromUrl || savedCity || citySelect.value;
    if ([...citySelect.options].some((option) => option.value === selectedCity)) {
        citySelect.value = selectedCity;
        localStorage.setItem("dheeshows-city", selectedCity);
    }
    if (!cityFromUrl && savedCity && document.body.classList.contains("booking-showtimes-layout")) {
        const next = new URL(window.location.href);
        next.searchParams.set("city", savedCity);
        window.location.replace(next.toString());
    }
    citySelect.addEventListener("change", () => {
        localStorage.setItem("dheeshows-city", citySelect.value);
        const next = new URL(window.location.href);
        next.searchParams.set("city", citySelect.value);
        window.location.href = next.toString();
    });
}
