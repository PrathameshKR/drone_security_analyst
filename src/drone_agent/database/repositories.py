from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_
from datetime import datetime, timezone
from .models import Frame, Detection, Track, TrackObservation, Event, Alert, ClipEmbedding

class Repository:
    def __init__(self, engine): self.engine = engine

    def add_frame(self, session_id, frame_number, timestamp, source, image_key, description, telemetry=None):
        with Session(self.engine) as s:
            obj=Frame(session_id=session_id,frame_number=frame_number,timestamp=timestamp,source=source,
                      image_key=image_key,description=description,telemetry=telemetry or {})
            s.add(obj); s.commit(); s.refresh(obj); return obj.id

    def add_detection(self, frame_id, class_name, confidence, bbox, track_id=None):
        with Session(self.engine) as s:
            s.add(Detection(frame_id=frame_id,class_name=class_name,confidence=confidence,bbox=bbox,track_id=track_id))
            s.commit()

    def upsert_track_observation(self, session_id, tracker_id, class_name, timestamp, frame_id, bbox):
        x1,y1,x2,y2=bbox; cx=(x1+x2)/2; cy=(y1+y2)/2
        with Session(self.engine) as s:
            q=select(Track).where(Track.session_id==session_id,Track.tracker_id==tracker_id)
            track=s.scalar(q)
            if track is None:
                track=Track(session_id=session_id,tracker_id=tracker_id,class_name=class_name,
                            first_seen=timestamp,last_seen=timestamp,observations=0,last_bbox=bbox)
                s.add(track); s.flush()
            track.last_seen=timestamp; track.observations+=1; track.last_bbox=bbox
            s.add(TrackObservation(track_id=track.id,frame_id=frame_id,timestamp=timestamp,bbox=bbox,center_x=cx,center_y=cy))
            s.commit()
            return track.id, track.observations

    def add_event(self, session_id, event_key, event_type, severity, description, start_time, end_time, track_id, evidence):
        with Session(self.engine) as s:
            existing=s.scalar(select(Event).where(Event.event_key==event_key))
            if existing: return False
            s.add(Event(session_id=session_id,event_key=event_key,event_type=event_type,severity=severity,
                        description=description,start_time=start_time,end_time=end_time,track_id=track_id,
                        evidence_frame_ids=evidence))
            s.commit(); return True

    def add_alert(self, session_id, alert_key, severity, title, message, created_at):
        with Session(self.engine) as s:
            if s.scalar(select(Alert).where(Alert.alert_key==alert_key)): return False
            s.add(Alert(session_id=session_id,alert_key=alert_key,severity=severity,title=title,
                        message=message,created_at=created_at)); s.commit(); return True

    def _dicts(self, stmt, limit):
        with Session(self.engine) as s:
            rows=s.execute(stmt.limit(limit)).all()
            return [dict(r._mapping) for r in rows]

    def list_frames(self, limit=200):
        return self._dicts(select(Frame.id,Frame.session_id,Frame.frame_number,Frame.timestamp,Frame.source,
                                  Frame.image_key,Frame.description).order_by(Frame.timestamp.desc()),limit)

    def list_telemetry(self, session_id=None, limit=500):
        """Return recent telemetry flattened for dashboard tables and charts."""
        stmt = select(
            Frame.session_id,
            Frame.frame_number,
            Frame.timestamp,
            Frame.telemetry,
        ).order_by(Frame.timestamp.desc()).limit(max(limit * 3, limit))

        if session_id:
            stmt = select(
                Frame.session_id,
                Frame.frame_number,
                Frame.timestamp,
                Frame.telemetry,
            ).where(Frame.session_id == session_id).order_by(
                Frame.timestamp.desc()
            ).limit(limit)

        with Session(self.engine) as s:
            rows = s.execute(stmt).all()

        result = []
        for row in rows:
            payload = row.telemetry or {}
            if not payload:
                continue
            item = dict(payload)
            item.update({
                "session_id": row.session_id,
                "frame_number": row.frame_number,
                "timestamp": row.timestamp,
            })
            result.append(item)
            if len(result) >= limit:
                break
        return result

    def list_tracks(self, limit=200):
        return self._dicts(select(Track.id,Track.session_id,Track.tracker_id,Track.class_name,Track.first_seen,
                                  Track.last_seen,Track.observations).order_by(Track.last_seen.desc()),limit)
    def list_events(self, limit=200):
        return self._dicts(select(Event.id,Event.session_id,Event.event_type,Event.severity,Event.description,
                                  Event.start_time,Event.end_time,Event.track_id).order_by(Event.start_time.desc()),limit)
    def list_alerts(self, limit=200):
        return self._dicts(select(Alert.id,Alert.session_id,Alert.severity,Alert.title,Alert.message,
                                  Alert.created_at,Alert.status).order_by(Alert.created_at.desc()),limit)
    def stats(self):
        with Session(self.engine) as s:
            return {"frames":s.scalar(select(func.count()).select_from(Frame)) or 0,
                    "detections":s.scalar(select(func.count()).select_from(Detection)) or 0,
                    "tracks":s.scalar(select(func.count()).select_from(Track)) or 0,
                    "events":s.scalar(select(func.count()).select_from(Event)) or 0,
                    "alerts":s.scalar(select(func.count()).select_from(Alert)) or 0}
    def search(self, query):
        pattern=f"%{query}%"
        stmt=(select(Frame.id,Frame.timestamp,Frame.description,Frame.image_key,Detection.class_name,
                     Detection.confidence,Detection.track_id)
              .join(Detection,Detection.frame_id==Frame.id,isouter=True)
              .where(or_(Frame.description.ilike(pattern),Detection.class_name.ilike(pattern)))
              .order_by(Frame.timestamp.desc()))
        return self._dicts(stmt,200)


    def add_clip_embedding(self, frame_id, embedding, model_name="ViT-B-32"):
        with Session(self.engine) as s:
            s.add(ClipEmbedding(frame_id=frame_id, embedding=embedding, model_name=model_name))
            s.commit()

    def semantic_search(self, text_embedding, limit=20):
        with Session(self.engine) as s:
            distance = ClipEmbedding.embedding.cosine_distance(text_embedding)
            stmt = (select(Frame.id, Frame.timestamp, Frame.description, Frame.image_key,
                           distance.label("distance"))
                    .join(ClipEmbedding, ClipEmbedding.frame_id == Frame.id)
                    .order_by(distance).limit(limit))
            return [dict(r._mapping) for r in s.execute(stmt).all()]
