import os
import sys
import time
import socket
import subprocess
import urllib.request
import webview

ROOT_DIR = r"E:\Tuhin sir PHP project\Project Done\ai-clip-generator"
VENV_PYTHON = os.path.join(ROOT_DIR, "venv", "Scripts", "python.exe")
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")

backend_proc = None
frontend_proc = None

def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(('127.0.0.1', port)) == 0

def wait_for_url(url: str, timeout: int = 45) -> bool:
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status in (200, 304, 404):
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    return False

def start_services():
    global backend_proc, frontend_proc

    # ১. ব্যাকগ্রাউন্ডে ব্যাকএন্ড সার্ভার চালু
    if not is_port_in_use(8000):
        backend_proc = subprocess.Popen(
            [VENV_PYTHON, "serve.py"],
            cwd=ROOT_DIR,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

    # ২. ব্যাকগ্রাউন্ডে ফ্রন্টএন্ড সার্ভার চালু
    if not is_port_in_use(3000):
        frontend_proc = subprocess.Popen(
            ["cmd.exe", "/c", "npm run dev"],
            cwd=FRONTEND_DIR,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

    # সার্ভার প্রস্তুত হওয়া পর্যন্ত অপেক্ষা
    wait_for_url("http://127.0.0.1:8000/health", timeout=30)
    wait_for_url("http://127.0.0.1:3000", timeout=45)

def on_closed():
    # উইন্ডো ক্লোজ করলে ব্যাকগ্রাউন্ডের সব প্রসেস একবারে বন্ধ করা
    try:
        subprocess.run("taskkill /F /IM node.exe >nul 2>&1", shell=True)
        if backend_proc:
            backend_proc.terminate()
        if frontend_proc:
            frontend_proc.terminate()
    except Exception:
        pass
    os._exit(0)

if __name__ == '__main__':
    start_services()

    # ৩. নেটিভ ডেক্সটপ অ্যাপ উইন্ডো তৈরি
    window = webview.create_window(
        title='OpenShorts Studio • AI Viral Clip Maker',
        url='http://127.0.0.1:3000',
        width=1400,
        height=900,
        min_size=(1080, 720),
        background_color='#090d16',
        text_select=True,
        zoomable=True
    )
    window.events.closed += on_closed
    webview.start(gui='edgechromium', debug=False)
