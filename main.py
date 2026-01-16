from __future__ import annotations

from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api import router as api_router
from proxy import router as proxy_router

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Luna Context Proxy")

app.include_router(proxy_router)
app.include_router(api_router)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/")
async def root():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5001)
