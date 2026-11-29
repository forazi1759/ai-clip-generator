"""
OpenShorts Screencast Layout Engine
Displays screen recording on top half and presenter/camera inset on bottom half.
"""

def build_screencast_filter(ass_file_clean: str) -> str:
    """
    স্ক্রিন এবং ক্যামেরা ইনসেটের জন্য FFmpeg filtergraph তৈরি করে।
    """
    filter_graph = (
        f"[0:v]split=2[screen][cam];"
        f"[screen]crop=iw:ih*0.6:0:0,scale=1080:1152[top_screen];"
        f"[cam]crop=iw:ih*0.4:0:ih*0.6,scale=1080:768[bottom_cam];"
        f"[top_screen][bottom_cam]vstack=inputs=2[combined];"
        f"[combined]ass={ass_file_clean}[outv]"
    )
    return filter_graph