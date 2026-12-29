def dwell_seconds(observations):
    if len(observations)<2: return 0.0
    return max(0.0,(observations[-1]["timestamp"]-observations[0]["timestamp"]).total_seconds())
