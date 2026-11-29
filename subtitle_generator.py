"""
OpenShorts Subtitle Generator (MrBeast & Multi-Style Dynamic Karaoke)
No generic banners. Pure spoken words with word-by-word active pop.
"""
import os

def format_ass_time(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs >= 100:
        cs = 99
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


STYLE_CONFIGS = {
    "mrbeast": {
        "fontsize": "74",
        "primary": "&H00FFFFFF&",    # Inactive: Crisp White
        "active": r"{\c&H0000FFFF&\fscx115\fscy115}", # Active: MrBeast Bright Yellow with Pop
        "outline": "&H00000000&",
        "outline_size": "6",
        "margin_v": "240"
    },
    "hormozi": {
        "fontsize": "78",
        "primary": "&H00FFFFFF&",    # White
        "active": r"{\c&H0000FF00&\fscx120\fscy120}", # Active: Hormozi Neon Green
        "outline": "&H00000000&",
        "outline_size": "7",
        "margin_v": "240"
    },
    "cyber": {
        "fontsize": "72",
        "primary": "&H00FFFF00&",    # Cyan Inactive
        "active": r"{\c&H00FF00FF&\fscx115\fscy115}", # Active: Neon Pink
        "outline": "&H001A0022&",
        "outline_size": "5",
        "margin_v": "240"
    },
    "minimal": {
        "fontsize": "66",
        "primary": "&H00CCCCCC&",
        "active": r"{\c&H00FFFFFF&\b1\fscx108\fscy108}", # Pure White Highlight
        "outline": "&H00000000&",
        "outline_size": "4",
        "margin_v": "240"
    }
}


def generate_ass_subtitles(
    segments: list = None,
    output_path: str = "temp_subs.ass",
    clip_start: float = 0.0,
    clip_end: float = 0.0,
    style_name: str = "mrbeast",
    **kwargs
) -> str:
    target_path = output_path or kwargs.get("output_ass_path") or "temp_subs.ass"
    os.makedirs(os.path.dirname(target_path) if os.path.dirname(target_path) else ".", exist_ok=True)
    
    segments = segments or []
    clip_duration = max(0.1, clip_end - clip_start)
    cfg = STYLE_CONFIGS.get(style_name.lower(), STYLE_CONFIGS["mrbeast"])

    ass_content = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: DynamicWord,Impact,{cfg['fontsize']},{cfg['primary']},&H000000FF,{cfg['outline']},&H80000000,-1,0,0,0,100,100,1,0,1,{cfg['outline_size']},0,2,40,40,{cfg['margin_v']},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]

    # Collect accurate word timestamps for this clip
    words_in_clip = []
    for seg in segments:
        seg_words = seg.get("words", [])
        if seg_words:
            for w in seg_words:
                w_start = float(w.get("start", 0))
                w_end = float(w.get("end", 0))
                w_text = w.get("word", "").strip()
                if w_end > clip_start and w_start < clip_end and w_text:
                    words_in_clip.append({
                        "word": w_text.upper(),
                        "start": max(0.0, w_start - clip_start),
                        "end": min(clip_duration, w_end - clip_start)
                    })
        else:
            s_start = float(seg.get("start", 0))
            s_end = float(seg.get("end", 0))
            s_text = seg.get("text", "").strip()
            if s_end > clip_start and s_start < clip_end and s_text:
                raw_words = s_text.split()
                if raw_words:
                    dur = (s_end - s_start) / len(raw_words)
                    for i, rw in enumerate(raw_words):
                        cur_start = s_start + (i * dur)
                        cur_end = cur_start + dur
                        if cur_end > clip_start and cur_start < clip_end:
                            words_in_clip.append({
                                "word": rw.upper(),
                                "start": max(0.0, cur_start - clip_start),
                                "end": min(clip_duration, cur_end - clip_start)
                            })

    # Group into 2 to 3 words per chunk (MrBeast fast pacing)
    chunk_size = 3
    for i in range(0, len(words_in_clip), chunk_size):
        chunk = words_in_clip[i:i + chunk_size]
        if not chunk:
            continue

        for active_idx, target_word in enumerate(chunk):
            w_start = target_word["start"]
            w_end = target_word["end"]
            if w_end <= w_start:
                w_end = w_start + 0.32

            line_parts = []
            for idx, w in enumerate(chunk):
                if idx == active_idx:
                    # Active Word Pop
                    line_parts.append(f"{cfg['active']}{w['word']}{{\\r\\fnImpact\\fs{cfg['fontsize']}\\b1\\c{cfg['primary']}}}")
                else:
                    line_parts.append(f"{{\\c{cfg['primary']}}}{w['word']}")

            dialogue_text = " ".join(line_parts)
            ass_content.append(
                f"Dialogue: 0,{format_ass_time(w_start)},{format_ass_time(w_end)},DynamicWord,,0,0,0,,{dialogue_text}"
            )

    with open(target_path, "w", encoding="utf-8") as f:
        f.write("\n".join(ass_content))

    return target_path