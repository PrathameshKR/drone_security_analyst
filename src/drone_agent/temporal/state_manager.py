class TrackStateManager:
    def __init__(self): self.states={}
    def update(self, track_id, class_name, timestamp, bbox):
        state=self.states.setdefault(track_id,{"class_name":class_name,"first_seen":timestamp,
                                               "last_seen":timestamp,"observations":0,"history":[]})
        state["last_seen"]=timestamp; state["observations"]+=1; state["history"].append(bbox)
        return state
