import os
import re
import cv2
import json
import wave
import uuid
import shutil
import zipfile
import logging
import hashlib
import subprocess
import numpy as np
from pathlib import Path
from typing import List, Optional
from concurrent.futures import ThreadPoolExecutor

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import yt_dlp
from faster_whisper import WhisperModel
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("OpenShorts")

BASE_DIR = Path(__file__).resolve().parent
TEMP_DIR = BASE_DIR / "temp"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Persistent History File for Tracking Previous Runs of the Same Video
CLIP_HISTORY_FILE = TEMP_DIR / "video_clip_history.json"

def load_clip_history() -> dict:
    if CLIP_HISTORY_FILE.exists():
        try:
            with open(CLIP_HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load clip history: {e}")
            return {}
    return {}

def save_clip_history(data: dict):
    try:
        with open(CLIP_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.warning(f"Could not save clip history: {e}")

def get_video_identifier(url_or_filepath: str) -> str:
    """Generates a stable key for YouTube URL or local file to track duplicate submissions."""
    if "youtube.com" in url_or_filepath or "youtu.be" in url_or_filepath:
        match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11})', url_or_filepath)
        if match:
            return f"yt_{match.group(1)}"
        return f"yt_{hashlib.md5(url_or_filepath.strip().encode()).hexdigest()}"
    else:
        try:
            if os.path.exists(url_or_filepath):
                h = hashlib.md5()
                with open(url_or_filepath, "rb") as f:
                    h.update(f.read(131072))
                return f"file_{h.hexdigest()}"
        except Exception:
            pass
        return f"file_{hashlib.md5(url_or_filepath.encode()).hexdigest()}"

def get_past_intervals(video_key: str) -> list:
    history = load_clip_history()
    if video_key in history:
        return history[video_key].get("intervals", [])
    return []

def record_past_intervals(video_key: str, new_clips: list):
    history = load_clip_history()
    entry = history.get(video_key, {"run_count": 0, "intervals": []})
    entry["run_count"] = entry.get("run_count", 0) + 1
    for c in new_clips:
        entry["intervals"].append({
            "start": float(c.get("start_time_raw", 0.0)),
            "end": float(c.get("end_time_raw", 0.0)),
            "title": str(c.get("title", ""))
        })
    history[video_key] = entry
    save_clip_history(history)

app = FastAPI(title="OpenShorts Studio API", version="3.8.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/output", StaticFiles(directory=str(OUTPUT_DIR)), name="output")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
gemini_client = None
if GEMINI_API_KEY:
    try:
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
        logger.info("Google Gemini Client initialized successfully.")
    except Exception as e:
        logger.warning(f"Could not initialize Gemini Client: {e}")

_whisper_model = None

def get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        cpu_cores = os.cpu_count() or 4
        logger.info(f"Loading Faster-Whisper (base on CPU, int8, {cpu_cores} threads)...")
        _whisper_model = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=cpu_cores)
    return _whisper_model

def get_nvenc_support() -> bool:
    """Real hardware encode test to ensure GPU encoding genuinely works"""
    try:
        test_cmd = [
            "ffmpeg", "-y", "-nostdin",
            "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.1",
            "-c:v", "h264_nvenc",
            "-f", "null", "-"
        ]
        res = subprocess.run(test_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4)
        return res.returncode == 0
    except Exception:
        return False

HAS_NVENC = get_nvenc_support()
logger.info(f"Verified NVENC Hardware Acceleration: {HAS_NVENC}")

class ProcessURLRequest(BaseModel):
    url: str
    num_clips: Optional[str] = "10 Clips"
    duration: Optional[str] = "30-40s (Standard Viral)"
    language: Optional[str] = "English"
    focus_mode: Optional[str] = "auto"
    aspect_ratio: Optional[str] = "9:16"

class RestyleRequest(BaseModel):
    clip_id: str
    style: str

# Smart Emoji Dictionary for High Retention
EMOJI_KEYWORDS = {
    "win": "🏆", "winner": "🏆", "won": "🏆", "kill": "💀", "died": "💀", "dead": "💀",
    "fire": "🔥", "flame": "🔥", "hot": "🔥", "insane": "🔥", "lit": "🔥",
    "money": "💰", "cash": "💰", "dollar": "💰", "rich": "💰", "million": "💸",
    "fast": "⚡", "speed": "⚡", "run": "⚡", "quick": "⚡",
    "crazy": "🤯", "unbelievable": "🤯", "shock": "😱", "omg": "😱", "wow": "🤯",
    "secret": "🔑", "tips": "💡", "idea": "💡", "hacks": "💡",
    "game": "🎮", "play": "🎮", "player": "🎮", "aim": "🎯", "target": "🎯", "headshot": "🎯",
    "love": "❤️", "best": "⭐", "danger": "⚠️", "warn": "⚠️", "warning": "⚠️",
    "funny": "😂", "lol": "😂", "haha": "😂", "laugh": "😂", "gun": "🔫", "car": "🚗"
}

def get_emoji_for_word(word: str) -> str:
    cleaned = re.sub(r'[^a-zA-Z]', '', word).lower()
    return EMOJI_KEYWORDS.get(cleaned, "")

def download_youtube_video(url: str, output_path: str) -> bool:
    logger.info(f"Downloading YouTube video: {url}")
    ydl_opts = {
        "format": "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": output_path,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "concurrent_fragment_downloads": 4,
        "http_chunk_size": 10485760,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return os.path.exists(output_path)

def extract_audio_16k_mono(video_path: str, audio_path: str) -> bool:
    cmd = [
        "ffmpeg", "-y", "-nostdin",
        "-i", video_path,
        "-vn", "-acodec", "pcm_s16le",
        "-ar", "16000", "-ac", "1",
        audio_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0 and os.path.exists(audio_path)

def transcribe_audio_file(audio_path: str, language_opt: str = "English") -> List[dict]:
    with wave.open(audio_path, "rb") as wf:
        n_frames = wf.getnframes()
        audio_bytes = wf.readframes(n_frames)
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

    model = get_whisper_model()
    lang_code = None
    if "Bengali" in language_opt or "বাংলা" in language_opt:
        lang_code = "bn"
    elif "Hindi" in language_opt or "हिंदी" in language_opt:
        lang_code = "hi"
    elif "Spanish" in language_opt:
        lang_code = "es"
    elif "English" in language_opt:
        lang_code = "en"

    segments, _ = model.transcribe(
        audio_np,
        language=lang_code,
        word_timestamps=True,
        beam_size=1,
        best_of=1,
        condition_on_previous_text=False,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=300)
    )

    results = []
    for seg in segments:
        words_data = []
        if seg.words:
            for w in seg.words:
                words_data.append({
                    "word": w.word.strip(),
                    "start": round(w.start, 2),
                    "end": round(w.end, 2)
                })
        results.append({
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text.strip(),
            "words": words_data
        })
    return results

def get_target_clip_count(num_clips_str: str) -> int:
    try:
        match = re.search(r'\d+', str(num_clips_str))
        return int(match.group()) if match else 5
    except Exception:
        return 5

def get_target_duration_bounds(duration_str: str) -> tuple:
    if "15-30" in duration_str:
        return 15.0, 30.0
    elif "30-40" in duration_str:
        return 30.0, 40.0
    elif "40-60" in duration_str:
        return 40.0, 60.0
    elif "60-90" in duration_str:
        return 60.0, 90.0
    return 30.0, 45.0

def build_smart_local_clip_metadata(segment_texts: list, index: int, start_s: float, end_s: float) -> dict:
    """Intelligent fallback that generates unique dialogue-based titles, captions, and hashtags from spoken words."""
    joined = " ".join(segment_texts).strip()
    words = re.findall(r'\b[A-Za-z0-9\']+\b', joined)
    
    sentences = [s.strip() for s in re.split(r'[.!?]+', joined) if len(s.strip()) > 8]
    first_sentence = sentences[0] if sentences else (joined[:45] if joined else f"Viral Moment #{index+1}")
    last_sentence = sentences[-1] if len(sentences) > 1 else first_sentence

    common_stop = {"the", "and", "is", "in", "it", "to", "this", "that", "you", "we", "he", "she", "for", "with", "on", "at", "from", "by", "about"}
    meaningful_words = [w.capitalize() for w in words if len(w) > 3 and w.lower() not in common_stop]
    unique_tags = list(dict.fromkeys(meaningful_words))[:4]
    
    tag_string = " ".join([f"#{t}" for t in unique_tags]) if unique_tags else "#TrendingClips #MustWatch"
    final_hashtags = f"{tag_string} #Reels #Shorts #FYP"

    title_words = words[:6]
    title = " ".join(title_words).capitalize() if title_words else f"Highlight Clip #{index+1}"
    hook = f'"{first_sentence[:50]}..."' if len(first_sentence) > 10 else f"Check out what happens at {int(start_s//60):02d}:{int(start_s%60):02d}!"
    caption = f'"{first_sentence}" 🔥 {last_sentence} What are your thoughts on this? 👇'

    return {
        "title": title,
        "hook": hook,
        "reason": f"High energy dialogue moment around {int(start_s//60):02d}:{int(start_s%60):02d}",
        "caption": caption,
        "hashtags": final_hashtags
    }

def find_viral_moments_ai(
    transcript_segments: List[dict],
    num_clips_req: str,
    duration_req: str,
    past_intervals: list = None
) -> List[dict]:
    target_count = get_target_clip_count(num_clips_req)
    min_dur, max_dur = get_target_duration_bounds(duration_req)

    full_text_with_ts = []
    for s in transcript_segments:
        full_text_with_ts.append(f"[{s['start']:.1f}s - {s['end']:.1f}s]: {s['text']}")
    joined_transcript = "\n".join(full_text_with_ts)

    exclusion_block = ""
    if past_intervals and len(past_intervals) > 0:
        intervals_str = "\n".join([f"- Previous Clip Range: {p['start']:.1f}s to {p['end']:.1f}s (Title: '{p.get('title', '')}')" for p in past_intervals[-30:]])
        exclusion_block = f"""
======================================================================
CRITICAL REQUIREMENT - MULTI-RUN EXCLUSION:
The user has ALREADY generated clips from this video during previous runs.
DO NOT reuse or overlap with the following previously extracted time ranges:
{intervals_str}

YOUR TASK:
Scan the REST of the transcript to discover {target_count} BRAND NEW, FRESH, and UNCLIPPED viral moments!
======================================================================
"""

    if gemini_client:
        prompt = f"""
You are an elite viral content strategist and copywriter for Instagram Reels, TikTok, and YouTube Shorts.
Analyze this video transcript and identify EXACTLY {target_count} most engaging viral clips.

{exclusion_block}

CRITICAL RULES FOR UNIQUE CAPTIONS & HASHTAGS:
1. Clip duration MUST be between {int(min_dur)} and {int(max_dur)} seconds.
2. EVERY SINGLE CLIP MUST HAVE A TOTALLY UNIQUE TITLE, CAPTION, AND HASHTAG SET:
   - "caption": Write an engaging 1-2 sentence description summarizing the EXACT dialogue, joke, drama, or action happening in THAT specific segment. Mention exact quotes or events from that segment with suitable emojis.
   - "hashtags": Generate 3 to 5 niche-specific hashtags matching the exact topic spoken in this segment followed by #Reels #Shorts #FYP.
   - "hook": The exact spoken line that grabs attention in the first 3 seconds.
   - "title": A punchy, click-worthy headline summarizing the specific event.

JSON OUTPUT SCHEMA (Strictly return valid JSON):
[
  {{
    "title": "Specific Event Title",
    "start_time": 12.5,
    "end_time": 45.0,
    "virality_score": 96,
    "hook": "Exact spoken opening quote",
    "reason": "Why this specific dialogue will trigger comments and shares",
    "caption": "Specific dialogue summary with emojis directly about this moment! 🔥",
    "hashtags": "#TopicSpecific1 #TopicSpecific2 #NicheTag #Reels #Shorts"
  }}
]

TRANSCRIPT:
{joined_transcript[:25000]}
"""
        try:
            temp_val = 0.75 if (past_intervals and len(past_intervals) > 0) else 0.4
            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=temp_val
                )
            )
            raw_text = response.text.strip()
            data = json.loads(raw_text)
            if isinstance(data, list) and len(data) > 0:
                validated = []
                for item in data[:target_count]:
                    s = float(item.get("start_time", 0))
                    e = float(item.get("end_time", s + min_dur))
                    if (e - s) < min_dur:
                        e = s + min_dur
                    if (e - s) > (max_dur + 10.0):
                        e = s + max_dur
                    validated.append({
                        "title": item.get("title", f"Viral Moment at {int(s)}s"),
                        "start_time": round(s, 2),
                        "end_time": round(e, 2),
                        "virality_score": int(item.get("virality_score", 92)),
                        "hook": item.get("hook", "Listen to this moment..."),
                        "reason": item.get("reason", "High-energy conversation hook"),
                        "caption": item.get("caption", f"You won't believe what was said here! 🔥 {item.get('title', '')}"),
                        "hashtags": item.get("hashtags", "#ViralClip #TrendingMoments #Reels #Shorts #FYP")
                    })
                return validated
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}. Switching to Smart Dynamic Local NLP fallback.")

    # Smart Dynamic Local Fallback
    clips = []
    total_len = transcript_segments[-1]["end"] if transcript_segments else 120.0
    step = max(30.0, total_len / (target_count + 1))
    offset = 15.0 if (past_intervals and len(past_intervals) > 0) else 0.0
    current = offset

    for i in range(target_count):
        s = min(current + 5.0, total_len - min_dur)
        e = min(s + min_dur + 5.0, total_len)
        if s < 0: s = 0.0
        if e <= s: e = s + 20.0

        sub_texts = [seg["text"] for seg in transcript_segments if seg["end"] >= s and seg["start"] <= e]
        meta = build_smart_local_clip_metadata(sub_texts, i, s, e)

        clips.append({
            "title": meta["title"],
            "start_time": round(s, 2),
            "end_time": round(e, 2),
            "virality_score": 94 - (i * 2),
            "hook": meta["hook"],
            "reason": meta["reason"],
            "caption": meta["caption"],
            "hashtags": meta["hashtags"]
        })
        current += step
        if current >= total_len:
            break
    return clips

def analyze_video_layout_and_tracking(video_path: str, start_time: float, duration: float, focus_mode: str = "auto") -> dict:
    if focus_mode == "gameplay":
        return {
            "mode": "single",
            "shift": 0.50,
            "label": "Portrait (Gameplay Action Focus)"
        }
    
    if focus_mode == "split":
        return {
            "mode": "split",
            "shift_top": 0.25,
            "shift_bottom": 0.75,
            "label": "Split Screen (Podcast 2-Person Focus)"
        }

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"mode": "single", "shift": 0.50, "label": "Centered Focus"}

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    face_centers = []
    corner_faces = 0
    total_faces = 0

    sample_count = 6
    interval = max(1.0, duration / sample_count)
    for i in range(sample_count):
        target_time_ms = max(0, (start_time + i * interval) * 1000)
        cap.set(cv2.CAP_PROP_POS_MSEC, target_time_ms)
        ret, frame = cap.read()
        if not ret:
            break
        small = cv2.resize(frame, (320, 180))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.2, 3, minSize=(20, 20))

        for (fx, fy, fw, fh) in faces:
            total_faces += 1
            cx = (fx + fw / 2.0) / 320.0
            face_size = fw / 320.0
            face_centers.append(cx)
            if (cx < 0.25 or cx > 0.75) or (face_size < 0.18):
                corner_faces += 1

    cap.release()

    if focus_mode == "face":
        if face_centers:
            avg_x = sum(face_centers) / len(face_centers)
            clamped_shift = round(max(0.15, min(0.85, avg_x)), 2)
            return {
                "mode": "single",
                "shift": clamped_shift,
                "label": "Speaker / Streamer Focus"
            }
        return {"mode": "single", "shift": 0.50, "label": "Speaker Focus"}

    if total_faces >= 3 and (corner_faces / total_faces) >= 0.50:
        return {
            "mode": "single",
            "shift": 0.50,
            "label": "Gameplay Action Focus"
        }

    if face_centers:
        left_faces = [x for x in face_centers if x < 0.45]
        right_faces = [x for x in face_centers if x > 0.55]
        if len(left_faces) >= 2 and len(right_faces) >= 2:
            return {
                "mode": "split",
                "shift_top": 0.25,
                "shift_bottom": 0.75,
                "label": "Split Screen (Podcast 2-Person)"
            }
        avg_shift = round(sum(face_centers) / len(face_centers), 2)
        return {
            "mode": "single",
            "shift": max(0.20, min(0.80, avg_shift)),
            "label": "Speaker Focus"
        }

    return {
        "mode": "single",
        "shift": 0.50,
        "label": "Gameplay Action Focus"
    }

def generate_ass_subtitles(clip_segments: List[dict], clip_start: float, clip_end: float, output_ass_path: str, style_name: str = "mrbeast", aspect_ratio: str = "9:16"):
    if aspect_ratio == "16:9":
        play_x, play_y, margin_v, scale_mul = 1920, 1080, 120, 2.5
    elif aspect_ratio == "1:1":
        play_x, play_y, margin_v, scale_mul = 1080, 1080, 140, 2.4
    elif aspect_ratio == "4:5":
        play_x, play_y, margin_v, scale_mul = 1080, 1350, 220, 2.8
    else: # 9:16 (Reels & Shorts)
        play_x, play_y, margin_v, scale_mul = 1080, 1920, 380, 3.6

    styles_conf = {
        "mrbeast": {
            "font": "Impact", "size": 24, "primary": "&H0000FFFF", "highlight": "&H0000FFFF",
            "outline": "&H00000000", "outline_w": 3.0, "shadow": 2.0, "transform": "upper"
        },
        "hormozi": {
            "font": "Arial Black", "size": 22, "primary": "&H0000FF00", "highlight": "&H0000FF00",
            "outline": "&H00000000", "outline_w": 2.5, "shadow": 2.0, "transform": "upper"
        },
        "cyber": {
            "font": "Trebuchet MS", "size": 23, "primary": "&H00FF00FF", "highlight": "&H00FFFF00",
            "outline": "&H00000000", "outline_w": 2.5, "shadow": 1.5, "transform": "upper"
        },
        "minimal": {
            "font": "Helvetica", "size": 20, "primary": "&H00FFFFFF", "highlight": "&H0000D7FF",
            "outline": "&H00202020", "outline_w": 1.5, "shadow": 1.0, "transform": "none"
        }
    }
    st = styles_conf.get(style_name.lower(), styles_conf["mrbeast"])

    def format_ts(seconds):
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int((seconds - int(seconds)) * 100)
        return f"{h:01d}:{m:02d}:{s:02d}.{cs:02d}"

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_x}
PlayResY: {play_y}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{st['font']},{int(st['size'] * scale_mul)},{st['primary']},{st['primary']},{st['outline']},{st['outline']},-1,0,0,0,100,100,0,0,1,{st['outline_w'] * 3},{st['shadow'] * 3},2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    all_words = []
    for seg in clip_segments:
        for w in seg.get("words", []):
            if w["end"] > clip_start and w["start"] < clip_end:
                all_words.append(w)

    chunk_size = 3
    for i in range(0, len(all_words), chunk_size):
        chunk = all_words[i:i + chunk_size]
        if not chunk:
            continue
        c_start = max(0.0, chunk[0]["start"] - clip_start)
        c_end = max(c_start + 0.4, chunk[-1]["end"] - clip_start)

        for active_idx, target_word in enumerate(chunk):
            w_start = max(0.0, target_word["start"] - clip_start)
            w_end = max(w_start + 0.2, target_word["end"] - clip_start)
            styled_words = []
            for idx, w in enumerate(chunk):
                raw_w = w["word"].strip()
                emoji = get_emoji_for_word(raw_w)
                display_w = f"{raw_w} {emoji}".strip() if emoji else raw_w

                if st["transform"] == "upper":
                    display_w = display_w.upper()
                if idx == active_idx:
                    styled_words.append(f"{{\\c{st['highlight']}\\fscx115\\fscy115}}{display_w}{{\\r}}")
                else:
                    styled_words.append(f"{{\\c{st['primary']}}}{display_w}{{\\r}}")
            line = " ".join(styled_words)
            events.append(f"Dialogue: 0,{format_ts(w_start)},{format_ts(w_end)},Default,,0,0,0,,{line}")

    with open(output_ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))

def render_short_video(
    source_video: str,
    start_time: float,
    end_time: float,
    layout_info: dict,
    ass_sub_path: str,
    output_mp4_path: str,
    aspect_ratio: str = "9:16"
) -> bool:
    duration = end_time - start_time
    ass_filename = os.path.basename(ass_sub_path)
    sub_filter_str = f"ass='{ass_filename}'"

    shift = float(layout_info.get("shift", 0.50))

    # Multi-Ratio Video Crop & Scaling with Strict SAR 1:1 for Instagram
    if aspect_ratio == "16:9":
        filter_complex = (
            f"[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,"
            f"{sub_filter_str},setsar=1:1[outv]"
        )
    elif aspect_ratio == "1:1":
        filter_complex = (
            f"[0:v]crop=w='min(iw,ih)':h='min(iw,ih)':x='trunc(max(0\\,min(iw-ow\\,(iw-ow)*{shift})))':y=0,"
            f"scale=1080:1080:flags=bicubic,{sub_filter_str},setsar=1:1[outv]"
        )
    elif aspect_ratio == "4:5":
        filter_complex = (
            f"[0:v]crop=w='trunc(ih*4/10)*2':h='ih':x='trunc(max(0\\,min(iw-ow\\,(iw-ow)*{shift})))':y=0,"
            f"scale=1080:1350:flags=bicubic,{sub_filter_str},setsar=1:1[outv]"
        )
    else:
        # Default 9:16 (Instagram Reels / TikTok / Shorts)
        if layout_info.get("mode") == "split":
            filter_complex = (
                f"[0:v]crop=w='trunc(ih*9/32)*2':h='ih':x='trunc(max(0\\,min(iw-ow\\,(iw-ow)*{layout_info.get('shift_top', 0.25)})))':y=0,scale=1080:960:flags=bicubic[top];"
                f"[0:v]crop=w='trunc(ih*9/32)*2':h='ih':x='trunc(max(0\\,min(iw-ow\\,(iw-ow)*{layout_info.get('shift_bottom', 0.75)})))':y=0,scale=1080:960:flags=bicubic[bot];"
                f"[top][bot]vstack=inputs=2[v_stacked];"
                f"[v_stacked]{sub_filter_str},setsar=1:1[outv]"
            )
        else:
            filter_complex = (
                f"[0:v]crop=w='trunc(ih*9/32)*2':h='ih':x='trunc(max(0\\,min(iw-ow\\,(iw-ow)*{shift})))':y=0,"
                f"scale=1080:1920:flags=bicubic,{sub_filter_str},setsar=1:1[outv]"
            )

    # Instagram Reels Strict Compatibility Specs: yuv420p + 30fps + FastStart
    enc_args = [
        "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23",
        "-pix_fmt", "yuv420p", "-r", "30"
    ] if HAS_NVENC else [
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-r", "30", "-threads", "0"
    ]

    audio_filter = "loudnorm=I=-16:TP=-1.5:LRA=11"

    cmd = [
        "ffmpeg", "-y", "-nostdin",
        "-ss", str(start_time),
        "-t", str(duration),
        "-i", os.path.abspath(source_video),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "0:a?",
        *enc_args,
        "-af", audio_filter,
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        "-movflags", "+faststart",
        os.path.abspath(output_mp4_path)
    ]

    res = subprocess.run(cmd, cwd=str(OUTPUT_DIR), capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(output_mp4_path):
        return True

    # Safe CPU Fallback
    fallback_cmd = [
        "ffmpeg", "-y", "-nostdin",
        "-ss", str(start_time),
        "-t", str(duration),
        "-i", os.path.abspath(source_video),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "0:a?",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        "-movflags", "+faststart",
        os.path.abspath(output_mp4_path)
    ]
    fb_res = subprocess.run(fallback_cmd, cwd=str(OUTPUT_DIR), capture_output=True, text=True)
    return fb_res.returncode == 0 and os.path.exists(output_mp4_path)

def generate_thumbnail(video_path: str, thumb_path: str):
    cmd = [
        "ffmpeg", "-y", "-nostdin",
        "-ss", "00:00:01",
        "-i", video_path,
        "-vframes", "1",
        "-q:v", "3",
        thumb_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def process_single_clip_task(idx: int, vm: dict, video_source_path: str, transcript: List[dict], focus_mode: str, aspect_ratio: str, session_id: str) -> Optional[dict]:
    base_clip_id = f"clip_{session_id}_{idx+1}"
    active_style = "mrbeast"
    final_clip_id = f"{base_clip_id}_{active_style}"

    ass_path = str(OUTPUT_DIR / f"{final_clip_id}.ass")
    mp4_path = str(OUTPUT_DIR / f"{final_clip_id}.mp4")
    thumb_path = str(OUTPUT_DIR / f"{final_clip_id}.jpg")
    meta_path = str(TEMP_DIR / f"{base_clip_id}_meta.json")

    layout_info = analyze_video_layout_and_tracking(
        video_source_path,
        vm["start_time"],
        vm["end_time"] - vm["start_time"],
        focus_mode=focus_mode
    )

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({
            "base_clip_id": base_clip_id,
            "session_id": session_id,
            "video_source": video_source_path,
            "start_time": vm["start_time"],
            "end_time": vm["end_time"],
            "layout_info": layout_info,
            "transcript": transcript,
            "aspect_ratio": aspect_ratio,
            "title": vm["title"],
            "virality_score": vm["virality_score"],
            "hook": vm["hook"],
            "reason": vm["reason"],
            "caption": vm.get("caption", ""),
            "hashtags": vm.get("hashtags", "")
        }, f, indent=2)

    generate_ass_subtitles(transcript, vm["start_time"], vm["end_time"], ass_path, style_name=active_style, aspect_ratio=aspect_ratio)

    render_success = render_short_video(
        video_source_path,
        vm["start_time"],
        vm["end_time"],
        layout_info,
        ass_path,
        mp4_path,
        aspect_ratio=aspect_ratio
    )

    if render_success:
        generate_thumbnail(mp4_path, thumb_path)
        clip_dur = round(vm["end_time"] - vm["start_time"], 1)
        return {
            "idx": idx,
            "id": str(idx + 1),
            "clip_id": final_clip_id,
            "base_clip_id": base_clip_id,
            "session_id": session_id,
            "title": vm["title"],
            "start_time": f"{int(vm['start_time']//60):02d}:{int(vm['start_time']%60):02d}",
            "end_time": f"{int(vm['end_time']//60):02d}:{int(vm['end_time']%60):02d}",
            "start_time_raw": vm["start_time"],
            "end_time_raw": vm["end_time"],
            "duration": f"{clip_dur}s",
            "virality_score": vm["virality_score"],
            "hook": vm["hook"],
            "reason": vm["reason"],
            "caption": vm.get("caption", ""),
            "hashtags": vm.get("hashtags", ""),
            "layout": f"{aspect_ratio} ({layout_info.get('label', 'Auto Reframed')})",
            "aspect_ratio": aspect_ratio,
            "video_url": f"http://localhost:8000/output/{final_clip_id}.mp4",
            "thumbnail_url": f"http://localhost:8000/output/{final_clip_id}.jpg",
            "style": active_style
        }
    return None

def process_video_pipeline(
    video_source_path: str,
    num_clips_req: str,
    duration_req: str,
    language_req: str,
    focus_mode: str = "auto",
    aspect_ratio: str = "9:16",
    video_identifier: str = ""
) -> tuple:
    session_id = uuid.uuid4().hex[:8]
    audio_path = str(TEMP_DIR / f"{session_id}_audio.wav")

    logger.info("Pipeline Step 1: Extracting 16kHz mono audio...")
    if not extract_audio_16k_mono(video_source_path, audio_path):
        raise HTTPException(status_code=500, detail="Failed to extract audio from video.")

    logger.info("Pipeline Step 2: High-speed transcription with Faster-Whisper...")
    transcript = transcribe_audio_file(audio_path, language_req)
    if not transcript:
        raise HTTPException(status_code=400, detail="No transcript speech detected.")

    past_intervals = get_past_intervals(video_identifier) if video_identifier else []
    if past_intervals:
        logger.info(f"Re-analysis detected! Found {len(past_intervals)} previous intervals to exclude.")

    logger.info("Pipeline Step 3: Detecting viral moments and generating contextual captions/hashtags...")
    viral_moments = find_viral_moments_ai(transcript, num_clips_req, duration_req, past_intervals=past_intervals)

    logger.info(f"Pipeline Step 4 & 5: Parallel rendering of {len(viral_moments)} clips in {aspect_ratio} for Instagram Reels...")
    generated_clips = []
    
    max_workers = min(3, os.cpu_count() or 2)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(
                process_single_clip_task,
                idx, vm, video_source_path, transcript, focus_mode, aspect_ratio, session_id
            )
            for idx, vm in enumerate(viral_moments)
        ]
        for f in futures:
            res = f.result()
            if res:
                generated_clips.append(res)

    generated_clips.sort(key=lambda x: x["idx"])
    for c in generated_clips:
        del c["idx"]

    if not generated_clips:
        logger.error("No clips could be rendered. Please check the logs.")
        raise HTTPException(status_code=500, detail="ভিডিও ক্লিপ রেন্ডারিং ব্যর্থ হয়েছে।")

    if video_identifier:
        record_past_intervals(video_identifier, generated_clips)

    return generated_clips, session_id

@app.post("/api/process-url")
async def process_url_endpoint(req: ProcessURLRequest):
    if not req.url:
        raise HTTPException(status_code=400, detail="YouTube URL is required.")
    session_id = uuid.uuid4().hex[:8]
    raw_video = str(TEMP_DIR / f"{session_id}_raw.mp4")
    ok = download_youtube_video(req.url, raw_video)
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to download YouTube video.")
    
    video_key = get_video_identifier(req.url)
    clips, sess_id = process_video_pipeline(
        raw_video,
        req.num_clips or "10 Clips",
        req.duration or "30-40s (Standard Viral)",
        req.language or "English",
        focus_mode=req.focus_mode or "auto",
        aspect_ratio=req.aspect_ratio or "9:16",
        video_identifier=video_key
    )
    return {"success": True, "session_id": sess_id, "clips": clips}

@app.post("/api/process-upload")
async def process_upload_endpoint(
    file: UploadFile = File(...),
    num_clips: str = Form("10 Clips"),
    duration: str = Form("30-40s (Standard Viral)"),
    language: str = Form("English"),
    focus_mode: str = Form("auto"),
    aspect_ratio: str = Form("9:16")
):
    session_id = uuid.uuid4().hex[:8]
    ext = os.path.splitext(file.filename)[1] or ".mp4"
    raw_video = str(TEMP_DIR / f"{session_id}_upload{ext}")
    with open(raw_video, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    video_key = get_video_identifier(raw_video)
    clips, sess_id = process_video_pipeline(
        raw_video,
        num_clips,
        duration,
        language,
        focus_mode=focus_mode,
        aspect_ratio=aspect_ratio,
        video_identifier=video_key
    )
    return {"success": True, "session_id": sess_id, "clips": clips}

@app.post("/api/render-style")
@app.post("/api/restyle-clip")
async def restyle_clip_endpoint(req: RestyleRequest):
    target_style = req.style.lower()
    base_clip_id = re.sub(r'_(mrbeast|hormozi|cyber|minimal)$', '', req.clip_id)
    meta_path = TEMP_DIR / f"{base_clip_id}_meta.json"

    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="Clip metadata expired or not found.")

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    new_clip_id = f"{base_clip_id}_{target_style}"
    new_ass_path = str(OUTPUT_DIR / f"{new_clip_id}.ass")
    new_mp4_path = str(OUTPUT_DIR / f"{new_clip_id}.mp4")
    new_thumb_path = str(OUTPUT_DIR / f"{new_clip_id}.jpg")

    aspect_ratio = meta.get("aspect_ratio", "9:16")

    generate_ass_subtitles(
        meta["transcript"],
        meta["start_time"],
        meta["end_time"],
        new_ass_path,
        style_name=target_style,
        aspect_ratio=aspect_ratio
    )

    ok = render_short_video(
        meta["video_source"],
        meta["start_time"],
        meta["end_time"],
        meta["layout_info"],
        new_ass_path,
        new_mp4_path,
        aspect_ratio=aspect_ratio
    )

    if not ok:
        raise HTTPException(status_code=500, detail="Failed to restyle video.")

    generate_thumbnail(new_mp4_path, new_thumb_path)

    return {
        "success": True,
        "clip_id": new_clip_id,
        "video_url": f"http://localhost:8000/output/{new_clip_id}.mp4",
        "thumbnail_url": f"http://localhost:8000/output/{new_clip_id}.jpg",
        "style": target_style
    }

@app.get("/api/download-zip/{session_id}")
async def download_all_zip_endpoint(session_id: str):
    zip_path = TEMP_DIR / f"OpenShorts_{session_id}.zip"
    mp4_files = list(OUTPUT_DIR.glob(f"clip_{session_id}_*.mp4"))

    if not mp4_files:
        raise HTTPException(status_code=404, detail="No video clips found for this batch session.")

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for f in mp4_files:
            zipf.write(f, arcname=f.name)

    return FileResponse(
        path=str(zip_path),
        filename=f"OpenShorts_Viral_Clips_{session_id}.zip",
        media_type="application/zip"
    )

@app.get("/api/download/{clip_id}")
async def download_clip_endpoint(clip_id: str):
    file_path = OUTPUT_DIR / f"{clip_id}.mp4"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Requested video file does not exist.")
    return FileResponse(
        path=str(file_path),
        filename=f"viral_short_{clip_id}.mp4",
        media_type="video/mp4"
    )

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "gemini_active": bool(gemini_client),
        "nvenc": HAS_NVENC
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("serve:app", host="0.0.0.0", port=8000, reload=True)