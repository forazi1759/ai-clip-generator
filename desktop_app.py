import os
import sys
import threading
import time
import socket
import uvicorn
import webview

def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(('127.0.0.1', port)) == 0

def run_backend():
    # টার্মিনাল ছাড়া ব্যাকগ্রাউন্ড থ্রেডে সার্ভার চালানো
    from serve import app
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="error")

if __name__ == '__main__':
    # ১. ব্যাকএন্ড থ্রেড শুরু
    if not is_port_in_use(8000):
        t = threading.Thread(target=run_backend, daemon=True)
        t.start()
        time.sleep(1.5)

    # ২. নেটিভ উইন্ডোজ সফটওয়্যার উইন্ডো তৈরি
    window = webview.create_window(
        title='OpenShorts Studio • AI Viral Clip Maker',
        url='http://127.0.0.1:8000',
        width=1400,
        height=900,
        min_size=(1050, 720),
        background_color='#090d16',
        text_select=True,
        zoomable=True
    )
    # ক্রস (X) চাপলে সম্পূর্ণ অ্যাপ ও থ্রেড এক্সিট হবে
    webview.start(gui='edgechromium', debug=False)
    sys.exit(0)
