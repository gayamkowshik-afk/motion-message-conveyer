# 🤲 Motion-Based Message Conveyer for Disabled People

> Empowering communication through hand gestures, facial direction, and finger sign language — no voice or touch required.

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## 🎯 Project Overview

This system enables **non-verbal communication** for people with disabilities by detecting:

| Input Mode | What It Detects | Example Output |
|---|---|---|
| ✋ Hand Gestures | Waving, pointing, thumbs up/down | "Hello", "Look here", "Yes/No" |
| 😶 Face Direction | Head nod, head shake, look left/right | "Yes", "No", "Go left", "Go right" |
| 🤟 Finger Sign Language | ASL finger spelling (A–Z) | Full word/sentence composition |
| 🖐️ Custom Gestures | Trainable user-defined gestures | Personalized phrases |

---

## 🏗️ Architecture

```
motion-message-conveyer/
├── backend/                    # Python FastAPI server
│   ├── main.py                 # Entry point & WebSocket server
│   ├── api/
│   │   ├── routes.py           # REST API routes
│   │   └── websocket.py        # Real-time WebSocket handler
│   ├── models/
│   │   ├── hand_gesture.py     # Hand landmark classifier
│   │   ├── face_direction.py   # Face orientation detector
│   │   ├── sign_language.py    # ASL finger-spelling model
│   │   └── message_composer.py # Composes messages from detections
│   └── utils/
│       ├── camera.py           # Camera feed handler
│       ├── landmark_utils.py   # MediaPipe landmark helpers
│       └── tts.py              # Text-to-speech output
├── frontend/                   # React dashboard
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── CameraFeed.jsx  # Live camera with overlay
│   │   │   ├── MessageBoard.jsx# Current detected message
│   │   │   ├── GestureLog.jsx  # History of gestures
│   │   │   ├── SettingsPanel.jsx
│   │   │   └── StatusBar.jsx
│   │   ├── hooks/
│   │   │   ├── useWebSocket.js
│   │   │   └── useGestureStream.js
│   │   └── utils/
│   │       └── gestureMap.js
│   └── package.json
├── scripts/
│   ├── train_custom_gesture.py # Train your own gestures
│   ├── collect_samples.py      # Data collection tool
│   └── test_camera.py          # Camera diagnostic
├── docs/
│   ├── GESTURE_GUIDE.md        # Visual guide to all gestures
│   ├── SETUP.md                # Detailed setup instructions
│   └── API_REFERENCE.md        # API documentation
├── requirements.txt
├── docker-compose.yml
└── .github/
    └── workflows/
        └── ci.yml
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- Webcam
- (Optional) GPU for faster inference

### 1. Clone & Setup Backend

```bash
git clone https://github.com/YOUR_USERNAME/motion-message-conveyer.git
cd motion-message-conveyer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the backend server
cd backend
python main.py
```

### 2. Setup Frontend

```bash
cd frontend
npm install
npm run dev
```

### 3. Open the App

Visit `http://localhost:5173` in your browser. Allow camera access when prompted.

---

## 🤟 Supported Gestures

### Hand Gestures
| Gesture | Message |
|---|---|
| 👋 Open palm wave | "Hello / Hi" |
| 👍 Thumbs up | "Yes / Good / OK" |
| 👎 Thumbs down | "No / Bad" |
| ☝️ Index finger point up | "Help / Attention" |
| 🤙 Pinky + thumb out | "Call me / Phone" |
| ✌️ Peace sign | "Peace / OK" |
| 🤞 Crossed fingers | "Please" |
| 🤜 Fist | "Stop / Pause" |

### Face Direction
| Direction | Message |
|---|---|
| Nod up-down | "Yes" |
| Shake left-right | "No" |
| Look left | "Go left / Turn left" |
| Look right | "Go right / Turn right" |
| Look up | "Up / Above" |
| Look down | "Down / Below" |
| Eyes closed (blink 2x) | "Confirm / Send" |

### ASL Finger Spelling (A–Z)
Full alphabet supported for composing any word. Letters are buffered for 1.5s before being committed to the message.

---

## 🐳 Docker

```bash
docker-compose up --build
```

---

## 🛠️ Training Custom Gestures

```bash
# Step 1: Collect samples (30 seconds of each gesture)
python scripts/collect_samples.py --gesture "drink_water" --samples 200

# Step 2: Train the model
python scripts/train_custom_gesture.py --gesture "drink_water" --message "I need water"

# Step 3: Restart backend — gesture is now live
```

---

## ♿ Accessibility Features

- **TTS (Text-to-Speech)**: All detected messages are spoken aloud
- **High contrast UI**: WCAG 2.1 AA compliant
- **Caregiver mode**: Dashboard view for nurses/family members
- **Emergency alert**: Specific gesture triggers alarm + SMS (configurable)
- **Sensitivity tuning**: Adjust gesture thresholds for individual motor control
- **Dwell time control**: Set how long a gesture must be held to trigger

---

## 📡 WebSocket API

Connect to `ws://localhost:8000/ws` to receive real-time gesture events:

```json
{
  "type": "gesture_detected",
  "source": "hand",
  "gesture": "thumbs_up",
  "confidence": 0.97,
  "message": "Yes",
  "timestamp": "2026-04-08T10:23:11Z"
}
```

---

## 🤝 Contributing

Pull requests are welcome! See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines.

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

## 🙏 Acknowledgements

- [Google MediaPipe](https://mediapipe.dev/) — hand & face landmark detection
- [OpenCV](https://opencv.org/) — camera processing
- [FastAPI](https://fastapi.tiangolo.com/) — backend framework
- ASL gesture dataset contributors
