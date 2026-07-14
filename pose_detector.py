"""
pose_detector.py
-----------------
Standalone OpenCV + MediaPipe application that opens the user's
webcam, detects body landmarks in real time, classifies the current
yoga pose using pose_utils.py, and overlays live feedback on screen:

    - Skeleton drawing (MediaPipe landmarks + connections)
    - Pose name
    - Correct / Incorrect posture status
    - Hold timer (how long the current correct pose has been held)
    - FPS (frames per second)

This script is launched by app.py as a separate process, but it can
also be run directly:

    python pose_detector.py

Press 'Q' at any time (while the webcam window is focused) to exit
safely. All resources (camera, MediaPipe model, OpenCV windows) are
released cleanly on exit, including on Ctrl+C or unexpected errors.
"""

import time

import cv2
import mediapipe as mp

from pose_utils import classify_pose

# -----------------------------------------------------------------
# Configuration constants
# -----------------------------------------------------------------
CAMERA_INDEX = 0                 # Default webcam.
WINDOW_NAME = "AI Yoga Tracker - Press 'Q' to Quit"
FONT = cv2.FONT_HERSHEY_SIMPLEX

COLOR_CORRECT = (0, 200, 0)      # Green (BGR) - correct posture
COLOR_INCORRECT = (0, 0, 220)    # Red (BGR)   - incorrect / no pose
COLOR_TEXT_BG = (30, 30, 30)     # Dark background for the info panel
COLOR_WHITE = (255, 255, 255)

# A pose must be held continuously (without switching / breaking form)
# for this many seconds before we consider it a completed "hold".
# The on-screen timer simply counts up while the same correct pose
# is sustained, and resets when the pose changes or becomes incorrect.


def draw_info_panel(frame, pose_name, is_correct, feedback, hold_seconds, fps):
    """
    Draw a semi-transparent info panel at the top of the frame showing
    the pose name, correctness status, hold timer, feedback tip and FPS.

    Args:
        frame: the OpenCV BGR image to draw on (modified in place).
        pose_name: str, e.g. "Tree Pose".
        is_correct: bool, whether the current form is correct.
        feedback: str, short coaching tip.
        hold_seconds: float, how long the pose has been held.
        fps: float, current frames-per-second.
    """
    h, w, _ = frame.shape
    panel_height = 130

    # Semi-transparent dark rectangle behind the text for readability.
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, panel_height), COLOR_TEXT_BG, -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    status_text = "CORRECT" if is_correct else "INCORRECT"
    status_color = COLOR_CORRECT if is_correct else COLOR_INCORRECT

    # Pose name (large, top-left).
    cv2.putText(frame, f"Pose: {pose_name}", (15, 30), FONT, 0.8, COLOR_WHITE, 2)

    # Correctness status.
    cv2.putText(frame, f"Status: {status_text}", (15, 60), FONT, 0.7, status_color, 2)

    # Hold timer.
    cv2.putText(frame, f"Hold Time: {hold_seconds:.1f}s", (15, 90), FONT, 0.7, COLOR_WHITE, 2)

    # Feedback tip (smaller font, may be longer text).
    cv2.putText(frame, feedback[:60], (15, 118), FONT, 0.5, COLOR_WHITE, 1)

    # FPS counter, top-right corner.
    fps_text = f"FPS: {fps:.1f}"
    text_size = cv2.getTextSize(fps_text, FONT, 0.7, 2)[0]
    cv2.putText(frame, fps_text, (w - text_size[0] - 15, 30), FONT, 0.7, COLOR_WHITE, 2)


def main():
    """Run the real-time yoga pose detection loop."""
    mp_pose = mp.solutions.pose
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    # Open the default webcam.
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("ERROR: Could not access the webcam. "
              "Please check that it is connected and not in use by another app.")
        return

    # State used to track how long the current correct pose has been held.
    current_pose = None
    pose_correct_since = None  # timestamp when the correct hold streak started

    # State used for FPS calculation.
    prev_frame_time = time.time()

    print("Starting AI Yoga Tracking session. Press 'Q' in the webcam window to quit.")

    # `with` ensures the MediaPipe Pose model is properly closed afterward.
    with mp_pose.Pose(
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
        model_complexity=1,
    ) as pose:
        try:
            while cap.isOpened():
                success, frame = cap.read()
                if not success:
                    print("WARNING: Failed to read frame from webcam. Retrying...")
                    continue

                # Mirror the frame horizontally so movement feels natural
                # (like looking in a mirror), which is standard for
                # fitness/yoga applications.
                frame = cv2.flip(frame, 1)

                # MediaPipe expects RGB images; OpenCV captures in BGR.
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb_frame.flags.writeable = False  # perf optimization
                results = pose.process(rgb_frame)
                rgb_frame.flags.writeable = True

                pose_name = "No Pose Detected"
                is_correct = False
                feedback = "Step into the camera frame and strike a pose."

                if results.pose_landmarks:
                    # Draw the skeleton (landmarks + connecting lines) on the frame.
                    mp_drawing.draw_landmarks(
                        frame,
                        results.pose_landmarks,
                        mp_pose.POSE_CONNECTIONS,
                        landmark_drawing_spec=mp_styles.get_default_pose_landmarks_style(),
                    )

                    # Classify the pose using pure geometry (no ML training).
                    pose_name, is_correct, feedback = classify_pose(
                        results.pose_landmarks.landmark
                    )

                # --- Hold timer logic ---
                # The timer keeps counting up only while the SAME pose is
                # held with CORRECT form, frame after frame. Any change in
                # pose, or a drop into incorrect form, resets the timer.
                if is_correct and pose_name == current_pose:
                    hold_seconds = time.time() - pose_correct_since
                elif is_correct and pose_name != current_pose:
                    current_pose = pose_name
                    pose_correct_since = time.time()
                    hold_seconds = 0.0
                else:
                    current_pose = pose_name if is_correct else None
                    pose_correct_since = time.time() if is_correct else None
                    hold_seconds = 0.0

                # --- FPS calculation ---
                new_frame_time = time.time()
                elapsed = new_frame_time - prev_frame_time
                fps = 1.0 / elapsed if elapsed > 0 else 0.0
                prev_frame_time = new_frame_time

                # Draw the info overlay (pose name, status, timer, FPS).
                draw_info_panel(frame, pose_name, is_correct, feedback, hold_seconds, fps)

                cv2.imshow(WINDOW_NAME, frame)

                # Exit the loop when 'Q' is pressed, or the window is closed.
                key = cv2.waitKey(5) & 0xFF
                if key == ord('q') or key == ord('Q'):
                    print("Quit key pressed. Closing yoga session...")
                    break

                # Also stop if the user closes the window using the OS 'X' button.
                if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                    print("Webcam window closed. Ending yoga session...")
                    break

        except KeyboardInterrupt:
            print("Session interrupted by user (Ctrl+C).")

        finally:
            # Always release resources, even if an error occurred above.
            cap.release()
            cv2.destroyAllWindows()
            print("Webcam released and all windows closed. Goodbye!")


if __name__ == "__main__":
    main()
