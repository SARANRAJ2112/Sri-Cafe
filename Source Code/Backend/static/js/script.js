const menuToggle = document.querySelector(".menu-toggle");
const navLinks = document.querySelector(".nav-links");

if (menuToggle && navLinks) {

    menuToggle.addEventListener("click", () => {
        navLinks.classList.toggle("active");
    });

}

console.log("JavaScript Loaded");

const closeButton = document.querySelector(".success-close");
const successButton = document.querySelector(".success-button");

if (closeButton) {
    closeButton.addEventListener("click", () => {
        closeButton.parentElement.remove();
    });
}

if (successButton) {
    successButton.addEventListener("click", () => {
        successButton.parentElement.remove();
    });
}
const successMessage = document.querySelector(".success-message");

if (successMessage) {

    setTimeout(() => {
        successMessage.style.opacity = "0";
        successMessage.style.transform = "translate(-50%, -50%) scale(.9)";

        setTimeout(() => {
            successMessage.remove();
        }, 500);

    }, 5000);

}