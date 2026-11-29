import os

# আপনার দেওয়া ফোল্ডার তালিকা
directories = [
    ".hallmark",
    "alembic",
    "assets",
    "bin",
    "cli",
    "cloud",
    "dashboard",
    "docs",
    "examples",
    "fonts",
    "integrations",
    "ops",
    "osrender",
    "remotion",
    "render-service",
    "screenshots",
    "skills",
    "tests",
    "uploads",
    "outputs"
]

# আপনার দেওয়া রুট ফাইলগুলোর তালিকা
files = [
    ".dockerignore",
    ".env.example",
    ".env",
    ".gitignore",
    "CLAUDE.md",
    "Dockerfile",
    "LICENSE",
    "NOTICE",
    "README.md",
    "active_speaker.py",
    "alembic.ini",
    "api_role.py",
    "app.py",
    "burned_subtitles.py",
    "camera_inset.py",
    "clip_selection.py",
    "design.md",
    "docker-compose.cloud.yml",
    "docker-compose.e2e.local.yml",
    "docker-compose.worker.yml",
    "docker-compose.yml",
    "edit_builder.py",
    "editor.py",
    "ffmpeg_utils.py",
    "file_hosts.py",
    "frame_sampler.py",
    "free_tools.py",
    "front.py",
    "front_proxy.py",
    "gemini_worker.py",
    "glama.json",
    "gpu_decode.py",
    "gpu_render.py",
    "hook_grounding.py",
    "hook_placement.py",
    "hooks.py",
    "jsonfile.py",
    "layout_picker.py",
    "layout_ranges.py",
    "llm_backend.py",
    "log_view.py",
    "main.py",
    "mcp_server.py",
    "mcp_stdio.py",
    "mcp_ui.py",
    "media_auth.py",
    "panel_layout.py",
    "pro_mode.py",
    "punch_in.py",
    "quality_probe.py",
    "recut.py",
    "reframe_v2.py",
    "remote_worker.py",
    "requirements-billing.txt",
    "requirements-cpu.lock",
    "requirements-gpu.lock",
    "requirements.txt",
    "restoring_static.py",
    "s3_uploader.py",
    "saasshorts.py",
    "scene_detection.py",
    "screencast_layout.py",
    "security_utils.py",
    "serve.py",
    "server.json",
    "social_metrics.py",
    "social_platforms.py",
    "source_cache.py",
    "split_layout.py",
    "ssrf_guard.py",
    "subtitles.py",
    "thumbnail.py",
    "transcribe_backends.py",
    "translate.py",
    "twitch_signals.py",
    "verify_aesthetic.py",
    "verify_custom_hook.py",
    "verify_hooks.py",
    "watermarked.py",
    "worker.py",
    "yt_account.py",
    "yt_clients.py"
]

def create_structure():
    print("🚀 Creating OpenShorts Root Directory Structure...")
    
    # ফোল্ডার তৈরি
    for folder in directories:
        os.makedirs(folder, exist_ok=True)
        print(f"📁 Created folder: {folder}/")

    # ফাইল তৈরি
    for file in files:
        if not os.path.exists(file):
            with open(file, 'w', encoding='utf-8') as f:
                pass  # ফাঁকা ফাইল তৈরি করবে
            print(f"📄 Created file: {file}")

    print("\n✅ All Folders and Files Created Successfully!")

if __name__ == "__main__":
    create_structure()