from datetime import datetime, timezone, timedelta
import uuid
from .temporal.event_engine import TemporalEventEngine
from .events.event_logger import EventLogger

def run_demo(repo):
    session="demo_"+uuid.uuid4().hex[:8]
    temporal=TemporalEventEngine(); logger=EventLogger(repo)
    start=datetime.now(timezone.utc)
    frames=0; tracks=set(); events=0
    for i in range(30):
        ts=start+timedelta(seconds=i)
        frame_id=repo.add_frame(session,i,ts,"simulation",None,f"Simulated frame {i}: person near gate")
        # Same track ID across frames to demonstrate multi-frame temporal context.
        bbox=[100+i*2,100,180+i*2,300]
        repo.add_detection(frame_id,"person",0.94,bbox,12)
        dbid,_=repo.upsert_track_observation(session,12,"person",ts,frame_id,bbox)
        for event in temporal.update(session,12,"person",ts,frame_id,bbox,(720,1280,3)):
            logger.log(session,event,dbid); events+=1
        frames+=1; tracks.add(12)
    return {"frames":frames,"tracks":len(tracks),"events":events}
