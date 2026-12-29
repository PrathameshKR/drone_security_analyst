from src.drone_agent.events.risk_scorer import score_event

def test_restricted_after_hours_score():
    assert score_event("intrusion",after_hours=True,restricted_zone=True)==70
