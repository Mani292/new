# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/vision_agent.py
#  Vision — webcam capture, face detection, screenshot, OCR screen reading
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import os
import time
from pathlib import Path
from datetime import datetime
from core.agent import BaseAgent

SNAPSHOTS_DIR = Path(__file__).parent.parent / "data" / "snapshots"


def _take_screenshot(filename: str = "") -> str:
    try:
        from PIL import ImageGrab
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        if not filename:
            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path = SNAPSHOTS_DIR / filename
        img = ImageGrab.grab()
        img.save(str(path))
        return f"Screenshot saved: {path}"
    except Exception as e:
        return f"Screenshot failed: {e}"


def _webcam_capture(filename: str = "") -> str:
    try:
        import cv2
        cam_index = int(os.getenv("WEBCAM_INDEX", "0"))
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        cap = cv2.VideoCapture(cam_index)
        if not cap.isOpened():
            return "Could not open webcam."
        time.sleep(0.3)  # warm-up
        ret, frame = cap.read()
        cap.release()
        if not ret:
            return "Failed to capture frame."
        if not filename:
            filename = f"webcam_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        path = SNAPSHOTS_DIR / filename
        cv2.imwrite(str(path), frame)
        return f"Webcam photo saved: {path}"
    except Exception as e:
        return f"Webcam capture failed: {e}"


def _face_detect(image_path: str = "") -> str:
    """Detect faces in webcam snapshot or provided image."""
    try:
        import cv2
        # If no path, take a webcam shot first
        if not image_path:
            result = _webcam_capture()
            if "failed" in result.lower() or "could not" in result.lower():
                return result
            # Extract path from result string
            image_path = result.split(": ", 1)[-1].strip()

        img = cv2.imread(image_path)
        if img is None:
            return f"Could not read image: {image_path}"

        # Use built-in Haar cascade
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        detector = cv2.CascadeClassifier(cascade_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

        if len(faces) == 0:
            return f"No faces detected in image: {image_path}"

        # Draw rectangles and save annotated image
        for (x, y, w, h) in faces:
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)

        annotated = Path(image_path).stem + "_faces.jpg"
        out_path = SNAPSHOTS_DIR / annotated
        cv2.imwrite(str(out_path), img)
        return f"Detected {len(faces)} face(s). Annotated image: {out_path}"
    except Exception as e:
        return f"Face detection failed: {e}"


def _ocr_screenshot() -> str:
    """Take a screenshot and extract text using Tesseract OCR."""
    try:
        import pytesseract
        from PIL import ImageGrab
        img = ImageGrab.grab()
        text = pytesseract.image_to_string(img)
        return text[:3000] if text.strip() else "No readable text found on screen."
    except Exception as e:
        return (
            f"OCR failed: {e}\n"
            "Tip: Install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki "
            "and add to PATH."
        )


def _ocr_image(image_path: str) -> str:
    """Read text from any image file."""
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text[:3000] if text.strip() else "No readable text found."
    except Exception as e:
        return f"OCR failed: {e}"


class VisionAgent(BaseAgent):
    name = "VisionAgent"
    description = "Webcam capture, face detection on your own camera, screenshot, OCR text extraction."

    def _register_tools(self):
        r = self.registry

        r.register("take_screenshot", _take_screenshot,
            "Take a screenshot of the current screen",
            parameters={"filename": {"type": "string", "description": "Optional filename"}})

        r.register("webcam_capture", _webcam_capture,
            "Capture a photo from your webcam",
            parameters={"filename": {"type": "string", "description": "Optional filename"}})

        r.register("face_detect", _face_detect,
            "Detect faces using your webcam or an image file",
            parameters={"image_path": {"type": "string", "description": "Path to image (leave empty to use webcam)"}})

        r.register("ocr_screenshot", _ocr_screenshot,
            "Read all text visible on your screen using OCR")

        r.register("ocr_image", _ocr_image,
            "Extract text from an image file using OCR",
            parameters={"image_path": {"type": "string", "description": "Path to image"}},
            required=["image_path"])
