"""
app.py
------
Main Flask application for the AI-Based Yoga Tracking System.

Responsibilities:
    1. Serve the website (Home / About / Features sections + Start button).
    2. Provide an API endpoint that launches the separate OpenCV +
       MediaPipe webcam window (pose_detector.py) as an independent
       process when the user clicks "Start Yoga Session".
    3. Provide an API endpoint to check whether a session is already
       running, so the UI can avoid opening multiple webcam windows.

The webcam window is intentionally launched as a SEPARATE OS process
(not inside the Flask request thread). This keeps the Flask web
server responsive and matches the required workflow: the webcam
window is its own OpenCV GUI window, independent of the browser.
"""

import subprocess
import sys
import os

from flask import Flask, render_template, jsonify

# ---------------------------------------------------------------
# Flask app configuration
# ---------------------------------------------------------------
app = Flask(__name__)

# Absolute path to the pose_detector.py script (the OpenCV app).
# Using an absolute path avoids "file not found" errors when the
# Flask app is started from a different working directory.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POSE_DETECTOR_SCRIPT = os.path.join(BASE_DIR, "pose_detector.py")

# Keeps a reference to the currently running webcam subprocess (if any)
# so we can tell the frontend whether a session is already active.
active_process = None


def is_session_running():
    """
    Check if the OpenCV webcam subprocess is still alive.

    Returns:
        bool: True if a yoga session process is currently running.
    """
    global active_process
    if active_process is None:
        return False
    # poll() returns None while the process is still running,
    # and an exit code once it has finished.
    return active_process.poll() is None


# ---------------------------------------------------------------
# Routes
# ---------------------------------------------------------------
@app.route("/")
def index():
    """Render the single-page website (Home, About, Features sections)."""
    return render_template("index.html")


@app.route("/start_session", methods=["POST"])
def start_session():
    """
    Launch the OpenCV + MediaPipe yoga pose detection window.

    Uses subprocess.Popen so that:
        - The Flask server does NOT block while the webcam window runs.
        - The webcam window opens as its own native OS window.
        - The user can close the webcam window (press 'Q') independently,
          which safely stops that process without affecting the website.
    """
    global active_process

    if is_session_running():
        # Prevent opening multiple webcam windows at once.
        return jsonify({
            "status": "already_running",
            "message": "A yoga session is already running. Please close "
                        "the existing webcam window before starting a new one."
        }), 409

    try:
        # sys.executable ensures we use the same Python interpreter
        # (and therefore the same virtual environment) that is running Flask.
        active_process = subprocess.Popen([sys.executable, POSE_DETECTOR_SCRIPT])
        return jsonify({
            "status": "started",
            "message": "Yoga session started! A webcam window should open shortly. "
                        "Press 'Q' inside that window to stop the session."
        })
    except Exception as exc:  # pragma: no cover - defensive error handling
        return jsonify({
            "status": "error",
            "message": f"Failed to start yoga session: {exc}"
        }), 500


@app.route("/session_status")
def session_status():
    """Simple endpoint the frontend can poll to know if the webcam window is open."""
    return jsonify({"running": is_session_running()})


# ---------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------
if __name__ == "__main__":
    # debug=True is convenient for development; turn off in production.
    app.run(debug=True, host="0.0.0.0", port=5000)
