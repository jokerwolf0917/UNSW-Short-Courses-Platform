"""Local-only ASGI fixture for the optional browser smoke test.

Run on loopback with the command in README. Owns disposable synthetic storage
for the life of the process; never opens the repository's saved learner data.
"""
import os
from pathlib import Path
import tempfile

_TEMP = tempfile.TemporaryDirectory(prefix="unsw-notification-smoke-")
root = Path(_TEMP.name)
os.environ["DATABASE_URL"] = f"sqlite:///{root / 'demo.db'}"
os.environ["UNSW_CORS_ORIGINS"] = "http://127.0.0.1:18456"
os.environ["UNSW_ENABLE_DEV_AUTH"] = "0"

from backend.storage import auth_store, json_store
from backend.routers import credentials

for name in ("auth", "users", "files"):
    (root / name).mkdir()
auth_store.USERS_FILE = root / "auth" / "users.json"
auth_store.TOKENS_FILE = root / "auth" / "tokens.json"
json_store.DATA_ROOT = root / "users"
credentials.BASE_DIR = root
credentials.FILES_DIR = root / "files"

from backend.main import app


@app.get("/_test/fixture")
def fixture_marker():
    return {"synthetic_notification_smoke": True}
