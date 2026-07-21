# quick_test_api.py
import requests, json
files = {'file': open('samples/test.jpg','rb')}
r = requests.post("http://127.0.0.1:8010/api/image/analyze", files=files, timeout=30)
print("Status", r.status_code)
j = r.json()
print("Keys:", list(j.keys()))
open('analysis.json','w').write(json.dumps(j, indent=2))
print("Saved analysis.json")
# Optionally save overlay
if j.get('overlay_base64'):
    import base64
    b = base64.b64decode(j['overlay_base64'])
    open('overlay.jpg','wb').write(b)
if j.get('overlay_colorbar_base64'):
    cb = base64.b64decode(j['overlay_colorbar_base64'])
    open('colorbar.png','wb').write(cb)