from .alert_manager import AlertManager

class EventLogger:
    def __init__(self, repo): self.repo=repo; self.alerts=AlertManager(repo)
    def log(self, session_id, event, track_id):
        key=f"{session_id}:{event['type']}:{track_id}:{event['start'].isoformat()}"
        created=self.repo.add_event(session_id,key,event["type"],event["severity"],event["description"],
                                    event["start"],event["end"],track_id,event["evidence"])
        if created and event["severity"] in ("high","critical"):
            self.alerts.raise_alert(session_id,key,event["severity"],event["type"].replace("_"," ").title(),
                                    event["description"],event["end"])
