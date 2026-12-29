
import os
import tempfile
from pathlib import Path

_MODEL = None


def get_model():
    """Load YOLO only when video inference is requested."""
    global _MODEL

    if _MODEL is None:
        from ultralytics import YOLO

        model_name = os.getenv("YOLO_MODEL", "yolo11n.pt")
        _MODEL = YOLO(model_name)

    return _MODEL


def process_uploaded_video(db, uploaded_file, confidence=0.35, sample_every=1):
    """Detect objects in sampled video frames and index their observations."""

    # Lazy imports: these dependencies are not needed for demo simulation.
    import cv2
    from datetime import datetime, timezone, timedelta

    suffix = Path(uploaded_file.name).suffix or ".mp4"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        video_path = tmp.name

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        os.unlink(video_path)
        raise RuntimeError("Could not open uploaded video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    frame_step = max(1, int(fps * sample_every))

    model = get_model()

    frame_no = 0
    stored = 0
    detections = 0

    from .pipeline import process_observation

    try:
        while True:
            ok, frame = cap.read()

            if not ok:
                break

            if frame_no % frame_step == 0:
                result = model.predict(
                    frame,
                    conf=confidence,
                    verbose=False
                )[0]

                seconds = frame_no / fps
                objects = []

                for box in result.boxes:
                    cls = int(box.cls[0])
                    label = model.names.get(cls, str(cls))

                    bbox = [
                        round(float(v), 2)
                        for v in box.xyxy[0].tolist()
                    ]

                    objects.append({
                        "label": label,
                        "confidence": round(float(box.conf[0]), 4),
                        "bbox": bbox
                    })

                timestamp = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=seconds)
                ).isoformat(timespec="seconds")

                record = {
                    "frame_key": f"video-{uploaded_file.name}-{frame_no}",
                    "timestamp": timestamp,
                    "source": "uploaded_video",
                    "location": "unspecified",
                    "altitude_m": None,
                    "description": (
                        f"Sampled video frame {frame_no} "
                        f"({seconds:.1f}s)"
                    ),
                    "objects": objects
                }

                process_observation(db, record)

                stored += 1
                detections += len(objects)

            frame_no += 1

    finally:
        cap.release()

        try:
            os.unlink(video_path)
        except OSError:
            pass

    return {
        "frames": stored,
        "detections": detections
    }
