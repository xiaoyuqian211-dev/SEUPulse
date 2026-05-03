import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.note import Note


class OfflineDataLoaderAgent:
    agent_name = "Data Loader Agent"

    def resolve_path(self, file_path: str | Path | None = None) -> Path:
        if file_path is not None:
            raw_value = str(file_path).strip()
        else:
            raw_value = settings.RAW_NOTES_PATH

        path = Path(raw_value)
        if path.is_absolute():
            return path

        cwd_path = (Path.cwd() / path).resolve()
        if cwd_path.exists():
            return cwd_path

        backend_path = (settings.BACKEND_DIR / path).resolve()
        if backend_path.exists():
            return backend_path

        project_path = (settings.PROJECT_ROOT / path).resolve()
        if project_path.exists():
            return project_path

        if file_path is None and "RAW_NOTES_PATH" not in os.environ:
            default_path = (settings.BACKEND_DIR / "data" / "raw_notes.jsonl").resolve()
            if default_path.exists():
                return default_path

        return cwd_path

    def source_info(self, file_path: str | Path | None = None) -> dict[str, Any]:
        raw_value = str(file_path).strip() if file_path is not None else settings.RAW_NOTES_PATH
        resolved_path = self.resolve_path(file_path)
        exists = resolved_path.exists()
        line_count = 0
        if exists:
            with resolved_path.open("r", encoding="utf-8") as f:
                line_count = sum(1 for line in f if line.strip())
        return {
            "raw_notes_path": raw_value,
            "resolved_path": str(resolved_path),
            "exists": exists,
            "line_count": line_count,
        }

    def parse_publish_time(self, value: str | None) -> datetime | None:
        if not value:
            return None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
        return None

    def iter_jsonl(self, file_path: Path) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        with file_path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"JSONL 第 {line_no} 行格式错误: {exc}") from exc
        return rows

    def import_notes(self, db: Session, file_path: str | Path | None = None) -> int:
        path = self.resolve_path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"离线数据文件不存在：{path}")

        imported = 0
        for item in self.iter_jsonl(path):
            note_id = str(item.get("note_id", "")).strip()
            if not note_id:
                continue

            payload = {
                "note_id": note_id,
                "title": str(item.get("title") or "未命名帖子"),
                "content": str(item.get("content") or ""),
                "comments": item.get("comments") or [],
                "images": item.get("images") or [],
                "like_count": int(item.get("like_count") or 0),
                "comment_count": int(item.get("comment_count") or 0),
                "collect_count": int(item.get("collect_count") or 0),
                "publish_time": self.parse_publish_time(item.get("publish_time")),
                "platform": str(item.get("platform") or "offline"),
                "raw_payload": item,
            }

            existing = db.query(Note).filter(Note.note_id == note_id).one_or_none()
            if existing:
                for key, value in payload.items():
                    setattr(existing, key, value)
            else:
                db.add(Note(**payload))
            imported += 1

        db.commit()
        return imported

    def count_records(self, file_path: str | Path | None = None) -> int:
        path = self.resolve_path(file_path)
        if not path.exists():
            return 0
        return len(self.iter_jsonl(path))
