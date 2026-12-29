from datetime import datetime, timezone, timedelta
import uuid
from .temporal.event_engine import TemporalEventEngine
from .events.event_logger import EventLogger
from .telemetry import TelemetrySimulator, TelemetryRuleEngine


def run_demo(
    repo,
    telemetry_scenario="Normal monitoring",
    mission_start_time=None,
):
    """Create a reproducible 30-second demo with aligned video and telemetry."""
    session = "demo_" + uuid.uuid4().hex[:8]
    temporal = TemporalEventEngine()
    logger = EventLogger(repo)
    telemetry_simulator = TelemetrySimulator(scenario=telemetry_scenario)
    telemetry_rules = TelemetryRuleEngine()

    start = mission_start_time or datetime.now(timezone.utc)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    else:
        start = start.astimezone(timezone.utc)

    frames = 0
    tracks = set()
    events = 0
    telemetry_alerts = 0

    for i in range(30):
        ts = start + timedelta(seconds=i)
        telemetry = telemetry_simulator.sample(ts, i)
        frame_id = repo.add_frame(
            session,
            i,
            ts,
            "simulation",
            None,
            f"Simulated frame {i}: person near gate",
            telemetry=telemetry,
        )
        telemetry_alerts += telemetry_rules.evaluate(
            repo, session, telemetry, ts
        )

        # Same track ID across frames demonstrates multi-frame temporal context.
        bbox = [100 + i * 2, 100, 180 + i * 2, 300]
        repo.add_detection(frame_id, "person", 0.94, bbox, 12)
        dbid, _ = repo.upsert_track_observation(
            session, 12, "person", ts, frame_id, bbox
        )
        for event in temporal.update(
            session, 12, "person", ts, frame_id, bbox, (720, 1280, 3)
        ):
            logger.log(session, event, dbid)
            events += 1

        frames += 1
        tracks.add(12)

    return {
        "session_id": session,
        "frames": frames,
        "tracks": len(tracks),
        "events": events,
        "telemetry_records": frames,
        "telemetry_alerts": telemetry_alerts,
    }
