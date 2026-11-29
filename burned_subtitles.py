"""
OpenShorts Advanced Subtitle Generator (Windows Safe Arial)
"""
import os
from typing import List, Dict, Any

def format_ass_time(seconds: float) -> str:
    m, sec = divmod(seconds, 60)
    h, m = divmod(m, 60)
    cs = int((sec - int(sec)) * 100)
    return f"{int(h)}:{int(m):02d}:{int(sec):02d}.{cs:02d}"

def generate_styled_ass(transcript_segments: List[Dict[str, Any]], start_time: float, end_time: float, output_ass_path: str) -> str:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ViralYellow,Arial,58,&H0000FFFF,&H00000000,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4,0,2,30,30,140,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    dialogues = []

    for seg in transcript_segments:
        seg_start = seg["start"]
        seg_end = seg["end"]

        if seg_end >= start_time and seg_start <= end_time:
            rel_start = max(0.0, seg_start - start_time)
            rel_end = min(end_time - start_time, seg_end - start_time)

            if rel_end > rel_start:
                t1 = format_ass_time(rel_start)
                t2 = format_ass_time(rel_end)
                text_clean = seg["text"].upper().replace("\n", " ").strip()
                if text_clean:
                    dialogues.append(f"Dialogue: 0,{t1},{t2},ViralYellow,,0,0,0,,{text_clean}")

    with open(output_ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(dialogues))

    return output_ass_path