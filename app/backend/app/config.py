import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BACKEND_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
RECORDINGS_DIR = DATA_DIR / "recordings"
RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "app.db"

APP_PASSWORD = os.environ.get("APP_PASSWORD", "alex")
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"
SESSION_DAYS = 30
# 记住我会话：登录满 1 天后再次访问自动续期（滚动 30 天）
SESSION_RENEW_AFTER_SECONDS = 86400
# 录音保留天数，超期自动清理（数据库记录 + 文件）
RECORDING_RETENTION_DAYS = int(os.environ.get("RECORDING_RETENTION_DAYS", "3"))

FRONTEND_DIST = Path(
    os.environ.get("FRONTEND_DIST", BACKEND_DIR.parent / "frontend" / "dist")
)
