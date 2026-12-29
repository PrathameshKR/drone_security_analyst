# FlytBase Drone Security Analyst — v2

## Capabilities
- YOLO object detection with ByteTrack persistent tracking on sampled video frames.
- Track and per-frame detection persistence in Neon PostgreSQL.
- Temporal event rules based on track history (person dwell and vehicle movement).
- Structured event and alert logging.
- Actual sampled frame images uploaded to Neon Object Storage.
- Optional CLIP image embedding computation (storage/search integration is a subsequent schema step; see limitations).

## Neon setup
Create a Neon project and database. Enable the `vector` extension if your Neon plan/role allows it:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```
Create three **private** Object Storage buckets:
- `drone-videos`
- `surveillance-frames`
- `security-evidence`

The app currently uploads sampled frames to `surveillance-frames`. Original uploaded video and event evidence upload helpers are provided, but original-video archival and event snapshot policies are intentionally not automatic.

## Streamlit Secrets
Add these keys in Streamlit Community Cloud → app → Settings → Secrets:
```toml
DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DB?sslmode=require"
AWS_ACCESS_KEY_ID = "..."
AWS_SECRET_ACCESS_KEY = "..."
AWS_ENDPOINT_URL_S3 = "https://YOUR-OBJECT-STORAGE-ENDPOINT"
AWS_REGION = "YOUR-NEON-OBJECT-STORAGE-REGION"
VIDEO_BUCKET = "drone-videos"
FRAME_BUCKET = "surveillance-frames"
EVIDENCE_BUCKET = "security-evidence"
YOLO_MODEL = "yolo11n.pt"
```
Use the exact S3 endpoint, region and credentials shown in the Neon Object Storage console. Never commit secrets.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
Run tests:
```bash
pytest -q
```

## Processing
The video uploader samples one frame per configured interval. YOLO + ByteTrack runs on each sampled frame. Each sampled image is uploaded to Neon Object Storage and metadata/detections/tracks are written to Neon PostgreSQL.

## Limitations to understand
- ByteTrack IDs are local to one tracker/video session and can change after occlusion or missed detections.
- The current temporal rules are demonstrative heuristics, not validated security classifiers.
- The current CLIP checkbox computes embeddings but does not persist them or expose semantic search yet. Do not present semantic search as implemented until a pgvector table and query path are added and tested.
- Zone entry/exit requires configured polygons and calibrated coordinates; this version does not claim to infer real property zones automatically.
- Streamlit Community Cloud is not a continuous GPU service. Use short videos and modest sampling intervals.
- Neon Object Storage S3 endpoint and credentials must be taken from the user's Neon console. Do not guess them.
