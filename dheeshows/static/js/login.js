const togglePassword = document.querySelector("#togglePassword");
const emailInput = document.querySelector('input[name="email"]');
const passwordInput = document.querySelector('input[name="password"]');

window.addEventListener("pageshow", () => {
    if (emailInput) emailInput.value = "";
    if (passwordInput) passwordInput.value = "";
});

if (togglePassword && passwordInput) {
    togglePassword.addEventListener("click", () => {
        const isPasswordVisible = passwordInput.type === "text";

        passwordInput.type = isPasswordVisible ? "password" : "text";
        togglePassword.setAttribute(
            "aria-label",
            isPasswordVisible ? "Show password" : "Hide password",
        );
    });
}
