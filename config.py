import os, json, threading

_CFG_DIR  = os.path.join(os.environ.get("APPDATA", "~"), "YVREasyType")
_CFG_FILE = os.path.join(_CFG_DIR, "config.json")

DEFAULTS = {
    "enabled": True, "spell_check": True, "grammar_check": True,
    "silent_mode": False, "engine": "languagetool",
    "gemini_key": "", "gemini_model": "gemini-2.0-flash",
    "ollama_url": "http://localhost:11434", "ollama_model": "mistral",
    "lmstudio_url": "http://localhost:1234", "lmstudio_model": "",
    "lang": "en", "skip_apps": [], "corrections_count": 0,
}

class Config:
    def __init__(self):
        self._lock = threading.Lock()
        os.makedirs(_CFG_DIR, exist_ok=True)
        self._data = dict(DEFAULTS)
        try:
            if os.path.exists(_CFG_FILE):
                with open(_CFG_FILE, "r") as f:
                    self._data.update(json.load(f))
        except Exception as e:
            print(f"Config load error: {e}")

    def _save(self):
        try:
            with open(_CFG_FILE, "w") as f:
                json.dump(self._data, f, indent=2)
        except Exception as e:
            print(f"Config save error: {e}")

    def get(self, key, default=None):
        with self._lock:
            return self._data.get(key, default)

    def set(self, key, value):
        with self._lock:
            self._data[key] = value
            self._save()

    def toggle(self, key):
        with self._lock:
            self._data[key] = not self._data.get(key, True)
            self._save()
            return self._data[key]

    def increment_stat(self):
        with self._lock:
            self._data["corrections_count"] = self._data.get("corrections_count", 0) + 1
            self._save()