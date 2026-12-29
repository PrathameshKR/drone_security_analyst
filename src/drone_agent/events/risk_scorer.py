def score_event(event_type, dwell_seconds=0, after_hours=False, restricted_zone=False):
    score=0
    if restricted_zone: score+=50
    if after_hours: score+=20
    if dwell_seconds>=60: score+=20
    if event_type=="repeated_entry": score+=10
    return min(score,100)
