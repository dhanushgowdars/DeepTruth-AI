# test_audio_detailed.py
import requests

url = "http://127.0.0.1:8000/api/analyze_audio_detailed"
files = {"file": open("harvard.wav", "rb")}   # use the harvard.wav you already have

resp = requests.post(url, files=files)
print("Status:", resp.status_code)
try:
    print(resp.json())
except Exception:
    print(resp.text)
