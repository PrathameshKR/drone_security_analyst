class ByteTrackTracker:

    def __init__(self, model_name="yolo11n.pt", confidence=0.35):
        from ultralytics import YOLO

        self.model = YOLO(model_name)
        self.confidence = confidence

    def update(self, frame):

        result = self.model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            conf=self.confidence,
            verbose=False
        )[0]

        output = []

        if result.boxes is None:
            return output

        for box in result.boxes:

            if box.id is None:
                continue

            cls_id = int(box.cls[0])

            output.append({
                "track_id": int(box.id[0]),
                "class_name": self.model.names[cls_id],
                "confidence": float(box.conf[0]),
                "bbox": [
                    float(v)
                    for v in box.xyxy[0].tolist()
                ]
            })

        return output