from __future__ import annotations

import json
from pathlib import Path

from models import State


class StateManager:
    def __init__(self, state_path: str | Path | None = None):
        base_dir = Path(__file__).resolve().parent
        self.state_path = Path(state_path) if state_path else (base_dir / "data" / "state.json")
        self.state_path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> State:
        if self.state_path.exists():
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            return State(**data)
        return State()

    def save(self, state: State) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            json.dumps(state.model_dump(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def update(self, **kwargs) -> State:
        state = self.load()
        for key, value in kwargs.items():
            if hasattr(state, key):
                setattr(state, key, value)
        self.save(state)
        return state
