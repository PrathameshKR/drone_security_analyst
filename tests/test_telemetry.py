from datetime import datetime, timezone

import pytest

from src.drone_agent.telemetry import (
    TELEMETRY_SCENARIOS,
    TelemetryRuleEngine,
    TelemetrySimulator,
)


class FakeRepository:
    def __init__(self):
        self.alerts = {}

    def add_alert(self, session_id, alert_key, severity, title, message, created_at):
        if alert_key in self.alerts:
            return False
        self.alerts[alert_key] = {
            "session_id": session_id,
            "severity": severity,
            "title": title,
            "message": message,
            "created_at": created_at,
        }
        return True


START = datetime(2026, 12, 30, 0, 0, tzinfo=timezone.utc)


def test_all_scenarios_are_supported():
    assert TELEMETRY_SCENARIOS == (
        "Normal monitoring",
        "Low battery",
        "GPS interruption",
        "Geofence breach",
        "Altitude limit breach",
    )


def test_normal_monitoring_generates_no_safety_alerts():
    repo = FakeRepository()
    simulator = TelemetrySimulator("Normal monitoring")
    rules = TelemetryRuleEngine()

    reading = simulator.sample(START, elapsed_seconds=30)
    created = rules.evaluate(repo, "session-normal", reading, START)

    assert reading["simulated"] is True
    assert reading["gps_status"] == "connected"
    assert reading["geofence_status"] == "inside"
    assert created == 0
    assert repo.alerts == {}


@pytest.mark.parametrize(
    ("scenario", "expected_title"),
    [
        ("Low battery", "Low drone battery"),
        ("GPS interruption", "GPS signal lost"),
        ("Geofence breach", "Drone geofence breach"),
        ("Altitude limit breach", "Altitude limit exceeded"),
    ],
)
def test_fault_scenarios_raise_expected_alert(scenario, expected_title):
    repo = FakeRepository()
    simulator = TelemetrySimulator(scenario)
    rules = TelemetryRuleEngine()
    reading = simulator.sample(START, elapsed_seconds=5)

    created = rules.evaluate(repo, "session-fault", reading, START)

    assert created == 1
    assert [alert["title"] for alert in repo.alerts.values()] == [expected_title]


def test_telemetry_alert_is_not_duplicated_for_every_frame():
    repo = FakeRepository()
    simulator = TelemetrySimulator("Low battery")
    rules = TelemetryRuleEngine()

    first = simulator.sample(START, elapsed_seconds=0)
    second = simulator.sample(START, elapsed_seconds=1)

    assert rules.evaluate(repo, "session-low-battery", first, START) == 1
    assert rules.evaluate(repo, "session-low-battery", second, START) == 0
    assert len(repo.alerts) == 1


def test_same_inputs_produce_reproducible_readings():
    simulator = TelemetrySimulator("Normal monitoring")
    first = simulator.sample(START, elapsed_seconds=12)
    second = simulator.sample(START, elapsed_seconds=12)

    assert first == second
