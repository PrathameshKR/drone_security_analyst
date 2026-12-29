# FlytBase Drone Security Analyst — v2

## Capabilities

- YOLO object detection with ByteTrack persistent tracking on sampled video frames.
- Track and per-frame detection persistence in Neon PostgreSQL.
- Temporal event rules based on track history (person dwell and vehicle movement).
- After-hours person-dwell alerts when a person remains visible for at least 20 seconds during the 22:00–06:00 UTC quiet-hours window.
- Structured event and alert logging.
- Actual sampled frame images uploaded to Neon Object Storage.
- Simulated drone telemetry generated for every sampled video frame and attached to the same frame record.
- Operational telemetry alerts for low battery, GPS interruption, geofence breach, and altitude-limit breach.
- A telemetry dashboard with current-state metrics, battery/altitude trends, and timestamped readings.
- Optional CLIP frame embeddings persisted to pgvector and semantic search.

## Telemetry simulation

The simulator is deterministic: the same scenario, mission start time, and video-relative timestamp produce the same reading. This makes demonstrations and tests repeatable.

Available scenarios:

- Normal monitoring
- Low battery
- GPS interruption
- Geofence breach
- Altitude limit breach

The generated reading includes UTC timestamp, latitude, longitude, altitude, speed, heading, battery, GPS status, satellite count, flight status, geofence status, distance from the monitoring origin, and the selected scenario.

Every sampled video frame stores its corresponding telemetry payload in the existing JSON telemetry column on the Frame model. This avoids a schema migration. Operational alert rules persist to the same Alerts table used by the video event pipeline. Alerts are deduplicated per session and rule, rather than creating a new row on every frame.

The dashboard lets the operator select a telemetry scenario and a mission start time in UTC. Use a mission start around 23:59 UTC to create a reproducible midnight timeline for a demonstration. All telemetry is synthetic and must not be represented as live aircraft data.

## Night-time security rule

The temporal event engine promotes a person-dwell event to a high-severity alert when the tracked person is visible for at least 20 seconds and the dwell period starts or ends during 22:00–06:00 UTC. For example, start a demo at 23:59:50 UTC: the persistent person track crosses midnight and should raise an after-hours person-dwell alert after the 20-second dwell threshold. This is a demonstrator rule, not a validated security policy. It does not claim the person is at a named property zone; polygon-to-world calibration is a separate feature.

## Neon setup

Create a Neon project and database. Enable the vector extension if your Neon plan/role allows it:

    CREATE EXTENSION IF NOT EXISTS vector;

Create three private Object Storage buckets:

- drone-videos
- surveillance-frames
- security-evidence

The app currently uploads sampled frames to surveillance-frames. Original uploaded video and event evidence upload helpers are provided, but original-video archival and event snapshot policies are intentionally not automatic.

## Streamlit Secrets

Add these keys in Streamlit Community Cloud → app → Settings → Secrets:

    DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DB?sslmode=require"
    AWS_ACCESS_KEY_ID = "..."
    AWS_SECRET_ACCESS_KEY = "..."
    AWS_ENDPOINT_URL_S3 = "https://YOUR-OBJECT-STORAGE-ENDPOINT"
    AWS_REGION = "YOUR-NEON-OBJECT-STORAGE-REGION"
    VIDEO_BUCKET = "drone-videos"
    FRAME_BUCKET = "surveillance-frames"
    EVIDENCE_BUCKET = "security-evidence"
    YOLO_MODEL = "yolo11n.pt"

Use the exact S3 endpoint, region and credentials shown in the Neon Object Storage console. Never commit secrets.

## Run

    pip install -r requirements.txt
    streamlit run app.py

Run tests:

    pytest -q

## Processing

The video uploader samples one frame per configured interval. YOLO + ByteTrack runs on each sampled frame. Each sampled image is uploaded to Neon Object Storage and frame metadata, detections, tracks, and simulated telemetry are written to Neon PostgreSQL.

## Limitations to understand

- Telemetry is a deterministic simulation, not live aircraft telemetry or a FlytBase API integration.
- The sample site coordinates and safety thresholds are demonstration defaults, not calibrated property limits.
- ByteTrack IDs are local to one tracker/video session and can change after occlusion or missed detections.
- The current temporal rules are demonstrative heuristics, not validated security classifiers.
- Zone entry/exit requires configured polygons and calibrated coordinates; the telemetry geofence is a separate GPS-coordinate boundary and is not the same as a drawn image-space polygon.
- Streamlit Community Cloud is not a continuous GPU service. Use short videos and modest sampling intervals.
- Neon Object Storage S3 endpoint and credentials must be taken from the user's Neon console. Do not guess them.
