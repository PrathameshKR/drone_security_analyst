from .rules import evaluate_rules

def process_observation(db, record):
    """Persist one frame, its telemetry and detections, then evaluate event rules."""
    frame_id = db.add_frame(record)
    observations = record.get("objects", [])
    for obj in observations:
        db.add_observation(frame_id, obj["label"], obj.get("confidence",1.0),
                           obj.get("bbox"), obj.get("attributes"))
    recent = db.fetch_observations(limit=200)
    recent_person_frames = [{"timestamp":x["timestamp"],"location":x["location"]}
                            for x in recent if (x.get("label") or "").lower()=="person"]
    evaluate_rules(db, record, frame_id, observations, recent_person_frames)
    return frame_id
