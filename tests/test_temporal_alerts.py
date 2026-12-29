from datetime import datetime, timedelta, timezone

from src.drone_agent.temporal.event_engine import TemporalEventEngine


def _run_person_track(start):
    engine = TemporalEventEngine()
    emitted = []
    bbox = [100, 100, 180, 300]
    for second in range(21):
        timestamp = start + timedelta(seconds=second)
        emitted.extend(
            engine.update(
                "session-test",
                7,
                "person",
                timestamp,
                second + 1,
                bbox,
                (720, 1280, 3),
            )
        )
    return emitted


def test_person_loitering_after_midnight_raises_high_severity_event():
    # The person is first visible at 23:59:50 and remains visible after midnight.
    start = datetime(2026, 12, 30, 23, 59, 50, tzinfo=timezone.utc)
    events = _run_person_track(start)

    assert len(events) == 1
    assert events[0]["type"] == "after_hours_person_dwell"
    assert events[0]["severity"] == "high"
    assert "22:00–06:00 UTC" in events[0]["description"]
    assert events[0]["end"] == datetime(
        2026, 12, 31, 0, 0, 10, tzinfo=timezone.utc
    )


def test_daytime_person_loitering_remains_medium_severity():
    start = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)
    events = _run_person_track(start)

    assert len(events) == 1
    assert events[0]["type"] == "person_dwell"
    assert events[0]["severity"] == "medium"
