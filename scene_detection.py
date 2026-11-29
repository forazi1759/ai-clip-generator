"""
OpenShorts Scene Detection Module
Uses PySceneDetect to identify visual cut boundaries.
"""
from typing import List
from scenedetect import detect, ContentDetector, SceneManager, open_video

def detect_scenes(video_path: str, threshold: float = 27.0) -> List[float]:
    """
    ভিডিও স্ক্যান করে নতুন সিন বা শটের পরিবর্তনের টাইমস্ট্যাম্প (সেকেন্ডে) প্রদান করে।
    """
    print(f"[SceneDetection] Scanning scenes for: {video_path}")
    try:
        scene_list = detect(video_path, ContentDetector(threshold=threshold))
        timestamps = []
        for scene in scene_list:
            timestamps.append(round(scene[0].get_seconds(), 2))
        return timestamps
    except Exception as e:
        print(f"[SceneDetection Warning]: {e}. Returning empty list.")
        return []