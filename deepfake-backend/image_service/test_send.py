# test_send.py - quick client test (requires requests)
import requests
import sys

URL = "http://127.0.0.1:8001/api/image/analyze"
# set path to a local image relative to this script or absolute
IMAGE_PATH = "samples/test.jpg"

def main():
    files = {"file": open(IMAGE_PATH, "rb")}
    try:
        r = requests.post(URL, files=files, timeout=20)
        print("status_code:", r.status_code)
        try:
            print("json:", r.json())
        except Exception:
            print("text:", r.text)
    except Exception as e:
        print("Request failed:", e)

if __name__ == "__main__":
    main()
