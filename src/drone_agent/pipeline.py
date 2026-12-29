import os, uuid, tempfile
from datetime import datetime, timezone, timedelta
from .tracking.bytetrack_tracker import ByteTrackTracker
from .temporal.event_engine import TemporalEventEngine
from .events.event_logger import EventLogger
from .storage.frame_storage import store_frame
from .clip.embedding_generator import frame_embedding
from .telemetry import TelemetrySimulator, TelemetryRuleEngine

def process_video(
    repo,
    uploaded_file,
    sample_every=1,
    confidence=0.35,
    enable_clip=False,
    telemetry_scenario="Normal monitoring",
    mission_start_time=None,
):
    import cv2

    session_id = "session_" + uuid.uuid4().hex[:12]
    suffix = os.path.splitext(uploaded_file.name)[1] or ".mp4"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        video_path = tmp.name

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        os.unlink(video_path)
        raise RuntimeError("Could not open video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    step = max(1, int(fps * sample_every))
    tracker = ByteTrackTracker(os.getenv("YOLO_MODEL", "yolo11n.pt"), confidence)
    temporal = TemporalEventEngine()
    logger = EventLogger(repo)
    telemetry_simulator = TelemetrySimulator(scenario=telemetry_scenario)
    telemetry_rules = TelemetryRuleEngine()

    frame_no = 0
    processed = 0
    detections = 0
    tracks_seen = set()
    events_count = 0
    telemetry_alerts = 0

    start = mission_start_time or datetime.now(timezone.utc)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    else:
        start = start.astimezone(timezone.utc)

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            if frame_no % step == 0:
                elapsed_seconds = frame_no / fps
                timestamp = start + timedelta(seconds=elapsed_seconds)

                # Every sampled frame receives a telemetry record with the same
                # timestamp, so video evidence and aircraft state can be queried together.
                telemetry = telemetry_simulator.sample(timestamp, elapsed_seconds)
                image_key = store_frame(frame, session_id, frame_no)
                frame_id = repo.add_frame(
                    session_id,
                    frame_no,
                    timestamp,
                    "uploaded_video",
                    image_key,
                    f"Sampled frame {frame_no} at {elapsed_seconds:.2f}s",
                    telemetry=telemetry,
                )
                telemetry_alerts += telemetry_rules.evaluate(
                    repo, session_id, telemetry, timestamp
                )

                tracked = tracker.update(frame)
                detections += len(tracked)
                for item in tracked:
                    tid = item["track_id"]
                    tracks_seen.add(tid)
                    repo.add_detection(
                        frame_id,
                        item["class_name"],
                        item["confidence"],
                        item["bbox"],
                        tid,
                    )
                    db_track_id, _ = repo.upsert_track_observation(
                        session_id,
                        tid,
                        item["class_name"],
                        timestamp,
                        frame_id,
                        item["bbox"],
                    )
                    for event in temporal.update(
                        session_id,
                        tid,
                        item["class_name"],
                        timestamp,
                        frame_id,
                        item["bbox"],
                        frame.shape,
                    ):
                        logger.log(session_id, event, db_track_id)
                        events_count += 1

                if enable_clip:
                    embedding = frame_embedding(frame)
                    repo.add_clip_embedding(frame_id, embedding)

                processed += 1
            frame_no += 1
    finally:
        cap.release()
        try:
            os.unlink(video_path)
        except OSError:
            pass

    return {
        "session_id": session_id,
        "frames": processed,
        "detections": detections,
        "tracks": len(tracks_seen),
        "events": events_count,
        "telemetry_records": processed,
        "telemetry_alerts": telemetry_alerts,
    }
