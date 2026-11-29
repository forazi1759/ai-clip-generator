"""
OpenShorts Hook Overlay Engine
Generates FFmpeg text filter configurations for initial hook text overlays.
"""
import re
from typing import Dict, Any

def generate_hook_filter(hook_text: str, duration: float = 3.0) -> str:
    """
    ভিডিওর প্রথম ৩ সেকেন্ডে আকর্ষণীয় হুক টেক্সট দেখানোর FFmpeg filter string তৈরি করে।
    """
    if not hook_text:
        return ""

    # ক্ষতিকর ক্যারেক্টার ক্লিন করা
    clean_text = re.sub(r"[^\w\s\?!.,'-]", "", hook_text).upper().strip()
    if not clean_text:
        return ""

    # FFmpeg drawtext filter with fade in/out and background box
    filter_str = (
        f"drawtext=text='{clean_text}':font=Impact:fontsize=52:fontcolor=white:"
        f"bordercolor=black:borderw=4:x=(w-text_w)/2:y=280:"
        f"enable='between(t,0,{duration})':box=1:boxcolor=black@0.6:boxborderw=15"
    )
    return filter_str