"""
OpenShorts LLM Engine
Supports dynamic clip count and target duration prompts.
"""
import os
import json
import re
from dotenv import load_dotenv

load_dotenv()


class LLMBackend:
    def __init__(self, model_name=None):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model_name = model_name or os.getenv("LLM_MODEL", "gemini-1.5-flash")
        self._init_sdk()

    def _init_sdk(self):
        if not self.api_key:
            return
        try:
            from google import genai
            self.client_type = "new"
            self.client = genai.Client(api_key=self.api_key)
        except Exception:
            try:
                import google.generativeai as legacy_genai
                legacy_genai.configure(api_key=self.api_key)
                self.client_type = "legacy"
            except Exception:
                self.client_type = None

    def generate_json(self, *args, **kwargs) -> list:
        prompt_parts = [str(a) for a in args if isinstance(a, str)]
        for k, v in kwargs.items():
            if isinstance(v, str):
                prompt_parts.append(v)
        return self.analyze_transcript("\n".join(prompt_parts))

    def analyze_transcript(self, transcript_text: str, count: int = 3, target_duration: int = 30) -> list:
        if not self.api_key:
            print("[LLM] No GEMINI_API_KEY found.")
            return []

        min_sec = max(15, target_duration - 10)
        max_sec = target_duration + 10

        prompt = f"""You are a professional short-form video editor for TikTok, YouTube Shorts, and Instagram Reels.
Analyze this video transcript and extract EXACTLY the TOP {count} most viral, engaging, and complete moments.
Each moment MUST be around {target_duration} seconds long (strictly between {min_sec}s and {max_sec}s).
Make sure timestamps DO NOT overlap.

Transcript:
\"\"\"{transcript_text}\"\"\"

Return ONLY a valid JSON array of {count} objects, no markdown:
[
  {{
    "title": "Short Catchy Title",
    "start_time": 10.0,
    "end_time": {10.0 + target_duration},
    "virality_score": 95,
    "hook": "Strong first sentence hook",
    "reason": "Why this moment will captivate viewers"
  }}
]
"""

        models_to_try = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-1.5-flash-latest"]

        for m in models_to_try:
            try:
                raw = ""
                if getattr(self, "client_type", None) == "legacy":
                    import google.generativeai as legacy_genai
                    model = legacy_genai.GenerativeModel(m)
                    resp = model.generate_content(prompt)
                    raw = resp.text.strip()
                elif getattr(self, "client_type", None) == "new":
                    resp = self.client.models.generate_content(model=m, contents=prompt)
                    raw = resp.text.strip()
                else:
                    break

                match = re.search(r'\[\s*\{.*\}\s*\]', raw, re.DOTALL)
                clean = match.group(0) if match else raw.replace("```json", "").replace("```", "").strip()
                data = json.loads(clean)

                if isinstance(data, list) and len(data) > 0:
                    print(f"[LLM] Gemini ({m}) successfully returned {len(data)} clips for target {target_duration}s!")
                    return data
            except Exception as e:
                continue

        return []