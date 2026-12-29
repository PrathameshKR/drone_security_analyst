from datetime import datetime
import hashlib

def _key(*parts):
    return hashlib.sha256("|".join(map(str,parts)).encode()).hexdigest()[:24]

def evaluate_rules(db, record, frame_id, observations, recent_person_frames):
    """Transparent rules: loitering requires repeated person observations at the same location."""
    ts = record["timestamp"]
    location = record.get("location") or "unknown"
    labels = {o["label"].lower() for o in observations}
    if "person" in labels:
        event = {"event_key":_key("person_seen",record["frame_key"]),
                 "timestamp":ts,"event_type":"person_detected","location":location,
                 "description":f"Person detected near {location}.","severity":"info"}
        db.add_event(event)
    for label in sorted(labels - {"person"}):
        db.add_event({"event_key":_key("object_seen",record["frame_key"],label),
                      "timestamp":ts,"event_type":"object_detected","location":location,
                      "description":f"{label.title()} detected near {location}.","severity":"info"})

    # Loitering: at least 3 person-positive sampled frames at the same location in a 5-minute window.
    if "person" in labels:
        # The current observation is already persisted before this rule runs.
        matching = [x for x in recent_person_frames if x.get("location")==location]
        parsed = []
        for x in matching:
            try: parsed.append(datetime.fromisoformat(x["timestamp"]))
            except Exception: pass
        current = datetime.fromisoformat(ts)
        within = [t for t in parsed if abs((current-t).total_seconds()) <= 300]
        if len(within) >= 3:
            db.add_alert({"alert_key":_key("loitering",location,current.date()),
                          "timestamp":ts,"severity":"high","title":"Possible loitering",
                          "message":f"Person observed in {location} across {len(within)} sampled frames within five minutes. Review video before taking action."})
    # Restricted-zone rule (configurable by editing this set).
    if "person" in labels and location.lower() in {"restricted area","perimeter"}:
        db.add_alert({"alert_key":_key("restricted",record["frame_key"]),
                      "timestamp":ts,"severity":"critical","title":"Person in restricted zone",
                      "message":f"Person detected in the restricted location: {location}."})
