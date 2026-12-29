# Architecture

## Video and telemetry ingestion

Uploaded video is sampled at the configured interval (one frame per second by default). For every sampled frame, the pipeline calculates the video-relative elapsed time and derives a UTC timestamp from the configured mission start time.

A deterministic TelemetrySimulator generates one synthetic aircraft-state record for that exact timestamp. The record includes latitude, longitude, altitude, speed, heading, battery, GPS state, flight state, geofence state, and simulation scenario. The record is written to the existing JSON telemetry column on the Frame row, so frame evidence and drone state are queryable together without a database migration.

## Processing and alerting

- Video: sampled frame → YOLO detection and ByteTrack → track observations → temporal event engine.
- Telemetry: simulated sample → operational safety rules → existing Alerts table.
- Context: frame timestamp and session ID join detections, track observations, events, alerts, and telemetry.

The telemetry rule engine raises idempotent per-session alerts for low battery, GPS disconnection, geofence breach, and altitude-limit breach. Geofence checks are suppressed while GPS is disconnected because the reported position cannot be trusted.

The temporal event engine emits an after-hours person-dwell event when a tracked person persists for at least 20 seconds and the dwell starts or ends during 22:00–06:00 UTC. The EventLogger promotes high-severity temporal events to alerts. This is a rule-based demonstrator; it does not infer a named property zone from image pixels.

## Dashboard

The dashboard exposes the selected telemetry scenario and mission start time in UTC. The Telemetry tab shows the most recent aircraft state, battery/altitude trends, and timestamped history. Demo and uploaded-video sessions use the same simulator and persistence path.

## Simulation boundary

All generated telemetry is synthetic and visibly labelled as simulated. It demonstrates ingestion, synchronization, indexing, and alert handling; it is not connected to a real drone, flight controller, GPS receiver, or FlytBase API. The default monitoring origin and safety thresholds are demonstration configuration and should be replaced with site-specific settings for a real deployment.
