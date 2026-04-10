import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".devmind"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "api_key": "",
    "model": "nvidia/nemotron-3-super-120b-a12b:free",
    "max_file_size_kb": 50,
    "max_context_files": 8,
}

AVAILABLE_MODELS = [
    ("nvidia/nemotron-3-super-120b-a12b:free", "Nemotron 120B  (Best, confirmed working)"),
    ("meta-llama/llama-3.3-70b-instruct:free", "Llama 3.3 70B  (High quality, free)"),
    ("google/gemma-3-27b-it:free",             "Gemma 3 27B    (Good balance, free)"),
    ("meta-llama/llama-3.1-8b-instruct:free",  "Llama 3.1 8B   (Fast, free)"),
]


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()
    with open(CONFIG_FILE) as f:
        data = json.load(f)
    return {**DEFAULT_CONFIG, **data}


def save_config(config: dict):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def is_configured() -> bool:
    cfg = load_config()
    return bool(cfg.get("api_key"))