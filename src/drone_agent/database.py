import os
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone

class Database:
    """SQLite-first storage. Set DATABASE_URL for PostgreSQL in production (future adapter point)."""
    def __init__(self, path=None):
        self.path = path or os.getenv("DB_PATH", "data/drone_agent.db")
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self):
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self):
        with self._connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS frames(
              id INTEGER PRIMARY KEY AUTOINCREMENT, frame_key TEXT UNIQUE,
              timestamp TEXT NOT NULL, source TEXT NOT NULL, location TEXT,
              latitude REAL, longitude REAL, altitude_m REAL, description TEXT,
              image_path TEXT
            );
            CREATE TABLE IF NOT EXISTS observations(
              id INTEGER PRIMARY KEY AUTOINCREMENT, frame_id INTEGER NOT NULL,
              label TEXT NOT NULL, confidence REAL, bbox TEXT, attributes TEXT,
              FOREIGN KEY(frame_id) REFERENCES frames(id)
            );
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY AUTOINCREMENT, event_key TEXT UNIQUE,
              timestamp TEXT NOT NULL, event_type TEXT NOT NULL, location TEXT,
              description TEXT NOT NULL, severity TEXT DEFAULT 'info'
            );
            CREATE TABLE IF NOT EXISTS alerts(
              id INTEGER PRIMARY KEY AUTOINCREMENT, alert_key TEXT UNIQUE,
              timestamp TEXT NOT NULL, severity TEXT NOT NULL, title TEXT NOT NULL,
              message TEXT NOT NULL, status TEXT DEFAULT 'open'
            );
            CREATE INDEX IF NOT EXISTS idx_frames_timestamp ON frames(timestamp);
            CREATE INDEX IF NOT EXISTS idx_obs_label ON observations(label);
            CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
            """)
    def add_frame(self, record):
        with self._connect() as c:
            cur = c.execute("""INSERT OR IGNORE INTO frames
              (frame_key,timestamp,source,location,latitude,longitude,altitude_m,description,image_path)
              VALUES(?,?,?,?,?,?,?,?,?)""",
              (record["frame_key"], record["timestamp"], record.get("source","simulation"),
               record.get("location"), record.get("latitude"), record.get("longitude"),
               record.get("altitude_m"), record.get("description",""), record.get("image_path")))
            row = c.execute("SELECT id FROM frames WHERE frame_key=?", (record["frame_key"],)).fetchone()
            return row["id"]
    def add_observation(self, frame_id, label, confidence=1.0, bbox=None, attributes=None):
        with self._connect() as c:
            c.execute("INSERT INTO observations(frame_id,label,confidence,bbox,attributes) VALUES(?,?,?,?,?)",
                      (frame_id,label,float(confidence) if confidence is not None else None,
                       json.dumps(bbox) if bbox is not None else None,
                       json.dumps(attributes or {})))
    def add_event(self, event):
        with self._connect() as c:
            c.execute("""INSERT OR IGNORE INTO events(event_key,timestamp,event_type,location,description,severity)
                         VALUES(?,?,?,?,?,?)""",
                      (event["event_key"],event["timestamp"],event["event_type"],event.get("location"),
                       event["description"],event.get("severity","info")))
    def add_alert(self, alert):
        with self._connect() as c:
            c.execute("""INSERT OR IGNORE INTO alerts(alert_key,timestamp,severity,title,message,status)
                         VALUES(?,?,?,?,?,'open')""",
                      (alert["alert_key"],alert["timestamp"],alert["severity"],alert["title"],alert["message"]))
    def _rows(self, sql, params=()):
        with self._connect() as c:
            return [dict(r) for r in c.execute(sql,params).fetchall()]
    def fetch_frames(self, limit=500):
        return self._rows("SELECT * FROM frames ORDER BY timestamp DESC LIMIT ?",(limit,))
    def fetch_events(self, limit=500):
        return self._rows("SELECT * FROM events ORDER BY timestamp DESC LIMIT ?",(limit,))
    def fetch_alerts(self, limit=500):
        return self._rows("SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?",(limit,))
    def fetch_observations(self, limit=500):
        return self._rows("""SELECT o.id,f.timestamp,f.location,o.label,o.confidence,o.bbox,o.attributes
                            FROM observations o JOIN frames f ON f.id=o.frame_id
                            ORDER BY f.timestamp DESC LIMIT ?""",(limit,))
    def count(self, table):
        if table not in {"frames","observations","events","alerts"}: raise ValueError("Invalid table")
        return self._rows(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
    def search(self, object_query="", location_query=""):
        sql = """SELECT f.timestamp,f.location,f.description,o.label,o.confidence,o.bbox
                 FROM frames f LEFT JOIN observations o ON o.frame_id=f.id WHERE 1=1"""
        params=[]
        if object_query:
            sql += " AND LOWER(COALESCE(o.label,'')) LIKE ?"; params.append("%"+object_query.lower()+"%")
        if location_query:
            sql += " AND LOWER(COALESCE(f.location,'')) LIKE ?"; params.append("%"+location_query.lower()+"%")
        sql += " ORDER BY f.timestamp DESC LIMIT 500"
        return self._rows(sql,params)
    def acknowledge_all(self):
        with self._connect() as c: c.execute("UPDATE alerts SET status='acknowledged' WHERE status='open'")
    def clear(self):
        with self._connect() as c:
            for table in ("observations","alerts","events","frames"): c.execute(f"DELETE FROM {table}")
