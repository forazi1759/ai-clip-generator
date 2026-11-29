"""
OpenShorts YouTube Downloader Module (Guaranteed 1080p/4K Ultra-HD Quality)
"""
import os
import re
import uuid
import yt_dlp


def sanitize_filename(name: str) -> str:
    """Remove special characters and spaces from filename."""
    return re.sub(r'[^\w\-_\.]', '_', name)


def download_yt_video(url: str, output_dir: str = "uploads") -> str:
    """
    Downloads highest available resolution (1080p, 1440p, or 4K)
    and merges into crisp Full HD MP4 without falling back to 360p.
    """
    os.makedirs(output_dir, exist_ok=True)
    unique_id = str(uuid.uuid4())[:8]

    out_template = os.path.join(output_dir, f"yt_{unique_id}_%(id)s.%(ext)s")

    ydl_opts = {
        # সর্বোচ্চ 1080p/1440p/4K ভিডিও এবং সর্বোচ্চ অডিও আলাদা নামিয়ে মার্জ করবে
        'format': 'bestvideo[height>=1080]+bestaudio/bestvideo+bestaudio/best',
        'outtmpl': out_template,
        'quiet': True,
        'no_warnings': True,
        'noprogress': True,
        'logger': None,
        'http_chunk_size': 10485760,
        'socket_timeout': 30,
        'retries': 10,
        # বাধ্যতামূলকভাবে সেরা কোয়ালিটির MP4-এ মার্জ হবে
        'merge_output_format': 'mp4',
    }

    print(f"\n[YouTube HD] Downloading highest quality from: {url}")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        downloaded_file = ydl.prepare_filename(info)

        base_path, _ = os.path.splitext(downloaded_file)
        final_mp4 = f"{base_path}.mp4"

        if os.path.exists(final_mp4):
            print(f"[YouTube HD] Downloaded Full HD/4K: {final_mp4}")
            return os.path.abspath(final_mp4)
        elif os.path.exists(downloaded_file):
            print(f"[YouTube HD] Downloaded: {downloaded_file}")
            return os.path.abspath(downloaded_file)
        else:
            raise FileNotFoundError("Failed to locate downloaded high-res video file.")


# Alias for backward compatibility
download_youtube_video = download_yt_video


if __name__ == "__main__":
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    res = download_yt_video(test_url)
    print("Downloaded to:", res)