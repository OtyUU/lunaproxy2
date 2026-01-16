from __future__ import annotations

from typing import Any, AsyncIterator

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response, StreamingResponse

from context_builder import build_context, inject_context
from luna_cache import LunaCache
from state_manager import StateManager

router = APIRouter()
state_manager = StateManager()


def _build_llm_url(base_url: str) -> str:
    base = (base_url or "").rstrip("/")
    return f"{base}/chat/completions"


@router.post("/v1/chat/completions")
async def proxy_chat_completions(request: Request):
    body: dict[str, Any] = await request.json()

    state = state_manager.load()
    if not state.settings.luna_cache_path:
        raise HTTPException(status_code=500, detail="Luna cache path not configured")

    try:
        cache = LunaCache(state.settings.luna_cache_path)
        history = cache.read_after_rowid(
            start_rowid=state.session.history_start_rowid,
            limit=state.settings.history_lines,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read Luna cache: {e}")

    context = build_context(state, history)
    original_messages = body.get("messages") or []
    body["messages"] = inject_context(state.prompt_template, context, original_messages)

    if state.settings.llm_model:
        body["model"] = state.settings.llm_model

    if not state.settings.llm_base_url:
        raise HTTPException(status_code=500, detail="LLM base URL not configured")

    headers = {
        "Authorization": f"Bearer {state.settings.llm_api_key}",
        "Content-Type": "application/json",
    }

    url = _build_llm_url(state.settings.llm_base_url)
    stream = bool(body.get("stream"))

    async with httpx.AsyncClient(timeout=120.0) as client:
        if stream:
            async def _iter() -> AsyncIterator[bytes]:
                async with client.stream("POST", url, headers=headers, json=body) as resp:
                    if resp.status_code >= 400:
                        content = await resp.aread()
                        raise HTTPException(status_code=resp.status_code, detail=content.decode("utf-8", errors="ignore"))
                    async for chunk in resp.aiter_bytes():
                        yield chunk

            return StreamingResponse(_iter(), media_type="text/event-stream")

        resp = await client.post(url, headers=headers, json=body)

    return Response(
        content=resp.content,
        status_code=resp.status_code,
        media_type=resp.headers.get("content-type", "application/json"),
    )
