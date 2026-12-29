import os
from .neon_storage import upload_bytes

def store_evidence(frame_bytes, session_id, event_key, frame_number):
    bucket=os.getenv("EVIDENCE_BUCKET","security-evidence")
    key=f"{session_id}/events/{event_key}/frame_{frame_number:06d}.jpg"
    upload_bytes(bucket,key,frame_bytes,"image/jpeg")
    return key
