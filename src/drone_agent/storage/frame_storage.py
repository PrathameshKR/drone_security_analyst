from config import setting
from .neon_storage import upload_bytes


def store_frame(frame, session_id, frame_number):
    import cv2

    ok, encoded = cv2.imencode(
        ".jpg",
        frame,
        [int(cv2.IMWRITE_JPEG_QUALITY), 88]
    )

    if not ok:
        raise RuntimeError("Could not encode frame")

    bucket = setting("FRAME_BUCKET", "surveillance-frames")
    key = f"{session_id}/frames/frame_{frame_number:06d}.jpg"

    upload_bytes(
        bucket,
        key,
        encoded.tobytes(),
        "image/jpeg"
    )

    return key