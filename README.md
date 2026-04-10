# DevMind 🧠

> A free, open-source AI coding assistant for your terminal — like Claude Code or Gemini CLI, but runs powerful models on **any machine** with no GPU required.

DevMind reads your project files, understands your codebase, and can suggest and apply code changes — all powered by free models via [OpenRouter](https://openrouter.ai).

---

## Why DevMind?

Most AI coding tools either cost money or require a beefy GPU to run models locally. DevMind solves this by routing your requests to free, high-quality models (Llama 3.3 70B, Nemotron 120B, Gemma 27B) through OpenRouter's API — so anyone with a laptop and internet connection can use a powerful AI coding assistant for free.

---

## Features

- 🔍 **Project-aware** — scans your codebase on startup, picks relevant files per query automatically
- ✏️ **Code editing** — suggests changes as diffs, shows them, and asks before applying
- 📄 **File creation** — can create new files with full content on request
- 🔄 **Auto model fallback** — if one free model is rate-limited, silently tries the next one
- 🧠 **Session memory** — remembers the conversation within a session
- ⚡ **Live model list** — fetches currently available free models from OpenRouter at startup so slugs never go stale

---

## Requirements

- Python 3.10+
- An internet connection
- A free [OpenRouter](https://openrouter.ai/keys) API key

No GPU. No local model downloads. No paid subscription.

---

## Installation

```bash
git clone https://github.com/yourname/devmind
cd devmind
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
```

---

## Setup

Get a free API key at https://openrouter.ai/keys — takes 30 seconds.

```bash
dmind init
```

Paste your key, pick a default model, done. Config is saved to `~/.devmind/config.json`.

> **Note for zsh users:** zsh's AUTO_CD can intercept `devmind` if you have a folder with that name. The CLI is installed as `dmind` to avoid this conflict.

---

## Usage

Navigate into any project folder and run:

```bash
cd your-project/
dmind
```

DevMind will scan your project and drop you into a chat loop.

### Example prompts

```
You ❯ what does this project do?
You ❯ find the bug in auth.py
You ❯ add input validation to the login function
You ❯ create a new file utils/date_helpers.py with date formatting helpers
You ❯ explain how the database connection is managed
You ❯ refactor the User class to use dataclasses
```

### Built-in commands

| Command | What it does |
|---------|--------------|
| `exit`  | Quit DevMind |
| `scan`  | Rescan project files (useful after adding new files) |
| `model` | Switch between available free models |

---

## How it works

```
Your project folder
       │
       ▼
  Startup scan          Indexes all code files, detects project type
       │
       ▼
  You ask something     e.g. "fix the bug in auth.py"
       │
       ▼
  File picker           Scores all files by relevance to your query,
                        selects top 8 to fit in context window
       │
       ▼
  OpenRouter API        Sends context + your message to a free model
                        Falls back to next model if rate-limited
       │
       ▼
  Response rendered     Markdown formatted in your terminal
       │
       ▼
  Edit detection        If model suggests code changes, shows diff
                        and asks "Apply this change? (y/n)"
```

Your API key is stored locally and requests go directly to OpenRouter — nothing passes through any intermediate server.

---

## Free models

DevMind fetches the live list of free models from OpenRouter on startup. The default fallback order is:

| Model | Strength |
|-------|----------|
| Nvidia Nemotron 120B | Best overall, great for code |
| Llama 3.3 70B | High quality, well-rounded |
| Gemma 3 27B | Balanced speed and quality |
| Llama 3.1 8B | Fast, good for simple tasks |

If your preferred model is rate-limited, DevMind automatically tries the next one without interrupting you.

---

## Project structure

```
DevMind/
├── setup.py                  # Package config, registers 'dmind' CLI command
├── requirements.txt
├── README.md
└── devmind/
    ├── __init__.py
    ├── __main__.py           # Entry point, terminal UI, main chat loop
    ├── config.py             # API key & model settings (~/.devmind/config.json)
    ├── context.py            # Project scanner, file picker, context builder
    ├── model.py              # OpenRouter API, streaming, model fallback
    └── editor.py             # Diff parser, file editor, new file creation
```

---

## Roadmap

- [ ] `@filename` mentions to force-include specific files
- [ ] Git integration — show changed files, auto-commit with AI-generated message
- [ ] Shell command execution (`run the tests`, `install dependencies`)
- [ ] Multi-file edits in a single response
- [ ] Token usage display

---

## Contributing

Pull requests welcome. The codebase is small (~400 lines across 5 files) and intentionally simple — easy to hack on.

---

## License

MIT