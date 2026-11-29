"""
OpenShorts Clip Selection Engine (User-Defined Count & Duration)
"""
from llm_backend import LLMBackend


def _make_fallback_clips(segments: list, count: int = 3, target_duration: int = 30) -> list:
    total = segments[-1]["end"] if segments else 120.0
    clips = []
    clip_len = float(target_duration)

    if total <= clip_len:
        step = 0.0
    else:
        step = max(5.0, (total - clip_len) / max(1, count - 1))

    for i in range(count):
        st = round(min(total - 10.0, i * step), 1)
        et = round(min(total, st + clip_len), 1)
        if et - st < 12.0:
            st = max(0.0, et - min(15.0, total))

        matching_segs = [s for s in (segments or []) if s["start"] >= st]
        hook = matching_segs[0].get("text", f"Key moment #{i+1}")[:140] if matching_segs else f"Viral highlight #{i+1}"

        clips.append({
            "title": f"Top Viral Highlight #{i+1}",
            "start_time": st,
            "end_time": et,
            "virality_score": max(75, 96 - (i * 3)),
            "hook": hook,
            "reason": f"Top engagement segment with {target_duration}s targeted length."
        })

    return clips[:count]


def select_viral_clips(segments: list, count: int = 3, target_duration: int = 30) -> list:
    count = max(1, min(10, int(count)))
    target_duration = max(15, min(90, int(target_duration)))

    if not segments:
        return _make_fallback_clips([], count=count, target_duration=target_duration)

    lines = [f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in segments]
    transcript = "\n".join(lines)

    print(f"[ClipSelection] Requesting {count} clips (~{target_duration}s each) via AI...")
    candidates = []
    try:
        llm = LLMBackend()
        candidates = llm.analyze_transcript(transcript, count=count, target_duration=target_duration)
    except Exception as e:
        print(f"[ClipSelection] AI error: {e}")

    valid = []
    if isinstance(candidates, list):
        max_dur = segments[-1]["end"]
        for c in candidates:
            if not isinstance(c, dict):
                continue
            try:
                st = float(c.get("start_time", 0))
                et = float(c.get("end_time", st + target_duration))
            except (ValueError, TypeError):
                continue

            if et - st < 10:
                et = st + target_duration
            st = max(0.0, min(st, max_dur - 10))
            et = min(max_dur, max(et, st + 12))

            valid.append({
                "title": str(c.get("title", f"Viral Clip #{len(valid)+1}"))[:80],
                "start_time": round(st, 1),
                "end_time": round(et, 1),
                "virality_score": int(c.get("virality_score", 90)),
                "hook": str(c.get("hook", ""))[:200],
                "reason": str(c.get("reason", "Strong hook and audience retention."))[:300]
            })

    # যদি সংখ্যা কম হয়, তবে ফলব্যাক দিয়ে ইউজারের চাওয়া সংখ্যা পূরণ করা হবে
    if len(valid) < count:
        fb = _make_fallback_clips(segments, count=count, target_duration=target_duration)
        existing_starts = {v["start_time"] for v in valid}
        for f in fb:
            if len(valid) >= count:
                break
            if f["start_time"] not in existing_starts:
                valid.append(f)
                existing_starts.add(f["start_time"])

    result = valid[:count]
    print(f"-> Selected {len(result)} clips matching user preferences.")
    return result