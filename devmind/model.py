import httpx
import json
from typing import Generator
from devmind.config import load_config

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS_URL = "https://openrouter.ai/api/v1/models"

# Hardcoded fallback if the models API itself fails
HARDCODED_FALLBACKS = [
    "nvidia/nemotron-3-super-120b-a12b:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "google/gemma-3-27b-it:free",
    "meta-llama/llama-3.1-8b-instruct:free",
    "google/gemma-2-9b-it:free",
]

SYSTEM_PROMPT = """You are DevMind, an expert AI coding assistant running in the terminal.

You have access to the user's project files and can:
- Explain code and project structure
- Find and explain bugs
- Suggest and write code changes in unified diff format
- Create new files when asked

When suggesting code changes, ALWAYS use this exact format:
<<<EDIT>>>
FILE: path/to/file.py
<<<DIFF>>>
- old line to remove
+ new line to add
<<<END>>>

When creating a new file:
<<<NEWFILE>>>
FILE: path/to/newfile.py
<<<CONTENT>>>
full file content here
<<<END>>>

Be concise. Don't over-explain unless asked. Prefer showing code over describing it."""


def fetch_free_models(api_key: str) -> list[str]:
    """Fetch currently available free models from OpenRouter API."""
    try:
        headers = {"Authorization": f"Bearer {api_key}"}
        with httpx.Client(timeout=10) as client:
            resp = client.get(MODELS_URL, headers=headers)
            if resp.status_code != 200:
                return []
            data = resp.json()
            free_models = []
            for m in data.get("data", []):
                model_id = m.get("id", "")
                if not model_id.endswith(":free"):
                    continue
                # Prefer larger, higher context models
                ctx = m.get("context_length", 0)
                free_models.append((ctx, model_id))
            # Sort by context length descending (bigger = generally better)
            free_models.sort(reverse=True)
            return [m for _, m in free_models[:10]]
    except Exception:
        return []


class SkipModelError(Exception):
    def __init__(self, model: str, reason: str):
        self.model = model
        self.reason = reason
        super().__init__(f"{model}: {reason}")


def _try_stream(messages: list[dict], model: str, api_key: str) -> Generator[str, None, None]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/devmind-cli",
        "X-Title": "DevMind",
    }
    payload = {"model": model, "messages": messages, "stream": True}

    with httpx.Client(timeout=60) as client:
        with client.stream("POST", API_URL, headers=headers, json=payload) as resp:
            if resp.status_code in (429, 404):
                body = resp.read().decode()
                raise SkipModelError(model, f"HTTP {resp.status_code}: {body[:80]}")
            if resp.status_code == 401:
                body = resp.read().decode()
                raise RuntimeError(f"Invalid API key. Run: dmind init\nDetails: {body[:150]}")
            if resp.status_code != 200:
                body = resp.read().decode()
                raise RuntimeError(f"OpenRouter error {resp.status_code}: {body}")

            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[6:]
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    if "error" in chunk:
                        err = chunk["error"]
                        code = err.get("code") if isinstance(err, dict) else None
                        if code in (429, 404):
                            raise SkipModelError(model, f"stream error {code}")
                        raise RuntimeError(f"Model error: {err}")
                    delta = chunk["choices"][0]["delta"].get("content", "")
                    if delta:
                        yield delta
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue


def stream_response(messages: list[dict]) -> Generator[str, None, None]:
    cfg = load_config()
    api_key = cfg["api_key"]
    preferred = cfg["model"]

    # Fetch live model list, fall back to hardcoded if it fails
    live_models = fetch_free_models(api_key)
    fallbacks = live_models if live_models else HARDCODED_FALLBACKS

    # Preferred model first, then the rest
    order = [preferred] + [m for m in fallbacks if m != preferred]

    failures = []
    for model in order:
        try:
            if failures:
                label = model.split("/")[-1]
                print(f"\n\033[33m⚡ Trying {label}...\033[0m", flush=True)
            yield from _try_stream(messages, model, api_key)
            return
        except SkipModelError as e:
            failures.append(f"  • {model.split('/')[-1]}: {e.reason}")
            continue

    failure_detail = "\n".join(failures)
    raise RuntimeError(
        f"All models failed:\n{failure_detail}\n\n"
        "If all say 429 → free tier is overloaded, wait a minute.\n"
        "If all say 401 → run: dmind init  (re-enter your API key)"
    )


def build_messages(history: list[dict], user_query: str, context: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history[-10:])
    full_query = f"{context}\n\n=== USER REQUEST ===\n{user_query}"
    messages.append({"role": "user", "content": full_query})
    return messages