# Luna Context Proxy

A local FastAPI proxy server that enriches Luna Translator LLM requests with context from:

- translation history (pulled from Luna Translator SQLite cache)
- scene summaries (per-session)
- game notes (persistent)

## Features

- Session tracking using a `rowid` checkpoint (`history_start_rowid`)
- Web UI on `http://localhost:5001` to edit prompt template, notes, summary, and settings
- Proxy endpoint compatible with OpenAI-style `POST /v1/chat/completions`

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

Then:

1. Open `http://localhost:5001`
2. Set **Luna cache path** to your Luna Translator `.sqlite` cache file
3. Set **LLM Base URL** / **API key** / **Model**
4. Point Luna Translator to use `http://localhost:5001` as the API base URL

## Notes

- Persistent state is stored in `data/state.json` (created automatically).
- The proxy reads the Luna cache in read-only mode.
