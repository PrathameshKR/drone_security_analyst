from collections import defaultdict
from datetime import timedelta


def _is_after_hours(timestamp):
    """Treat 22:00–06:00 UTC as the demonstrator's quiet-hours window."""
    return timestamp.hour >= 22 or timestamp.hour < 6


class TemporalEventEngine:
    """Conservative track-based event rules; polygons remain a separate layer."""

    def __init__(self):
        self.history = defaultdict(list)
        self.emitted = set()

    def update(self, session_id, track_id, class_name, timestamp, frame_id, bbox, frame_shape):
        x1, y1, x2, y2 = bbox
        h, w = frame_shape[:2]
        cx = ((x1 + x2) / 2) / max(w, 1)
        cy = ((y1 + y2) / 2) / max(h, 1)
        key = (session_id, track_id)
        self.history[key].append({
            "timestamp": timestamp,
            "frame_id": frame_id,
            "cx": cx,
            "cy": cy,
        })
        hist = self.history[key]
        events = []

        if class_name == "person" and len(hist) >= 3:
            first = hist[0]["timestamp"]
            elapsed = (timestamp - first).total_seconds()
            if elapsed >= 20 and (key, "person_dwell") not in self.emitted:
                self.emitted.add((key, "person_dwell"))
                after_hours = _is_after_hours(first) or _is_after_hours(timestamp)
                if after_hours:
                    event_type = "after_hours_person_dwell"
                    severity = "high"
                    description = (
                        f"Person track {track_id} remained in the monitored camera view "
                        "for at least 20 seconds during the 22:00–06:00 UTC after-hours window. "
                        "Review the indexed evidence."
                    )
                else:
                    event_type = "person_dwell"
                    severity = "medium"
                    description = (
                        f"Person track {track_id} observed across at least 20 seconds."
                    )
                events.append({
                    "type": event_type,
                    "severity": severity,
                    "description": description,
                    "start": first,
                    "end": timestamp,
                    "evidence": [x["frame_id"] for x in hist[-5:]],
                })

        if class_name in {"car", "truck", "bus", "motorcycle"} and len(hist) >= 2:
            movement = (
                (hist[-1]["cx"] - hist[0]["cx"]) ** 2
                + (hist[-1]["cy"] - hist[0]["cy"]) ** 2
            ) ** 0.5
            if movement > 0.18 and (key, "vehicle_movement") not in self.emitted:
                self.emitted.add((key, "vehicle_movement"))
                events.append({
                    "type": "vehicle_movement",
                    "severity": "info",
                    "description": f"Vehicle track {track_id} moved across the observed frame region.",
                    "start": hist[0]["timestamp"],
                    "end": timestamp,
                    "evidence": [x["frame_id"] for x in hist[-5:]],
                })
        return events
