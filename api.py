from __future__ import annotations

from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from luna_cache import LunaCache
from state_manager import StateManager
from summary_generator import build_summary_prompt

router = APIRouter(prefix="/api")
state_manager = StateManager()


class PromptUpdate(BaseModel):
    prompt_template: str


class NotesUpdate(BaseModel):
    game_notes: str


class SceneSummaryUpdate(BaseModel):
    scene_summary: str


class SettingsUpdate(BaseModel):
    history_lines: int | None = None
    luna_cache_path: str | None = None
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None


class SummarySettingsUpdate(BaseModel):
    prompt: str | None = None
    include_previous_summary: bool | None = None
    history_lines: int | None = None


def _build_llm_url(base_url: str) -> str:
    base = (base_url or "").rstrip("/")
    return f"{base}/chat/completions"


@router.get("/state")
async def get_state() -> dict[str, Any]:
    state = state_manager.load()

    stats: Any = None
    if state.settings.luna_cache_path:
        try:
            cache = LunaCache(state.settings.luna_cache_path)
            stats = cache.get_session_stats(state.session.history_start_rowid).model_dump()
        except Exception as e:
            stats = {"error": str(e)}

    return {"state": state.model_dump(), "stats": stats}


@router.post("/session/reset")
async def reset_session() -> dict[str, Any]:
    state = state_manager.load()

    if not state.settings.luna_cache_path:
        raise HTTPException(status_code=400, detail="Luna cache path not configured")

    cache = LunaCache(state.settings.luna_cache_path)
    max_rowid = cache.get_max_rowid()

    state.session.history_start_rowid = max_rowid
    state.session.scene_summary = ""
    state_manager.save(state)

    return {
        "status": "ok",
        "checkpoint_rowid": max_rowid,
        "message": f"Session reset. New lines after rowid {max_rowid} will be tracked.",
    }


@router.put("/prompt")
async def update_prompt(data: PromptUpdate) -> dict[str, Any]:
    state = state_manager.update(prompt_template=data.prompt_template)
    return {"status": "ok", "prompt_template": state.prompt_template}


@router.put("/notes")
async def update_notes(data: NotesUpdate) -> dict[str, Any]:
    state_manager.update(game_notes=data.game_notes)
    return {"status": "ok"}


@router.put("/scene-summary")
async def update_scene_summary(data: SceneSummaryUpdate) -> dict[str, Any]:
    state = state_manager.load()
    state.session.scene_summary = data.scene_summary
    state_manager.save(state)
    return {"status": "ok"}


@router.post("/scene-summary/generate")
async def generate_scene_summary() -> dict[str, Any]:
    """Auto-generate scene summary from recent history using LLM."""
    state = state_manager.load()

    if not state.settings.luna_cache_path:
        raise HTTPException(status_code=400, detail="Luna cache path not configured")

    cache = LunaCache(state.settings.luna_cache_path)

    # Get history based on summary settings
    history = cache.read_after_rowid(
        start_rowid=state.session.history_start_rowid,
        limit=state.summary_settings.history_lines
    )

    if not history:
        raise HTTPException(status_code=400, detail="No history available to summarize")

    # Build prompt with all placeholders
    prompt = build_summary_prompt(state, history)

    if not state.settings.llm_base_url:
        raise HTTPException(status_code=500, detail="LLM base URL not configured")

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            _build_llm_url(state.settings.llm_base_url),
            headers={
                "Authorization": f"Bearer {state.settings.llm_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": state.settings.llm_model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 300,
            },
        )

    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    result = resp.json()
    try:
        summary = result["choices"][0]["message"]["content"].strip()
    except Exception:
        raise HTTPException(status_code=500, detail=f"Unexpected LLM response: {result}")

    state.session.scene_summary = summary
    state_manager.save(state)

    return {"status": "ok", "scene_summary": summary}


@router.get("/history")
async def get_history() -> dict[str, Any]:
    state = state_manager.load()

    if not state.settings.luna_cache_path:
        return {"history": [], "error": "Luna cache path not configured"}

    try:
        cache = LunaCache(state.settings.luna_cache_path)
        history = cache.read_after_rowid(
            start_rowid=state.session.history_start_rowid,
            limit=50,
        )
        return {
            "history": [h.model_dump() for h in history],
            "total_in_session": cache.count_after_rowid(state.session.history_start_rowid),
        }
    except Exception as e:
        return {"history": [], "error": str(e)}


@router.put("/settings")
async def update_settings(data: SettingsUpdate) -> dict[str, Any]:
    state = state_manager.load()

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(state.settings, field, value)

    state_manager.save(state)
    return {"status": "ok", "settings": state.settings.model_dump()}


@router.put("/summary-settings")
async def update_summary_settings(data: SummarySettingsUpdate) -> dict[str, Any]:
    """Update summary generation settings."""
    state = state_manager.load()

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(state.summary_settings, field, value)

    state_manager.save(state)
    return {"status": "ok", "summary_settings": state.summary_settings.model_dump()}
