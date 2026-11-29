"""
OpenShorts Transcribe Backend
Supports custom language selection (Auto, bn, en, hi, ar, etc.)
"""
import os
import subprocess
import uuid
from faster_whisper import WhisperModel


class TranscribeBackend:
    def __init__(self, model_size="base", device="cpu", compute_type="int8"):
        print(f"[TranscribeBackend] Loading Faster-Whisper model ({model_size}) on {device}...")
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)

    def extract_audio_to_wav(self, video_path: str) -> str:
        unique_id = str(uuid.uuid4())[:8]
        wav_path = os.path.join("uploads", f"temp_audio_{unique_id}.wav")

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            wav_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return wav_path

    def get_video_duration(self, video_path: str) -> float:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return float(res.stdout.strip())
        except Exception:
            return 120.0

    def transcribe(self, video_path: str, language: str = "auto") -> dict:
        print(f"[TranscribeBackend] Extracting audio: {os.path.basename(video_path)}")
        wav_path = self.extract_audio_to_wav(video_path)
        total_dur = self.get_video_duration(video_path)

        lang_param = None if (not language or language == "auto") else language
        print(f"[TranscribeBackend] Target Language: {language} (Param: {lang_param})")

        all_segments = []
        detected_lang = language

        try:
            segments_gen, info = self.model.transcribe(
                wav_path,
                language=lang_param,
                beam_size=5,
                word_timestamps=True,
                vad_filter=True
            )
            detected_lang = info.language

            for seg in segments_gen:
                words_data = []
                if hasattr(seg, "words") and seg.words:
                    for w in seg.words:
                        if w.word.strip():
                            words_data.append({
                                "start": round(w.start, 2),
                                "end": round(w.end, 2),
                                "word": w.word.strip()
                            })
                if seg.text.strip():
                    all_segments.append({
                        "id": seg.id,
                        "start": round(seg.start, 2),
                        "end": round(seg.end, 2),
                        "text": seg.text.strip(),
                        "words": words_data
                    })

            # ২য় চেষ্টা: যদি কোনো কথা না পাওয়া যায়
            if not all_segments:
                print("[TranscribeBackend] Retrying without VAD filter...")
                segments_gen2, info2 = self.model.transcribe(
                    wav_path,
                    language=lang_param,
                    beam_size=3,
                    word_timestamps=False,
                    vad_filter=False
                )
                detected_lang = info2.language
                for seg in segments_gen2:
                    if seg.text.strip():
                        all_segments.append({
                            "id": seg.id,
                            "start": round(seg.start, 2),
                            "end": round(seg.end, 2),
                            "text": seg.text.strip(),
                            "words": []
                        })

        except Exception as e:
            print(f"[TranscribeBackend] Whisper note: {e}")

        finally:
            if os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                except Exception:
                    pass

        # ফলব্যাক যদি মিউজিক ভিডিও হয়
        if not all_segments:
            step = max(25.0, total_dur / 5.0)
            for i in range(5):
                st = round(i * step, 1)
                et = round(min(total_dur, st + 28.0), 1)
                all_segments.append({
                    "id": i + 1,
                    "start": st,
                    "end": et,
                    "text": f"VIRAL HIGHLIGHT #{i+1}",
                    "words": []
                })

        print(f"[TranscribeBackend] Done! Language: {detected_lang}, Segments: {len(all_segments)}")
        return {
            "language": detected_lang,
            "duration": round(total_dur, 2),
            "segments": all_segments
        }


if __name__ == "__main__":
    pass