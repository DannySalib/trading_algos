from __future__ import annotations

from abc import ABC
from pathlib import Path

from pydantic import BaseModel


class MetaData(BaseModel, ABC):
    def save(self, path: Path) -> None:
        path.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> MetaData:
        # missing file -> FileNotFoundError; bad JSON/schema -> ValidationError (a ValueError)
        return cls.model_validate_json(path.read_text(encoding="utf-8"))
