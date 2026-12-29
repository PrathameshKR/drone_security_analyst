# FlytBase Drone Security Analyst

A deployable prototype for simulated drone telemetry, video-frame ingestion, object detection, event logging, rule-based alerts, and searchable frame indexing.

## What it implements

- Simulated timestamped video-frame observations and drone telemetry.
- Optional uploaded-video object detection using Ultralytics YOLO11n.
- Per-frame index with timestamp, source, location, altitude, description and image-object metadata.
- Object observations with confidence and bounding boxes.
- Deterministic events and security alerts:
  - person detected
  - possible loitering: person observed in at least 3 sampled frames at the same location within 5 minutes
  - person detected in a restricted area/perimeter
- Streamlit dashboard with events, alerts, frame index and object/location search.
- SQLite persistence for a self-contained demo.
- Unit tests for indexing and alert rules.

## Important scope and limitations

This is a prototype, not a production drone command system. It does not connect to a real drone, ingest live RTSP, identify vehicle make/model or colour, or perform person re-identification. YOLO labels are generic model predictions. The loitering rule correlates detections at a location; it does not prove that the same individual remained there. Alerts must be reviewed by a human.

The assignment asks for simulated video frames and telemetry, object/event analysis, rules-based alerts, frame indexing, tests, and a deployed dashboard. The demo simulation satisfies the required end-to-end path without external AI services. Uploaded-video inference is an optional extension.

## Run locally

Python 3.10 or 3.11 is recommended.

```bash
git clone <your-repository-url>
cd flytbase-drone-security-analyst
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. Click **Run demo session** to populate the dashboard.

## Run tests

```bash
pytest -q
```

## Deploy on Streamlit Community Cloud

1. Create a new GitHub repository.
2. Upload all project files, preserving the folder structure.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Select **Create app**.
5. Choose the repository, branch and `app.py` as the main file.
6. Deploy.

The first uploaded-video analysis may download the YOLO model weights. The Streamlit host is CPU-oriented and has limited memory; use short videos and sample frames at a low rate. The simulation mode is lightweight and is the recommended evaluation path.

## Data persistence

The default database is `data/drone_agent.db` (SQLite). This is suitable for local development and a demonstration session, but Streamlit Community Cloud local storage is not guaranteed to persist across restarts/redeployments.

For durable hosted persistence, add a managed PostgreSQL service and implement the PostgreSQL adapter before relying on the deployment for long-term records. Do not put database passwords in source control; use Streamlit app Secrets.

## Architecture

```text
Simulated telemetry + frame descriptions / uploaded video
                         |
                   Ingestion layer
                         |
             Detection / observations
                         |
                Frame index (SQLite)
                         |
              Temporal event processor
                         |
                Rule-based alerting
                         |
             Streamlit monitoring UI
```

## Configuration

- `DB_PATH`: SQLite database path (default `data/drone_agent.db`)
- `YOLO_MODEL`: Ultralytics model name/path (default `yolo11n.pt`)

## Suggested acceptance checks

- Demo creates six indexed frames.
- Person and vehicle observations are stored with timestamps.
- A person observed repeatedly near the main gate creates a possible-loitering alert.
- A person in `restricted area` creates a critical alert.
- Searching `truck` returns matching indexed observations.
- Alerts can be acknowledged in the dashboard.
