import requests

TEST_FILE = "harvard.wav"
url = "http://127.0.0.1:8000/api/analyze_audio_detailed"

print(f"Sending {TEST_FILE} to {url}...\n")
with open(TEST_FILE, "rb") as f:
    files = {"file": f}
    response = requests.post(url, files=files)
    
print("--- API Response ---")
print("Status Code:", response.status_code)
try:
    print(response.json())
except Exception:
    print("Error decoding response:", response.text)
