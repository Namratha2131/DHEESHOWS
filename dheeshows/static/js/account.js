const accountForm = document.querySelector("[data-account-form]");
const avatarInput = accountForm?.querySelector('input[type="file"][name="avatar"]');
const avatarPreview = accountForm?.querySelector("[data-avatar-preview]");
const avatarInitial = accountForm?.querySelector("[data-avatar-initial]");

async function focusAvatarOnFace(image) {
    image.style.objectPosition = "center 34%";

    if (!("FaceDetector" in window)) {
        return;
    }

    try {
        const detector = new FaceDetector({ fastMode: true, maxDetectedFaces: 1 });
        const faces = await detector.detect(image);
        if (!faces.length) return;

        const box = faces[0].boundingBox;
        const centerX = ((box.x + box.width / 2) / image.naturalWidth) * 100;
        const centerY = ((box.y + box.height * 0.42) / image.naturalHeight) * 100;
        image.style.objectPosition = `${Math.max(18, Math.min(82, centerX))}% ${Math.max(18, Math.min(52, centerY))}%`;
    } catch (error) {
        image.style.objectPosition = "center 34%";
    }
}

if (avatarInput && avatarPreview) {
    avatarInput.addEventListener("change", () => {
        const file = avatarInput.files?.[0];
        if (!file) return;

        const previewUrl = URL.createObjectURL(file);
        avatarPreview.hidden = false;
        avatarPreview.src = previewUrl;
        if (avatarInitial) avatarInitial.hidden = true;

        avatarPreview.addEventListener(
            "load",
            () => {
                focusAvatarOnFace(avatarPreview);
                URL.revokeObjectURL(previewUrl);
            },
            { once: true }
        );
    });

    if (avatarPreview.src) {
        if (avatarPreview.complete) {
            focusAvatarOnFace(avatarPreview);
        } else {
            avatarPreview.addEventListener("load", () => focusAvatarOnFace(avatarPreview), { once: true });
        }
    }
}

document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
        const input = button.closest(".account-input-wrap")?.querySelector("input");
        if (!input) return;

        const showing = input.type === "text";
        input.type = showing ? "password" : "text";
        button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
    });
});
