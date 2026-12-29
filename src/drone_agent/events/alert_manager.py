class AlertManager:
    def __init__(self, repo): self.repo=repo
    def raise_alert(self, session_id, key, severity, title, message, timestamp):
        return self.repo.add_alert(session_id,key,severity,title,message,timestamp)
