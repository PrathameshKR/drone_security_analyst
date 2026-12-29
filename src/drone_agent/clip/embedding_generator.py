from functools import lru_cache
from PIL import Image


@lru_cache(maxsize=1)
def get_encoder():
    from .clip_model import ClipEncoder

    return ClipEncoder()


def frame_embedding(frame):
    import cv2

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    image = Image.fromarray(rgb)

    return get_encoder().encode_image(image)