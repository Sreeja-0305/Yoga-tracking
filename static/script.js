/* =====================================================
   script.js
   Frontend behaviour for the AI Yoga Tracker website:
     - Mobile navigation toggle
     - "Start Yoga Session" button -> calls Flask backend
       which launches the OpenCV webcam window
   ===================================================== */

document.addEventListener("DOMContentLoaded", () => {
    // ---------------------------------------------------
    // Mobile menu toggle
    // ---------------------------------------------------
    const menuToggle = document.getElementById("menuToggle");
    const navLinks = document.querySelector(".nav-links");

    menuToggle.addEventListener("click", () => {
        navLinks.classList.toggle("open");
    });

    // Close the mobile menu automatically after a link is clicked.
    navLinks.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => {
            navLinks.classList.remove("open");
        });
    });

    // ---------------------------------------------------
    // Start Yoga Session buttons (hero + start section)
    // ---------------------------------------------------
    const startButtons = [
        document.getElementById("startBtn"),
        document.getElementById("startBtn2"),
    ].filter(Boolean); // remove any nulls if a button id changes later

    const statusMessage = document.getElementById("statusMessage");

    /**
     * Send a request to the Flask backend asking it to launch the
     * OpenCV + MediaPipe webcam window (pose_detector.py).
     */
    async function startYogaSession() {
        setButtonsDisabled(true);
        showStatus("Starting your webcam... please wait.", "info");

        try {
            const response = await fetch("/start_session", { method: "POST" });
            const data = await response.json();

            if (response.ok) {
                showStatus(data.message, "success");
            } else {
                showStatus(data.message, "error");
            }
        } catch (error) {
            showStatus(
                "Could not reach the server. Make sure the Flask app is running.",
                "error"
            );
            console.error("Error starting yoga session:", error);
        } finally {
            // Re-enable the buttons after a short delay so users can
            // start another session once the webcam window is closed.
            setTimeout(() => setButtonsDisabled(false), 3000);
        }
    }

    function setButtonsDisabled(disabled) {
        startButtons.forEach((btn) => (btn.disabled = disabled));
    }

    function showStatus(message, type) {
        if (!statusMessage) return;
        statusMessage.textContent = message;
        statusMessage.style.color =
            type === "error" ? "#d64545" : type === "success" ? "#0f766e" : "#2563eb";
    }

    startButtons.forEach((btn) => {
        btn.addEventListener("click", startYogaSession);
    });
});
