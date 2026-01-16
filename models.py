from __future__ import annotations

from pydantic import BaseModel, Field


class Settings(BaseModel):
    history_lines: int = 10
    luna_cache_path: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"


class Session(BaseModel):
    history_start_rowid: int = 0
    scene_summary: str = ""


class State(BaseModel):
    prompt_template: str = Field(
        default_factory=lambda: """{{CONTEXT}}

Translate Japanese to Russian. Preserve tone and style.

Text: {{text}}"""
    )
    game_notes: str = ""
    session: Session = Field(default_factory=Session)
    settings: Settings = Field(default_factory=Settings)


class SessionStats(BaseModel):
    """Derived stats for UI display — not persisted."""

    total_lines_in_db: int = 0
    lines_in_session: int = 0
    checkpoint_rowid: int = 0


class CacheEntry(BaseModel):
    rowid: int
    source: str
    trans: str
