const signupForm = document.querySelector("#signupForm");
const fullNameInput = document.querySelector("#fullName");
const emailInput = document.querySelector("#email");
const passwordInput = document.querySelector("#password");
const confirmPasswordInput = document.querySelector("#confirmPassword");
const dobInput = document.querySelector("#dob");
const cityInput = document.querySelector("#city");
const termsInput = document.querySelector("#terms");

const fullNameError = document.querySelector("#fullNameError");
const emailError = document.querySelector("#emailError");
const passwordError = document.querySelector("#passwordError");
const confirmPasswordError = document.querySelector("#confirmPasswordError");
const dobError = document.querySelector("#dobError");
const cityError = document.querySelector("#cityError");
const termsError = document.querySelector("#termsError");

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function clearClientErrors() {
    [fullNameError, emailError, passwordError, confirmPasswordError, dobError, cityError, termsError]
        .filter(Boolean)
        .forEach((element) => {
            element.textContent = "";
        });
}

function isValidDob(value) {
    const dobPattern = /^(0[1-9]|[12][0-9]|3[01])\s?\/\s?(0[1-9]|1[0-2])\s?\/\s?\d{4}$/;

    if (!dobPattern.test(value)) return false;

    const [day, month, year] = value.replace(/\s/g, "").split("/").map(Number);
    const date = new Date(year, month - 1, day);
    const isRealDate =
        date.getFullYear() === year &&
        date.getMonth() === month - 1 &&
        date.getDate() === day;

    if (!isRealDate) return false;

    const today = new Date();
    const minimumAgeDate = new Date(
        today.getFullYear() - 13,
        today.getMonth(),
        today.getDate(),
    );

    return date <= minimumAgeDate;
}

window.addEventListener("pageshow", () => {
    if (signupForm?.dataset.clearInitial !== "true") return;

    [fullNameInput, emailInput, passwordInput, confirmPasswordInput, dobInput]
        .filter(Boolean)
        .forEach((input) => {
            input.value = "";
        });

    if (cityInput) cityInput.value = "";
    if (termsInput) termsInput.checked = false;
});

document.querySelectorAll(".toggle-password").forEach((button) => {
    button.addEventListener("click", () => {
        const input = document.querySelector(`#${button.dataset.target}`);
        if (!input) return;

        const isVisible = input.type === "text";
        input.type = isVisible ? "password" : "text";

        button.setAttribute(
            "aria-label",
            isVisible ? "Show password" : "Hide password",
        );
    });
});

if (dobInput) {
    dobInput.addEventListener("input", () => {
        let value = dobInput.value.replace(/\D/g, "").slice(0, 8);

        if (value.length >= 5) {
            value = `${value.slice(0, 2)} / ${value.slice(2, 4)} / ${value.slice(4)}`;
        } else if (value.length >= 3) {
            value = `${value.slice(0, 2)} / ${value.slice(2)}`;
        }

        dobInput.value = value;
    });
}

if (signupForm) {
    signupForm.addEventListener("submit", (event) => {
        clearClientErrors();

        const fullName = fullNameInput?.value.trim() || "";
        const email = emailInput?.value.trim() || "";
        const password = passwordInput?.value.trim() || "";
        const confirmPassword = confirmPasswordInput?.value.trim() || "";
        const dob = dobInput?.value.trim() || "";
        const city = cityInput?.value.trim() || "";

        let isValid = true;

        if (!fullName) {
            fullNameError.textContent = "Please enter your full name.";
            isValid = false;
        } else if (fullName.length < 3) {
            fullNameError.textContent = "Name must be at least 3 characters.";
            isValid = false;
        }

        if (!email) {
            emailError.textContent = "Please enter your email.";
            isValid = false;
        } else if (!emailPattern.test(email)) {
            emailError.textContent = "Please enter a valid email address.";
            isValid = false;
        }

        if (!password) {
            passwordError.textContent = "Please create a password.";
            isValid = false;
        } else if (password.length < 8) {
            passwordError.textContent = "Password must be at least 8 characters.";
            isValid = false;
        } else if (!/[A-Z]/.test(password) || !/[0-9]/.test(password)) {
            passwordError.textContent = "Use at least one uppercase letter and one number.";
            isValid = false;
        }

        if (!confirmPassword) {
            confirmPasswordError.textContent = "Please confirm your password.";
            isValid = false;
        } else if (password !== confirmPassword) {
            confirmPasswordError.textContent = "Passwords do not match.";
            isValid = false;
        }

        if (!dob) {
            dobError.textContent = "Please enter your date of birth.";
            isValid = false;
        } else if (!isValidDob(dob)) {
            dobError.textContent = "Enter a valid DOB. Minimum age is 13.";
            isValid = false;
        }

        if (!city) {
            cityError.textContent = "Please select your city.";
            isValid = false;
        }

        if (!termsInput?.checked) {
            termsError.textContent = "Please agree to the Terms & Conditions.";
            isValid = false;
        }

        if (!isValid) {
            event.preventDefault();
        }
    });
}
