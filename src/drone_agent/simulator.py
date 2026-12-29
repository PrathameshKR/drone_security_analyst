from datetime import datetime, timedelta
from .pipeline import process_observation

def demo_records():
    start = datetime.now().replace(hour=23,minute=58,second=0,microsecond=0)
    rows = [
      ("driveway","Blue pickup truck enters the driveway",["car","truck"],120),
      ("main gate","Person appears near the main gate",["person"],118),
      ("main gate","Person remains near the main gate",["person"],118),
      ("main gate","Person still present near the main gate",["person"],118),
      ("garage","White van near garage",["car","van"],121),
      ("restricted area","Person detected inside restricted area",["person"],116),
    ]
    result=[]
    for i,(loc,desc,labels,alt) in enumerate(rows):
        ts=(start+timedelta(minutes=i)).isoformat(timespec="seconds")
        result.append({"frame_key":f"demo-{start.date()}-{i+1}","timestamp":ts,
                       "source":"simulation","location":loc,"latitude":18.5204,
                       "longitude":73.8567,"altitude_m":alt,"description":desc,
                       "objects":[{"label":x,"confidence":0.96 if x=="person" else 0.91} for x in labels]})
    return result

def simulate_session(db):
    records=demo_records()
    for r in records: process_observation(db,r)
    return len(records)
