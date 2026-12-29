# Feature specification — Drone Security Analyst

## User value
Help a property owner review activity across a monitored property by converting drone observations and telemetry into timestamped records, searchable evidence and timely rule-based alerts.

## Key requirements
1. Ingest timestamped frames and drone telemetry, preserving source and location context.
2. Detect and log objects/events, maintain short-window temporal context, and index observations for retrieval by time, object and location.
3. Raise explainable security/safety alerts using configurable deterministic rules and expose logs, alerts and indexed frames in a dashboard.

## Prototype assumptions
- Telemetry and monitoring frames can be simulated.
- Video inference is optional and uses a generic pretrained object detector.
- Location labels are supplied by simulation; uploaded videos default to `unspecified`.
- Loitering is a location/time heuristic, not identity-level tracking.
- Alerts are advisory and require human review.

## Acceptance criteria
- Every ingested frame has a unique key and timestamp.
- Object detections are associated with the corresponding frame.
- Frame/object/location searches return matching records.
- Three person-positive observations at the same location within five minutes raise a possible-loitering alert.
- A person detection in a restricted zone raises a critical alert.
- The dashboard displays indexed frames, events, alerts and observations.
