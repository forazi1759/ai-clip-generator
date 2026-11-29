"""
OpenShorts Layout Picker (Auto-Detect with Safe Fallback)
"""
import os


def pick_layout(candidate: dict = None, video_path: str = None, **kwargs) -> str:
    """
    ভিডিওর ধরন অনুযায়ী layout নির্বাচন করে।
    - candidate বা kwargs যেভাবে পাঠানো হোক না কেন ক্র্যাশ করবে না।
    """
    if candidate and isinstance(candidate, dict) and candidate.get("layout"):
        return candidate["layout"]

    if not video_path or not os.path.exists(video_path):
        return "TRACK"

    try:
        from active_speaker import count_faces
        start = float(candidate.get("start_time", 0)) if candidate else 0.0
        end = float(candidate.get("end_time", start + 30)) if candidate else 30.0
        face_count = count_faces(video_path, start, end)

        if face_count >= 2:
            print(f"[LayoutPicker] Detected {face_count} faces → Using SPLIT layout")
            return "SPLIT"
    except Exception:
        pass

    return "TRACK"