from datetime import datetime, timedelta
from src.drone_agent.database import Database
from src.drone_agent.pipeline import process_observation

def test_person_detection_and_loitering(tmp_path):
    db=Database(str(tmp_path/"test.db"))
    start=datetime(2026,1,1,0,1)
    for i in range(3):
        process_observation(db,{"frame_key":f"f{i}","timestamp":(start+timedelta(minutes=i)).isoformat(),
          "source":"test","location":"main gate","description":"person","objects":[{"label":"person","confidence":.9}]})
    assert db.count("frames")==3
    assert db.count("observations")==3
    assert db.count("alerts")>=1

def test_object_index_search(tmp_path):
    db=Database(str(tmp_path/"test.db"))
    process_observation(db,{"frame_key":"truck1","timestamp":"2026-01-01T12:00:00",
      "source":"test","location":"garage","description":"truck at garage",
      "objects":[{"label":"truck","confidence":.95}]})
    assert db.search(object_query="truck")[0]["label"]=="truck"
