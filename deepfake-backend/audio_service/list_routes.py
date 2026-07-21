import json
import importlib
m = importlib.import_module("app")
app = getattr(m, "app", None)
if app is None:
    print("ERROR: app variable not found in app.py")
else:
    routes = []
    for r in app.routes:
        routes.append({"path": getattr(r, "path", str(r)), "methods": sorted(list(getattr(r, "methods", [])))})
    print(json.dumps(routes, indent=2)) 