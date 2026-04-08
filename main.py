"""
Motion-Based Message Conveyer — Backend Server
Serves REST API + WebSocket for real-time gesture detection
"""

import asyncio
import json
import threading
from contextlib import asynccontextmanager

import cv2
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from api.routes import router
from api.websocket import gesture_websocket_endpoint
from models.hand_gesture import HandGestureDetector
from models.face_direction import FaceDirectionDetector
from models.sign_language import SignLanguageDetector
from models.message_composer import MessageComposer
from utils.camera import CameraStream
from utils.tts import TTSEngine

# ─── Shared State ────────────────────────────────────────────────────────────

camera_stream: CameraStream = None
gesture_detectors = {}
message_composer: MessageComposer = None
tts_engine: TTSEngine = None
latest_frame = None
latest_detections = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all detectors and camera on startup."""
    global camera_stream, gesture_detectors, message_composer, tts_engine

    logger.info("🚀 Initializing Motion Message Conveyer...")

    # Initialize detectors
    gesture_detectors = {
        "hand": HandGestureDetector(),
        "face": FaceDirectionDetector(),
        "sign": SignLanguageDetector(),
    }

    message_composer = MessageComposer()
    tts_engine = TTSEngine()

    # Start camera in background thread
    camera_stream = CameraStream(camera_index=0)
    camera_stream.start()

    logger.success("✅ All detectors initialized. Server ready.")

    yield  # App runs here

    # Cleanup
    camera_stream.stop()
    logger.info("🛑 Server shutting down. Camera released.")


# ─── App Setup ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Motion Message Conveyer API",
    description="Real-time gesture-to-message API for assistive communication",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.add_api_websocket_route("/ws", gesture_websocket_endpoint)


# ─── Detection Loop ───────────────────────────────────────────────────────────

async def run_detection_loop():
    """Main loop: grab frames, run all detectors, broadcast results."""
    global latest_frame, latest_detections

    while True:
        frame = camera_stream.get_frame()
        if frame is None:
            await asyncio.sleep(0.033)
            continue

        detections = {}
        annotated_frame = frame.copy()

        # Run all detectors
        for name, detector in gesture_detectors.items():
            try:
                result = detector.process(frame)
                if result:
                    detections[name] = result
                    annotated_frame = detector.annotate(annotated_frame, result)
            except Exception as e:
                logger.warning(f"Detector '{name}' error: {e}")

        # Compose message from detections
        if detections:
            message = message_composer.compose(detections)
            if message:
                detections["composed_message"] = message
                tts_engine.speak_async(message)

        latest_frame = annotated_frame
        latest_detections = detections

        await asyncio.sleep(0.033)  # ~30 FPS


@app.on_event("startup")
async def start_detection():
    asyncio.create_task(run_detection_loop())


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )
