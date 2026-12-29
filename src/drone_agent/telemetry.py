"""Deterministic simulated drone telemetry and safety-rule evaluation.

The simulator is intentionally explicit: readings are synthetic and must never be
presented as live aircraft data. Each reading is keyed to a video-frame timestamp.
"""
from __future__ import annotations

from datetime import datetime
from math import cos, radians, sin, asin, sqrt


TELEMETRY_SCENARIOS = (
    "Normal monitoring",
    "Low battery",
    "GPS interruption",
    "Geofence breach",
    "Altitude limit breach",
)

DEFAULT_SITE_LATITUDE = 18.5204
DEFAULT_SITE_LONGITUDE = 73.8567
DEFAULT_GEOFENCE_RADIUS_M = 100.0
DEFAULT_MAX_ALTITUDE_M = 30.0


def _distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two coordinates, in metres."""
    earth_radius_m = 6_371_000.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = (
        sin(dlat / 2.0) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2.0) ** 2
    )
    return 2.0 * earth_radius_m * asin(min(1.0, sqrt(a)))


class TelemetrySimulator:
    """Generate repeatable, timestamp-aligned telemetry for a fixed-site drone."""

    def __init__(
        self,
        scenario: str = "Normal monitoring",
        base_latitude: float = DEFAULT_SITE_LATITUDE,
        base_longitude: float = DEFAULT_SITE_LONGITUDE,
        geofence_radius_m: float = DEFAULT_GEOFENCE_RADIUS_M,
        max_altitude_m: float = DEFAULT_MAX_ALTITUDE_M,
    ) -> None:
        if scenario not in TELEMETRY_SCENARIOS:
            raise ValueError(
                f"Unknown telemetry scenario {scenario!r}. "
                f"Choose one of: {', '.join(TELEMETRY_SCENARIOS)}"
            )
        if geofence_radius_m <= 0:
            raise ValueError("geofence_radius_m must be positive")
        if max_altitude_m <= 0:
            raise ValueError("max_altitude_m must be positive")

        self.scenario = scenario
        self.base_latitude = float(base_latitude)
        self.base_longitude = float(base_longitude)
        self.geofence_radius_m = float(geofence_radius_m)
        self.max_altitude_m = float(max_altitude_m)

    def sample(self, timestamp: datetime, elapsed_seconds: float) -> dict:
        """Return one synthetic telemetry record for a video timestamp.

        Normal mode simulates bounded movement near the monitoring site.
        Fault scenarios inject one repeatable condition after two elapsed seconds.
        """
        elapsed = max(0.0, float(elapsed_seconds))
        phase = elapsed / 120.0

        latitude = self.base_latitude + sin(phase) * 0.00005
        longitude = self.base_longitude + cos(phase) * 0.00005
        altitude_m = 18.0 + sin(elapsed / 8.0) * 0.8
        speed_mps = 0.25 + abs(cos(elapsed / 10.0)) * 0.25
        heading_deg = (95.0 + elapsed * 0.7) % 360.0
        battery_pct = max(0.0, 88.0 - elapsed * 0.012)
        gps_status = "connected"
        gps_satellites = 17
        flight_status = "MONITORING"

        fault_active = elapsed >= 2.0

        if self.scenario == "Low battery":
            battery_pct = 17.0
            flight_status = "RETURN_TO_HOME"
        elif self.scenario == "GPS interruption" and fault_active:
            gps_status = "disconnected"
            gps_satellites = 0
            flight_status = "HOLD_POSITION"
        elif self.scenario == "Geofence breach" and fault_active:
            latitude = self.base_latitude + 0.002
            longitude = self.base_longitude + 0.002
            flight_status = "RETURN_TO_HOME"
        elif self.scenario == "Altitude limit breach" and fault_active:
            altitude_m = self.max_altitude_m + 12.0

        distance_from_home_m = _distance_m(
            self.base_latitude,
            self.base_longitude,
            latitude,
            longitude,
        )
        geofence_status = (
            "inside"
            if distance_from_home_m <= self.geofence_radius_m
            else "outside"
        )

        return {
            "timestamp": timestamp.isoformat(),
            "elapsed_seconds": round(elapsed, 2),
            "latitude": round(latitude, 7),
            "longitude": round(longitude, 7),
            "altitude_m": round(altitude_m, 2),
            "speed_mps": round(speed_mps, 2),
            "heading_deg": round(heading_deg, 1),
            "battery_pct": round(battery_pct, 2),
            "gps_status": gps_status,
            "gps_satellites": gps_satellites,
            "flight_status": flight_status,
            "geofence_status": geofence_status,
            "geofence_radius_m": self.geofence_radius_m,
            "max_altitude_m": self.max_altitude_m,
            "distance_from_home_m": round(distance_from_home_m, 1),
            "location_zone": "Main Gate",
            "scenario": self.scenario,
            "simulated": True,
        }


class TelemetryRuleEngine:
    """Evaluate transparent operational-safety rules and persist alerts once/session."""

    def __init__(
        self,
        low_battery_threshold_pct: float = 20.0,
        max_altitude_m: float = DEFAULT_MAX_ALTITUDE_M,
    ) -> None:
        self.low_battery_threshold_pct = float(low_battery_threshold_pct)
        self.max_altitude_m = float(max_altitude_m)

    def evaluate(
        self,
        repo,
        session_id: str,
        reading: dict,
        timestamp: datetime,
    ) -> int:
        """Persist newly triggered alerts and return the number newly created."""
        conditions = []

        battery_pct = float(reading.get("battery_pct", 100.0))
        if battery_pct < self.low_battery_threshold_pct:
            conditions.append((
                "low_battery",
                "high",
                "Low drone battery",
                (
                    f"Simulated drone battery is {battery_pct:.1f}%, below the "
                    f"{self.low_battery_threshold_pct:.0f}% safety threshold."
                ),
            ))

        gps_status = str(reading.get("gps_status", "")).lower()
        if gps_status != "connected":
            conditions.append((
                "gps_disconnected",
                "critical",
                "GPS signal lost",
                "Drone GPS telemetry is disconnected; position-dependent rules are paused.",
            ))

        if (
            gps_status == "connected"
            and str(reading.get("geofence_status", "")).lower() == "outside"
        ):
            radius_m = float(
                reading.get("geofence_radius_m", DEFAULT_GEOFENCE_RADIUS_M)
            )
            conditions.append((
                "geofence_breach",
                "critical",
                "Drone geofence breach",
                (
                    "Drone position is outside the configured "
                    f"{radius_m:.0f} m monitoring geofence."
                ),
            ))

        altitude_m = float(reading.get("altitude_m", 0.0))
        altitude_limit_m = float(
            reading.get("max_altitude_m", self.max_altitude_m)
        )
        if altitude_m > altitude_limit_m:
            conditions.append((
                "altitude_limit",
                "high",
                "Altitude limit exceeded",
                (
                    f"Drone altitude is {altitude_m:.1f} m, above the configured "
                    f"{altitude_limit_m:.1f} m limit."
                ),
            ))

        created = 0
        for rule_id, severity, title, message in conditions:
            alert_key = f"{session_id}:telemetry:{rule_id}"
            if repo.add_alert(
                session_id,
                alert_key,
                severity,
                title,
                message,
                timestamp,
            ):
                created += 1
        return created
