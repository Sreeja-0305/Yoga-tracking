"""
pose_utils.py
-------------
Utility functions used to turn raw MediaPipe body landmarks into
meaningful yoga-pose information.

This module contains NO machine-learning model. Pose recognition is
done with plain geometry: we compute the angles between specific
body joints (e.g. shoulder-elbow-wrist) and compare them against
hand-picked threshold ranges that are known to correspond to each
yoga pose. This is a classic, explainable "rule-based" approach.

Supported poses:
    - Mountain Pose   (Tadasana)
    - Tree Pose       (Vrikshasana)
    - Warrior II
    - Cobra Pose
    - Downward Dog

Each classification function returns a tuple:
    (pose_name: str, is_correct: bool, feedback: str)
"""

import math

# -----------------------------------------------------------------
# MediaPipe Pose landmark indices we care about.
# (Full list: https://developers.google.com/mediapipe -> Pose Landmarker)
# We keep our own small mapping so the rest of the code reads clearly
# (e.g. LM["LEFT_ELBOW"] instead of a magic number like 13).
# -----------------------------------------------------------------
LM = {
    "NOSE": 0,
    "LEFT_SHOULDER": 11,
    "RIGHT_SHOULDER": 12,
    "LEFT_ELBOW": 13,
    "RIGHT_ELBOW": 14,
    "LEFT_WRIST": 15,
    "RIGHT_WRIST": 16,
    "LEFT_HIP": 23,
    "RIGHT_HIP": 24,
    "LEFT_KNEE": 25,
    "RIGHT_KNEE": 26,
    "LEFT_ANKLE": 27,
    "RIGHT_ANKLE": 28,
}


def calculate_angle(a, b, c):
    """
    Calculate the angle (in degrees) at vertex `b`, formed by the
    three 2D points a-b-c.

    Args:
        a, b, c: iterables of (x, y) coordinates (normalized 0-1
                  or pixel values both work, since only the angle
                  between the vectors matters).

    Returns:
        float: angle in degrees, in the range [0, 180].
    """
    a = (a[0], a[1])
    b = (b[0], b[1])
    c = (c[0], c[1])

    # Vector from b -> a, and b -> c
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])

    dot_product = ba[0] * bc[0] + ba[1] * bc[1]
    mag_ba = math.hypot(ba[0], ba[1])
    mag_bc = math.hypot(bc[0], bc[1])

    # Guard against division by zero if landmarks overlap.
    if mag_ba * mag_bc == 0:
        return 0.0

    cosine_angle = dot_product / (mag_ba * mag_bc)
    # Clamp to avoid tiny floating point errors pushing us out of [-1, 1].
    cosine_angle = max(-1.0, min(1.0, cosine_angle))

    angle = math.degrees(math.acos(cosine_angle))
    return angle


def torso_tilt_from_vertical(shoulder, hip):
    """
    Calculate how far the torso (shoulder -> hip line) is tilted away
    from a perfectly vertical line. Used to tell whether the body is
    standing upright (Mountain/Tree/Warrior) or bent over/horizontal
    (Cobra/Downward Dog).

    Returns:
        float: angle in degrees between the torso line and the
               vertical axis. 0 = perfectly upright, 90 = horizontal.
    """
    dx = hip[0] - shoulder[0]
    dy = hip[1] - shoulder[1]
    # atan2(dx, dy) gives the angle of the torso vector from vertical.
    angle = math.degrees(math.atan2(abs(dx), abs(dy)))
    return angle


def get_point(landmarks, name):
    """
    Fetch the (x, y) normalized coordinates of a named landmark.

    Args:
        landmarks: MediaPipe pose_landmarks.landmark list.
        name: key from the LM dictionary above (e.g. "LEFT_KNEE").

    Returns:
        tuple(float, float): (x, y) normalized coordinates.
    """
    idx = LM[name]
    lm = landmarks[idx]
    return (lm.x, lm.y)


def extract_angles(landmarks):
    """
    Compute every joint angle we need, once per frame, so individual
    pose-checking functions don't repeat the same work.

    Args:
        landmarks: MediaPipe pose_landmarks.landmark list.

    Returns:
        dict: a dictionary of angle_name -> angle_in_degrees, plus
              helper torso-tilt values.
    """
    p = {name: get_point(landmarks, name) for name in LM}

    angles = {
        "left_elbow": calculate_angle(p["LEFT_SHOULDER"], p["LEFT_ELBOW"], p["LEFT_WRIST"]),
        "right_elbow": calculate_angle(p["RIGHT_SHOULDER"], p["RIGHT_ELBOW"], p["RIGHT_WRIST"]),
        "left_shoulder": calculate_angle(p["LEFT_HIP"], p["LEFT_SHOULDER"], p["LEFT_ELBOW"]),
        "right_shoulder": calculate_angle(p["RIGHT_HIP"], p["RIGHT_SHOULDER"], p["RIGHT_ELBOW"]),
        "left_hip": calculate_angle(p["LEFT_SHOULDER"], p["LEFT_HIP"], p["LEFT_KNEE"]),
        "right_hip": calculate_angle(p["RIGHT_SHOULDER"], p["RIGHT_HIP"], p["RIGHT_KNEE"]),
        "left_knee": calculate_angle(p["LEFT_HIP"], p["LEFT_KNEE"], p["LEFT_ANKLE"]),
        "right_knee": calculate_angle(p["RIGHT_HIP"], p["RIGHT_KNEE"], p["RIGHT_ANKLE"]),
        "left_torso_tilt": torso_tilt_from_vertical(p["LEFT_SHOULDER"], p["LEFT_HIP"]),
        "right_torso_tilt": torso_tilt_from_vertical(p["RIGHT_SHOULDER"], p["RIGHT_HIP"]),
    }
    angles["points"] = p
    return angles


def _in_range(value, low, high):
    """Small readability helper: is `value` within [low, high]?"""
    return low <= value <= high


# -----------------------------------------------------------------
# Individual pose checkers.
# Each returns (is_match: bool, is_correct_form: bool, feedback: str)
#   is_match       -> does the pose roughly resemble this asana at all?
#   is_correct_form-> if it matches, is the form good/precise?
#   feedback       -> short tip if form could be improved.
# -----------------------------------------------------------------

def check_mountain_pose(angles):
    """Tadasana: standing tall, legs straight, arms relaxed by the sides."""
    torso_upright = angles["left_torso_tilt"] < 15 and angles["right_torso_tilt"] < 15
    legs_straight = angles["left_knee"] > 160 and angles["right_knee"] > 160
    arms_down = angles["left_elbow"] > 150 and angles["right_elbow"] > 150
    # Arms close to the body (small shoulder angle).
    arms_relaxed = angles["left_shoulder"] < 40 and angles["right_shoulder"] < 40

    is_match = torso_upright and legs_straight
    is_correct = is_match and arms_down and arms_relaxed

    if is_match and not is_correct:
        return True, False, "Straighten your arms and relax them by your sides."
    return is_match, is_correct, "Great posture! Stand tall and breathe."


def check_tree_pose(angles):
    """Vrikshasana: one leg straight, other knee bent with foot near inner thigh."""
    left_straight = angles["left_knee"] > 160
    right_bent = angles["right_knee"] < 130
    right_straight = angles["right_knee"] > 160
    left_bent = angles["left_knee"] < 130

    standing_leg_straight_left = left_straight and right_bent
    standing_leg_straight_right = right_straight and left_bent
    is_match = standing_leg_straight_left or standing_leg_straight_right

    # Good form: bent knee is raised well above ~90 degrees flexion,
    # and torso stays upright (not leaning to compensate for balance).
    torso_upright = angles["left_torso_tilt"] < 20 and angles["right_torso_tilt"] < 20
    is_correct = is_match and torso_upright

    if is_match and not is_correct:
        return True, False, "Keep your torso upright and steady your balance."
    return is_match, is_correct, "Nice balance! Keep your gaze fixed on a point ahead."


def check_warrior_ii(angles):
    """Warrior II: front knee bent ~90, back leg straight, arms out horizontally."""
    front_knee_bent = _in_range(angles["left_knee"], 80, 120) or _in_range(angles["right_knee"], 80, 120)
    back_leg_straight = angles["left_knee"] > 160 or angles["right_knee"] > 160
    arms_extended = angles["left_elbow"] > 150 and angles["right_elbow"] > 150
    arms_horizontal = angles["left_shoulder"] > 70 and angles["right_shoulder"] > 70

    is_match = front_knee_bent and back_leg_straight
    is_correct = is_match and arms_extended and arms_horizontal

    if is_match and not is_correct:
        return True, False, "Extend both arms fully out to shoulder height."
    return is_match, is_correct, "Strong stance! Keep your front knee above the ankle."


def check_cobra_pose(angles):
    """Bhujangasana: lying, chest lifted, torso leaning back, legs on the ground."""
    torso_reclined = angles["left_torso_tilt"] > 45 or angles["right_torso_tilt"] > 45
    elbows_bent = _in_range(angles["left_elbow"], 90, 170) and _in_range(angles["right_elbow"], 90, 170)
    hips_extended = angles["left_hip"] > 130 and angles["right_hip"] > 130

    is_match = torso_reclined and hips_extended
    is_correct = is_match and elbows_bent

    if is_match and not is_correct:
        return True, False, "Push gently through your palms to lift your chest higher."
    return is_match, is_correct, "Good stretch! Keep your shoulders relaxed, away from your ears."


def check_downward_dog(angles):
    """Adho Mukha Svanasana: inverted V-shape, hips lifted, arms and legs straight."""
    hips_bent_sharply = angles["left_hip"] < 100 and angles["right_hip"] < 100
    legs_straight = angles["left_knee"] > 150 and angles["right_knee"] > 150
    arms_straight = angles["left_elbow"] > 150 and angles["right_elbow"] > 150
    torso_diagonal = 30 < angles["left_torso_tilt"] < 80

    is_match = hips_bent_sharply and torso_diagonal
    is_correct = is_match and legs_straight and arms_straight

    if is_match and not is_correct:
        return True, False, "Straighten your arms and legs to form a clean 'V' shape."
    return is_match, is_correct, "Excellent form! Press your heels toward the floor."


# -----------------------------------------------------------------
# Master classifier
# -----------------------------------------------------------------

# Order matters a little: more specific poses are checked before
# more general ones to reduce false positives.
POSE_CHECKERS = [
    ("Tree Pose", check_tree_pose),
    ("Warrior II", check_warrior_ii),
    ("Cobra Pose", check_cobra_pose),
    ("Downward Dog", check_downward_dog),
    ("Mountain Pose", check_mountain_pose),
]


def classify_pose(landmarks):
    """
    Given MediaPipe pose landmarks for a single frame, determine which
    yoga pose (if any) the person is performing, and whether their
    form is correct.

    Args:
        landmarks: MediaPipe pose_landmarks.landmark list.

    Returns:
        tuple(str, bool, str):
            pose_name  -> e.g. "Tree Pose" or "No Pose Detected"
            is_correct -> True if form is good, False otherwise
            feedback   -> short human-readable tip
    """
    angles = extract_angles(landmarks)

    for pose_name, checker in POSE_CHECKERS:
        is_match, is_correct, feedback = checker(angles)
        if is_match:
            return pose_name, is_correct, feedback

    return "No Pose Detected", False, "Step into the camera frame and strike a pose."
