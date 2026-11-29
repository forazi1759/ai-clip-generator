"""
OpenShorts Studio Video Reframer (1080x1920 Clean & Dynamic Subtitles)
"""
import os
import subprocess
from subtitle_generator import generate_ass_subtitles
from active_speaker import get_active_speaker_shift

def render_reframe_clip(
    input_video: str,
    output_video: str,
    start_time: float,
    end_time: float,
    layout: str = "TRACK",
    transcript_segments: list = None,
    style_name: str = "mrbeast",
    **kwargs
):
    os.makedirs(os.path.dirname(output_video) if os.path.dirname(output_video) else ".", exist_ok=True)
    temp_dir = "temp"
    os.makedirs(temp_dir, exist_ok=True)

    base_name = os.path.splitext(os.path.basename(output_video))[0]
    ass_subtitle_path = os.path.join(temp_dir, f"{base_name}_{style_name}.ass")

    # Generate Subtitles (No banners!)
    generate_ass_subtitles(
        segments=transcript_segments or [],
        output_path=ass_subtitle_path,
        clip_start=start_time,
        clip_end=end_time,
        style_name=style_name
    )

    clean_ass = ass_subtitle_path.replace("\\", "/").replace(":", "\\:")
    duration = max(0.1, end_time - start_time)

    if layout == "SPLIT":
        filter_complex = (
            f"[0:v]crop=iw/2:ih:0:0,scale=1080:960:flags=lanczos,unsharp=5:5:0.8:3:3:0.4[top];"
            f"[0:v]crop=iw/2:ih:iw/2:0,scale=1080:960:flags=lanczos,unsharp=5:5:0.8:3:3:0.4[bottom];"
            f"[top][bottom]vstack=inputs=2[v_stacked];"
            f"[v_stacked]subtitles='{clean_ass}'[v]"
        )
    else:
        shift = get_active_speaker_shift(input_video, start_time, end_time)
        shift_pct = max(0.2, min(0.8, shift))
        filter_complex = (
            f"[0:v]crop=ih*(9/16):ih:(iw*{shift_pct}-ow/2):0,"
            f"scale=1080:1920:flags=lanczos,"
            f"unsharp=5:5:0.8:3:3:0.4,"
            f"subtitles='{clean_ass}'[v]"
        )

    cmd = [
        "ffmpeg", "-y",
        "-loglevel", "error",
        "-ss", f"{start_time:.3f}",
        "-t", f"{duration:.3f}",
        "-i", input_video,
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "18",
        "-b:v", "12000k",
        "-maxrate", "16000k",
        "-bufsize", "24000k",
        "-c:a", "aac",
        "-b:a", "256k",
        "-pix_fmt", "yuv420p",
        output_video
    ]

    print(f"[FFmpeg HD] Rendering ({style_name}): {output_video}")
    subprocess.run(cmd, check=True)

    if os.path.exists(ass_subtitle_path):
        try:
            os.remove(ass_subtitle_path)
        except:
            pass

    return output_video