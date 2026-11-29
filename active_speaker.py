"""
OpenShorts Active Speaker & Face Detection Module
Uses OpenCV Haar Cascade to dynamically center the active speaker for 9:16 vertical crop.
"""
import cv2
import os

# Load OpenCV Haar Cascade for face detection
cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(cascade_path)

def get_active_speaker_shift(video_path: str, *args, **kwargs) -> float:
    """
    Calculates horizontal shift percentage (0.2 to 0.8, default 0.5) to keep speaker in center.
    Supports both (video_path, start_time, end_time) and (video_path, candidate_dict).
    """
    start_time = 0.0
    end_time = None

    if len(args) == 2:
        start_time = float(args[0])
        end_time = float(args[1])
    elif len(args) == 1:
        if isinstance(args[0], dict):
            start_time = float(args[0].get("start_time", 0.0))
            end_time = float(args[0].get("end_time", start_time + 10.0))
        else:
            try:
                start_time = float(args[0])
            except:
                pass
    
    if "start_time" in kwargs:
        start_time = float(kwargs["start_time"])
    if "end_time" in kwargs:
        end_time = float(kwargs["end_time"])
    if "candidate" in kwargs and isinstance(kwargs["candidate"], dict):
        start_time = float(kwargs["candidate"].get("start_time", start_time))
        end_time = float(kwargs["candidate"].get("end_time", end_time))

    if not os.path.exists(video_path):
        return 0.5

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0.5

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    start_frame = int(start_time * fps)
    end_frame = int(end_time * fps) if end_time else int(start_frame + (fps * 10))

    if total_frames > 0:
        start_frame = min(start_frame, int(total_frames - 1))
        end_frame = min(end_frame, int(total_frames))

    # Fast sampling: 8 evenly spaced frames
    sample_frames = []
    step = max(1, (end_frame - start_frame) // 8)
    for f in range(start_frame, end_frame, step):
        sample_frames.append(f)
        if len(sample_frames) >= 8:
            break

    centers_x = []
    width = None

    for f_idx in sample_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ret, frame = cap.read()
        if not ret or frame is None:
            continue

        if width is None:
            width = frame.shape[1]

        # Downscale for ultra-fast processing
        small = cv2.resize(frame, (640, int(640 * frame.shape[0] / frame.shape[1])))
        scale_x = frame.shape[1] / 640.0
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=4, minSize=(30, 30))
        if len(faces) > 0:
            largest_face = max(faces, key=lambda b: b[2] * b[3])
            x, y, w, h = largest_face
            center_x = (x + w / 2) * scale_x
            centers_x.append(center_x / width)

    cap.release()

    if centers_x:
        avg_shift = sum(centers_x) / len(centers_x)
        # Clamp shift between 0.2 and 0.8 to keep within video frame
        return max(0.2, min(0.8, avg_shift))

    return 0.5


def count_faces(video_path: str, *args, **kwargs) -> int:
    """
    Samples frames and counts max faces detected to determine single or multi-speaker layout.
    """
    start_time = 0.0
    end_time = None

    if len(args) == 2:
        start_time = float(args[0])
        end_time = float(args[1])
    elif len(args) == 1 and isinstance(args[0], dict):
        start_time = float(args[0].get("start_time", 0.0))
        end_time = float(args[0].get("end_time", start_time + 10.0))

    if "start_time" in kwargs:
        start_time = float(kwargs["start_time"])
    if "end_time" in kwargs:
        end_time = float(kwargs["end_time"])

    if not os.path.exists(video_path):
        return 1

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 1

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    start_frame = int(start_time * fps)
    sample_frames = [start_frame + int(fps * 1), start_frame + int(fps * 3), start_frame + int(fps * 5)]
    
    max_detected = 1
    for f_idx in sample_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ret, frame = cap.read()
        if not ret or frame is None:
            continue
        small = cv2.resize(frame, (640, int(640 * frame.shape[0] / frame.shape[1])))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=4, minSize=(30, 30))
        if len(faces) > max_detected:
            max_detected = len(faces)

    cap.release()
    return max_detected