import os, uuid, tempfile
from datetime import datetime, timezone, timedelta
from .tracking.bytetrack_tracker import ByteTrackTracker
from .temporal.event_engine import TemporalEventEngine
from .events.event_logger import EventLogger
from .storage.frame_storage import store_frame
from .clip.embedding_generator import frame_embedding

def process_video(repo, uploaded_file, sample_every=1, confidence=0.35, enable_clip=False):
    import cv2
    session_id="session_"+uuid.uuid4().hex[:12]
    suffix=os.path.splitext(uploaded_file.name)[1] or ".mp4"
    with tempfile.NamedTemporaryFile(delete=False,suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer()); video_path=tmp.name
    cap=cv2.VideoCapture(video_path)
    if not cap.isOpened():
        os.unlink(video_path); raise RuntimeError("Could not open video.")
    fps=cap.get(cv2.CAP_PROP_FPS) or 25.0
    step=max(1,int(fps*sample_every))
    tracker=ByteTrackTracker(os.getenv("YOLO_MODEL","yolo11n.pt"),confidence)
    temporal=TemporalEventEngine(); logger=EventLogger(repo)
    frame_no=0; processed=0; detections=0; tracks_seen=set(); events_count=0
    start=datetime.now(timezone.utc)
    try:
        while True:
            ok,frame=cap.read()
            if not ok: break
            if frame_no%step==0:
                timestamp=start+timedelta(seconds=frame_no/fps)
                image_key=store_frame(frame,session_id,frame_no)
                frame_id=repo.add_frame(session_id,frame_no,timestamp,"uploaded_video",image_key,
                                         f"Sampled frame {frame_no} at {frame_no/fps:.2f}s")
                tracked=tracker.update(frame)
                detections+=len(tracked)
                for item in tracked:
                    tid=item["track_id"]; tracks_seen.add(tid)
                    repo.add_detection(frame_id,item["class_name"],item["confidence"],item["bbox"],tid)
                    db_track_id,_=repo.upsert_track_observation(session_id,tid,item["class_name"],timestamp,frame_id,item["bbox"])
                    for event in temporal.update(session_id,tid,item["class_name"],timestamp,frame_id,item["bbox"],frame.shape):
                        logger.log(session_id,event,db_track_id); events_count+=1
                if enable_clip:
                    # Generate and persist embedding in a later pgvector migration; do not silently discard it.
                    # Current schema stores frame metadata; CLIP vectors are written to a dedicated table in next schema revision.
                    _ = frame_embedding(frame)
                processed+=1
            frame_no+=1
    finally:
        cap.release()
        try: os.unlink(video_path)
        except OSError: pass
    return {"session_id":session_id,"frames":processed,"detections":detections,
            "tracks":len(tracks_seen),"events":events_count}
