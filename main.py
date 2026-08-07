import importlib.util
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
APP_PATH = BASE_DIR / "StudyMate Project v1" / "main.py"

spec = importlib.util.spec_from_file_location("study_main", str(APP_PATH))
module = importlib.util.module_from_spec(spec)
if spec and spec.loader:
    spec.loader.exec_module(module)
else:
    raise ImportError(f"Could not load module from {APP_PATH}")

app = getattr(module, "app")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
