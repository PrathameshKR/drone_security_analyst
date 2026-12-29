# Architecture and design decisions

## Components
- Streamlit UI: demo controls, upload, event/alert tables and search.
- Ingestion pipeline: validates one frame record and persists it.
- Detector: simulated observations or optional YOLO inference.
- Event/rule processor: deterministic rules with explainable thresholds.
- Storage: SQLite for the portable prototype.

## Event flow
1. A frame arrives with timestamp, source, location, altitude and description.
2. Detector outputs zero or more object observations.
3. Frame and observations are stored.
4. Event processor emits object/person events.
5. Alert rules inspect recent observations and create alerts.
6. UI queries persisted records.

## Scaling path
For production, separate ingestion and inference workers, use a queue (e.g. Redis Streams/Kafka), store metadata in PostgreSQL, store video/images in object storage, and partition/index records by property and time. Use event IDs and idempotency keys to prevent duplicate writes. Add tracking IDs only after validating camera/drone motion compensation and tracking accuracy.

## Deliberate exclusions
No Gemini/LLM runtime dependency, no autonomous drone control, no identity recognition, and no claims of vehicle make/model recognition.
