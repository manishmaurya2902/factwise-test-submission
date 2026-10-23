"""JSON file persistence with atomic replacement."""
import json, os, tempfile, threading
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DB_DIR = ROOT_DIR / "db"
_LOCK = threading.RLock()

class JsonStore:
    def __init__(self, collection):
        self.path = DB_DIR / f"{collection}.json"
        DB_DIR.mkdir(parents=True, exist_ok=True)
    def read(self):
        with _LOCK:
            if not self.path.exists(): return []
            try:
                with self.path.open(encoding="utf-8") as f: data = json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(f"Cannot read data store {self.path.name}") from exc
            if not isinstance(data, list): raise RuntimeError(f"Invalid data store format: {self.path.name}")
            return data
    def write(self, records):
        with _LOCK:
            DB_DIR.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(prefix=f".{self.path.name}.", dir=DB_DIR)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(records, f, ensure_ascii=False, indent=2)
                    f.flush(); os.fsync(f.fileno())
                os.replace(name, self.path)
            finally:
                if os.path.exists(name): os.unlink(name)
