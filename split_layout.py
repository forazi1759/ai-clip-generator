"""
OpenShorts Split Layout Compositor
Stacks two speakers/regions vertically for podcast or interview style shorts.
"""
import subprocess
import os
from ffmpeg_utils import execute_ffmpeg

def build_split_filter(width: int, height: int, ass_file_clean: str) -> str:
    """
    দুইটি ফোকাস অঞ্চলকে উপরে ও নিচে স্ট্যাক করার FFmpeg filtergraph তৈরি করে।
    """
    half_height = 1920 // 2
    filter_graph = (
        f"[0:v]split=2[top_src][bottom_src];"
        f"[top_src]crop=iw:ih/2:0:0,scale=1080:{half_height}[top];"
        f"[bottom_src]crop=iw:ih/2:0:ih/2,scale=1080:{half_height}[bottom];"
        f"[top][bottom]vstack=inputs=2[stacked];"
        f"[stacked]ass={ass_file_clean}[outv]"
    )
    return filter_graph