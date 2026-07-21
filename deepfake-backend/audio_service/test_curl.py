import requests

url = "http://127.0.0.1:8000/api/analyze_audio_detailed"
with open("harvard.wav","rb") as f:
    r = requests.post(url, files={"file": f})
print("status:", r.status_code)
print(r.text)
