# test_api.py
import requests
import sys

API = "http://127.0.0.1:8000/api/analyze_audio_detailed"
TEST_FILE = "harvard.wav"

def main():
    try:
        with open(TEST_FILE, "rb") as f:
            files = {"file": f}           # <-- backend expects form field named "file"
            print(f"POSTing {TEST_FILE} -> {API} ...")
            r = requests.post(API, files=files, timeout=60)
    except FileNotFoundError:
        print(f"File not found: {TEST_FILE}")
        sys.exit(1)
    except Exception as e:
        print("Request failed:", e)
        sys.exit(1)

    print("\n--- RESPONSE ---")
    print("Status Code:", r.status_code)
    print("Headers:", dict(r.headers))
    # always print raw text so we can see HTML error pages too
    print("\nBody (first 4000 chars):\n")
    print(r.text[:4000])

    # try decode JSON safely
    try:
        j = r.json()
        print("\n--- Parsed JSON ---")
        import json
        print(json.dumps(j, indent=2))
    except Exception as e:
        print("\n(No JSON) JSON decode error:", e)

if __name__ == "__main__":
    main()
