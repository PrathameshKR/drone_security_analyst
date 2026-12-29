class EventCorrelator:
    """Combines event records sharing a session/time window; extension point for cross-track sequences."""
    def correlate(self, events):
        return sorted(events,key=lambda e:e["start"])
