# 🧘 AI-Based Yoga Tracking System

A real-time yoga pose detection and correction system built with
**Flask**, **OpenCV**, and **MediaPipe**. The website introduces the
project; clicking **"Start Yoga Session"** opens a separate webcam
window that tracks your body landmarks, identifies your yoga pose,
and tells you whether your posture is correct — all using
geometry-based angle calculations (no machine-learning model
training, no TensorFlow).

---

## 📋 Project Description

The system works in two parts:

1. **Flask Website** — a modern, responsive single-page site
   explaining the project (Home, About, Features) with a
   **Start Yoga Session** button.
2. **OpenCV Webcam Application** — launched by the website, this
   opens your webcam in its own window, uses **MediaPipe Pose** to
   detect 33 body landmarks per frame, and applies simple
   trigonometry (joint angle calculations) to recognize the pose
   you're performing and evaluate your form.

### Supported Poses
| Pose | Sanskrit Name |
|------|----------------|
| Mountain Pose | Tadasana |
| Tree Pose | Vrikshasana |
| Warrior II | Virabhadrasana II |
| Cobra Pose | Bhujangasana |
| Downward Dog | Adho Mukha Svanasana |

---

## ✨ Features

- 🦴 Real-time skeleton overlay using MediaPipe Pose
- 🧘 Detection of 5 classic yoga poses via joint-angle geometry
- ✅ Correct / Incorrect posture feedback with coaching tips
- ⏱️ Live hold timer that tracks how long a correct pose is sustained
- ⚡ Real-time FPS counter
- 🎨 Modern, responsive blue/green themed website with navbar,
  hero section, and footer
- 🔒 100% local processing — no video data leaves your machine
- 🚫 No database, no login/authentication, no external ML training —
  lightweight and easy to run

---

## 🛠️ Technology Stack

- **Backend:** Python, Flask
- **Computer Vision:** OpenCV, MediaPipe
- **Frontend:** HTML5, CSS3, JavaScript (vanilla)

---

## 📂 Folder Structure

```
Yoga-Tracking/
│── app.py                 # Flask application (website + session launcher)
│── pose_detector.py        # OpenCV + MediaPipe webcam application
│── pose_utils.py            # Angle calculations & rule-based pose classification
│── requirements.txt
│── README.md
│
├── templates/
│     └── index.html         # Website page (Home / About / Features)
│
├── static/
│     ├── style.css          # Website styling
│     └── script.js          # Website interactivity
│
└── screenshots/             # Project screenshots (see below)
```

---

## ⚙️ Installation

### 1. Clone or download this project
```bash
git clone <your-repo-url>
cd Yoga-Tracking
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

> **Note:** MediaPipe requires Python 3.8–3.11 on most platforms.
> If installation fails, check MediaPipe's official compatibility
> notes for your Python version and OS.

---

## ▶️ Usage

### 1. Start the Flask website
```bash
python app.py
```

### 2. Open the website
Navigate to **http://127.0.0.1:5000/** in your browser.

### 3. Start a yoga session
Click **"Start Yoga Session"**. A separate OpenCV window will open
using your webcam.

### 4. Practice!
Strike one of the five supported poses. The window will display:
- The detected **pose name**
- **CORRECT** / **INCORRECT** posture status (green/red)
- A **hold timer** counting how long you've sustained correct form
- The current **FPS**
- A short coaching tip

### 5. Exit safely
Press **`Q`** while the webcam window is focused (or close the
window) to stop the session. The camera and all resources are
released automatically.

---

## 📸 Screenshots

> Add your screenshots to the `screenshots/` folder and reference
> them here, for example:

```
screenshots/homepage.png
screenshots/tree_pose_correct.png
screenshots/warrior2_incorrect.png
```

---

## 🚀 Future Scope

- Add more yoga poses (e.g. Triangle Pose, Chair Pose, Bridge Pose)
- Voice-based audio feedback and guided sessions
- Session history / progress tracking (would require a database)
- Multi-person detection support
- Mobile app version using MediaPipe's on-device solutions
- Rep/hold goal setting with sound alerts when a target is reached
- Pose-sequence "flow" mode for guided yoga routines

---

## 📄 License

This project was created for academic purposes as a college
mini-project. Feel free to use and modify it for learning.
