"""
OpenShorts FFmpeg Helper Utilities
Handles video probes, resolution checks, and subprocess execution.
"""
import json
import subprocess
import os
from typing import Dict, Any, Tuple

def probe_video(video_path: str) -> Dict[str, Any]:
    """
    ffprobe ব্যবহার করে ভিডিওর প্রস্থ, উচ্চতা, ডিউরেশন এবং FPS বের করে।
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        video_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
        format_info = data.get("format", {})

        if not video_stream:
            raise ValueError("No valid video stream found in file.")

        width = int(video_stream.get("width", 0))
        height = int(video_stream.get("height", 0))
        duration = float(format_info.get("duration", 0.0))

        # FPS হিসাব করা
        r_frame_rate = video_stream.get("r_frame_rate", "30/1")
        num, den = map(int, r_frame_rate.split('/')) if '/' in r_frame_rate else (30, 1)
        fps = num / den if den != 0 else 30.0

        return {
            "width": width,
            "height": height,
            "duration": duration,
            "fps": fps,
            "codec": video_stream.get("codec_name", "unknown")
        }
    except Exception as e:
        print(f"[FFmpeg Probe Error]: {e}")
        # ডিফল্ট ফলব্যাক মান
        return {"width": 1920, "height": 1080, "duration": 0.0, "fps": 30.0, "codec": "h264"}

def execute_ffmpeg(cmd: list, cwd: str = None) -> bool:
    """
    সরাসরি FFmpeg কমান্ড রান করে এবং ত্রুটি থাকলে বিস্তারিত প্রকাশ করে।
    """
    try:
        res = subprocess.run(cmd, check=True, cwd=cwd, capture_output=True, text=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[FFmpeg Exec Error]: {e.stderr}")
        raise RuntimeError(f"FFmpeg command failed: {e.stderr}")