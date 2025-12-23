import json
import os
import hashlib
from typing import Optional, Dict, Any

class LLMCache:
    def __init__(self, cache_file: str = ".llm_cache.json"):
        self.cache_file = cache_file
        self.cache: Dict[str, Any] = {}
        self._load()

    def _load(self):
        """Load cache from disk."""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    self.cache = json.load(f)
            except Exception as e:
                print(f"⚠️ Failed to load cache: {e}")
                self.cache = {}

    def save(self):
        """Save cache to disk."""
        try:
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Failed to save cache: {e}")

    def _hash_key(self, key: str) -> str:
        """Generate MD5 hash for the key."""
        return hashlib.md5(key.encode("utf-8")).hexdigest()

    def get(self, prompt: str) -> Optional[str]:
        """Retrieve response from cache."""
        key = self._hash_key(prompt)
        return self.cache.get(key)

    def set(self, prompt: str, response: str):
        """Store response in cache."""
        key = self._hash_key(prompt)
        self.cache[key] = response
        self.save()
