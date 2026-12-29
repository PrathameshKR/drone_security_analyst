from PIL import Image
import cv2
from .clip_model import ClipEncoder

_encoder=None
def get_encoder():
    global _encoder
    if _encoder is None: _encoder=ClipEncoder()
    return _encoder

def frame_embedding(frame):
    rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    return get_encoder().encode_image(Image.fromarray(rgb))
